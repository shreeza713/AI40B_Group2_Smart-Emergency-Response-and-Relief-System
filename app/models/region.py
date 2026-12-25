"""Region lookup model for response-time metrics."""

from app.models.metricsbase import MetricsBaseModel
from app.utils.db import Database


class Region(MetricsBaseModel):
    table_name = "regions"

    @classmethod
    def create(cls, name):
        cleaned = (name or "").strip()
        if not cleaned:
            raise ValueError("Region name is required.")

        existing = Database.fetch_one(
            "SELECT id FROM regions WHERE name = %s",
            (cleaned,),
        )
        if existing:
            return existing["id"]

        return Database.insert(
            "INSERT INTO regions (name) VALUES (%s)",
            (cleaned,),
        )
