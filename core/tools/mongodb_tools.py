"""MongoDB source adapter with explicit, validated snapshot provenance."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

from pymongo import MongoClient
from pymongo.errors import PyMongoError

from core.models.parts_schemas import (
    InventoryItem,
    Invoice,
    JobDocument,
    OperationsSnapshot,
    SourceProvenance,
)


class MongoDBTools:
    """Read an operations snapshot without substituting live failures as success."""

    def __init__(self, connection_string: str | None = None) -> None:
        self.connection_string = connection_string or os.getenv(
            "MONGO_URI", "mongodb://localhost:27017/"
        )

    def load_snapshot(self, mode: Literal["synthetic", "live"]) -> OperationsSnapshot:
        """Return either an explicitly selected fixture or a live Mongo snapshot.

        A live error returns an unavailable snapshot. It never returns fixture data
        while pretending that a Mongo read or synchronization succeeded.
        """
        if mode == "synthetic":
            return self._load_fixture()
        return self._load_live()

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

    # Transitional read helpers expose typed data only. They deliberately do
    # not turn unavailable live reads into fixture records.
    def get_upcoming_jobs(self, days: int = 14) -> list[JobDocument]:
        del days
        return self.load_snapshot("live").jobs

    def get_low_inventory(self, threshold_multiplier: float = 1.5) -> list[InventoryItem]:
        snapshot = self.load_snapshot("live")
        return [
            item
            for item in snapshot.inventory
            if item.quantity <= item.reorder_point * threshold_multiplier
        ]

    def get_overdue_invoices(self, days: int = 30) -> list[Invoice]:
        del days
        return [
            invoice
            for invoice in self.load_snapshot("live").invoices
            if invoice.days_overdue > 0 and invoice.status != "paid"
        ]


mongodb_tools = MongoDBTools()
