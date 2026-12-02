from __future__ import annotations

from .models import PlanResult, Scenario, TransferAction
from .simulator import simulate


def do_nothing(scenario: Scenario) -> PlanResult:
    return PlanResult("FEASIBLE", (), (), simulate(scenario), "do_nothing")


def rule_based(scenario: Scenario) -> PlanResult:
    """Transfer future destination shortages greedily while respecting supply and lane capacity."""
    origin_available = scenario.initial_inventory[scenario.origin]
    destination_available = scenario.initial_inventory[scenario.destination]
    actions: list[TransferAction] = []
    for day in range(len(scenario.days)):
        if day < len(scenario.days) - scenario.transit_days:
            arrival_day = day + scenario.transit_days
            projected = destination_available + sum(scenario.fixed_arrivals[scenario.destination][day:arrival_day + 1])
            projected -= sum(scenario.demand[scenario.destination][day:arrival_day + 1])
            shortage = max(0, -projected)
            quantity = min(shortage, scenario.lane_daily_capacity, origin_available)
            if quantity:
                actions.append(TransferAction(day, quantity))
                origin_available -= quantity
                destination_available += quantity
        destination_available = max(0, destination_available + scenario.fixed_arrivals[scenario.destination][day] - scenario.demand[scenario.destination][day])
        origin_available = max(0, origin_available + scenario.fixed_arrivals[scenario.origin][day] - scenario.demand[scenario.origin][day])
    transfers = tuple(actions)
    return PlanResult("FEASIBLE", transfers, (), simulate(scenario, transfers), "greedy_rule")

