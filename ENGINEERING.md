# HVAC OpsForge — Engineering and Verification Contract

## Source of truth
The live repository and tests are the implementation evidence. `PROJECT.md` defines product intent; `ROADMAP.md` defines milestone boundaries; `ENGINEERING.md` defines this contract; `docs/plans/active.md` records current execution; and `docs/CLAIMS.md` is the authoritative claim ledger. Historical logs and architecture JSON are useful evidence, not proof of current operation.

## Architecture and contracts
Keep domain logic independent of Streamlit, FastAPI, MongoDB, and LLM clients. Use typed boundary models and explicit serialization. Choose a single canonical implementation for each specialist. Registry registration must validate supported capabilities and constructor contracts. An LLM plan is validated against a known allowlist and actual data dependencies; it cannot invent executable tool names or silently add default work.

Separate data-source status from business results. A successful query returning zero records is different from a failed query. A missing source is not evidence of no risk. Never set `mongo_synced=True` merely because a read was attempted. Use explicit result status, source, timestamps, and errors.

## Domain correctness
Readiness is computed from the exact part/equipment requirements and available quantities. Do not use a low-stock-only query to infer total stock or supplier availability. Use explicit units and stable IDs. Model quantities and monetary values with appropriate exact numeric types at boundaries. Unknown BOM, incomplete inventory, incompatible equipment, and unavailable supplier data remain unknown or blocked.

A routing calculation must identify its objective and constraints. Straight-line distances are estimates, not road travel times. A depot-distance sort is not a validated multi-stop optimizer. Do not report a measured improvement without an actual baseline comparison.

## AI and execution
Keep deterministic calculations outside the model. Validate structured model output, reject unsupported actions, and preserve a bounded error path. Model failure must not silently turn live data into synthetic facts. Store useful execution events and external evidence, not fabricated “thought traces.” Never reveal secrets or customer PII in prompts or telemetry.

All external side effects require explicit scoped approval and an idempotent execution boundary. Tests must not send messages, purchase parts, or modify production data.

## Verification
Start with a clean environment and record the baseline. Prefer Python 3.11 as the initial target because the existing Dockerfile uses it; confirm dependencies before locking a version. Reconcile duplicated/unbounded requirements and select a reproducible dependency strategy.

Expected gates, once tooling is configured:
- `python -m pytest tests/ -q`
- `ruff check .`
- `mypy core tests --config-file mypy.ini`
- `python -m compileall -q api core ui utils views app.py cli.py`
- Clean install and explicit API/UI smoke checks.
- Isolated Mongo integration tests using a dedicated disposable database.
- Docker Compose configuration/startup checks and full-path tests where applicable.

Do not run unsafe auto-fixes in CI. Do not weaken mypy, skip tests, or change assertions merely to pass. Missing tooling is a blocker to be documented or repaired, not a passing check. Test real orchestration with fake external boundaries. Every regression should have a test that fails for the original defect and passes after the fix.

## Work preservation
Inspect local status and current branch. Preserve unrelated changes. Do not reset, clean, stash, or delete untracked files. Prefer focused patches and reviewable commits. A branch switch must not risk the current working tree. Do not push or merge without explicit authorization. Keep `docs/plans/active.md` and `docs/CLAIMS.md` accurate.

## Security and UX
Use least privilege, bounded inputs, safe file handling, no arbitrary user-provided filesystem traversal, and isolated test data. Protect business records with authorization before any real deployment. Avoid exposing Mongo/Redis publicly by default. Use semantic accessible UI, keyboard focus, clear status labels, and responsive layouts. Visual polish must follow correctness.
