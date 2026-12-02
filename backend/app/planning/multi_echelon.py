from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from math import ceil
from time import perf_counter

from ortools.sat.python import cp_model

from .models import PlanningError


@dataclass(frozen=True)
class NetworkFacility:
    facility_id: str
    facility_type: str
    capacity_units: int
    sales_channels: tuple[str, ...] = ()


@dataclass(frozen=True)
class SupplyOption:
    option_id: str
    source_id: str
    destination_id: str
    sku: str
    lead_days: int
    moq: int
    pack_size: int
    max_daily_units: int
    purchase_cost_cents: int
    transport_cost_cents: int


@dataclass(frozen=True)
class NetworkLane:
    lane_id: str
    origin_id: str
    destination_id: str
    lead_days: int
    daily_capacity_units: int
    unit_cost_cents: int


@dataclass(frozen=True)
class NetworkScenario:
    scenario_id: str
    days: tuple[str, ...]
    skus: tuple[str, ...]
    facilities: tuple[NetworkFacility, ...]
    initial_inventory: dict[tuple[str, str], int]
    demand: dict[tuple[str, str], tuple[int, ...]]
    fixed_arrivals: dict[tuple[str, str], tuple[int, ...]]
    holding_cost_cents: dict[str, int]
    lost_sale_penalty_cents: dict[str, int]
    supply_options: tuple[SupplyOption, ...]
    source_daily_capacity: dict[str, int]
    lanes: tuple[NetworkLane, ...]

    def validate(self) -> None:
        horizon=len(self.days); ids={facility.facility_id for facility in self.facilities}
        if not horizon or len(set(self.days))!=horizon or not self.skus:raise PlanningError("network horizon and SKUs must be non-empty")
        if len(ids)!=len(self.facilities):raise PlanningError("facility IDs must be unique")
        for facility in self.facilities:
            if facility.capacity_units<0:raise PlanningError("facility capacity must be nonnegative")
        for facility_id in ids:
            total=0
            for sku in self.skus:
                key=(facility_id,sku)
                if key not in self.initial_inventory or key not in self.demand or key not in self.fixed_arrivals:raise PlanningError(f"missing network data for {key}")
                vectors=(*self.demand[key],*self.fixed_arrivals[key]); initial=self.initial_inventory[key]
                if len(self.demand[key])!=horizon or len(self.fixed_arrivals[key])!=horizon or initial<0 or any(type(v) is not int or v<0 for v in vectors):raise PlanningError("invalid network inventory or daily vector")
                total+=initial
            if total>next(f.capacity_units for f in self.facilities if f.facility_id==facility_id):raise PlanningError("initial shared storage capacity exceeded")
        if set(self.holding_cost_cents)!=set(self.skus) or set(self.lost_sale_penalty_cents)!=set(self.skus):raise PlanningError("cost maps must cover every SKU")
        for option in self.supply_options:
            if option.destination_id not in ids or option.sku not in self.skus or option.source_id not in self.source_daily_capacity:raise PlanningError("supply option references unknown network entity")
            if option.lead_days<1 or option.moq<0 or option.pack_size<=0 or option.max_daily_units<0 or min(option.purchase_cost_cents,option.transport_cost_cents)<0:raise PlanningError("invalid supply option")
        for lane in self.lanes:
            if lane.origin_id not in ids or lane.destination_id not in ids or lane.origin_id==lane.destination_id:raise PlanningError("invalid network lane endpoint")
            if lane.lead_days<1 or lane.daily_capacity_units<0 or lane.unit_cost_cents<0:raise PlanningError("invalid network lane")


@dataclass(frozen=True)
class SupplyAction:
    option_id: str
    order_day: int
    quantity: int


@dataclass(frozen=True)
class NetworkTransferAction:
    lane_id: str
    sku: str
    dispatch_day: int
    quantity: int


@dataclass(frozen=True)
class NetworkSimulation:
    total_demand: int
    served_units: int
    unmet_units: int
    ending_inventory: int
    purchase_cost_cents: int
    inbound_transport_cost_cents: int
    transfer_cost_cents: int
    holding_cost_cents: int
    lost_sale_cost_cents: int
    objective_cents: int
    constraint_violations: tuple[str, ...]

    @property
    def fill_rate(self) -> float | None:
        return None if self.total_demand==0 else self.served_units/self.total_demand


@dataclass(frozen=True)
class NetworkPlan:
    method: str
    status: str
    supplies: tuple[SupplyAction, ...]
    transfers: tuple[NetworkTransferAction, ...]
    simulation: NetworkSimulation | None
    runtime_seconds: float
    objective_bound_cents: int | None = None
    optimality_gap: float | None = None


def simulate_network(scenario:NetworkScenario,supplies:tuple[SupplyAction,...]=(),transfers:tuple[NetworkTransferAction,...]=())->NetworkSimulation:
    scenario.validate(); horizon=len(scenario.days); facilities={f.facility_id:f for f in scenario.facilities}; options={x.option_id:x for x in scenario.supply_options}; lanes={x.lane_id:x for x in scenario.lanes}
    supply_by_day=defaultdict(int); supply_arrivals=defaultdict(int); transfer_by_day=defaultdict(int); transfer_arrivals=defaultdict(int); transfer_out=defaultdict(int)
    purchase=inbound_transport=transfer_cost=0
    for action in supplies:
        if action.option_id not in options or not 0<=action.order_day<horizon or action.quantity<0:raise PlanningError("invalid supply action")
        option=options[action.option_id]
        if action.quantity and (action.quantity<option.moq or action.quantity%option.pack_size):raise PlanningError("supply action violates MOQ or pack size")
        if action.quantity>option.max_daily_units or action.order_day+option.lead_days>=horizon:raise PlanningError("supply action violates capacity or horizon")
        supply_by_day[option.source_id,action.order_day]+=action.quantity
        supply_arrivals[option.destination_id,option.sku,action.order_day+option.lead_days]+=action.quantity
        purchase+=action.quantity*option.purchase_cost_cents;inbound_transport+=action.quantity*option.transport_cost_cents
    for (source,day),quantity in supply_by_day.items():
        if quantity>scenario.source_daily_capacity[source]:raise PlanningError("shared source capacity exceeded")
    for action in transfers:
        if action.lane_id not in lanes or action.sku not in scenario.skus or not 0<=action.dispatch_day<horizon or action.quantity<0:raise PlanningError("invalid transfer action")
        lane=lanes[action.lane_id]
        if action.dispatch_day+lane.lead_days>=horizon:raise PlanningError("transfer arrives beyond horizon")
        transfer_by_day[lane.lane_id,action.dispatch_day]+=action.quantity
        transfer_out[lane.origin_id,action.sku,action.dispatch_day]+=action.quantity
        transfer_arrivals[lane.destination_id,action.sku,action.dispatch_day+lane.lead_days]+=action.quantity
        transfer_cost+=action.quantity*lane.unit_cost_cents
    for (lane_id,_),quantity in transfer_by_day.items():
        if quantity>lanes[lane_id].daily_capacity_units:raise PlanningError("shared lane capacity exceeded")
    inventory=dict(scenario.initial_inventory);total_demand=served=unmet=holding_units=0
    for day in range(horizon):
        for facility in scenario.facilities:
            for sku in scenario.skus:
                key=(facility.facility_id,sku);available=inventory[key]+scenario.fixed_arrivals[key][day]+supply_arrivals[facility.facility_id,sku,day]+transfer_arrivals[facility.facility_id,sku,day]
                outgoing=transfer_out[facility.facility_id,sku,day]
                if outgoing>available:raise PlanningError("transfer exceeds available inventory")
                available-=outgoing;requested=scenario.demand[key][day];fulfilled=min(available,requested);inventory[key]=available-fulfilled
                total_demand+=requested;served+=fulfilled;unmet+=requested-fulfilled;holding_units+=inventory[key]
            if sum(inventory[facility.facility_id,sku] for sku in scenario.skus)>facility.capacity_units:raise PlanningError("shared storage capacity exceeded")
    holding=sum(scenario.holding_cost_cents[sku]*sum(inventory_at_end for (facility_id,item),inventory_at_end in inventory.items() if item==sku) for sku in scenario.skus)
    # Objective holding uses end-of-horizon inventory; optimizer uses daily holding and is reconciled below through explicit daily balances.
    lost=sum(scenario.lost_sale_penalty_cents[sku]*0 for sku in scenario.skus)
    # Recompute SKU-specific lost-sales and daily holding to retain exact cost attribution.
    inventory=dict(scenario.initial_inventory);daily_holding=lost=0
    for day in range(horizon):
        for facility in scenario.facilities:
            for sku in scenario.skus:
                key=(facility.facility_id,sku);available=inventory[key]+scenario.fixed_arrivals[key][day]+supply_arrivals[facility.facility_id,sku,day]+transfer_arrivals[facility.facility_id,sku,day]-transfer_out[facility.facility_id,sku,day]
                requested=scenario.demand[key][day];fulfilled=min(available,requested);inventory[key]=available-fulfilled
                daily_holding+=inventory[key]*scenario.holding_cost_cents[sku];lost+=(requested-fulfilled)*scenario.lost_sale_penalty_cents[sku]
    objective=purchase+inbound_transport+transfer_cost+daily_holding+lost
    return NetworkSimulation(total_demand,served,unmet,sum(inventory.values()),purchase,inbound_transport,transfer_cost,daily_holding,lost,objective,())


def do_nothing_network(scenario:NetworkScenario)->NetworkPlan:
    started=perf_counter();result=simulate_network(scenario);return NetworkPlan("do_nothing","FEASIBLE",(),(),result,perf_counter()-started)


def greedy_network(scenario:NetworkScenario)->NetworkPlan:
    scenario.validate();remaining=dict(scenario.source_daily_capacity);actions=[]
    for option in sorted(scenario.supply_options,key=lambda x:(x.purchase_cost_cents+x.transport_cost_cents,x.lead_days,x.option_id)):
        key=(option.destination_id,option.sku);need=max(0,sum(scenario.demand[key])-scenario.initial_inventory[key]-sum(scenario.fixed_arrivals[key]))
        if not need or option.lead_days>=len(scenario.days):continue
        cap=min(option.max_daily_units,remaining[option.source_id]);quantity=min(cap,ceil(max(need,option.moq)/option.pack_size)*option.pack_size)
        if quantity>=option.moq:
            actions.append(SupplyAction(option.option_id,0,quantity));remaining[option.source_id]-=quantity
    started=perf_counter()
    try:simulation=simulate_network(scenario,tuple(actions));status="FEASIBLE"
    except PlanningError:simulation=None;status="INFEASIBLE"
    return NetworkPlan("greedy",status,tuple(actions),(),simulation,perf_counter()-started)


def optimize_network(scenario:NetworkScenario,max_seconds:float=10.0)->NetworkPlan:
    scenario.validate();horizon=len(scenario.days);model=cp_model.CpModel();facilities={f.facility_id:f for f in scenario.facilities}
    q={};active={}
    for option in scenario.supply_options:
        for day in range(horizon):
            packs=model.new_int_var(0,option.max_daily_units//option.pack_size,f"pack_{option.option_id}_{day}");q[option.option_id,day]=model.new_int_var(0,option.max_daily_units,f"q_{option.option_id}_{day}");active[option.option_id,day]=model.new_bool_var(f"on_{option.option_id}_{day}")
            model.add(q[option.option_id,day]==packs*option.pack_size);model.add(q[option.option_id,day]==0).only_enforce_if(active[option.option_id,day].negated());model.add(q[option.option_id,day]>=option.moq).only_enforce_if(active[option.option_id,day]);model.add(q[option.option_id,day]<=option.max_daily_units*active[option.option_id,day])
            if day+option.lead_days>=horizon:model.add(q[option.option_id,day]==0)
    for source,capacity in scenario.source_daily_capacity.items():
        for day in range(horizon):model.add(sum(q[o.option_id,day] for o in scenario.supply_options if o.source_id==source)<=capacity)
    x={}
    for lane in scenario.lanes:
        for sku in scenario.skus:
            for day in range(horizon):
                x[lane.lane_id,sku,day]=model.new_int_var(0,lane.daily_capacity_units,f"x_{lane.lane_id}_{sku}_{day}")
                if day+lane.lead_days>=horizon:model.add(x[lane.lane_id,sku,day]==0)
        for day in range(horizon):model.add(sum(x[lane.lane_id,sku,day] for sku in scenario.skus)<=lane.daily_capacity_units)
    inv={};served={};unmet={}
    for facility in scenario.facilities:
        for sku in scenario.skus:
            key=(facility.facility_id,sku)
            for day in range(horizon):
                demand=scenario.demand[key][day];inv[key,day]=model.new_int_var(0,facility.capacity_units,f"i_{facility.facility_id}_{sku}_{day}");served[key,day]=model.new_int_var(0,demand,f"u_{facility.facility_id}_{sku}_{day}");unmet[key,day]=model.new_int_var(0,demand,f"l_{facility.facility_id}_{sku}_{day}");model.add(served[key,day]+unmet[key,day]==demand)
                previous=scenario.initial_inventory[key] if day==0 else inv[key,day-1];arrivals=scenario.fixed_arrivals[key][day]
                arrivals+=sum(q[o.option_id,day-o.lead_days] for o in scenario.supply_options if o.destination_id==facility.facility_id and o.sku==sku and day>=o.lead_days)
                arrivals+=sum(x[l.lane_id,sku,day-l.lead_days] for l in scenario.lanes if l.destination_id==facility.facility_id and day>=l.lead_days)
                outgoing=sum(x[l.lane_id,sku,day] for l in scenario.lanes if l.origin_id==facility.facility_id)
                model.add(inv[key,day]==previous+arrivals-outgoing-served[key,day])
        for day in range(horizon):model.add(sum(inv[(facility.facility_id,sku),day] for sku in scenario.skus)<=facility.capacity_units)
    objective=sum(q[o.option_id,d]*(o.purchase_cost_cents+o.transport_cost_cents) for o in scenario.supply_options for d in range(horizon))+sum(x[l.lane_id,s,d]*l.unit_cost_cents for l in scenario.lanes for s in scenario.skus for d in range(horizon))+sum(inv[(f.facility_id,s),d]*scenario.holding_cost_cents[s] for f in scenario.facilities for s in scenario.skus for d in range(horizon))+sum(unmet[(f.facility_id,s),d]*scenario.lost_sale_penalty_cents[s] for f in scenario.facilities for s in scenario.skus for d in range(horizon))
    model.minimize(objective);solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=max_seconds;solver.parameters.num_search_workers=1;solver.parameters.random_seed=42
    started=perf_counter();code=solver.solve(model);runtime=perf_counter()-started;status=solver.status_name(code)
    if status not in {"OPTIMAL","FEASIBLE"}:return NetworkPlan("ortools_cp_sat",status,(),(),None,runtime)
    supplies=tuple(SupplyAction(o.option_id,d,solver.value(q[o.option_id,d])) for o in scenario.supply_options for d in range(horizon) if solver.value(q[o.option_id,d]))
    transfers=tuple(NetworkTransferAction(l.lane_id,s,d,solver.value(x[l.lane_id,s,d])) for l in scenario.lanes for s in scenario.skus for d in range(horizon) if solver.value(x[l.lane_id,s,d]))
    simulation=simulate_network(scenario,supplies,transfers);bound=round(solver.best_objective_bound);gap=abs(simulation.objective_cents-bound)/max(1,abs(simulation.objective_cents))
    return NetworkPlan("ortools_cp_sat",status,supplies,transfers,simulation,runtime,bound,gap)


def portfolio_scenario()->NetworkScenario:
    days=tuple(f"D{day}" for day in range(1,8));skus=("SKU-101","SKU-102");facilities=(NetworkFacility("W-NORTH","warehouse",240,("retail","online")),NetworkFacility("W-SOUTH","warehouse",220,("retail",)))
    initial={("W-NORTH","SKU-101"):35,("W-NORTH","SKU-102"):30,("W-SOUTH","SKU-101"):45,("W-SOUTH","SKU-102"):20}
    demand={("W-NORTH","SKU-101"):(20,22,24,25,26,28,30),("W-NORTH","SKU-102"):(16,17,18,20,21,22,24),("W-SOUTH","SKU-101"):(14,15,16,17,18,19,20),("W-SOUTH","SKU-102"):(18,19,20,21,22,23,24)}
    zeros={key:(0,)*7 for key in demand}
    options=(SupplyOption("F-A-N-101","FACTORY-A","W-NORTH","SKU-101",1,20,10,70,120,12),SupplyOption("F-A-S-102","FACTORY-A","W-SOUTH","SKU-102",1,20,10,70,155,12),SupplyOption("F-B-N-102","FACTORY-B","W-NORTH","SKU-102",2,20,10,80,145,18),SupplyOption("F-B-S-101","FACTORY-B","W-SOUTH","SKU-101",2,20,10,80,115,18))
    lanes=(NetworkLane("NORTH-SOUTH","W-NORTH","W-SOUTH",1,45,8),NetworkLane("SOUTH-NORTH","W-SOUTH","W-NORTH",1,45,8))
    return NetworkScenario("m5-cpg-network-v1",days,skus,facilities,initial,demand,zeros,{"SKU-101":2,"SKU-102":3},{"SKU-101":500,"SKU-102":650},options,{"FACTORY-A":90,"FACTORY-B":90},lanes)
