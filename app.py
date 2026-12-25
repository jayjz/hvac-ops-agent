# app.py
"""ThermalLedger Streamlit entry point: streamlit run app.py"""

import streamlit as st

from core.state_manager import initialize_app_state
from ui.components import APP_NAME, ShellHeader
from ui.styles import inject_premium_saas_styles
from ui.view_model import LiveMongoGate
from views.ar_operations import render_ar_operations
from views.dispatch_workspace import render_dispatch_workspace
from views.technician_view import render_technician_view

NAV_DISPATCH = "Dispatch Workspace"
NAV_TECHNICIAN = "Technician Field View"
NAV_AR = "Financial Ops (AR)"
NAV_OPTIONS = [NAV_DISPATCH, NAV_TECHNICIAN, NAV_AR]


def main() -> None:
    # 1. Page Config must be FIRST
    st.set_page_config(
        page_title=f"{APP_NAME} | Dispatch Baseline",
        page_icon=":material/settings:",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    # 2. Initialize predictable state
    initialize_app_state()

    # 3. Inject the ThermalLedger Concept 3 visual system
    inject_premium_saas_styles()

    # 4. Header with provenance badge reflecting the latest result
    result = st.session_state.get("pm_result")
    live_requested = (
        bool(st.session_state.get("tl_live_toggle", st.session_state.get("live_mongo_enabled", False)))
        and LiveMongoGate.enabled()
    )
    ShellHeader.render(result, live_requested=live_requested)

    # 5. Horizontal top navigation (no sidebar dependency)
    if st.session_state.get("tl_nav") not in NAV_OPTIONS:
        st.session_state["tl_nav"] = NAV_DISPATCH
    with st.container(key="tl_nav_shell"):
        navigation = st.segmented_control(
            "Platform Modules",
            NAV_OPTIONS,
            key="tl_nav",
            required=True,
            label_visibility="collapsed",
        )
    navigation = navigation or NAV_DISPATCH

    # 6. Route to the correct view component
    if navigation == NAV_TECHNICIAN:
        render_technician_view()
    elif navigation == NAV_AR:
        render_ar_operations()
    else:
        render_dispatch_workspace()


if __name__ == "__main__":
    main()
