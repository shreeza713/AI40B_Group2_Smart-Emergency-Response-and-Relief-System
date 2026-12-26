"""Raw MySQL facade for response-time metric models."""

from .incident_type import IncidentType
from .metricsbase import MetricsBaseModel
from .region import Region
from .Responsetimemetric import (
    ResponseTimeMetric,
    ResponseTimeMetricModel,
    format_duration,
    parse_date,
    seed_reference_data,
)


class MetricsModel:
    @staticmethod
    def ensure_schema():
        return ResponseTimeMetric.ensure_schema()

    @staticmethod
    def create(region_id, incident_type_id, reported_at, responded_at=None):
        return ResponseTimeMetric.create(
            region_id,
            incident_type_id,
            reported_at,
            responded_at=responded_at,
        )

    @staticmethod
    def filtered(**filters):
        return ResponseTimeMetric.filtered(**filters)

    @staticmethod
    def list_detailed(**filters):
        return ResponseTimeMetric.list_detailed(**filters)

    @staticmethod
    def summarize(**filters):
        return ResponseTimeMetric.summarize(**filters)

    @staticmethod
    def empty_summary(group="day"):
        return ResponseTimeMetric.empty_summary(group)

    @staticmethod
    def seed_reference_data():
        return seed_reference_data()

    @staticmethod
    def format_duration(seconds):
        return format_duration(seconds)

    @staticmethod
    def parse_date(value):
        return parse_date(value)


__all__ = [
    "BaseModel",
    "MetricsBaseModel",
    "Region",
    "IncidentType",
    "ResponseTimeMetric",
    "ResponseTimeMetricModel",
    "MetricsModel",
    "format_duration",
    "parse_date",
    "seed_reference_data",
]

BaseModel = MetricsBaseModel