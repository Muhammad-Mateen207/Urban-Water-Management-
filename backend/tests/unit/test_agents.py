"""Phase 5 role contracts, communication and provider boundary."""

import json
from io import BytesIO
import os
from pathlib import Path
import subprocess
import sys
from urllib.error import HTTPError, URLError

import pytest

from app.agents.contracts import SCHEMAS
from app.agents.evidence import EvidenceBook
from app.agents.roles import PROFILES
from app.agents.slice import check_proposal, run_slice
from app.domain.water import defaults
from app.optimization.allocation import optimize
from app.providers.role_provider import (
    GROQ_CHAT_URL, GroqProvider, MockProvider, ProviderFailure, ProviderResult, groq_schema,
)
from app.simulation.city import generate_snapshot
from app.simulation.daily import Environment
from app.validation.plan import validate


def fixture(scenario="moderate", seed=42):
    city = generate_snapshot(seed, {"E-9": 34, "F-11": 33, "I-8": 33})
    environment = Environment(city, defaults(), scenario)
    return environment, environment.initial()


def test_six_profiles_have_separate_schemas_and_read_only_tools():
    env, state = fixture()
    assert set(PROFILES) == set(SCHEMAS) == {
        "coordinator", "household", "tanker", "government", "community", "fairness"}
    book = EvidenceBook(env, state)
    for role, profile in PROFILES.items():
        assert all((profile.goal, profile.backstory, profile.task, profile.input_context))
        assert profile.tools and profile.schema_name == SCHEMAS[role].__name__
        for tool in profile.tools:
            if tool != "verified_metrics":
                assert book.read(role, tool)["evidence_id"]
    with pytest.raises(PermissionError):
        book.read("tanker", "population_summary")
    with pytest.raises(PermissionError):
        book.read("coordinator", "shell")
    with pytest.raises(ValueError, match="unavailable"):
        book.read("fairness", "verified_metrics")


@pytest.mark.parametrize("scenario", ("normal", "severe", "combined"))
def test_mock_exchange_uses_real_snapshot_without_water_mutation(scenario):
    env, state = fixture(scenario)
    before = state.stocks
    trace = run_slice(env, state, MockProvider())
    assert trace["mode"] == "mock" and trace["status"] == "complete"
    assert trace["requests_used"] == len(trace["calls"]) == len(trace["messages"]) == 3
    assert all(call["provider_status"] == "mock" for call in trace["calls"])
    coordinator, household, tanker = trace["messages"]
    assert coordinator["proposal"]["household_task"]
    assert coordinator["proposal"]["tanker_task"]
    assert household["proposal"]["responds_to"] == coordinator["message_id"]
    assert tanker["proposal"]["coordinator_message_id"] == coordinator["message_id"]
    assert tanker["proposal"]["household_message_id"] == household["message_id"]
    assert sum(r["essential_gap_l"] for r in household["proposal"]["requests"]) > 0
    assert len(tanker["proposal"]["offers"]) == 3
    assert trace["water_committed"] is False and state.stocks == before
    assert env.initial().stocks == before


def test_role_output_rejects_unknown_fields_stale_context_and_fabricated_evidence():
    env, state = fixture()
    trace = run_slice(env, state, MockProvider())
    call = trace["calls"][0]
    proposal = trace["messages"][0]["proposal"]
    context = trace["context"]
    for change in ({"unknown": 1}, {"day": 99}, {"context_id": "0" * 64},
                   {"evidence_refs": ["invented-metric"]}):
        invalid = {**proposal, **change}
        with pytest.raises(ValueError):
            check_proposal("coordinator", json.dumps(invalid), context,
                           call["evidence"], [], env, state)


def test_all_six_roles_use_reviewed_projection_and_preserve_state():
    env, state = fixture()
    solved = optimize(env, state)
    assert solved.plan is not None
    review = validate(env, state, solved.plan)
    assert review.feasible
    trace = run_slice(env, state, MockProvider(), include_all=True, review=review)
    assert trace["status"] == "complete" and trace["requests_used"] == 6
    assert [item["from_role"] for item in trace["messages"]] == list(PROFILES)
    fairness = trace["messages"][-1]["proposal"]
    assert fairness["verdict"] in ("pass", "revise")
    assert "metrics-v1" in fairness["evidence_refs"]
    assert trace["calls"][-1]["evidence"][0]["basis"].endswith("not executed")
    assert state == env.initial() and trace["water_committed"] is False
    with pytest.raises(ValueError, match="reviewed projection"):
        run_slice(env, state, MockProvider(), include_all=True)


def test_community_and_fairness_reject_unverified_proposals():
    env, state = fixture()
    solved = optimize(env, state)
    review = validate(env, state, solved.plan)
    trace = run_slice(env, state, MockProvider(), include_all=True, review=review)
    context = trace["context"]
    community = json.loads(json.dumps(trace["messages"][4]["proposal"]))
    community["proposed_refill_l"] = 999999
    with pytest.raises(ValueError, match="unbounded_community_request"):
        check_proposal("community", json.dumps(community), context,
                       trace["calls"][4]["evidence"], trace["messages"][:4], env, state)
    fairness = json.loads(json.dumps(trace["messages"][5]["proposal"]))
    fairness["referenced_metric_ids"] = ["invented_score"]
    with pytest.raises(ValueError, match="unverified_metric_reference"):
        check_proposal("fairness", json.dumps(fairness), context,
                       trace["calls"][5]["evidence"], trace["messages"][:5], env, state)


def test_semantic_bounds_reject_false_household_need_and_tanker_capacity():
    env, state = fixture()
    trace = run_slice(env, state, MockProvider())
    context = trace["context"]
    prior = trace["messages"][:1]
    household = json.loads(json.dumps(trace["messages"][1]["proposal"]))
    household["requests"][0]["essential_gap_l"] += 1
    with pytest.raises(ValueError, match="unbounded_household_request"):
        check_proposal("household", json.dumps(household), context,
                       trace["calls"][1]["evidence"], prior, env, state)
    tanker = json.loads(json.dumps(trace["messages"][2]["proposal"]))
    tanker["offers"][0]["available_l"] += 1
    with pytest.raises(ValueError, match="unbounded_tanker_volume"):
        check_proposal("tanker", json.dumps(tanker), context,
                       trace["calls"][2]["evidence"], trace["messages"][:2], env, state)


def test_invalid_provider_output_does_not_fall_back_or_commit():
    class Malformed:
        mode = "live"

        def generate(self, role, messages):
            return ProviderResult("not json", "groq", "test", 2, 3, 1, None)

    env, state = fixture()
    trace = run_slice(env, state, Malformed())
    assert trace["status"] == "failed" and trace["error"] == "invalid_structured_output"
    assert trace["requests_used"] == 1 and trace["messages"] == []
    assert trace["mode"] == "live" and trace["water_committed"] is False


def test_request_and_token_budgets_stop_cleanly():
    env, state = fixture()
    limited = run_slice(env, state, MockProvider(), max_requests=1)
    assert limited["status"] == "failed" and limited["error"] == "request_budget_exhausted"
    assert limited["requests_used"] == 1
    with pytest.raises(ValueError, match="budget"):
        run_slice(env, state, MockProvider(), max_requests=13)
    with pytest.raises(ValueError, match="budget"):
        run_slice(env, state, MockProvider(), min_interval_seconds=-1)
    too_few_tokens = run_slice(env, state, MockProvider(), max_completion_tokens=449)
    assert too_few_tokens["error"] == "completion_budget_exhausted"
    assert too_few_tokens["requests_used"] == 0


def test_groq_adapter_sends_json_mode_and_records_reported_usage():
    requests = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def read(self, size):
            assert size == 256_001
            return json.dumps({"id": "req-local", "model": "openai/gpt-oss-20b",
                               "choices": [{"message": {"content": "{}"}}],
                               "usage": {"prompt_tokens": 17, "completion_tokens": 3}}).encode()

    def opener(request, timeout):
        requests.append((request, timeout))
        return Response()

    provider = GroqProvider(api_key="test-secret", opener=opener)
    result = provider.generate("coordinator", [{"role": "user", "content": "JSON please"}])
    sent, timeout = requests[0]
    body = json.loads(sent.data)
    assert sent.full_url == GROQ_CHAT_URL and timeout == 45
    assert body["response_format"]["type"] == "json_schema"
    assert body["response_format"]["json_schema"]["strict"] is True
    assert body["response_format"]["json_schema"]["schema"] == groq_schema("coordinator")
    assert body["reasoning_format"] == "hidden" and body["stream"] is False
    assert body["max_completion_tokens"] == 1200
    assert body["reasoning_effort"] == "low"
    assert sent.get_header("User-agent") == "UrbanWaterIntelligence/0.1"
    assert result.prompt_tokens == 17 and result.completion_tokens == 3
    assert result.request_id == "req-local" and result.actual_cost_usd is None
    assert "test-secret" not in repr(result)


def test_all_provider_schemas_require_every_object_field():
    def check(node):
        if isinstance(node, list):
            for item in node:
                check(item)
        elif isinstance(node, dict):
            if node.get("type") == "object":
                assert node["additionalProperties"] is False
                assert set(node["required"]) == set(node["properties"])
            assert "default" not in node and "prefixItems" not in node
            for value in node.values():
                check(value)

    for role in SCHEMAS:
        check(groq_schema(role))


@pytest.mark.parametrize("failure,expected", (
    (HTTPError(GROQ_CHAT_URL, 429, "rate", {}, None), "http_429_rate_limited"),
    (HTTPError(GROQ_CHAT_URL, 401, "auth", {}, None), "http_401_unauthorized"),
    (HTTPError(GROQ_CHAT_URL, 403, "access", {}, None), "http_403_forbidden"),
    (URLError("offline"), "network_error"),
    (TimeoutError(), "request_timeout"),
))
def test_groq_errors_are_sanitized_and_never_trigger_mock(failure, expected):
    def opener(_request, timeout):
        raise failure

    provider = GroqProvider(api_key="test-secret", opener=opener)
    with pytest.raises(ProviderFailure, match=expected) as caught:
        provider.generate("coordinator", [])
    assert "test-secret" not in str(caught.value)


def test_provider_error_message_redacts_credentials():
    body = json.dumps({"error": {"message":
        "Bad request using Bearer gsk_demo in org_demo"}})

    def opener(_request, timeout):
        raise HTTPError(GROQ_CHAT_URL, 400, "bad request", {}, BytesIO(body.encode()))

    with pytest.raises(ProviderFailure) as caught:
        GroqProvider(api_key="gsk_demo", opener=opener).generate("coordinator", [])
    assert caught.value.http_status == 400
    assert caught.value.safe_message == "Bad request using Bearer [redacted] in [organization]"
    assert "gsk_demo" not in caught.value.safe_message


def test_missing_key_blocks_live_cli_without_network():
    clean_environment = {**os.environ, "GROQ_API_KEY": ""}
    result = subprocess.run(
        [sys.executable, "-m", "app.agents.demo", "--mode", "live", "--seed", "42"],
        text=True, capture_output=True, env=clean_environment, check=False,
        cwd=Path(__file__).resolve().parents[2],
    )
    assert result.returncode == 2
    trace = json.loads(result.stdout)
    assert trace["status"] == "blocked" and trace["error"] == "missing_free_plan_key"
    assert trace["requests_used"] == 0 and trace["messages"] == []
    assert trace["water_committed"] is False
