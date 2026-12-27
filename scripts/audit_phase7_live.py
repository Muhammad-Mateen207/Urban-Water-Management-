"""One capped, opt-in two-day live E5 audit using the local Free-plan key.

Stops on quota, invalid output, fallback or infeasible review. Successful
candidate approval is an automated audit-only protocol, never human review.
All detailed traces stay in ignored local outputs; no credential is printed.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
from uuid import uuid4

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import main  # noqa: E402
from app.persistence.runs import RunStore  # noqa: E402
from app.providers.role_provider import DEFAULT_MODEL  # noqa: E402

OUTPUT = ROOT / "experiments/outputs/phase7-audit"
MODEL = os.getenv("GROQ_MODEL") or DEFAULT_MODEL


def request(client: TestClient, method: str, path: str, body: dict | None = None,
            expected: int = 200) -> dict | list:
    response = client.request(method, path, json=body)
    if response.status_code != expected:
        raise RuntimeError(f"{method} {path} returned HTTP {response.status_code}")
    return response.json()


def main_audit() -> None:
    if not os.getenv("GROQ_API_KEY"):
        print(json.dumps({"status": "blocked", "reason": "missing_free_plan_key"}))
        return
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if (OUTPUT / "live-e5-v1.sqlite").exists() or (OUTPUT / "live-e5-v1.json").exists():
        raise FileExistsError("Phase 7 v1 live audit evidence already exists; preserve it")
    store = RunStore(OUTPUT / "live-e5-v1.sqlite")
    main.run_store = lambda: store
    outcome = {"protocol": "automated audit-only approval, not human review",
               "model": MODEL, "mode": "live", "scenario": "moderate", "seed": 42,
               "request_cap_per_day": 10, "revision_cap_per_day": 2,
               "days": [], "status": "started"}
    with TestClient(main.app) as client:
        created = request(client, "POST", "/api/v1/runs", {
            "arm": "E5", "mode": "live", "scenario": "moderate", "seed": 42})
        run_id = created["run_id"]
        outcome["run_id"] = run_id
        print(json.dumps({"run_id": run_id, "day": 0, "status": "created",
                          "model": MODEL}), flush=True)
        for day_number in (1, 2):
            before = request(client, "GET", f"/api/v1/runs/{run_id}/snapshot")
            assert before["day"] == day_number - 1
            print(json.dumps({"day": day_number, "status": "starting_live_roles"}),
                  flush=True)
            request(client, "POST", f"/api/v1/runs/{run_id}/step",
                    {"max_requests": 10, "max_revisions": 2}, expected=202)
            pending = request(client, "GET", f"/api/v1/runs/{run_id}")
            events = request(client, "GET", f"/api/v1/runs/{run_id}/events")
            candidate = pending.get("pending")
            if candidate is None:
                outcome["status"] = "failed_without_candidate"
                outcome["days"].append({"day": day_number, "run_status": pending["status"],
                                        "events": events})
                break
            workflow = candidate["workflow"]
            calls = workflow["calls"]
            messages = workflow["messages"]
            complete = (workflow["status"] == "pending_review" and
                        workflow["provider_mode"] == "live" and
                        workflow["review"]["feasible"] and
                        {message["from_role"] for message in messages} == {
                            "coordinator", "household", "tanker", "government",
                            "community", "fairness"} and
                        all(call["provider_status"] == "live" for call in calls))
            record = {"day": day_number, "candidate": candidate,
                      "events_before_decision": events,
                      "stocks_unchanged_before_review": request(
                          client, "GET", f"/api/v1/runs/{run_id}/snapshot")["stocks"]
                      == before["stocks"], "fully_live": complete}
            outcome["days"].append(record)
            print(json.dumps({"day": day_number, "workflow_status": workflow["status"],
                              "error": workflow.get("error"),
                              "requests_used": workflow["requests_used"],
                              "live_roles": sorted({message["from_role"] for message
                                                    in messages}),
                              "fully_live": complete,
                              "http_statuses": [call.get("http_status") for call in calls
                                                if call.get("http_status")]}), flush=True)
            if not complete or not record["stocks_unchanged_before_review"]:
                outcome["status"] = "incomplete_live_e5"
                break
            decision = {"review_id": pending["review_id"],
                        "plan_id": candidate["plan"]["plan_id"],
                        "expected_state_version": day_number - 1,
                        "idempotency_key": uuid4().hex,
                        "action": "approve", "reason": ""}
            record["decision"] = request(client, "POST",
                                         f"/api/v1/runs/{run_id}/decisions", decision)
            executed = request(client, "GET",
                               f"/api/v1/runs/{run_id}/days/{day_number}")
            record["executed"] = executed
            assert executed["metrics"]["water_balance_residual_l"] == 0
            assert len(executed["households"]) == 100
            assert request(client, "GET", f"/api/v1/runs/{run_id}")["day"] == day_number
            print(json.dumps({"day": day_number, "status": "audit_approved",
                              "unmet_l": executed["metrics"]["unmet_l"],
                              "balance_residual_l": 0}), flush=True)
        else:
            outcome["status"] = "two_live_days_completed"
        outcome["events_final"] = request(client, "GET",
                                          f"/api/v1/runs/{run_id}/events")
    (OUTPUT / "live-e5-v1.json").write_text(json.dumps(outcome, indent=2),
                                            encoding="utf-8")
    print(json.dumps({"final_status": outcome["status"],
                      "committed_days": sum("executed" in day for day in outcome["days"]),
                      "trace": str((OUTPUT / "live-e5-v1.json").relative_to(ROOT))}),
          flush=True)


if __name__ == "__main__":
    main_audit()
