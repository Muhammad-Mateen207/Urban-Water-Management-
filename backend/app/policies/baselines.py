"""Declared offline E1 and E2 rules. Both use the Phase 2 feasibility check."""

from dataclasses import dataclass

from app.domain.water import Transfer
from app.simulation.daily import Day, Environment, State, events


@dataclass(frozen=True)
class PolicyDay:
    arm: str
    day: Day
    attempted: int
    skipped: int


class Schedule:
    def __init__(self, environment: Environment, state: State):
        self.environment = environment
        self.state = state
        self.moves: list[Transfer] = []
        self.attempted = 0
        self.skipped = 0
        self.calendar = events(environment.city.seed, state.day + 1,
                               environment.scenario, environment.settings)
        self.opening = dict(state.stocks)
        self.incoming: dict[str, int] = {}
        self.spending: dict[str, int] = {}
        self.slot: dict[str, int] = {}
        self.stock = dict(self.opening)
        municipal = environment.municipal
        self.stock[municipal.id] += min(
            self.calendar.offer_l, municipal.refill_limit,
            municipal.capacity - self.stock[municipal.id],
        )

    def add(self, source_id: str, destination: str, requested_l: int) -> None:
        self.attempted += 1
        if requested_l <= 0:
            self.skipped += 1
            return
        source = self.environment.sources[source_id]
        available = max(0, self.stock[source_id] - source.reserve)
        remaining_dispatch = source.withdrawal_limit - sum(
            move.litres for move in self.moves if move.source == source_id
        )
        remaining_capacity = self.environment.capacity[destination] - self.stock[destination]
        litres = min(requested_l, available, remaining_dispatch, remaining_capacity)
        slot = None
        if source.kind == "tanker":
            slot = self.slot.get(source_id, 0) + 1
            if slot > source.slots:
                litres = 0
            litres = min(litres, source.vehicle_l)
        if destination in self.environment.homes:
            home = self.environment.homes[destination]
            if home.zone not in source.zones:
                litres = 0
            rate = source.price
            if source.kind == "tanker":
                rate = (rate * self.calendar.tanker_price_percent + 99) // 100
            if rate:
                litres = min(litres, (home.water_budget_paisa -
                                     self.spending.get(destination, 0)) // rate)
        else:
            target = self.environment.sources[destination]
            refill_limit = target.refill_limit
            if target.kind == "community":
                refill_limit = refill_limit * self.calendar.storage_refill_percent // 100
            litres = min(litres, refill_limit -
                         sum(move.litres for move in self.moves if move.destination == destination))
        if litres <= 0:
            self.skipped += 1
            return
        candidate = Transfer(source=source_id, destination=destination, litres=litres, slot=slot)
        try:
            self.environment.step(self.state, (*self.moves, candidate))
        except ValueError:
            self.skipped += 1
            return
        self.moves.append(candidate)
        self.stock[source_id] -= litres
        self.stock[destination] += litres
        if slot is not None:
            self.slot[source_id] = slot
        if destination in self.environment.homes:
            self.incoming[destination] = self.incoming.get(destination, 0) + litres
            self.spending[destination] = self.spending.get(destination, 0) + litres * rate

    def need(self, home_id: str) -> int:
        home = self.environment.homes[home_id]
        return max(0, home.occupants * home.essential_l_per_person -
                   self.opening[home_id] - self.incoming.get(home_id, 0))

    def finish(self, arm: str) -> PolicyDay:
        return PolicyDay(arm, self.environment.step(self.state, tuple(self.moves)),
                         self.attempted, self.skipped)


def fixed_rules(environment: Environment, state: State) -> PolicyDay:
    """E1 gives each home up to 75 municipal litres in ID order each day."""
    plan = Schedule(environment, state)
    if not plan.calendar.outage:
        for home in environment.city.households:
            plan.add(environment.municipal.id, home.id, min(75, plan.need(home.id)))
    return plan.finish("E1")


def traditional_abm(environment: Environment, state: State) -> PolicyDay:
    """E2 uses household requests, civic reserve rules and priced tanker offers."""
    plan = Schedule(environment, state)
    homes = environment.city.households
    if not plan.calendar.outage:
        # The predefined public service prioritizes current shortage, then ID.
        for home in sorted(homes, key=lambda h: (-plan.need(h.id), h.id)):
            plan.add(environment.municipal.id, home.id, min(150, plan.need(home.id)))
        # Reserve stewardship refills tanks from the municipal source.
        for source in environment.settings.sources:
            if source.kind == "community":
                plan.add(environment.municipal.id, source.id,
                         max(0, source.capacity - plan.stock[source.id] - 1000))
            elif source.kind == "tanker":
                plan.add(environment.municipal.id, source.id,
                         max(0, source.capacity - plan.stock[source.id]))
    for home in homes:
        if plan.need(home.id) <= 0:
            continue
        for source in environment.settings.sources:
            if source.kind == "community" and home.zone in source.zones:
                plan.add(source.id, home.id, plan.need(home.id))
        # Lower-income households avoid the high tariff unless affordable.
        if plan.need(home.id) and (home.income_group != "Lower" or
                                   home.water_budget_paisa >= plan.need(home.id) * 8):
            for source in environment.settings.sources:
                if source.kind == "tanker" and home.zone in source.zones:
                    plan.add(source.id, home.id, plan.need(home.id))
    return plan.finish("E2")
