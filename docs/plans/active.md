# Active execution record — M0 recovery and M0.1 hardening

Status: M0.1 completed locally on September 8, 2026. This is an execution
record, not a release, deployment, or business-outcome claim. M1+ are not
authorized.

## Historical M0 record (superseded by the M0.1 record below)

The following M0 snapshot is preserved as historical evidence. Its checkout,
clean-install, and startup statements must not be read as current facts.

## Preservation and baseline

- Initial checkout: `main` at `9130ce8e2488f062a39dbd8d9ee64f63791e0e58`.
- Pre-existing untracked files: `CLAIMS.md`, `ENGINEERING.md`, `FIRST_TASK.md`,
  `PROJECT.md`, `ROADMAP.md`, and `repomix-output.xml`. No reset, clean, stash,
  switch, commit, or external mutation was performed. The checkout remains on
  `main` because a switch could collide with these user-owned files; all edits
  remain reviewable in the working tree.
- Environment: Python 3.11.15; pip 24.0 in the shared Hermes environment.
  `python -m pip check` reports that `hermes-agent 0.18.2` requires
  `openai==2.24.0` while the environment has `openai 3.8.0`.
- Baseline commands: `python -m pytest tests/ -q` stopped in collection because
  `tests/test_ar_date_handling.py` imports missing `streamlit_app`. `ruff check
  .` reported 9 violations. `mypy core tests --config-file mypy.ini` reported
  8 errors. `python -m compileall -q api core ui utils views app.py cli.py`
  succeeded.

## Verified M0 findings

1. Python resolves `core.agents.specialists` to the split package, leaving the
   legacy `core/agents/specialists.py` as an incompatible, dead duplicate.
2. The selected inventory and risk specialists are abstract `pass` classes;
   the default orchestrator cannot construct them.
3. Streamlit synthetic mode returns `_build_synthetic_result`, a static success
   dictionary, without calling the orchestrator.
4. Mongo reads silently substitute fixture/hard-coded records after an error or
   empty result; specialists then claim `mongo_synced=True`.
5. The purported E2E test constructs result models rather than executing the
   orchestrator. The scheduler reports fixed 0.88/0.45 metrics and approved
   actions report orders/reminders as executed despite only logging "Would".

## M0 execution sequence

- [x] Record preservation state, environment, and baseline failures.
- [x] Establish canonical contracts, provenance, and deterministic specialists.
- [x] Route synthetic mode through the actual orchestrator and replace the fake
  E2E test with a full-path test using only a fake source boundary.
- [x] Correct action, ROI, synchronization, CI, and startup claims.
- [x] Re-run and record all local M0 gates; update the claims ledger with results.

## Final M0 verification (September 8, 2026)

- `python -m pytest tests/ -q --basetemp .pytest-work` — **21 passed**.
  The explicit base temp is required in this environment because its default
  shared temp root denies pytest writes. The test suite covers a genuine
  full-path shortage and unavailable-live-source result.
- `ruff check .` — **All checks passed**.
- `mypy core tests --config-file mypy.ini` — **Success: no issues found in 27
  source files**.
- `python -m compileall -q api core ui utils views app.py cli.py` — **exit 0**.
- A clean temporary Python 3.11 environment was created under the system temp
  directory. Initial dependency download was sandbox-blocked; after approval,
  pip downloaded dependencies but twice terminated while installing them, with
  no packages registered in the clean environment. Consequently `import app`
  reports missing `streamlit`; clean-install and UI/API import smoke are
  **not verified**. The shared environment must not be treated as a substitute
  because it has an unrelated `hermes-agent`/OpenAI version conflict.

## M0.1 execution record

### Authority and preservation

- Current branch at start and completion: `feat/m0-recovery`, tracking
  `origin/feat/m0-recovery`; checkpoint `8b9c64d` was already committed and
  pushed before this work. No commit, push, reset, clean, stash, merge,
  deployment, production write, or external action was performed in M0.1.
- The initial tree had no tracked modifications. Root `CLAIMS.md`,
  `ENGINEERING.md`, `FIRST_TASK.md`, `PROJECT.md`, `ROADMAP.md`, and
  `repomix-output.xml` were pre-existing untracked evidence. They were
  preserved. `repomix-output.xml` remains ignored and unstaged.
- `PROJECT.md`, `ROADMAP.md`, and `ENGINEERING.md` are the current root-level
  charter, milestone boundary, and engineering contract. This active record
  and `docs/CLAIMS.md` are the authoritative execution/evidence records.
  Root `CLAIMS.md` is retained as an historical audit snapshot and points to
  the canonical ledger; historical CODEX/SOUL/memory/pitch materials are not
  current instructions or capability evidence.

### Verified findings and repairs

1. The unprivileged installer failed with `WinError 10013` while opening a
   package-index socket. With approved network access, resolution/download
   completed but the verbose/long-running command runner detached during
   installation. The task-owned installer completed; no disk exhaustion,
   permission failure, or package incompatibility was observed. A lock now
   captures reviewed direct runtime dependencies. Unused `aiohttp` and `pulp`
   were removed after source-import inspection.
2. Missing SKU previously meant zero stock; duplicate normalized SKU records
   were silently collapsed; an unpriced part could imply zero cost. Inventory
   now rejects ambiguous duplicates (there is no location contract), and parts
   checks distinguish known zero from unknown stock and retain `null` cost.
3. Unknown BOM and known shortages now coexist, with overall readiness
   `unknown` and the known shortage still visible. Mongo helper results retain
   query/provenance and convert malformed scheduled dates to unavailable
   provenance instead of discarding the source error.
4. Assessment, source, readiness, project-input, and action states are now
   separate. Missing/failed required parts readiness is `failed`; unsupported
   plan steps or optional failures are `partial`. Partial results are
   review-required, not approval-ready. Disabled approval records no order,
   reminder, or other side effect.
5. Scheduler output is documented and displayed as a sequential baseline, not
   routing optimization. Synthetic fixture selection is no longer described as
   a live-source fallback. Docker and CI install `requirements.lock` and use
   non-mutating lint, type, test, and compilation gates.

### Regression-first execution

- `tests/test_m01_assessment_semantics.py` was added before the repair. Its
  first execution failed on the original stock-certainty, duplicate, unit-cost,
  helper-provenance, project-substitution, assessment-state, required-failure,
  and unsupported-step defects. The final twelve tests also cover malformed
  helper data and no-side-effect execution.
- The existing parts-availability regression now requires explicit
  `stock_status`.

### Final local verification

- `python -m pytest tests -q --basetemp .pytest-work` — **33 passed**.
- `ruff check .` — **All checks passed**.
- `mypy core tests --config-file mypy.ini` — **Success: no issues found in 28
  source files**.
- `python -m compileall -q api core ui utils views app.py cli.py` — **exit 0**.
- Fresh `%TEMP%\\hvac-ops-agent-m01-lock-venv` on Python 3.11.15 installed the
  lock; `pip check` reported **No broken requirements found** and FastAPI,
  Pydantic, and Streamlit imports passed. The idempotent locked-install
  recheck returned `locked_install_recheck_exit=0 pip_check_exit=0`.
- Isolated FastAPI smoke bound only to `127.0.0.1:8765`: `GET /api` returned
  `{"service":"HVAC OpsForge API","status":"online"}`. Isolated Streamlit
  smoke bound only to `127.0.0.1:8766`: `GET /_stcore/health` returned `"ok"`.
  Both task-owned processes were stopped; no listener remained.

### Known limits and next boundary

No live Mongo, customer data, supplier, truck-stock, reservation, equipment
BOM, purchasing, messaging, QuickBooks synchronization, routing calculation,
or hosted deployment was exercised. The Windows/Python-3.11 lock is locally
verified; CI has not yet run remotely at this uncommitted state. M1 is not
started. If authorized, the bounded M1 task is a job-specific parts-readiness
slice: stable equipment/BOM and job relationships, location/reservation
semantics, and then a technician departure checklist using the same read-only
source contract.
