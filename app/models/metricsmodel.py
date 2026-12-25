"""Compatibility layer for the response-time metrics models.

The ORM models live in ``region.py``, ``incident_type.py`` and
``Responsetimemetric.py``.  This module re-exports them together and provides
a small ``MetricsModel`` facade with the query helpers used by the dashboard.
"""

from .metricsbase import BaseModel, db
from .incident_type import IncidentType
from .region import Region
from .Responsetimemetric import (
    ResponseTimeMetric,
    ResponseTimeMetricModel,
    format_duration,
    parse_date,
    seed_reference_data,
)


class MetricsModel:
    """Facade around response-time aggregation queries."""

    @staticmethod
    def filtered(**filters):
        return ResponseTimeMetric.filtered(**filters)

    @staticmethod
    def summarize(**filters):
        return ResponseTimeMetric.summarize(**filters)

    @staticmethod
    def seed_reference_data():
        return seed_reference_data()


__all__ = [
    "BaseModel",
    "db",
    "Region",
    "IncidentType",
    "ResponseTimeMetric",
    "ResponseTimeMetricModel",
    "MetricsModel",
    "format_duration",
    "parse_date",
    "seed_reference_data",
]
