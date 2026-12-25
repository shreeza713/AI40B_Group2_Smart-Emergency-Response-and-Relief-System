from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class MetricsBaseModel(db.Model):
    __abstract__ = True

    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    @classmethod
    def all_by_name(cls):
        return db.session.scalars(db.select(cls).order_by(cls.name)).all()