<<<<<<< HEAD
"""Alerts, Safety Check-in, Emergency Contacts, and History routes (/alerts)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.utils.safety_data import (
    add_emergency_contact,
    get_user_alerts_context,
    record_safe_checkin,
)

alerts_bp = Blueprint("alerts", __name__, url_prefix="/alerts")


@alerts_bp.route("/", strict_slashes=False)
def index():
    context = get_user_alerts_context()
    return render_template("alerts.html", active_nav="alerts", **context)


@alerts_bp.route("/mark-safe", methods=["POST"])
def mark_safe():
    region = request.form.get("region", "Kathmandu")
    record_safe_checkin(region)
    flash("You are safe! Your check-in has been recorded.", "success")
    return redirect(url_for("alerts.index"))


@alerts_bp.route("/add-contact", methods=["POST"])
def add_contact():
    ok, message = add_emergency_contact(
        request.form.get("name", ""),
        request.form.get("phone", ""),
        request.form.get("relationship", ""),
    )
    flash(message, "success" if ok else "error")
    return redirect(url_for("alerts.index"))


@alerts_bp.route("/history")
def history():
    context = get_user_alerts_context()
    return render_template(
        "history.html",
        active_nav="alerts",
        checkins=context["checkins"],
    )
=======
"""Route paths for alerts and safety check-ins (/alerts)."""

from app.controllers.alertscontroller import (
    AddContactView,
    AlertsView,
    HistoryView,
    MarkSafeView,
    NotificationsView,
)
from app.routes.base import RouteGroup


class AlertsRoutes(RouteGroup):
    name = "alerts"
    routes = (
        ("/alerts", AlertsView, "index"),
        ("/alerts/mark-safe", MarkSafeView, "mark_safe"),
        ("/alerts/add-contact", AddContactView, "add_contact"),
        ("/alerts/notifications", NotificationsView, "notifications"),
        ("/alerts/history", HistoryView, "history"),
    )


alerts_bp = AlertsRoutes(__name__).blueprint
>>>>>>> origin/main
