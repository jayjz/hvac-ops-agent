"""M0.1 failure-safe inventory and assessment regressions."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import pytest
from pydantic import ValidationError

import core.orchestrator as orchestrator
from core.agents import AgentContext, AgentResult, BaseAgent
from core.agents.lead_architect import LeadArchitect
from core.agents.specialists import SPECIALISTS
from core.agents.specialists.parts_availability_checker import PartsAvailabilityCheckerAgent
from core.models.parts_schemas import OperationsSnapshot, SourceProvenance
from core.tools.mongodb_tools import MongoDBTools


def build_snapshot(*, inventory: list[dict[str, Any]], jobs: list[dict[str, Any]]) -> OperationsSnapshot:
    return OperationsSnapshot.model_validate(
        {
            "inventory": inventory,
            "jobs": jobs,
            "provenance": SourceProvenance(mode="synthetic", status="synthetic", source="test"),
        }
    )


def job(job_id: str, parts: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "job_id": job_id,
        "job_type": "maintenance",
        "customer_name": "Example",
        "scheduled_date": "2026-09-08T09:00:00Z",
        "status": "scheduled",
        "estimated_hours": 2,
        "required_parts": parts,
    }


@pytest.mark.asyncio
async def test_zero_stock_and_absent_stock_remain_distinct() -> None:
    snapshot = build_snapshot(
        inventory=[
            {"sku": "ZERO", "name": "Known zero", "quantity": 0, "reorder_point": 1, "unit_cost": 5, "category": "parts"}
        ],
        jobs=[job("ZERO-JOB", [{"sku": "ZERO", "quantity": 1}]), job("UNKNOWN-JOB", [{"sku": "ABSENT", "quantity": 1}])],
    )

    result = await PartsAvailabilityCheckerAgent().execute(
        AgentContext(job_id="stock-semantics"), {"operations_snapshot": snapshot.model_dump(mode="json")}
    )

    checks = {check["sku"]: check for check in result.data["checks"]}
    assert checks["ZERO"]["stock_status"] == "known"
    assert checks["ZERO"]["on_hand_quantity"] == 0
    assert checks["ZERO"]["status"] == "shortage"
    assert checks["ABSENT"]["stock_status"] == "unknown"
    assert checks["ABSENT"]["on_hand_quantity"] is None
    assert checks["ABSENT"]["status"] == "unknown_inventory"
    assert result.data["readiness_status"] == "unknown"


def test_duplicate_skus_are_rejected_as_ambiguous_inventory() -> None:
    with pytest.raises(ValidationError, match="duplicate inventory SKU"):
        build_snapshot(
            inventory=[
                {"sku": "DUP", "name": "One", "quantity": 1, "reorder_point": 1, "unit_cost": 1, "category": "parts"},
                {"sku": "dup", "name": "Two", "quantity": 2, "reorder_point": 1, "unit_cost": 1, "category": "parts"},
            ],
            jobs=[],
        )


@pytest.mark.asyncio
async def test_unknown_unit_cost_stays_unknown_in_recommendation() -> None:
    snapshot = build_snapshot(
        inventory=[
            {"sku": "NO-PRICE", "name": "Unpriced", "quantity": 0, "reorder_point": 1, "unit_cost": None, "category": "parts"}
        ],
        jobs=[job("PRICE-JOB", [{"sku": "NO-PRICE", "quantity": 2}])],
    )

    result = await PartsAvailabilityCheckerAgent().execute(
        AgentContext(job_id="cost-semantics"), {"operations_snapshot": snapshot.model_dump(mode="json")}
    )

    assert result.data["recommendations"] == [
        {
            "sku": "NO-PRICE",
            "quantity": 2,
            "reason": "job_requirements_exceed_stock_on_hand",
            "priority": "high",
            "estimated_cost": None,
        }
    ]


@pytest.mark.asyncio
async def test_unknown_bom_and_known_shortage_are_reported_together() -> None:
    snapshot = build_snapshot(
        inventory=[
            {"sku": "SHORT", "name": "Short", "quantity": 0, "reorder_point": 1, "unit_cost": 4, "category": "parts"}
        ],
        jobs=[job("SHORT-JOB", [{"sku": "SHORT", "quantity": 2}]), job("UNKNOWN-BOM", [])],
    )

    result = await PartsAvailabilityCheckerAgent().execute(
        AgentContext(job_id="mixed-readiness"), {"operations_snapshot": snapshot.model_dump(mode="json")}
    )

    assert result.data["readiness_status"] == "unknown"
    assert result.data["jobs_with_unknown_bom"] == ["UNKNOWN-BOM"]
    assert result.data["checks"][0]["status"] == "shortage"
    assert result.data["recommendations"][0]["quantity"] == 2


def test_transitional_mongo_helper_preserves_provenance_and_honors_days(monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime.now(timezone.utc)
    snapshot = OperationsSnapshot.model_validate(
        {
            "jobs": [
                {**job("NEAR", []), "scheduled_date": (now + timedelta(days=2)).isoformat()},
                {**job("FAR", []), "scheduled_date": (now + timedelta(days=30)).isoformat()},
            ],
            "provenance": SourceProvenance(mode="live", status="unavailable", source="mongodb", error="offline"),
        }
    )
    adapter = MongoDBTools()
    monkeypatch.setattr(adapter, "load_snapshot", lambda mode: snapshot)

    result = adapter.get_upcoming_jobs(days=7)

    assert result.provenance.status == "unavailable"
    assert [item.job_id for item in result.records] == ["NEAR"]
    with pytest.raises(ValueError):
        adapter.get_upcoming_jobs(days=-1)


def test_transitional_mongo_helper_surfaces_invalid_schedule_data(monkeypatch: pytest.MonkeyPatch) -> None:
    snapshot = build_snapshot(inventory=[], jobs=[{**job("BAD-DATE", []), "scheduled_date": "not-a-date"}])
    adapter = MongoDBTools()
    monkeypatch.setattr(adapter, "load_snapshot", lambda mode: snapshot)

    result = adapter.get_upcoming_jobs(days=7)

    assert result.records == []
    assert result.provenance.status == "unavailable"
    assert result.provenance.error is not None
    assert "Invalid scheduled_date" in result.provenance.error


def test_transitional_mongo_low_inventory_and_overdue_helpers_honor_queries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snapshot = OperationsSnapshot.model_validate(
        {
            "inventory": [
                {"sku": "LOW", "name": "Low", "quantity": 1, "reorder_point": 1, "unit_cost": 1, "category": "parts"},
                {"sku": "HIGH", "name": "High", "quantity": 3, "reorder_point": 1, "unit_cost": 1, "category": "parts"},
            ],
            "invoices": [
                {"invoice_id": "OVERDUE", "customer_name": "Example", "amount": 10, "days_overdue": 35, "status": "overdue"},
                {"invoice_id": "RECENT", "customer_name": "Example", "amount": 10, "days_overdue": 5, "status": "overdue"},
                {"invoice_id": "PAID", "customer_name": "Example", "amount": 10, "days_overdue": 50, "status": "paid"},
            ],
            "provenance": SourceProvenance(mode="live", status="available", source="mongodb"),
        }
    )
    adapter = MongoDBTools()
    monkeypatch.setattr(adapter, "load_snapshot", lambda mode: snapshot)

    low_inventory = adapter.get_low_inventory(threshold_multiplier=1.5)
    overdue = adapter.get_overdue_invoices(days=30)

    assert [item.sku for item in low_inventory.records] == ["LOW"]
    assert low_inventory.query == {"threshold_multiplier": 1.5}
    assert [item.invoice_id for item in overdue.records] == ["OVERDUE"]
    assert overdue.query == {"minimum_days_overdue": 30}


def test_invalid_project_path_is_not_silently_replaced_by_synthetic_fixture() -> None:
    data = LeadArchitect()._ingest_project("missing-project-path")

    assert data["project_input_status"] == "unavailable"
    assert data["source"] == "missing-project-path"
    assert data["synthetic"] is False


class FixtureSource:
    def load_snapshot(self, mode: str) -> OperationsSnapshot:
        return build_snapshot(
            inventory=[
                {"sku": "FILTER", "name": "Filter", "quantity": 3, "reorder_point": 1, "unit_cost": Decimal("2.00"), "category": "parts"}
            ],
            jobs=[job("READY", [{"sku": "FILTER", "quantity": 1}])],
        )


@pytest.mark.asyncio
async def test_complete_assessment_and_disabled_approval_never_execute_actions() -> None:
    result = await orchestrator.run_pm_job(
        job_id="complete", goals=[], source_provider=FixtureSource(), require_approval=False
    )

    assert result["assessment_status"] == "complete"
    assert result["readiness_status"] == "ready"
    assert result["action_status"] == "not_executed_no_side_effect_adapter"
    assert result["execution_results"]["message"] == "No orders were placed and no reminders were sent."


@pytest.mark.asyncio
async def test_invalid_project_input_makes_assessment_partial_with_explicit_provenance() -> None:
    result = await orchestrator.run_pm_job(
        job_id="invalid-project", goals=[], project_path="missing-project-path", source_provider=FixtureSource()
    )

    assert result["project_input_status"] == "unavailable"
    assert result["assessment_status"] == "partial"
    assert result["readiness_status"] == "ready"
    assert result["action_status"] == "review_required_incomplete_assessment"


@pytest.mark.asyncio
async def test_required_readiness_failure_marks_assessment_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    class FailingReadinessAgent(BaseAgent):
        def __init__(self, name: str = "parts_availability_checker", **kwargs: Any) -> None:
            super().__init__(name=name, **kwargs)

        async def execute(self, context: AgentContext, payload: dict[str, Any]) -> AgentResult:
            return AgentResult(agent=self.name, success=False, errors=["readiness calculation failed"])

    monkeypatch.setitem(SPECIALISTS, "parts_availability_checker", FailingReadinessAgent)
    result = await orchestrator.run_pm_job(job_id="required-failure", goals=[], source_provider=FixtureSource())

    assert result["assessment_status"] == "failed"
    assert result["readiness_status"] == "unknown"
    assert result["action_status"] == "unavailable_due_to_failed_assessment"


@pytest.mark.asyncio
async def test_unsupported_plan_step_marks_assessment_partial(monkeypatch: pytest.MonkeyPatch) -> None:
    class PlanWithUnsupportedStep(LeadArchitect):
        async def run(self, context: AgentContext, payload: dict[str, Any] | None = None) -> AgentResult:
            return AgentResult(
                agent="lead_architect",
                success=True,
                data={
                    "project_data": self._synthetic_project_data(),
                    "execution_plan": [
                        {"specialist": "parts_availability_checker"},
                        {"specialist": "unsupported_step"},
                    ],
                },
            )

    monkeypatch.setattr(orchestrator, "LeadArchitect", PlanWithUnsupportedStep)
    result = await orchestrator.run_pm_job(job_id="unsupported", goals=[], source_provider=FixtureSource())

    assert result["assessment_status"] == "partial"
    assert result["readiness_status"] == "ready"
    assert result["specialist_errors"] == [
        {"agent": "unsupported_step", "errors": ["Unsupported specialist in execution plan."]}
    ]
