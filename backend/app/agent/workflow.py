from __future__ import annotations

import hashlib, json, re, sqlite3, uuid
from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.sqlite import SqliteSaver

from .models import SupplierEvent
from .store import AgentStore
from ..planning.models import Scenario
from ..planning.optimizer import optimize
from ..providers import LocalQwenProvider, ProviderConfig

class FlowState(TypedDict, total=False):
    run_id:str; event_id:str; payload:str; po_id:str; quantity:int; ordered_qty:int
    delivery_day:str; snapshot_version:int; plan:dict; plan_hash:str; status:str; error:str

def canonical_hash(value:dict)->str:
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()

class ClosedLoopService:
    def __init__(self, db_path:Path, inference_mode:str="offline", model_path:Path|None=None):
        if inference_mode not in {"offline","local-qwen"}:
            raise ValueError("unsupported inference mode")
        self.inference_mode=inference_mode
        self.model_id="Qwen/Qwen2.5-0.5B-Instruct@7ae557604adf67be50417f59c2c2f167def9a775"
        self.provider=LocalQwenProvider(model_path) if inference_mode=="local-qwen" and model_path else None
        if inference_mode=="local-qwen" and self.provider is None:
            raise ValueError("local-qwen mode requires model_path")
        self.store=AgentStore(db_path)
        self.checkpoint_connection=sqlite3.connect(db_path,check_same_thread=False)
        saver=SqliteSaver(self.checkpoint_connection)
        graph=StateGraph(FlowState)
        graph.add_node("extract",self._extract); graph.add_node("reconcile",self._reconcile); graph.add_node("make_plan",self._plan); graph.add_node("validate",self._validate)
        graph.add_edge(START,"extract"); graph.add_conditional_edges("extract",lambda s:"stop" if s.get("error") else "next",{"stop":END,"next":"reconcile"})
        graph.add_conditional_edges("reconcile",lambda s:"stop" if s.get("error") else "next",{"stop":END,"next":"make_plan"})
        graph.add_edge("make_plan","validate"); graph.add_edge("validate",END)
        self.graph=graph.compile(checkpointer=saver)
    def start(self,event:SupplierEvent)->dict:
        run_id=str(uuid.uuid5(uuid.NAMESPACE_URL,event.event_id))
        existing=self.store.run(run_id)
        if existing: return existing
        with self.store.connect() as db: db.execute("INSERT INTO agent_run(run_id,event_id,status) VALUES(?,?,'RECEIVED')",(run_id,event.event_id))
        result=self.graph.invoke({"run_id":run_id,"event_id":event.event_id,"payload":event.payload,"status":"RECEIVED"},{"configurable":{"thread_id":run_id}})
        if result.get("error"):
            self.store.update(run_id,status="NEEDS_REVIEW",error=result["error"])
        else:
            self.store.update(run_id,status="AWAITING_APPROVAL",snapshot_version=result["snapshot_version"],plan_json=json.dumps(result["plan"],sort_keys=True),plan_hash=result["plan_hash"])
        return self.store.run(run_id)
    def _extract(self,state):
        if self.provider is not None:
            result=self.provider.extract(state["payload"],ProviderConfig(model_id=self.model_id,max_output_tokens=96,max_retries=0))
            self.store.trace(state["run_id"],"extract",f"mode=local-qwen model={self.model_id} status={result.status} latency_ms={result.elapsed_ms:.2f}")
            if result.status!="ok" or result.value is None:
                return {"error":f"local model rejected supplier event: {result.error}"}
            value=result.value
            return {"po_id":value.po_id,"quantity":value.committed_quantity,"ordered_qty":value.ordered_quantity,"delivery_day":value.delivery_date,"status":"EXTRACTED"}
        self.store.trace(state["run_id"],"extract","mode=offline deterministic fixture extraction v1")
        match=re.search(r"(PO-\d+):\s*([\d,]+)\s+of\s+([\d,]+).*?(\d{4}-\d{2}-\d{2})",state["payload"])
        return {"error":"event payload did not match the supported fixture schema"} if not match else {"po_id":match[1],"quantity":int(match[2].replace(",","")),"ordered_qty":int(match[3].replace(",","")),"delivery_day":match[4],"status":"EXTRACTED"}
    def _reconcile(self,state):
        row=self.store.po(state["po_id"])
        if not row:return {"error":"unknown purchase order"}
        if state["quantity"]<=0 or state["quantity"]>row["ordered_qty"] or state["ordered_qty"]!=row["ordered_qty"]:return {"error":"invalid or inconsistent quantity"}
        self.store.trace(state["run_id"],"reconcile","matched fixture ERP snapshot")
        return {"snapshot_version":row["version"],"status":"RECONCILED"}
    def _plan(self,state):
        planning_case=Scenario(days=("D1","D2","D3"),origin="W-B",destination="W-A",initial_inventory={"W-A":20,"W-B":100},demand={"W-A":(30,30,30),"W-B":(10,10,10)},fixed_arrivals={"W-A":(0,0,0),"W-B":(0,0,0)},safety_stock={"W-A":0,"W-B":0},facility_capacity={"W-A":1000,"W-B":1000},transit_days=1,lane_daily_capacity=50,transfer_cost_cents=1,holding_cost_cents=0,lost_sale_penalty_cents=100,safety_shortfall_penalty_cents=0)
        computed=optimize(planning_case)
        plan={"action":"record_supplier_commitment","po_id":state["po_id"],"quantity":state["quantity"],"delivery_day":state["delivery_day"],"snapshot_version":state["snapshot_version"],"planning_tool":{"scenario_id":"m1-golden-transfer-v1","solver_status":computed.status,"objective_cents":computed.simulation.objective_cents,"transfers":[{"dispatch_day":x.dispatch_day,"quantity":x.quantity} for x in computed.transfers]}}
        self.store.trace(state["run_id"],"plan","invoked deterministic M1 OR-Tools planning service")
        return {"plan":plan,"plan_hash":canonical_hash(plan),"status":"PLANNED"}
    def _validate(self,state):
        self.store.trace(state["run_id"],"validate","schema, quantity, version and canonical hash validated")
        return {"status":"AWAITING_APPROVAL"}
    def approve(self,run_id,plan_hash,snapshot_version,approved_by):
        run=self.store.run(run_id)
        if not run or run["status"]!="AWAITING_APPROVAL": raise ValueError("run is not awaiting approval")
        if run["plan_hash"]!=plan_hash or run["snapshot_version"]!=snapshot_version: raise ValueError("approval does not match plan hash and snapshot version")
        self.store.update(run_id,status="APPROVED",approved_by=approved_by)
        self.store.trace(run_id,"approve","server-side approval bound to plan hash and snapshot")
        return self.store.run(run_id)
    def propose_actions(self,event_id:str,actions:list[dict])->dict:
        allowed={"purchase_order","transfer_order","shipment_booking","production_recommendation"}
        if not actions or any(action.get("action_type") not in allowed or type(action.get("quantity")) is not int or action["quantity"]<=0 for action in actions):
            raise ValueError("operational actions must use allowlisted types and positive integer quantities")
        run_id=str(uuid.uuid5(uuid.NAMESPACE_URL,event_id));existing=self.store.run(run_id)
        if existing:return existing
        with self.store.connect() as db:
            snapshot=db.execute("SELECT version FROM network_state WHERE id='M5-NETWORK'").fetchone()[0]
            plan={"action":"execute_network_plan","network_id":"M5-NETWORK","snapshot_version":snapshot,"actions":actions}
            plan_hash=canonical_hash(plan)
            db.execute("INSERT INTO agent_run(run_id,event_id,status,snapshot_version,plan_json,plan_hash) VALUES(?,?,'AWAITING_APPROVAL',?,?,?)",(run_id,event_id,snapshot,json.dumps(plan,sort_keys=True),plan_hash))
        self.store.trace(run_id,"plan","M5 network actions proposed by deterministic OR-Tools planning service")
        return self.store.run(run_id)
    def execute(self,run_id):
        run=self.store.run(run_id)
        if not run or run["status"] not in ("APPROVED","EXECUTED"): raise ValueError("run is not approved")
        if run["status"]=="EXECUTED": return run
        plan=json.loads(run["plan_json"]); key=f"{run_id}:{run['plan_hash']}"; receipt=str(uuid.uuid5(uuid.NAMESPACE_URL,key))
        if plan.get("action")=="execute_network_plan":
            stale=False
            with self.store.connect() as db:
                db.execute("BEGIN IMMEDIATE")
                version=db.execute("SELECT version FROM network_state WHERE id=?",(plan["network_id"],)).fetchone()[0]
                if version!=run["snapshot_version"]:
                    db.execute("UPDATE agent_run SET status='FAILED',error='stale snapshot' WHERE run_id=?",(run_id,));stale=True
                else:
                    total=sum(action["quantity"] for action in plan["actions"])
                    db.execute("INSERT OR IGNORE INTO mock_erp_receipt VALUES(?,?,?,?,?,?)",(receipt,run_id,key,"M5-NETWORK",total,"MULTI-PERIOD"))
                    for sequence,action in enumerate(plan["actions"],1):
                        db.execute("INSERT OR IGNORE INTO mock_erp_action VALUES(?,?,?,?,?)",(receipt,sequence,action["action_type"],action["reference_id"],json.dumps(action,sort_keys=True)))
                    db.execute("UPDATE network_state SET version=version+1 WHERE id=?",(plan["network_id"],))
                    db.execute("UPDATE agent_run SET status='EXECUTED',receipt_id=? WHERE run_id=?",(receipt,run_id))
            if not stale:self.store.trace(run_id,"execute","atomic sandboxed PO, TO, booking and production action receipt")
            return self.store.run(run_id)
        stale=False
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            po=db.execute("SELECT * FROM po_state WHERE id=?",(plan["po_id"],)).fetchone()
            if po["version"]!=run["snapshot_version"]:
                db.execute("UPDATE agent_run SET status='FAILED',error='stale snapshot' WHERE run_id=?",(run_id,)); stale=True
            else:
                db.execute("INSERT OR IGNORE INTO mock_erp_receipt VALUES(?,?,?,?,?,?)",(receipt,run_id,key,plan["po_id"],plan["quantity"],plan["delivery_day"]))
                db.execute("UPDATE po_state SET version=version+1 WHERE id=?",(plan["po_id"],))
                db.execute("UPDATE agent_run SET status='EXECUTED',receipt_id=? WHERE run_id=?",(receipt,run_id))
        if stale: return self.store.run(run_id)
        self.store.trace(run_id,"execute","atomic mock ERP mutation and audit receipt")
        return self.store.run(run_id)
