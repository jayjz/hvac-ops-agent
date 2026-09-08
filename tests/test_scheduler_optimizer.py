import pytest

from core.agents import AgentContext
from core.agents.specialists.scheduler_optimizer import SchedulerOptimizerAgent


@pytest.mark.asyncio
async def test_scheduler_sequences_fixture_tasks_without_route_or_roi_claim() -> None:
    result = await SchedulerOptimizerAgent().execute(
        AgentContext(job_id="schedule-test"),
        {
            "project_data": {
                "schedule": [
                    {"task": "Inspect", "duration_days": 2, "predecessors": []},
                    {"task": "Repair", "duration_days": 3, "predecessors": ["Inspect"]},
                ]
            }
        },
    )

    schedule = result.data["optimized_schedule"]
    assert schedule["duration_days"] == 5
    assert schedule["critical_path"] == ["Inspect", "Repair"]
    assert "No routing" in schedule["limitations"]
    assert "route_efficiency_score" not in schedule
