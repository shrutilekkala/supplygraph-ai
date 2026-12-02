# UI and reviewer experience

Build an accessible React/TypeScript interface, not a static mockup. Desktop first, responsive layout, simple neutral palette, keyboard accessible controls, readable chart labels. Use original product branding. Clearly distinguish the configurable network, offline replay versus actual model calls, and sandboxed ERP execution. No fabricated KPI values; every numeric tile derives from API results.

## Main demo screen
Left: event inbox and scenario selector. Center: original PO, parsed changes with source spans, affected SKU/location, baseline vs optimized daily inventory line chart and action table. Right: plan rationale, total simulated cost, fill rate, unmet units, incremental delta, solver status. Review actions: approve exact plan, reject, execute approved plan; disabled until valid; confirmation displays quantities/destinations and simulated-only label. Timeline shows state transitions and errors. Receipt shows transaction ID and before/after schedule. Replay same event button demonstrates idempotency. Reset demo explicitly confirms destructive reset of demo data only.

## Secondary views
Evaluation tab: actual available reports, model labels, sample counts, metrics, cost/latency, failures, no fake numbers; missing live benchmark says not run. Trace tab: node durations, tool inputs redacted, retry status, correlation IDs, optional LangSmith link only if enabled. Data tab: provenance manifest and synthetic network summary. P1 what-if input validates integer quantities and dates, runs isolated scenario. Show loading, empty, error, review and infeasible states. SSE reconnect with polling fallback.

## Review flow
README quickstart leads to seeded demo. A reviewer can reproduce baseline vs solver, inspect evidence, deny approval, approve, execute, replay and inspect audit. Provide a 2–3 minute recording only after implementation works; keep optional external model keys out of demo path. UI acceptance: no hardcoded outcome metrics, no broken navigation, approve/execute controls reflect server state, trace and report reflect actual run.
