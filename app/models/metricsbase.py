"""Shared raw MySQL helpers for response-time metric models."""

from app.models.base_model import BaseModel
from app.utils.db import Database


class MetricsBaseModel(BaseModel):
    table_name = ""

    @property
    def table(self):
        return self.table_name

    @classmethod
    def all_by_name(cls):
        if not cls.table_name:
            raise ValueError("Metrics model is missing a table name.")
        return Database.fetch_all(
            f"SELECT * FROM `{cls.table_name}` ORDER BY name ASC, id ASC"
        )


BaseModel = MetricsBaseModel
