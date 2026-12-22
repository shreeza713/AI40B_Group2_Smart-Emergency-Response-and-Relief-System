"""Admin-only user management controllers (/admin/users)."""

import os

from flask import current_app, flash, redirect, render_template, request, url_for
from flask.views import MethodView

from app.models.user import User
from app.utils.auth_guards import admin_required


class AdminUsersView(MethodView):
    """List, search, verify, unlock, and delete user accounts."""

    decorators = [admin_required]

    def get(self):
        search = request.args.get("q", "").strip()
        status = request.args.get("status", "all").strip().lower()
        users = []
        load_error = False
        try:
            users = User.admin_list(search=search, status=status)
        except Exception:
            current_app.logger.exception("Failed to load admin users")
            load_error = True
            flash("Unable to load user accounts from MySQL.", "error")

        counts = {
            "total_users": 0,
            "verified_users": 0,
            "pending_users": 0,
            "locked_users": 0,
        }
        try:
            counts = User.admin_get_counts()
        except Exception:
            current_app.logger.exception("Failed to load admin user counts")

        return render_template(
            "admin_users.html",
            active_nav="admin_users",
            users=users,
            load_error=load_error,
            search_query=search,
            selected_status=status,
            **counts,
        )


class AdminUserActionView(MethodView):
    """Run one admin action on a user account."""

    decorators = [admin_required]

    def post(self, user_id: int, action: str):
        if action == "verify":
            ok = User.admin_set_verified(user_id, True)
            flash(
                "User account verified." if ok else "User account not found or is an admin.",
                "success" if ok else "error",
            )
        elif action == "unverify":
            ok = User.admin_set_verified(user_id, False)
            flash(
                "User account set to pending." if ok else "User account not found or is an admin.",
                "success" if ok else "error",
            )
        elif action == "unlock":
            ok = User.admin_unlock(user_id)
            flash(
                "User account unlocked." if ok else "User account not found.",
                "success" if ok else "error",
            )
        elif action == "delete":
            target = User.find_by_id(user_id)
            ok, message = User.admin_delete(user_id)
            if ok and target and target.get("profile_photo"):
                path = os.path.join(
                    current_app.config["UPLOAD_FOLDER"],
                    "avatars",
                    target["profile_photo"],
                )
                if os.path.isfile(path):
                    os.remove(path)
            flash(message, "success" if ok else "error")
        else:
            flash("Unknown user action.", "error")

        next_url = request.form.get("next", "").strip()
        if next_url.startswith("/admin/users"):
            return redirect(next_url)
        return redirect(url_for("admin_users.index"))
