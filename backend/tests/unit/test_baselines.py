"""Hand-checkable baseline behaviours and common metric denominators."""

import pytest

from app.domain.water import Settings, Transfer, defaults
from app.policies.baselines import fixed_rules, traditional_abm
from app.research.metrics import gini, measure, ratio
from app.simulation.city import generate_snapshot
from app.simulation.daily import Environment, SCENARIOS


def environment(scenario="normal", settings=None):
    city = generate_snapshot(42, {"E-9": 34, "F-11": 33, "I-8": 33})
    return Environment(city, settings or defaults(), scenario)


def test_fixed_quota_and_independent_policy():
    env = environment()
    state = env.initial()
    result = fixed_rules(env, state)
    assert result.arm == "E1"
    assert all(move.source == "M1" and move.litres <= 75 for move in result.day.transfers)
    assert result.day.households["HH-001"].requested_l == 0
    assert result.day.state.day == 1
    assert state == env.initial()
    assert result == fixed_rules(env, state)
    assert measure(env, result.day).water_balance_residual_l == 0


def test_traditional_agents_replenish_and_serve():
    env = environment()
    result = traditional_abm(env, env.initial())
    assert result.arm == "E2"
    assert any(move.destination in env.sources for move in result.day.transfers)
    assert any(move.source.startswith("C") for move in result.day.transfers)
    second = traditional_abm(env, result.day.state)
    assert any(move.source.startswith("V") for move in second.day.transfers)
    assert result.day.system.residual() == 0
    metrics = measure(env, result.day)
    assert metrics.community_refill_l > 0
    assert metrics.community_withdrawal_l > 0
    assert metrics.expenditure_paisa == sum(out.spent_paisa for out in result.day.households.values())
    assert all(residual == 0 for residual in metrics.account_balance_residual_l.values())


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_matched_offline_arms_and_replay(scenario):
    env = environment(scenario)
    def run(policy):
        state = env.initial()
        results = []
        for _ in range(3):
            result = policy(env, state)
            metrics = measure(env, result.day)
            assert result.day.calendar.day == state.day + 1
            assert metrics.unmet_l == sum(out.unmet_l for out in result.day.households.values())
            assert metrics.water_balance_residual_l == 0
            assert all(value == 0 for value in metrics.account_balance_residual_l.values())
            results.append((result, metrics))
            state = result.day.state
        return results
    e1 = run(fixed_rules)
    e2 = run(traditional_abm)
    assert e1 == run(fixed_rules)
    assert e2 == run(traditional_abm)
    assert [r.day.calendar for r, _ in e1] == [r.day.calendar for r, _ in e2]
    assert e1[0][0].day.transfers != e2[0][0].day.transfers


def test_metrics_hand_worked_and_zero_denominators():
    env = environment(settings=Settings(sources=defaults().sources, external_offer_l=0))
    state = env.initial()
    day = env.step(state, (
        Transfer(source="M1", destination="V1", litres=600),
        Transfer(source="V1", destination="HH-001", litres=110, loss_l=10, slot=1),
        Transfer(source="M1", destination="C1", litres=400),
        Transfer(source="C1", destination="HH-001", litres=50),
    ))
    metrics = measure(env, day)
    assert metrics.tanker_planned_l == 110
    assert metrics.tanker_delivered_l == 100
    assert metrics.tanker_efficiency == 100 / 110
    assert metrics.community_withdrawal_l == 50
    assert metrics.community_refill_l == 400
    assert metrics.physical_loss_l == 10
    assert metrics.physical_loss_fraction == 10 / 52337
    assert metrics.closing_usable_l == day.system.closing
    assert metrics.water_balance_residual_l == 0
    assert ratio(0, 0) is None
    assert gini([0, 0]) is None
    assert gini([0, 1]) == .5
    empty = measure(env, env.step(state))
    assert empty.tanker_efficiency is None
    assert empty.community_use_fraction == 0


def test_baseline_cli_records_matched_inputs_and_raw_outcomes():
    import json
    from pathlib import Path
    import subprocess
    import sys

    backend = Path(__file__).resolve().parents[2]
    records = {}
    for arm in ("E1", "E2"):
        command = [sys.executable, "-m", "app.research.baseline_replay", "--arm", arm,
                   "--scenario", "moderate", "--seed", "42", "--days", "2"]
        payload = subprocess.check_output(command, cwd=backend)
        assert payload == subprocess.check_output(command, cwd=backend)
        records[arm] = json.loads(payload)
        assert len(records[arm]["days"]) == 2
        assert all(len(day["households"]) == 100 and len(day["ledger"]) == 106
                   for day in records[arm]["days"])
    assert records["E1"]["settings"] == records["E2"]["settings"]
    assert [day["calendar"] for day in records["E1"]["days"]] == [
        day["calendar"] for day in records["E2"]["days"]]
    assert records["E1"]["days"][1]["transfers"] != records["E2"]["days"][1]["transfers"]
