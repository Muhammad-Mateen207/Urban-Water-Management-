"""Run a Phase 5 role-message slice on one synthetic day; never commit water."""

import argparse
import json
from pathlib import Path
import tomllib

from app.agents.slice import run_slice
from app.domain.water import defaults
from app.optimization.allocation import optimize
from app.providers.role_provider import GroqProvider, MockProvider
from app.simulation.city import generate_snapshot
from app.simulation.daily import Environment, SCENARIOS
from app.validation.plan import validate


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=("mock", "live"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scenario", choices=SCENARIOS, default="moderate")
    parser.add_argument("--max-requests", type=int, default=8)
    parser.add_argument("--roles", choices=("first3", "all"), default="first3")
    parser.add_argument("--min-interval-seconds", type=float)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not 0 <= args.seed < 2**31:
        parser.error("Seed must be a supported nonnegative integer")
    root = Path(__file__).resolve().parents[3]
    counts = tomllib.loads((root / "backend/app/defaults.toml").read_text(encoding="utf-8"))[
        "city"]["households_by_zone"]
    city = generate_snapshot(args.seed, counts)
    environment = Environment(city, defaults(), args.scenario)
    provider = MockProvider() if args.mode == "mock" else GroqProvider()
    state = environment.initial()
    solved = optimize(environment, state) if args.roles == "all" else None
    review = validate(environment, state, solved.plan) if solved and solved.plan else None
    if args.roles == "all" and (review is None or not review.feasible):
        parser.error("Six-role fixture requires a feasible independently reviewed projection")
    try:
        interval = (35 if args.mode == "live" and args.roles == "all" else 0)
        if args.min_interval_seconds is not None:
            interval = args.min_interval_seconds
        trace = run_slice(environment, state, provider,
                          max_requests=args.max_requests,
                          include_all=args.roles == "all", review=review,
                          min_interval_seconds=interval)
    except ValueError as error:
        parser.error(str(error))
    if solved is not None:
        trace["reviewed_projection"] = {
            "plan_id": solved.plan.plan_id, "solver_status": solved.status,
            "feasible": review.feasible, "executed": False}
    content = json.dumps(trace, sort_keys=True, indent=2)
    if args.out:
        destination = args.out.resolve()
        output_root = (root / "experiments/outputs").resolve()
        if not destination.is_relative_to(output_root):
            parser.error("Output must be under experiments/outputs")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content + "\n", encoding="utf-8")
        print(json.dumps({"mode": args.mode, "status": trace["status"],
                          "requests_used": trace["requests_used"],
                          "error": trace["error"], "output": str(destination)}))
    else:
        print(content)
    return 0 if trace["status"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
