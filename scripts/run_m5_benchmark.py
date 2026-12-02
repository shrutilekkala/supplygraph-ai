from __future__ import annotations

import json
import platform
from pathlib import Path

from app.planning.multi_echelon import do_nothing_network,greedy_network,optimize_network,portfolio_scenario

ROOT=Path(__file__).resolve().parents[1]

def serialize(plan):
    result=plan.simulation
    return {"method":plan.method,"solver_status":plan.status,"objective_cents":result.objective_cents if result else None,
        "service_level":result.fill_rate if result else None,"unmet_demand_units":result.unmet_units if result else None,
        "ending_inventory_units":result.ending_inventory if result else None,"purchase_cost_cents":result.purchase_cost_cents if result else None,
        "transportation_cost_cents":(result.inbound_transport_cost_cents+result.transfer_cost_cents) if result else None,
        "inventory_holding_cost_cents":result.holding_cost_cents if result else None,"lost_sales_cost_cents":result.lost_sale_cost_cents if result else None,
        "solver_runtime_seconds":plan.runtime_seconds,"objective_bound_cents":plan.objective_bound_cents,"optimality_gap":plan.optimality_gap,
        "constraint_violations":[] if result else ["no feasible simulation"],"supply_actions":[action.__dict__ for action in plan.supplies],"transfer_actions":[action.__dict__ for action in plan.transfers]}

def main():
    case=portfolio_scenario();plans=(do_nothing_network(case),greedy_network(case),optimize_network(case))
    report={"classification":"measured-synthetic-network","scenario_id":case.scenario_id,"hardware":{"platform":platform.platform(),"device":"cpu"},
        "network":{"skus":list(case.skus),"facilities":[facility.__dict__ for facility in case.facilities],"supply_sources":sorted(case.source_daily_capacity),"lanes":[lane.__dict__ for lane in case.lanes]},
        "policies":{plan.method:serialize(plan) for plan in plans},"claims":{"financial_impact":"scenario economics only","external_transactions":False}}
    target=ROOT/"evals/reports/m5-network-benchmark.json";target.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps(report,indent=2))

if __name__=="__main__":main()
