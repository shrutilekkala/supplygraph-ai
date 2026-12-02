from __future__ import annotations

import json, sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS po_state(id TEXT PRIMARY KEY, ordered_qty INTEGER NOT NULL, version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS agent_run(run_id TEXT PRIMARY KEY,event_id TEXT NOT NULL UNIQUE,status TEXT NOT NULL,snapshot_version INTEGER,plan_json TEXT,plan_hash TEXT,approved_by TEXT,error TEXT,receipt_id TEXT);
CREATE TABLE IF NOT EXISTS trace(id INTEGER PRIMARY KEY AUTOINCREMENT,run_id TEXT NOT NULL,node TEXT NOT NULL,detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mock_erp_receipt(id TEXT PRIMARY KEY,run_id TEXT NOT NULL UNIQUE,idempotency_key TEXT NOT NULL UNIQUE,po_id TEXT NOT NULL,quantity INTEGER NOT NULL,delivery_day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS network_state(id TEXT PRIMARY KEY,version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS mock_erp_action(receipt_id TEXT NOT NULL,sequence INTEGER NOT NULL,action_type TEXT NOT NULL,reference_id TEXT NOT NULL,payload_json TEXT NOT NULL,PRIMARY KEY(receipt_id,sequence));
"""

class AgentStore:
    def __init__(self, path: Path):
        self.path=path
        with self.connect() as db:
            db.executescript(SCHEMA)
            db.execute("INSERT OR IGNORE INTO po_state VALUES('PO-1042',1000,1)")
            db.execute("INSERT OR IGNORE INTO network_state VALUES('M5-NETWORK',1)")
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path)
        db.row_factory=sqlite3.Row
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
    def trace(self,run_id,node,detail):
        with self.connect() as db: db.execute("INSERT INTO trace(run_id,node,detail) VALUES(?,?,?)",(run_id,node,detail))
    def run(self,run_id):
        with self.connect() as db:
            row=db.execute("SELECT * FROM agent_run WHERE run_id=?",(run_id,)).fetchone()
        return dict(row) if row else None
    def update(self,run_id,**values):
        columns=", ".join(f"{key}=?" for key in values)
        with self.connect() as db: db.execute(f"UPDATE agent_run SET {columns} WHERE run_id=?",(*values.values(),run_id))
    def po(self,po_id):
        with self.connect() as db: return db.execute("SELECT * FROM po_state WHERE id=?",(po_id,)).fetchone()
