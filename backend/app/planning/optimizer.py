from __future__ import annotations

from time import perf_counter

from ortools.sat.python import cp_model

from .models import PlanResult, ProcurementAction, Scenario, TransferAction
from .simulator import simulate


def optimize(scenario: Scenario, *, minimum_fill_rate: float | None = None, max_seconds: float = 5.0) -> PlanResult:
    scenario.validate()
    horizon = len(scenario.days)
    model = cp_model.CpModel()
    x = [model.new_int_var(0, scenario.lane_daily_capacity, f"transfer_{t}") for t in range(horizon)]
    for t in range(horizon):
        if t + scenario.transit_days >= horizon:
            model.add(x[t] == 0)

    q = []
    if scenario.supplier:
        supplier = scenario.supplier
        max_packs = supplier.max_daily_qty // supplier.pack_size
        for t in range(horizon):
            packs = model.new_int_var(0, max_packs, f"packs_{t}")
            qty = model.new_int_var(0, supplier.max_daily_qty, f"procurement_{t}")
            active = model.new_bool_var(f"order_active_{t}")
            model.add(qty == packs * supplier.pack_size)
            model.add(qty == 0).only_enforce_if(active.negated())
            model.add(qty >= supplier.moq).only_enforce_if(active)
            model.add(qty <= supplier.max_daily_qty * active)
            if t + supplier.lead_days >= horizon:
                model.add(qty == 0)
            q.append(qty)
    else:
        q = [model.new_constant(0) for _ in range(horizon)]

    inventory: dict[tuple[str, int], cp_model.IntVar] = {}
    served: dict[tuple[str, int], cp_model.IntVar] = {}
    unmet: dict[tuple[str, int], cp_model.IntVar] = {}
    shortfall: dict[tuple[str, int], cp_model.IntVar] = {}
    for facility in scenario.facilities:
        for t in range(horizon):
            capacity = scenario.facility_capacity[facility]
            demand = scenario.demand[facility][t]
            inventory[facility, t] = model.new_int_var(0, capacity, f"inventory_{facility}_{t}")
            served[facility, t] = model.new_int_var(0, demand, f"served_{facility}_{t}")
            unmet[facility, t] = model.new_int_var(0, demand, f"unmet_{facility}_{t}")
            shortfall[facility, t] = model.new_int_var(0, scenario.safety_stock[facility], f"shortfall_{facility}_{t}")
            model.add(served[facility, t] + unmet[facility, t] == demand)
            model.add(shortfall[facility, t] >= scenario.safety_stock[facility] - inventory[facility, t])
            previous = scenario.initial_inventory[facility] if t == 0 else inventory[facility, t - 1]
            action_arrivals = 0
            outgoing = 0
            if facility == scenario.destination:
                if t >= scenario.transit_days:
                    action_arrivals += x[t - scenario.transit_days]
                if scenario.supplier and t >= scenario.supplier.lead_days:
                    action_arrivals += q[t - scenario.supplier.lead_days]
            if facility == scenario.origin:
                outgoing = x[t]
            model.add(inventory[facility, t] == previous + scenario.fixed_arrivals[facility][t] + action_arrivals - outgoing - served[facility, t])

    total_demand = sum(sum(values) for values in scenario.demand.values())
    if minimum_fill_rate is not None:
        if not 0 <= minimum_fill_rate <= 1:
            raise ValueError("minimum_fill_rate must be between zero and one")
        required = int(total_demand * minimum_fill_rate + 0.999999)
        model.add(sum(served.values()) >= required)

    objective = (
        sum(x) * scenario.transfer_cost_cents
        + sum(q) * (scenario.supplier.unit_cost_cents if scenario.supplier else 0)
        + sum(inventory.values()) * scenario.holding_cost_cents
        + sum(unmet.values()) * scenario.lost_sale_penalty_cents
        + sum(shortfall.values()) * scenario.safety_shortfall_penalty_cents
    )
    model.minimize(objective)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max_seconds
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 42
    started = perf_counter()
    status_code = solver.solve(model)
    runtime = perf_counter() - started
    status = solver.status_name(status_code)
    if status not in {"OPTIMAL", "FEASIBLE"}:
        return PlanResult(status, (), (), None, "ortools_cp_sat", solver_runtime_seconds=runtime)
    transfers = tuple(TransferAction(t, solver.value(x[t])) for t in range(horizon) if solver.value(x[t]))
    procurements = tuple(ProcurementAction(t, solver.value(q[t])) for t in range(horizon) if solver.value(q[t]))
    result = simulate(scenario, transfers, procurements)
    bound = round(solver.best_objective_bound)
    gap = 0.0 if result.objective_cents == 0 and bound == 0 else abs(result.objective_cents - bound) / max(1, abs(result.objective_cents))
    return PlanResult(status, transfers, procurements, result, "ortools_cp_sat", bound, runtime, gap)
