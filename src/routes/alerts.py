"""Alerts page routes (/alerts)."""

from flask import Blueprint, render_template

alerts_bp = Blueprint("alerts", __name__, url_prefix="/alerts")


@alerts_bp.route("/", strict_slashes=False)
def index():
    return render_template("alerts.html", active_nav="alerts")
