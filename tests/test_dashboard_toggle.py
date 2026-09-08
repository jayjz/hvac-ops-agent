from pathlib import Path

def test_synthetic_controller_uses_orchestrator_not_static_result() -> None:
    source = Path("utils/engine.py").read_text(encoding="utf-8")
    assert "run_pm_job" in source
    assert "_build_synthetic_result" not in source
    assert 'source_mode = "live" if live_mongo else "synthetic"' in source
