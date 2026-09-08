"""Deterministic inventory signal calculation for the canonical package."""

from typing import Any

from core.agents.base import AgentContext, AgentResult
from core.models.parts_schemas import OperationsSnapshot

from ..base import BaseAgent
from . import register_specialist


@register_specialist("inventory_forecaster")
class InventoryForecasterAgent(BaseAgent):
    def __init__(self, name: str = "inventory_forecaster", **kwargs: Any) -> None:
        super().__init__(name=name, **kwargs)

    async def execute(self, context: AgentContext, payload: dict[str, Any]) -> AgentResult:
        snapshot = OperationsSnapshot.model_validate(payload["operations_snapshot"])
        orders = []
        for item in snapshot.inventory:
            shortfall = max(item.reorder_point - item.quantity, 0)
            if shortfall:
                orders.append(
                    {
                        "sku": item.sku,
                        "part_name": item.name,
                        "quantity": shortfall,
                        "estimated_cost": (
                            round(shortfall * item.unit_cost, 2)
                            if item.unit_cost is not None
                            else None
                        ),
                        "urgency": "high" if item.quantity == 0 else "medium",
                        "reason": "quantity_below_reorder_point",
                    }
                )
        return AgentResult(
            agent=self.name,
            success=True,
            data={
                "recommended_orders": orders,
                "inventory": [item.model_dump() for item in snapshot.inventory],
                "source_provenance": snapshot.provenance.model_dump(mode="json"),
            },
        )
