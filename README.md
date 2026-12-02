# SupplyGraph AI

**Agentic Supply Chain Planning & Execution**

SupplyGraph AI transforms unstructured supplier communications and operational data into optimized, executable supply chain decisions.

The platform combines LLM-powered agents, demand forecasting, multi-echelon inventory optimization, and governed transaction execution to help businesses anticipate disruptions, evaluate replenishment strategies, and coordinate product flows across suppliers, facilities, warehouses, and sales channels.

Built with Python, LangGraph, MCP, Hugging Face, Google OR-Tools, FastAPI, PostgreSQL, and React, the system integrates genuine local LLM inference with deterministic optimization, human approval controls, and reproducible evaluation pipelines.

The application uses real-world historical demand data from FreshRetailNet-50K and a configurable supply network for validating planning decisions and sandboxed ERP execution. These two data contexts remain deliberately separate.

## Product preview

### Multi-echelon planning

[![SupplyGraph AI multi-echelon network planner](docs/screenshots/m5-network-planner.png)](docs/screenshots/m5-network-planner.png)

### Genuine local LLM execution

[![SupplyGraph AI genuine local Qwen execution workflow](docs/screenshots/m4-1-genuine-local-executed.png)](docs/screenshots/m4-1-genuine-local-executed.png)

## What it demonstrates

- Converts supplier communications into validated, structured disruption events.
- Forecasts demand with chronological evaluation against real-world retail history.
- Compares no-action, rule-based, and constrained optimization policies.
- Plans procurement and inter-warehouse transfers across products, sources, and facilities.
- Translates natural-language scenarios into typed planning parameters.
- Routes purchase orders, production recommendations, transfer orders, and shipment bookings through snapshot-bound human approval.
- Executes approved records in an idempotent sandboxed ERP environment with audit receipts.
- Benchmarks genuine local Qwen inference, Hugging Face retrieval, tool selection, latency, and failures.

## System flow

```mermaid
flowchart LR
  A[Supplier communications] --> B[LLM extraction and validation]
  C[Demand history] --> D[Forecasting]
  E[Operational network] --> F[Inventory projection]
  B --> G[LangGraph workflow]
  D --> G
  F --> G
  G --> H[OR-Tools planning]
  H --> I[Human approval]
  I --> J[Governed transaction execution]
  G <--> K[MCP tools]
  G --> L[Traces and evaluation]
```

## Measured evidence

All values below come from tracked repository artifacts; they are not marketing estimates.

- Multi-echelon benchmark: OR-Tools delivered 99.83% service, 1 unmet unit, and a $697.97 scenario objective. The no-action policy delivered 22.45% service and a $2,599.22 objective. Solver status was `FEASIBLE`, with a 2.19% optimality gap under the 10-second limit.
- Local generation benchmark: Qwen2.5-0.5B-Instruct extraction F1 0.75, safe abstention 1.00, and tool task completion 0.667.
- Retrieval benchmark: 20-query Top-1 accuracy 0.95 using genuinely executed, revision-pinned Hugging Face models.
- M5 focused tests: 5/5 passed. Frontend tests: 2/2 passed. Production frontend build passed.

See [`evals/reports/`](evals/reports/) for raw outputs, failure cases, provenance, timings, solver bounds, and policy actions.

## Quick start

Prerequisites: Python 3.12, Node.js, and PostgreSQL for database integration tests.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
npm.cmd ci --prefix frontend
```

Start the API and control tower:

```powershell
$env:PYTHONPATH='backend'
.\.venv\Scripts\uvicorn.exe app.api:app --app-dir backend --host 127.0.0.1 --port 8000
npm.cmd run dev --prefix frontend -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`.

### macOS/Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
npm --prefix frontend ci
```

Start the API and control tower in separate terminals:

```bash
PYTHONPATH=backend .venv/bin/uvicorn app.api:app --app-dir backend --host 127.0.0.1 --port 8000
npm --prefix frontend run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`.

## Reproduce the evidence

### Windows PowerShell

```powershell
$env:PYTHONPATH='backend'
.\.venv\Scripts\python.exe -m pytest backend\tests -q
.\.venv\Scripts\python.exe scripts\run_m1_benchmark.py
.\.venv\Scripts\python.exe scripts\run_m4_benchmark.py
.\.venv\Scripts\python.exe scripts\run_m5_benchmark.py
npm.cmd test --prefix frontend -- --run
npm.cmd run build --prefix frontend
```

### macOS/Linux

```bash
PYTHONPATH=backend .venv/bin/python -m pytest backend/tests -q
PYTHONPATH=backend .venv/bin/python scripts/run_m1_benchmark.py
PYTHONPATH=backend .venv/bin/python scripts/run_m4_benchmark.py
PYTHONPATH=backend .venv/bin/python scripts/run_m5_benchmark.py
npm --prefix frontend test -- --run
npm --prefix frontend run build
```

The FreshRetailNet benchmark uses a pinned revision and tracked checksum. To recreate the ignored raw sample explicitly:

```powershell
.\.venv\Scripts\python.exe scripts\download_public_data.py --rows 100 --allow-network
```

On macOS/Linux, use `.venv/bin/python scripts/download_public_data.py --rows 100 --allow-network`.

Local generative evaluation requires the separately provisioned `Qwen/Qwen2.5-0.5B-Instruct` checkpoint; the model weights are intentionally not committed. Cloud OpenAI and Anthropic adapters are configurable, but live cloud inference is not claimed.

## Safety and execution controls

- Structured schemas and runtime validation at every external boundary.
- Deterministic tool allowlists; free-form model output cannot directly mutate records.
- Exact plan hash and network snapshot approval to prevent stale execution.
- Transactional, idempotent execution with persistent receipts and audit traces.
- No credentials, model weights, raw private communications, or external ERP connections in the repository.

## Documentation

- [`docs/m5-implementation-report.md`](docs/m5-implementation-report.md) — final implementation and measured results
- [`docs/demo-script.md`](docs/demo-script.md) — concise technical walkthrough
- [`ARCHITECTURE.md`](ARCHITECTURE.md) — boundaries, reliability, and persistence
- [`OPTIMIZATION.md`](OPTIMIZATION.md) — forecasts, objective, and constraints
- [`AGENT_DESIGN.md`](AGENT_DESIGN.md) — agent routing and controls
- [`EVALUATION.md`](EVALUATION.md) — benchmark design and reporting rules
- [`data/provenance/`](data/provenance/) — dataset revision, source, and checksums
- [`DATA_ATTRIBUTION.md`](DATA_ATTRIBUTION.md) — public dataset and model attribution

## Scope and limitations

The operational network is configurable test data, while FreshRetailNet-50K is used only as a real-world forecasting benchmark. Supplier communication cases are an evaluation corpus. ERP execution is isolated from external systems. A small local model is useful for reproducible engineering evidence but has measured extraction and tool-selection limitations; deterministic validation and human approval remain mandatory.

## License and development attribution

Project source is released under the [MIT License](LICENSE). External datasets and models retain their own licenses; see [DATA_ATTRIBUTION.md](DATA_ATTRIBUTION.md). The implementation was developed with AI coding assistance and validated through the checked-in tests, benchmark artifacts, and documented manual review gates.
