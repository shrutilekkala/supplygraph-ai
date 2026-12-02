from pathlib import Path
from mcp.server.fastmcp import FastMCP
from ..domain.fixture import load_and_validate_fixture
from ..planning.models import Scenario
from ..planning.optimizer import optimize

mcp=FastMCP("SupplyGraph Read Tools")
ROOT=Path(__file__).resolve().parents[3]

@mcp.tool()
def get_purchase_order(po_id:str)->dict:
    """Read one synthetic purchase order; never mutates ERP state."""
    data=load_and_validate_fixture(ROOT/"data"/"fixtures"/"demo_network.json")
    for po in data["purchase_orders"]:
        if po.id==po_id:return {"id":po.id,"supplier_id":po.supplier_id,"destination_id":po.destination_id,"status":po.status,"version":po.version}
    return {"not_found":True,"po_id":po_id}

@mcp.tool()
def optimize_transfer(demand_units:int=90,lane_capacity:int=50)->dict:
    """Run the bounded deterministic optimizer for a three-day synthetic case."""
    if not 1<=demand_units<=300 or not 0<=lane_capacity<=100:raise ValueError("inputs outside bounded tool limits")
    daily=(demand_units//3,)*3
    case=Scenario(days=("D1","D2","D3"),origin="W-B",destination="W-A",initial_inventory={"W-A":20,"W-B":100},demand={"W-A":daily,"W-B":(10,10,10)},fixed_arrivals={"W-A":(0,0,0),"W-B":(0,0,0)},safety_stock={"W-A":0,"W-B":0},facility_capacity={"W-A":1000,"W-B":1000},transit_days=1,lane_daily_capacity=lane_capacity,transfer_cost_cents=1,holding_cost_cents=0,lost_sale_penalty_cents=100,safety_shortfall_penalty_cents=0)
    result=optimize(case)
    return {"status":result.status,"objective_cents":result.simulation.objective_cents,"transfers":[{"dispatch_day":x.dispatch_day,"quantity":x.quantity} for x in result.transfers]}

if __name__=="__main__":mcp.run(transport="stdio")
