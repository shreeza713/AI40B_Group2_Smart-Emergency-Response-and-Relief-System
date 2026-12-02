"""Core navigation blueprints for ResponZa workspace sections."""

from flask import Blueprint, render_template

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
@main_bp.route("/dashboard")
def dashboard():
    return render_template("pages/dashboard.html", active_nav="dashboard")


@main_bp.route("/report")
def report():
    return render_template("pages/report.html", active_nav="report")


@main_bp.route("/map")
def live_map():
    return render_template("pages/map.html", active_nav="map")


@main_bp.route("/incidents")
def incidents():
    return render_template("pages/incidents.html", active_nav="incidents")


@main_bp.route("/alerts")
def alerts():
    return render_template("pages/alerts.html", active_nav="alerts")


@main_bp.route("/admin")
def admin():
    return render_template("pages/admin.html", active_nav="admin")
