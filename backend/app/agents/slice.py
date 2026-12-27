"""Phase 5 communication only. Public proposals cannot mutate water."""

from hashlib import sha256
import json
from time import monotonic, sleep
from typing import Callable

from pydantic import ValidationError

from app.agents.contracts import (SCHEMAS, CommunityProposal,
                                  FairnessProposal, GovernmentProposal, HouseholdProposal,
                                  TankerProposal)
from app.agents.evidence import EvidenceBook
from app.agents.roles import PROFILES
from app.providers.role_provider import (MAX_COMPLETION_TOKENS, GroqProvider,
                                         ProviderFailure, RoleProvider)
from app.simulation.daily import Environment, State
from app.validation.plan import Review

PROMPT_VERSION = "phase7.5-role-v2"
SLICE_ROLES = ("coordinator", "household", "tanker")
ALL_ROLES = (*SLICE_ROLES, "government", "community", "fairness")


def check_proposal(role: str, raw: str, context: dict, evidence: list[dict],
                   prior: list[dict], environment: Environment, state: State):
    """Schema and state-bound semantic checks independent of the generator."""
    proposal = SCHEMAS[role].model_validate_json(raw)
    if (proposal.run_id != context["run_id"] or proposal.context_id != context["context_id"]
            or proposal.state_version != context["state_version"]
            or proposal.day != context["day"]):
        raise ValueError("stale_or_foreign_proposal")
    ids = {item["evidence_id"] for item in evidence}
    if len(set(proposal.evidence_refs)) != len(proposal.evidence_refs) or not set(
            proposal.evidence_refs).issubset(ids):
        raise ValueError("unverified_evidence_reference")
    if isinstance(proposal, HouseholdProposal):
        if len(prior) != 1 or proposal.responds_to != prior[0]["message_id"]:
            raise ValueError("invalid_message_reference")
        groups = {group["income_group"]: group for item in evidence
                  if item["evidence_id"] == "population-v1" for group in item["groups"]}
        if (len({request.income_group for request in proposal.requests}) != len(proposal.requests)
                or any(request.income_group not in groups or
                       request.essential_gap_l > groups[request.income_group]["essential_gap_l"]
                       for request in proposal.requests)):
            raise ValueError("unbounded_household_request")
        if proposal.exception_household_ids:
            raise ValueError("individual_exceptions_require_verified_household_evidence")
    elif isinstance(proposal, TankerProposal):
        if (len(prior) != 2 or proposal.coordinator_message_id != prior[0]["message_id"]
                or proposal.household_message_id != prior[1]["message_id"]):
            raise ValueError("invalid_message_reference")
        source_evidence = next(item for item in evidence if item["evidence_id"] == "sources-v1")
        sources = {source["id"]: source for source in source_evidence["sources"]
                   if source["kind"] == "tanker"}
        if len({offer.source_id for offer in proposal.offers}) != len(proposal.offers):
            raise ValueError("duplicate_tanker_offer")
        for offer in proposal.offers:
            source = sources.get(offer.source_id)
            if source is None or offer.zone not in source["zones"]:
                raise ValueError("ineligible_tanker_offer")
            if offer.available_l > source["max_offer_l"]:
                raise ValueError("unbounded_tanker_volume")
            if offer.slots > source["slots"]:
                raise ValueError("unbounded_tanker_slots")
            if offer.price_paisa_per_l != source["current_price_paisa_per_l"]:
                raise ValueError("invalid_tanker_price")
    elif isinstance(proposal, GovernmentProposal):
        if len(set(proposal.priority_groups)) != len(proposal.priority_groups):
            raise ValueError("duplicate_government_priority")
    elif isinstance(proposal, CommunityProposal):
        source_evidence = next(item for item in evidence if item["evidence_id"] == "sources-v1")
        source = next((item for item in source_evidence["sources"]
                       if item["id"] == proposal.source_id and item["kind"] == "community"), None)
        if source is None:
            raise ValueError("invalid_community_source")
        if proposal.protected_reserve_l < source["reserve_l"]:
            raise ValueError("community_reserve_below_configured")
        if proposal.protected_reserve_l > source["opening_l"]:
            raise ValueError("community_reserve_above_opening")
        if (proposal.proposed_withdrawal_l > min(source["withdrawal_limit_l"],
                max(0, source["opening_l"] - proposal.protected_reserve_l)) or
                proposal.proposed_refill_l > min(
                    source["refill_limit_l"] * source_evidence["storage_refill_percent"] // 100,
                    source["capacity_l"] - source["opening_l"])):
            raise ValueError("unbounded_community_request")
    elif isinstance(proposal, FairnessProposal):
        metric_evidence = next(item for item in evidence if item["evidence_id"] == "metrics-v1")
        if not set(proposal.referenced_metric_ids).issubset(metric_evidence["metrics"]):
            raise ValueError("unverified_metric_reference")
    return proposal


def run_slice(environment: Environment, state: State, provider: RoleProvider,
              max_requests: int = 8, max_completion_tokens: int = 7200,
              include_all: bool = False, review: Review | None = None,
              min_interval_seconds: float = 0,
              roles: tuple[str, ...] | None = None,
              prior_messages: tuple[dict, ...] = (),
              review_feedback: str = "",
              prior_outcome: dict | None = None,
              on_event: Callable[[str, dict], None] | None = None) -> dict:
    """Straight-line role exchange; no retry, approval, memory or commit."""
    if (not 1 <= max_requests <= 12 or max_completion_tokens < 1 or
            not 0 <= min_interval_seconds <= 60):
        raise ValueError("Invalid daily request or completion budget")
    if include_all and review is None and roles is None:
        raise ValueError("Six-role slice requires an independent reviewed projection")
    selected = roles if roles is not None else ALL_ROLES if include_all else SLICE_ROLES
    if not selected or any(role not in ALL_ROLES for role in selected):
        raise ValueError("Invalid selected roles")
    if "fairness" in selected and review is None:
        raise ValueError("Fairness requires independently reviewed projection")
    book = EvidenceBook(environment, state, review)
    context = {"run_id": environment.city.run_id, "context_id": state.context_id,
               "state_version": state.day, "day": state.day + 1,
               "scenario": environment.scenario, "data_status": "synthetic"}
    trace = {"phase": 5, "mode": provider.mode, "status": "incomplete",
             "context": context, "prompt_version": PROMPT_VERSION,
             "max_requests": max_requests, "requests_used": 0,
             "min_interval_seconds": min_interval_seconds,
             "max_completion_tokens": max_completion_tokens,
             "reported_completion_tokens": 0, "messages": list(prior_messages), "calls": [],
             "error": None, "water_committed": False}
    if isinstance(provider, GroqProvider) and not provider.api_key:
        trace["status"] = "blocked"
        trace["error"] = "missing_free_plan_key"
        return trace
    def publish(call: dict, message: dict | None = None) -> None:
        if on_event is not None:
            on_event("agent_call", call.copy())
            if message is not None:
                on_event("role_message", message.copy())

    def latest(role_name: str) -> dict | None:
        return next((item for item in reversed(trace["messages"])
                     if item["from_role"] == role_name), None)

    last_request_at = None
    for role in selected:
        if trace["requests_used"] >= max_requests:
            trace["error"] = "request_budget_exhausted"
            break
        if trace["reported_completion_tokens"] + MAX_COMPLETION_TOKENS > max_completion_tokens:
            trace["error"] = "completion_budget_exhausted"
            break
        profile = PROFILES[role]
        evidence = [book.read(role, tool) for tool in profile.tools]
        if role == "coordinator":
            prior = trace["messages"][-1:] if prior_messages else []
        elif role == "household":
            prior = [item for item in (latest("coordinator"),) if item]
        elif role == "tanker":
            prior = [item for item in (latest("coordinator"), latest("household")) if item]
        else:
            prior = trace["messages"][:]
        request = {"context": context, "evidence": evidence,
                   "prior_messages": prior, "review_feedback": review_feedback[:300],
                   "prior_verified_outcome": prior_outcome}
        system = (f"Role: {profile.role}. Goal: {profile.goal} Backstory: {profile.backstory} "
                  f"Task: {profile.task} Input: {profile.input_context} "
                  "Return exactly one JSON object matching the supplied schema. "
                  "Keep public_rationale under 200 characters and each task under 120 characters. "
                  "For tanker offers, use each operator's max_offer_l, slots and "
                  "current_price_paisa_per_l from the verified source evidence. "
                  "Give only concise public rationale and evidence IDs. Do not give private reasoning. "
                  "Never claim to execute or approve water deliveries.")
        if role == "community":
            limits = []
            for tank in evidence[0]["sources"]:
                reserve = tank["min_protected_reserve_l"]
                opening = tank["opening_l"]
                limits.append(
                    f'{tank["id"]}: opening {opening}, reserve {reserve}..{opening}, '
                    f'withdrawal 0..{tank["max_withdrawal_l"]} at reserve {reserve}, '
                    f'refill 0..{tank["max_refill_l"]}.')
            system += (
                " Choose ONE listed tank. Integer litres only. "
                + " ".join(limits)
                + " For each litre of extra protected reserve reduce the available opening "
                "stock by one. Check protected_reserve_l + proposed_withdrawal_l <= opening_l. "
                "Refill cannot fund withdrawal. Ignore tanker and municipal offer limits. "
                "Use sources-v1 as evidence.")
        if role == "tanker":
            current_prices = {source["id"]: source["current_price_paisa_per_l"]
                              for item in evidence if item["evidence_id"] == "sources-v1"
                              for source in item["sources"] if source["kind"] == "tanker"}
            system += (" Today's verified integer prices in paisa/L are " +
                       json.dumps(current_prices, sort_keys=True) +
                       ". Copy each offered source's listed price exactly. The current price "
                       "already includes the scenario price adjustment; never use the base price "
                       "or adjust it again.")
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": json.dumps(request, sort_keys=True)}]
        prompt_hash = sha256(json.dumps(messages, sort_keys=True).encode()).hexdigest()
        call = {"role": role, "prompt_hash": prompt_hash, "prompt_version": PROMPT_VERSION,
                "schema_version": "role-v1", "sampling_temperature": 0.2,
                "max_completion_tokens": MAX_COMPLETION_TOKENS, "evidence": evidence,
                "provider": "groq" if provider.mode == "live" else provider.mode,
                "model": getattr(provider, "model", None),
                "provider_status": "pending", "cached": False,
                "actual_cost_usd": None}
        trace["calls"].append(call)
        wait_seconds = max(0, last_request_at + min_interval_seconds - monotonic()) if (
            last_request_at is not None and provider.mode == "live") else 0
        call["rate_limit_wait_ms"] = round(wait_seconds * 1000, 3)
        if on_event:
            on_event("context_received", {
                "role": role, "task": profile.task,
                "tools": [item["evidence_id"] for item in evidence],
                "inputs": [{"sender": item["from_role"], "message_id": item["message_id"]}
                           for item in prior],
                "previous_day": prior_outcome.get("day") if prior_outcome else None,
            })
        if wait_seconds:
            sleep(wait_seconds)
        last_request_at = monotonic()
        trace["requests_used"] += 1
        try:
            if on_event:
                on_event("agent_started", {"role": role, "provider": provider.mode})
            response = provider.generate(role, messages)
            call.update({"provider": response.provider, "model": response.model,
                         "prompt_tokens": response.prompt_tokens,
                         "completion_tokens": response.completion_tokens,
                         "latency_ms": response.latency_ms,
                         "actual_cost_usd": response.actual_cost_usd,
                         "request_id": response.request_id})
            if response.completion_tokens is not None:
                trace["reported_completion_tokens"] += response.completion_tokens
            content = json.loads(response.content)
            if not isinstance(content, dict) or set(content) & {
                    "schema_version", "run_id", "context_id", "state_version", "day", "role"}:
                raise ValueError("model_attempted_backend_fields")
            stamped = {**content, "schema_version": "role-v1", "run_id": context["run_id"],
                       "context_id": context["context_id"],
                       "state_version": context["state_version"], "day": context["day"],
                       "role": role}
            proposal = check_proposal(role, json.dumps(stamped), context, evidence, prior,
                                      environment, state)
        except ProviderFailure as error:
            call["provider_status"] = "provider_error"
            call["http_status"] = error.http_status
            call["error_message"] = error.safe_message
            trace["error"] = error.code
            publish(call)
            break
        except ValidationError as error:
            call["provider_status"] = "invalid_proposal"
            call["validation_errors"] = [
                {"field": ".".join(map(str, item["loc"])), "type": item["type"]}
                for item in error.errors(include_input=False)[:8]]
            trace["error"] = "invalid_structured_output"
            publish(call)
            break
        except (ValueError, KeyError, TypeError, StopIteration) as error:
            call["provider_status"] = "invalid_proposal"
            call["validation_errors"] = [{"type": type(error).__name__,
                                           "code": str(error)[:80] if type(error) is ValueError
                                           else "invalid_structure"}]
            trace["error"] = "invalid_structured_output"
            publish(call)
            break
        call["provider_status"] = provider.mode
        content = proposal.model_dump()
        message_id = sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()[:16]
        message = {"message_id": message_id, "from_role": role, "proposal": content}
        trace["messages"].append(message)
        publish(call, message)
    else:
        trace["status"] = "complete"
    if trace["error"]:
        trace["status"] = "blocked" if trace["error"] == "missing_free_plan_key" else "failed"
    return trace
