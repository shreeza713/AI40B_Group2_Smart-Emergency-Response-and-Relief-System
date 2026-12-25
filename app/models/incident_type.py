"""Incident type model used by the response-time metrics feature."""

from .metricsbase import BaseModel, db


class IncidentType(BaseModel):
    __tablename__ = "incident_types"

    name = db.Column(db.String(80), unique=True, nullable=False)

    metrics = db.relationship(
        "ResponseTimeMetric",
        back_populates="incident_type",
        cascade="all, delete-orphan",
    )
