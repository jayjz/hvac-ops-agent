"""Core models for hvac-ops-agent.

Exports Pydantic schema contracts following Clean Architecture.
Phase 3: Parts schemas grounded for Mongo + dashboard.
"""
from .parts_schemas import (
    InventoryItem,
    Invoice,
    JobDocument,
    OperationsSnapshot,
    PartRequirement,
    RequiredPart,
    PartsAvailabilityRequest,
    PartCheckResult,
    PartsAvailabilityResult,
    JobPartsRequest,
    ReorderRecommendation,
    SourceProvenance,
    SourceReadResult,
)

__all__ = [
    "RequiredPart",
    "PartRequirement",
    "InventoryItem",
    "Invoice",
    "JobDocument",
    "OperationsSnapshot",
    "PartsAvailabilityRequest",
    "PartCheckResult",
    "PartsAvailabilityResult",
    "JobPartsRequest",
    "ReorderRecommendation",
    "SourceProvenance",
    "SourceReadResult",
]
