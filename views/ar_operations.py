# views/ar_operations.py
"""ThermalLedger Financial Ops (AR) view."""

import streamlit as st

from ui.components import ArQueuePanel, PanelTitle, ShellHeader
from ui.view_model import BaselineView, ProvenanceBadge


def render_ar_operations() -> None:
    """Renders the Accounts Receivable follow-up queue."""
    st.markdown('<div class="tl-kicker">Financial Operations</div>', unsafe_allow_html=True)
    st.title("AR Follow-up Queue")

    result = st.session_state.get("pm_result")
    if not result:
        with st.container(border=True):
            st.warning("No active baseline found. Run Execute Multi-Agent Dispatch in the Dispatch Workspace first.")
        return

    ShellHeader.render_unavailable_warning(result)
    queue = BaselineView.ar_queue(result)
    capital = BaselineView.exposed_capital(result)

    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        c1.markdown(
            '<div class="tl-kpi-label">Total Exposed Capital</div>'
            f'<div class="tl-kpi-value tl-mint">{BaselineView.money_label(capital) if capital is not None else "Unknown"}</div>',
            unsafe_allow_html=True,
        )
        c2.markdown(
            '<div class="tl-kpi-label">Overdue Invoices</div>'
            f'<div class="tl-kpi-value">{len(queue) if not ProvenanceBadge.is_unavailable(result) else "Unknown"}</div>',
            unsafe_allow_html=True,
        )
        decided = sum(
            1 for row in queue if st.session_state.get(f"ar_decision_{row.get('invoice_id')}", "Pending") != "Pending"
        )
        c3.markdown(
            '<div class="tl-kpi-label">Reviewed This Session</div>'
            f'<div class="tl-kpi-value">{decided} / {len(queue)}</div>',
            unsafe_allow_html=True,
        )

    with st.container(border=True):
        PanelTitle.render("Action Required", f"{len(queue)} overdue" if queue else None, "flag")
        st.caption("Local review only. Approving or rejecting records a decision in this session and sends nothing.")
        ArQueuePanel.render(result, key_prefix="ar")
