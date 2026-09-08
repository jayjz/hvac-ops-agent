"""Quantity-based readiness calculation over a validated operations snapshot."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Literal

from core.agents.base import AgentContext, AgentResult
from core.models.parts_schemas import (
    OperationsSnapshot,
    PartsAvailabilityResult,
    ReorderRecommendation,
)

from ..base import BaseAgent
from . import register_specialist


@register_specialist("parts_availability_checker")
class PartsAvailabilityCheckerAgent(BaseAgent):
    def __init__(self, name: str = "parts_availability_checker", **kwargs: Any) -> None:
        super().__init__(name=name, **kwargs)

    async def execute(self, context: AgentContext, payload: dict[str, Any]) -> AgentResult:
        """Calculate readiness from explicit job requirements and stock on hand.

        Absence of a job-specific BOM is an unknown result, never a successful
        availability score. Inventory describes stock on hand only; it does not
        assert supplier availability, reservations, or truck stock.
        """
        snapshot = OperationsSnapshot.model_validate(payload["operations_snapshot"])
        if snapshot.provenance.status == "unavailable":
            result = PartsAvailabilityResult(
                readiness_status="unknown",
                provenance=snapshot.provenance,
            )
            return AgentResult(agent=self.name, success=True, data=result.model_dump(mode="json"))

        jobs_with_unknown_bom = [job.job_id for job in snapshot.jobs if not job.required_parts]
        required: dict[str, int] = defaultdict(int)
        required_jobs: dict[str, list[str]] = defaultdict(list)
        for job in snapshot.jobs:
            for part in job.required_parts:
                required[part.sku] += part.quantity
                required_jobs[part.sku].append(job.job_id)

        available = {item.sku: item for item in snapshot.inventory}
        checks: list[dict[str, Any]] = []
        recommendations: list[ReorderRecommendation] = []
        for sku, quantity_required in sorted(required.items()):
            item = available.get(sku)
            on_hand = item.quantity if item is not None else 0
            shortage = max(quantity_required - on_hand, 0)
            checks.append(
                {
                    "sku": sku,
                    "required_quantity": quantity_required,
                    "on_hand_quantity": on_hand,
                    "shortage_quantity": shortage,
                    "jobs": required_jobs[sku],
                    "status": "ready" if shortage == 0 else "shortage",
                }
            )
            if shortage:
                recommendations.append(
                    ReorderRecommendation(
                        sku=sku,
                        quantity=shortage,
                        reason="job_requirements_exceed_stock_on_hand",
                        priority="high",
                        estimated_cost=round(shortage * (item.unit_cost if item else 0), 2),
                    )
                )

        readiness_status: Literal["ready", "blocked", "unknown"] = (
            "unknown"
            if jobs_with_unknown_bom
            else "blocked"
            if recommendations
            else "ready"
        )
        result = PartsAvailabilityResult(
            readiness_status=readiness_status,
            checks=checks,
            recommendations=recommendations,
            provenance=snapshot.provenance,
        )
        data = result.model_dump(mode="json")
        data["jobs_with_unknown_bom"] = jobs_with_unknown_bom
        return AgentResult(agent=self.name, success=True, data=data)
