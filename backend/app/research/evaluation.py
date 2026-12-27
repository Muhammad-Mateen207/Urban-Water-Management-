"""One isolated pilot projection. Nothing here writes an operational run."""
from dataclasses import asdict
from time import perf_counter

from app.optimization.allocation import EquitySignals, Plan, Policy, optimize
from app.orchestration.workflow import prepare
from app.persistence.runs import RunStore
from app.providers.role_provider import GroqProvider, MockProvider
from app.research.metrics import measure
from app.validation.plan import validate


def prior_summary(day):
    m = day["metrics"]
    return {"day": day["state"]["day"], "status": "validated_pilot_projection",
            "unmet_essential_l": m["unmet_l"], "household_expenditure_paisa": m["expenditure_paisa"],
            "system_balance_residual_l": m["water_balance_residual_l"],
            "source_closing_l": {k: v["closing"] for k, v in day["ledger"].items()
                                 if k not in day["households"]},
            "metrics": {k: m[k] for k in ("unmet_fraction", "affordability_fraction",
                                         "access_gini", "tanker_efficiency")}}


def projection(env, state, plan):
    check = validate(env, state, plan)
    if not check.feasible or check.projected is None:
        raise ValueError(check.reason or "Invalid projection")
    day = check.projected
    metrics = asdict(measure(env, day))
    if metrics["water_balance_residual_l"] or any(metrics["account_balance_residual_l"].values()):
        raise ValueError("Water ledger discrepancy")
    zones = {}
    for h in env.city.households:
        z = zones.setdefault(h.zone, dict(demand_l=0, unmet_l=0, spent_paisa=0))
        for key in z:
            z[key] += getattr(day.households[h.id], key)
    return dict(**asdict(day), metrics=metrics, zones=zones)


def evaluate(env, state, arm, cfg, previous=None, provider=None, observe=None):
    log = []

    def report(kind, payload):
        log.append(dict(kind=kind, payload=payload))
        if observe:
            observe(kind, payload)

    started = perf_counter()
    if arm in ("E1", "E2"):
        w = RunStore._baseline_candidate(env, state, arm)
    elif arm == "E6":
        policy = Policy(max_seconds=cfg.seconds)
        signals = (EquitySignals(priority="Lower", concerns=("Lower",))
                   if cfg.policy == "equity-common" else
                   EquitySignals() if cfg.policy == "equity-roles" else None)
        result = optimize(env, state, policy, deterministic_limit=cfg.work,
                          equity=signals, observe=report)
        review = validate(env, state, result.plan) if result.plan else None
        valid = bool(review and review.feasible)
        evidence = dict(feasible=valid, reason=review.reason if review else result.status,
                        balance_residual_l=review.projected.system.residual() if valid else None)
        report("plan_validated", evidence)
        w = dict(arm=arm, provider_mode="offline", status="pending_review" if valid else "failed",
                 solver=result.model_dump(exclude={"plan"}), policy=policy.model_dump(),
                 plan=result.plan.model_dump() if result.plan else None,
                 review=evidence, calls=[], messages=[], revisions=0, requests_used=0,
                 error=None if valid else evidence["reason"])
    else:
        service = provider or (GroqProvider() if cfg.provider == "live" else MockProvider())
        w = prepare(env, state, service, arm=arm, max_requests=cfg.requests,
                    max_revisions=cfg.revisions, equity_source=cfg.policy, pilot_limits=(cfg.seconds, cfg.work),
                    prior_outcome=prior_summary(previous) if previous else None,
                    on_event=report)
    eligible = w["status"] == "pending_review" and w.get("plan") and (
        w["plan"]["solver_status"] in ("OPTIMAL", "FEASIBLE", "RULES")
        and (w.get("review") or {}).get("feasible"))
    record = dict(workflow=w, events=log, projection=None, error=w.get("error"))
    if eligible:
        try:
            record["projection"] = projection(env, state, Plan.model_validate(w["plan"]))
        except ValueError as error:
            record["error"] = "revalidation_" + type(error).__name__
    else:
        record["error"] = w.get("error") or w["status"]
    record["compute_ms"] = round((perf_counter()-started)*1000, 3)
    return record


def summary(record):
    w = record.get("workflow", {})
    calls = w.get("calls", [])
    solves = [e["payload"] for e in record.get("events", []) if e["kind"] == "optimizer_result"]
    metrics = (record.get("projection") or {}).get("metrics", {})
    accepted = record["status"] == "accepted"

    def total(name):
        values = [c.get(name) for c in calls]
        return sum(values) if values and None not in values else None

    return dict(key=record["key"], scenario=record["scenario"], seed=record["seed"],
                arm=record["arm"], day=record["day"], mode=record["mode"],
                status=record["status"], error=record.get("error"), decision=record.get("decision"),
                supervision=record.get("supervision"),
                equity=[e["payload"] for e in record.get("events", []) if e["kind"]=="equity_review"],
                compute_ms=record.get("compute_ms"), wait_ms=record.get("wait_ms"),
                calls=len(calls), valid=sum(c["provider_status"] in ("live", "mock") for c in calls),
                invalid=sum(c["provider_status"] == "invalid_proposal" for c in calls),
                provider_errors=sum(c["provider_status"] == "provider_error" for c in calls),
                messages=len(w.get("messages", [])), revisions=w.get("revisions", 0),
                critic=(w.get("critic") or {}).get("proposal", {}).get("verdict"),
                tokens_in=total("prompt_tokens"), tokens_out=total("completion_tokens"),
                cost=total("actual_cost_usd") if record["mode"] == "live" else None,
                latency_ms=total("latency_ms") if record["mode"] == "live" else None,
                response_times=[c["latency_ms"] for c in calls if c.get("latency_ms") is not None]
                if record["mode"] == "live" else [],
                fallback=w.get("status") == "pending_fallback_review",
                solver=(w.get("solver") or {}).get("status"), solves=solves,
                solver_errors=sum(s["status"] not in ("OPTIMAL", "FEASIBLE") for s in solves),
                metrics={k: v for k, v in metrics.items() if k != "account_balance_residual_l"}
                if accepted else {})
