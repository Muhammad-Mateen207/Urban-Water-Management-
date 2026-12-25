"""Metrics calculated from executed daily outcomes and source ledgers."""

from dataclasses import dataclass

from app.simulation.daily import Day, Environment


def ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator > 0 else None


def gini(values: list[float]) -> float | None:
    total = sum(values)
    if not values or total <= 0:
        return None
    ordered = sorted(values)
    return sum((2 * i - len(ordered) - 1) * value
               for i, value in enumerate(ordered, 1)) / (len(ordered) * total)


@dataclass(frozen=True)
class Measures:
    essential_demand_l: int
    unmet_l: int
    unmet_fraction: float | None
    expenditure_paisa: int
    affordability_fraction: float | None
    affordability_by_income_group: dict[str, float | None]
    access_gini: float | None
    satisfaction_gap: float | None
    tanker_delivered_l: int
    tanker_planned_l: int
    tanker_efficiency: float | None
    tanker_completed_trips: int
    tanker_capacity_utilization: float | None
    community_withdrawal_l: int
    community_available_l: int
    community_use_fraction: float | None
    community_refill_l: int
    community_reserve_l: int
    community_depleted_count: int
    community_capacity_utilization: float | None
    physical_loss_l: int
    physical_loss_fraction: float | None
    closing_usable_l: int
    water_balance_residual_l: int
    account_balance_residual_l: dict[str, int]


def measure(environment: Environment, day: Day) -> Measures:
    homes = environment.city.households
    demand = sum(day.households[h.id].demand_l for h in homes)
    unmet = sum(day.households[h.id].unmet_l for h in homes)
    spent = sum(day.households[h.id].spent_paisa for h in homes)
    income = sum(h.daily_income_paisa for h in homes)
    burdens = {}
    satisfaction = []
    for group in ("Lower", "Middle", "Higher"):
        members = [h for h in homes if h.income_group == group]
        group_income = sum(h.daily_income_paisa for h in members)
        burdens[group] = ratio(sum(day.households[h.id].spent_paisa for h in members),
                               group_income)
        group_demand = sum(day.households[h.id].demand_l for h in members)
        if group_demand:
            satisfaction.append(sum(day.households[h.id].consumed_l for h in members) /
                                group_demand)
    access = [day.households[h.id].consumed_l / h.occupants for h in homes]
    tanker = {source.id: source for source in environment.settings.sources
              if source.kind == "tanker"}
    community = {source.id: source for source in environment.settings.sources
                 if source.kind == "community"}
    tanker_moves = [move for move in day.transfers if move.source in tanker]
    tanker_planned = sum(move.litres for move in tanker_moves)
    tanker_delivered = sum(move.litres - move.loss_l for move in tanker_moves)
    community_moves = [move for move in day.transfers
                       if move.source in community and move.destination in environment.homes]
    community_withdrawal = sum(move.litres for move in community_moves)
    community_refill = sum(day.ledger[key].transfer_in for key in community)
    community_available = sum(max(0, day.ledger[key].opening - source.reserve)
                              for key, source in community.items()) + community_refill
    community_closing = sum(day.ledger[key].closing for key in community)
    community_capacity = sum(source.capacity for source in community.values())
    system = day.system
    return Measures(
        essential_demand_l=demand,
        unmet_l=unmet,
        unmet_fraction=ratio(unmet, demand),
        expenditure_paisa=spent,
        affordability_fraction=ratio(spent, income),
        affordability_by_income_group=burdens,
        access_gini=gini(access),
        satisfaction_gap=max(satisfaction) - min(satisfaction) if satisfaction else None,
        tanker_delivered_l=tanker_delivered,
        tanker_planned_l=tanker_planned,
        tanker_efficiency=ratio(tanker_delivered, tanker_planned),
        tanker_completed_trips=len(tanker_moves),
        tanker_capacity_utilization=ratio(tanker_planned, sum(
            source.vehicle_l * source.slots for source in tanker.values())),
        community_withdrawal_l=community_withdrawal,
        community_available_l=community_available,
        community_use_fraction=ratio(community_withdrawal, community_available),
        community_refill_l=community_refill,
        community_reserve_l=sum(source.reserve for source in community.values()),
        community_depleted_count=sum(day.ledger[key].closing <= source.reserve
                                     for key, source in community.items()),
        community_capacity_utilization=ratio(community_closing, community_capacity),
        physical_loss_l=system.loss,
        physical_loss_fraction=ratio(system.loss, system.opening + system.external),
        closing_usable_l=system.closing,
        water_balance_residual_l=system.residual(),
        account_balance_residual_l={key: row.residual() for key, row in day.ledger.items()},
    )
