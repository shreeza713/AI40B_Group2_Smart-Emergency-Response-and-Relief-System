"""Data models for ResponZa (raw SQL / file storage, plus metrics ORM)."""

from app.utils.db import Database
from app.models.metricsbase import MetricsBaseModel, db
from app.models.analysismodel import ReportAnalyzer
from app.models.cachedfacility import CachedFacilityModel
from app.models.emergency_report import EmergencyReport
from app.models.first_aid import FirstAidGuide
from app.models.guide import PreparednessGuide
from app.models.reportflag import ReportFlag
from app.models.reportmodel import ReportModel
from app.models.trackingmodel import TrackingModel
from app.models.usermodel import UserModel
from app.models.incident_type import IncidentType
from app.models.metricsmodel import MetricsModel
from app.models.region import Region
from app.models.Responsetimemetric import ResponseTimeMetric
# Uncomment only if you have app/models/incident.py
# from app.models.incident import Incident

# So code that expects "BaseModel" also works
BaseModel = MetricsBaseModel

__all__ = [
    "Database",
    "db",
    "BaseModel",
    "MetricsBaseModel",
    "CachedFacilityModel",
    "EmergencyReport",
    "FirstAidGuide",
    "PreparednessGuide",
    "Region",
    "ReportAnalyzer",
    "ReportFlag",
    "ReportModel",
    "ResponseTimeMetric",
    "TrackingModel",
    "UserModel",
]