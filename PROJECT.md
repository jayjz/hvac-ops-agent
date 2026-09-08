# HVAC OpsForge — Product Charter

Status: proposed recovery charter, September 8, 2026. This document describes the intended product, not verified current capability.

## Positioning
HVAC OpsForge is a human-reviewed operations workbench for small HVAC service teams. It turns known jobs, parts requirements, inventory, and technician constraints into an explainable pre-departure readiness plan.

The first useful question is: “Can this technician leave for this job with the right equipment and parts, and what is missing?” The first useful output is a trustworthy checklist and exception queue, not a collection of autonomous agents.

The project is a candidate second flagship for jaysystems.dev, complementing the user's agent-systems work with an applied operations system. Its value must be demonstrated through functioning software and domain-grounded evidence rather than claimed business outcomes.

## Primary user and workflow
Target an owner/dispatcher and a technician in a small service company. Start with one bounded daily dispatch workflow:
1. Load a labeled demonstration dataset or explicitly selected live source.
2. Select a job and review required equipment/parts, quantities, available stock, missing information, and assignment.
3. Generate a readiness assessment and proposed next actions.
4. Have an operator review the proposed plan.
5. Export a clear field checklist and record an approval decision in the demo.
6. Compare the computed result with a baseline using reproducible fixtures.

The product must distinguish stock on hand from stock available to this job, reserved stock, supplier availability, and verified truck inventory. These are not interchangeable.

## Scope
In scope for the first portfolio release: canonical data contracts, deterministic readiness calculations, explicit source provenance, one tested execution path, read-only demo, useful error states, field checklist, minimal decision audit, reproducible evaluation, and accessible responsive UI.

Out of scope until justified: autonomous purchasing, customer contact, production financial writeback, live supplier price claims, broad multi-tenant SaaS, arbitrary dynamic agent plugins, predictive maintenance claims, and a full vehicle-routing platform.

Keep the existing PM/CPM, AR, report export, and scheduling code as recoverable modules. Do not promise that every historical module will become part of the first vertical slice. AR may remain a separately labeled read-only prototype.

## Architecture direction
Input adapter → validated domain models → deterministic readiness service → optional LLM explanation/planning → validated proposal → approval boundary → read-only report/export.

The LLM is optional. The same deterministic baseline must work without an API key. The registry is an implementation detail, not a product moat. Prefer one reliable orchestration path over multiple competing entrypoints.

## Evidence and claims
Maintain `docs/CLAIMS.md`. The old 30–50% downtime, 25% inventory, 0.88 efficiency, 0.45 reduction, and dollar savings claims are unverified project assertions, not product results. Remove or label them as illustrative wherever they appear. A simulator may display hypothetical outcomes only with visible assumptions and clear separation from measured results.

## Success criteria
A reviewer can reproduce the demo from a clean checkout, inspect the exact inputs and calculations, see a missing-parts exception, verify that a failed live source does not masquerade as success, and understand which actions require human approval. Portfolio promotion requires this evidence, not a particular number of agents or a premium-looking dashboard.
