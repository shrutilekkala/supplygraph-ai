from __future__ import annotations

from collections import defaultdict

from .models import DailyBalance, PlanningError, ProcurementAction, Scenario, SimulationResult, TransferAction


def simulate(
    scenario: Scenario,
    transfers: tuple[TransferAction, ...] = (),
    procurements: tuple[ProcurementAction, ...] = (),
) -> SimulationResult:
    """Replay a plan independently from the optimizer using daily conservation."""
    scenario.validate()
    horizon = len(scenario.days)
    dispatched: dict[int, int] = defaultdict(int)
    transfer_arrivals: dict[int, int] = defaultdict(int)
    procurement_arrivals: dict[int, int] = defaultdict(int)
    for action in transfers:
        _validate_action(action.dispatch_day, action.quantity, horizon, "transfer")
        arrival = action.dispatch_day + scenario.transit_days
        if arrival >= horizon and action.quantity:
            raise PlanningError("transfer arrives beyond the horizon")
        dispatched[action.dispatch_day] += action.quantity
        transfer_arrivals[arrival] += action.quantity
    if any(qty > scenario.lane_daily_capacity for qty in dispatched.values()):
        raise PlanningError("lane daily capacity exceeded")
    for action in procurements:
        if scenario.supplier is None:
            raise PlanningError("procurement action supplied without supplier option")
        _validate_action(action.order_day, action.quantity, horizon, "procurement")
        supplier = scenario.supplier
        if action.quantity and (action.quantity < supplier.moq or action.quantity % supplier.pack_size != 0):
            raise PlanningError("procurement violates MOQ or pack size")
        if action.quantity > supplier.max_daily_qty:
            raise PlanningError("supplier daily capacity exceeded")
        arrival = action.order_day + supplier.lead_days
        if arrival >= horizon and action.quantity:
            raise PlanningError("procurement arrives beyond the horizon")
        procurement_arrivals[arrival] += action.quantity
    ordered: dict[int, int] = defaultdict(int)
    for action in procurements:
        ordered[action.order_day] += action.quantity
    if scenario.supplier and any(qty > scenario.supplier.max_daily_qty for qty in ordered.values()):
        raise PlanningError("supplier daily capacity exceeded")

    inventory = dict(scenario.initial_inventory)
    balances: list[DailyBalance] = []
    served_total = unmet_total = demand_total = holding_units = safety_shortfall_units = 0
    for day_index, day in enumerate(scenario.days):
        for facility in scenario.facilities:
            opening = inventory[facility]
            fixed = scenario.fixed_arrivals[facility][day_index]
            action_arrivals = transfer_arrivals[day_index] if facility == scenario.destination else 0
            if facility == scenario.destination:
                action_arrivals += procurement_arrivals[day_index]
            outgoing = dispatched[day_index] if facility == scenario.origin else 0
            available = opening + fixed + action_arrivals
            if outgoing > available:
                raise PlanningError("transfer exceeds origin inventory available at dispatch")
            available -= outgoing
            demand = scenario.demand[facility][day_index]
            served = min(available, demand)
            unmet = demand - served
            ending = available - served
            if ending > scenario.facility_capacity[facility]:
                raise PlanningError("ending inventory exceeds facility capacity")
            safety_shortfall = max(0, scenario.safety_stock[facility] - ending)
            inventory[facility] = ending
            demand_total += demand
            served_total += served
            unmet_total += unmet
            holding_units += ending
            safety_shortfall_units += safety_shortfall
            balances.append(DailyBalance(day, facility, opening, fixed, action_arrivals, outgoing, demand, served, unmet, ending, safety_shortfall))

    transfer_units = sum(dispatched.values())
    procurement_units = sum(action.quantity for action in procurements)
    purchase_cost = procurement_units * (scenario.supplier.unit_cost_cents if scenario.supplier else 0)
    transfer_cost = transfer_units * scenario.transfer_cost_cents
    holding_cost = holding_units * scenario.holding_cost_cents
    lost_cost = unmet_total * scenario.lost_sale_penalty_cents
    safety_cost = safety_shortfall_units * scenario.safety_shortfall_penalty_cents
    return SimulationResult(
        tuple(balances), transfer_units, procurement_units, demand_total, served_total, unmet_total,
        sum(inventory.values()), purchase_cost, transfer_cost, holding_cost, lost_cost, safety_cost,
        purchase_cost + transfer_cost + holding_cost + lost_cost + safety_cost,
    )


def _validate_action(day: int, quantity: int, horizon: int, label: str) -> None:
    if type(day) is not int or not 0 <= day < horizon:
        raise PlanningError(f"{label} day outside horizon")
    if type(quantity) is not int or quantity < 0:
        raise PlanningError(f"{label} quantity must be a nonnegative integer")
