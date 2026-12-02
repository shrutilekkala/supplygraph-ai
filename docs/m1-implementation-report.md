# M1 implementation report

## Outcome

M1 implements a lightweight decision-engine vertical slice and stops before M2. Typed `ForecastingService` and `PlanningService` interfaces are ready for later LangGraph/MCP adapters.

## Implemented

- Chronological split; seasonal-naive, rolling-mean, stockout-aware mean, and damped-trend forecasts; MAE, WAPE, and bias.
- Independent daily simulator with conservation, demand service, lost sales, capacity, MOQ, pack, lead-time, and horizon validation.
- OR-Tools 9.15.6755 CP-SAT optimization with deterministic seed, integer transfer/procurement, capacity, safety, and optional fill-rate constraints.
- Do-nothing, greedy-rule, and optimized policy comparison.
- Opt-in FreshRetailNet-50K 100-row ingestion and schema validation, separate from synthetic operations.

## Actual results

The Python 3.12 suite ran 20 tests successfully. It covers the golden objective, conservation, capacity, MOQ/pack, horizon, infeasibility, zero demand, forecasting, public-data schema, typed services, and procurement integration.

Golden synthetic fixture: do-nothing objective 7,000 cents with 70 unmet units; greedy objective 1,070 cents with 70 transferred and 10 unmet; CP-SAT OPTIMAL objective 1,060 cents with 60 transferred and 10 unmet. These are toy-scenario results, not real operational impact.

## Public benchmark

FreshRetailNet-50K revision `c374e85975c82816c495acfa904cc55ab14a47d3`, CC BY 4.0. Raw sample SHA-256: `161a1394f65fdaf5ba7c2ac267c7db9398691c772b39254ca568d9e723a2e259`.

The selected series had 76 train and 14 chronological test observations; 30 training rows were stockout-affected. Seasonal naive measured MAE 0.5786 and WAPE 1.3279 on normalized observed sales. See `evals/reports/m1-forecast-summary.json` for all measured values.

## Limitations

- The 100-row sample is too small for broad model-selection claims.
- Normalized sales are censored; stockout-aware mean excludes affected rows but does not reconstruct latent demand.
- Damped trend is a lightweight advanced baseline, not LightGBM/TFT.
- Optimization currently covers one SKU, one transfer lane, and one supplier option; shared multi-SKU capacity is deferred.
- PostgreSQL, agents, APIs, MCP, and UI remain outside M1.

## Main changed areas

`backend/app/planning/`, planning unit/integration tests, public-data and benchmark scripts, pinned dependencies, provenance, and tracked evaluation reports.

