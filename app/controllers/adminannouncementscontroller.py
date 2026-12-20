"""Admin-only site-wide announcement controllers (/admin/announcements)."""

from flask import current_app, flash, redirect, render_template, request, session, url_for
from flask.views import MethodView

from app.models.announcementmodel import AnnouncementModel, SEVERITY_CHOICES
from app.utils.auth_guards import admin_required


class AdminAnnouncementsView(MethodView):
    """List announcements and create a new site-wide banner message."""

    decorators = [admin_required]

    def get(self):
        announcements = []
        try:
            announcements = AnnouncementModel.list_all()
        except Exception:
            current_app.logger.exception("Failed to load announcements")
            flash("Unable to load announcements.", "error")

        return render_template(
            "admin_announcements.html",
            active_nav="admin_announcements",
            announcements=announcements,
            severity_choices=SEVERITY_CHOICES,
        )

    def post(self):
        title = request.form.get("title", "").strip()
        message = request.form.get("message", "").strip()
        severity = request.form.get("severity", "info").strip()
        ok, cleaned, error = AnnouncementModel.validate(title, message, severity)
        if not ok:
            flash(error, "error")
            return redirect(url_for("admin_announcements.index"))

        try:
            AnnouncementModel.create(
                title=cleaned["title"],
                message=cleaned["message"],
                severity=cleaned["severity"],
                created_by=session.get("user_name") or "Administrator",
            )
            flash("Announcement published on all pages.", "success")
        except Exception:
            current_app.logger.exception("Failed to create announcement")
            flash("Unable to save the announcement.", "error")

        return redirect(url_for("admin_announcements.index"))


class AdminAnnouncementActionView(MethodView):
    """Show, hide, or delete one announcement."""

    decorators = [admin_required]

    def post(self, announcement_id: int, action: str):
        try:
            if action == "activate":
                ok = AnnouncementModel.set_active(announcement_id, True)
                flash(
                    "Announcement shown on the site." if ok else "Announcement not found.",
                    "success" if ok else "error",
                )
            elif action == "deactivate":
                ok = AnnouncementModel.set_active(announcement_id, False)
                flash(
                    "Announcement hidden from the site." if ok else "Announcement not found.",
                    "success" if ok else "error",
                )
            elif action == "delete":
                ok = AnnouncementModel.delete(announcement_id)
                flash(
                    "Announcement deleted." if ok else "Announcement not found.",
                    "success" if ok else "error",
                )
            else:
                flash("Unknown announcement action.", "error")
        except Exception:
            current_app.logger.exception("Failed to change announcement")
            flash("Unable to change the announcement.", "error")

        return redirect(url_for("admin_announcements.index"))
