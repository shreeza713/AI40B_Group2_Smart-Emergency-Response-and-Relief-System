"""Incident type lookup model for response-time metrics."""

from app.models.metricsbase import MetricsBaseModel
from app.utils.db import Database


class IncidentType(MetricsBaseModel):
    table_name = "incident_types"

    @classmethod
    def create(cls, name):
        cleaned = (name or "").strip()
        if not cleaned:
            raise ValueError("Incident type name is required.")

        existing = Database.fetch_one(
            "SELECT id FROM incident_types WHERE name = %s",
            (cleaned,),
        )
        if existing:
            return existing["id"]

        return Database.insert(
            "INSERT INTO incident_types (name) VALUES (%s)",
            (cleaned,),
        )
