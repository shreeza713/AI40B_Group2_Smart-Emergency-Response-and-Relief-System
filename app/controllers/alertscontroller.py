"""Alerts, safety check-in, and notification controllers."""

from flask import flash, redirect, render_template, request, url_for
from flask.views import MethodView

from app.utils.heatmap import Heatmap
from app.utils.safety_data import SafetyData


class AlertsView(MethodView):
    """Render the disaster alerts / heatmap page."""

    def get(self):
        disaster_type = request.args.get("type", "all")
        frame = request.args.get("frame", "5")
        near_zone_id = request.args.get("near", "thamel")

        context = Heatmap.build_alerts_view(
            disaster_type=disaster_type,
            frame=frame,
            near_zone_id=near_zone_id,
        )
        context["active_nav"] = "alerts"
        context["active_page"] = "alerts"
        return render_template("heatmap.html", **context)


class MarkSafeView(MethodView):
    """Record a 'mark myself as safe' check-in."""

    def post(self):
        region = request.form.get("region", "Kathmandu")
        SafetyData.record_safe_checkin(region)
        flash("You are safe! Your check-in has been recorded.", "success")
        return redirect(url_for("report.index"))


class AddContactView(MethodView):
    """Add an emergency contact."""

    def post(self):
        ok, message = SafetyData.add_emergency_contact(
            request.form.get("name", ""),
            request.form.get("phone", ""),
            request.form.get("relationship", ""),
        )
        flash(message, "success" if ok else "error")
        return redirect(url_for("alerts.index"))


class NotificationsView(MethodView):
    """Render the alerts / notifications page."""

    def get(self):
        context = SafetyData.get_user_alerts_context()
        return render_template(
            "alerts.html",
            active_nav="alerts",
            **context,
        )


class HistoryView(MethodView):
    """Render the check-in history page."""

    def get(self):
        context = SafetyData.get_user_alerts_context()
        return render_template(
            "history.html",
            active_nav="alerts",
            checkins=context["checkins"],
        )
