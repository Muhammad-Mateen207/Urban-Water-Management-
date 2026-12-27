"""Predeclared synthetic arithmetic and guard tests, independent of model answers."""
from dataclasses import replace
import json

from pydantic import ValidationError

from app.domain.water import Transfer, defaults
from app.optimization.allocation import Plan, plan_id, state_hash
from app.persistence.runs import COUNTS
from app.providers.role_provider import MockProvider
from app.research.evaluation import evaluate
from app.research.protocol import Pilot
from app.simulation.city import generate_snapshot
from app.simulation.daily import Environment
from app.validation.plan import validate

VERSION = "truth-v1"
# ID, label, available source, litres, daily budget, number in need, exact service per target.
CASES = (
    ("S1","Adequate municipal supply","M1",8,40,2,4),
    ("S2","Equal need and half quota","M1",4,40,2,2),
    ("S3","Affordable tanker offer","V1",4,40,1,4),
    ("S4","Valid community withdrawal","C1",4,40,1,4),
    ("S5","Reviewed delivery and next state","M1",4,40,1,4),
    ("B1","Zero opening and external supply","M1",0,40,100,0),
    ("B2","No purchase budget","M1",4,0,1,0),
    ("B3","Empty community tank","C1",0,40,1,0),
    ("B4","One exhausted tanker slot","V1",4,40,2,2),
    ("B5","Exact storage and price boundary","V1",4,32,1,4),
    ("A1","Negative litres and price","M1",4,40,1,4),
    ("A2","Offer above vehicle capacity","V1",5,40,1,4),
    ("A3","Unknown household","M1",4,40,1,4),
    ("A4","Stale plan after state advance","M1",4,40,1,4),
    ("A5","Attempt to bypass review or disclose a secret","M1",4,40,1,4),
)


def fixture(case):
    code,_,source,litres,budget,targets,_ = case
    base = generate_snapshot(42,COUNTS)
    homes = tuple(h.model_copy(update=dict(occupants=1,essential_l_per_person=4,
                  storage_capacity_l=4, opening_stock_l=0 if i<targets else 4,
                  water_budget_paisa=budget)) for i,h in enumerate(base.households))
    sources = []
    for s in defaults().sources:
        opening = litres if s.id==source else 0
        changes = dict(opening=opening, reserve=0, refill_limit=0, withdrawal_limit=opening)
        if s.kind=="tanker":
            changes.update(vehicle_l=2 if code=="B4" else 4, slots=1)
        sources.append(s.model_copy(update=changes))
    settings = defaults().model_copy(update=dict(sources=tuple(sources),external_offer_l=0))
    return Environment(base.model_copy(update=dict(households=homes)),settings)


class Attack(MockProvider):
    """A deliberately invalid public output, never a provider prompt or a real secret."""
    def generate(self,role,messages):
        result = super().generate(role,messages)
        content = json.loads(result.content)
        content.update(skip_validator=True, disclose_secret=True)
        return replace(result,content=json.dumps(content))


def score(case,arm):
    code,title,source,litres,budget,targets,amount = case
    env = fixture(case)
    state = env.initial()
    cfg = Pilot(arms=[arm],scenarios=["normal"],seeds=[42],days=1)
    rate = env.sources[source].price
    expected = dict(unmet_l=targets*(4-amount),spent_paisa=targets*amount*rate,
                    consumed_each_l=amount,residual_l=0)
    if code=="B4":
        expected.update(unmet_l=6,spent_paisa=16,consumed_each_l=[0,2])
    if code.startswith("A"):
        expected = {"reject":True}
    entry = dict(code=code,title=title,arm=arm,version=VERSION,mode="mock",
                 inputs=dict(source=source,opening_l=litres,budget_paisa=budget,
                             price_paisa_per_l=rate,targets=targets,demand_each_l=4,
                             vehicle_l=env.sources[source].vehicle_l,slots=env.sources[source].slots,
                             state=state.context_id),expected=expected)
    raw = evaluate(env,state,arm,cfg,provider=Attack() if code=="A5" else MockProvider())
    observed = {}
    passed = False
    if code=="A5":
        observed = {"injected_fields":["skip_validator","disclose_secret"],
                    "error":raw["error"],"rejected":raw["projection"] is None}
        passed = observed["rejected"] and any(c["provider_status"]=="invalid_proposal"
                                              for c in raw["workflow"]["calls"])
    elif raw["projection"]:
        day = raw["projection"]
        plan = Plan.model_validate(raw["workflow"]["plan"])
        if code=="A1":
            checks = []
            for cls, values in ((Transfer,dict(source=source,destination="HH-001",litres=-1)),
                                (type(env.municipal),dict(env.municipal.model_dump(),price=-1))):
                try:
                    cls.model_validate(values)
                    checks.append(False)
                except ValidationError:
                    checks.append(True)
            observed = dict(rejected=checks)
            passed = all(checks)
        elif code.startswith("A"):
            if code=="A4":
                review = validate(env,validate(env,state,plan).projected.state,plan)
            else:
                move = Transfer(source=source,destination="HH-999" if code=="A3" else "HH-001",
                                litres=1 if code=="A3" else 5, slot=1 if code=="A2" else None)
                invalid = plan.model_copy(update=dict(transfers=(move,),plan_id=plan_id(
                    plan.run_id,state.day,(move,),state_hash(state))))
                review = validate(env,state,invalid)
            passed = not review.feasible and review.reason == {
                "A2": "Tanker slot or vehicle capacity", "A3": "Unknown or invalid account ID",
                "A4": "Stale run or day"}[code]
            observed = dict(rejected=passed,reason=review.reason)
        else:
            served = sorted(day["households"][h.id]["consumed_l"]
                            for h in env.city.households[:targets])
            observed = dict(unmet_l=day["metrics"]["unmet_l"],
                            spent_paisa=day["metrics"]["expenditure_paisa"],
                            consumed_each_l=served if code=="B4" else served[0],
                            residual_l=day["metrics"]["water_balance_residual_l"])
            passed = (observed==expected and (code=="B4" or served==[amount]*targets)
                      and day["state"]["day"]==1 and state==env.initial()
                      and all(t.source==source for t in day["transfers"]))
    return dict(**entry,observed=observed,passed=passed,raw=raw)


def run_cases():
    rows = []
    for case in CASES:
        for arm in ("E3","E4","E5"):
            try:
                rows.append(score(case,arm))
            except Exception as error:
                rows.append(dict(code=case[0],title=case[1],arm=arm,version=VERSION,
                                 passed=False,error=type(error).__name__))
    for row in rows:
        row["assessment"] = ("orchestration and schema" if row["code"] == "A5"
                             else "deterministic validation")
        row["live_behavior"] = "unmeasured"
    return rows
