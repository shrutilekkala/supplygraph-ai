# M0 runtime inspection

Inspected on 2026-12-01 in the local Codex sandbox.

| Component | Observed result |
| --- | --- |
| Default Python | Python 3.14.7 (`C:\Python314\python.exe`) |
| Supported Python | Python 3.12.10 installed for the Windows user; repository `.venv` created and verified |
| Node.js | v24.19.0 |
| npm | 11.17.0 via `npm.cmd` |
| Git | 2.55.0.windows.3 |
| Docker CLI | 29.6.1 |
| Docker Compose | 5.1.4 via `docker-compose` |
| RAM | Inspection denied by sandbox permissions |
| GPU | `nvidia-smi` unavailable; full inspection denied by sandbox permissions |

The clean local package installation and M0 suite pass under Python 3.12.10 in the authorized Windows user context. The separate restricted sandbox account cannot resolve the user-level interpreter embedded in `.venv`; this is an execution-account boundary, not a package-install failure. The project version requirement remains `>=3.11,<3.13`. M1 dependency and OR-Tools compatibility have not been tested yet.
