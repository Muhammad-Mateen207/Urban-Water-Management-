"""Public, bounded role outputs. None of these objects is an allocation plan."""

from typing import Literal

from pydantic import Field

from app.simulation.city import Record, Zone

Role = Literal["coordinator", "household", "tanker", "government", "community", "fairness"]
Group = Literal["Lower", "Middle", "Higher"]


class PublicProposal(Record):
    schema_version: Literal["role-v1"] = "role-v1"
    run_id: str
    context_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    state_version: int = Field(ge=0)
    day: int = Field(ge=1)
    evidence_refs: tuple[str, ...] = Field(min_length=1, max_length=6)
    public_rationale: str = Field(min_length=8, max_length=300)


class CoordinatorProposal(PublicProposal):
    role: Literal["coordinator"] = "coordinator"
    household_task: str = Field(min_length=8, max_length=160)
    tanker_task: str = Field(min_length=8, max_length=160)
    priority: Literal["essential_access", "affordability"]
    max_tanker_price_paisa_per_l: int = Field(ge=0, le=100)
    conflicts: tuple[str, ...] = Field(max_length=3)
    revision_requests: tuple[str, ...] = Field(max_length=3)


class GroupRequest(Record):
    income_group: Group
    essential_gap_l: int = Field(ge=0)
    affordability_concern: bool


class HouseholdProposal(PublicProposal):
    role: Literal["household"] = "household"
    responds_to: str
    requests: tuple[GroupRequest, ...] = Field(min_length=1, max_length=3)
    exception_household_ids: tuple[str, ...] = Field(max_length=10)


class TankerOffer(Record):
    source_id: str
    zone: Zone
    available_l: int = Field(ge=0)
    slots: int = Field(ge=0)
    price_paisa_per_l: int = Field(ge=0, le=100)


class TankerProposal(PublicProposal):
    role: Literal["tanker"] = "tanker"
    coordinator_message_id: str
    household_message_id: str
    offers: tuple[TankerOffer, ...] = Field(max_length=3)


class GovernmentProposal(PublicProposal):
    role: Literal["government"] = "government"
    priority_groups: tuple[Group, ...] = Field(min_length=1, max_length=3)
    municipal_cap_l_per_household: int = Field(ge=0, le=1000)
    safeguard: str = Field(min_length=8, max_length=160)


class CommunityProposal(PublicProposal):
    role: Literal["community"] = "community"
    source_id: str
    proposed_withdrawal_l: int = Field(ge=0)
    proposed_refill_l: int = Field(ge=0)
    protected_reserve_l: int = Field(ge=0)


class FairnessProposal(PublicProposal):
    role: Literal["fairness"] = "fairness"
    verdict: Literal["pass", "revise"]
    findings: tuple[str, ...] = Field(min_length=1, max_length=4)
    referenced_metric_ids: tuple[str, ...] = Field(min_length=1, max_length=4)


SCHEMAS = {
    "coordinator": CoordinatorProposal,
    "household": HouseholdProposal,
    "tanker": TankerProposal,
    "government": GovernmentProposal,
    "community": CommunityProposal,
    "fairness": FairnessProposal,
}
