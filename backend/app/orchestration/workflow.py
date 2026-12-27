"""Bounded Phase 6 graph. Graph execution prepares a candidate; it never spends water."""

from __future__ import annotations

from typing import Callable, TypedDict
from time import sleep

from langgraph.graph import END, START, StateGraph

from app.agents.slice import run_slice
from app.optimization.allocation import EquitySignals, Policy, optimize
from app.providers.role_provider import RoleProvider
from app.simulation.daily import Environment, State, events
from app.validation.plan import validate, zero_delivery_fallback


class Work(TypedDict, total=False):
    arm: str
    status: str
    error: str | None
    messages: list[dict]
    calls: list[dict]
    requests_used: int
    completion_tokens: int
    revisions: int
    max_requests: int
    max_revisions: int
    feedback: str
    policy: dict
    plan: dict | None
    review: dict | None
    critic: dict | None
    solver: dict | None
    provider_mode: str
    prior_outcome: dict | None
    revision_roles: tuple[str, ...]
    negotiation: list[dict]


def prepare(environment: Environment, state: State, provider: RoleProvider,
            arm: str = "E5", max_requests: int = 10,
            max_revisions: int = 2, feedback: str = "",
            prior_outcome: dict | None = None,
            live_interval_seconds: float = 35,
            supervisor_changes: dict | None = None,
            on_event: Callable[[str, dict], None] | None = None,
            equity_source: str = 'primary',
            pilot_limits: tuple[float, float] | None = None) -> dict:
    """Run one day to a pending human review, with explicit failure status."""
    if arm not in ("E3", "E4", "E5"):
        raise ValueError("Unsupported AI arm")
    if not 1 <= max_requests <= 12 or not 0 <= max_revisions <= 2:
        raise ValueError("Invalid workflow budget")
    if not 0 <= live_interval_seconds <= 60:
        raise ValueError("Invalid live pacing interval")
    if state.context_id != environment.context_id:
        raise ValueError("Foreign state")
    supervisor_changes = supervisor_changes or {}

    def emit(kind: str, payload: dict) -> None:
        if on_event is not None:
            on_event(kind, payload)

    def initialize(work: Work) -> dict:
        return {"status": "running", "error": None, "messages": [], "calls": [],
                "requests_used": 0, "completion_tokens": 0, "revisions": 0,
                "feedback": feedback[:300], "provider_mode": provider.mode,
                "prior_outcome": prior_outcome, "revision_roles": (),
                "negotiation": []}

    def roles(work: Work) -> dict:
        # E3 gets one coordinator decision. E4/E5 have specialized stakeholder exchange.
        selected = ("coordinator",) if arm == "E3" else (
            ("coordinator", "household", "tanker", "government", "community")
            if not work["revisions"] else work["revision_roles"] or ("coordinator",))
        remaining = work["max_requests"] - work["requests_used"]
        if remaining <= 0:
            return {"status": "fallback", "error": "request_budget_exhausted"}
        if provider.mode == "live" and work["requests_used"]:
            sleep(live_interval_seconds)
        trace = run_slice(environment, state, provider, max_requests=min(remaining, 12),
                          max_completion_tokens=max(1200, 12000 - work["completion_tokens"]),
                          roles=selected, prior_messages=tuple(work["messages"]),
                          review_feedback=work["feedback"], prior_outcome=prior_outcome,
                          min_interval_seconds=live_interval_seconds if provider.mode == "live"
                          else 0, on_event=on_event)
        if (trace["error"] == "invalid_structured_output" and trace["calls"] and
                trace["requests_used"] < remaining):
            failed_role = trace["calls"][-1]["role"]
            if provider.mode == "live":
                sleep(live_interval_seconds)
            errors = trace["calls"][-1].get("validation_errors", [])
            correction = f"Correct {failed_role} proposal: {errors[:2]}. "
            retry = run_slice(environment, state, provider,
                              max_requests=remaining - trace["requests_used"],
                              roles=selected[selected.index(failed_role):],
                              prior_messages=tuple(trace["messages"]),
                              review_feedback=correction + work["feedback"],
                              prior_outcome=prior_outcome,
                              min_interval_seconds=live_interval_seconds
                              if provider.mode == "live" else 0,
                              on_event=on_event)
            trace = {**retry, "calls": trace["calls"] + retry["calls"],
                     "requests_used": trace["requests_used"] + retry["requests_used"],
                     "reported_completion_tokens": trace["reported_completion_tokens"] +
                     retry["reported_completion_tokens"]}
        return {"messages": trace["messages"], "calls": work["calls"] + trace["calls"],
                "requests_used": work["requests_used"] + trace["requests_used"],
                "completion_tokens": work["completion_tokens"] + trace["reported_completion_tokens"],
                "status": "running" if trace["status"] == "complete" else "fallback",
                "error": trace["error"]}

    def negotiate(work: Work) -> dict:
        if work["status"] == "fallback":
            return {"policy": Policy().model_dump()}
        proposals = {m["from_role"]: m["proposal"] for m in work["messages"]}
        coordinator = proposals.get("coordinator", {})
        conflicts = coordinator.get("conflicts", [])
        if conflicts:
            emit("negotiation_issue", {"issue": str(conflicts[0])[:300],
                                       "origin": "coordinator", "revision": work["revisions"]})
            return {"policy": Policy().model_dump(), "feedback": str(conflicts[0])[:300],
                    "status": "conflict" if arm == "E5" else "fallback",
                    "error": "unresolved_role_conflict"}
        tanker_ceiling = supervisor_changes.get("max_tanker_price_paisa_per_l")
        if tanker_ceiling is None:
            tanker_ceiling = coordinator.get("max_tanker_price_paisa_per_l", 100)
        shock = events(environment.city.seed, state.day + 1, environment.scenario,
                       environment.settings).tanker_price_percent
        cheapest = min(((s.price * shock + 99) // 100 for s in environment.settings.sources
                        if s.kind == "tanker"),
                       default=101)
        community = proposals.get("community", {})
        government = proposals.get("government", {})
        tanker = proposals.get("tanker", {})
        household = proposals.get("household", {})
        concerns = [request["income_group"] for request in household.get("requests", [])
                    if request["affordability_concern"]]
        issues = []
        if any(offer["price_paisa_per_l"] > tanker_ceiling
               for offer in tanker.get("offers", [])):
            issues.append("Tanker offer exceeds the coordinator or supervisor price ceiling")
        if concerns:
            issues.append("Household affordability concern: " + ", ".join(concerns))
        caps = [(offer["source_id"], offer["available_l"])
                for offer in tanker.get("offers", [])]
        slots = [(offer["source_id"], offer["slots"])
                 for offer in tanker.get("offers", [])]
        if tanker:
            offered = {source for source, _ in caps}
            caps += [(source.id, 0) for source in environment.settings.sources
                     if source.kind == "tanker" and source.id not in offered]
            slots += [(source.id, 0) for source in environment.settings.sources
                      if source.kind == "tanker" and source.id not in offered]
        if community:
            caps.append((community["source_id"], community["proposed_withdrawal_l"]))
        municipal_cap = supervisor_changes.get("municipal_cap_l_per_household")
        if municipal_cap is None:
            municipal_cap = government.get("municipal_cap_l_per_household")
        policy = Policy(allow_tanker=tanker_ceiling >= cheapest and
                        supervisor_changes.get("allow_tanker", True),
                        allow_community=supervisor_changes.get("allow_community", True),
                        source_dispatch_caps=tuple(caps),
                        source_refill_caps=((community["source_id"],
                                             community["proposed_refill_l"]),)
                        if community else (),
                        tanker_slot_caps=tuple(slots),
                        municipal_cap_l_per_household=municipal_cap)
        if pilot_limits:
            policy = Policy.model_validate({**policy.model_dump(), "max_seconds": pilot_limits[0]})
        record = {"round": work["revisions"], "issues": issues,
                  "roles_consulted": sorted(proposals),
                  "tanker_price_ceiling_paisa_per_l": tanker_ceiling,
                  "advisory_priority_groups": government.get("priority_groups", []),
                  "affordability_concerns": concerns,
                  "accepted_policy": policy.model_dump(),
                  "supervisor_changes": supervisor_changes}
        emit("policy_negotiated", record)
        return {"policy": policy.model_dump(), "error": None,
                "negotiation": work["negotiation"] + [record]}

    def route_after_negotiate(work: Work) -> str:
        if (work["status"] == "conflict" and work["revisions"] < work["max_revisions"]
                and work["requests_used"] < work["max_requests"]):
            return "revision"
        return "optimize"

    def solve(work: Work) -> dict:
        policy = Policy.model_validate(work["policy"])
        if pilot_limits is None:
            result = optimize(environment, state, policy)
        else:
            seconds, work_limit = pilot_limits
            policy = Policy.model_validate({**policy.model_dump(), "max_seconds": seconds})
            signals = None
            if equity_source == "equity-common":
                signals = EquitySignals(priority="Lower", concerns=("Lower",))
            elif equity_source == "equity-roles":
                terms = work["negotiation"][-1]
                signals = EquitySignals(priority=(terms["advisory_priority_groups"] or [None])[0],
                                        concerns=tuple(terms["affordability_concerns"]))
            result = optimize(environment, state, policy, deterministic_limit=work_limit,
                              equity=signals, observe=emit)
        if pilot_limits is None:
            emit("optimizer_result", result.model_dump(exclude={"plan"}))
        if result.plan is None:
            fallback = zero_delivery_fallback(environment, state)
            return {"status": "fallback", "error": "solver_" + result.status.lower(),
                    "plan": fallback.model_dump(), "solver": result.model_dump()}
        return {"plan": result.plan.model_dump(), "solver": result.model_dump(
            exclude={"plan"})}

    def verify(work: Work) -> dict:
        from app.optimization.allocation import Plan
        review = validate(environment, state, Plan.model_validate(work["plan"]))
        emit("plan_validated", {"plan_id": work["plan"]["plan_id"],
                                "feasible": review.feasible, "reason": review.reason,
                                "balance_residual_l": review.projected.system.residual()
                                if review.projected else None})
        return {"review": {"feasible": review.feasible, "reason": review.reason,
                           "projected_day": review.projected.state.day if review.projected else None,
                           "balance_residual_l": review.projected.system.residual()
                           if review.projected else None},
                "status": work["status"] if review.feasible else "failed",
                "error": work["error"] if review.feasible else review.reason}

    def critic(work: Work) -> dict:
        if arm == "E3" or work["status"] in ("failed", "fallback"):
            return {"critic": None}
        from app.optimization.allocation import Plan
        review = validate(environment, state, Plan.model_validate(work["plan"]))
        remaining = work["max_requests"] - work["requests_used"]
        if remaining <= 0:
            return {"status": "fallback", "error": "critic_request_budget_exhausted"}
        if provider.mode == "live" and work["requests_used"]:
            sleep(live_interval_seconds)
        trace = run_slice(environment, state, provider, max_requests=remaining,
                          roles=("fairness",), review=review,
                          prior_messages=tuple(work["messages"]), prior_outcome=prior_outcome,
                          on_event=on_event)
        if trace["error"] == "invalid_structured_output" and trace["requests_used"] < remaining:
            if provider.mode == "live":
                sleep(live_interval_seconds)
            retry = run_slice(environment, state, provider,
                              max_requests=remaining - trace["requests_used"],
                              roles=("fairness",), review=review,
                              prior_messages=tuple(work["messages"]),
                              prior_outcome=prior_outcome, on_event=on_event)
            trace = {**retry, "calls": trace["calls"] + retry["calls"],
                     "requests_used": trace["requests_used"] + retry["requests_used"],
                     "reported_completion_tokens": trace["reported_completion_tokens"] +
                     retry["reported_completion_tokens"]}
        critic_message = trace["messages"][-1] if trace["status"] == "complete" else None
        return {"messages": trace["messages"], "calls": work["calls"] + trace["calls"],
                "requests_used": work["requests_used"] + trace["requests_used"],
                "completion_tokens": work["completion_tokens"] + trace["reported_completion_tokens"],
                "critic": critic_message,
                "status": work["status"] if critic_message else "fallback",
                "error": work["error"] if critic_message else trace["error"]}

    def route_after_critic(work: Work) -> str:
        if arm != "E5" or work["status"] != "running" or not work.get("critic"):
            return "gate"
        verdict = work["critic"]["proposal"]["verdict"]
        if (verdict == "revise" and work["revisions"] < work["max_revisions"]
                and work["requests_used"] + 2 <= work["max_requests"]):
            return "revision"
        return "gate"

    def revision(work: Work) -> dict:
        finding = (work["critic"]["proposal"]["findings"][0]
                   if work["status"] != "conflict" and work.get("critic") else work["feedback"])
        target = "household" if "unmet" in finding.lower() else "tanker"
        roles = (("coordinator", target) if work["max_requests"] >= 12 and
                 work["requests_used"] + 3 <= work["max_requests"] else ("coordinator",))
        emit("revision_requested", {"round": work["revisions"] + 1,
                                    "feedback": finding[:300], "roles": roles})
        return {"revisions": work["revisions"] + 1,
                "revision_roles": roles, "feedback": finding[:300], "status": "running"}

    def gate(work: Work) -> dict:
        if work["status"] == "failed":
            return {"status": "failed"}
        return {"status": "pending_review" if work["status"] == "running" else
                "pending_fallback_review"}

    graph = StateGraph(Work)
    for name, node in (("initialize", initialize), ("roles", roles),
                       ("negotiate", negotiate), ("optimize", solve),
                       ("validate", verify), ("critic", critic),
                       ("revision", revision), ("supervisor_gate", gate)):
        graph.add_node(name, node)
    graph.add_edge(START, "initialize")
    graph.add_edge("initialize", "roles")
    graph.add_edge("roles", "negotiate")
    graph.add_conditional_edges("negotiate", route_after_negotiate,
                                {"revision": "revision", "optimize": "optimize"})
    graph.add_edge("optimize", "validate")
    graph.add_edge("validate", "critic")
    graph.add_conditional_edges("critic", route_after_critic,
                                {"revision": "revision", "gate": "supervisor_gate"})
    graph.add_edge("revision", "roles")
    graph.add_edge("supervisor_gate", END)
    return graph.compile().invoke({"arm": arm, "max_requests": max_requests,
                                   "max_revisions": max_revisions},
                                  {"recursion_limit": 32})
