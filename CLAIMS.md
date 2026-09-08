# HVAC OpsForge — Claims and Evidence Ledger

Status: historical root-level audit snapshot. Source references are from the
September 8, 2026 Repomix. These are source observations, not executed
verification. The authoritative current ledger is `docs/CLAIMS.md`.

## Current M0.1 status — September 8, 2026

`docs/CLAIMS.md` records the completed local M0.1 gates: 33 pytest cases,
Ruff, mypy, compilation, an isolated Python 3.11 locked install, and
local-only FastAPI/Streamlit smoke checks. It also records the remaining
limits: no live Mongo, supplier, truck-stock, reservation, BOM, routing,
external action, hosted deployment, or remote CI verification. This historical
snapshot is retained for audit and must not override that evidence.

## M0 execution update — September 8, 2026

The current detailed ledger is [`docs/CLAIMS.md`](docs/CLAIMS.md). Historical M0
verification ran `python -m pytest tests/ -q --basetemp .pytest-work` (21
passed), `ruff check .` (passed), `mypy core tests --config-file mypy.ini`
(passed), and compilation (exit 0). This verifies the deterministic fixture
path and unavailable-live-source behavior only. Clean installation and UI/API
startup remain unverified after an isolated pip install repeatedly terminated
during installation; no deployment or business claim follows from these gates.

| Claim | Current evidence | Status / required action |
|---|---|---|
| Production-ready multi-agent system | README identifies a Phase 1 demo; old CODEX.md claims production polish | Not verified. Use prototype language. |
| Dynamic specialist execution | Registry exists; resolver appends all default specialists regardless of plan; duplicate implementations exist | Partial implementation. Verify semantics and contracts. |
| End-to-end Mongo test | `tests/test_e2e_orchestrator.py` constructs result models rather than invoking the orchestrator | Does not establish end-to-end behavior. Replace with a real integration test. |
| Pure typed data boundaries | Mongo helpers return Pydantic models while legacy inventory code calls `.get()` | Inconsistent. Reproduce and repair. |
| Real parts availability | Checker reads low-stock items and uses heuristic scores; schema construction contains unsupported fields | Not verified. Compute quantity-based readiness from complete inventory. |
| 0.88 route efficiency / 45% downtime reduction | Scheduler contains hardcoded values | Illustrative constants, not measured outcomes. Remove from active claims. |
| 30–50% downtime reduction / 25% inventory optimization | Repeated historical VP and pitch assertions without project evaluation evidence | Unverified. Remove as product results. |
| Live Mongo is reliable | Read helpers silently return synthetic records after errors or empty queries | Not established. Separate unavailable, empty, and synthetic states. |
| Real AR follow-up approval | UI writes session-state decisions; execution helper logs “Would send” and reports sent | Demo only. Never claim messages were sent. |
| Production job persistence | In-memory API store; Mongo upsert errors are swallowed | Partial. Verify restart and failure behavior. |
| QuickBooks integration | CSV/XLSX field exports exist | Export prototype, not authenticated QuickBooks synchronization. |
| CI passing | Workflow is scoped to dev/ai-integration and runs unsafe auto-fixing lint | No current passing result established by source. Run and record. |
| Hosted demo reliable | README provides a conditional URL | Requires browser verification and an actual working demo. |

## Evidence policy
For each release claim record source file/commit, test or measurement method, exact result, date, limitations, and whether it is synthetic or live. Do not replace unknowns with assumed success. Keep historical claims available for audit but do not repeat them as facts.

## Portfolio release evidence
Record clean install, test results, real full-path scenario, negative scenario, source provenance, representative output, UI screenshots, deployment verification, and limitations. Link to immutable commit evidence where possible.
