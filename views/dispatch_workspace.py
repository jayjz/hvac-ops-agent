# views/dispatch_workspace.py
# ==============================================================================
# ThermalLedger: Dispatch Workspace View
# Core executive dashboard for multi-agent dispatch orchestration.
# ==============================================================================

import pandas as pd
import streamlit as st

from ui.charts import RiskFrameDefaults, build_gantt_chart_png, build_risk_chart_png
from ui.components import ArQueuePanel, KpiCards, PanelTitle, ShellHeader, TechnicianJobs
from ui.view_model import BaselineView, FixtureData, LiveMongoGate, ProvenanceBadge, esc
from utils.engine import execute_pm_run
from utils.exports import build_quickbooks_xlsx, build_report_zip


def render_dispatch_workspace() -> None:
    """Renders the primary executive workspace."""
    live_allowed = LiveMongoGate.enabled()
    result = st.session_state.get("pm_result")

    # Action row: primary Execute and secondary Refresh Baseline on the right
    _, exec_col, refresh_col = st.columns([0.5, 0.27, 0.23], vertical_alignment="center")
    with exec_col:
        execute_clicked = st.button("Execute Multi-Agent Dispatch", width="stretch", type="primary")
    with refresh_col:
        refresh_clicked = st.button(
            "Refresh Baseline",
            width="stretch",
            type="secondary",
            disabled=not result,
            help="Re-run the read-only assessment with the current goals.",
        )

    st.markdown('<div class="tl-kicker">Dispatch Baseline Engine</div>', unsafe_allow_html=True)
    live_mongo = _render_setup_panel(live_allowed)

    if execute_clicked or refresh_clicked:
        with st.spinner("LeadArchitect is planning operations..."):
            new_result = execute_pm_run(
                project_path=None,
                goals=st.session_state["goals"],
                live_mongo=bool(live_mongo and live_allowed),
            )
            if new_result:
                st.session_state["pm_result"] = new_result
                st.rerun()

    result = st.session_state.get("pm_result")
    if result:
        ShellHeader.render_unavailable_warning(result)
        KpiCards.render(result)
        _render_executive_tabs(result)
        _render_field_and_ar_panels(result)
        _render_export_center(result)
    else:
        st.info("Awaiting execution. Review the goals and click Execute Multi-Agent Dispatch.")


def _render_setup_panel(live_allowed: bool) -> bool:
    """Goals editor plus the source selector. Live Mongo stays locked unless the env flag is set."""
    live_mongo = False
    with st.expander("Run setup: data source and analysis goals", expanded=False):
        setup_col1, setup_col2 = st.columns(2, gap="large")
        with setup_col1:
            st.markdown('<p class="tl-kicker">Data source</p>', unsafe_allow_html=True)
            if live_allowed:
                if "tl_live_toggle" not in st.session_state:
                    st.session_state["tl_live_toggle"] = bool(st.session_state.get("live_mongo_enabled", False))
                live_mongo = st.toggle("Enable Live MongoDB Pipeline", key="tl_live_toggle")
                st.session_state["live_mongo_enabled"] = live_mongo
                if live_mongo:
                    st.warning(
                        "Live Mongo selected. If the database cannot be read, the result is labeled "
                        "unavailable; fixture data is never substituted."
                    )
                else:
                    st.info("Synthetic fixture selected: memory/demo_data.json.")
            else:
                st.session_state["live_mongo_enabled"] = False
                st.markdown(
                    '<div class="tl-row"><div><div class="tl-row-title">Synthetic fixture</div>'
                    '<div class="tl-row-sub">memory/demo_data.json &middot; offline, $0.00 API cost</div></div>'
                    '<span class="tl-badge tl-neutral">Live Mongo locked</span></div>',
                    unsafe_allow_html=True,
                )
                st.caption("Public demo runs use the synthetic fallback only.")
        with setup_col2:
            st.markdown('<p class="tl-kicker">Analysis goals</p>', unsafe_allow_html=True)
            goal_text = st.text_area(
                "Strategic Targets",
                value="\n".join(st.session_state.get("goals", [])),
                height=120,
                label_visibility="collapsed",
            )
            st.session_state["goals"] = [line.strip() for line in goal_text.splitlines() if line.strip()]
    return live_mongo


def _risk_frame(result: dict) -> pd.DataFrame:
    baseline_risks = BaselineView.risks(result)
    risk_df = RiskFrameDefaults.fill_from_baseline(
        pd.DataFrame(result.get("risk_register", [])),
        baseline_risks,
    )
    return RiskFrameDefaults.with_severity(RiskFrameDefaults.with_score(risk_df))


def _render_executive_tabs(result: dict) -> None:
    """Renders baseline telemetry via tabs. All values come from dispatch_baseline."""
    baseline = BaselineView.baseline(result)
    requirements = BaselineView.requirements(result)
    baseline_risks = BaselineView.risks(result)
    schedule_tasks = BaselineView.schedule_tasks(result)
    req_df = pd.DataFrame(requirements)
    sched_df = pd.DataFrame(schedule_tasks)
    risk_df = _risk_frame(result)

    risk_chart_bytes = build_risk_chart_png(pd.DataFrame(baseline_risks) if baseline_risks else risk_df)
    gantt_bytes = build_gantt_chart_png(sched_df)

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "Overview",
            f"Requirements ({len(requirements)})",
            f"Risks ({len(baseline_risks)})",
            "Schedule",
            "Agent Logic",
        ]
    )

    with tab1:
        with st.container(border=True):
            st.markdown('<p class="tl-kicker">Executive Snapshot</p>', unsafe_allow_html=True)
            st.write(BaselineView.summary_text(result))
            c1, c2, c3 = st.columns(3)
            c1.markdown(
                f'<div class="tl-muted">Assessment</div><div>{esc(str(result.get("assessment_status") or "Unknown").replace("_", " ").capitalize())}</div>',
                unsafe_allow_html=True,
            )
            c2.markdown(
                f'<div class="tl-muted">Readiness</div><div>{esc(BaselineView.readiness_label(result))}</div>',
                unsafe_allow_html=True,
            )
            critical = BaselineView.summary(result).get("critical_path") or BaselineView.schedule(result).get("critical_path") or []
            c3.markdown(
                '<div class="tl-muted">Critical path</div><div>'
                + esc(" > ".join(str(c) for c in critical) if critical else "Unknown")
                + "</div>",
                unsafe_allow_html=True,
            )
            # Regression mirror: the ranked High Risks value is also exposed as an st.metric.
            with st.container(key="tl_metric_mirror"):
                st.metric("Requirements", BaselineView.requirements_count(result))
                st.metric("High Risks", BaselineView.high_risk_count(result))
                st.metric("Planned Duration", BaselineView.planned_duration_label(result))

    with tab2:
        if not req_df.empty:
            columns = [c for c in ["id", "domain", "requirement", "owner", "priority", "success_metric", "source"] if c in req_df.columns]
            st.dataframe(req_df[columns] if columns else req_df, width="stretch", hide_index=True)
        else:
            st.warning("No requirements in this baseline.")

    with tab3:
        if baseline_risks or not risk_df.empty:
            if risk_chart_bytes:
                st.image(risk_chart_bytes, width="stretch")
            display_df = pd.DataFrame(baseline_risks) if baseline_risks else risk_df
            columns = [c for c in ["rank", "risk", "severity", "score", "category", "mitigation"] if c in display_df.columns]
            st.dataframe(display_df[columns] if columns else display_df, width="stretch", hide_index=True)
        else:
            st.warning("No risks identified.")

    with tab4:
        if not sched_df.empty:
            if gantt_bytes:
                st.image(gantt_bytes, width="stretch")
            st.dataframe(sched_df, width="stretch", hide_index=True)
            limitations = BaselineView.schedule(result).get("limitations")
            if limitations:
                st.caption(str(limitations))
        else:
            st.warning("No schedule tasks generated.")

    with tab5:
        st.subheader("ReAct Thought Trace")
        plan = result.get("execution_plan") or baseline.get("execution_plan") or []
        if not plan:
            st.info("No execution plan recorded.")
        for i, step in enumerate(plan):
            if not isinstance(step, dict):
                st.text(str(step))
                continue
            specialist_name = step.get("specialist") or step.get("agent") or step.get("name") or "Unknown"
            with st.expander(f"Step {i + 1}: {specialist_name}"):
                st.markdown(f"**Action:** {step.get('objective') or step.get('action') or 'N/A'}")
                thought = step.get("thought")
                if thought is None:
                    inputs = step.get("inputs")
                    st.text("Inputs: " + ", ".join(str(x) for x in inputs) if isinstance(inputs, list) else "No rationale recorded.")
                elif isinstance(thought, str) and (thought.strip().startswith("{") or thought.strip().startswith("[")):
                    st.text(thought)
                else:
                    st.text(thought)


def _render_field_and_ar_panels(result: dict) -> None:
    left, right = st.columns(2, gap="medium")
    with left:
        with st.container(border=True):
            fixture = FixtureData.load()
            head, pick = st.columns([0.45, 0.55], vertical_alignment="center")
            with head:
                PanelTitle.render("Technician Field Preview")
            with pick:
                tech_id = TechnicianJobs.selector(fixture, key="tl_preview_tech")
            if ProvenanceBadge.is_unavailable(result):
                st.warning("Fixture job assignments are not shown because the live source is unavailable.")
            elif tech_id:
                count = TechnicianJobs.render_jobs(fixture, tech_id)
                st.caption(f"{count} fixture job(s) assigned to {tech_id}.")
            st.markdown('<p class="tl-kicker" style="margin-top:0.6rem;">Critical Field Risk</p>', unsafe_allow_html=True)
            TechnicianJobs.render_risks(result)
            TechnicianJobs.render_schedule_strip(result)
    with right:
        with st.container(border=True):
            queue = BaselineView.ar_queue(result)
            PanelTitle.render("AR Follow-up Queue", f"{len(queue)} overdue" if queue else None, "flag")
            st.caption("Local review only. Approving records a decision in this session and sends nothing.")
            ArQueuePanel.render(result, limit=3, key_prefix="preview_ar")


def _render_export_center(result: dict) -> None:
    baseline = BaselineView.baseline(result)
    requirements = BaselineView.requirements(result)
    baseline_risks = BaselineView.risks(result)
    schedule_tasks = BaselineView.schedule_tasks(result)
    req_df = pd.DataFrame(requirements)
    risk_df = pd.DataFrame(baseline_risks) if baseline_risks else _risk_frame(result)
    sched_df = pd.DataFrame(schedule_tasks)
    risk_chart_bytes = build_risk_chart_png(risk_df)
    report = {
        "summary": BaselineView.summary_text(result),
        "requirements_count": BaselineView.requirements_count(result),
        "high_risk_count": BaselineView.high_risk_count(result),
        "planned_duration_days": BaselineView.summary(result).get("planned_duration_days", "n/a"),
        "critical_path": BaselineView.summary(result).get("critical_path", []),
        "recommended_actions": baseline.get("recommended_actions", []),
    }
    with st.container(border=True):
        label, xlsx_col, zip_col = st.columns([0.46, 0.27, 0.27], vertical_alignment="center")
        with label:
            source = "Synthetic local fallback" if not ProvenanceBadge.is_unavailable(result) else "Live source unavailable"
            if (result.get("source_provenance") or {}).get("mode") == "live" and not ProvenanceBadge.is_unavailable(result):
                source = "Live Mongo read"
            st.markdown(
                f'<div class="tl-export-label"><strong>Export Center</strong> &nbsp; {esc(source)} &middot; $0.00 API cost</div>',
                unsafe_allow_html=True,
            )
        with xlsx_col:
            if baseline:
                xlsx_bytes = build_quickbooks_xlsx(baseline) or b""
                st.download_button(
                    label="Download accounting-format XLSX",
                    data=xlsx_bytes,
                    file_name="quickbooks_hvac_sync.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="secondary",
                    width="stretch",
                )
        with zip_col:
            st.download_button(
                label="Full Project Package (ZIP)",
                data=build_report_zip(report, req_df, risk_df, sched_df, risk_chart_bytes),
                file_name="thermalledger_baseline.zip",
                mime="application/zip",
                type="secondary",
                width="stretch",
            )
