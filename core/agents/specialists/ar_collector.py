"""Read-only AR queue calculation; it neither sends nor records a reminder."""

from __future__ import annotations

from typing import Any

from core.agents.base import AgentContext, AgentResult
from core.models.parts_schemas import OperationsSnapshot

from ..base import BaseAgent
from . import register_specialist


@register_specialist("ar_collector")
class ARCollectorAgent(BaseAgent):
    def __init__(self, name: str = "ar_collector", **kwargs: Any) -> None:
        super().__init__(name=name, **kwargs)

    async def execute(self, context: AgentContext, payload: dict[str, Any]) -> AgentResult:
        snapshot = OperationsSnapshot.model_validate(payload["operations_snapshot"])
        overdue = [
            invoice.model_dump()
            for invoice in snapshot.invoices
            if invoice.days_overdue > 0 and invoice.status != "paid"
        ]
        total = round(sum(invoice["amount"] for invoice in overdue), 2)
        return AgentResult(
            agent=self.name,
            success=True,
            data={
                "overdue_invoices": overdue,
                "total_overdue_amount": total,
                "invoices_count": len(overdue),
                "action_status": "read_only_proposals",
                "source_provenance": snapshot.provenance.model_dump(mode="json"),
            },
        )
