from __future__ import annotations

from dataclasses import dataclass


class PlanningError(ValueError):
    """Raised when a scenario or action violates a planning invariant."""


@dataclass(frozen=True)
class SupplierOption:
    supplier_id: str
    lead_days: int
    moq: int
    pack_size: int
    max_daily_qty: int
    unit_cost_cents: int


@dataclass(frozen=True)
class Scenario:
    days: tuple[str, ...]
    origin: str
    destination: str
    initial_inventory: dict[str, int]
    demand: dict[str, tuple[int, ...]]
    fixed_arrivals: dict[str, tuple[int, ...]]
    safety_stock: dict[str, int]
    facility_capacity: dict[str, int]
    transit_days: int
    lane_daily_capacity: int
    transfer_cost_cents: int
    holding_cost_cents: int
    lost_sale_penalty_cents: int
    safety_shortfall_penalty_cents: int
    supplier: SupplierOption | None = None

    @property
    def facilities(self) -> tuple[str, str]:
        return self.origin, self.destination

    def validate(self) -> None:
        horizon = len(self.days)
        if horizon == 0 or len(set(self.days)) != horizon:
            raise PlanningError("days must be non-empty and unique")
        if self.origin == self.destination:
            raise PlanningError("lane endpoints must differ")
        if self.transit_days < 1:
            raise PlanningError("transit time must be at least one day")
        numeric = (self.lane_daily_capacity, self.transfer_cost_cents, self.holding_cost_cents, self.lost_sale_penalty_cents, self.safety_shortfall_penalty_cents)
        if any(type(value) is not int or value < 0 for value in numeric):
            raise PlanningError("costs and capacities must be nonnegative integers")
        for facility in self.facilities:
            if facility not in self.initial_inventory or facility not in self.demand or facility not in self.fixed_arrivals:
                raise PlanningError(f"missing data for {facility}")
            values = (self.initial_inventory[facility], self.safety_stock[facility], self.facility_capacity[facility])
            if any(type(value) is not int or value < 0 for value in values):
                raise PlanningError("inventory, safety stock, and capacity must be nonnegative integers")
            if self.initial_inventory[facility] > self.facility_capacity[facility]:
                raise PlanningError("initial inventory exceeds facility capacity")
            if len(self.demand[facility]) != horizon or len(self.fixed_arrivals[facility]) != horizon:
                raise PlanningError("daily vectors must match the horizon")
            if any(type(value) is not int or value < 0 for value in (*self.demand[facility], *self.fixed_arrivals[facility])):
                raise PlanningError("daily demand and arrivals must be nonnegative integers")
        if self.supplier:
            s = self.supplier
            if s.lead_days < 1 or s.moq < 0 or s.pack_size <= 0 or s.max_daily_qty < 0 or s.unit_cost_cents < 0:
                raise PlanningError("invalid supplier option")


@dataclass(frozen=True)
class TransferAction:
    dispatch_day: int
    quantity: int


@dataclass(frozen=True)
class ProcurementAction:
    order_day: int
    quantity: int


@dataclass(frozen=True)
class DailyBalance:
    day: str
    facility: str
    opening: int
    fixed_arrivals: int
    action_arrivals: int
    outgoing: int
    demand: int
    served: int
    unmet: int
    ending: int
    safety_shortfall: int


@dataclass(frozen=True)
class SimulationResult:
    balances: tuple[DailyBalance, ...]
    transfer_units: int
    procurement_units: int
    total_demand: int
    total_served: int
    total_unmet: int
    ending_inventory: int
    purchase_cost_cents: int
    transfer_cost_cents: int
    holding_cost_cents: int
    lost_sale_cost_cents: int
    safety_shortfall_cost_cents: int
    objective_cents: int

    @property
    def fill_rate(self) -> float | None:
        return None if self.total_demand == 0 else self.total_served / self.total_demand


@dataclass(frozen=True)
class PlanResult:
    status: str
    transfers: tuple[TransferAction, ...]
    procurements: tuple[ProcurementAction, ...]
    simulation: SimulationResult | None
    method: str
    objective_bound_cents: int | None = None
    solver_runtime_seconds: float | None = None
    optimality_gap: float | None = None
