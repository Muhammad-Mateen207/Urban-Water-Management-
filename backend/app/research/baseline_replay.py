"""Run an observed offline E1 or E2 baseline cohort on a matched synthetic city."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import tomllib

from app.domain.water import defaults
from app.policies.baselines import fixed_rules, traditional_abm
from app.research.metrics import measure
from app.simulation.city import generate_snapshot
from app.simulation.daily import Environment, SCENARIOS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=("E1", "E2"), required=True)
    parser.add_argument("--scenario", choices=SCENARIOS, default="normal")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--days", type=int, default=7)
    args = parser.parse_args()
    if not 1 <= args.days <= 366 or not 0 <= args.seed < 2**31:
        parser.error("Require 1–366 days and a supported nonnegative seed")
    defaults_path = Path(__file__).resolve().parents[1] / "defaults.toml"
    counts = tomllib.loads(defaults_path.read_text())["city"]["households_by_zone"]
    city = generate_snapshot(args.seed, counts)
    settings = defaults()
    environment = Environment(city, settings, args.scenario)
    policy = {"E1": fixed_rules, "E2": traditional_abm}[args.arm]
    state = environment.initial()
    days = []
    for _ in range(args.days):
        result = policy(environment, state)
        days.append({
            "calendar": asdict(result.day.calendar),
            "policy_attempted": result.attempted,
            "policy_skipped": result.skipped,
            "transfers": [move.model_dump() for move in result.day.transfers],
            "metrics": asdict(measure(environment, result.day)),
            "households": {key: asdict(value) for key, value in result.day.households.items()},
            "ledger": {key: asdict(value) for key, value in result.day.ledger.items()},
            "source_revenue_paisa": result.day.revenue_paisa,
            "source_operating_cost_paisa": result.day.operating_cost_paisa,
            "closing_stocks_l": dict(result.day.state.stocks),
        })
        state = result.day.state
    print(json.dumps({
        "mode": "offline", "arm": args.arm, "seed": args.seed,
        "scenario": args.scenario, "days_requested": args.days,
        "city_dataset": city.dataset, "run_id": city.run_id,
        "settings": settings.model_dump(), "days": days,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
