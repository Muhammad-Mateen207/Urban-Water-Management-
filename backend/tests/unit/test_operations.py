"""Operational contracts that the Phase 7 city consumes."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

import pytest
from fastapi.testclient import TestClient

from app import main
from app.persistence.runs import RunError, RunStore
from app.providers.role_provider import MockProvider


def store(tmp_path: Path) -> RunStore:
    return RunStore(tmp_path / "operations.sqlite")


def approval(run: dict, action: str = "approve", reason: str = "", changes=None):
    return {"review_id": run["review_id"],
            "plan_id": run["pending"]["plan"]["plan_id"],
            "expected_state_version": run["day"],
            "idempotency_key": "decision-" + run["review_id"],
            "action": action, "reason": reason, "changes": changes}


def test_snapshot_archive_and_metrics_survive_commit(tmp_path):
    db = store(tmp_path)
    run = db.create(arm="E3")
    before = db.snapshot(run["run_id"])
    assert len(before["households"]) == 100
    assert len(before["sources"]) == 6
    assert before["latest"] is None and before["day"] == 0
    assert [before["zones"][zone]["households"] for zone in ("E-9", "F-11", "I-8")] == [34, 33, 33]
    assert all(item["satisfaction"] == "not_run" for item in before["household_state"])
    candidate = db.propose(run["run_id"])
    db.decide(run["run_id"], **approval(candidate))
    after = db.snapshot(run["run_id"])
    assert after["day"] == after["state_version"] == 1
    assert len(after["latest"]["households"]) == 100
    assert after["latest"]["metrics"]["water_balance_residual_l"] == 0
    assert all(item["satisfaction"] != "not_run" for item in after["household_state"])
    assert sum(zone["unmet_l"] for zone in after["zones"].values()) == after[
        "metrics"]["unmet_l"]
    history = db.candidates(run["run_id"])
    assert len(history) == 1 and history[0]["status"] == "approved"
    assert history[0]["candidate"]["workflow"]["calls"][0]["evidence"]
    assert db.decisions(run["run_id"])[0]["action"] == "approve"


@pytest.mark.parametrize("arm", ("E1", "E2"))
def test_offline_baselines_use_same_review_and_execution_gate(tmp_path, arm):
    db = store(tmp_path)
    run = db.create(arm=arm, mode="offline")
    candidate = db.propose(run["run_id"])
    assert candidate["pending"]["plan"]["solver_status"] == "RULES"
    assert candidate["pending"]["workflow"]["requests_used"] == 0
    assert candidate["pending"]["workflow"]["review"]["feasible"]
    assert db.decide(run["run_id"], **approval(candidate))["status"] == "committed"
    assert db.snapshot(run["run_id"])["latest"]["mode"] == "offline"


def test_structured_modify_reoptimizes_without_early_commit(tmp_path):
    db = store(tmp_path)
    run = db.create(arm="E5")
    original = db.propose(run["run_id"])
    changed = {"allow_tanker": False, "municipal_cap_l_per_household": 40}
    decision = approval(original, "modify", "Reduce priced supply and public cap", changed)
    db.decide(run["run_id"], **decision)
    assert db.snapshot(run["run_id"])["day"] == 0
    revised = db.propose(run["run_id"])
    policy = revised["pending"]["workflow"]["policy"]
    assert policy["allow_tanker"] is False
    assert policy["municipal_cap_l_per_household"] == 40
    assert revised["review_id"] != original["review_id"]
    assert revised["pending"]["workflow"]["review"]["feasible"]
    assert db.candidates(run["run_id"])[0]["status"] == "modify"
    with pytest.raises(RunError, match="No current matching review"):
        db.decide(run["run_id"], **{**approval(original), "idempotency_key": "stale"})


def test_twelve_request_e5_revisits_household_specialist(tmp_path):
    db = store(tmp_path)
    run_id = db.create(arm="E5")["run_id"]
    candidate = db.propose(run_id, max_requests=12)
    trace = candidate["pending"]["workflow"]
    assert trace["status"] == "pending_review"
    assert trace["requests_used"] == 12 and trace["revisions"] == 2
    assert sum(call["role"] == "household" for call in trace["calls"]) == 3
    assert len(trace["negotiation"]) == 3
    assert all(round_["accepted_policy"] for round_ in trace["negotiation"])
    assert len([event for event in db.events(run_id)
                if event["kind"] == "revision_requested"]) == 2


def test_progress_is_visible_before_slow_role_finishes(tmp_path, monkeypatch):
    import app.persistence.runs as runs

    entered = Event()
    release = Event()

    class SlowMock(MockProvider):
        def generate(self, role, messages):
            if role == "household":
                entered.set()
                assert release.wait(10)
            return super().generate(role, messages)

    monkeypatch.setattr(runs, "MockProvider", SlowMock)
    db = store(tmp_path)
    run_id = db.create(arm="E4")["run_id"]
    db.start(run_id)
    with ThreadPoolExecutor(max_workers=1) as pool:
        task = pool.submit(db.finish, run_id)
        assert entered.wait(10)
        events = db.events(run_id)
        assert any(event["kind"] == "role_message" and
                   event["payload"]["from_role"] == "coordinator" for event in events)
        assert db.get(run_id)["status"] == "negotiating"
        assert db.get(run_id)["pending"] is None
        release.set()
        task.result(timeout=20)
    assert db.get(run_id)["status"] == "pending_review"


def test_pause_and_reset_block_new_work_and_old_review(tmp_path):
    db = store(tmp_path)
    run_id = db.create(arm="E3")["run_id"]
    assert db.pause(run_id)["paused"]
    with pytest.raises(RunError, match="not ready"):
        db.start(run_id)
    db.resume(run_id)
    candidate = db.propose(run_id)
    new_run = db.reset(run_id)
    assert new_run["run_id"] != run_id
    assert new_run["day"] == 0
    with pytest.raises(RunError, match="No current matching review"):
        db.decide(run_id, **approval(candidate))


def test_reset_changes_mode_and_preserves_old_run_audit(tmp_path):
    db = store(tmp_path)
    old = db.create(arm="E5", mode="mock")
    old_id = old["run_id"]
    db.propose(old_id, max_requests=6, max_revisions=0)
    before = db.candidates(old_id)
    with pytest.raises(RunError, match="Invalid run configuration"):
        db.reset(old_id, arm="E1", mode="mock")
    assert db.get(old_id)["status"] == "pending_review"
    new = db.reset(old_id, arm="E2", mode="offline", scenario="combined", seed=17)
    assert new["run_id"] != old_id
    assert (new["arm"], new["mode"], new["scenario"], new["seed"]) == (
        "E2", "offline", "combined", 17)
    reopened = RunStore(db.path)
    assert reopened.candidates(old_id) == before
    assert reopened.get(old_id)["status"] == "stopped"
    assert reopened.snapshot(new["run_id"])["state_version"] == 0


def test_api_exposes_versioned_run_and_rejects_cross_origin(tmp_path, monkeypatch):
    db = store(tmp_path)
    monkeypatch.setattr(main, "run_store", lambda: db)
    client = TestClient(main.app)
    rejected = client.post("/api/v1/runs", json={}, headers={"Origin": "https://elsewhere.test"})
    assert rejected.status_code == 403
    created = client.post("/api/v1/runs", json={"arm": "E3", "mode": "mock"})
    assert created.status_code == 200
    run_id = created.json()["run_id"]
    snapshot = client.get(f"/api/v1/runs/{run_id}/snapshot")
    assert snapshot.status_code == 200
    assert snapshot.json()["run_id"] == run_id
    assert len(snapshot.json()["households"]) == 100
    paused = client.post(f"/api/v1/runs/{run_id}/pause")
    assert paused.status_code == 200 and paused.json()["paused"]
    assert client.post(f"/api/v1/runs/{run_id}/step", json={}).status_code == 409


@pytest.mark.parametrize("arm", ["E1", "E2", "E3", "E4", "E5"])
def test_duration_history_and_projection(tmp_path, monkeypatch, arm):
    db = store(tmp_path)
    monkeypatch.setattr(main, "run_store", lambda: db)
    with TestClient(main.app) as client:
        path = "/api/v1/runs"
        config = {"arm": arm, "mode": "offline" if arm in ("E1", "E2") else "mock",
                  "duration": 1}
        assert client.post(path, json={**config, "duration": 0}).status_code == 422
        run_id = client.post(path, json=config).json()["run_id"]
        url = path + "/" + run_id
        assert client.get(url + "/trends").json() == []
        assert client.post(url + "/step", json={}).status_code == 202
        candidate = client.get(url).json()
        expected = candidate["pending"]["workflow"]["projected_metrics"]
        assert client.get(url + "/trends").json() == []
        assert client.post(url + "/decisions", json=approval(candidate)).status_code == 200
        assert client.get(url + "/trends").json() == [{"day": 1, "metrics": expected}]
        assert expected["water_balance_residual_l"] == 0
        assert client.post(url + "/step", json={}).status_code == 409
        assert client.get(path).json()[0]["day"] == 1
        assert client.get(path).json()[0]["duration"] == 1


def test_context_links_only_reference_prior_public_messages(tmp_path):
    db = store(tmp_path)
    run_id = db.create(arm="E5")["run_id"]
    db.propose(run_id)
    seen = {}
    active = None
    for event in db.events(run_id):
        data = event["payload"]
        if event["kind"] == "context_received":
            active = data["role"]
            assert data["task"] and data["tools"]
            for item in data["inputs"]:
                assert seen[item["message_id"]] == item["sender"]
            if active == "household":
                assert data["inputs"][0]["sender"] == "coordinator"
        elif event["kind"] == "agent_started":
            assert active == data["role"]
        elif event["kind"] == "role_message":
            assert active == data["from_role"]
            seen[data["message_id"]] = active
    assert len(set(seen.values())) == 6
