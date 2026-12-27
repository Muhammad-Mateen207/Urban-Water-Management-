"""Phase 6 end-to-end review, conservation, replay and failure gates."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json

import pytest

from app.domain.water import defaults
from app.optimization.allocation import Policy, optimize
from app.orchestration.workflow import prepare
from app.persistence.runs import RunError, RunStore
from app.providers.role_provider import MockProvider, ProviderFailure
from app.simulation.city import generate_snapshot
from app.simulation.daily import Environment
from app.validation.plan import validate


def store(tmp_path: Path) -> RunStore:
    return RunStore(tmp_path / "runs.sqlite")


def decision(run: dict, action: str, key: str, reason: str = "") -> dict:
    return dict(review_id=run["review_id"], plan_id=run["pending"]["plan"]["plan_id"],
                expected_state_version=run["day"], idempotency_key=key,
                action=action, reason=reason)


@pytest.mark.parametrize("arm,requests,revisions", [
    ("E3", 1, 0), ("E4", 6, 0), ("E5", 10, 2),
])
def test_graph_arms_produce_reviewed_uncommitted_candidate(tmp_path, arm, requests, revisions):
    db = store(tmp_path)
    run = db.create(arm=arm)
    proposed = db.propose(run["run_id"])
    trace = proposed["pending"]["workflow"]
    assert trace["requests_used"] == requests
    assert trace["revisions"] == revisions
    assert len(trace["calls"]) == requests
    assert trace["review"]["feasible"] is True
    assert trace["review"]["balance_residual_l"] == 0
    assert proposed["day"] == 0
    assert db.events(run["run_id"])[-1]["kind"] == "candidate_reviewed"
    assert not db.events(run["run_id"])[-1]["payload"].get("transfers")


def test_approval_is_atomic_idempotent_and_replayable(tmp_path):
    db = store(tmp_path)
    run = db.create(arm="E3")
    proposed = db.propose(run["run_id"])
    request = decision(proposed, "approve", "approval-1")
    first = db.decide(run["run_id"], **request)
    assert first == db.decide(run["run_id"], **request)
    assert first["day"] == 1
    assert db.get(run["run_id"])["day"] == 1
    executed = db.day(run["run_id"], 1)
    assert executed["system"]["opening"] + executed["system"]["external"] == (
        executed["system"]["closing"] + executed["system"]["consumed"] +
        executed["system"]["loss"] + executed["system"]["outflow"])
    assert len([event for event in db.events(run["run_id"])
                if event["kind"] == "plan_committed"]) == 1
    assert RunStore(db.path).day(run["run_id"], 1) == executed
    with pytest.raises(RunError, match="No current matching review"):
        db.decide(run["run_id"], **{**request, "idempotency_key": "approval-2"})
    with pytest.raises(RunError, match="Idempotency key reused"):
        db.decide(run["run_id"], **{**request, "plan_id": "wrong"})


def test_rejection_and_modification_reenter_same_day_with_new_review(tmp_path):
    db = store(tmp_path)
    run = db.create(arm="E3")
    first = db.propose(run["run_id"])
    rejected = db.decide(run["run_id"], **decision(first, "reject", "reject-1",
                                                    "Review affordability"))
    assert rejected["day"] == 0
    assert db.get(run["run_id"])["status"] == "needs_revision"
    second = db.propose(run["run_id"])
    assert second["review_id"] != first["review_id"]
    assert second["pending"]["workflow"]["feedback"] == "Review affordability"
    with pytest.raises(RunError, match="No current matching review"):
        db.decide(run["run_id"], **{**decision(first, "approve", "stale")})
    modified = db.decide(run["run_id"], **decision(second, "modify", "modify-1",
                                                    "Reduce tanker cost"))
    assert modified["day"] == 0
    third = db.propose(run["run_id"])
    assert third["review_id"] not in (first["review_id"], second["review_id"])
    assert db.get(run["run_id"])["day"] == 0


def test_request_budget_failure_is_explicit_approved_fallback_only(tmp_path):
    class RateLimited:
        mode = "live"
        def generate(self, role, messages):
            raise ProviderFailure("http_429_rate_limited", 429)

    city = generate_snapshot(42, {"E-9": 34, "F-11": 33, "I-8": 33})
    environment = Environment(city, defaults(), "moderate")
    state = environment.initial()
    result = prepare(environment, state, RateLimited(), arm="E5", max_requests=2)
    assert result["status"] == "pending_fallback_review"
    assert result["error"] == "http_429_rate_limited"
    assert result["calls"][0]["provider_status"] == "provider_error"
    assert result["review"]["feasible"] is True
    assert state.day == 0


def test_policy_terms_bound_actual_optimizer_schedule():
    city = generate_snapshot(42, {"E-9": 34, "F-11": 33, "I-8": 33})
    environment = Environment(city, defaults(), "moderate")
    state = environment.initial()
    policy = Policy(municipal_cap_l_per_household=0,
                    source_dispatch_caps=(("C1", 0), ("V1", 0)),
                    source_refill_caps=(("C1", 0),), tanker_slot_caps=(("V1", 0),))
    result = optimize(environment, state, policy)
    assert result.plan is not None
    assert validate(environment, state, result.plan).feasible
    assert all(not (move.source == "M1" and move.destination in environment.homes)
               and move.source not in ("C1", "V1") and move.destination != "C1"
               for move in result.plan.transfers)
    with pytest.raises(ValueError, match="Invalid source dispatch policy"):
        optimize(environment, state, Policy(source_dispatch_caps=(("unknown", 1),)))


def test_next_day_carries_verified_previous_outcome(tmp_path):
    db = store(tmp_path)
    run = db.create(arm="E3")
    first = db.propose(run["run_id"])
    db.decide(run["run_id"], **decision(first, "approve", "day-1"))
    second = db.propose(run["run_id"])
    assert second["day"] == 1
    assert second["pending"]["workflow"]["review"]["projected_day"] == 2
    prior = second["pending"]["workflow"]["prior_outcome"]
    assert prior["day"] == 1
    assert prior["status"] == "committed_verified"
    assert prior["system_balance_residual_l"] == 0
    assert prior["unmet_essential_l"] == sum(
        household["unmet_l"] for household in db.day(run["run_id"], 1)["households"].values())


def test_rest_review_and_ordered_event_reconnect(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from app import main
    db = store(tmp_path)
    monkeypatch.setattr(main, "run_store", lambda: db)
    client = TestClient(main.app)
    created = client.post("/api/v1/runs", json={"arm": "E3", "mode": "mock"})
    assert created.status_code == 200
    run_id = created.json()["run_id"]
    proposed = client.post(f"/api/v1/runs/{run_id}/proposals", json={})
    assert proposed.status_code == 200
    pending = proposed.json()
    assert pending["status"] == "pending_review"
    recorded = client.get(f"/api/v1/runs/{run_id}/events").json()
    assert [event["kind"] for event in recorded].count("role_message") == 1
    cursor = recorded[-1]["sequence"]
    with client.websocket_connect(f"/api/v1/runs/{run_id}/events/ws?after=0") as socket:
        assert socket.receive_json()["kind"] == "run_created"
    approval = client.post(f"/api/v1/runs/{run_id}/decisions",
                           json=decision(pending, "approve", "rest-approval"))
    assert approval.status_code == 200
    after = client.get(f"/api/v1/runs/{run_id}/events?after={cursor}").json()
    assert len(after) == 1 and after[0]["kind"] == "plan_committed"
    replay = client.get(f"/api/v1/runs/{run_id}/days/1")
    assert replay.status_code == 200
    assert replay.json()["system"]["closing"] >= 0


def test_competing_approvals_commit_one_day_only(tmp_path):
    db = store(tmp_path)
    run = db.create(arm="E3")
    proposed = db.propose(run["run_id"])

    def approve(key):
        try:
            return db.decide(run["run_id"], **decision(proposed, "approve", key))
        except RunError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(approve, ("parallel-a", "parallel-b")))
    assert sum(isinstance(item, dict) for item in outcomes) == 1
    assert sum(item == "No current matching review" for item in outcomes) == 1
    assert len([event for event in db.events(run["run_id"])
                if event["kind"] == "plan_committed"]) == 1
    assert db.get(run["run_id"])["day"] == 1


def test_runs_have_matched_stocks_but_distinct_version_context(tmp_path):
    db = store(tmp_path)
    left = db.create(arm="E3", seed=42)
    right = db.create(arm="E5", seed=42)
    assert left["state"]["stocks"] == right["state"]["stocks"]
    assert left["state"]["context_id"] != right["state"]["context_id"]
    proposed = db.propose(left["run_id"])
    assert proposed["pending"]["plan"]["run_id"] == left["run_id"]
    assert proposed["pending"]["workflow"]["messages"][0]["proposal"]["run_id"] == left[
        "run_id"]


@pytest.mark.parametrize("resolve,expected_status", [
    (True, "pending_review"), (False, "pending_fallback_review"),
])
def test_coordinator_conflict_takes_bounded_revision_route(resolve, expected_status):
    class Conflicted:
        mode = "mock"
        calls = 0
        def generate(self, role, messages):
            result = MockProvider().generate(role, messages)
            if role != "coordinator":
                return result
            self.calls += 1
            output = json.loads(result.content)
            output["conflicts"] = [] if resolve and self.calls > 1 else [
                "Tanker terms conflict with household affordability"]
            return replace(result, content=json.dumps(output))

    city = generate_snapshot(42, {"E-9": 34, "F-11": 33, "I-8": 33})
    environment = Environment(city, defaults(), "moderate")
    provider = Conflicted()
    outcome = prepare(environment, environment.initial(), provider, arm="E5",
                      max_requests=10, max_revisions=1)
    assert provider.calls == 2
    assert outcome["revisions"] == 1
    assert outcome["status"] == expected_status
    assert outcome["review"]["feasible"]
    assert environment.initial().day == 0


@pytest.mark.parametrize("corrected", [True, False])
def test_community_reserve_correction_is_bounded(corrected):
    class StorageProvider:
        mode = "mock"
        attempts = 0

        def generate(self, role, messages):
            response = MockProvider().generate(role, messages)
            if role != "community":
                return response
            self.attempts += 1
            if self.attempts == 2:
                feedback = json.loads(messages[-1]["content"])["review_feedback"]
                assert "unbounded_community_request" in feedback
                if corrected:
                    return response
            proposal = json.loads(response.content)
            # The previous maximum withdrawal is now one litre too high.
            proposal["protected_reserve_l"] += 1
            return replace(response, content=json.dumps(proposal))

    env = Environment(generate_snapshot(42, {"E-9": 34, "F-11": 33, "I-8": 33}),
                      defaults(), "moderate")
    provider = StorageProvider()
    outcome = prepare(env, env.initial(), provider, arm="E5", max_revisions=0)
    assert provider.attempts == 2
    assert outcome["status"] == ("pending_review" if corrected else "pending_fallback_review")
    assert outcome["calls"][4]["provider_status"] == "invalid_proposal"
    assert outcome["requests_used"] == (7 if corrected else 6)
