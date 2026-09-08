from __future__ import annotations

import pytest

from core.agents import AgentContext
from core.agents.specialists.ar_collector import ARCollectorAgent
from core.models.parts_schemas import OperationsSnapshot, SourceProvenance


@pytest.mark.asyncio
async def test_ar_collector_returns_read_only_overdue_queue() -> None:
    snapshot = OperationsSnapshot.model_validate(
        {
            "invoices": [
                {"invoice_id": "PAID", "customer_name": "A", "amount": 10, "days_overdue": 4, "status": "paid"},
                {"invoice_id": "DUE", "customer_name": "B", "amount": 1250, "days_overdue": 41, "status": "overdue"},
            ],
            "provenance": SourceProvenance(mode="synthetic", status="synthetic", source="test"),
        }
    )
    result = await ARCollectorAgent().execute(
        AgentContext(job_id="ar-test"), {"operations_snapshot": snapshot.model_dump(mode="json")}
    )

    assert result.success
    assert result.data["total_overdue_amount"] == 1250.0
    assert result.data["action_status"] == "read_only_proposals"
    assert result.data["overdue_invoices"][0]["invoice_id"] == "DUE"
