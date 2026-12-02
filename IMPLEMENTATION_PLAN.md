# Dependency-ordered milestones

Do not attempt all features in one patch. Each milestone ends with actual commands, test results, changed files and remaining risks. Commit only coherent verified changes. Never invent commit history. User reviews each milestone. No automatic deployment, spending, external transactions or public publishing.

M0 — Repository foundation: inspect local runtime (Python, Node, Git, Docker, available RAM/GPU), confirm new/empty repo and preserve existing files. Create backend/frontend scaffold, config, .gitignore, .env.example, dependency locks, CI skeleton and README. Implement seed fixtures and schema validation, migrations. Gate: clean install and deterministic fixture test, document missing dependencies. No paid API calls.

M1 — Planning core: implement canonical data, historical demand baseline, independent daily simulator, CP-SAT optimization, baselines and golden toy tests. Gate: exact expected fixture results, capacity/conservation/MOQ/lead-time checks, infeasible case, real test log. Add report JSON.

M2 — Closed-loop agent and execution: actual LangGraph flow with fixture provider, reconciliation, durable checkpoint, approval hash, version checks, mock ERP, transactional idempotency, trace events and FastAPI endpoints. Gate: complete offline event→plan→approve→execute→replay; reject unknown order, invalid quantity, malicious content, stale state and duplicate actions; restart integration test. PostgreSQL integration test required before claiming transactional reliability.

M3 — UI and reproducible delivery: React control tower, scenario display, baseline chart, action review, traces, receipt, offline evaluation dashboard, Compose quickstart, CI. Gate: clean-checkout demo verified, actual screenshots optional, test report generated. This is minimum shareable version, described accurately as offline prototype if no live LLM yet.

M4 — Live AI evidence: two real providers with opt-in keys and budget cap; actual Hugging Face model inference for retrieval; MCP read tools via real client/server; held-out extraction and tool evaluation; optional LangSmith; provider comparison and honest failure report. Gate: record actual IDs, revisions, sample counts, costs or unknown, real tests. If keys/hardware unavailable, clearly mark skipped, do not fabricate. Public data ingestion FreshRetailNet subset with verified license and schema; chronological forecast benchmark.

M5 — Optional enhancements: supplier PDF ingestion, local model/vLLM if compatible GPU, NOAA live risk signal, shipment bookings, larger network, multi-period production/BOM. Only after core is reliable. No need to implement all.

## Submission readiness
Source, setup, real demo recording, architecture, measured evaluation report, limitations, data/model attribution, and disclosure of AI coding assistance. Maintainers should run the demo, read core modules, modify one case, and be able to explain the objective, validation, provider choice, checkpointing, and idempotency. Publish only verified repository evidence and describe incomplete work transparently.
