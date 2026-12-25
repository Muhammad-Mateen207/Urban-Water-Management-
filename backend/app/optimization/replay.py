"""Solve and independently review one offline candidate without committing it."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import tomllib

from app.domain.water import defaults
from app.optimization.allocation import Policy, optimize
from app.research.metrics import measure
from app.simulation.city import generate_snapshot
from app.simulation.daily import Environment, SCENARIOS
from app.validation.plan import validate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scenario", choices=SCENARIOS, default="normal")
    parser.add_argument("--max-seconds", type=float, default=5)
    parser.add_argument("--minimum-consumed-l", type=int, default=0)
    args = parser.parse_args()
    if not 0 <= args.seed < 2**31:
        parser.error("Seed is out of range")
    policy = Policy(max_seconds=args.max_seconds,
                    minimum_consumed_l=args.minimum_consumed_l)
    defaults_path = Path(__file__).resolve().parents[1] / "defaults.toml"
    counts = tomllib.loads(defaults_path.read_text())["city"]["households_by_zone"]
    environment = Environment(generate_snapshot(args.seed, counts), defaults(), args.scenario)
    state = environment.initial()
    result = optimize(environment, state, policy)
    review = validate(environment, state, result.plan) if result.plan else None
    output = {
        "mode": "offline candidate", "seed": args.seed, "scenario": args.scenario,
        "policy": policy.model_dump(), "settings": environment.settings.model_dump(),
        "status": result.status, "objective": result.objective,
        "best_bound": result.best_bound, "wall_time_seconds": result.wall_time_seconds,
        "plan": result.plan.model_dump() if result.plan else None,
        "review": {"feasible": review.feasible, "reason": review.reason} if review else None,
        "projected_metrics": asdict(measure(environment, review.projected))
        if review and review.feasible and review.projected else None,
    }
    print(json.dumps(output, sort_keys=True))


if __name__ == "__main__":
    main()
