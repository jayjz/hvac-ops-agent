"""Canonical boundary contracts for the M0 deterministic operations path."""

from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, Field, field_validator, model_validator

RecordT = TypeVar("RecordT")


class SourceProvenance(BaseModel):
    """Describes where a snapshot came from; it is not a business outcome."""

    mode: Literal["synthetic", "live"]
    status: Literal["available", "synthetic", "unavailable"]
    source: str
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    error: str | None = None


class PartRequirement(BaseModel):
    sku: str
    quantity: int = Field(gt=0)

    @field_validator("sku")
    @classmethod
    def uppercase_sku(cls, value: str) -> str:
        return value.upper()


class InventoryItem(BaseModel):
    sku: str
    name: str
    quantity: int = Field(ge=0)
    reorder_point: int = Field(ge=0)
    unit_cost: float | None = Field(default=None, ge=0)
    category: str

    @field_validator("sku")
    @classmethod
    def uppercase_sku(cls, value: str) -> str:
        return value.upper()


class JobDocument(BaseModel):
    job_id: str
    job_type: str
    customer_name: str
    scheduled_date: str
    status: Literal["scheduled", "confirmed", "in_progress", "completed"]
    estimated_hours: float = Field(ge=0)
    required_parts: list[PartRequirement] = Field(default_factory=list)
    customer_id: str | None = None
    urgency: float | None = None


class Invoice(BaseModel):
    invoice_id: str
    customer_name: str
    amount: float = Field(ge=0)
    days_overdue: int = Field(ge=0)
    status: Literal["sent", "overdue", "pending", "paid"]


class OperationsSnapshot(BaseModel):
    inventory: list[InventoryItem] = Field(default_factory=list)
    jobs: list[JobDocument] = Field(default_factory=list)
    invoices: list[Invoice] = Field(default_factory=list)
    provenance: SourceProvenance

    @model_validator(mode="after")
    def reject_duplicate_inventory_skus(self) -> "OperationsSnapshot":
        skus = [item.sku for item in self.inventory]
        duplicates = sorted({sku for sku in skus if skus.count(sku) > 1})
        if duplicates:
            raise ValueError(
                "duplicate inventory SKU records are ambiguous without location semantics: "
                + ", ".join(duplicates)
            )
        return self


@dataclass(frozen=True)
class SourceReadResult(Generic[RecordT]):
    """A transitional adapter result that preserves source status and query data."""

    records: list[RecordT]
    provenance: SourceProvenance
    query: dict[str, Any]


class ReorderRecommendation(BaseModel):
    sku: str
    quantity: int = Field(gt=0)
    reason: str
    priority: Literal["high", "medium", "low"]
    estimated_cost: float | None = Field(default=None, ge=0)


class PartsAvailabilityResult(BaseModel):
    readiness_status: Literal["ready", "blocked", "unknown"]
    checks: list[dict[str, Any]] = Field(default_factory=list)
    recommendations: list[ReorderRecommendation] = Field(default_factory=list)
    provenance: SourceProvenance


# Compatibility aliases retained for import stability while the package is the
# only supported specialist implementation.
JobPartsRequest = PartRequirement
PartsAvailabilityRequest = PartRequirement
PartCheckResult = PartsAvailabilityResult
RequiredPart = PartRequirement

__all__ = [
    "InventoryItem",
    "Invoice",
    "JobDocument",
    "JobPartsRequest",
    "OperationsSnapshot",
    "PartCheckResult",
    "PartRequirement",
    "PartsAvailabilityRequest",
    "PartsAvailabilityResult",
    "ReorderRecommendation",
    "RequiredPart",
    "SourceReadResult",
    "SourceProvenance",
]
