"""Predictive risk score endpoints (Story 8.5, Relief Planner).

Merged from api_predictive.py and api_risk_scores.py into one file.
Kept the /api/predictive-risk URL prefix so the old predictive-risk
endpoints still work.
"""

from flask import Blueprint, jsonify

from app.controllers.rolecontroller import _risk_scores

bp = Blueprint("api_risk_scores", __name__, url_prefix="/api/predictive-risk")


@bp.route("/risk-scores.json")
def risk_scores_json():
    regions, weather_is_live = _risk_scores()
    return jsonify({
        "regions": [
            {
                "key": item.key,
                "name": item.name,
                "score": item.score,
                "level": item.level,
                "historical_score": item.historical_score,
                "weather_score": item.weather_score,
                "incidents": item.incidents,
                "weather_label": item.weather_label,
                "rain": item.rain,
                "wind": item.wind,
                "action": item.action,
                "resources": item.resources,
                "x": item.x,
                "y": item.y,
            }
            for item in regions
        ],
        "weather_is_live": weather_is_live,
    })


@bp.route("/refresh")
def refresh_scores():
    return risk_scores_json()
