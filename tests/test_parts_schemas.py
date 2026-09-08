import pytest
from pydantic import ValidationError

from core.models.parts_schemas import OperationsSnapshot, PartRequirement, SourceProvenance


def test_part_requirement_requires_a_positive_quantity() -> None:
    assert PartRequirement(sku="filter-01", quantity=2).sku == "FILTER-01"
    with pytest.raises(ValidationError):
        PartRequirement(sku="FILTER-01", quantity=0)


def test_snapshot_requires_explicit_provenance() -> None:
    with pytest.raises(ValidationError):
        OperationsSnapshot.model_validate({})

    snapshot = OperationsSnapshot(
        provenance=SourceProvenance(mode="live", status="unavailable", source="mongodb", error="offline")
    )
    assert snapshot.provenance.status == "unavailable"
