"""Negative-control tests: dispatch rendering must survive risk items that omit 'severity' and 'score'."""

import logging
import os

import pandas as pd
from streamlit.testing.v1 import AppTest

from ui.charts import RiskFrameDefaults, build_risk_chart_png

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")

RAW_RISK_WITHOUT_RANKING = {
    "risk": "Part requirements are unknown for scheduled jobs",
    "probability": 1.0,
    "impact": 0.8,
    "category": "Data quality",
}


def _run_app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=120)
    at.run()
    return at


def _execute_dispatch(at: AppTest) -> AppTest:
    buttons = [b for b in at.button if b.label == "Execute Multi-Agent Dispatch"]
    assert buttons, "Execute Multi-Agent Dispatch button not found"
    return buttons[0].click().run()


def test_synthetic_dispatch_risk_items_omit_severity_and_score() -> None:
    """Precondition for the negative control: synthetic risk items really lack the ranked fields."""
    at = _execute_dispatch(_run_app())
    risks = at.session_state["pm_result"]["risk_register"]
    assert risks, "synthetic dispatch produced no risk items"
    assert all("severity" not in risk and "score" not in risk for risk in risks)


def test_dispatch_renders_when_risk_items_omit_severity_and_score(caplog) -> None:
    with caplog.at_level(logging.ERROR):
        at = _execute_dispatch(_run_app())
    assert not at.exception, [str(e.value) for e in at.exception]
    # The label is now a styled kicker in the redesigned header area, not an st.title.
    assert any("Dispatch Baseline Engine" in v for v in [t.value for t in at.title] + [m.value for m in at.markdown])
    metrics = {m.label: m.value for m in at.metric}
    assert "High Risks" in metrics
    assert "Risk chart generation failed" not in caplog.text


def test_technician_and_ar_views_render_after_synthetic_dispatch() -> None:
    at = _execute_dispatch(_run_app())
    # Navigation moved from the sidebar radio to the horizontal top segmented control.
    for nav, title in (("Technician Field View", "Technician Field View"), ("Financial Ops (AR)", "AR Follow-up Queue")):
        at.segmented_control(key="tl_nav").set_value(nav).run()
        assert not at.exception, (nav, [str(e.value) for e in at.exception])
        assert title in [t.value for t in at.title]


def test_risk_chart_builds_png_when_score_is_missing() -> None:
    png = build_risk_chart_png(pd.DataFrame([RAW_RISK_WITHOUT_RANKING]))
    assert png is not None and png.startswith(b"\x89PNG")


def test_risk_frame_defaults_fill_missing_and_null_values() -> None:
    missing = pd.DataFrame([RAW_RISK_WITHOUT_RANKING])
    assert list(RiskFrameDefaults.with_score(missing)["score"]) == [RiskFrameDefaults.DEFAULT_SCORE]
    assert list(RiskFrameDefaults.with_severity(missing)["severity"]) == [RiskFrameDefaults.DEFAULT_SEVERITY]
    assert "score" not in missing.columns and "severity" not in missing.columns

    present = pd.DataFrame([{"risk": "a", "score": 0.5, "severity": "High"}, {"risk": "b", "score": None, "severity": None}])
    assert list(RiskFrameDefaults.with_score(present)["score"]) == [0.5, RiskFrameDefaults.DEFAULT_SCORE]
    assert list(RiskFrameDefaults.with_severity(present)["severity"]) == ["High", RiskFrameDefaults.DEFAULT_SEVERITY]


def test_missing_score_and_severity_are_filled_from_dispatch_baseline() -> None:
    raw = pd.DataFrame([RAW_RISK_WITHOUT_RANKING])
    baseline = [{**RAW_RISK_WITHOUT_RANKING, "score": 0.87, "severity": "High"}]
    filled = RiskFrameDefaults.fill_from_baseline(raw, baseline)
    assert list(filled["score"]) == [0.87]
    assert list(filled["severity"]) == ["High"]

    unmatched = RiskFrameDefaults.fill_from_baseline(raw, [{"risk": "other", "score": 0.1, "severity": "Low"}])
    unmatched = RiskFrameDefaults.with_severity(RiskFrameDefaults.with_score(unmatched))
    assert list(unmatched["score"]) == [RiskFrameDefaults.DEFAULT_SCORE]
    assert list(unmatched["severity"]) == [RiskFrameDefaults.DEFAULT_SEVERITY]


def test_synthetic_dispatch_shows_ranked_high_risk_count(caplog) -> None:
    with caplog.at_level(logging.ERROR):
        at = _execute_dispatch(_run_app())
    assert not at.exception, [str(e.value) for e in at.exception]
    baseline_risks = at.session_state["pm_result"]["dispatch_baseline"]["risk_register"]
    expected_high = sum(1 for risk in baseline_risks if risk.get("severity") == "High")
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["High Risks"] == str(expected_high)
    assert "Risk chart generation failed" not in caplog.text
