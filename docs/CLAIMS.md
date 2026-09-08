# Claims and Evidence Ledger

Status: M0 recovery evidence, September 8, 2026. This ledger supersedes
historical portfolio claims for the current working tree; it does not verify a
deployment or business outcome.

| Claim | Evidence | Status and limitation |
|---|---|---|
| Deterministic assessment path | `tests/test_e2e_orchestrator.py` invokes `run_pm_job` with only a fixture source fake; `python -m pytest tests/ -q --basetemp .pytest-work` returned 21 passed. | Verified locally for fixture shortage and unavailable-live-source scenarios. |
| Source provenance is explicit | `OperationsSnapshot` requires `SourceProvenance`; `MongoDBTools.load_snapshot` returns `synthetic`, `available`, or `unavailable` without live-to-fixture substitution. | Verified by unit/full-path tests. A live Mongo server was not exercised. |
| Synthetic mode runs real code | `utils/engine.py` selects `source_mode` and calls `run_pm_job`; no static synthetic-result builder remains. | Verified by source regression test and full-path orchestrator test. |
| Specialist implementation is canonical | `core/agents/specialists/` contains the registered implementations; the legacy sibling module is a deprecated marker only. | Verified by `tests/test_specialists_split_and_streamlit.py`. |
| A shortage can block readiness | The E2E fixture requires 3 filters with 2 on hand and produces a 1-unit shortage and `blocked` result. | Verified. It is fixture evidence, not a field evaluation. |
| Live Mongo synchronization | The assessment performs reads only and carries source status; M0 has no sync/write path. | Do not claim synchronization or data freshness. |
| Orders, messages, and approvals execute | `_record_unexecuted_actions` explicitly reports `not_executed_no_side_effect_adapter`. | False as an execution claim; proposals only. |
| 0.88 route efficiency, 0.45/30–50% downtime, 25% inventory improvement, dollar savings, or ROI | Fixed scheduler/ROI values were removed from the active deterministic path and report. | Not measured. No product-result claim is permitted. |
| CI gates pass | Workflow now runs non-mutating Ruff, mypy, pytest, and compilation for `main` and `dev/ai-integration`; local versions all passed. | CI has not run remotely at this working-tree state. |
| Clean install and UI/API startup | Isolated Python 3.11 install was attempted twice after approved network access; pip terminated during install and the clean environment had no installed `streamlit`/`pydantic`. | Not verified; environmental installation failure remains. |

## Exact local commands

- `python -m pytest tests/ -q --basetemp .pytest-work` — 21 passed.
- `ruff check .` — all checks passed.
- `mypy core tests --config-file mypy.ini` — no issues in 27 source files.
- `python -m compileall -q api core ui utils views app.py cli.py` — exit 0.

No claim in this file establishes customer value, hosted-demo reliability, real
supplier availability, truck inventory, road-routing performance, or a
production integration.
