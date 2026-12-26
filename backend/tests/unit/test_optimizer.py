"""Small arithmetic fixtures and independent proposal review."""

from dataclasses import replace

import pytest
from pydantic import ValidationError

from app.domain.water import Settings, Source, Transfer, defaults
from app.optimization.allocation import Plan, Policy, optimize, plan_id, state_hash
from app.research.metrics import measure
from app.simulation.city import generate_snapshot
from app.simulation.daily import Environment
from app.validation.plan import validate, zero_delivery_fallback


def tiny(municipal_l=3, budget=10, pipe_limit=3, community=False):
    city = generate_snapshot(42, {"E-9": 34, "F-11": 33, "I-8": 33})
    homes = []
    for index, home in enumerate(city.households):
        if index < 2:
            homes.append(home.model_copy(update={
                "occupants": 1, "essential_l_per_person": 5, "opening_stock_l": 0,
                "storage_capacity_l": 20, "water_budget_paisa": budget,
            }))
        else:
            homes.append(home.model_copy(update={
                "occupants": 1, "essential_l_per_person": 1, "opening_stock_l": 1,
                "storage_capacity_l": max(1, home.storage_capacity_l),
            }))
    city = city.model_copy(update={"households": tuple(homes)})
    municipal = Source(id="M1", kind="municipal", zones=("E-9", "F-11", "I-8"),
                       capacity=100, opening=municipal_l, refill_limit=0,
                       withdrawal_limit=100, price=2)
    sources = (municipal,)
    if community:
        tank = Source(id="C1", kind="community", zones=("E-9",),
                      capacity=20, opening=0, reserve=0, refill_limit=20,
                      withdrawal_limit=20, price=1)
        sources += (tank,)
    env = Environment(city, Settings(sources=sources, external_offer_l=0,
                                     pipe_limit_per_zone_l=pipe_limit))
    return env, env.initial()


def test_hand_solved_capacity_and_budget():
    env, state = tiny(municipal_l=3, budget=4)
    solved = optimize(env, state)
    assert solved.status == "OPTIMAL"
    assert solved.objective == solved.best_bound
    assert solved.plan is not None
    reviewed = validate(env, state, solved.plan)
    assert reviewed.feasible and reviewed.projected is not None
    assert sum(move.litres for move in solved.plan.transfers) == 3
    assert sum(reviewed.projected.households[h.id].consumed_l
               for h in env.city.households[:2]) == 3
    assert all(out.spent_paisa <= env.homes[key].water_budget_paisa
               for key, out in reviewed.projected.households.items())
    assert measure(env, reviewed.projected).water_balance_residual_l == 0
    assert all(move.litres <= 2 for move in solved.plan.transfers)


def test_secondary_access_priority_on_equal_total_water():
    env, state = tiny(municipal_l=7, budget=20, pipe_limit=7)
    solved = optimize(env, state)
    assert solved.status == "OPTIMAL"
    assert solved.plan is not None
    reviewed = validate(env, state, solved.plan)
    assert reviewed.feasible and reviewed.projected is not None
    assert sorted(reviewed.projected.households[h.id].consumed_l
                  for h in env.city.households[:2]) == [3, 4]


def test_refill_is_internal_and_fills_only_eligible_home():
    env, state = tiny(municipal_l=8, pipe_limit=0, community=True)
    solved = optimize(env, state, Policy(allow_tanker=False))
    assert solved.plan is not None
    reviewed = validate(env, state, solved.plan)
    assert reviewed.feasible and reviewed.projected is not None
    assert any(move.source == "M1" and move.destination == "C1"
               for move in solved.plan.transfers)
    assert any(move.source == "C1" and move.destination.startswith("HH-")
               for move in solved.plan.transfers)
    assert reviewed.projected.system.external == 0
    assert reviewed.projected.system.residual() == 0


def test_infeasible_minimum_and_time_limit():
    env, state = tiny(municipal_l=0)
    infeasible = optimize(env, state, Policy(minimum_consumed_l=1))
    assert infeasible.status == "INFEASIBLE"
    assert infeasible.plan is None
    city = generate_snapshot(42, {"E-9": 34, "F-11": 33, "I-8": 33})
    full = Environment(city, defaults())
    timeout = optimize(full, full.initial(), Policy(max_seconds=1e-9))
    assert timeout.status == "UNKNOWN"
    assert timeout.plan is None
    fallback = zero_delivery_fallback(env, state)
    assert fallback.solver_status == "FALLBACK"
    assert validate(env, state, fallback).feasible
    assert state == env.initial()


def test_stale_invalid_and_fabricated_plans_rejected():
    env, state = tiny()
    solved = optimize(env, state)
    assert solved.plan is not None
    plan = solved.plan
    assert not validate(env, replace(state, day=1), plan).feasible
    changed = dict(state.stocks)
    changed["M1"] -= 1
    altered_state = replace(state, stocks=tuple(sorted(changed.items())))
    assert validate(env, altered_state, plan).reason == "Opening state changed"
    assert not validate(env, state, plan.model_copy(update={"plan_id": "fabricated"})).feasible
    bad = (Transfer(source="M1", destination="HH-999", litres=1),)
    fingerprint = state_hash(state)
    invalid = Plan(plan_id=plan_id(plan.run_id, state.day, bad, fingerprint), run_id=plan.run_id,
                   expected_day=state.day, expected_state_hash=fingerprint,
                   transfers=bad, solver_status="FEASIBLE")
    assert not validate(env, state, invalid).feasible
    with pytest.raises(ValidationError):
        Plan.model_validate(plan.model_dump() | {"unknown": "field"})
    too_much = (Transfer(source="M1", destination="HH-001", litres=4),)
    candidate = Plan(plan_id=plan_id(plan.run_id, 0, too_much, fingerprint), run_id=plan.run_id,
                     expected_day=0, expected_state_hash=fingerprint,
                     transfers=too_much, solver_status="FEASIBLE")
    assert not validate(env, state, candidate).feasible
    tight, tight_state = tiny(budget=4)
    costly = (Transfer(source="M1", destination="HH-001", litres=3),)
    tight_hash = state_hash(tight_state)
    candidate = Plan(plan_id=plan_id(tight.city.run_id, 0, costly, tight_hash),
                     run_id=tight.city.run_id, expected_day=0,
                     expected_state_hash=tight_hash,
                     transfers=costly, solver_status="FEASIBLE")
    assert not validate(tight, tight_state, candidate).feasible


def test_tanker_slots_and_route_validator():
    city = generate_snapshot(42, {"E-9": 34, "F-11": 33, "I-8": 33})
    env = Environment(city, defaults())
    state = env.initial()
    moves = (Transfer(source="V1", destination="HH-001", litres=10, slot=2),
             Transfer(source="V1", destination="HH-003", litres=10, slot=1))
    fingerprint = state_hash(state)
    plan = Plan(plan_id=plan_id(city.run_id, 0, moves, fingerprint), run_id=city.run_id,
                expected_day=0, expected_state_hash=fingerprint,
                transfers=moves, solver_status="FEASIBLE")
    assert not validate(env, state, plan).feasible


def test_optimizer_and_review_reject_foreign_state():
    first, state = tiny()
    second, _ = tiny(municipal_l=4)
    with pytest.raises(ValueError, match="Invalid opening state"):
        optimize(second, state)
    plan = optimize(first, state).plan
    assert plan is not None
    assert validate(second, state, plan).reason == "State belongs to another environment"


@pytest.mark.parametrize("stocks", (
    (("M1", -1),),
    (("M1", 101),),
    (("M1", True),),
))
def test_optimizer_rejects_malformed_opening_balances(stocks):
    env, state = tiny()
    changed = dict(state.stocks)
    changed.update(stocks)
    invalid = replace(state, stocks=tuple(sorted(changed.items())))
    with pytest.raises(ValueError, match="Invalid opening state"):
        optimize(env, invalid)


def test_solver_assigns_bounded_tanker_trips():
    base, _ = tiny(municipal_l=0, pipe_limit=0)
    municipal = base.settings.sources[0]
    tanker = Source(id="V1", kind="tanker", zones=("E-9",), capacity=4,
                    opening=4, refill_limit=0, withdrawal_limit=4, price=1,
                    vehicle_l=2, slots=2, max_roundtrip_units=600)
    env = Environment(base.city, Settings(sources=(municipal, tanker),
                                          external_offer_l=0,
                                          pipe_limit_per_zone_l=0))
    state = env.initial()
    solved = optimize(env, state)
    assert solved.plan is not None
    trips = [move for move in solved.plan.transfers if move.source == "V1"]
    assert len(trips) == 2
    assert [move.slot for move in trips] == [1, 2]
    assert sum(move.litres for move in trips) == 4
    reviewed = validate(env, state, solved.plan)
    assert reviewed.feasible and reviewed.projected is not None
    assert len(reviewed.projected.tanker_routes) == 2
    short_range = tanker.model_copy(update={"max_roundtrip_units": 1})
    far = Environment(base.city, Settings(sources=(municipal, short_range),
                                          external_offer_l=0,
                                          pipe_limit_per_zone_l=0))
    far_plan = optimize(far, far.initial()).plan
    assert far_plan is not None
    assert all(move.destination == "HH-001" for move in far_plan.transfers
               if move.source == "V1")


def test_zero_resource_solver_has_honest_metrics():
    from app.research.metrics import measure
    city = generate_snapshot(42, {"E-9": 34, "F-11": 33, "I-8": 33})
    city = city.model_copy(update={"households": tuple(
        home.model_copy(update={"opening_stock_l": 0, "water_budget_paisa": 0})
        for home in city.households)})
    municipal = Source(id="M1", kind="municipal", zones=("E-9", "F-11", "I-8"),
                       capacity=1, opening=0, refill_limit=0,
                       withdrawal_limit=0, price=1)
    env = Environment(city, Settings(sources=(municipal,), external_offer_l=0))
    state = env.initial()
    solution = optimize(env, state)
    assert solution.status == "OPTIMAL" and solution.plan is not None
    assert solution.plan.transfers == ()
    review = validate(env, state, solution.plan)
    assert review.feasible and review.projected is not None
    metrics = measure(env, review.projected)
    assert metrics.unmet_l == metrics.essential_demand_l
    assert metrics.access_gini is None
    assert metrics.tanker_efficiency is None
    assert metrics.community_use_fraction is None


@pytest.mark.parametrize("scenario", ("normal", "severe", "price-shock", "combined"))
def test_full_city_candidate_survives_independent_review(scenario):
    city = generate_snapshot(42, {"E-9": 34, "F-11": 33, "I-8": 33})
    env = Environment(city, defaults(), scenario)
    state = env.initial()
    for _ in range(2):
        solved = optimize(env, state)
        assert solved.status in ("OPTIMAL", "FEASIBLE")
        assert solved.plan is not None
        reviewed = validate(env, state, solved.plan)
        assert reviewed.feasible, reviewed.reason
        assert reviewed.projected is not None
        assert reviewed.projected.system.residual() == 0
        state = reviewed.projected.state
