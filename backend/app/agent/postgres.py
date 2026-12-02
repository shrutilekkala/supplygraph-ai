from __future__ import annotations

import uuid
import psycopg

class ExecutionConflict(ValueError): pass

def execute_approved_run(dsn:str,run_id:str,plan_hash:str,po_id:str,quantity:int,*,fail_after_receipt:bool=False)->str:
    """Execute one approved mock-ERP mutation under PostgreSQL row locks."""
    with psycopg.connect(dsn) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT status,snapshot_version,plan_hash,receipt_id FROM agent_run WHERE run_id=%s FOR UPDATE",(run_id,))
            run=cursor.fetchone()
            if not run: raise ExecutionConflict("unknown run")
            status,snapshot_version,approved_hash,existing_receipt=run
            if status=="EXECUTED": return existing_receipt
            if status!="APPROVED": raise ExecutionConflict("run is not approved")
            if approved_hash!=plan_hash: raise ExecutionConflict("approval hash mismatch")
            cursor.execute("SELECT version FROM agent_po_state WHERE id=%s FOR UPDATE",(po_id,)); po=cursor.fetchone()
            if not po or po[0]!=snapshot_version: raise ExecutionConflict("stale snapshot")
            key=f"{run_id}:{plan_hash}"; receipt=str(uuid.uuid5(uuid.NAMESPACE_URL,key))
            cursor.execute("INSERT INTO mock_erp_receipt(id,run_id,idempotency_key,po_id,quantity) VALUES(%s,%s,%s,%s,%s) ON CONFLICT (idempotency_key) DO NOTHING",(receipt,run_id,key,po_id,quantity))
            if fail_after_receipt: raise RuntimeError("injected midway failure")
            cursor.execute("UPDATE agent_po_state SET version=version+1 WHERE id=%s",(po_id,))
            cursor.execute("UPDATE agent_run SET status='EXECUTED',receipt_id=%s WHERE run_id=%s",(receipt,run_id))
            return receipt
