"""Seed-level descriptions. No pooling households, days or provider modes as replicates."""
from collections import Counter
from itertools import combinations
from statistics import mean, median, stdev
from math import ceil

# Two-sided 95% Student t, df 1..29. Report intervals only for >= 5 matched seeds.
T95 = (0, 12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262,
       2.228, 2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093,
       2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045)


def describe(values):
    n = len(values)
    avg = mean(values) if n else None
    sd = stdev(values) if n > 1 else None
    margin = T95[n-1]*sd/(n**0.5) if n >= 5 else None
    return dict(n=n, mean=avg, sd=sd, interval=[avg-margin, avg+margin]
                if margin is not None else None)


def average(values):
    valid = [v for v in values if v is not None]
    return mean(valid) if valid else None


def compare(cfg, rows):
    groups, pairs = [], []
    complete = {}
    for scenario in cfg["scenarios"]:
        for arm in cfg["arms"]:
            data = [r for r in rows if r["scenario"] == scenario and r["arm"] == arm]
            runs = {}
            for seed in cfg["seeds"]:
                days = [r["metrics"] for r in data if r["seed"] == seed and r["status"] == "accepted"]
                if len(days) == cfg["days"]:
                    runs[seed] = {k: average([d[k] for d in days]) for k in days[0]
                                  if not isinstance(days[0][k], dict)}
            complete[arm] = runs
            group = dict(scenario=scenario, arm=arm, mode="offline" if arm in ("E1","E2","E6")
                         else cfg["provider"], completed=len(runs), planned=len(cfg["seeds"]),
                         attempted=len(data), failures=sum(r["status"] in ("failed","rejected","interrupted")
                                                           for r in data),
                         fallbacks=sum(r["fallback"] for r in data),
                         statuses=dict(Counter(s["status"] for r in data for s in r["solves"])),
                         unmet=describe([d["unmet_l"] for d in runs.values()]),
                         burden=describe([d["affordability_fraction"] for d in runs.values()]),
                         daily=[average([r["metrics"]["unmet_l"] for r in data
                                         if r["day"] == day and r["seed"] in runs])
                                for day in range(1, cfg["days"]+1)])
            for key in ("unmet_fraction","access_gini","satisfaction_gap","expenditure_paisa",
                        "tanker_capacity_utilization","tanker_efficiency","community_use_fraction",
                        "community_capacity_utilization","physical_loss_l"):
                values = [r[key] for r in runs.values() if r[key] is not None]
                group[key] = average(values)
                group[key+"_n"] = len(values)
            for key in ("calls","valid","invalid","messages","provider_errors","solver_errors",
                        "revisions","tokens_in","tokens_out","cost","latency_ms","compute_ms","wait_ms"):
                values = [r[key] for r in data if r["calls"] or key in ("compute_ms","wait_ms",
                                                                        "solver_errors")]
                group[key] = sum(values) if values and None not in values else None
            equity = [e for r in data for e in r.get("equity", [])]
            group["equity_checks"] = len(equity)
            group["equity_changes"] = sum(e["applied"] for e in equity)
            group["overrides"] = sum(bool((r.get("supervision") or {}).get("override")) for r in data)
            group["solver_ms"] = sum(s["wall_time_seconds"]*1000 for r in data for s in r["solves"])
            times = sorted(ms for r in data for ms in r.get("response_times", []))
            group["latency_sample"] = len(times)
            group["latency_median_ms"] = median(times) if times else None
            group["latency_p95_ms"] = times[ceil(.95*len(times))-1] if times else None
            group["completion_rate"] = len(runs)/len(cfg["seeds"])
            group["failure_rate"] = group["failures"]/len(data) if data else None
            group["fallback_rate"] = group["fallbacks"]/len(data) if group["calls"] else None
            group["valid_rate"] = group["valid"]/group["calls"] if group["calls"] else None
            groups.append(group)
        for a,b in combinations(sorted(cfg["arms"]), 2):
            seeds = sorted(complete[a].keys() & complete[b].keys())
            for metric in ("unmet_l","affordability_fraction"):
                diff = [complete[b][seed][metric]-complete[a][seed][metric] for seed in seeds]
                stats = describe(diff)
                pairs.append(dict(scenario=scenario, contrast=b+" − "+a, metric=metric, seeds=seeds,
                                  **stats, dz=stats["mean"]/stats["sd"] if stats["sd"] and len(seeds)>=5 else None))
    return dict(groups=groups, pairs=pairs)
