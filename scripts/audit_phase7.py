"""Reproducible Phase 7 API audit pilot; no Phase 8 experiment runner.

Runs isolated synthetic, test-approved days through FastAPI's actual routes.
The review protocol here is automated verification, not human approval or
research evidence that an arm outperforms another.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
import sys
from time import monotonic, sleep
from uuid import uuid4

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import main  # noqa: E402
from app.persistence.runs import RunStore  # noqa: E402

OUTPUT = ROOT / "experiments/outputs/phase7-audit"
ARMS = ("E1", "E2", "E3", "E4", "E5")
BLOCKS = (("moderate", 42), ("moderate", 17), ("combined", 42),
          ("combined", 17))


def api(client: TestClient, method: str, path: str, *, status: int = 200,
        body: dict | None = None) -> dict | list:
    response = client.request(method, path, json=body)
    if response.status_code != status:
        raise AssertionError(f"{method} {path}: {response.status_code} "
                             f"(expected {status}); {response.text[:200]}")
    return response.json()


def wait_review(client: TestClient, run_id: str) -> dict:
    deadline = monotonic() + 60
    while monotonic() < deadline:
        run = api(client, "GET", f"/api/v1/runs/{run_id}")
        if run["pending"] or run["status"] == "failed":
            return run
        sleep(0.05)
    raise AssertionError(f"Timed out awaiting review for {run_id}")


def balance(day: dict) -> None:
    system = day["system"]
    assert system["opening"] + system["external"] == (
        system["closing"] + system["consumed"] + system["loss"] +
        system["outflow"])
    for ledger in day["ledger"].values():
        assert ledger["opening"] + ledger["external"] + ledger["transfer_in"] == (
            ledger["closing"] + ledger["consumed"] + ledger["loss"] +
            ledger["transfer_out"] + ledger["outflow"])


def main_audit() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if (OUTPUT / "matched-api-v1.sqlite").exists() or (OUTPUT / "matched-api-v1.json").exists():
        raise FileExistsError("Phase 7 v1 audit evidence already exists; preserve it")
    store = RunStore(OUTPUT / "matched-api-v1.sqlite")
    main.run_store = lambda: store
    rows: list[dict] = []
    raw: list[dict] = []
    matched: dict[tuple[str, int], dict[int, dict]] = {}

    with TestClient(main.app) as client:
        capabilities = api(client, "GET", "/api/v1/config/capabilities")
        assert tuple(capabilities["arms"]) == ARMS
        for scenario, seed in BLOCKS:
            opening_stocks = None
            matched_days: dict[int, dict] = {}
            for arm in ARMS:
                mode = "offline" if arm in ("E1", "E2") else "mock"
                created = api(client, "POST", "/api/v1/runs",
                              body={"scenario": scenario, "seed": seed,
                                    "arm": arm, "mode": mode})
                run_id = created["run_id"]
                initial = api(client, "GET", f"/api/v1/runs/{run_id}/snapshot")
                assert initial["day"] == initial["state_version"] == 0
                assert len(initial["households"]) == len(initial["household_state"]) == 100
                assert {zone: record["households"] for zone, record in
                        initial["zones"].items()} == {"E-9": 34, "F-11": 33, "I-8": 33}
                assert len(initial["sources"]) == 6
                if opening_stocks is None:
                    opening_stocks = initial["stocks"]
                else:
                    assert initial["stocks"] == opening_stocks

                records = []
                for target_day in (1, 2):
                    before = api(client, "GET", f"/api/v1/runs/{run_id}/snapshot")
                    api(client, "POST", f"/api/v1/runs/{run_id}/step", status=202,
                        body={"max_requests": 12, "max_revisions": 2})
                    pending = wait_review(client, run_id)
                    assert pending["day"] == target_day - 1
                    assert pending["pending"] is not None
                    workflow = pending["pending"]["workflow"]
                    assert workflow["review"]["feasible"] is True
                    assert pending["pending"]["plan"] is not None
                    assert api(client, "GET", f"/api/v1/runs/{run_id}/snapshot")[
                        "stocks"] == before["stocks"]
                    api(client, "POST", f"/api/v1/runs/{run_id}/step", status=409,
                        body={"max_requests": 12, "max_revisions": 2})

                    decision = {"review_id": pending["review_id"],
                                "plan_id": pending["pending"]["plan"]["plan_id"],
                                "expected_state_version": target_day - 1,
                                "idempotency_key": uuid4().hex,
                                "action": "approve", "reason": ""}
                    endpoint = f"/api/v1/runs/{run_id}/decisions"
                    approved = api(client, "POST", endpoint, body=decision)
                    assert approved == api(client, "POST", endpoint, body=decision)
                    api(client, "POST", endpoint, status=409,
                        body={**decision, "idempotency_key": uuid4().hex})
                    day = api(client, "GET", f"/api/v1/runs/{run_id}/days/{target_day}")
                    snapshot = api(client, "GET", f"/api/v1/runs/{run_id}/snapshot")
                    assert snapshot["day"] == snapshot["state_version"] == target_day
                    assert snapshot["latest"] == day
                    assert len(day["households"]) == 100
                    balance(day)
                    assert day["metrics"]["water_balance_residual_l"] == 0
                    assert sum(zone["unmet_l"] for zone in snapshot["zones"].values()) == (
                        day["metrics"]["unmet_l"])
                    assert sum(h["spent_paisa"] for h in day["households"].values()) == (
                        day["metrics"]["expenditure_paisa"])
                    assert sum(h["unmet_l"] for h in day["households"].values()) == (
                        day["metrics"]["unmet_l"])
                    assert sum(h["consumed_l"] for h in day["households"].values()) == (
                        day["system"]["consumed"])
                    if target_day not in matched_days:
                        matched_days[target_day] = day["calendar"]
                    else:
                        assert day["calendar"] == matched_days[target_day]

                    records.append({"day": target_day, "candidate": pending["pending"],
                                    "approved": approved, "executed": day,
                                    "snapshot": snapshot})
                    rows.append({"scenario": scenario, "seed": seed, "arm": arm,
                                 "mode": mode, "run_id": run_id, "day": target_day,
                                 "workflow_status": workflow["status"],
                                 "provider_mode": workflow["provider_mode"],
                                 "solver_status": pending["pending"]["plan"]["solver_status"],
                                 "requests_used": workflow["requests_used"],
                                 "revisions": workflow["revisions"],
                                 "transfers": len(day["transfers"]),
                                 "unmet_l": day["metrics"]["unmet_l"],
                                 "expenditure_paisa": day["metrics"]["expenditure_paisa"],
                                 "balance_residual_l": day["metrics"]["water_balance_residual_l"]})

                events = api(client, "GET", f"/api/v1/runs/{run_id}/events")
                commits = [event for event in events if event["kind"] == "plan_committed"]
                assert len(commits) == 2
                assert [event["sequence"] for event in events] == sorted(
                    event["sequence"] for event in events)
                assert all(event["run_id"] == run_id and event["timestamp"]
                           and event["state_version"] >= 0 for event in events)
                assert len(api(client, "GET", f"/api/v1/runs/{run_id}/candidates")) == 2
                assert len(api(client, "GET", f"/api/v1/runs/{run_id}/decisions")) == 2
                raw.append({"config": {"scenario": scenario, "seed": seed,
                                       "arm": arm, "mode": mode},
                            "run_id": run_id, "records": records,
                            "events": events})
            matched[(scenario, seed)] = matched_days

    (OUTPUT / "matched-api-v1.json").write_text(json.dumps({
        "protocol": "automated audit-only approval; synthetic inputs; mock AI; not human review",
        "blocks": raw}, indent=2), encoding="utf-8")
    summary = ROOT / "docs/phase7-audit-matched-v1.csv"
    with summary.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"blocks": len(BLOCKS), "runs": len(raw), "days": len(rows),
                      "arms": ARMS, "all_balances_zero": True,
                      "all_matched_calendars": True,
                      "statuses": {status: sum(row["workflow_status"] == status
                                       for row in rows)
                                   for status in sorted({row["workflow_status"]
                                                         for row in rows})},
                      "summary": str(summary.relative_to(ROOT)),
                      "raw": str((OUTPUT / "matched-api-v1.json").relative_to(ROOT))}))


if __name__ == "__main__":
    main_audit()
