"""Admin controllers for reading and replying to user messages (/admin/messages)."""

from flask import current_app, flash, redirect, render_template, request, session, url_for
from flask.views import MethodView

from app.models.usermessagemodel import UserMessageModel
from app.utils.auth_guards import admin_required


class AdminMessagesView(MethodView):
    """List every user conversation and let the administrator reply."""

    decorators = [admin_required]

    def get(self):
        conversations = []
        load_error = False
        try:
            conversations = UserMessageModel.list_conversations_for_admin()
            UserMessageModel.mark_user_messages_read()
        except Exception:
            current_app.logger.exception("Failed to load user messages for admin")
            load_error = True

        return render_template(
            "admin_messages.html",
            active_nav="admin_messages",
            conversations=conversations,
            load_error=load_error,
        )

    def post(self):
        raw_user_id = request.form.get("user_id", "").strip()
        try:
            user_id = int(raw_user_id)
        except (TypeError, ValueError):
            flash("Choose a user before replying.", "error")
            return redirect(url_for("admin_messages.index"))

        ok, cleaned, error = UserMessageModel.validate_body(request.form.get("body", ""))
        if not ok:
            flash(error, "error")
            return redirect(url_for("admin_messages.index"))

        try:
            UserMessageModel.create(user_id, cleaned, sender_role="admin")
            flash("Reply sent to the user.", "success")
        except Exception:
            current_app.logger.exception("Failed to send admin reply")
            flash("Unable to send the reply right now.", "error")

        return redirect(url_for("admin_messages.index"))
