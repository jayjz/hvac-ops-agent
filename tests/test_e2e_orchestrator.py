"""Full-path regression coverage for the M0 read-only assessment."""

from __future__ import annotations

import pytest

from core.models.parts_schemas import OperationsSnapshot, SourceProvenance
from core.orchestrator import run_pm_job


class FixtureSource:
    """The only fake in this full-path test is the external data boundary."""

    def load_snapshot(self, mode: str) -> OperationsSnapshot:
        assert mode == "synthetic"
        return OperationsSnapshot.model_validate(
            {
                "inventory": [
                    {
                        "sku": "FILTER-01",
                        "name": "Air filter",
                        "quantity": 2,
                        "reorder_point": 4,
                        "unit_cost": 10,
                        "category": "filters",
                    }
                ],
                "jobs": [
                    {
                        "job_id": "JOB-01",
                        "job_type": "maintenance",
                        "customer_name": "Example customer",
                        "scheduled_date": "2026-09-08T09:00:00Z",
                        "status": "scheduled",
                        "estimated_hours": 2,
                        "required_parts": [{"sku": "FILTER-01", "quantity": 3}],
                    }
                ],
                "invoices": [
                    {
                        "invoice_id": "INV-01",
                        "customer_name": "Example customer",
                        "amount": 1250,
                        "days_overdue": 31,
                        "status": "overdue",
                    }
                ],
                "provenance": SourceProvenance(
                    mode="synthetic", status="synthetic", source="test fixture"
                ),
            }
        )


@pytest.mark.asyncio
async def test_orchestrator_runs_real_specialists_and_preserves_provenance() -> None:
    result = await run_pm_job(
        job_id="e2e-readiness",
        goals=["Assess the selected fixture"],
        source_mode="synthetic",
        source_provider=FixtureSource(),  # type: ignore[arg-type]
    )

    assert result["source_provenance"]["status"] == "synthetic"
    assert result["recommended_orders"] == [
        {
            "sku": "FILTER-01",
            "part_name": "Air filter",
            "quantity": 2,
            "estimated_cost": 20.0,
            "urgency": "medium",
            "reason": "quantity_below_reorder_point",
        }
    ]
    assert result["readiness_status"] == "blocked"
    assert result["checks"][0]["shortage_quantity"] == 1
    assert result["overdue_invoices"] == [
        {
            "invoice_id": "INV-01",
            "customer_name": "Example customer",
            "amount": 1250.0,
            "days_overdue": 31,
            "status": "overdue",
        }
    ]
    assert result["dispatch_baseline"]["roi_summary"]["status"] == "not_measured"


@pytest.mark.asyncio
async def test_live_source_failure_is_visible_and_never_replaced_by_fixture() -> None:
    class UnavailableSource:
        def load_snapshot(self, mode: str) -> OperationsSnapshot:
            return OperationsSnapshot(
                provenance=SourceProvenance(
                    mode="live", status="unavailable", source="mongodb://hvac_ops", error="offline"
                )
            )

    result = await run_pm_job(
        job_id="e2e-unavailable",
        goals=[],
        source_mode="live",
        source_provider=UnavailableSource(),  # type: ignore[arg-type]
    )

    assert result["source_provenance"]["status"] == "unavailable"
    assert result["readiness_status"] == "unknown"
    assert result["inventory"] == []
