"""MongoDB source adapter with explicit, validated snapshot provenance."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from core.models.parts_schemas import (
    InventoryItem,
    Invoice,
    JobDocument,
    OperationsSnapshot,
    SourceReadResult,
    SourceProvenance,
)


class MongoDBTools:
    """Read an operations snapshot without substituting live failures as success."""

    def __init__(self, connection_string: str | None = None) -> None:
        self.connection_string = connection_string or os.getenv(
            "MONGO_URI", "mongodb://localhost:27017/"
        )

    def load_snapshot(self, mode: str) -> OperationsSnapshot:
        """Return either an explicitly selected fixture or a live Mongo snapshot.

        A live error returns an unavailable snapshot. It never returns fixture data
        while pretending that a Mongo read or synchronization succeeded.
        """
        if mode == "synthetic":
            return self._load_fixture()
        if mode == "live":
            return self._load_live()
        raise ValueError("mode must be 'synthetic' or 'live'")

    def _load_fixture(self) -> OperationsSnapshot:
        fixture = Path("memory") / "demo_data.json"
        try:
            data = json.loads(fixture.read_text(encoding="utf-8"))
            return OperationsSnapshot(
                inventory=data.get("inventory", []),
                jobs=data.get("jobs", []),
                invoices=data.get("invoices", []),
                provenance=SourceProvenance(
                    mode="synthetic",
                    status="synthetic",
                    source=str(fixture),
                ),
            )
        except (OSError, ValueError) as exc:
            return OperationsSnapshot(
                provenance=SourceProvenance(
                    mode="synthetic",
                    status="unavailable",
                    source=str(fixture),
                    error=str(exc),
                )
            )

    def _load_live(self) -> OperationsSnapshot:
        client: MongoClient | None = None
        try:
            client = MongoClient(
                self.connection_string,
                serverSelectionTimeoutMS=3000,
                connectTimeoutMS=3000,
            )
            client.admin.command("ping")
            database = client["hvac_ops"]
            return OperationsSnapshot(
                inventory=list(database["inventory"].find({}, {"_id": 0})),
                jobs=list(database["jobs"].find({}, {"_id": 0})),
                invoices=list(database["invoices"].find({}, {"_id": 0})),
                provenance=SourceProvenance(
                    mode="live", status="available", source="mongodb://hvac_ops"
                ),
            )
        except (PyMongoError, ValueError) as exc:
            return OperationsSnapshot(
                provenance=SourceProvenance(
                    mode="live",
                    status="unavailable",
                    source="mongodb://hvac_ops",
                    error=str(exc),
                )
            )
        finally:
            if client is not None:
                client.close()

    # Transitional helpers retain their query and source state. Callers must
    # inspect provenance instead of treating an empty list as a successful read.
    def get_upcoming_jobs(self, days: int = 14) -> SourceReadResult[JobDocument]:
        if days < 0:
            raise ValueError("days must be non-negative")
        snapshot = self.load_snapshot("live")
        cutoff = datetime.now(timezone.utc) + timedelta(days=days)
        try:
            jobs = [
                job
                for job in snapshot.jobs
                if _parse_scheduled_date(job.scheduled_date) <= cutoff
            ]
        except ValueError as exc:
            return SourceReadResult(
                records=[],
                provenance=snapshot.provenance.model_copy(
                    update={"status": "unavailable", "error": f"Invalid scheduled_date: {exc}"}
                ),
                query={"days": days, "cutoff": cutoff.isoformat()},
            )
        return SourceReadResult(
            records=jobs,
            provenance=snapshot.provenance,
            query={"days": days, "cutoff": cutoff.isoformat()},
        )

    def get_low_inventory(
        self, threshold_multiplier: float = 1.5
    ) -> SourceReadResult[InventoryItem]:
        if threshold_multiplier < 0:
            raise ValueError("threshold_multiplier must be non-negative")
        snapshot = self.load_snapshot("live")
        records = [
            item for item in snapshot.inventory if item.quantity <= item.reorder_point * threshold_multiplier
        ]
        return SourceReadResult(
            records=records,
            provenance=snapshot.provenance,
            query={"threshold_multiplier": threshold_multiplier},
        )

    def get_overdue_invoices(self, days: int = 30) -> SourceReadResult[Invoice]:
        if days < 0:
            raise ValueError("days must be non-negative")
        snapshot = self.load_snapshot("live")
        records = [
            invoice
            for invoice in snapshot.invoices
            if invoice.days_overdue >= days and invoice.status != "paid"
        ]
        return SourceReadResult(
            records=records,
            provenance=snapshot.provenance,
            query={"minimum_days_overdue": days},
        )


def _parse_scheduled_date(value: str) -> datetime:
    """Normalize fixture and Mongo ISO timestamps for the transitional query."""
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)


mongodb_tools = MongoDBTools()
