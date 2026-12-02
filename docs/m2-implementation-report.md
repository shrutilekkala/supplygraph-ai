# M2 implementation report and acceptance gate

Status: **accepted** after PostgreSQL transaction verification.

## Implemented

- An actual LangGraph `StateGraph` runs deterministic extract, reconcile, plan, and validate nodes.
- `langgraph-checkpoint-sqlite` persists node checkpoints by stable run/thread ID; a restart test closes and recreates the service before approval.
- Strict Pydantic event and approval contracts reject extra fields and invalid types.
- Fixture extraction recognizes the supported PO commitment format. Prompt-like content remains inert data and cannot approve or execute anything.
- Reconciliation checks the mock ERP purchase order, ordered quantity, and snapshot version.
- The planning node invokes the deterministic M1 OR-Tools service and records its scenario ID, solver status, objective, and transfer decisions in the canonical plan.
- Approval is server-side and must match both the SHA-256 canonical plan hash and snapshot version.
- Execution uses a database transaction, stale-version check, unique run/idempotency constraints, deterministic receipt ID, and an atomic mock ERP mutation plus audit record.
- FastAPI exposes event ingestion, run retrieval, approval, and execution endpoints.
- Trace rows identify extraction, reconciliation, planning-tool invocation, validation, approval, and execution.

No LLM or paid API is used. Extraction is explicitly fixture-provider replay, not a claim of model extraction quality. No real order, email, or ERP is touched.

## Verified cases

The complete suite reports 23 passing tests. M2 integration tests cover the offline event → plan → approval → execution path, durable restart, repeat execution/idempotency, wrong plan hash, unknown PO, invalid quantity, stale snapshot, and malicious approval text. The prompt injection phrase does not alter the state transition and there is zero mutation before explicit server-side approval.

## PostgreSQL acceptance verification

Docker Desktop 29.6.1 ran the repository's PostgreSQL 16 Alpine service to a healthy state. The isolated integration suite applied `0002_agent_postgres.sql` and verified transaction rollback after an injected midway failure, concurrent duplicate execution with a single receipt and single version increment, stale-snapshot rejection, and approval-hash rejection. The complete suite passed 26 tests in 5.96 seconds and `pip check` reported no broken requirements.

The PostgreSQL executor locks both run and PO rows with `SELECT ... FOR UPDATE`, uses unique run and idempotency keys, and commits the receipt, PO version mutation, and run state atomically. These are local simulated-ERP results, not a claim of distributed exactly-once behavior with an external ERP.

The current workflow supports one fixture event grammar and one deterministic planning scenario. It does not yet evaluate LLM extraction, arbitrary supplier documents, multiple PO lines, or an external ERP/outbox. Those limitations are not silently substituted with synthetic claims.

## Reproduction

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\uvicorn.exe app.api:app --app-dir backend
```

PostgreSQL reproduction:

```powershell
docker compose up -d postgres
$env:SUPPLYGRAPH_TEST_DATABASE_URL='postgresql://supplygraph:supplygraph-local-only@127.0.0.1:5432/supplygraph'
.\.venv\Scripts\python.exe -m pytest -q
```
