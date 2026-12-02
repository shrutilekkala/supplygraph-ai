# Product requirements

## Users and workflow
A supply planner reviews supplier emails and reconciles open POs. An operations approver checks a feasible alternative and explicitly authorizes a simulated transaction. A technical reviewer runs the demo and inspects evidence and benchmarks. These are demo roles, not an enterprise authentication claim.

## P0 vertical slice
Seed a fictional CPG network with SKU-102, two warehouses, two suppliers, open PO-1042 and daily demand. Ingest a message: "PO-1042: 600 of 1,000 units will arrive on the original date; remaining 400 arrive seven days later." Require an explicit arrival date in the fixture or resolve against PO date; ambiguous ship vs arrival dates must be flagged. Extract structured commitments, reconcile to PO, simulate baseline, calculate optimized alternatives, validate, show incremental cost and fill-rate change, approve or reject, create mock TO/PO amendment, and show audit receipt. Replay the same event without duplicating transactions. Default offline fixture mode clearly labeled (not real LLM extraction).

## Scope and acceptance
| ID | Requirement | Observable acceptance |
|---|---|---|
| R1 | Ingest supplier email/JSON event | stable event ID, raw hash, timestamp, validation, deduplication |
| R2 | Extract structured change | source spans, nullable uncertain fields, no invented IDs or dates |
| R3 | Reconcile | reject unknown PO, inconsistent SKU/quantities; ambiguity routes to review |
| R4 | Simulate | daily inventory balance, unmet demand, cost and risk by SKU/location |
| R5 | Optimize | feasible integer transfer/procurement plan with solver status and baseline comparison |
| R6 | Explain | numeric values sourced from simulation, citations to record IDs; no unsupported numbers |
| R7 | Approve | exact plan hash + version + approver recorded, stale approval rejected |
| R8 | Execute | atomic mock ERP mutation, idempotency key, audit receipt, no external side effects |
| R9 | Observe | trace ID, node status, durations, errors and provider metadata |
| R10 | Reproduce | clean checkout, documented launch, seed command, tests, offline demo |
| R11 | Evaluate | frozen labeled cases, baseline comparison, machine-readable reports |

P1: actual OpenAI and Anthropic adapters (keys provided by user), real MCP transport, Hugging Face semantic retrieval of supplier policy snippets, model benchmarking and optional LangSmith traces, FreshRetailNet historical demand adapter, small UI scenario explorer. P2: document/PDF extraction, additional scenario types, booking simulator, optional local LLM and NOAA alert integration. Do not block P0 on these. No real supplier outreach, financial commitments, multi-tenancy, or proprietary integrations.

## Failure behavior
Unknown order, ambiguous commitment, invalid quantity, stale snapshot, solver infeasible, provider outage, duplicate event, rejected approval and failed ERP transaction each have visible state and safe recovery. Do not silently turn failures into success. If no feasible plan, display reason and seek review. No execution before approval.
