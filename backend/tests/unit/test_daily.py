"""Phase 2 accounting oracles use explicit arithmetic independent of the ledger."""
from dataclasses import replace

import pytest
from pydantic import ValidationError

from app.domain.water import Settings, Transfer, defaults
from app.simulation.city import generate_snapshot
from app.simulation.daily import Environment, SCENARIOS, events


def environment(scenario="normal", **changes):
    settings = Settings(**(defaults().model_dump() | changes))
    city = generate_snapshot(42, {"E-9": 34, "F-11": 33, "I-8": 33})
    return Environment(city, settings, scenario)


def move(source, dest, litres, loss=0, slot=None):
    return Transfer(source=source, destination=dest, litres=litres, loss_l=loss, slot=slot)


def test_refill_delivery_consumption_and_money():
    env = environment(external_offer_l=0)
    original = env.initial()
    result = env.step(original, (move("M1","V1",600), move("V1","HH-001",110,10,1),
                                 move("M1","C1",400), move("C1","HH-001",50)))
    rows = result.ledger
    assert rows["M1"].closing == 9000
    assert rows["V1"].closing == 1990
    assert rows["C1"].closing == 2350
    home = result.households["HH-001"]
    assert (rows["HH-001"].opening, home.delivered_l, home.consumed_l,
            rows["HH-001"].closing, home.unmet_l) == (238,150,100,288,0)
    assert home.spent_paisa == 900 and home.remaining_budget_paisa == 9621 - 900
    assert result.revenue_paisa == {"C1": 100, "V1": 800}
    assert result.operating_cost_paisa["V1"] == 330
    assert rows["V1"].loss == result.system.loss == 10
    assert result.system.external == result.system.transfer_in == result.system.transfer_out == 0
    assert sum(r.transfer_in for r in rows.values()) == 1150
    assert env.initial() == original
    tomorrow = env.step(result.state)
    assert tomorrow.ledger["HH-001"].opening == 288
    assert tomorrow.households["HH-001"].remaining_budget_paisa == 9621


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_independent_multiday_replay(scenario):
    env = environment(scenario)
    def replay():
        state = env.initial()
        history = []
        for day in range(1, 15):
            result = env.step(state)
            openings = dict(state.stocks)
            for key, row in result.ledger.items():
                assert row.opening == openings[key]
                assert row.opening + row.external + row.transfer_in == (
                    row.closing + row.consumed + row.transfer_out + row.loss + row.outflow)
                assert 0 <= row.closing <= env.capacity[key]
            assert sum(openings.values()) + result.system.external == (
                sum(dict(result.state.stocks).values()) + result.system.consumed +
                result.system.loss + result.system.outflow)
            for key, h in env.homes.items():
                demand = h.occupants * h.essential_l_per_person
                out = result.households[key]
                assert out.consumed_l == min(demand, openings[key])
                assert out.unmet_l == demand - out.consumed_l
            assert result.state.day == day
            history.append(result)
            state = result.state
        return history
    assert replay() == replay()


@pytest.mark.parametrize("moves", [
    (move("V1","HH-100",1,slot=1),), (move("C1","HH-100",1),),
    (move("V1","HH-001",1),), (move("V1","HH-001",1,slot=3),),
    (move("V1","HH-001",1,slot=1),move("V1","HH-002",1,slot=1)),
    (move("M1","V1",2000),move("V1","HH-001",2001,slot=1)),
    (move("C1","HH-001",1501),), (move("M1","HH-002",6),),
    (move("M1","C1",2001),), (move("C1","C2",1),),
    (move("M1","missing",1),), (move("HH-001","HH-002",1),),
])
def test_infeasible_schedule_is_atomic(moves):
    env = environment()
    state = env.initial()
    with pytest.raises(ValueError):
        env.step(state, moves)
    assert state == env.initial()


def test_finance_pipe_and_source_capacity_edges():
    env = environment(pipe_limit_per_zone_l=5, external_offer_l=1000000)
    state = env.initial()
    assert env.step(state,(move("M1","HH-002",5),)).ledger["HH-002"].transfer_in == 5
    with pytest.raises(ValueError, match="pipe"):
        env.step(state,(move("M1","HH-002",5),move("M1","HH-001",1)))
    stocks = dict(state.stocks)
    stocks["M1"] = 59998
    near_full = replace(state, stocks=tuple(stocks.items()))
    assert env.step(near_full).system.external == 2
    h = env.homes["HH-001"].model_copy(update={"water_budget_paisa": 80})
    city = env.city.model_copy(update={"households": (h, *env.city.households[1:])})
    priced = Environment(city, env.settings)
    priced_state = priced.initial()
    assert priced.step(priced_state,(move("V1",h.id,10,slot=1),)).households[h.id].remaining_budget_paisa == 0
    with pytest.raises(ValueError, match="budget"):
        priced.step(priced_state,(move("V1",h.id,11,slot=1),))


def test_daily_shocks_and_routes():
    env = environment()
    state = env.initial()
    alternate = env.step(state,(move("V1","HH-003",1,slot=1),))
    path = alternate.tanker_routes["V1/1"]
    assert path[0] == env.depots["V1"] and path[-1] == env.roads.frontage["HH-003"]
    assert all(b in env.roads.edges[a] for a,b in zip(path,path[1:]))
    assert env.step(alternate.state).calendar == env.step(env.step(state).state).calendar
    draws = lambda seed: [events(seed,d,"normal",env.settings) for d in range(1,50)]
    assert draws(42) != draws(43)
    outage_day = 57
    assert events(42, outage_day, "normal", env.settings).outage
    with pytest.raises(ValueError,match="outage"):
        env.step(replace(state, day=outage_day-1),(move("M1","C1",1),))
    price_shock = environment("price-shock")
    assert price_shock.step(price_shock.initial(),(move("V1","HH-001",1,slot=1),)).revenue_paisa["V1"] == 11
    storage = environment("storage")
    assert storage.step(storage.initial(),(move("M1","C1",3000),)).ledger["C1"].closing == 5000
    assert dict(environment("combined").initial().stocks)["V1"] == 750


@pytest.mark.parametrize("litres,loss", [(0,0),(-1,0),(2,3),(1.5,0),(True,0)])
def test_reject_invalid_units(litres, loss):
    with pytest.raises(ValidationError):
        move("M1","C1",litres,loss)

def test_published_cli_fixture_replays_in_fresh_processes():
    from pathlib import Path
    import json
    import subprocess
    import sys

    backend = Path(__file__).resolve().parents[2]
    command = [sys.executable, "-m", "app.simulation.replay", "--days", "7",
               "--fixture", "../data/synthetic/phase2-fixture.json"]
    first = subprocess.check_output(command, cwd=backend)
    assert first == subprocess.check_output(command, cwd=backend)
    days = json.loads(first)["days"]
    assert len(days) == 7
    assert all(len(day["ledger"]) == 106 for day in days)
    assert days[0]["system"] == dict(opening=52337, external=17280, transfer_in=0,
                                     transfer_out=0, closing=51531, consumed=18076,
                                     loss=10, outflow=0)


def test_state_cannot_cross_seed_or_scenario():
    original = environment()
    state = original.initial()
    other_city = generate_snapshot(43, {"E-9": 34, "F-11": 33, "I-8": 33})
    other_seed = Environment(other_city, original.settings)
    other_scenario = environment("severe")
    for other in (other_seed, other_scenario):
        with pytest.raises(ValueError, match="Invalid opening state"):
            other.step(state)
    assert original.step(state).state.context_id == original.context_id


def test_zero_supply_zero_stock_and_full_household_store():
    from app.domain.water import Source
    city = generate_snapshot(42, {"E-9": 34, "F-11": 33, "I-8": 33})
    empty_homes = tuple(home.model_copy(update={"opening_stock_l": 0})
                        for home in city.households)
    city = city.model_copy(update={"households": empty_homes})
    municipal = Source(id="M1", kind="municipal", zones=("E-9", "F-11", "I-8"),
                       capacity=100, opening=0, refill_limit=0,
                       withdrawal_limit=100, price=1)
    env = Environment(city, Settings(sources=(municipal,), external_offer_l=0))
    start = env.initial()
    day = env.step(start)
    assert day.system.opening == day.system.external == day.system.closing == 0
    assert all(out.consumed_l == 0 and out.unmet_l == out.demand_l
               for out in day.households.values())
    assert day.system.residual() == 0
    home = city.households[0]
    full = dict(start.stocks)
    full["M1"] = 100
    full[home.id] = home.storage_capacity_l
    full_state = replace(start, stocks=tuple(sorted(full.items())))
    with pytest.raises(ValueError, match="capacity"):
        env.step(full_state, (move("M1", home.id, 1),))
