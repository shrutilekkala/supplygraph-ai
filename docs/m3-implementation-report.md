# M3 implementation report and acceptance gate

Status: **accepted**.

## Implemented and measured

- Responsive React 19 and TypeScript control tower built with Vite.
- Live FastAPI dashboard endpoint supplies measured M1 optimization/forecast reports, synthetic-network records, workflow runs, and simulated transaction receipts. Operational KPI values are not duplicated in frontend source.
- Supplier disruption replay, exact-plan approval, rejection, and simulated ERP execution controls call typed backend endpoints and reflect server state.
- Replenishment policy comparison, recommended transfer actions, solver status, persisted agent trace, and measured forecasting evidence render from backend responses.
- SSE trace endpoint emits persisted events and terminal state. The client subscribes to it and automatically falls back to three-second polling when the stream is unavailable.
- Dedicated supplier inbox, demand/AI planning, inventory, approval/order history, agent trace, and evaluation views render live backend data.
- The what-if planner sends demand, supplier-delay, and lane-capacity inputs to the backend and runs the same rule-based and OR-Tools policy services used by the planning stack.
- Loading, API error, empty-trace, disabled approval, and disabled execution states are present.
- Offline/synthetic/simulated labels remain visible throughout the control tower.
- Responsive desktop, compact-sidebar, and mobile breakpoints are defined.

Live end-to-end verification produced `AWAITING_APPROVAL → APPROVED → EXECUTED`, receipt `d8247c99-bb41-5daa-81e1-1ee2fc1688ca`, six persisted trace events, and the measured 1,060-cent optimization objective. These are local simulated results.

## Verification results

- Python/PostgreSQL: 26 tests passed in 5.80 seconds on the supported local PostgreSQL service.
- Python dependency integrity: no broken requirements.
- Frontend: 2 component tests passed.
- TypeScript/Vite production build: passed; 31 modules, 203.48 kB JS (63.92 kB gzip), 6.69 kB CSS (2.14 kB gzip).
- Scenario API smoke test returned HTTP 200 with `do_nothing`, `greedy_rule`, and `ortools_cp_sat` measured results.
- npm audit: zero vulnerabilities after upgrading Vite to 7.3.8 and Vitest to 4.1.12.
- Live browser inspection confirmed the KPI cards, policy chart, event state, transfer table, approval controls, trace area, and four-method evaluation panel render correctly at `http://127.0.0.1:5173`.
- Playwright Chromium acceptance suite: 5/5 passed. It verifies every navigation view, two materially different what-if calculations ($10.60 versus $124.00 optimized cost), controlled API failure and recovery, disruption through simulated ERP execution, SSE failure with polling recovery, desktop overflow, and mobile layout.
- Browser console errors and unexpected failed requests: none during the navigation acceptance test.
- Genuine sanitized screenshots are preserved in `docs/screenshots/`: control tower, what-if planner, executed workflow, and mobile layout.

## Acceptance decision

All required automated browser checks passed. M3 is accepted. No real ERP action, paid API call, external message, publication, commit, or push occurred.

## Reproduction

```powershell
docker compose up -d postgres
$env:SUPPLYGRAPH_TEST_DATABASE_URL='postgresql://supplygraph:supplygraph-local-only@127.0.0.1:5432/supplygraph'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\uvicorn.exe app.api:app --app-dir backend --host 127.0.0.1 --port 8000
cd frontend
npm ci
npm test
npm run test:e2e
npm run build
npm run dev -- --host 127.0.0.1
```

No paid API, real ERP, email, repository publication, commit, or push was performed.
