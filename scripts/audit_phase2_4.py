"""Reproduce the Phase 2–4 offline audit cohort and save raw local records."""

import csv
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.domain.water import defaults  # noqa: E402
from app.optimization.allocation import optimize  # noqa: E402
from app.policies.baselines import fixed_rules, traditional_abm  # noqa: E402
from app.research.metrics import measure  # noqa: E402
from app.simulation.city import generate_snapshot  # noqa: E402
from app.simulation.daily import Environment, SCENARIOS  # noqa: E402
from app.validation.plan import validate  # noqa: E402

SEEDS = (17, 42, 99)
HORIZON = 7
OUTPUT = ROOT / "experiments/outputs/phase2-4-audit"


def save(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, sort_keys=True, indent=2), encoding="utf-8")


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    config = tomllib.loads((ROOT / "backend/app/defaults.toml").read_text(encoding="utf-8"))
    settings = defaults()
    summaries = []
    optimizer_rows = []
    for scenario in SCENARIOS:
        for seed in SEEDS:
            city = generate_snapshot(seed, config["city"]["households_by_zone"])
            calendars = []
            for arm, policy in (("E1", fixed_rules), ("E2", traditional_abm)):
                environment = Environment(city, settings, scenario)
                state = environment.initial()
                days = []
                for _ in range(HORIZON):
                    executed = policy(environment, state)
                    day = executed.day
                    metrics = measure(environment, day)
                    if (metrics.water_balance_residual_l or
                            any(metrics.account_balance_residual_l.values())):
                        raise ArithmeticError(f"{scenario}/{seed}/{arm}/day-{day.state.day}")
                    days.append({
                        "calendar": asdict(day.calendar),
                        "metrics": asdict(metrics),
                        "transfers": [transfer.model_dump() for transfer in day.transfers],
                        "households": {key: asdict(value) for key, value in day.households.items()},
                        "ledger": {key: asdict(value) for key, value in day.ledger.items()},
                        "closing_stocks_l": dict(day.state.stocks),
                        "policy_attempted": executed.attempted,
                        "policy_skipped": executed.skipped,
                    })
                    state = day.state
                if not calendars:
                    calendars = [entry["calendar"] for entry in days]
                elif calendars != [entry["calendar"] for entry in days]:
                    raise AssertionError("Matched arms received different scenario events")
                save(OUTPUT / f"{scenario}-{seed}-{arm}.json", {
                    "mode": "offline", "scenario": scenario, "seed": seed, "arm": arm,
                    "settings": settings.model_dump(), "city_dataset": city.dataset,
                    "households": [home.model_dump() for home in city.households],
                    "days": days,
                })
                summaries.append({
                    "scenario": scenario, "seed": seed, "arm": arm, "days": HORIZON,
                    "demand_l": sum(entry["metrics"]["essential_demand_l"] for entry in days),
                    "unmet_l": sum(entry["metrics"]["unmet_l"] for entry in days),
                    "expenditure_paisa": sum(entry["metrics"]["expenditure_paisa"] for entry in days),
                    "tanker_delivered_l": sum(entry["metrics"]["tanker_delivered_l"] for entry in days),
                    "community_withdrawal_l": sum(entry["metrics"]["community_withdrawal_l"] for entry in days),
                    "physical_loss_l": sum(entry["metrics"]["physical_loss_l"] for entry in days),
                    "max_abs_balance_residual_l": max(abs(entry["metrics"]["water_balance_residual_l"])
                                                     for entry in days),
                })
            environment = Environment(city, settings, scenario)
            state = environment.initial()
            solved = optimize(environment, state)
            reviewed = validate(environment, state, solved.plan) if solved.plan else None
            if (solved.plan is None or reviewed is None or not reviewed.feasible or
                    reviewed.projected is None or reviewed.projected.system.residual()):
                raise AssertionError(f"Optimizer candidate failed review: {scenario}/{seed}")
            optimizer_rows.append({
                "scenario": scenario, "seed": seed, "status": solved.status,
                "wall_time_seconds": solved.wall_time_seconds,
                "transfers": len(solved.plan.transfers) if solved.plan else 0,
                "review_feasible": reviewed.feasible if reviewed else False,
                "balance_residual_l": reviewed.projected.system.residual()
                if reviewed and reviewed.projected else "",
                "unmet_l": measure(environment, reviewed.projected).unmet_l
                if reviewed and reviewed.projected else "",
            })
    write_csv(OUTPUT / "baseline-summary.csv", summaries)
    write_csv(OUTPUT / "optimizer-summary.csv", optimizer_rows)
    source_files = [
        ROOT / path for path in (
            "backend/app/simulation/city.py", "backend/app/simulation/daily.py",
            "backend/app/policies/baselines.py", "backend/app/research/metrics.py",
            "backend/app/optimization/allocation.py", "backend/app/validation/plan.py",
        )
    ]
    save(OUTPUT / "manifest.json", {
        "mode": "offline verification cohort", "seeds": SEEDS, "scenario_families": SCENARIOS,
        "days_per_baseline_run": HORIZON, "settings": settings.model_dump(),
        "code_sha256": {str(path.relative_to(ROOT)): sha256(path.read_bytes()).hexdigest()
                        for path in source_files},
        "lock_sha256": sha256((ROOT / "backend/uv.lock").read_bytes()).hexdigest(),
    })
    print(f"{len(summaries)} baseline runs and {len(optimizer_rows)} optimizer reviews")
    print(OUTPUT)


if __name__ == "__main__":
    main()
