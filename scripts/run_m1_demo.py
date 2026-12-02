import json,sys
from pathlib import Path
REPO=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(REPO/"backend"))
from app.planning.baselines import do_nothing,rule_based
from app.planning.models import Scenario
from app.planning.optimizer import optimize

def case():
    return Scenario(days=("D1","D2","D3"),origin="W-B",destination="W-A",initial_inventory={"W-A":20,"W-B":100},demand={"W-A":(30,30,30),"W-B":(10,10,10)},fixed_arrivals={"W-A":(0,0,0),"W-B":(0,0,0)},safety_stock={"W-A":0,"W-B":0},facility_capacity={"W-A":1000,"W-B":1000},transit_days=1,lane_daily_capacity=50,transfer_cost_cents=1,holding_cost_cents=0,lost_sale_penalty_cents=100,safety_shortfall_penalty_cents=0)

def summary(plan):
    result=plan.simulation
    components={"purchase":result.purchase_cost_cents,"transfer":result.transfer_cost_cents,"holding":result.holding_cost_cents,"lost_sales":result.lost_sale_cost_cents,"safety_shortfall":result.safety_shortfall_cost_cents}
    return {"method":plan.method,"status":plan.status,"objective_cents":result.objective_cents,"independently_recalculated_objective_cents":sum(components.values()),"cost_components_cents":components,"objective_bound_cents":plan.objective_bound_cents,"optimality_gap":plan.optimality_gap,"solver_runtime_seconds":plan.solver_runtime_seconds,"transfer_units":result.transfer_units,"procurement_units":result.procurement_units,"unmet_units":result.total_unmet,"fill_rate":result.fill_rate,"ending_inventory":result.ending_inventory,"actions":[{"dispatch_day":x.dispatch_day,"quantity":x.quantity} for x in plan.transfers]}

def main():
    scenario=case(); plans=[do_nothing(scenario),rule_based(scenario),optimize(scenario)]
    report={"classification":"deterministic synthetic optimization fixture","seed":42,"expected":{"baseline_objective_cents":7000,"optimized_objective_cents":1060},"policies":{p.method:summary(p) for p in plans},"limitations":["Specified toy fixture, not a real business outcome.","Single SKU and lane; shared multi-SKU capacity is deferred."]}
    out=REPO/"evals"/"reports"/"m1-optimization-summary.json"; out.write_text(json.dumps(report,indent=2),encoding="utf-8"); print(json.dumps(report,indent=2))

if __name__=="__main__": main()
