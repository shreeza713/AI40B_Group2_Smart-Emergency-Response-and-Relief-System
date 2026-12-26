"""Account settings controllers (/account/settings and /admin/settings)."""

from flask import flash, redirect, render_template, request, session, url_for
from flask.views import MethodView

from app.controllers.usercontroller import handle_settings_update
from app.models.role import RoleModel
from app.models.user import User
from app.utils.auth_guards import admin_required, login_required


class SettingsView(MethodView):
    """Render and save account settings for a regular user."""

    decorators = [login_required]

    redirect_endpoint = "user.settings"

    def _render(self, user):
        full_name = (user or {}).get("full_name") or "ResponZa User"
        account_role = ((user or {}).get("role") or "user").lower()
        is_admin = account_role == "admin"
        role_keys = RoleModel.get_user_roles((user or {}).get("id"), account_role)
        return render_template(
            "account/settings.html",
            user=user or {},
            active_nav="settings",
            user_initials=User.get_initials(full_name),
            redirect_endpoint=self.redirect_endpoint,
            is_admin=is_admin,
            base_template="admin_base.html" if is_admin else "base.html",
            role_keys=role_keys,
            role_labels=RoleModel.get_role_labels(role_keys),
            role_catalog=RoleModel.get_role_catalog(),
            accessibility={
                "large_text": bool(session.get("large_text")),
                "voice_guidance": bool(session.get("voice_guidance")),
            },
        )

    def get(self):
        user = User.find_by_id(session.get("user_id")) or {}
        return self._render(user)

    def post(self):
        return handle_settings_update(
            request.form, redirect_endpoint=self.redirect_endpoint
        )


class AdminSettingsView(SettingsView):
    """Render and save account settings for the administrator."""

    decorators = [admin_required]

    redirect_endpoint = "admin.settings"
