"""Predictive disaster risk score controllers (Story 8.5, Relief Planner).

Provides the role page (/workspace/risk-scores) and the JSON endpoints under
/api/predictive-risk and /api/predictive.  All scoring logic lives in
``app.models.disasterriskmodel.DisasterRiskModel``.
"""

from flask import render_template, session
from flask.views import MethodView

from app.models.disasterriskmodel import DisasterRiskModel
from app.utils.auth_guards import login_required, role_feature_required


def _base_template():
    role = (session.get("user_role") or "").lower()
    return "admin_base.html" if role == "admin" else "base.html"


class RiskScoresController:
    """Shared read logic for the risk score page and JSON endpoints."""

    @staticmethod
    def load_scores():
        """Return (regions, weather_is_live)."""
        return DisasterRiskModel.score_regions()

    @classmethod
    def summary(cls):
        """Return the score list with page summary values."""
        regions, weather_is_live = cls.load_scores()
        summary = DisasterRiskModel.summarize(regions)
        summary["regions"] = regions
        summary["weather_is_live"] = weather_is_live
        summary["updated_at"] = DisasterRiskModel.latest_update_label()
        return summary

    @classmethod
    def payload(cls):
        """Return the JSON payload for the risk score endpoints."""
        regions, weather_is_live = cls.load_scores()
        return {
            "regions": [
                {
                    "key": item["key"],
                    "name": item["name"],
                    "score": item["score"],
                    "level": item["level"],
                    "historical_score": item["historical_score"],
                    "weather_score": item["weather_score"],
                    "incidents": item["incidents"],
                    "weather_label": item["weather_label"],
                    "rain": item["rain"],
                    "wind": item["wind"],
                    "action": item["action"],
                    "resources": item["resources"],
                    "x": item["x"],
                    "y": item["y"],
                }
                for item in regions
            ],
            "weather_is_live": weather_is_live,
        }


class RiskScoresView(MethodView):
    """Predictive disaster risk scores (User Story 8.5, Relief Planner)."""

    decorators = [login_required, role_feature_required("predictive_risk")]

    def get(self):
        context = RiskScoresController.summary()
        return render_template(
            "role_risk_scores.html",
            active_nav="risk_scores",
            base_template=_base_template(),
            **context,
        )
