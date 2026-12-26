"""Narrow, deterministic evidence tools for role prompts."""

from app.agents.roles import PROFILES
from app.research.metrics import measure
from app.simulation.daily import Environment, State, events
from app.validation.plan import Review

EVIDENCE_IDS = {
    "population_summary": "population-v1",
    "source_summary": "sources-v1",
    "cost_summary": "costs-v1",
    "verified_metrics": "metrics-v1",
}


class EvidenceBook:
    def __init__(self, environment: Environment, state: State, review: Review | None = None):
        if state.context_id != environment.context_id or state.day < 0:
            raise ValueError("Foreign or invalid simulation state")
        self.environment = environment
        self.state = state
        self.stocks = dict(state.stocks)
        if (len(self.stocks) != len(state.stocks) or
                self.stocks.keys() != environment.capacity.keys() or
                any(type(value) is not int or not 0 <= value <= environment.capacity[key]
                    for key, value in self.stocks.items())):
            raise ValueError("Invalid state accounts")
        if review is not None and (not review.feasible or review.projected is None or
                                   review.projected.state.context_id != state.context_id or
                                   review.projected.state.day != state.day + 1 or
                                   review.projected.system.residual()):
            raise ValueError("Verified metric evidence requires a balanced current review")
        self.review = review

    def read(self, role: str, tool: str) -> dict:
        if role not in PROFILES or tool not in PROFILES[role].tools:
            raise PermissionError("Role tool is not allowed")
        if tool == "population_summary":
            return self.population_summary()
        if tool == "source_summary":
            return self.source_summary(role)
        if tool == "cost_summary":
            return self.cost_summary()
        if tool == "verified_metrics" and self.review is not None:
            return self.verified_metrics()
        raise ValueError("Verified metrics are unavailable before a reviewed outcome")

    def population_summary(self) -> dict:
        homes = self.environment.city.households
        groups = []
        for label in ("Lower", "Middle", "Higher"):
            members = [home for home in homes if home.income_group == label]
            groups.append({
                "income_group": label,
                "households": len(members),
                "essential_demand_l": sum(h.occupants * h.essential_l_per_person for h in members),
                "opening_stock_l": sum(self.stocks[h.id] for h in members),
                "essential_gap_l": sum(max(0, h.occupants * h.essential_l_per_person -
                                           self.stocks[h.id]) for h in members),
                "water_budget_paisa": sum(h.water_budget_paisa for h in members),
            })
        return {"evidence_id": EVIDENCE_IDS["population_summary"],
                "households": len(homes), "groups": groups,
                "zones": {zone: sum(h.zone == zone for h in homes)
                          for zone in ("E-9", "F-11", "I-8")}}

    def source_summary(self, role: str = "coordinator") -> dict:
        calendar = events(self.environment.city.seed, self.state.day + 1,
                          self.environment.scenario, self.environment.settings)
        sources = []
        for source in self.environment.settings.sources:
            if role == "tanker" and source.kind != "tanker":
                continue
            if role == "community" and source.kind != "community":
                continue
            sources.append({
                "id": source.id, "kind": source.kind, "zones": source.zones,
                "opening_l": self.stocks[source.id], "capacity_l": source.capacity,
                "reserve_l": source.reserve,
                "withdrawal_limit_l": source.withdrawal_limit,
                "refill_limit_l": source.refill_limit, "vehicle_l": source.vehicle_l,
                "slots": source.slots, "price_paisa_per_l": source.price,
                "max_offer_l": min(max(0, self.stocks[source.id] - source.reserve),
                                   source.withdrawal_limit, source.vehicle_l * source.slots)
                if source.kind == "tanker" else 0,
                "current_price_paisa_per_l":
                    (source.price * calendar.tanker_price_percent + 99) // 100
                    if source.kind == "tanker" else source.price,
                "min_protected_reserve_l": source.reserve,
                "max_protected_reserve_l": self.stocks[source.id],
                "max_withdrawal_l": min(source.withdrawal_limit,
                                        max(0, self.stocks[source.id] - source.reserve)),
                "max_refill_l": min(source.refill_limit *
                                    (calendar.storage_refill_percent if source.kind == "community"
                                     else 100) // 100,
                                    source.capacity - self.stocks[source.id]),
            })
        return {"evidence_id": EVIDENCE_IDS["source_summary"],
                "day": calendar.day, "municipal_offer_l": calendar.offer_l,
                "municipal_outage": calendar.outage,
                "tanker_price_percent": calendar.tanker_price_percent,
                "storage_refill_percent": calendar.storage_refill_percent,
                "sources": sources}

    def cost_summary(self) -> dict:
        return {"evidence_id": EVIDENCE_IDS["cost_summary"],
                "currency_unit": "paisa", "volume_unit": "litre",
                "household_budget_unit": "paisa/day",
                "tanker_price_ceiling_paisa_per_l": 100}

    def verified_metrics(self) -> dict:
        metrics = measure(self.environment, self.review.projected)
        return {"evidence_id": EVIDENCE_IDS["verified_metrics"],
                "basis": "independently reviewed projected day, not executed",
                "metrics": {
                    "unmet_l": metrics.unmet_l,
                    "affordability_fraction": metrics.affordability_fraction,
                    "access_gini": metrics.access_gini,
                    "water_balance_residual_l": metrics.water_balance_residual_l,
                }}
