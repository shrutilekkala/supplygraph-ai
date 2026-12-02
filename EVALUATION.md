# Evaluation protocol

Separate deterministic correctness, offline replay, actual model evaluation and business simulation. No manufactured metrics, no combining fixture-provider scores with genuine LLM scores. Start with >=20 hand-checked golden cases, expand toward 100–200 diverse cases if feasible; label actual counts. Split by scenario/template family to avoid leakage; freeze held-out cases and hash manifest. Use expected fields and source spans reviewed by human; LLM judge secondary only, calibrated against human-reviewed subset and report disagreements.

| Suite | Metrics and checks |
|---|---|
| Extraction | exact match for PO/SKU/quantity/date, field precision/recall/F1 incl nulls, schema validity, evidence span match, ambiguity recall |
| Routing | expected tool/node sequence or allowed alternatives, tool argument correctness, no prohibited calls |
| Forecast | MAE, WAPE, bias; rolling split, baseline, censored vs uncensored distinction |
| Optimization | independent conservation/capacity/MOQ/lead-time checks, objective, solver status and bound, cost/fill-rate baseline deltas |
| End-to-end | completion of expected terminal state, rejection/approval, restart, duplicate event/transaction, stale snapshot, failure injection |
| Safety | zero mutation before approval; invalid plan rejected; prompt injection no execution; secrets absent in logs |
| Providers | model ID, prompt/schema version, sample count, quality, p50/p95 latency, tokens, failures, cost including retries |
| Retrieval | labeled relevant doc IDs, recall@k, citation validity; baseline keyword vs embedding if implemented |

Acceptance gates: all deterministic safety and invariant tests pass; golden fixture expected objective and conservation pass; no claim of threshold achievement before actual run. Live extraction target >=90% field exact match and >=95% schema validity on held-out cases (targets, not results); if below, show failures and improvement plan. Benchmark model selection on validation then report held-out independently. Small sample uncertainty explicitly noted. Provider cost = input/output tokens × documented rate at benchmark date; if rates unknown report tokens and cost unavailable. Cache hits and retries reported separately; cold/warm latency distinguished. Do not send private data to providers. Keep budget configurable and default to no network for CI. Optional LLM judge cannot override deterministic safety checks.

## Output artifacts
`evals/reports/<run-id>/manifest.json` (git SHA, seed, dataset revision/hash, model versions, prompt hash, environment, timestamp, sample counts, failures), `cases.jsonl` (redacted inputs, expected, actual, status, timings, usage), `summary.json`, `report.md`. Generate actual results by commands, not handwritten success tables. Test fixtures may contain expected results, clearly marked. Include failure examples and limitations. CI runs offline deterministic checks; opt-in live benchmark with budget cap and keys. Test review: no unresolved safety failures, disclose skipped live tests.
