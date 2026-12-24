"""Read-only view models that turn a dispatch result and the fixture into UI data.

Every value shown by the ThermalLedger views is derived here from
``result["dispatch_baseline"]``, the result's ``source_provenance``, or the
fixture file. Missing keys fall back to explicit, labeled text instead of
raising or silently showing zero.
"""

from __future__ import annotations

import html
import json
import os
from pathlib import Path
from typing import Any

FIXTURE_PATH = Path("memory") / "demo_data.json"
LIVE_MONGO_ENV_FLAG = "THERMALLEDGER_ENABLE_LIVE_MONGO"
UNKNOWN = "Unknown"

_TRUTHY = {"1", "true", "yes", "on"}

STATUS_LABELS = {
    "scheduled": "Scheduled",
    "confirmed": "Confirmed",
    "in_progress": "In progress",
    "completed": "Complete",
    "complete": "Complete",
    "cancelled": "Cancelled",
    "canceled": "Cancelled",
}

STATUS_TONES = {
    "scheduled": "neutral",
    "confirmed": "ok",
    "in_progress": "ok",
    "completed": "ok",
    "complete": "ok",
    "cancelled": "flag",
    "canceled": "flag",
}


def esc(value: Any) -> str:
    """HTML-escape any value for safe inline rendering."""
    return html.escape("" if value is None else str(value))


class LiveMongoGate:
    """The public demo is synthetic-only unless an operator sets the env flag."""

    @staticmethod
    def enabled(environ: dict[str, str] | None = None) -> bool:
        env = os.environ if environ is None else environ
        return str(env.get(LIVE_MONGO_ENV_FLAG, "")).strip().lower() in _TRUTHY


class FixtureData:
    """Loads the synthetic fixture used for technician and job rendering."""

    @staticmethod
    def load(path: Path | str = FIXTURE_PATH) -> dict[str, Any]:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    @staticmethod
    def technicians(data: dict[str, Any]) -> list[dict[str, Any]]:
        techs = data.get("technicians", [])
        return [t for t in techs if isinstance(t, dict) and t.get("id")]

    @staticmethod
    def jobs_for_technician(data: dict[str, Any], tech_id: str) -> list[dict[str, Any]]:
        jobs = data.get("jobs", [])
        assigned = [j for j in jobs if isinstance(j, dict) and j.get("assigned_tech") == tech_id]
        return sorted(assigned, key=lambda j: str(j.get("scheduled_date") or ""))

    @staticmethod
    def job_status_label(job: dict[str, Any]) -> str:
        raw = job.get("status")
        if raw is None or str(raw).strip() == "":
            return UNKNOWN
        key = str(raw).strip().lower()
        return STATUS_LABELS.get(key, str(raw).replace("_", " ").capitalize())

    @staticmethod
    def job_status_tone(job: dict[str, Any]) -> str:
        raw = job.get("status")
        if raw is None:
            return "neutral"
        return STATUS_TONES.get(str(raw).strip().lower(), "neutral")

    @staticmethod
    def job_date_label(job: dict[str, Any]) -> str:
        raw = job.get("scheduled_date")
        if not raw:
            return "Date unknown"
        return str(raw)[:10]


class ProvenanceBadge:
    """Compact header badge text derived from the actual ``source_provenance``."""

    @staticmethod
    def describe(result: dict[str, Any] | None, live_requested: bool = False) -> dict[str, str]:
        if not result:
            if live_requested:
                return {"label": "LIVE MONGO SELECTED", "source": "not yet run", "tone": "idle"}
            return {"label": "SYNTHETIC MODE", "source": "demo_data.json (not yet run)", "tone": "idle"}
        prov = result.get("source_provenance")
        if not isinstance(prov, dict):
            prov = (result.get("dispatch_baseline") or {}).get("data_source")
        if not isinstance(prov, dict):
            return {"label": "SOURCE UNKNOWN", "source": "no provenance recorded", "tone": "warn"}
        mode = str(prov.get("mode") or UNKNOWN).lower()
        status = str(prov.get("status") or UNKNOWN).lower()
        source = str(prov.get("source") or UNKNOWN)
        source_name = os.path.basename(source) if ("/" in source or "\\" in source) else source
        if status == "unavailable":
            return {"label": "LIVE SOURCE UNAVAILABLE", "source": source_name, "tone": "danger"}
        if mode == "synthetic" or status == "synthetic":
            return {"label": "SYNTHETIC MODE", "source": source_name, "tone": "ok"}
        if mode == "live" and status in {"available", "ok", "live", "connected"}:
            return {"label": "LIVE MONGO", "source": source_name, "tone": "ok"}
        return {"label": f"{mode.upper()} / {status.upper()}", "source": source_name, "tone": "warn"}

    @staticmethod
    def is_unavailable(result: dict[str, Any] | None) -> bool:
        if not result:
            return False
        prov = result.get("source_provenance")
        return isinstance(prov, dict) and str(prov.get("status", "")).lower() == "unavailable"

    @staticmethod
    def error_text(result: dict[str, Any] | None) -> str:
        if not result:
            return ""
        prov = result.get("source_provenance")
        if isinstance(prov, dict) and prov.get("error"):
            return str(prov["error"]).split(", Topology Description")[0]
        return "The selected live source did not return data."


class BaselineView:
    """Dynamic accessors over ``result["dispatch_baseline"]``."""

    @staticmethod
    def baseline(result: dict[str, Any] | None) -> dict[str, Any]:
        if not isinstance(result, dict):
            return {}
        base = result.get("dispatch_baseline")
        return base if isinstance(base, dict) else {}

    @staticmethod
    def summary(result: dict[str, Any] | None) -> dict[str, Any]:
        summary = BaselineView.baseline(result).get("summary")
        return summary if isinstance(summary, dict) else {}

    @staticmethod
    def requirements(result: dict[str, Any] | None) -> list[dict[str, Any]]:
        rows = BaselineView.baseline(result).get("requirements_register")
        return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []

    @staticmethod
    def risks(result: dict[str, Any] | None) -> list[dict[str, Any]]:
        """Baseline risks carry ranked 'severity' and 'score'."""
        rows = BaselineView.baseline(result).get("risk_register")
        return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []

    @staticmethod
    def schedule(result: dict[str, Any] | None) -> dict[str, Any]:
        sched = BaselineView.baseline(result).get("optimized_schedule")
        if not isinstance(sched, dict) and isinstance(result, dict):
            sched = result.get("optimized_schedule")
        return sched if isinstance(sched, dict) else {}

    @staticmethod
    def schedule_tasks(result: dict[str, Any] | None) -> list[dict[str, Any]]:
        tasks = BaselineView.schedule(result).get("tasks")
        return [t for t in tasks if isinstance(t, dict)] if isinstance(tasks, list) else []

    @staticmethod
    def ar_queue(result: dict[str, Any] | None) -> list[dict[str, Any]]:
        """Overdue invoice follow-up queue, preferring the ranked baseline queue."""
        rows = BaselineView.baseline(result).get("ar_follow_up_queue")
        if not isinstance(rows, list) and isinstance(result, dict):
            rows = result.get("overdue_invoices")
        if not isinstance(rows, list):
            return []
        out = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            item = dict(row)
            item["customer"] = row.get("customer") or row.get("customer_name") or "Unknown customer"
            out.append(item)
        return out

    @staticmethod
    def count_label(value: Any) -> str:
        if isinstance(value, bool) or value is None:
            return UNKNOWN
        try:
            return str(int(value))
        except (TypeError, ValueError):
            return UNKNOWN

    @staticmethod
    def requirements_count(result: dict[str, Any] | None) -> str:
        summary = BaselineView.summary(result)
        if summary.get("requirements_count") is not None:
            return BaselineView.count_label(summary.get("requirements_count"))
        rows = BaselineView.requirements(result)
        return str(len(rows)) if rows else UNKNOWN

    @staticmethod
    def high_risk_count(result: dict[str, Any] | None) -> str:
        summary = BaselineView.summary(result)
        if summary.get("high_risk_count") is not None:
            return BaselineView.count_label(summary.get("high_risk_count"))
        risks = BaselineView.risks(result)
        if not risks:
            return UNKNOWN
        return str(sum(1 for r in risks if str(r.get("severity", "")).lower() == "high"))

    @staticmethod
    def planned_duration_label(result: dict[str, Any] | None) -> str:
        value: Any = BaselineView.summary(result).get("planned_duration_days")
        if value is None:
            value = BaselineView.schedule(result).get("duration_days")
        if value is None:
            return UNKNOWN
        try:
            return f"{float(value):.1f} Days"
        except (TypeError, ValueError):
            return UNKNOWN

    @staticmethod
    def exposed_capital(result: dict[str, Any] | None) -> float | None:
        value = BaselineView.summary(result).get("ar_outstanding_balance")
        if value is None:
            queue = BaselineView.ar_queue(result)
            if not queue:
                return None
            value = sum(BaselineView.amount(row) for row in queue)
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def money_label(value: Any) -> str:
        try:
            return f"${float(value):,.2f}"
        except (TypeError, ValueError):
            return UNKNOWN

    @staticmethod
    def amount(row: dict[str, Any]) -> float:
        try:
            return float(row.get("amount") or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def days_overdue_label(row: dict[str, Any]) -> str:
        value = row.get("days_overdue")
        if value is None:
            return "days overdue unknown"
        try:
            return f"{int(value)} days overdue"
        except (TypeError, ValueError):
            return "days overdue unknown"

    @staticmethod
    def risk_severity(risk: dict[str, Any]) -> str:
        value = risk.get("severity")
        if value is None or str(value).strip() == "":
            return UNKNOWN
        return str(value)

    @staticmethod
    def summary_text(result: dict[str, Any] | None) -> str:
        base = BaselineView.baseline(result)
        actions = base.get("recommended_actions")
        if isinstance(actions, list) and actions:
            return " ".join(str(a) for a in actions[:2])
        if isinstance(result, dict):
            report = result.get("pm_report")
            if isinstance(report, dict) and report.get("summary"):
                return str(report["summary"])
        req = BaselineView.requirements_count(result)
        dur = BaselineView.planned_duration_label(result)
        if req == UNKNOWN and dur == UNKNOWN:
            return "No summary available for this baseline."
        return f"Baseline covers {req} requirements over {dur}."

    @staticmethod
    def readiness_label(result: dict[str, Any] | None) -> str:
        if not isinstance(result, dict):
            return UNKNOWN
        value = result.get("readiness_status")
        if not value:
            return UNKNOWN
        return str(value).replace("_", " ").capitalize()
