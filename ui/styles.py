# ui/styles.py
"""ThermalLedger - Concept 3 "Nordic Field Utility & Mint" visual system."""

import streamlit as st

THERMALLEDGER_CSS = """
<style>
/* 1. Concept 3 design tokens */
:root {
    --bg-canvas: #0F172A;
    --bg-surface: #1E293B;
    --border-hairline: rgba(255, 255, 255, 0.10);
    --accent-primary: #10B981;
    --accent-primary-ink: #0F172A;
    --accent-mint: #34D399;
    --status-warning: #F59E0B;
    --status-danger: #F87171;
    --ink-primary: #F8FAFC;
    --ink-muted: #94A3B8;
    --radius-md: 10px;
    --radius-sm: 8px;
}

/* 2. App shell: flat deep slate canvas, no noise, no glow */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background-color: var(--bg-canvas) !important;
    background-image: none !important;
    color: var(--ink-primary);
}
.block-container {
    padding-top: 1.25rem !important;
    padding-bottom: 3rem !important;
    max-width: 1440px !important;
}
header[data-testid="stHeader"] {
    background: transparent !important;
    height: 0 !important;
    min-height: 0 !important;
}
[data-testid="stToolbar"], [data-testid="stDeployButton"], #MainMenu, [data-testid="stMainMenu"],
[data-testid="stDecoration"], footer, [data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"],
[data-testid="collapsedControl"] {
    display: none !important;
}

h1, h2, h3, h4, h5, h6 {
    color: var(--ink-primary) !important;
    letter-spacing: -0.01em !important;
    font-weight: 700 !important;
}
p, li, label, .stMarkdown { color: var(--ink-primary); }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--ink-muted) !important; }

/* Tabular figures for KPIs, money, invoice IDs, days, and counts */
.tl-num, [data-testid="stMetricValue"], [data-testid="stMetricDelta"],
[data-testid="stDataFrame"], [data-testid="stTable"], .tl-kpi-value, .tl-money, .tl-invoice-id {
    font-variant-numeric: tabular-nums lining-nums;
    font-feature-settings: "tnum" 1, "lnum" 1;
}

/* 3. Header: brand mark + provenance pill */
.tl-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    flex-wrap: wrap;
    padding: 0.35rem 0 0.9rem 0;
    border-bottom: 1px solid var(--border-hairline);
    margin-bottom: 0.9rem;
}
.tl-brand { display: flex; align-items: center; gap: 0.6rem; }
.tl-brand-mark {
    width: 30px; height: 30px; border-radius: 8px;
    display: inline-flex; align-items: center; justify-content: center;
    background: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(16, 185, 129, 0.35);
}
.tl-brand-name { font-size: 1.35rem; font-weight: 800; color: #FFFFFF; letter-spacing: -0.02em; }
.tl-brand-name span { color: var(--accent-mint); }
.tl-pill {
    display: inline-flex; align-items: center; gap: 0.45rem;
    padding: 0.3rem 0.75rem; border-radius: 999px;
    border: 1px solid var(--border-hairline);
    background: var(--bg-surface);
    font-size: 0.72rem; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase;
    color: var(--ink-primary);
    font-variant-numeric: tabular-nums lining-nums;
}
.tl-pill .tl-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--accent-mint); }
.tl-pill .tl-pill-src { color: var(--ink-muted); font-weight: 600; text-transform: none; letter-spacing: 0; }
.tl-pill.tl-warn { border-color: rgba(245, 158, 11, 0.55); color: var(--status-warning); }
.tl-pill.tl-warn .tl-dot { background: var(--status-warning); }
.tl-pill.tl-danger { border-color: rgba(248, 113, 113, 0.6); color: var(--status-danger); }
.tl-pill.tl-danger .tl-dot { background: var(--status-danger); }
.tl-pill.tl-idle .tl-dot { background: var(--ink-muted); }

.tl-kicker {
    color: var(--ink-muted);
    letter-spacing: 0.1em;
    font-size: 0.72rem;
    text-transform: uppercase;
    font-weight: 700;
    margin: 0.25rem 0 0.35rem 0;
}
.tl-section-title { font-size: 1.05rem; font-weight: 700; color: var(--ink-primary); margin: 0; }
.tl-muted { color: var(--ink-muted); font-size: 0.85rem; }

/* 4. Navigation segmented control */
.st-key-tl_nav_shell [data-testid="stButtonGroup"] { gap: 0.25rem; }
.st-key-tl_nav_shell [data-testid="stBaseButton-segmented_control"],
.st-key-tl_nav_shell [data-testid="stBaseButton-segmented_controlActive"],
.st-key-tl_nav_shell button {
    background: transparent !important;
    border: 1px solid transparent !important;
    color: var(--ink-muted) !important;
    font-weight: 600 !important;
    border-radius: var(--radius-sm) !important;
    box-shadow: none !important;
}
.st-key-tl_nav_shell [data-testid="stBaseButton-segmented_controlActive"] {
    background: var(--bg-surface) !important;
    border: 1px solid var(--border-hairline) !important;
    color: #FFFFFF !important;
}
div.st-key-tl_nav_shell {
    border: none !important;
    background: transparent !important;
    padding: 0 !important;
}
.st-key-tl_nav_shell [data-testid="stButtonGroup"] {
    border: 1px solid var(--border-hairline);
    border-radius: var(--radius-md);
    padding: 0.2rem;
    background: rgba(30, 41, 59, 0.45);
    width: fit-content;
}

/* 5. Bordered containers: one hairline per boundary, no shadows, no blur */
[data-testid="stVerticalBlockBorderWrapper"] { background: transparent !important; }
div[data-testid="stVerticalBlockBorderWrapper"] > div,
[data-testid="stVerticalBlock"][class*="st-emotion"] {}
.stVerticalBlockBorderWrapper, [data-testid="stVerticalBlockBorderWrapper"] {
    border-color: var(--border-hairline) !important;
}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--bg-surface) !important;
    border-radius: var(--radius-md) !important;
}

/* KPI cards */
.tl-kpi {
    background: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-radius: var(--radius-md);
    padding: 0.95rem 1.1rem 0.9rem 1.1rem;
    min-height: 118px;
}
.tl-kpi-label {
    display: flex; justify-content: space-between; align-items: center; gap: 0.5rem;
    color: var(--ink-muted); font-size: 0.7rem; font-weight: 700;
    letter-spacing: 0.09em; text-transform: uppercase;
}
.tl-kpi-value {
    color: #FFFFFF; font-size: 1.9rem; font-weight: 800; line-height: 1.2; margin-top: 0.3rem;
}
.tl-kpi-value.tl-mint { color: var(--accent-mint); }
.tl-kpi-sub { color: var(--ink-muted); font-size: 0.8rem; margin-top: 0.15rem; }
.tl-badge {
    display: inline-block; padding: 0.1rem 0.45rem; border-radius: 5px;
    font-size: 0.65rem; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase;
}
.tl-badge.tl-flag { color: var(--status-warning); background: rgba(245, 158, 11, 0.14); border: 1px solid rgba(245, 158, 11, 0.35); }
.tl-badge.tl-ok { color: var(--accent-mint); background: rgba(52, 211, 153, 0.12); border: 1px solid rgba(52, 211, 153, 0.3); }
.tl-badge.tl-neutral { color: var(--ink-muted); background: rgba(148, 163, 184, 0.12); border: 1px solid var(--border-hairline); }
.tl-badge.tl-danger { color: var(--status-danger); background: rgba(248, 113, 113, 0.12); border: 1px solid rgba(248, 113, 113, 0.35); }

/* Rows inside panels (technician jobs, AR queue) */
.tl-row {
    display: flex; justify-content: space-between; align-items: center; gap: 0.75rem;
    padding: 0.6rem 0.8rem; border: 1px solid var(--border-hairline); border-radius: var(--radius-sm);
    background: rgba(15, 23, 42, 0.55); margin-bottom: 0.45rem;
}
.tl-row-title { color: var(--ink-primary); font-weight: 600; font-size: 0.92rem; }
.tl-row-sub { color: var(--ink-muted); font-size: 0.8rem; margin-top: 0.1rem; }
.tl-row-sub .tl-money { color: var(--status-warning); font-weight: 600; }
.tl-progress { display: flex; gap: 0.4rem; margin-top: 0.6rem; }
.tl-progress > div { flex: 1; }
.tl-progress-bar { height: 6px; border-radius: 3px; background: rgba(148, 163, 184, 0.25); }
.tl-progress-bar.tl-done { background: var(--accent-primary); }
.tl-progress-bar.tl-active { background: var(--accent-mint); }
.tl-progress-bar.tl-flag { background: var(--status-warning); }
.tl-progress-label { color: var(--ink-muted); font-size: 0.68rem; margin-top: 0.25rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* Hidden st.metric mirrors used by regression tests: keep values in the DOM, out of sight */
.st-key-tl_metric_mirror { position: absolute !important; width: 1px !important; height: 1px !important; overflow: hidden !important; clip: rect(0 0 0 0) !important; opacity: 0 !important; pointer-events: none !important; }

/* 6. Buttons */
.stButton > button, .stDownloadButton > button, [data-testid="stDownloadButton"] button,
[data-testid="stFormSubmitButton"] button {
    border-radius: var(--radius-sm) !important;
    font-weight: 600 !important;
    box-shadow: none !important;
    transition: background-color 0.15s ease, border-color 0.15s ease !important;
}
/* Secondary and download buttons: white ink on raised slate with a hairline border */
.stButton > button[kind="secondary"],
.stDownloadButton > button,
[data-testid="stDownloadButton"] button,
.stButton > button[data-testid="stBaseButton-secondary"],
button[data-testid="stBaseButton-secondary"] {
    background: var(--bg-surface) !important;
    background-image: none !important;
    color: #FFFFFF !important;
    border: 1px solid var(--border-hairline) !important;
}
.stButton > button[kind="secondary"] p, .stDownloadButton > button p,
[data-testid="stDownloadButton"] button p, button[data-testid="stBaseButton-secondary"] p,
.stDownloadButton > button span, [data-testid="stDownloadButton"] button * {
    color: #FFFFFF !important;
}
.stButton > button[kind="secondary"]:hover, .stDownloadButton > button:hover,
[data-testid="stDownloadButton"] button:hover, button[data-testid="stBaseButton-secondary"]:hover {
    border-color: rgba(255, 255, 255, 0.28) !important;
    background: #273449 !important;
}
/* Primary buttons: bold slate ink on emerald */
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"],
button[data-testid="stBaseButton-primary"], button[data-testid="stBaseButton-primaryFormSubmit"] {
    background: var(--accent-primary) !important;
    background-image: none !important;
    color: var(--accent-primary-ink) !important;
    border: 1px solid var(--accent-primary) !important;
    font-weight: 800 !important;
}
.stButton > button[kind="primary"] *, .stDownloadButton > button[kind="primary"] *,
button[data-testid="stBaseButton-primary"] * {
    color: var(--accent-primary-ink) !important;
    font-weight: 800 !important;
}
.stButton > button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover {
    background: #34D399 !important;
    border-color: #34D399 !important;
}
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible {
    outline: 2px solid var(--accent-mint) !important;
    outline-offset: 2px !important;
}

/* 7. Tabs */
.stTabs [data-baseweb="tab-list"] {
    background-color: transparent !important;
    border-bottom: 1px solid var(--border-hairline) !important;
    gap: 1.25rem !important;
}
.stTabs [data-baseweb="tab"] {
    background-color: transparent !important;
    color: var(--ink-muted) !important;
    font-weight: 600 !important;
    padding-bottom: 0.6rem !important;
}
.stTabs [aria-selected="true"] { color: #FFFFFF !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--accent-primary) !important; }
.stTabs [data-baseweb="tab-border"] { background-color: var(--border-hairline) !important; }

/* 8. Inputs */
.stTextArea textarea, .stTextInput input {
    background: var(--bg-canvas) !important;
    border: 1px solid var(--border-hairline) !important;
    color: var(--ink-primary) !important;
    border-radius: var(--radius-sm) !important;
}
.stTextArea textarea:focus, .stTextInput input:focus { border-color: var(--accent-primary) !important; box-shadow: none !important; }
[data-baseweb="select"] > div {
    background: var(--bg-canvas) !important;
    border-color: var(--border-hairline) !important;
    color: var(--ink-primary) !important;
}
[data-testid="stCheckbox"] label span, [data-testid="stToggle"] label { color: var(--ink-primary) !important; }

/* 9. Alerts: readable ink on slate, semantic left rule */
[data-testid="stAlert"] { border-radius: var(--radius-sm) !important; }
[data-testid="stAlert"] > div, [data-testid="stAlertContainer"] {
    background: var(--bg-surface) !important;
    color: var(--ink-primary) !important;
    border: 1px solid var(--border-hairline) !important;
    border-radius: var(--radius-sm) !important;
}
[data-testid="stAlert"] p { color: var(--ink-primary) !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) { border-left: 3px solid var(--ink-muted) !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) { border-left: 3px solid var(--status-warning) !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) { border-left: 3px solid var(--status-danger) !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) { border-left: 3px solid var(--accent-mint) !important; }

/* Charts scale with the container but stay a readable height */
[data-testid="stImage"] img, [data-testid="stImageContainer"] img {
    max-height: 380px !important;
    width: auto !important;
    max-width: 100% !important;
    object-fit: contain !important;
}

/* Dataframes */
[data-testid="stDataFrame"], [data-testid="stTable"] {
    border: 1px solid var(--border-hairline) !important;
    border-radius: var(--radius-sm) !important;
    box-shadow: none !important;
}

/* Expanders */
[data-testid="stExpander"] details {
    background: var(--bg-surface) !important;
    border: 1px solid var(--border-hairline) !important;
    border-radius: var(--radius-sm) !important;
}
[data-testid="stExpander"] summary { color: var(--ink-primary) !important; }

hr { border-color: var(--border-hairline) !important; }

/* Export footer */
.tl-export-label { color: var(--ink-muted); font-size: 0.75rem; letter-spacing: 0.08em; text-transform: uppercase; font-weight: 700; }
.tl-export-label strong { color: var(--ink-primary); }

/* 10. Mobile density */
@media (max-width: 640px) {
    .block-container { padding-left: 0.9rem !important; padding-right: 0.9rem !important; padding-top: 0.75rem !important; }
    .tl-brand-name { font-size: 1.15rem; }
    .tl-kpi { min-height: 0; padding: 0.75rem 0.85rem; }
    .tl-kpi-value { font-size: 1.5rem; }
    .st-key-tl_nav_shell [data-testid="stButtonGroup"] { width: 100%; }
    .st-key-tl_nav_shell [data-testid="stButtonGroup"] { flex-wrap: wrap; }
    .stTabs [data-baseweb="tab-list"] { gap: 0.75rem !important; overflow-x: auto; }
}

/* 11. Reduced motion */
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        transition: none !important;
        animation: none !important;
        scroll-behavior: auto !important;
    }
}
</style>
"""


def inject_premium_saas_styles() -> None:
    """Install the ThermalLedger Concept 3 tokens and component overrides."""
    st.markdown(THERMALLEDGER_CSS, unsafe_allow_html=True)
