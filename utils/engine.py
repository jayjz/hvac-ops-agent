"""Streamlit controller that uses the same real path for both source modes."""

from __future__ import annotations

import asyncio
from typing import Any
from uuid import uuid4

import streamlit as st

from core.orchestrator import run_pm_job


class PMRunError(RuntimeError):
    def __init__(self, message: str, *, partial_result: dict[str, Any] | None, trace: list[str]) -> None:
        super().__init__(message)
        self.partial_result = partial_result
        self.trace = trace


def execute_pm_run(project_path: str | None, goals: list[str], live_mongo: bool) -> dict[str, Any] | None:
    """Execute a read-only assessment using the source explicitly chosen in the UI."""
    source_mode = "live" if live_mongo else "synthetic"
    with st.spinner("Initializing the assessment pipeline..."):
        with st.status("Running deterministic checks...", expanded=True) as status:
            progress = st.progress(0, text="Queued.")
            try:
                result = _run_job_with_progress(project_path, goals, progress, status, source_mode)
            except Exception as exc:
                status.update(label="Assessment failed.", state="error", expanded=True)
                st.exception(exc)
                return None
            status.update(label="Read-only assessment complete.", state="complete", expanded=False)
    return result


def _run_job_with_progress(
    project_path: str | None,
    goals: list[str],
    progress: Any,
    status: Any,
    source_mode: str,
) -> dict[str, Any]:
    job_id = f"streamlit-pm-{uuid4().hex[:10]}"
    trace: list[str] = []

    class JobState:
        status = "PENDING"
        progress = 0.0
        details = "Queued."
        result: dict[str, Any] | None = None

    jobs = {job_id: JobState()}

    async def runner() -> dict[str, Any]:
        task = asyncio.create_task(
            run_pm_job(
                job_id=job_id,
                goals=goals,
                project_path=project_path,
                jobs=jobs,
                source_mode=source_mode,  # type: ignore[arg-type]
            )
        )
        last_detail = ""
        while not task.done():
            job = jobs[job_id]
            if job.details != last_detail:
                status.write(job.details)
                trace.append(job.details)
                last_detail = job.details
            progress.progress(min(float(job.progress), 1.0), text=job.details)
            await asyncio.sleep(0.05)
        try:
            result = await task
        except Exception as exc:
            raise PMRunError(str(exc), partial_result=jobs[job_id].result, trace=trace) from exc
        result["agent_trace"] = trace
        return result

    return asyncio.run(runner())
