# Architecture

Use a modular monolith initially. Python 3.11/3.12 (choose after verifying dependencies), FastAPI, Pydantic, LangGraph, OR-Tools, SQLAlchemy/Alembic, PostgreSQL, React/TypeScript/Vite, pytest, Docker Compose. SQLite may support offline unit tests; integration tests must exercise PostgreSQL transaction semantics. Pin tested dependencies in lockfiles; do not assume API versions. Redis/LiteLLM optional only when justified; direct provider adapters are acceptable and easier to audit. No Kubernetes or Kafka in MVP.

```mermaid
flowchart LR
 E[Email or ERP event] --> I[Ingestion and validation]
 I --> G[LangGraph orchestrator]
 G --> X[LLM extraction adapter]
 G --> T[Typed read tools / MCP]
 T --> D[(Operational database)]
 G --> S[Forecast and simulator]
 S --> O[OR-Tools optimizer]
 O --> V[Independent validator]
 V --> A[Approval interrupt]
 A --> Q[Transactional mock ERP]
 Q --> D
 G --> L[Trace and evaluation records]
 U[React UI] <--> F[FastAPI]
 F <--> G
```

## Repository layout
```
backend/app/{api,domain,db,ingestion,agents,providers,tools,planning,execution,telemetry}/
backend/tests/{unit,integration,e2e}/
frontend/src/{pages,components,api}/
data/{fixtures,schemas}/
scripts/{seed,download,benchmark}/
evals/{cases,reports}/
docs/  docker-compose.yml  .env.example  .github/workflows/ci.yml
```

## API contracts (version /api/v1)
- POST /events: {event_id,source,occurred_at,payload}; 202 accepted or original run for duplicate.
- GET /runs/{id}: state, plan_version, trace_id, errors and results.
- GET /runs/{id}/events: SSE with monotonic sequence; reconnect using Last-Event-ID; polling fallback. Persist event log before broadcast.
- POST /runs/{id}/approve: {plan_hash,plan_version,decision}; identity from authenticated demo session or explicit demo identity, never trusted from email. 409 stale.
- POST /runs/{id}/execute: authorized approved plan only; return original receipt for same idempotency key. 409 on conflicting key/hash.
- GET /inventory, /purchase-orders, /transactions, /evaluations: read-only, paginated as appropriate.
- POST /scenarios: typed disruption parameters; scenario-only, cannot mutate ERP.
- GET /health and /ready: readiness checks without secrets.

## State and persistence
Run states RECEIVED, EXTRACTED, NEEDS_REVIEW, RECONCILED, PLANNED, VALIDATED, AWAITING_APPROVAL, APPROVED, REJECTED, EXECUTED, FAILED. Use LangGraph durable checkpoints, not in-memory state across restarts. Store source event hash, extraction version, snapshot version, proposal hash, approval, receipts and trace metadata. Optimistic concurrency with snapshot version; approval bound to canonical plan hash. Lock relevant rows and revalidate in transaction before writing. Unique constraint on event ID and transaction idempotency key; atomic audit + mutation. In this single database mock ERP no distributed exactly-once guarantee is claimed. Future external connectors need outbox, provider idempotency and reconciliation.

## Security/reliability
Read-only agent tools separated from mutation service. Allowlisted operations, strict schemas, bounded node retries, timeout budgets, no arbitrary SQL, no secrets in browser/logs. Treat email/RAG as untrusted data. Never permit it to change policy. Redact traces; keep external telemetry opt-in. Demo binds locally by default; public deployment requires auth, TLS, rate limits, CORS restrictions and budget caps. Offline replay labeled everywhere. Log request IDs, per-node elapsed time, errors, model IDs, token usage and cost provenance. No fake telemetry.
