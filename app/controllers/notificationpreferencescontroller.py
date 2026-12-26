"""Notification category and quiet-hour preferences (/account/notifications)."""

from flask import current_app, flash, redirect, render_template, request, session, url_for
from flask.views import MethodView

from app.models.notificationpreferencemodel import CATEGORIES, NotificationPreferenceModel
from app.utils.auth_guards import login_required


class NotificationPreferencesView(MethodView):
    """Let a user choose notification categories and quiet hours."""

    decorators = [login_required]

    def get(self):
        user_id = session.get("user_id")
        try:
            NotificationPreferenceModel.ensure_schema()
            preferences = NotificationPreferenceModel.get(user_id)
        except Exception:
            current_app.logger.exception("Failed to load notification preferences")
            flash("Unable to load your notification settings.", "error")
            preferences = dict(NotificationPreferenceModel.DEFAULT_PREFERENCES)

        return render_template(
            "account/notification_preferences.html",
            active_nav="settings",
            categories=CATEGORIES,
            preferences=preferences,
        )

    def post(self):
        user_id = session.get("user_id")
        try:
            NotificationPreferenceModel.ensure_schema()
            NotificationPreferenceModel.save(user_id, request.form)
        except Exception:
            current_app.logger.exception("Failed to save notification preferences")
            flash("Unable to save your notification settings.", "error")
            return redirect(url_for("notification_preferences.index"))

        flash("Notification settings saved.", "success")
        return redirect(url_for("notification_preferences.index"))
