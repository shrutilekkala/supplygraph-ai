from pathlib import Path

import pytest

from app.agent.workflow import ClosedLoopService
from app.ingestion import parse_supplier_document,reconcile_document
from app.planning.models import PlanningError
from app.planning.multi_echelon import SupplyAction,NetworkTransferAction,do_nothing_network,greedy_network,optimize_network,portfolio_scenario,simulate_network
from app.planning.scenario_language import apply_scenario,parse_scenario_request


def test_multi_echelon_policies_use_identical_inputs_and_validate():
    case=portfolio_scenario();baseline=do_nothing_network(case);greedy=greedy_network(case);optimized=optimize_network(case,max_seconds=3)
    assert all(plan.simulation for plan in (baseline,greedy,optimized))
    assert optimized.status in {"OPTIMAL","FEASIBLE"}
    assert optimized.simulation.objective_cents<greedy.simulation.objective_cents<baseline.simulation.objective_cents
    assert optimized.simulation.fill_rate>greedy.simulation.fill_rate>baseline.simulation.fill_rate
    assert optimized.simulation.constraint_violations==()


def test_shared_source_lane_and_horizon_constraints_are_independent():
    case=portfolio_scenario()
    with pytest.raises(PlanningError,match="shared source capacity"):
        simulate_network(case,(SupplyAction("F-A-N-101",0,60),SupplyAction("F-A-S-102",0,60)))
    with pytest.raises(PlanningError,match="shared lane capacity"):
        simulate_network(case,transfers=(NetworkTransferAction("NORTH-SOUTH","SKU-101",0,30),NetworkTransferAction("NORTH-SOUTH","SKU-102",0,30)))
    with pytest.raises(PlanningError,match="horizon"):
        simulate_network(case,(SupplyAction("F-A-N-101",6,20),))


def test_natural_language_scenario_is_typed_and_ambiguous_requests_fail():
    parsed=parse_scenario_request("What happens if demand increases by 30% and our primary supplier is delayed by seven days?")
    assert (parsed.demand_percent,parsed.supplier_delay_days)==(130,7)
    changed=apply_scenario(portfolio_scenario(),parsed)
    assert changed.demand[("W-NORTH","SKU-101")][0]==26
    with pytest.raises(ValueError,match="conflicting"):parse_scenario_request("Demand increases by 20% or increases by 40%")
    with pytest.raises(ValueError,match="unsupported"):parse_scenario_request("Tell me a joke")


def test_supplier_document_reconciliation_preserves_discrepancies():
    text="Purchase Order Confirmation PO-1042 SKU-102 Quantity: 600 Delivery Date: 2026-12-08 Unit Price: $1.80"
    document=parse_supplier_document(text,"purchase_order_confirmation")
    matched=reconcile_document(document,{"order_id":"PO-1042","sku":"SKU-102","quantity":600,"unit_price_cents":175})
    assert matched["status"]=="needs_review" and matched["discrepancies"]==[{"field":"unit_price_cents","expected":175,"actual":180}]
    with pytest.raises(ValueError,match="missing"):parse_supplier_document("PO-1042 only","shipment_notice")


def test_governed_network_actions_are_approved_idempotent_and_versioned(tmp_path:Path):
    service=ClosedLoopService(tmp_path/"agent.sqlite3")
    actions=[{"action_type":"purchase_order","reference_id":"F-A-N-101","quantity":20,"day":0},{"action_type":"transfer_order","reference_id":"NORTH-SOUTH:SKU-101","quantity":10,"day":1},{"action_type":"shipment_booking","reference_id":"NORTH-SOUTH","quantity":10,"day":1},{"action_type":"production_recommendation","reference_id":"FACTORY-A:SKU-101","quantity":20,"day":0}]
    run=service.propose_actions("m5-test",actions)
    with pytest.raises(ValueError,match="plan hash"):service.approve(run["run_id"],"0"*64,run["snapshot_version"],"reviewer")
    service.approve(run["run_id"],run["plan_hash"],run["snapshot_version"],"reviewer")
    first=service.execute(run["run_id"]);second=service.execute(run["run_id"])
    assert first["receipt_id"]==second["receipt_id"]
    with service.store.connect() as db:
        assert db.execute("SELECT count(*) FROM mock_erp_action WHERE receipt_id=?",(first["receipt_id"],)).fetchone()[0]==4
        assert db.execute("SELECT version FROM network_state WHERE id='M5-NETWORK'").fetchone()[0]==2
    service.checkpoint_connection.close()
