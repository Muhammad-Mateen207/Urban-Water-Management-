"""Pure offline daily transition. No operation here commits a live plan."""
from collections import Counter
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from random import Random

from app.domain.water import Scenario, Settings, Transfer
from app.simulation.city import Snapshot
from app.simulation.roads import Node, Roads

SCENARIOS = ("normal", "moderate", "severe", "price-shock", "storage", "combined")


@dataclass(frozen=True)
class Events:
    day: int
    offer_l: int
    outage: bool
    tanker_price_percent: int
    storage_refill_percent: int


def events(seed: int, day: int, scenario: Scenario, settings: Settings):
    if scenario not in SCENARIOS or day < 1:
        raise ValueError("Invalid day or scenario")
    def stream(entity):
        return Random(f"water-v1/{seed}/{day}/{entity}")
    supply = {"moderate": 75, "severe": 50, "combined": 50}.get(scenario, 100)
    outage = stream("municipal-outage").randrange(100) < (15 if supply == 50 else 3)
    offer = settings.external_offer_l * supply * stream("municipal-yield").randint(90, 110) // 10000
    return Events(day, 0 if outage else offer, outage,
                  130 if scenario in ("price-shock", "combined") else 100,
                  150 if scenario == "storage" else 100)


@dataclass(frozen=True)
class State:
    day: int
    stocks: tuple[tuple[str, int], ...]
    context_id: str


@dataclass
class Ledger:
    opening: int = 0
    external: int = 0
    transfer_in: int = 0
    transfer_out: int = 0
    loss: int = 0
    consumed: int = 0
    outflow: int = 0
    closing: int = 0

    def residual(self):
        return (self.opening + self.external + self.transfer_in - self.transfer_out
                - self.loss - self.consumed - self.outflow - self.closing)


@dataclass(frozen=True)
class Outcome:
    demand_l: int
    requested_l: int
    delivered_l: int
    consumed_l: int
    unmet_l: int
    spent_paisa: int
    remaining_budget_paisa: int


@dataclass
class Day:
    state: State
    calendar: Events
    ledger: dict[str, Ledger]
    system: Ledger
    households: dict[str, Outcome]
    transfers: tuple[Transfer, ...]
    revenue_paisa: dict[str, int]
    operating_cost_paisa: dict[str, int]
    tanker_routes: dict[str, tuple[Node, ...]]


class Environment:
    def __init__(self, city: Snapshot, settings: Settings, scenario: Scenario = "normal"):
        self.city = city
        self.settings = settings
        self.scenario = scenario
        self.sources = {s.id: s for s in settings.sources}
        self.homes = {h.id: h for h in city.households}
        if len(self.homes) != len(city.households) or self.sources.keys() & self.homes.keys():
            raise ValueError("Account IDs must be unique")
        self.municipal = next(s for s in settings.sources if s.kind == "municipal")
        identity = (city.model_dump_json() + settings.model_dump_json() + scenario).encode()
        self.context_id = sha256(identity).hexdigest()
        self.capacity = {s.id: s.capacity for s in settings.sources}
        self.capacity.update({h.id: h.storage_capacity_l for h in city.households})
        self.roads = Roads(city.households)
        self.depots = {s.id: self.roads.frontage[min(h.id for h in city.households if h.zone in s.zones)]
                       for s in settings.sources if s.kind == "tanker"}

    def initial(self):
        stocks = {s.id: max(s.reserve, s.opening // 2) if self.scenario == "combined" else s.opening
                  for s in self.sources.values()}
        stocks.update({h.id: h.opening_stock_l for h in self.homes.values()})
        return State(0, tuple(sorted(stocks.items())), self.context_id)

    def step(self, state: State, transfers: tuple[Transfer, ...] = ()) -> Day:
        stock = dict(state.stocks)
        if (state.context_id != self.context_id or state.day < 0 or
                len(stock) != len(state.stocks) or stock.keys() != self.capacity.keys()
                or any(type(v) is not int or not 0 <= v <= self.capacity[k] for k,v in stock.items())):
            raise ValueError("Invalid opening state")
        calendar = events(self.city.seed, state.day + 1, self.scenario, self.settings)
        ledger = {k: Ledger(opening=v) for k,v in stock.items()}
        city = self.municipal
        admitted = min(calendar.offer_l, city.refill_limit, city.capacity - stock[city.id])
        stock[city.id] += admitted
        ledger[city.id].external = admitted
        dispatched, received, pipe, spent, revenue, operating = (Counter() for _ in range(6))
        last_slot = {}
        routes = {}
        for move in transfers:
            source = self.sources.get(move.source)
            dest = move.destination
            if source is None or dest not in stock or dest == source.id:
                raise ValueError("Unknown or invalid transfer endpoint")
            gross = move.litres
            usable = gross - move.loss_l
            dispatched[source.id] += gross
            if stock[source.id] - gross < source.reserve or dispatched[source.id] > source.withdrawal_limit:
                raise ValueError("Insufficient usable stock or daily withdrawal capacity")
            if source.kind == "municipal" and calendar.outage:
                raise ValueError("Municipal service outage")
            if source.kind == "tanker":
                if (move.slot is None or move.slot > source.slots
                        or move.slot <= last_slot.get(source.id, 0)
                        or gross > source.vehicle_l):
                    raise ValueError("Infeasible tanker slot or load")
                last_slot[source.id] = move.slot
                if dest not in self.homes:
                    raise ValueError("Tanker trips must serve a household")
                length, path = self.roads.shortest(self.depots[source.id], self.roads.frontage[dest])
                if 2 * length > source.max_roundtrip_units:
                    raise ValueError("Tanker round trip exceeds slot range")
                routes[f"{source.id}/{move.slot}"] = path
            elif move.slot is not None:
                raise ValueError("Only tanker dispatches have trip slots")
            received[dest] += usable
            if dest in self.sources:
                target = self.sources[dest]
                limit = target.refill_limit
                if target.kind == "community":
                    limit = limit * calendar.storage_refill_percent // 100
                if source != city or received[dest] > limit:
                    raise ValueError("Invalid refill origin or daily refill limit")
            else:
                home = self.homes[dest]
                if home.zone not in source.zones:
                    raise ValueError("Ineligible delivery route")
                if source == city:
                    pipe[home.zone] += gross
                    if pipe[home.zone] > self.settings.pipe_limit_per_zone_l:
                        raise ValueError("Zone pipe capacity exceeded")
                rate = source.price
                if source.kind == "tanker":
                    rate = (rate * calendar.tanker_price_percent + 99) // 100
                charge = usable * rate
                spent[dest] += charge
                if spent[dest] > home.water_budget_paisa:
                    raise ValueError("Household budget exceeded")
                revenue[source.id] += charge
            if stock[dest] + usable > self.capacity[dest]:
                raise ValueError("Destination storage capacity exceeded")
            operating[source.id] += gross * source.operating_paisa_per_l
            stock[source.id] -= gross
            stock[dest] += usable
            ledger[source.id].transfer_out += usable
            ledger[source.id].loss += move.loss_l
            ledger[dest].transfer_in += usable

        outcomes = {}
        for key, home in self.homes.items():
            demand = home.occupants * home.essential_l_per_person
            used = min(demand, stock[key])
            stock[key] -= used
            ledger[key].consumed = used
            outcomes[key] = Outcome(demand, max(0, demand - ledger[key].opening),
                                    received[key], used, demand - used, spent[key],
                                    home.water_budget_paisa - spent[key])
        for key, row in ledger.items():
            row.closing = stock[key]
            if row.residual():
                raise ArithmeticError(f"Unbalanced account {key}")
        totals = Ledger(**{k: sum(getattr(row, k) for row in ledger.values()) for k in asdict(Ledger())})
        if totals.transfer_in != totals.transfer_out:
            raise ArithmeticError("Internal transfers do not cancel")
        system = replace(totals, transfer_in=0, transfer_out=0)
        if system.residual():
            raise ArithmeticError("Unbalanced system")
        return Day(State(calendar.day, tuple(sorted(stock.items())), self.context_id),
                   calendar, ledger, system,
                   outcomes, tuple(transfers), dict(revenue), dict(operating), routes)
