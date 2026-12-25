"""ThermalLedger Concept 3 UI: baseline data, provenance, live Mongo gate, technician jobs, fallbacks."""

import os

from streamlit.testing.v1 import AppTest

from ui.view_model import BaselineView, FixtureData, LiveMongoGate, ProvenanceBadge

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


def _run_app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=120)
    at.run()
    return at


def _execute(at: AppTest) -> AppTest:
    buttons = [b for b in at.button if b.label == "Execute Multi-Agent Dispatch"]
    assert buttons, "Execute Multi-Agent Dispatch button not found"
    return buttons[0].click().run()


def _markdown(at: AppTest) -> str:
    return "\n".join(m.value for m in at.markdown)


def _navigate(at: AppTest, nav: str) -> AppTest:
    return at.segmented_control(key="tl_nav").set_value(nav).run()


def test_no_sidebar_navigation_and_top_nav_present() -> None:
    at = _run_app()
    assert not at.exception, [str(e.value) for e in at.exception]
    assert len(at.sidebar.radio) == 0
    nav = at.segmented_control(key="tl_nav")
    assert list(nav.options) == ["Dispatch Workspace", "Technician Field View", "Financial Ops (AR)"]


def test_overview_and_requirements_use_dispatch_baseline() -> None:
    at = _execute(_run_app())
    assert not at.exception, [str(e.value) for e in at.exception]
    result = at.session_state["pm_result"]
    summary = result["dispatch_baseline"]["summary"]
    md = _markdown(at)
    assert "No summary provided." not in md
    assert f'<div class="tl-kpi-value">{summary["requirements_count"]}</div>' in md
    assert f'{summary["planned_duration_days"]:.1f} Days' in md
    assert f'Requirements ({len(result["dispatch_baseline"]["requirements_register"])})' in [t.label for t in at.tabs]
    assert "No requirements found." not in [w.value for w in at.warning]
    assert len(at.dataframe) >= 1


def test_provenance_badge_reflects_synthetic_source() -> None:
    at = _execute(_run_app())
    md = _markdown(at)
    assert "SYNTHETIC MODE" in md
    assert "demo_data.json" in md
    assert at.session_state["pm_result"]["source_provenance"]["status"] == "synthetic"


def test_live_mongo_toggle_is_locked_by_default(monkeypatch) -> None:
    monkeypatch.delenv("THERMALLEDGER_ENABLE_LIVE_MONGO", raising=False)
    at = _run_app()
    assert len(at.toggle) == 0, "Live Mongo toggle must be hidden unless the env flag is set"
    assert "Live Mongo locked" in _markdown(at)


def test_live_mongo_unavailable_shows_explicit_warning(monkeypatch) -> None:
    """Negative control A: live Mongo enabled via env flag, no database on localhost:27017."""
    monkeypatch.setenv("THERMALLEDGER_ENABLE_LIVE_MONGO", "1")
    at = _run_app()
    assert len(at.toggle) == 1
    at.toggle[0].set_value(True).run()
    at = _execute(at)
    assert not at.exception, [str(e.value) for e in at.exception]
    provenance = at.session_state["pm_result"]["source_provenance"]
    assert provenance["mode"] == "live"
    assert provenance["status"] == "unavailable"
    md = _markdown(at)
    assert "LIVE SOURCE UNAVAILABLE" in md
    assert "SYNTHETIC MODE" not in md
    errors = " ".join(e.value for e in at.error)
    assert "Live Mongo source unavailable" in errors
    assert "No synthetic fixture data was substituted" in errors


def test_technician_view_lists_assigned_fixture_jobs_and_baseline_severity() -> None:
    at = _execute(_run_app())
    at = _navigate(at, "Technician Field View")
    assert not at.exception, [str(e.value) for e in at.exception]
    fixture = FixtureData.load()
    infos = " ".join(i.value for i in at.info)
    techs_with_jobs = [
        t["id"] for t in FixtureData.technicians(fixture) if FixtureData.jobs_for_technician(fixture, t["id"])
    ]
    assert techs_with_jobs
    checked = 0
    for tech_id in techs_with_jobs[:3]:
        at.selectbox(key="tl_field_tech").set_value(tech_id).run()
        assert not at.exception, [str(e.value) for e in at.exception]
        md = _markdown(at)
        for job in FixtureData.jobs_for_technician(fixture, tech_id):
            assert job["job_id"] in md
            assert FixtureData.job_status_label(job) in md
        assert "No tasks scheduled" not in " ".join(i.value for i in at.info)
        assert "Ready for Execution" not in md
        checked += 1
    assert checked >= 2
    md = _markdown(at)
    baseline_risks = at.session_state["pm_result"]["dispatch_baseline"]["risk_register"]
    assert any(r.get("severity") == "High" for r in baseline_risks)
    assert ">HIGH<" in md
    assert "No tasks scheduled" not in infos


def test_ar_view_lists_baseline_queue_and_records_decisions() -> None:
    at = _execute(_run_app())
    at = _navigate(at, "Financial Ops (AR)")
    assert not at.exception, [str(e.value) for e in at.exception]
    queue = at.session_state["pm_result"]["dispatch_baseline"]["ar_follow_up_queue"]
    md = _markdown(at)
    assert f"{len(queue)} overdue" in md
    for row in queue:
        assert row["invoice_id"] in md
    approve = [b for b in at.button if b.label == "Approve"]
    reject = [b for b in at.button if b.label == "Reject"]
    assert approve and reject
    approve[0].click().run()
    assert not at.exception, [str(e.value) for e in at.exception]
    assert "Approved" in _markdown(at)
    reject = [b for b in at.button if b.label == "Reject"]
    reject[0].click().run()
    assert not at.exception, [str(e.value) for e in at.exception]
    assert "Rejected" in _markdown(at)


def test_missing_baseline_fields_render_unknown_without_keyerror() -> None:
    """Negative control B: missing summary, severity, status, and provenance keys."""
    empty: dict = {"dispatch_baseline": {}}
    assert BaselineView.requirements_count(empty) == "Unknown"
    assert BaselineView.high_risk_count(empty) == "Unknown"
    assert BaselineView.planned_duration_label(empty) == "Unknown"
    assert BaselineView.exposed_capital(empty) is None
    assert BaselineView.money_label(None) == "Unknown"
    assert BaselineView.requirements(empty) == []
    assert BaselineView.ar_queue(empty) == []
    assert BaselineView.summary_text(empty) == "No summary available for this baseline."
    assert BaselineView.readiness_label({}) == "Unknown"
    assert BaselineView.risk_severity({"risk": "no severity"}) == "Unknown"
    assert BaselineView.days_overdue_label({}) == "days overdue unknown"
    assert FixtureData.job_status_label({"job_id": "JOB-X"}) == "Unknown"
    assert ProvenanceBadge.describe({"dispatch_baseline": {}})["label"] == "SOURCE UNKNOWN"


def test_app_survives_result_with_missing_baseline_fields() -> None:
    at = _run_app()
    at.session_state["pm_result"] = {
        "dispatch_baseline": {
            "risk_register": [{"risk": "Risk without severity"}],
            "ar_follow_up_queue": [{"invoice_id": "INV-X"}],
        },
        "risk_register": [{"risk": "Risk without severity"}],
        "execution_plan": [],
    }
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]
    md = _markdown(at)
    assert "Unknown" in md
    assert "SOURCE UNKNOWN" in md
    for nav in ("Technician Field View", "Financial Ops (AR)"):
        at = _navigate(at, nav)
        assert not at.exception, (nav, [str(e.value) for e in at.exception])


def test_live_mongo_gate_defaults_off() -> None:
    assert LiveMongoGate.enabled({}) is False
    assert LiveMongoGate.enabled({"THERMALLEDGER_ENABLE_LIVE_MONGO": "0"}) is False
    assert LiveMongoGate.enabled({"THERMALLEDGER_ENABLE_LIVE_MONGO": "1"}) is True
