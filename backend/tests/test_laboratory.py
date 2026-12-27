"""All tests stay offline, including the simulated live-gate provider."""
import csv
import hashlib
import io
import json
from uuid import uuid4
from zipfile import ZipFile

from fastapi.testclient import TestClient
import pytest

from app.api import lab
from app.main import app
from app.providers.role_provider import MockProvider
from app.research.analysis import compare
from app.research.laboratory import Laboratory, LabError, ReviewRequest
from app.research.protocol import Pilot, block
from app.research.evaluation import evaluate

BASE = "/api/v1/lab"
CFG = dict(arms=["E1", "E2"], scenarios=["moderate"], seeds=[17], days=2)


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    folder = Laboratory(tmp_path)
    monkeypatch.setattr(lab, "_lab", folder)
    return folder


def finished(store, bid):
    assert store.lock.acquire(timeout=60)
    store.lock.release()
    return store.inspect(bid, raw=True)


def check_zip(response):
    assert response.status_code == 200
    z = ZipFile(io.BytesIO(response.content))
    hashes = json.loads(z.read("checksums.json"))["sha256"]
    assert set(z.namelist()) == set(hashes) | {"checksums.json"}
    for name, value in hashes.items():
        assert hashlib.sha256(z.read(name)).hexdigest() == value
        assert b"GROQ_API_KEY" not in z.read(name)
    return z


def test_matching_residuals_history_and_archives(store):
    api = TestClient(app)
    cfg = {**CFG, "scenarios": ["normal", "moderate", "severe", "price-shock", "storage", "combined"]}
    assert api.post(BASE+"/estimate", json=cfg).json()["slots"] == 24
    bid = api.post(BASE+"/pilots", json=cfg).json()["id"]
    result = finished(store, bid)
    assert result["status"] == "complete" and result["resolved"] == 24
    assert len(result["analysis"]["pairs"]) == 12
    for i in range(0, 24, 4):
        a, b, c, d = result["raw"][i:i+4]
        assert a["opening"] == c["opening"]
        assert a["calendar"] == c["calendar"] and b["calendar"] == d["calendar"]
        assert a["projection"]["state"] == b["opening"]
        assert c["projection"]["state"] == d["opening"]
        assert len(a["projection"]["households"]) == 100
        for r in (a, b, c, d):
            m = r["projection"]["metrics"]
            assert m["water_balance_residual_l"] == 0
            assert set(m["account_balance_residual_l"].values()) == {0}
            assert sum(z["unmet_l"] for z in r["projection"]["zones"].values()) == m["unmet_l"]
    assert api.post(BASE+"/pilots/"+bid+"/resume").status_code == 409
    z = check_zip(api.post(BASE+"/export/pilots/"+bid))
    assert len(list(csv.DictReader(io.StringIO(z.read("raw/households.csv").decode())))) == 2400
    assert len(list(csv.DictReader(io.StringIO(z.read("raw/sources.csv").decode())))) == 144
    assert json.loads(z.read("raw/attempt-0.json")) == result["raw"][0]
    assert json.loads(z.read("derived/comparison.json")) == result["analysis"]
    assert b"<svg" in z.read("derived/burden.svg")
    assert "HH-100" in json.loads(z.read("raw/populations.json"))["17"]


def test_protocol_caps_and_provider_guard(store):
    api = TestClient(app)
    for patch in ({"formal": True}, {"arms": ["E7"]}, {"days": 0}, {"seeds": [1,1]},
                  {"requests": 13}, {"revisions": 3}, {"work": 0}):
        assert api.post(BASE+"/pilots", json={**CFG, **patch}).status_code == 422
    for patch in (dict(arms=["E5"], provider="live", free_confirmed=True),
                  dict(arms=["E3"], provider="live", days=10),
                  dict(days=30, seeds=list(range(11)))):
        assert api.post(BASE+"/pilots", json={**CFG, **patch}).status_code == 409
    assert store.list() == []


def test_budget_failure_and_no_replacement(store):
    bid = store.launch(Pilot(**{**CFG, "arms": ["E1","E5"], "requests": 1}))
    store.start(bid)
    result = finished(store, bid)
    assert result["status"] == "incomplete" and result["resolved"] == 4
    assert len(result["rows"]) == 3
    failure = result["rows"][-1]
    assert failure["fallback"] and failure["status"] == "failed" and not failure["metrics"]
    assert result["analysis"]["groups"][-1]["completed"] == 0
    assert result["analysis"]["pairs"][0]["n"] == 0
    assert result["analysis"]["groups"][-1]["fallback_rate"] == 1


def test_interruption_and_resume_without_reissue(store):
    bid = store.launch(Pilot(**CFG))
    with store.connect() as db:
        store.change(db, bid, "running")
        store.save(db,bid,dict(key=0,status="working",arm="E1",scenario="moderate",
                               seed=17,day=1,mode="offline"))
    reopened = Laboratory(store.folder)
    assert reopened.inspect(bid)["status"] == "paused"
    reopened.start(bid)
    data = finished(reopened, bid)
    assert data["status"] == "incomplete"
    assert [r["key"] for r in data["rows"]] == [0,2,3]
    assert data["rows"][0]["status"] == "interrupted"


def test_live_review_gate_with_provider_double(store, monkeypatch):
    # Only exercise approval plumbing. No network, real keys or live evidence.
    monkeypatch.setenv("GROQ_API_KEY", "offline-test-sentinel")
    def double(env,state,arm,cfg,previous,observe):
        return evaluate(env,state,arm,cfg,previous,provider=MockProvider(),observe=observe)
    monkeypatch.setattr("app.research.laboratory.evaluate", double)
    cfg = Pilot(**{**CFG, "arms":["E3"], "provider":"live", "free_confirmed":True})
    bid = store.launch(cfg)
    store.start(bid)
    pending = finished(store,bid)
    assert pending["status"] == "review" and pending["resolved"] == 0
    assert pending["rows"][0]["metrics"] == {}
    raw = pending["raw"][0]
    req = ReviewRequest(reviewer="R-101", review_id=raw["review_id"], plan_id=raw["workflow"]["plan"]["plan_id"],
                        action="approve", reason="Test gate only", version=0, idempotency_key=uuid4().hex)
    for bad in ({"version":1},{"plan_id":"bad"},{"review_id":"stale"},{"reason":"offline-test-sentinel"}):
        with pytest.raises(LabError):
            store.decide(bid, req.model_copy(update=bad))
    store.decide(bid,req)
    with pytest.raises(LabError):
        store.decide(bid,req)
    assert store.inspect(bid)["status"] == "paused"
    store.start(bid)
    raw2 = finished(store,bid)["raw"][1]
    assert raw2["opening"] == raw["projection"]["state"]
    req2 = req.model_copy(update=dict(action="reject", version=1, review_id=raw2["review_id"],
                                       plan_id=raw2["workflow"]["plan"]["plan_id"]))
    with pytest.raises(LabError,match="Duplicate"):
        store.decide(bid,req2)
    store.decide(bid, req2.model_copy(update={"idempotency_key":uuid4().hex}))
    store.start(bid)
    final = finished(store,bid)
    assert final["status"] == "incomplete" and final["analysis"]["groups"][0]["completed"] == 0


def test_fixed_solver_replays():
    env, frozen = block("moderate",42,1)
    cfg = Pilot(arms=["E3"],scenarios=["moderate"],seeds=[42],days=1)
    a,b = [evaluate(env,env.initial(),"E3",cfg) for _ in range(2)]
    assert a["projection"] and a["projection"] == b["projection"]
    assert a["workflow"]["plan"] == b["workflow"]["plan"]
    assert a["projection"]["calendar"] == frozen["calendar"][0]


def test_truth_matrix(store):
    api = TestClient(app)
    assert api.get(BASE+"/cases").json() is None
    suite = api.post(BASE+"/cases").json()
    assert suite == api.get(BASE+"/cases").json()
    assert len(suite["rows"]) == 45
    assert all(r["passed"] for r in suite["rows"]), [r for r in suite["rows"] if not r["passed"]]
    for i in range(0,45,3):
        a,b,c = suite["rows"][i:i+3]
        assert a["expected"] == b["expected"] == c["expected"]
        assert a["inputs"] == b["inputs"] == c["inputs"]
    z = check_zip(api.post(BASE+"/export/cases/"+suite["id"]))
    assert json.loads(z.read("raw/cases.json"))["rows"][-1]["raw"]["workflow"]["calls"]
    assert api.get(BASE+"/cases/"+suite["id"]+"/44").json()["observed"]["rejected"]


def test_matched_seed_statistics(store):
    cfg = {**CFG,"days":1,"seeds":list(range(5))}
    bid = store.launch(Pilot(**cfg))
    store.start(bid)
    rows = finished(store,bid)["rows"]
    for row in rows:
        row["metrics"]["unmet_l"] = row["seed"] if row["arm"]=="E2" else 0
    pair = compare(cfg, rows)["pairs"][0]
    assert pair["n"] == 5 and pair["mean"] == 2 and pair["sd"] == pytest.approx(2.5**.5)
    assert pair["dz"] == pytest.approx(2/2.5**.5)
    assert pair["interval"] == pytest.approx([2-2.776/2**.5,2+2.776/2**.5])
    assert compare(cfg,rows[:-1])["pairs"][0]["interval"] is None


def test_optimizer_control_is_offline_and_reproducible(store, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("E6 must not invoke LangGraph or inference")
    monkeypatch.setattr("app.research.evaluation.prepare", forbidden)
    cfg = Pilot(**{**CFG, "arms":["E6"], "provider":"live", "days":1})
    assert cfg.workload()["live_cap"] == 0 and cfg.workload()["solves"] == 1
    results = []
    for _ in range(2):
        bid = store.launch(cfg)
        store.start(bid)
        result = finished(store, bid)
        record = result["raw"][0]
        assert record["mode"] == "offline" and record["workflow"]["calls"] == []
        assert record["workflow"]["messages"] == [] and record["workflow"]["review"]["feasible"]
        assert record["projection"]["metrics"]["water_balance_residual_l"] == 0
        assert result["analysis"]["groups"][0]["mode"] == "offline"
        assert result["analysis"]["groups"][0]["solver_ms"] > 0
        results.append(record["projection"])
    assert results[0] == results[1]


@pytest.mark.parametrize("signal", ["priority", "affordability"])
def test_bounded_tie_changes_allocation_without_changing_primary_levels(signal):
    from app.research.cases import fixture
    from app.optimization.allocation import EquitySignals, optimize
    from app.validation.plan import validate
    from app.simulation.daily import Environment
    from pydantic import ValidationError
    # A single 1-paisa litre, two identical 4 L demands. Either can buy it.
    base = fixture(("tie","tie","M1",1,1,2,0))
    homes = tuple(h.model_copy(update={"income_group": group}) for h,group in
                  zip(base.city.households, ["Lower","Middle"]+["Higher"]*98, strict=True))
    env = Environment(base.city.model_copy(update={"households":homes}),base.settings)
    state = env.initial()
    before = optimize(env,state,deterministic_limit=.3)
    assert before.status == "OPTIMAL"
    recipient = before.plan.transfers[0].destination
    winner = homes[0] if recipient == homes[0].id else homes[1]
    other = homes[1] if winner == homes[0] else homes[0]
    signals = (EquitySignals(priority=other.income_group) if signal=="priority" else
               EquitySignals(concerns=(winner.income_group,)))
    evidence = []
    after = optimize(env,state,deterministic_limit=.3,equity=signals,
                     observe=lambda kind,payload:evidence.append((kind,payload)))
    assert after.plan.transfers[0].destination == other.id
    assert after.objective == before.objective
    assert evidence[-1][1]["applied"] and evidence[-1][1]["after"] > evidence[-1][1]["before"]
    for solution in (before,after):
        day = validate(env,state,solution.plan).projected
        assert day.system.residual() == 0
        assert sum(h.spent_paisa for h in day.households.values()) == 1
        assert sum(h.unmet_l for h in day.households.values()) == 7
    with pytest.raises(ValidationError):
        EquitySignals(priority="unverified")


def test_equity_provenance_and_no_op():
    from app.research.cases import fixture, CASES
    env = fixture(CASES[1])
    for arm in ["E3","E4","E5","E6"]:
        for policy in ["primary","equity-roles","equity-common"]:
            cfg = Pilot(**{**CFG,"arms":[arm],"days":1,"policy":policy})
            result = evaluate(env,env.initial(),arm,cfg)
            assert result["projection"]["metrics"]["unmet_l"] == 4
            checks = [e["payload"] for e in result["events"] if e["kind"]=="equity_review"]
            if policy == "primary":
                assert not checks
            else:
                assert checks and not checks[-1]["applied"]
                active = policy == "equity-common" or arm in ("E4","E5")
                assert checks[-1]["signals"]["priority"] == ("Lower" if active else None)


def test_review_override_and_human_rule_gate(store):
    for arm in ("E1","E4"):
        cfg = Pilot(**{**CFG,"arms":[arm],"days":1,"supervision":"human"})
        bid = store.launch(cfg)
        store.start(bid)
        pending = finished(store,bid)
        assert pending["status"]=="review" and pending["resolved"]==0
        record = pending["raw"][0]
        revise = record["supervision"]["verdict"] == "revise"
        assert revise == (arm=="E4")
        request = ReviewRequest(reviewer="R-123", action="approve", version=0,
            reason="Synthetic reviewer regression only", override=not revise,
            review_id=record["review_id"], plan_id=record["workflow"]["plan"]["plan_id"],
            idempotency_key=uuid4().hex)
        with pytest.raises(LabError,match="override"):
            store.decide(bid,request)
        store.decide(bid,request.model_copy(update={"override":revise}))
        audit = store.detail(bid,0)["supervision"]
        assert audit["override"] == revise and audit["reviewer"] == "R-123"
        assert audit["method"] == "human" and audit["wait_ms"] >= 0


def test_frozen_matching_preserves_denominators(store):
    api = TestClient(app)
    def batch(arm, **patch):
        cfg = Pilot(**{**CFG,"arms":[arm],"days":1,"requests":1,**patch})
        bid = store.launch(cfg)
        store.start(bid)
        finished(store,bid)
        return bid
    a, b = batch("E1"), batch("E5")
    url = BASE+"/matches"
    match = api.post(url,json=[a,b]).json()
    assert match["status"] == "incomplete" and match["analysis"]["pairs"][0]["n"] == 0
    assert set(match["sources"]) == {a,b} and len(match["rows"]) == 2
    assert api.post(url,json=[b,a]).json() == match
    assert api.get(url+"/"+match["id"]).json() == match
    z = check_zip(api.post(BASE+"/export/matches/"+match["id"]))
    assert json.loads(z.read("matched.json")) == match
    for wrong in (a,batch("E1"),batch("E2",work=.1),batch("E2",policy="equity-common"),
                  batch("E2",seeds=[18]),batch("E2",provider="live")):
        assert api.post(url,json=[a,wrong]).status_code == 409
    c = batch("E2")
    assert api.post(url,json=[a,c]).json()["analysis"]["pairs"][0]["n"] == 1
    with store.connect() as db:
        manifest = store.batch(db,c)["manifest"]
        manifest["blocks"][0]["initial"]="mismatch"
        db.execute("UPDATE batches SET manifest=? WHERE id=?",(json.dumps(manifest),c))
    assert api.post(url,json=[a,c]).status_code == 409
