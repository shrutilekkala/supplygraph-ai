# Engineering decision log

## 2026-12-01 — M0 runtime and dependency boundary

- Target Python 3.11/3.12. The inspected machine exposes Python 3.14 only, so the eventual FastAPI, LangGraph, and OR-Tools stack is not claimed as locally verified.
- Keep M0 canonical validation and deterministic fixtures on the standard library so offline checks need no network access or credentials.
- Add third-party packages with tested exact locks in the milestone that exercises them; `requirements.lock` is intentionally empty in M0.
- Provide SQLite-compatible DDL for offline schema checks. PostgreSQL transaction semantics remain an explicit M2 integration gate.
- Docker CLI and legacy Docker Compose are installed, but containers were not started in M0.

## 2026-12-01 — Independent M0 corrective review

- Dataclass annotations alone do not enforce runtime types. Canonical parsing now checks exact string, integer, boolean, date, timestamp, and enum types before constructing records.
- Fixture validation now rejects unexpected top-level fields, duplicate canonical identifiers, duplicate facility/SKU inventory, invalid references, and aggregate inventory beyond facility capacity.
- The supplier communication fixture is validated as untrusted synthetic replay data; no extraction or agent behavior is added in M0.
- CI installs the package under Python 3.12 before running tests. Python 3.12.10 was installed for the Windows user, a repository-local `.venv` was created, the package installed cleanly, and the corrected suite passed there.
- Frontend `node --test` remains a scaffold check with zero frontend tests and is reported as such.

## 2026-12-01 — M0 acceptance gate

The five independent-review regressions were executed directly against the corrected validator and all five invalid fixtures were rejected. M0 is complete. M1 is authorized as a separate milestone.

## 2026-12-01 — M1 decision engine

- Pin OR-Tools 9.15.6755 for its verified Python 3.12 Windows wheel.
- Replay every solver plan through an independent simulator.
- Keep FreshRetailNet separate from the fictional operational network.
- Preserve the public sample checksum and revision while ignoring raw data.
- Label damped trend as a lightweight advanced baseline, not a state-of-the-art model.
# M1 acceptance gate

M1 was accepted after targeted verification of chronological forecasting evaluation, zero-actual metrics, independent objective reconciliation, aggregate action constraints, solver status/bound/gap/runtime, and typed M2 integration contracts. See `docs/m1-verification-report.md`. Multi-series benchmarking and shared multi-SKU optimization remain later enhancements and are not represented as completed.

# M2 acceptance gate

M2 was accepted after the SQLite restart/idempotency suite and PostgreSQL 16 transaction suite passed. PostgreSQL verification includes rollback on injected failure, concurrent duplicate execution, row locking, stale snapshot rejection, and approval-hash rejection. External ERP exactly-once delivery remains out of scope.
