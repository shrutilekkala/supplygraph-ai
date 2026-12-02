# Data specification

## Sources and boundaries
Primary historical benchmark candidate: FreshRetailNet-50K, https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K ; https://github.com/Dingdong-Inc/frn-50k-baseline ; paper https://arxiv.org/abs/2505.16319 . Reported CC BY 4.0 and stockout annotations must be verified from the current dataset card before use. Use actual schema inspection before mapping; no presumed column names. Historical observed sales are censored by stockouts. Download a small reproducible subset first; record source revision, split, checksum, retrieval date and attribution. Keep raw files ignored by Git unless license permits redistribution.

Secondary optional datasets: M5 https://www.kaggle.com/competitions/m5-forecasting-accuracy/data (competition terms); UCI Online Retail II https://archive.ics.uci.edu/dataset/502/online+retail+ii (returns and cancellations); multi-echelon optimization benchmark https://data.mendeley.com/datasets/pr3sdy5vp3/1 (verify license and schema); DocILE https://docile.rossum.ai/ (verify access and document rights). Do not join unrelated company datasets as if they describe the same physical network. Do not redistribute the supplied educational Globant dataset or private data. None of these sources has been downloaded or inspected for this handoff.

Optional genuine live feed: NWS https://www.weather.gov/documentation/services-web-api (US locations, required User-Agent, caching/backoff, weather risk only, not proof of delay). Event replay is simulated, clearly marked. No live feed required for P0.

## Canonical relational schema
All IDs strings or UUID; quantities integer base units >=0; money integer cents USD; dates ISO 8601, UTC event timestamps, daily planning dates in chosen business timezone (UTC for demo). Explicit units; no floating point money. Foreign keys and uniqueness enforced. Record created_at, source and version where mutable.
| Entity | Required fields beyond ID |
|---|---|
| product | sku unique, name, unit, unit_cost_cents, margin_cents, case_pack |
| supplier | name, location, lead_days, active |
| facility | type factory/warehouse, timezone, capacity_units |
| supplier_sku | supplier_id, sku, MOQ, pack_size, max_daily_qty, lead_days, unit_cost_cents |
| lane | origin_id, destination_id, transit_days, cost_per_unit_cents, daily_capacity |
| inventory | facility_id, sku, on_hand, reserved, safety_stock, version; unique facility/sku |
| demand | facility_id, sku, day, forecast_qty, actual_qty nullable, stockout_flag nullable |
| purchase_order | supplier_id, destination_id, status, version |
| po_line | po_id, sku, ordered_qty, received_qty, agreed_unit_cost_cents, due_day |
| inbound_schedule | po_line_id, arrival_day, qty, version |
| event | external_id unique, source, timestamp, raw_payload, hash |
| proposal | run_id, snapshot_version, canonical_json, plan_hash, status |
| approval | plan_hash, version, identity, decision, timestamp |
| transaction | idempotency_key unique, plan_hash, action, receipt, status |
| trace | run_id, node, started_at, duration_ms, status, model metadata |

Synthetic fixtures: seed 42, stable IDs, 2 warehouses, 2 suppliers, 3 SKUs, 14-day horizon, open POs, lane and capacity constraints, historical daily demand. Start small for exact expected outcomes. Add larger seeded scale only after correctness. Generate held-out communication cases with known labels independently of prompt templates. Include duplicates, partial deliveries, ambiguous dates, unknown SKU, conflicting amounts, adversarial instructions, missing fields. Data generator must respect conservation and referential integrity; intentional corrupt fixtures separate. Store a data manifest with license, provenance and generated/real/replayed flag. No PII.

## Required scripts
`seed_demo` (reset only explicit demo DB), `generate_cases --seed 42`, `download_public_data` (opt-in network; checksum and data card), `validate_data` (schema and referential checks). Tests run without downloads or credentials. Use actual downloaded data only after validating access; if unavailable report limitation, use synthetic fixture labeled as such.
