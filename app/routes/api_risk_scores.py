"""Predictive risk score endpoints (Story 8.5, Relief Planner).

Merged from api_predictive.py and api_risk_scores.py into one file.
Kept the /api/predictive-risk URL prefix so the old predictive-risk
endpoints still work.
"""

from flask import Blueprint, jsonify

from app.controllers.risk_scorescontroller import RiskScoresController

bp = Blueprint("api_risk_scores", __name__, url_prefix="/api/predictive-risk")


@bp.route("/risk-scores.json")
def risk_scores_json():
    return jsonify(RiskScoresController.payload())


@bp.route("/refresh")
def refresh_scores():
    return risk_scores_json()
