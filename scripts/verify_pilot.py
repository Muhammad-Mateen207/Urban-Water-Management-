"""Offline integrity checks for complete pilot-v1 archives. No server or provider needed."""
from argparse import ArgumentParser
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from math import isclose
from pathlib import Path
from statistics import mean, median
from zipfile import ZipFile


def require(condition, label):
    if not condition:
        raise ValueError(label)


def check_water(account):
    return (account["opening"] + account["external"] + account["transfer_in"]
            == account["closing"] + account["consumed"] + account["transfer_out"]
            + account["loss"] + account["outflow"])


def checked(path):
    with ZipFile(path) as archive:
        def get(name):
            return json.loads(archive.read(name))

        def table(name):
            return csv.DictReader(StringIO(archive.read("raw/" + name + ".csv").decode()))

        hashes = get("checksums.json")["sha256"]
        require(set(archive.namelist()) == set(hashes) | {"checksums.json"}, "file list")
        for name, checksum in hashes.items():
            require(sha256(archive.read(name)).hexdigest() == checksum, name)
        info = get("manifest.json")
        require(info["status"] == "complete", "requires a complete pilot, retain partial archives separately")
        cfg = info["manifest"]["config"]
        homes = get("raw/populations.json")
        calendar = {(b["scenario"], b["seed"]): b for b in info["manifest"]["blocks"]}
        results, plans, prior = {}, {}, {}
        comparisons = get("derived/comparison.json")
        unmet, spending = {}, {}
        solvers, times = Counter(), []
        days = list(table("daily"))
        expected = len(cfg["scenarios"]) * len(cfg["seeds"]) * len(cfg["arms"]) * cfg["days"]
        require(len(days) == expected == info["resolved"], "arm-day count")
        for index, row in enumerate(days):
            item = get(f"raw/attempt-{index}.json")
            require(item["key"] == index == int(row["key"]) and item["status"] == "accepted"
                    and row["batch"] == info["id"], "record identity")
            scenario, seed, arm, day = (item[k] for k in ("scenario", "seed", "arm", "day"))
            block = calendar[scenario, seed]
            run = (scenario, seed, arm)
            require(arm in cfg["arms"] and 1 <= day <= cfg["days"], "coordinates")
            require(day == len(unmet.get(run, [])) + 1, "chronology")
            start = item["opening"]
            if day == 1:
                opening = json.dumps(start["stocks"], separators=(",", ":")).encode()
                require(sha256(opening).hexdigest() == block["opening"], "opening hash")
            else:
                require(prior[run] == start, "stock continuity")
            require(start["context_id"] == block["initial"], "initial context")
            projection = item["projection"]
            prior[run] = projection["state"]
            require(block["calendar"][day - 1] == item["calendar"] == projection["calendar"], "shock")
            require(check_water(projection["system"]), "system conservation")
            require(len(projection["ledger"]) == 106, "account count")
            for account, ledger in projection["ledger"].items():
                require(check_water(ledger), "account conservation")
                require(dict(start["stocks"])[account] == ledger["opening"], "opening stock")
                require(dict(prior[run]["stocks"])[account] == ledger["closing"] >= 0, "closing stock")
            pop = homes[str(seed)]
            outcomes = projection["households"]
            require(len(outcomes) == 100 and outcomes.keys() == pop.keys(), "population")
            for home, result in outcomes.items():
                profile = pop[home]
                need = profile["occupants"] * profile["essential_l_per_person"]
                require(result["demand_l"] == need == result["consumed_l"] + result["unmet_l"], "need")
                require(0 <= result["spent_paisa"] <= profile["water_budget_paisa"], "budget")
            short = sum(h["unmet_l"] for h in outcomes.values())
            burden = sum(h["spent_paisa"] for h in outcomes.values()) / sum(
                h["daily_income_paisa"] for h in pop.values())
            require(short == int(row["unmet_l"]) == projection["metrics"]["unmet_l"], "shortage total")
            require(isclose(burden, float(row["affordability_fraction"])), "burden")
            unmet.setdefault(run, []).append(short)
            spending.setdefault(run, []).append(burden)
            results[index] = projection
            plans[index] = item["workflow"]["plan"]
            require(plans[index]["transfers"] == projection["transfers"], "delivery schedule")
            for event in item["events"]:
                if event["kind"] == "optimizer_result":
                    solvers[event["payload"]["status"]] += 1
                    times.append(event["payload"]["wall_time_seconds"])
        require(sum(1 for _ in table("households")) == 100 * expected, "household CSV")
        require(sum(1 for _ in table("sources")) == 6 * expected, "source CSV")
        for group in comparisons["groups"]:
            for name, data in (("unmet", unmet), ("burden", spending)):
                values = [mean(data[group["scenario"], seed, group["arm"]]) for seed in cfg["seeds"]]
                require(isclose(group[name]["mean"], mean(values)), "seed mean")
        print(json.dumps(dict(batch=info["id"], files=len(hashes), days=len(days),
                              balances=len(days)*106, solves=solvers,
                              median_s=median(times) if times else None,
                              max_s=max(times, default=None))))
        return cfg, calendar, results, plans


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=Path)
    parser.add_argument("--repeat", type=Path)
    args = parser.parse_args()
    cfg, calendar, results, plans = checked(args.pilot)
    if args.repeat:
        cfg2, calendar2, results2, plans2 = checked(args.repeat)
        require(cfg == cfg2 and calendar == calendar2, "different inputs")
        differences = [i for i in results if results[i] != results2[i]]
        plan_changes = [i for i in plans if plans[i] != plans2[i]]
        print(json.dumps(dict(changed_projections=differences, changed_plans=plan_changes)))
        require(not differences and not plan_changes, "repeatability difference, inspect both archives")


if __name__ == "__main__":
    main()
