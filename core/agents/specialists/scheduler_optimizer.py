"""Deterministic task sequencing; it is not route or schedule optimization."""

from __future__ import annotations

from typing import Any

from core.agents.base import AgentContext, AgentResult

from ..base import BaseAgent
from . import register_specialist


@register_specialist("scheduler_optimizer")
class SchedulerOptimizerAgent(BaseAgent):
    def __init__(self, name: str = "scheduler_optimizer", **kwargs: Any) -> None:
        super().__init__(name=name, **kwargs)

    async def execute(self, context: AgentContext, payload: dict[str, Any]) -> AgentResult:
        schedule = payload.get("project_data", {}).get("schedule", [])
        start_day = 0.0
        tasks: list[dict[str, Any]] = []
        for task in schedule:
            duration = float(task.get("duration_days", 0))
            tasks.append(
                {
                    "task": str(task.get("task", "Unnamed task")),
                    "start_day": start_day,
                    "finish_day": start_day + duration,
                    "duration_days": duration,
                    "predecessors": task.get("predecessors", []),
                }
            )
            start_day += duration
        return AgentResult(
            agent=self.name,
            success=True,
            data={
                "optimized_schedule": {
                    "method": "sequential_project_schedule",
                    "tasks": tasks,
                    "duration_days": start_day,
                    "critical_path": [task["task"] for task in tasks],
                    "limitations": "No routing or travel-time optimization was run.",
                }
            },
        )
