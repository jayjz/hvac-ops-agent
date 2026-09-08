# Claims and Evidence Ledger

Status: M0.1 recovery-hardening evidence, September 8, 2026. This ledger
supersedes historical portfolio claims for the current working tree; it does
not verify a deployment or business outcome.

## Historical M0 ledger (superseded)

The initial M0 entries below are preserved for audit. In particular, its clean
install/startup limitation was superseded by M0.1 verification below.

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

## Current M0.1 ledger

| Claim | Evidence | Status and limitation |
|---|---|---|
| Isolated clean install supports runtime entrypoints | Fresh Python 3.11.15 venv, `requirements.lock`, `pip check`, runtime imports, and local-only Uvicorn/Streamlit smokes. | Verified locally. Initial unprivileged pip network access failed with `WinError 10013`; approved network access was required. The long-running installer runner detached, but its task-owned process completed and an idempotent recheck returned exit 0. |
| Absent inventory is not zero inventory | `tests/test_m01_assessment_semantics.py` executes known zero and missing SKU cases through the parts specialist. | Verified: known zero is a shortage; absent stock is `unknown_inventory` with null on-hand quantity and unknown readiness. |
| Duplicate SKU aggregation is not assumed | `OperationsSnapshot` rejects normalized duplicate SKU records; regression test proves it. | Verified. Location/reservation aggregation is intentionally not implemented. |
| Cost and BOM uncertainty are preserved | Behavioral regressions exercise null unit cost and a known shortage alongside another job with unknown BOM. | Verified: estimated cost remains null; readiness is unknown while the known shortage is retained. |
| Source, assessment, readiness, and action state are distinct | `run_pm_job` behavior tests cover unavailable project input, required readiness failure, unsupported plan step, and disabled approval. | Verified locally: required readiness failure is failed; incomplete assessment is partial/review-required; disabled approval executes no side effect. |
| Mongo transitional helpers retain query/source failures | Fake-boundary tests exercise `days`, unavailable provenance, and malformed scheduled dates. | Verified without a Mongo server. Live Mongo connectivity, data semantics, and isolation are not verified. |
| Scheduler is a route optimizer or measured ROI exists | Scheduler names a sequential task method and its report has a no-measurement limitation. | False as a capability/result claim. No routing objective, travel calculation, savings, downtime, inventory improvement, ROI, or customer outcome was measured. |
| Orders, messages, approvals, synchronization, or production writeback execute | Orchestrator test asserts `not_executed_no_side_effect_adapter`; source inspection finds no M0 execution adapter. | False as an execution claim. Outputs are read-only proposals/export data only. |
| CI passed remotely | CI workflow installs the lock and invokes Ruff, mypy, pytest, and compilation. | Source-inspected only; no remote CI run occurred for this uncommitted worktree. |

### Exact M0.1 local commands

- `python -m pytest tests -q --basetemp .pytest-work` — 33 passed.
- `ruff check .` — all checks passed.
- `mypy core tests --config-file mypy.ini` — no issues in 28 source files.
- `python -m compileall -q api core ui utils views app.py cli.py` — exit 0.
- Isolated locked install: `python -m pip install --quiet --disable-pip-version-check -r requirements.lock`; `python -m pip check`; runtime imports — passed, with the idempotent recheck reporting `locked_install_recheck_exit=0 pip_check_exit=0`.
- Isolated local-only smokes: Uvicorn `GET /api` returned the API online payload; Streamlit `GET /_stcore/health` returned `"ok"`; both task-owned processes were stopped.
