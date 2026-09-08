import pytest

from core.agents import AgentContext
from core.agents.specialists.parts_availability_checker import PartsAvailabilityCheckerAgent
from core.models.parts_schemas import OperationsSnapshot, SourceProvenance


def snapshot(required_parts: list[dict], inventory: list[dict]) -> OperationsSnapshot:
    return OperationsSnapshot.model_validate(
        {
            "inventory": inventory,
            "jobs": [
                {
                    "job_id": "JOB-01",
                    "job_type": "maintenance",
                    "customer_name": "Example",
                    "scheduled_date": "2026-09-08T09:00:00Z",
                    "status": "scheduled",
                    "estimated_hours": 2,
                    "required_parts": required_parts,
                }
            ],
            "provenance": SourceProvenance(mode="synthetic", status="synthetic", source="test"),
        }
    )


@pytest.mark.asyncio
async def test_parts_checker_calculates_shortage_from_requirement_and_on_hand_stock() -> None:
    data = snapshot(
        [{"sku": "FILTER-01", "quantity": 3}],
        [{"sku": "FILTER-01", "name": "Filter", "quantity": 2, "reorder_point": 4, "unit_cost": 10, "category": "filters"}],
    )
    result = await PartsAvailabilityCheckerAgent().execute(
        AgentContext(job_id="parts-test"), {"operations_snapshot": data.model_dump(mode="json")}
    )

    assert result.data["readiness_status"] == "blocked"
    assert result.data["checks"] == [{"sku": "FILTER-01", "required_quantity": 3, "on_hand_quantity": 2, "shortage_quantity": 1, "jobs": ["JOB-01"], "stock_status": "known", "status": "shortage"}]
    assert result.data["recommendations"][0]["quantity"] == 1


@pytest.mark.asyncio
async def test_parts_checker_marks_missing_bom_unknown_instead_of_ready() -> None:
    data = snapshot([], [])
    result = await PartsAvailabilityCheckerAgent().execute(
        AgentContext(job_id="unknown-bom"), {"operations_snapshot": data.model_dump(mode="json")}
    )

    assert result.data["readiness_status"] == "unknown"
    assert result.data["jobs_with_unknown_bom"] == ["JOB-01"]
