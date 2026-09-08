from pathlib import Path

from core.agents.specialists import SPECIALISTS


def test_split_package_is_the_canonical_specialist_location() -> None:
    assert Path("core/agents/specialists/__init__.py").exists()
    legacy = Path("core/agents/specialists.py").read_text(encoding="utf-8")
    assert "Deprecated legacy module" in legacy
    assert "class " not in legacy


def test_registry_contains_only_concrete_m0_specialists() -> None:
    expected = {"inventory_forecaster", "risk_assessor", "scheduler_optimizer", "ar_collector", "parts_availability_checker"}
    assert expected == set(SPECIALISTS)
    for specialist in SPECIALISTS.values():
        assert callable(specialist.execute)
