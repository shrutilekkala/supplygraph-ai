# M1 targeted verification

Status: **accepted** after the targeted verification pass.

## Forecast verification

The measured artifact is `evals/reports/m1-forecast-summary.json`. All four methods use the same last-14-observation chronological holdout. The split ends training on 2024-06-11 and begins evaluation on 2024-06-12. Only the 76 training observations are passed to forecast functions; there is no model selection on the test set.

The 14 test observations sum to only 6.1 normalized observed-sales units and four observations are zero. This small denominator amplifies absolute error: seasonal naive MAE is 0.5786 while WAPE is 1.3279 (132.79%). Intermittency and censoring can contribute, but this benchmark does not identify causal shares. FreshRetailNet sales are normalized observed sales, not latent customer demand. The stockout-aware mean excludes flagged rows; it does not reconstruct latent demand.

When actual sales sum to zero, MAE and count remain defined while WAPE and normalized bias are `null`. A regression test covers this behavior. The bounded 100-row sample contains only one complete evaluation series; expanding the benchmark is deferred rather than drawing conclusions from partial series.

## Optimization verification

The measured artifact is `evals/reports/m1-optimization-summary.json`. The independent simulator recomputes daily conservation and every cost component from solver decisions. For CP-SAT, those components total 1,060 cents, equal the reported objective and best bound; the measured gap is zero. Runtime is recorded per execution and is machine-dependent.

The greedy rule transfers 70 units because its first look-ahead includes the unavoidable day-zero shortage and reacts to it after the transfer lead-time cutoff. CP-SAT recognizes that this shortage cannot be recovered, transfers only the 60 units useful on later days, and therefore reaches the same 10 unmet units at 10 cents lower transfer cost. Both policies use the identical immutable `Scenario` object and the same independent simulator.

Tests cover inventory conservation, nonnegative inventory by construction, facility and lane capacity, aggregate duplicate actions, supplier capacity, MOQ, pack size, lead time, horizon, safety penalty, fill-rate infeasibility, and structured `PlanningError`/infeasible outcomes. Shared multi-SKU capacity and competing supplier choice require a model extension and remain explicitly deferred.

## M2 service contract

`ForecastingService` accepts an immutable `ForecastRequest` containing typed observations, horizon, and a closed forecast-method literal, and returns a `ForecastResponse`. `PlanningService` accepts a validated immutable `Scenario` and returns either a `SimulationResult` or `PlanResult`. Invalid operational inputs raise `PlanningError`; invalid forecast inputs raise `ValueError`; an infeasible solver request returns a plan with `status=INFEASIBLE`, empty actions, and no simulation. Scenario/event identifiers and approval state belong to M2 orchestration, not these deterministic computation services.

M2 tools must validate and deserialize inputs before invoking these services. LLM output is never an authority for quantities, feasibility, approval, or execution. Reproducibility requires the locked dependencies, fixture/data provenance, chronological split policy, CP-SAT seed 42, and one solver worker.

## Reproduction

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\run_m1_benchmark.py
.\.venv\Scripts\python.exe scripts\run_m1_demo.py
.\.venv\Scripts\python.exe -m pip check
```

The generated JSON reports are committed engineering evidence; the raw public-data sample remains ignored and is reproducible through the opt-in downloader and recorded provenance.
