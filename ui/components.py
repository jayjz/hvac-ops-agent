"""Shared ThermalLedger UI pieces: header, provenance badge, panels, AR queue."""

from __future__ import annotations

from typing import Any

import streamlit as st

from ui.view_model import BaselineView, FixtureData, ProvenanceBadge, esc

APP_NAME = "ThermalLedger"

_GEAR_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#34D399" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="3"></circle>'
    '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 '
    "1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83"
    'l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82'
    'l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 '
    '1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09'
    'a1.65 1.65 0 0 0-1.51 1z"></path></svg>'
)


class ShellHeader:
    """Brand header with the provenance pill on the right."""

    @staticmethod
    def render(result: dict[str, Any] | None, live_requested: bool = False) -> None:
        badge = ProvenanceBadge.describe(result, live_requested=live_requested)
        tone = badge["tone"]
        tone_class = "" if tone == "ok" else f" tl-{tone}"
        st.markdown(
            '<div class="tl-header">'
            f'<div class="tl-brand"><span class="tl-brand-mark">{_GEAR_SVG}</span>'
            '<span class="tl-brand-name">Thermal<span>Ledger</span></span></div>'
            f'<div class="tl-pill{tone_class}" data-testid="tl-provenance" title="{esc(badge["label"])}">'
            f'<span class="tl-dot"></span><span>{esc(badge["label"])}</span>'
            f'<span class="tl-pill-src">&middot; {esc(badge["source"])}</span></div>'
            "</div>",
            unsafe_allow_html=True,
        )

    @staticmethod
    def render_unavailable_warning(result: dict[str, Any] | None) -> None:
        if ProvenanceBadge.is_unavailable(result):
            st.error(
                "Live Mongo source unavailable: "
                + ProvenanceBadge.error_text(result)
                + " No synthetic fixture data was substituted; the values below come from an incomplete live read.",
                icon=None,
            )


class KpiCards:
    """Four executive KPI cards, all derived from the dispatch baseline."""

    @staticmethod
    def _card(label: str, value: str, sub: str, *, mint: bool = False, badge_html: str = "") -> str:
        value_class = "tl-kpi-value tl-mint" if mint else "tl-kpi-value"
        return (
            '<div class="tl-kpi">'
            f'<div class="tl-kpi-label"><span>{esc(label)}</span>{badge_html}</div>'
            f'<div class="{value_class}">{esc(value)}</div>'
            f'<div class="tl-kpi-sub">{esc(sub)}</div>'
            "</div>"
        )

    @staticmethod
    def render(result: dict[str, Any]) -> None:
        unavailable = ProvenanceBadge.is_unavailable(result)
        req = BaselineView.requirements_count(result)
        high = BaselineView.high_risk_count(result)
        duration = BaselineView.planned_duration_label(result)
        capital = BaselineView.exposed_capital(result)
        queue = BaselineView.ar_queue(result)

        flagged = ""
        if high not in {"Unknown", "0"}:
            flagged = '<span class="tl-badge tl-flag">Flagged</span>'
        capital_label = BaselineView.money_label(capital) if capital is not None else "Unknown"
        if unavailable:
            capital_sub = "Live source unavailable"
        else:
            noun = "invoice" if len(queue) == 1 else "invoices"
            capital_sub = f"{len(queue)} overdue {noun}"

        cols = st.columns(4, gap="medium")
        cards = [
            KpiCards._card("Requirements", req, "Unknown" if req == "Unknown" else "Validated baseline"),
            KpiCards._card("High Risks", high, "Unknown" if high == "Unknown" else "Ranked baseline risks", badge_html=flagged),
            KpiCards._card("Planned Duration", duration, "Unknown" if duration == "Unknown" else "Sequential schedule"),
            KpiCards._card("Total Exposed Capital", capital_label, capital_sub, mint=capital is not None and not unavailable),
        ]
        for col, card in zip(cols, cards):
            col.markdown(card, unsafe_allow_html=True)


class PanelTitle:
    @staticmethod
    def render(title: str, badge: str | None = None, tone: str = "neutral") -> None:
        badge_html = f' <span class="tl-badge tl-{tone}">{esc(badge)}</span>' if badge else ""
        st.markdown(f'<p class="tl-section-title">{esc(title)}{badge_html}</p>', unsafe_allow_html=True)


class TechnicianJobs:
    """Fixture jobs assigned to one technician, with the fixture status."""

    @staticmethod
    def options(fixture: dict[str, Any]) -> dict[str, str]:
        return {
            t["id"]: f"{t['id']} - {t.get('name', 'Unnamed')} ({t.get('role', 'Role unknown')})"
            for t in FixtureData.technicians(fixture)
        }

    @staticmethod
    def selector(fixture: dict[str, Any], key: str) -> str | None:
        options = TechnicianJobs.options(fixture)
        if not options:
            st.warning("No technician data available in memory/demo_data.json.")
            return None
        ids = list(options.keys())
        if key not in st.session_state:
            # Default to the first technician that actually has fixture jobs assigned.
            with_jobs = [t for t in ids if FixtureData.jobs_for_technician(fixture, t)]
            st.session_state[key] = (with_jobs or ids)[0]
        selected = st.selectbox(
            "Technician",
            options=ids,
            format_func=lambda x: options.get(x, str(x)),
            key=key,
        )
        return selected

    @staticmethod
    def render_jobs(fixture: dict[str, Any], tech_id: str, *, show_details: bool = False) -> int:
        jobs = FixtureData.jobs_for_technician(fixture, tech_id)
        if not jobs:
            st.info(f"No fixture jobs are assigned to {tech_id}.")
            return 0
        rows = []
        for job in jobs:
            status = FixtureData.job_status_label(job)
            tone = FixtureData.job_status_tone(job)
            job_type = str(job.get("job_type") or "Job type unknown").replace("_", " ")
            sub = f"{esc(job_type)} &middot; {esc(FixtureData.job_date_label(job))}"
            if show_details:
                customer = job.get("customer_name") or "Customer unknown"
                hours = job.get("estimated_hours")
                hours_label = f"{float(hours):.1f} h est." if isinstance(hours, (int, float)) else "Hours unknown"
                sub = f"{esc(customer)} &middot; {sub} &middot; <span class='tl-num'>{esc(hours_label)}</span>"
            rows.append(
                '<div class="tl-row"><div>'
                f'<div class="tl-row-title tl-num">{esc(job.get("job_id") or "Job ID unknown")}</div>'
                f'<div class="tl-row-sub">{sub}</div></div>'
                f'<span class="tl-badge tl-{tone}">{esc(status)}</span></div>'
            )
        st.markdown("".join(rows), unsafe_allow_html=True)
        return len(jobs)

    @staticmethod
    def render_risks(result: dict[str, Any]) -> None:
        """Baseline risks with their ranked severity (never the unranked raw items)."""
        risks = BaselineView.risks(result)
        if not risks:
            st.markdown('<p class="tl-muted">No baseline risks recorded.</p>', unsafe_allow_html=True)
            return
        rows = []
        for risk in risks[:3]:
            severity = BaselineView.risk_severity(risk)
            tone = "flag" if severity.lower() in {"high", "critical"} else "neutral"
            mitigation = risk.get("mitigation")
            sub = f'<div class="tl-row-sub">Mitigation: {esc(mitigation)}</div>' if mitigation else ""
            rows.append(
                '<div class="tl-row"><div>'
                f'<div class="tl-row-title">{esc(risk.get("risk") or "Unnamed risk")}</div>{sub}</div>'
                f'<span class="tl-badge tl-{tone}">{esc(severity.upper())}</span></div>'
            )
        st.markdown("".join(rows), unsafe_allow_html=True)

    @staticmethod
    def render_schedule_strip(result: dict[str, Any]) -> None:
        tasks = BaselineView.schedule_tasks(result)
        if not tasks:
            return
        cells = []
        for idx, task in enumerate(tasks, 1):
            cells.append(
                f'<div><div class="tl-progress-bar tl-done"></div>'
                f'<div class="tl-progress-label">P{idx}: {esc(task.get("task") or "Unnamed phase")}</div></div>'
            )
        st.markdown('<div class="tl-progress">' + "".join(cells) + '</div>', unsafe_allow_html=True)


class ArQueuePanel:
    """Overdue invoice follow-up rows with local Approve / Reject review state."""

    @staticmethod
    def render(result: dict[str, Any], *, limit: int | None = None, key_prefix: str = "ar") -> None:
        queue = BaselineView.ar_queue(result)
        if ProvenanceBadge.is_unavailable(result):
            st.warning("AR queue unavailable: the live source could not be read.")
            return
        if not queue:
            st.success("Zero overdue invoices in the current baseline queue.")
            return
        rows = queue if limit is None else queue[:limit]
        for idx, row in enumerate(rows):
            invoice_id = str(row.get("invoice_id") or f"invoice-{idx}")
            decision_key = f"ar_decision_{invoice_id}"
            decision = st.session_state.get(decision_key, "Pending")
            with st.container(border=True):
                info, approve, reject = st.columns([0.56, 0.22, 0.22], vertical_alignment="center")
                with info:
                    st.markdown(
                        f'<div class="tl-row-title">{esc(row.get("customer"))} &middot; '
                        f'<span class="tl-invoice-id">{esc(invoice_id)}</span></div>'
                        f'<div class="tl-row-sub"><span class="tl-money">{esc(BaselineView.money_label(row.get("amount")))}</span>'
                        f' &middot; <span class="tl-num">{esc(BaselineView.days_overdue_label(row))}</span></div>',
                        unsafe_allow_html=True,
                    )
                with approve:
                    if decision == "Approved":
                        st.markdown('<span class="tl-badge tl-ok">Approved</span>', unsafe_allow_html=True)
                    elif decision == "Rejected":
                        st.markdown('<span class="tl-badge tl-danger">Rejected</span>', unsafe_allow_html=True)
                    elif st.button("Approve", key=f"{key_prefix}_app_{invoice_id}", type="primary", width="stretch"):
                        st.session_state[decision_key] = "Approved"
                        st.rerun()
                with reject:
                    if decision == "Pending" and st.button(
                        "Reject", key=f"{key_prefix}_rej_{invoice_id}", type="secondary", width="stretch"
                    ):
                        st.session_state[decision_key] = "Rejected"
                        st.rerun()
        if limit is not None and len(queue) > limit:
            st.caption(f"Showing {limit} of {len(queue)} overdue invoices. Open Financial Ops (AR) for the full queue.")
