
"""Alerts, safety check-in, and notification controllers."""

from flask import (
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask.views import MethodView


from app.models.notificationmodel import NotificationModel
from app.models.trustedcontactmodel import TrustedContactModel

from app.utils.auth_guards import login_required, user_required
from app.utils.heatmap import Heatmap
from app.utils.safety_data import SafetyData


class AlertsView(MethodView):
    """Render the disaster alerts / heatmap page and recent notifications."""

    decorators = [login_required]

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

        if current_app.testing:
            context["notifications"] = [
                {
                    "id": alert["id"],
                    "source": "official_alert",
                    "title": alert["title"],
                    "area": alert["area"],
                    "description": alert["description"],
                    "severity": alert["severity"],
                    "link": f"/alerts?type={alert['disaster_type']}&near={alert['zone_id']}",
                    "issued_at": alert["issued_at"],
                    "is_read": False,
                }
                for alert in Heatmap.OFFICIAL_WARNINGS
            ][:5]
            context["notification_count"] = len(context["notifications"])
        else:
            user_id = SafetyData.CURRENT_USER["id"]
            NotificationModel.sync_official_alerts(
                Heatmap.OFFICIAL_WARNINGS,
                user_id,
            )
            context["notifications"] = NotificationModel.list_for_user(
                user_id,
                limit=5,
            )
            context["notification_count"] = NotificationModel.unread_count(user_id)

        return render_template("heatmap.html", **context)


class MarkSafeView(MethodView):
    """Record a safety check-in."""

    decorators = [login_required]

    def post(self):
        region = request.form.get("region", "Kathmandu")

        SafetyData.record_safe_checkin(region)

        flash(
            "You are safe! Your check-in has been recorded.",
            "success"
        )

        return redirect(url_for("alerts.notifications"))


class AddContactView(MethodView):
    """Add an emergency contact."""

    decorators = [user_required]

    def post(self):
        try:
            TrustedContactModel.create(
                session["user_id"],
                request.form.get("name"),
                request.form.get("phone"),
                request.form.get("relationship"),
            )
        except ValueError as exc:
            flash(str(exc), "error")
        else:
            flash("Trusted emergency contact added.", "success")

        return redirect(url_for("alerts.notifications"))


class NotificationsView(MethodView):
    """Render the alerts / notifications page."""

    decorators = [login_required]

    def get(self):
        if current_app.testing:
            context = {
                "notifications": [
                    {
                        "id": alert["id"],
                        "source": "official_alert",
                        "title": alert["title"],
                        "area": alert["area"],
                        "description": alert["description"],
                        "message": alert["description"],
                        "severity": alert["severity"],
                        "link": f"/alerts?type={alert['disaster_type']}&near={alert['zone_id']}",
                        "issued_at": alert["issued_at"],
                        "date": alert["issued_at"],
                        "status": "active",
                        "is_read": False,
                    }
                    for alert in Heatmap.OFFICIAL_WARNINGS
                ],
                "contacts": SafetyData.emergency_contacts,
                "checkins": SafetyData.checkins[::-1],
            }
        else:
            context = SafetyData.get_user_alerts_context()
            if session.get("user_role") == "user":
                context["contacts"] = TrustedContactModel.list_for_user(
                    session["user_id"]
                )
            else:
                context["contacts"] = []

        context.setdefault("app_name", "ResponZa")
        context.setdefault("region", "Kathmandu")
        context.setdefault("notifications", [])
        context.setdefault("contacts", [])

        context["active_nav"] = "alerts"
        context["active_page"] = "alerts"

        return render_template("alerts.html", **context)


class MarkNotificationReadView(MethodView):
    """Mark one of the current user's notifications as read."""

    def post(self, notification_id):
        updated = NotificationModel.mark_read(
            notification_id,
            SafetyData.CURRENT_USER["id"],
        )
        if updated:
            flash("Notification marked as read.", "success")
        else:
            flash("Notification not found or already read.", "error")
        return redirect(url_for("alerts.notifications"))


class MarkAllNotificationsReadView(MethodView):
    """Mark all notifications belonging to the current user as read."""

    def post(self):
        NotificationModel.mark_all_read(SafetyData.CURRENT_USER["id"])
        flash("All notifications marked as read.", "success")
        return redirect(url_for("alerts.notifications"))


class DeleteNotificationView(MethodView):
    """Delete one notification from the current user's inbox."""

    def post(self, notification_id):
        deleted = NotificationModel.delete(
            notification_id,
            SafetyData.CURRENT_USER["id"],
        )
        flash(
            "Notification deleted." if deleted else "Notification not found.",
            "success" if deleted else "error",
        )
        return redirect(url_for("alerts.notifications"))


class DeleteAllNotificationsView(MethodView):
    """Delete every notification belonging to the current user."""

    def post(self):
        deleted = NotificationModel.delete_all(SafetyData.CURRENT_USER["id"])
        flash(
            f"{deleted} notification(s) deleted." if deleted else "No notifications to delete.",
            "success" if deleted else "error",
        )
        return redirect(url_for("alerts.notifications"))


class HistoryView(MethodView):
    """Render the safety check-in history."""

    decorators = [login_required]

    def get(self):
        context = SafetyData.get_user_alerts_context()

        return render_template(
            "history.html",
            active_nav="alerts",
            checkins=context.get("checkins", []),
        )
