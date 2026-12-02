# M0 corrective verification

Executed locally on 2026-12-01. No external model calls, paid APIs, repository publishing, or real-world transactions occurred.

## Supported Python installation

- Python 3.12.10 installed for the Windows user.
- Isolated environment: `.venv` (ignored by Git).
- `python -m pip install .`: passed; built and installed `supplygraph-ai==0.1.0`.
- Verification ran in the authorized Windows user context. The restricted sandbox account cannot resolve that user-scoped interpreter path.

## Commands and outcomes

```powershell
.\.venv\Scripts\python.exe --version
# Python 3.12.10

.\.venv\Scripts\python.exe scripts\validate_data.py
# valid synthetic fixture: 4f3fa345c510c93f1e6fc6bb15c2df894d033d7362ac7cbe020a838dfb4f6a5d
# valid untrusted supplier event fixture: event-po-1042-partial-001

$env:PYTHONPATH='backend'
.\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p 'test_*.py' -v
# Ran 12 tests — OK

npm.cmd ci --prefix frontend
# audited 1 package; 0 vulnerabilities

npm.cmd test --prefix frontend
# 0 tests, 0 failures (scaffold check only)
```

## Remaining limitations

- RAM inspection was denied by the sandbox.
- `nvidia-smi` is unavailable, and GPU availability is not established.
- PostgreSQL transaction semantics, third-party planning dependencies, OR-Tools, APIs, agents, and UI behavior remain outside M0.
- Frontend test coverage is intentionally zero until frontend implementation begins.

## Final acceptance regression

The five defects from the independent review were rerun directly against `validate_fixture` and all were rejected: null product name, string supplier boolean, invalid PO status, duplicate inventory, and aggregate inventory beyond facility capacity. M0 is accepted; M1 may proceed.
