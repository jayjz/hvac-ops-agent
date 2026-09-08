"""Canonical, read-only orchestration path for the M0 recovery baseline."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Literal, MutableMapping

from core.agents import AgentContext, LeadArchitect
from core.agents.specialists import SPECIALISTS
from core.dispatch_baseline import assemble_dispatch_baseline
from core.tools.mongodb_tools import MongoDBTools, mongodb_tools

logger = logging.getLogger("hvac_opsforge.orchestrator")


async def run_pm_job(
    *,
    job_id: str,
    goals: list[str],
    project_path: str | None = None,
    jobs: MutableMapping[str, Any] | None = None,
    config_path: str | Path = "config.yaml",
    require_approval: bool = True,
    source_mode: Literal["synthetic", "live"] = "synthetic",
    source_provider: MongoDBTools | None = None,
) -> dict[str, Any]:
    """Run the deterministic, non-mutating assessment pipeline.

    Source selection is explicit. A source failure is returned as unavailable
    provenance and is never replaced with synthetic facts in live mode.
    """
    _set_job(jobs, job_id, status="RUNNING", progress=0.02, details="Assessment started.")
    context = AgentContext(job_id=job_id, project_path=project_path, goals=goals)
    provider = source_provider or mongodb_tools
    snapshot = provider.load_snapshot(source_mode)
    snapshot_data = snapshot.model_dump(mode="json")
    common: dict[str, Any] = {
        "config_path": config_path,
        "memory": {},
        "tools": {"operations_source": provider},
    }

    try:
        architect_result = await LeadArchitect(**common).run(context)
        if not architect_result.success:
            raise RuntimeError("; ".join(architect_result.errors))
        project_data = architect_result.data["project_data"]
        execution_plan = architect_result.data.get("execution_plan", [])
        agent_sequence, plan_errors = _resolve_agent_sequence(execution_plan)
        results: dict[str, dict[str, Any]] = {}
        specialist_errors = list(plan_errors)
        payload: dict[str, Any] = {
            "project_data": project_data,
            "execution_plan": execution_plan,
            "operations_snapshot": snapshot_data,
        }

        for index, agent_name in enumerate(agent_sequence, start=1):
            agent_cls = SPECIALISTS[agent_name]
            agent_result = await agent_cls(name=agent_name, **common).run(context, payload)
            if not agent_result.success:
                specialist_errors.append({"agent": agent_name, "errors": agent_result.errors})
                continue
            data = agent_result.data or {}
            results[agent_name] = data
            payload.update(data)
            _set_job(
                jobs,
                job_id,
                progress=0.10 + (0.75 * index / max(len(agent_sequence), 1)),
                details=f"Completed {agent_name}.",
            )

        inventory_data = results.get("inventory_forecaster", {})
        risk_data = results.get("risk_assessor", {})
        schedule_data = results.get("scheduler_optimizer", {})
        ar_data = results.get("ar_collector", {})
        parts_data = results.get("parts_availability_checker", {})
        baseline = assemble_dispatch_baseline(
            goals=goals,
            project_data=project_data,
            execution_plan=execution_plan,
            inventory_data=inventory_data,
            risk_data=risk_data,
            schedule_data=schedule_data,
            ar_data=ar_data,
            data_source=snapshot.provenance.model_dump(mode="json"),
        )
        result: dict[str, Any] = {
            "execution_plan": execution_plan,
            "specialist_errors": specialist_errors,
            "source_provenance": snapshot.provenance.model_dump(mode="json"),
            "requires_approval": require_approval,
            "proposed_actions": {
                "inventory_orders": inventory_data.get("recommended_orders", []),
                "ar_reminders": ar_data.get("overdue_invoices", []),
                "parts_checks": parts_data,
            },
            "dispatch_baseline": baseline,
            "dispatch_baseline_markdown": baseline["reports"]["markdown"],
            "dispatch_baseline_json": baseline["reports"]["json"],
            **payload,
        }
        if require_approval:
            _set_job(jobs, job_id, status="AWAITING_APPROVAL", progress=1.0, details="Read-only proposals await review.", result=result)
        else:
            result["execution_results"] = _record_unexecuted_actions(result)
            _set_job(jobs, job_id, status="COMPLETED", progress=1.0, details="Assessment completed; no side effects were executed.", result=result)
        return result
    except Exception as exc:
        logger.exception("Assessment failed for %s", job_id)
        _set_job(jobs, job_id, status="FAILED", progress=1.0, details=f"Assessment failed: {exc}")
        raise


def _resolve_agent_sequence(execution_plan: Any) -> tuple[list[str], list[dict[str, Any]]]:
    """Accept only specialists named by the plan; unknown steps are errors."""
    aliases = {"requirements": "inventory_forecaster", "inventory": "inventory_forecaster", "risk": "risk_assessor", "scheduler": "scheduler_optimizer", "schedule": "scheduler_optimizer", "ar": "ar_collector", "report": "ar_collector", "parts": "parts_availability_checker"}
    steps = execution_plan if isinstance(execution_plan, list) else []
    sequence: list[str] = []
    errors: list[dict[str, Any]] = []
    for step in steps:
        raw = step.get("specialist") if isinstance(step, dict) else step
        name = aliases.get(str(raw), str(raw))
        if name not in SPECIALISTS:
            errors.append({"agent": str(raw), "errors": ["Unsupported specialist in execution plan."]})
        elif name not in sequence:
            sequence.append(name)
    return sequence, errors


def _record_unexecuted_actions(result: dict[str, Any]) -> dict[str, Any]:
    """Make the no-side-effect boundary visible even after operator review."""
    proposed = result["proposed_actions"]
    return {
        "status": "not_executed_no_side_effect_adapter",
        "inventory_orders": len(proposed["inventory_orders"]),
        "ar_reminders": len(proposed["ar_reminders"]),
        "message": "No orders were placed and no reminders were sent.",
    }


def _set_job(
    jobs: MutableMapping[str, Any] | None,
    job_id: str,
    *,
    status: str | None = None,
    progress: float | None = None,
    details: str | None = None,
    result: dict[str, Any] | None = None,
) -> None:
    """Update the supplied local job store; M0 intentionally does no DB write."""
    if jobs is None or job_id not in jobs:
        return
    job = jobs[job_id]
    for key, value in (("status", status), ("progress", progress), ("details", details), ("result", result)):
        if value is not None and hasattr(job, key):
            setattr(job, key, value)
