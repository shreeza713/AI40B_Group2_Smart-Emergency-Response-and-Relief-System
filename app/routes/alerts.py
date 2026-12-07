
"""Routes for alerts and safety check-ins."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.utils.heatmap import build_alerts_view
from app.utils.safety_data import (
    add_emergency_contact,
    get_user_alerts_context,
    record_safe_checkin,
)

from app.controllers.alertscontroller import (
    AddContactView,
    AlertsView,
    HistoryView,
    MarkSafeView,
    NotificationsView,
)

from app.routes.base import RouteGroup


# Direct Flask routes
alerts_bp = Blueprint("alerts", __name__)


@alerts_bp.route("/alerts")
def index():
    disaster_type = request.args.get("type", "all")
    frame = request.args.get("frame", "5")
    near_zone_id = request.args.get("near", "thamel")

    context = build_alerts_view(
        disaster_type=disaster_type,
        frame=frame,
        near_zone_id=near_zone_id,
    )

    context["active_nav"] = "alerts"
    context["active_page"] = "alerts"

    return render_template("heatmap.html", **context)


@alerts_bp.route("/alerts/mark-safe", methods=["POST"])
def mark_safe():
    region = request.form.get("region", "Kathmandu")
    record_safe_checkin(region)

    flash("You are safe! Your check-in has been recorded.", "success")

    return redirect(url_for("report.index"))


@alerts_bp.route("/alerts/add-contact", methods=["POST"])
def add_contact():
    ok, message = add_emergency_contact(
        request.form.get("name", ""),
        request.form.get("phone", ""),
        request.form.get("relationship", ""),
    )

    flash(message, "success" if ok else "error")

    return redirect(url_for("alerts.index"))


@alerts_bp.route("/alerts/history")
def history():
    context = get_user_alerts_context()

    return render_template(
        "history.html",
        active_nav="alerts",
        checkins=context["checkins"],
    )


# Controller-based routes
class AlertsRoutes(RouteGroup):
    name = "alerts"
    routes = (
        ("/alerts/controller", AlertsView, "controller_index"),
        ("/alerts/controller/mark-safe", MarkSafeView, "controller_mark_safe"),
        ("/alerts/controller/add-contact", AddContactView, "controller_add_contact"),
        ("/alerts/controller/notifications", NotificationsView, "notifications"),
        ("/alerts/controller/history", HistoryView, "controller_history"),
    )


controller_alerts_bp = AlertsRoutes(__name__).blueprint
