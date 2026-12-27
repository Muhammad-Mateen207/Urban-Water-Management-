"""Integer CP-SAT allocation for one day, with no state mutation."""

from hashlib import sha256
from typing import Callable, Literal

from ortools.sat.python import cp_model
from pydantic import Field

from app.domain.water import Transfer
from app.simulation.city import Record
from app.simulation.daily import Environment, State, events


class Policy(Record):
    max_seconds: float = Field(default=5, gt=0, le=60)
    minimum_consumed_l: int = Field(default=0, ge=0)
    allow_tanker: bool = True
    allow_community: bool = True
    municipal_cap_l_per_household: int | None = Field(default=None, ge=0, le=1000)
    source_dispatch_caps: tuple[tuple[str, int], ...] = ()
    source_refill_caps: tuple[tuple[str, int], ...] = ()
    tanker_slot_caps: tuple[tuple[str, int], ...] = ()


class EquitySignals(Record):
    priority: Literal["Lower", "Middle", "Higher"] | None = None
    concerns: tuple[Literal["Lower", "Middle", "Higher"], ...] = ()


class Plan(Record):
    schema_version: Literal["plan-v1"] = "plan-v1"
    plan_id: str
    run_id: str
    expected_day: int = Field(ge=0)
    expected_state_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    transfers: tuple[Transfer, ...]
    solver_status: Literal["OPTIMAL", "FEASIBLE", "FALLBACK", "RULES"]


class SolveResult(Record):
    status: Literal["OPTIMAL", "FEASIBLE", "INFEASIBLE", "UNKNOWN", "MODEL_INVALID"]
    plan: Plan | None
    objective: float | None
    best_bound: float | None
    wall_time_seconds: float


def state_hash(state: State) -> str:
    content = f"{state.context_id}/{state.day}/" + "|".join(
        f"{key}:{value}" for key, value in sorted(state.stocks)
    )
    return sha256(content.encode()).hexdigest()


def plan_id(run_id: str, day: int, moves: tuple[Transfer, ...],
            expected_state_hash: str) -> str:
    content = f"{run_id}/{day}/{expected_state_hash}/" + "|".join(
        f"{m.source}>{m.destination}:{m.litres}:{m.loss_l}:{m.slot}" for m in moves
    )
    return sha256(content.encode()).hexdigest()[:24]


def optimize(environment: Environment, state: State, policy: Policy = Policy(), *,
             deterministic_limit: float | None = None,
             equity: EquitySignals | None = None,
             observe: Callable[[str, dict], None] | None = None) -> SolveResult:
    caps = dict(policy.source_dispatch_caps)
    refill_caps = dict(policy.source_refill_caps)
    slot_caps = dict(policy.tanker_slot_caps)
    if (len(caps) != len(policy.source_dispatch_caps) or
            not caps.keys() <= environment.sources.keys() or
            any(type(value) is not int or value < 0 for value in caps.values())):
        raise ValueError("Invalid source dispatch policy")
    if (len(refill_caps) != len(policy.source_refill_caps) or
            any(key not in environment.sources or key == environment.municipal.id or
                type(value) is not int or value < 0 for key, value in refill_caps.items()) or
            len(slot_caps) != len(policy.tanker_slot_caps) or
            any(key not in environment.sources or environment.sources[key].kind != "tanker" or
                type(value) is not int or not 0 <= value <= environment.sources[key].slots
                for key, value in slot_caps.items())):
        raise ValueError("Invalid refill or slot policy")
    opening = dict(state.stocks)
    if (state.context_id != environment.context_id or state.day < 0 or
            len(opening) != len(state.stocks) or opening.keys() != environment.capacity.keys() or
            any(type(value) is not int or not 0 <= value <= environment.capacity[key]
                for key, value in opening.items())):
        raise ValueError("Invalid opening state for this city")
    calendar = events(environment.city.seed, state.day + 1,
                      environment.scenario, environment.settings)
    municipality = environment.municipal
    admitted = min(calendar.offer_l, municipality.refill_limit,
                   municipality.capacity - opening[municipality.id])
    sources = environment.settings.sources
    homes = environment.city.households
    model = cp_model.CpModel()
    deliveries = {home.id: [] for home in homes}
    costs = {home.id: [] for home in homes}
    dispatch = {source.id: [] for source in sources}
    refills = {}
    pipe = {zone: [] for zone in municipality.zones}
    tanker_slots = {}
    quantities = {}

    for source in sources:
        if source.kind == "municipal":
            continue
        limit = source.refill_limit
        if source.kind == "community":
            limit = limit * calendar.storage_refill_percent // 100
        limit = min(limit, source.capacity - opening[source.id])
        limit = min(limit, refill_caps.get(source.id, limit))
        refill = model.new_int_var(0, 0 if calendar.outage else limit,
                                   f"refill_{source.id}")
        refills[source.id] = refill
        dispatch[municipality.id].append(refill)

    for source in sources:
        if source.kind == "community" and not policy.allow_community:
            continue
        if source.kind == "tanker" and not policy.allow_tanker:
            continue
        for home in homes:
            if home.zone not in source.zones:
                continue
            demand = home.occupants * home.essential_l_per_person
            need = max(0, demand - opening[home.id])
            if need == 0:
                continue
            rate = source.price
            if source.kind == "tanker":
                rate = (rate * calendar.tanker_price_percent + 99) // 100
                try:
                    length, _ = environment.roads.shortest(
                        environment.depots[source.id], environment.roads.frontage[home.id])
                except ValueError:
                    continue
                if 2 * length > source.max_roundtrip_units:
                    continue
                for slot in range(1, slot_caps.get(source.id, source.slots) + 1):
                    amount = model.new_int_var(0, min(need, source.vehicle_l),
                                               f"{source.id}_{slot}_{home.id}")
                    used = model.new_bool_var(f"used_{source.id}_{slot}_{home.id}")
                    model.add(amount <= source.vehicle_l * used)
                    model.add(amount >= used)
                    tanker_slots.setdefault((source.id, slot), []).append(used)
                    quantities[(source.id, home.id, slot)] = amount
                    dispatch[source.id].append(amount)
                    deliveries[home.id].append(amount)
                    costs[home.id].append(rate * amount)
            else:
                cap = need
                if source == municipality and policy.municipal_cap_l_per_household is not None:
                    cap = min(cap, policy.municipal_cap_l_per_household)
                amount = model.new_int_var(0, 0 if calendar.outage and source == municipality
                                           else cap, f"{source.id}_{home.id}")
                dispatch[source.id].append(amount)
                quantities[(source.id, home.id, None)] = amount
                deliveries[home.id].append(amount)
                costs[home.id].append(rate * amount)
                if source == municipality:
                    pipe[home.zone].append(amount)

    for slot_vars in tanker_slots.values():
        model.add(sum(slot_vars) <= 1)
    for source in sources:
        outgoing = sum(dispatch[source.id])
        available = opening[source.id] + (admitted if source == municipality else
                                          refills[source.id])
        model.add(outgoing <= min(source.withdrawal_limit,
                                  caps.get(source.id, source.withdrawal_limit)))
        model.add(available - outgoing >= source.reserve)
    for zone, pipe_flows in pipe.items():
        model.add(sum(pipe_flows) <= environment.settings.pipe_limit_per_zone_l)

    consumption = []
    first_half = []
    total_cost = []
    for home in homes:
        incoming = sum(deliveries[home.id])
        demand = home.occupants * home.essential_l_per_person
        model.add(opening[home.id] + incoming <= home.storage_capacity_l)
        model.add(sum(costs[home.id]) <= home.water_budget_paisa)
        served = model.new_int_var(0, demand, f"served_{home.id}")
        model.add(served <= opening[home.id] + incoming)
        model.add(served >= min(policy.minimum_consumed_l, demand))
        half = model.new_int_var(0, (demand + 1) // 2, f"half_{home.id}")
        model.add(half <= served)
        consumption.append(served)
        first_half.append(half)
        total_cost.extend(costs[home.id])

    # Derive integer weights from configured household bounds so one litre
    # of essential consumption outranks every possible lower-priority change.
    max_cost = sum(home.water_budget_paisa for home in homes)
    max_half = sum((home.occupants * home.essential_l_per_person + 1) // 2
                   for home in homes)
    fairness_weight = max_cost + 1
    essential_weight = fairness_weight * max_half + max_cost + 1
    if essential_weight * sum(home.occupants * home.essential_l_per_person
                              for home in homes) >= 2**62:
        raise ValueError("Configured objective exceeds safe integer range")
    model.maximize(essential_weight * sum(consumption) +
                   fairness_weight * sum(first_half) - sum(total_cost))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = policy.max_seconds
    solver.parameters.num_search_workers = 1
    if deterministic_limit is not None:
        if not 0 < deterministic_limit <= 10:
            raise ValueError("Invalid deterministic solver limit")
        solver.parameters.random_seed = 1
        solver.parameters.max_deterministic_time = deterministic_limit
    status = solver.solve(model)
    label = solver.status_name(status)
    valid = status in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    result = dict(status=label, objective=solver.objective_value if valid else None,
                  best_bound=solver.best_objective_bound if valid else None,
                  wall_time_seconds=solver.wall_time)
    if observe:
        observe("optimizer_result", {"stage": "primary", **result})
    if equity is not None:
        audit = {"signals": equity.model_dump(), "applied": False,
                 "reason": "primary optimum unproven"}
        if status == cp_model.OPTIMAL and (equity.priority or equity.concerns):
            # Fix each attained integer objective separately, avoiding float rounding.
            for term in (sum(consumption), sum(first_half), sum(total_cost)):
                model.add(term == solver.value(term))
            priority = sum(half for home, half in zip(homes, first_half, strict=True)
                           if home.income_group == equity.priority)
            penalties = []
            eligible = []
            for home in homes:
                if home.income_group in equity.concerns and home.water_budget_paisa:
                    budget = home.water_budget_paisa
                    excess = model.new_int_var(0, budget, "excess_" + home.id)
                    model.add_max_equality(excess, [0, sum(costs[home.id]) - 4*budget//5])
                    penalties.append(excess)
                    eligible.append(budget)
            total_need = sum(h.occupants*h.essential_l_per_person for h in homes)
            scale = max(1, sum(eligible))
            # Equal weights for priority litres / demand and excess / eligible budget.
            score = priority * scale - sum(penalties) * total_need
            before = solver.value(priority) * scale - total_need * sum(
                max(0, solver.value(sum(costs[h.id])) - 4*h.water_budget_paisa//5)
                for h in homes if h.income_group in equity.concerns)
            model.maximize(score)
            tie = cp_model.CpSolver()
            tie.parameters.copy_from(solver.parameters)
            outcome = tie.solve(model)
            found = outcome in (cp_model.OPTIMAL, cp_model.FEASIBLE)
            if observe:
                observe("optimizer_result", dict(stage="equity", status=tie.status_name(outcome),
                        objective=tie.objective_value if found else None,
                        best_bound=tie.best_objective_bound if found else None,
                        wall_time_seconds=tie.wall_time))
            after = tie.value(score) if found else None
            audit.update(before=before, after=after, scale=scale*total_need,
                         reason="no improvement" if found else "no tie incumbent",
                         tie_status=tie.status_name(outcome))
            if found and after > before:
                solver = tie
                audit.update(applied=True, reason="strictly improved tie score")
        elif status == cp_model.OPTIMAL:
            audit["reason"] = "no eligible signals"
        if observe:
            observe("equity_review", audit)
    if not valid:
        return SolveResult(plan=None, **result)
    moves = []
    for source in sources:
        if source.kind != "municipal" and solver.value(refills[source.id]):
            moves.append(Transfer(source=municipality.id, destination=source.id,
                                  litres=solver.value(refills[source.id])))
    for source in sources:
        slots = range(1, slot_caps.get(source.id, source.slots) + 1) if source.kind == "tanker" else (None,)
        for slot in slots:
            for home in homes:
                var = quantities.get((source.id, home.id, slot))
                if var is not None and solver.value(var):
                    moves.append(Transfer(source=source.id, destination=home.id,
                                          litres=solver.value(var), slot=slot))
    schedule = tuple(moves)
    fingerprint = state_hash(state)
    plan = Plan(plan_id=plan_id(environment.city.run_id, state.day, schedule, fingerprint),
                run_id=environment.city.run_id, expected_day=state.day,
                expected_state_hash=fingerprint,
                transfers=schedule, solver_status=label)
    return SolveResult(plan=plan, **result)
