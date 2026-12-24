# views/technician_view.py
"""ThermalLedger Technician Field View."""

import streamlit as st

from ui.components import PanelTitle, ShellHeader, TechnicianJobs
from ui.view_model import BaselineView, FixtureData, ProvenanceBadge


def render_technician_view() -> None:
    """Renders the mobile-first operational view for field technicians."""
    st.markdown('<div class="tl-kicker">Field Operations</div>', unsafe_allow_html=True)
    st.title("Technician Field View")

    fixture = FixtureData.load()
    result = st.session_state.get("pm_result")

    # Technician selector lives in the main pane so phones never need the sidebar.
    with st.container(border=True):
        pick, meta = st.columns([0.6, 0.4], vertical_alignment="center")
        with pick:
            selected_tech_id = TechnicianJobs.selector(fixture, key="tl_field_tech")
        with meta:
            if selected_tech_id:
                tech = next((t for t in FixtureData.technicians(fixture) if t.get("id") == selected_tech_id), {})
                st.markdown(
                    f'<div class="tl-muted">Technician status</div><div>{tech.get("status") or "Unknown"}</div>',
                    unsafe_allow_html=True,
                )
    if not selected_tech_id:
        return

    if not result:
        with st.container(border=True):
            st.warning("No active dispatch baseline found. Run Execute Multi-Agent Dispatch in the Dispatch Workspace first.")
        return

    ShellHeader.render_unavailable_warning(result)

    col1, col2 = st.columns([0.6, 0.4], gap="medium")
    with col1:
        with st.container(border=True):
            PanelTitle.render(f"Assigned Jobs: {selected_tech_id}")
            if ProvenanceBadge.is_unavailable(result):
                st.warning("Fixture job assignments are not shown because the live source is unavailable.")
            else:
                count = TechnicianJobs.render_jobs(fixture, selected_tech_id, show_details=True)
                st.caption(
                    f"{count} job(s) assigned to {selected_tech_id} in memory/demo_data.json. "
                    "Status comes from the fixture job record."
                )

    with col2:
        with st.container(border=True):
            PanelTitle.render("Critical Field Risks")
            TechnicianJobs.render_risks(result)
            st.markdown('<p class="tl-kicker" style="margin-top:0.6rem;">Baseline readiness</p>', unsafe_allow_html=True)
            st.markdown(
                f'<div class="tl-row"><div class="tl-row-title">Readiness</div>'
                f'<span class="tl-badge tl-neutral">{BaselineView.readiness_label(result)}</span></div>',
                unsafe_allow_html=True,
            )
            TechnicianJobs.render_schedule_strip(result)
