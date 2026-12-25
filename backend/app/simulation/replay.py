"""Reproduce a local numerical fixture and print its complete audit as JSON."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import tomllib

from app.domain.water import Settings, Transfer, defaults
from app.simulation.city import Record, generate_snapshot
from app.simulation.daily import Environment, SCENARIOS


class Fixture(Record):
    days: tuple[tuple[Transfer, ...], ...]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--scenario", choices=SCENARIOS, default="normal")
    parser.add_argument("--fixture", type=Path, help="Ordered transfer lists by day")
    parser.add_argument("--settings", type=Path, help="Optional validated source settings JSON")
    args = parser.parse_args()
    if not 1 <= args.days <= 366 or not 0 <= args.seed < 2**31:
        parser.error("Require 1–366 days and a supported nonnegative seed")
    settings = Settings.model_validate_json(args.settings.read_bytes()) if args.settings else defaults()
    schedule = Fixture.model_validate_json(args.fixture.read_bytes()).days if args.fixture else ()
    if len(schedule) > args.days:
        parser.error("Fixture is longer than the run")
    path = Path(__file__).resolve().parents[1] / "defaults.toml"
    counts = tomllib.loads(path.read_text())["city"]["households_by_zone"]
    city = generate_snapshot(args.seed, counts)
    env = Environment(city, settings, args.scenario)
    state = env.initial()
    audit = []
    for i in range(args.days):
        result = env.step(state, schedule[i] if i < len(schedule) else ())
        record = asdict(result)
        record["transfers"] = [move.model_dump() for move in result.transfers]
        audit.append(record)
        state = result.state
    print(json.dumps({"model": "water-v1", "mode": "offline numerical fixture",
                      "city": city.model_dump(), "scenario": args.scenario,
                      "settings": settings.model_dump(), "days": audit}, sort_keys=True))


if __name__ == "__main__":
    main()
