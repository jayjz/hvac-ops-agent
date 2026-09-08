import inspect

from core.agents.specialists import ARCollectorAgent, SPECIALISTS


def test_ar_collector_is_canonical_registry_implementation() -> None:
    assert SPECIALISTS["ar_collector"] is ARCollectorAgent


def test_ar_collector_has_no_delivery_side_effect_claims() -> None:
    source = inspect.getsource(ARCollectorAgent.execute)
    assert "read_only_proposals" in source
    assert "sent" not in source.lower()
