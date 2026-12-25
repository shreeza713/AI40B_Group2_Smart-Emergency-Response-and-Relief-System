"""User controllers for messaging the administrator (/messages)."""

from flask import current_app, flash, redirect, render_template, request, session, url_for
from flask.views import MethodView

from app.models.usermessagemodel import UserMessageModel
from app.utils.auth_guards import user_required


class UserMessagesView(MethodView):
    """Show the user's conversation with the administrator and send new messages."""

    decorators = [user_required]

    def get(self):
        user_id = session.get("user_id")
        messages = []
        load_error = False
        try:
            messages = UserMessageModel.list_for_user(user_id)
            UserMessageModel.mark_admin_messages_read(user_id)
        except Exception:
            current_app.logger.exception("Failed to load user messages")
            load_error = True

        return render_template(
            "user_messages.html",
            active_nav="messages",
            messages=messages,
            load_error=load_error,
        )

    def post(self):
        user_id = session.get("user_id")
        ok, cleaned, error = UserMessageModel.validate_body(request.form.get("body", ""))
        if not ok:
            flash(error, "error")
            return redirect(url_for("user_messages.index"))

        try:
            UserMessageModel.create(user_id, cleaned, sender_role="user")
            flash("Message sent to the administrator.", "success")
        except Exception:
            current_app.logger.exception("Failed to send user message")
            flash("Unable to send the message right now.", "error")

        return redirect(url_for("user_messages.index"))
