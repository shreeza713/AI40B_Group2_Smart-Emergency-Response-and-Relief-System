"""Region model used by the response-time metrics feature."""

from .metricsbase import BaseModel, db


class Region(BaseModel):
    __tablename__ = "regions"

    name = db.Column(db.String(120), unique=True, nullable=False)

    metrics = db.relationship(
        "ResponseTimeMetric",
        back_populates="region",
        cascade="all, delete-orphan",
    )
