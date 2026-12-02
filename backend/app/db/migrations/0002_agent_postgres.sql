CREATE TABLE IF NOT EXISTS agent_po_state (
  id TEXT PRIMARY KEY,
  ordered_qty INTEGER NOT NULL CHECK (ordered_qty > 0),
  version INTEGER NOT NULL CHECK (version > 0)
);
CREATE TABLE IF NOT EXISTS agent_run (
  run_id TEXT PRIMARY KEY,
  event_id TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL,
  snapshot_version INTEGER,
  plan_hash TEXT,
  receipt_id TEXT
);
CREATE TABLE IF NOT EXISTS mock_erp_receipt (
  id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL UNIQUE REFERENCES agent_run(run_id),
  idempotency_key TEXT NOT NULL UNIQUE,
  po_id TEXT NOT NULL REFERENCES agent_po_state(id),
  quantity INTEGER NOT NULL CHECK (quantity > 0)
);
