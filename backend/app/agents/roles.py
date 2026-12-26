"""Six separate role profiles and their strictly read-only evidence access."""

from dataclasses import dataclass

from app.agents.contracts import Role, SCHEMAS


@dataclass(frozen=True)
class RoleProfile:
    role: Role
    goal: str
    backstory: str
    task: str
    input_context: str
    tools: tuple[str, ...]
    schema_name: str


PROFILES = {
    "coordinator": RoleProfile(
        "coordinator", "Coordinate a feasible public policy preference.",
        "Municipal coordination analyst in a synthetic research simulation.",
        "Assign the household and tanker specialists; flag conflicts and bound price preference.",
        "Verified population, source and cost summaries; no private household record dump.",
        ("population_summary", "source_summary", "cost_summary"), "CoordinatorProposal"),
    "household": RoleProfile(
        "household", "Protect essential and affordable household access.",
        "Representative of the modeled household groups, not 100 separate LLM calls.",
        "Respond to the coordinator with bounded group requests and affordability concerns.",
        "Verified group demand, stock and budget summary plus coordinator assignment.",
        ("population_summary", "cost_summary"), "HouseholdProposal"),
    "tanker": RoleProfile(
        "tanker", "Offer feasible, eligible private deliveries.",
        "Representative of the three modeled operators.",
        "Respond to coordinator and household messages with stock-, slot- and price-bounded offers.",
        "Verified operator stocks, prices, service zones and grouped household requests.",
        ("source_summary", "cost_summary"), "TankerProposal"),
    "government": RoleProfile(
        "government", "Make public allocation safeguards transparent.",
        "Public rationing policy adviser in a synthetic city.",
        "Propose bounded group priority, per-household cap and safeguards.",
        "Verified municipal availability, groups and applicable policy bounds.",
        ("population_summary", "source_summary"), "GovernmentProposal"),
    "community": RoleProfile(
        "community", "Steward shared reserves.",
        "Representative of community water storage managers.",
        "Propose a feasible refill, withdrawal and protected reserve.",
        "Verified tank stocks, reserve and eligible service areas.",
        ("source_summary",), "CommunityProposal"),
    "fairness": RoleProfile(
        "fairness", "Critique verified access and affordability outcomes.",
        "Independent public reviewer with no authority to commit allocations.",
        "Reference measured metrics and recommend pass or revision.",
        "Verified projected metrics and constraint findings, once Phase 6 supplies them.",
        ("verified_metrics",), "FairnessProposal"),
}

assert set(PROFILES) == set(SCHEMAS)
