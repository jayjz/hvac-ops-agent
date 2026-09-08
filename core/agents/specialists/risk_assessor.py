"""Deterministic, evidence-labelled risk assessment."""

from typing import Any

from core.agents.base import AgentContext, AgentResult
from core.models.parts_schemas import OperationsSnapshot

from ..base import BaseAgent
from . import register_specialist


@register_specialist("risk_assessor")
class RiskAssessorAgent(BaseAgent):
    def __init__(self, name: str = "risk_assessor", **kwargs: Any) -> None:
        super().__init__(name=name, **kwargs)

    async def execute(self, context: AgentContext, payload: dict[str, Any]) -> AgentResult:
        snapshot = OperationsSnapshot.model_validate(payload["operations_snapshot"])
        risks: list[dict[str, Any]] = []
        if snapshot.provenance.status == "unavailable":
            risks.append(
                {
                    "risk": "Operations source unavailable",
                    "probability": 1.0,
                    "impact": 1.0,
                    "category": "Data quality",
                    "mitigation": "Restore the selected source before making dispatch decisions.",
                }
            )
        unknown_bom_jobs = [job.job_id for job in snapshot.jobs if not job.required_parts]
        if unknown_bom_jobs:
            risks.append(
                {
                    "risk": "Part requirements are unknown for scheduled jobs",
                    "probability": 1.0,
                    "impact": 0.8,
                    "category": "Data quality",
                    "affected_jobs": unknown_bom_jobs,
                    "mitigation": "Record the job-specific bill of materials before dispatch.",
                }
            )
        return AgentResult(agent=self.name, success=True, data={"risk_register": risks})
