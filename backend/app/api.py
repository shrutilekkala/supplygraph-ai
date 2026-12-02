import json, os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from .agent.models import ApprovalRequest, RunView, SupplierEvent
from .agent.workflow import ClosedLoopService

app=FastAPI(title="SupplyGraph AI",version="0.2.0")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173","http://127.0.0.1:5173"],allow_methods=["*"],allow_headers=["*"])
REPO=Path(__file__).resolve().parents[2]
INFERENCE_MODE=os.getenv("SUPPLYGRAPH_INFERENCE_MODE","offline")
service=ClosedLoopService(Path("supplygraph-agent.sqlite3"),INFERENCE_MODE,REPO/".models/qwen2.5-0.5b-instruct" if INFERENCE_MODE=="local-qwen" else None)

class ScenarioRequest(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    demand_percent:int=Field(ge=50,le=200)
    supplier_delay_days:int=Field(ge=0,le=14)
    lane_capacity:int=Field(ge=0,le=500)

class NaturalScenarioRequest(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    request:str=Field(min_length=1,max_length=500)

class SupplierDocumentRequest(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    document_type:str
    text:str=Field(min_length=1,max_length=20_000)
    expected:dict=Field(default_factory=dict)

def view(row): return RunView(**{key:row.get(key) for key in RunView.model_fields})
@app.post("/events",response_model=RunView)
def ingest(event:SupplierEvent): return view(service.start(event))
@app.get("/runs/{run_id}",response_model=RunView)
def get_run(run_id:str):
    row=service.store.run(run_id)
    if not row: raise HTTPException(404,"run not found")
    return view(row)
@app.post("/runs/{run_id}/approve",response_model=RunView)
def approve(run_id:str,request:ApprovalRequest):
    try:return view(service.approve(run_id,request.plan_hash,request.snapshot_version,request.approved_by))
    except ValueError as error:raise HTTPException(409,str(error)) from error
@app.post("/runs/{run_id}/execute",response_model=RunView)
def execute(run_id:str):
    try:return view(service.execute(run_id))
    except ValueError as error:raise HTTPException(409,str(error)) from error

@app.post("/runs/{run_id}/reject",response_model=RunView)
def reject(run_id:str):
    row=service.store.run(run_id)
    if not row or row["status"]!="AWAITING_APPROVAL": raise HTTPException(409,"run is not awaiting approval")
    service.store.update(run_id,status="REJECTED"); service.store.trace(run_id,"reject","rejected by demo reviewer")
    return view(service.store.run(run_id))

@app.get("/runs/{run_id}/detail")
def run_detail(run_id:str):
    row=service.store.run(run_id)
    if not row: raise HTTPException(404,"run not found")
    with service.store.connect() as db:
        traces=[dict(item) for item in db.execute("SELECT id,node,detail FROM trace WHERE run_id=? ORDER BY id",(run_id,))]
    return {"run":view(row),"plan":json.loads(row["plan_json"]) if row["plan_json"] else None,"traces":traces}

@app.get("/runs/{run_id}/events")
def run_events(run_id:str):
    detail=run_detail(run_id)
    def stream():
        for sequence,event in enumerate(detail["traces"],1): yield f"id: {sequence}\nevent: trace\ndata: {json.dumps(event)}\n\n"
        yield f"event: state\ndata: {detail['run'].model_dump_json()}\n\n"
    return StreamingResponse(stream(),media_type="text/event-stream")

@app.get("/dashboard")
def dashboard():
    forecast=json.loads((REPO/"evals/reports/m1-forecast-summary.json").read_text(encoding="utf-8"))
    optimization=json.loads((REPO/"evals/reports/m1-optimization-summary.json").read_text(encoding="utf-8"))
    network=json.loads((REPO/"data/fixtures/demo_network.json").read_text(encoding="utf-8"))
    with service.store.connect() as db:
        runs=[dict(row) for row in db.execute("SELECT run_id,event_id,status,snapshot_version,plan_hash,receipt_id,error FROM agent_run ORDER BY rowid DESC LIMIT 20")]
        receipts=[dict(row) for row in db.execute("SELECT * FROM mock_erp_receipt ORDER BY rowid DESC LIMIT 20")]
    mode=("Genuine local Qwen inference" if service.inference_mode=="local-qwen" else "Offline deterministic replay")+" · synthetic network · simulated ERP"
    return {"mode":mode,"inference_mode":service.inference_mode,"model_id":service.model_id if service.provider else None,"forecast":forecast,"optimization":optimization,"network":{"products":network["products"],"facilities":network["facilities"],"inventory":network["inventory"],"purchase_orders":network["purchase_orders"]},"runs":runs,"transactions":receipts}

@app.get("/health")
def health(): return {"status":"ok","mode":service.inference_mode,"model_id":service.model_id if service.provider else None}

@app.post("/scenarios")
def scenario(request:ScenarioRequest):
    from dataclasses import replace
    from .planning.baselines import do_nothing,rule_based
    from .planning.models import Scenario
    from .planning.optimizer import optimize
    scale=request.demand_percent/100
    demand=tuple(round(value*scale) for value in (30,30,30))
    horizon=tuple(f"D{day}" for day in range(1,4+request.supplier_delay_days))
    destination=demand+(0,)*request.supplier_delay_days
    case=Scenario(days=horizon,origin="W-B",destination="W-A",initial_inventory={"W-A":20,"W-B":100},demand={"W-A":destination,"W-B":(10,10,10)+(0,)*request.supplier_delay_days},fixed_arrivals={"W-A":(0,)*len(horizon),"W-B":(0,)*len(horizon)},safety_stock={"W-A":0,"W-B":0},facility_capacity={"W-A":1000,"W-B":1000},transit_days=1+request.supplier_delay_days,lane_daily_capacity=request.lane_capacity,transfer_cost_cents=1,holding_cost_cents=0,lost_sale_penalty_cents=100,safety_shortfall_penalty_cents=0)
    plans=(do_nothing(case),rule_based(case),optimize(case))
    return {"input":request.model_dump(),"scenario_id":f"what-if-{request.demand_percent}-{request.supplier_delay_days}-{request.lane_capacity}","policies":{plan.method:{"status":plan.status,"objective_cents":plan.simulation.objective_cents if plan.simulation else None,"unmet_units":plan.simulation.total_unmet if plan.simulation else None,"fill_rate":plan.simulation.fill_rate if plan.simulation else None,"transfers":[action.__dict__ for action in plan.transfers]} for plan in plans}}

def network_plan_payload(plan):
    simulation=plan.simulation
    return {"method":plan.method,"status":plan.status,"objective_cents":simulation.objective_cents if simulation else None,
        "fill_rate":simulation.fill_rate if simulation else None,"unmet_units":simulation.unmet_units if simulation else None,
        "costs":None if not simulation else {"purchase":simulation.purchase_cost_cents,"inbound_transport":simulation.inbound_transport_cost_cents,"transfer":simulation.transfer_cost_cents,"holding":simulation.holding_cost_cents,"lost_sales":simulation.lost_sale_cost_cents},
        "runtime_seconds":plan.runtime_seconds,"objective_bound_cents":plan.objective_bound_cents,"optimality_gap":plan.optimality_gap,
        "constraint_violations":[] if not simulation else list(simulation.constraint_violations),
        "supplies":[action.__dict__ for action in plan.supplies],"transfers":[action.__dict__ for action in plan.transfers]}

@app.get("/m5/network")
def m5_network():
    from .planning.multi_echelon import do_nothing_network,greedy_network,optimize_network,portfolio_scenario
    case=portfolio_scenario();plans=(do_nothing_network(case),greedy_network(case),optimize_network(case))
    return {"scenario_id":case.scenario_id,"skus":case.skus,"facilities":[facility.__dict__ for facility in case.facilities],"policies":{plan.method:network_plan_payload(plan) for plan in plans}}

@app.post("/m5/network/propose",response_model=RunView)
def m5_propose():
    from .planning.multi_echelon import optimize_network,portfolio_scenario
    plan=optimize_network(portfolio_scenario())
    if not plan.simulation or plan.status not in {"OPTIMAL","FEASIBLE"}:raise HTTPException(409,"network plan is not executable")
    actions=[]
    for item in plan.supplies:
        actions.append({"action_type":"production_recommendation","reference_id":item.option_id,"quantity":item.quantity,"day":item.order_day})
        actions.append({"action_type":"purchase_order","reference_id":item.option_id,"quantity":item.quantity,"day":item.order_day})
    for item in plan.transfers:
        actions.append({"action_type":"transfer_order","reference_id":f"{item.lane_id}:{item.sku}","quantity":item.quantity,"day":item.dispatch_day})
        actions.append({"action_type":"shipment_booking","reference_id":item.lane_id,"quantity":item.quantity,"day":item.dispatch_day})
    return view(service.propose_actions(f"m5-network-{__import__('uuid').uuid4()}",actions))

@app.post("/m5/scenarios/natural-language")
def m5_natural_scenario(request:NaturalScenarioRequest):
    from .planning.multi_echelon import optimize_network,portfolio_scenario
    from .planning.scenario_language import apply_scenario,parse_scenario_request
    try:parameters=parse_scenario_request(request.request);case=apply_scenario(portfolio_scenario(),parameters);plan=optimize_network(case)
    except ValueError as error:raise HTTPException(422,str(error)) from error
    return {"request":request.request,"parameters":parameters.model_dump(),"scenario_id":case.scenario_id,"plan":network_plan_payload(plan)}

@app.post("/m5/documents/reconcile")
def m5_document(request:SupplierDocumentRequest):
    from .ingestion import parse_supplier_document,reconcile_document
    if request.document_type not in {"purchase_order_confirmation","shipment_notice"}:raise HTTPException(422,"unsupported supplier document type")
    try:return reconcile_document(parse_supplier_document(request.text,request.document_type),request.expected)
    except ValueError as error:raise HTTPException(422,str(error)) from error
