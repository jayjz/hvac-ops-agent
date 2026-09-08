# HVAC OpsForge — Evidence-Gated Roadmap

Status: proposed. Do not interpret target dates or milestones as completed work. The active milestone is M0; later milestones are proposals, not blanket authorization.

## M0 — Recover a trustworthy baseline
Goal: establish what actually runs, repair the broken contracts, and remove misleading success paths.

Acceptance:
- Baseline dependency installation, imports, pytest collection, lint, type checks, and entrypoints are recorded with exact outputs.
- A single canonical specialist implementation is selected after inspecting both the legacy module and split package. Any code removed or archived is justified by tests and import references.
- Pydantic model definitions, fixtures, Mongo adapters, and specialist payloads agree. Missing/invalid data produces explicit errors, not fabricated records.
- Synthetic mode runs a real deterministic pipeline, rather than returning a static success-shaped response.
- A working full-path test invokes the actual orchestrator and representative domain services. Mock only external boundaries; do not construct the expected final result in place of running the system.
- No false execution, synchronization, efficiency, or ROI claims remain in the active UI and reports.
- CI runs non-mutating checks on main and the working branch; verification outcomes are recorded. Do not assert a clean build or test count before execution.
- One canonical documented startup path works, or its remaining blockers are identified precisely.

## M1 — Parts-readiness vertical slice
Goal: deliver one useful, deterministic HVAC workflow.

Acceptance:
- Typed jobs, equipment, part requirements, inventory, reservations, and technician assignments use stable IDs and validated relationships.
- Required quantity, shortage, unknown stock, and readiness status are computed by tested rules.
- No job-type guess is silently treated as an exact equipment bill of materials.
- A seeded dataset includes ready, missing, partial, unknown, duplicate, and invalid cases.
- The dispatcher can select a job and inspect an explainable readiness report.
- A field checklist is exportable and traceable to the same input snapshot.
- Read-only demo works without MongoDB or an LLM; optional Mongo integration is explicitly selected and tested.
- The result is reproducible and any unavailable dependency is visibly reported.

## M2 — Reviewable operations workflow
Goal: make proposals and decisions durable without granting autonomous authority.

Acceptance:
- Define proposal, approval, rejection, and execution states, including actor, timestamp, payload, source revision, and reason.
- Approval is scoped to an exact action; stale or modified proposals require new approval.
- Support idempotent decisions and conflict detection in a local/demo persistence boundary.
- Demonstrate rejection, retry, duplicate submission, stale inventory, and process-restart behavior.
- External purchasing, email, SMS, and production writeback remain disabled unless separately authorized and tested.
- Add a minimal audit trail and explainable structured trace; do not expose hidden model reasoning.

## M3 — Operational evaluation and portfolio release
Goal: demonstrate value without inventing business outcomes.

Acceptance:
- Build a documented reference baseline and representative scenarios.
- Compare readiness accuracy, shortage detection, false-ready rate, and calculation/runtime cost against the reference; define each metric and denominator.
- Test failure handling, a clean installation, container startup if supported, and UI accessibility at mobile/desktop viewports.
- Create a reproducible demo script, screenshots, architecture diagram, limitation ledger, and source-backed case study.
- Verify the hosted demo independently. Publish only claims supported by evidence.
- Obtain at least a few qualitative workflow reviews from actual HVAC practitioners if possible; label them as feedback, not statistical validation.

## M4 — Conditional product exploration
Only after M3: investigate a real customer pilot, one read-only integration, measured operational outcomes, and whether a commercial product is justified. Choose integration and deployment architecture from actual customer needs. Multi-tenancy, real purchasing, and a full routing optimizer require separate security, operational, and business decisions.

## Decision gates
After M0: continue if a coherent execution path can be recovered without disproportionate rewrite.
After M1: continue if the workflow produces useful, verifiable decisions.
After M3: promote to second flagship if the demo and evidence meet the portfolio criteria; otherwise keep it as an honest prototype.
Do not advance by merely changing a phase label.
