"""Read-only Phase 7.5 diagnostics on synthetic inputs. No store or provider calls."""
import json
import sys
import tomllib
from pathlib import Path

import ortools
from ortools.sat.python import cp_model

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.domain.water import defaults
from app.optimization.allocation import Policy, optimize
from app.policies.baselines import fixed_rules
from app.research.metrics import measure
from app.simulation.city import generate_snapshot
from app.simulation.daily import Environment, SCENARIOS, State
from app.validation.plan import validate


def check_day(env, state, policy):
    outcome = optimize(env, state, policy)
    result = {"limit": policy.max_seconds, "status": outcome.status,
              "seconds": round(outcome.wall_time_seconds, 4),
              "objective": outcome.objective, "bound": outcome.best_bound}
    if outcome.plan is None:
        assert outcome.status not in ("OPTIMAL", "FEASIBLE")
        return result
    review = validate(env, state, outcome.plan)
    assert review.feasible and review.projected is not None
    metrics = measure(env, review.projected)
    assert metrics.water_balance_residual_l == 0
    assert not any(metrics.account_balance_residual_l.values())
    return dict(result, plan=outcome.plan.plan_id, unmet_l=metrics.unmet_l,
                paisa=metrics.expenditure_paisa, residual_l=metrics.water_balance_residual_l)


def main():
    counts = tomllib.loads((ROOT / "backend/app/defaults.toml").read_text(
        encoding="utf8"))["city"]["households_by_zone"]
    cases = json.loads((ROOT / "docs/phase7.5/gate/solver-inputs.json").read_text(
        encoding="utf8"))
    results = {"ortools": ortools.__version__, "default_search_seed":
               cp_model.CpSolver().parameters.random_seed, "cases": {}, "E1": {}}
    for case in cases:
        city = generate_snapshot(case["seed"], counts).model_copy(
            update={"run_id": case["reference"]})
        env = Environment(city, defaults(), case["scenario"])
        state = State(case["day"], tuple(sorted(case["stocks"].items())), env.context_id)
        assert set(dict(state.stocks)) == set(dict(env.initial().stocks))
        policy = Policy.model_validate_json(json.dumps(case["policy"]))
        # Each solve starts from the same immutable state. Never select the best trial.
        results["cases"][case["reference"]] = [
            check_day(env, state, policy.model_copy(update={"max_seconds": limit}))
            for limit in (0.001, policy.max_seconds, policy.max_seconds, 10.0)]
    city = generate_snapshot(42, counts)
    for scenario in SCENARIOS:
        env = Environment(city, defaults(), scenario)
        state = env.initial()
        days = []
        for _ in range(3):
            day = fixed_rules(env, state).day
            metrics = measure(env, day)
            assert metrics.water_balance_residual_l == 0
            days.append(dict(day=day.state.day, outage=day.calendar.outage,
                             offer_l=day.calendar.offer_l, unmet_l=metrics.unmet_l,
                             dispatch_l=sum(t.litres for t in day.transfers),
                             municipal_closing_l=dict(day.state.stocks)["M1"]))
            state = day.state
        results["E1"][scenario] = days
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
