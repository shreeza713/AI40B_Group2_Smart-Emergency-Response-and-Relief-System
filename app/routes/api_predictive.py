"""Predictive risk score endpoints (Story 8.5, Relief Planner)."""

from flask import Blueprint, jsonify

from app.controllers.risk_scorescontroller import RiskScoresController

bp = Blueprint("api_predictive", __name__, url_prefix="/api/predictive")


@bp.route("/risk-scores.json")
def risk_scores_json():
    return jsonify(RiskScoresController.payload())


@bp.route("/refresh")
def refresh_scores():
    return risk_scores_json()
