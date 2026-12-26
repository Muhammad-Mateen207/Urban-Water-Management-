"""Independent arithmetic checks for an immutable proposed schedule."""

from dataclasses import dataclass

from app.domain.water import Transfer
from app.optimization.allocation import Plan, plan_id, state_hash
from app.simulation.daily import Day, Environment, State, events


@dataclass(frozen=True)
class Review:
    feasible: bool
    reason: str | None
    projected: Day | None


def zero_delivery_fallback(environment: Environment, state: State) -> Plan:
    """An explicitly marked logistics fallback, still subject to later approval."""
    moves: tuple[Transfer, ...] = ()
    fingerprint = state_hash(state)
    return Plan(plan_id=plan_id(environment.city.run_id, state.day, moves, fingerprint),
                run_id=environment.city.run_id, expected_day=state.day,
                expected_state_hash=fingerprint,
                transfers=moves, solver_status="FALLBACK")


def validate(environment: Environment, state: State, plan: Plan) -> Review:
    if state.context_id != environment.context_id:
        return Review(False, "State belongs to another environment", None)
    if plan.run_id != environment.city.run_id or plan.expected_day != state.day:
        return Review(False, "Stale run or day", None)
    if plan.expected_state_hash != state_hash(state):
        return Review(False, "Opening state changed", None)
    if plan.plan_id != plan_id(plan.run_id, plan.expected_day, plan.transfers,
                               plan.expected_state_hash):
        return Review(False, "Plan contents do not match ID", None)
    opening = dict(state.stocks)
    if (len(opening) != len(state.stocks) or opening.keys() != environment.capacity.keys()
            or any(type(value) is not int or value < 0 or
                   value > environment.capacity[key] for key, value in opening.items())):
        return Review(False, "Invalid opening stocks", None)
    calendar = events(environment.city.seed, state.day + 1, environment.scenario,
                      environment.settings)
    municipal = environment.municipal
    stock = opening.copy()
    admitted = min(calendar.offer_l, municipal.refill_limit,
                   municipal.capacity - stock[municipal.id])
    stock[municipal.id] += admitted
    dispatched = {key: 0 for key in environment.sources}
    replenished = {key: 0 for key in environment.sources}
    spent = {key: 0 for key in environment.homes}
    pipe = {zone: 0 for zone in municipal.zones}
    slot_seen = {key: 0 for key, source in environment.sources.items()
                 if source.kind == "tanker"}
    lost = 0
    for move in plan.transfers:
        source = environment.sources.get(move.source)
        target = environment.sources.get(move.destination)
        home = environment.homes.get(move.destination)
        if source is None or (target is None and home is None) or move.source == move.destination:
            return Review(False, "Unknown or invalid account ID", None)
        if (move.litres <= 0 or move.loss_l < 0 or move.loss_l > move.litres
                or (source.kind != "tanker" and move.slot is not None)):
            return Review(False, "Invalid transfer units or slot", None)
        if source == municipal and calendar.outage:
            return Review(False, "Municipal outage", None)
        usable = move.litres - move.loss_l
        dispatched[source.id] += move.litres
        if (dispatched[source.id] > source.withdrawal_limit or
                stock[source.id] - move.litres < source.reserve):
            return Review(False, "Source stock, reserve or dispatch limit", None)
        if target:
            if source != municipal:
                return Review(False, "Refill must originate at municipality", None)
            replenished[target.id] += usable
            limit = target.refill_limit
            if target.kind == "community":
                limit = limit * calendar.storage_refill_percent // 100
            if replenished[target.id] > limit:
                return Review(False, "Refill limit", None)
        else:
            assert home is not None
            if home.zone not in source.zones:
                return Review(False, "Ineligible service zone", None)
            if source == municipal:
                pipe[home.zone] += move.litres
                if pipe[home.zone] > environment.settings.pipe_limit_per_zone_l:
                    return Review(False, "Pipe limit", None)
            rate = source.price
            if source.kind == "tanker":
                rate = (rate * calendar.tanker_price_percent + 99) // 100
            spent[home.id] += usable * rate
            if spent[home.id] > home.water_budget_paisa:
                return Review(False, "Household budget", None)
        if source.kind == "tanker":
            slot = move.slot
            if (home is None or slot is None or slot <= slot_seen[source.id] or
                    slot > source.slots or move.litres > source.vehicle_l):
                return Review(False, "Tanker slot or vehicle capacity", None)
            try:
                distance, _ = environment.roads.shortest(
                    environment.depots[source.id], environment.roads.frontage[home.id])
            except ValueError:
                return Review(False, "Disconnected tanker route", None)
            if 2 * distance > source.max_roundtrip_units:
                return Review(False, "Tanker range", None)
            slot_seen[source.id] = slot
        if stock[move.destination] + usable > environment.capacity[move.destination]:
            return Review(False, "Destination capacity", None)
        stock[source.id] -= move.litres
        stock[move.destination] += usable
        lost += move.loss_l
    consumption = 0
    for home in environment.city.households:
        used = min(stock[home.id], home.occupants * home.essential_l_per_person)
        stock[home.id] -= used
        consumption += used
    if sum(opening.values()) + admitted != sum(stock.values()) + lost + consumption:
        return Review(False, "System conservation", None)
    try:
        projected = environment.step(state, plan.transfers)
    except (ValueError, ArithmeticError) as error:
        return Review(False, str(error), None)
    if dict(projected.state.stocks) != stock:
        return Review(False, "Independent stock projection differs", None)
    return Review(True, None, projected)
