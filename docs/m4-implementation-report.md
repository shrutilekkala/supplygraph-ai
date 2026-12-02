# M4 implementation report and acceptance gate

Status: **ready for architectural acceptance review**. M5 has not started.

## Implemented

- Typed provider contract returns structured supplier commitments, status, model ID, latency, token usage when supplied, provider response ID, and errors.
- OpenAI adapter uses the Responses API structured parsing interface. Anthropic adapter uses a forced typed tool schema. Model IDs remain environment configuration.
- Explicit `offline`, `openai`, and `anthropic` modes never silently substitute fixtures after a cloud failure.
- Missing cloud credentials fail closed as `unavailable`; no API call is attempted.
- Local JSONL observability records prompt hashes rather than prompt bodies, model/provider, latency, status, usage, response ID, and error class.
- Genuine MCP protocol integration uses the official Python SDK, a FastMCP server, a real initialized client session, tool discovery, and client/server calls. MCP tools are read-only or computational; ERP mutation remains outside LLM control.
- Genuine local Hugging Face inference compares two CPU sentence-transformers with exact model revisions.
- Twenty hand-checked supplier-extraction cases are frozen in JSONL and hashed in the measured report.

## Measured results

Hardware: Windows 11, Intel64 CPU, no GPU claim.

- `sentence-transformers/all-MiniLM-L6-v2` revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`: 4 retrieval cases, 75% top-1 accuracy, 629.94 ms warm cached load, 27.31 ms mean search.
- `sentence-transformers/paraphrase-MiniLM-L3-v2` revision `4ca70771034acceecb2e72475f72050fcdde4ddc`: 4 retrieval cases, 50% top-1 accuracy, 181.73 ms warm cached load, 10.61 ms mean search.
- Offline regex replay: 20 cases, 100% field/case accuracy and 100% schema validity, 0.082 ms mean. This deterministic result is explicitly excluded from live LLM scoring.
- Complete Python/PostgreSQL/MCP suite: 30 passed in 16.27 seconds.
- Dependency integrity: no broken requirements.
- Frontend: 2/2 unit tests; production build passed.
- Playwright Chromium: 5/5 browser tests passed.

Measured values are preserved in `evals/reports/m4-benchmark.json`. Small retrieval samples have high uncertainty and are model-selection evidence, not production-quality claims.

## Cloud-provider boundary

OpenAI and Anthropic live inference was **not executed**. No authorized API keys or paid/free-tier account access were provided, and no spend was approved. Therefore this milestone claims implemented and locally tested adapter behavior, not cloud quality, latency, token, or cost measurements. The report records both providers as skipped rather than inventing results.

## Known limitations

- The genuine Hugging Face task is semantic policy retrieval, not local generative text inference.
- Four retrieval queries are sufficient to prove actual inference and expose a quality/latency tradeoff, but insufficient for a strong statistical model-selection conclusion.
- Provider SDK contracts are exercised through fail-closed tests; successful cloud responses require an opt-in key and an explicitly configured model ID.
- Local telemetry is a prototype JSONL sink. LangSmith remains optional and unconfigured.
- MCP integration uses an actual in-memory protocol transport for deterministic tests; the server also exposes stdio for external local clients.

## Reproduction

```powershell
$env:PYTHONPATH='backend'
$env:HF_HUB_OFFLINE='1' # after the pinned models are cached
.\.venv\Scripts\python.exe scripts\run_m4_benchmark.py
$env:SUPPLYGRAPH_TEST_DATABASE_URL='postgresql://supplygraph:supplygraph-local-only@127.0.0.1:5432/supplygraph'
.\.venv\Scripts\python.exe -m pytest -q
cd frontend
npm test
npm run build
npm run test:e2e
```

No paid API, email, real ERP action, commit, push, or publication was performed.
