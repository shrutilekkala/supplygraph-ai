import os, threading, unittest
from pathlib import Path
import psycopg
from app.agent.postgres import ExecutionConflict,execute_approved_run

DSN=os.getenv("SUPPLYGRAPH_TEST_DATABASE_URL")

@unittest.skipUnless(DSN,"requires SUPPLYGRAPH_TEST_DATABASE_URL")
class PostgresTransactionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        migration=Path("backend/app/db/migrations/0002_agent_postgres.sql").read_text(encoding="utf-8")
        with psycopg.connect(DSN,autocommit=True) as db: db.execute(migration)
    def setUp(self):
        with psycopg.connect(DSN) as db:
            db.execute("TRUNCATE mock_erp_receipt,agent_run,agent_po_state CASCADE")
            db.execute("INSERT INTO agent_po_state VALUES('PO-1042',1000,1)")
    def approved(self,run_id="run-1",plan_hash="a"*64,snapshot=1):
        with psycopg.connect(DSN) as db: db.execute("INSERT INTO agent_run VALUES(%s,%s,'APPROVED',%s,%s,NULL)",(run_id,"event-"+run_id,snapshot,plan_hash))
    def test_midway_failure_rolls_back_every_mutation(self):
        self.approved()
        with self.assertRaisesRegex(RuntimeError,"midway"): execute_approved_run(DSN,"run-1","a"*64,"PO-1042",600,fail_after_receipt=True)
        with psycopg.connect(DSN) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM mock_erp_receipt").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT version FROM agent_po_state").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT status FROM agent_run").fetchone()[0],"APPROVED")
    def test_concurrent_duplicate_execution_has_one_receipt(self):
        self.approved(); receipts=[]; errors=[]; barrier=threading.Barrier(2)
        def worker():
            try: barrier.wait(); receipts.append(execute_approved_run(DSN,"run-1","a"*64,"PO-1042",600))
            except Exception as error: errors.append(error)
        threads=[threading.Thread(target=worker) for _ in range(2)]
        [thread.start() for thread in threads]; [thread.join() for thread in threads]
        self.assertEqual(errors,[]); self.assertEqual(len(set(receipts)),1)
        with psycopg.connect(DSN) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM mock_erp_receipt").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT version FROM agent_po_state").fetchone()[0],2)
    def test_stale_snapshot_and_wrong_hash_are_rejected(self):
        self.approved(snapshot=2)
        with self.assertRaisesRegex(ExecutionConflict,"hash"): execute_approved_run(DSN,"run-1","b"*64,"PO-1042",600)
        with self.assertRaisesRegex(ExecutionConflict,"stale"): execute_approved_run(DSN,"run-1","a"*64,"PO-1042",600)
        with psycopg.connect(DSN) as db:self.assertEqual(db.execute("SELECT count(*) FROM mock_erp_receipt").fetchone()[0],0)
