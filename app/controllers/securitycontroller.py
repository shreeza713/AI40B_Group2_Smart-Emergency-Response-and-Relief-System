"""Security & data privacy controllers (/security)."""

from flask import flash, redirect, render_template, request, url_for
from flask.views import MethodView

from app.utils.auth_guards import login_required
from app.utils.security_data import SecurityData


class SecurityView(MethodView):
    """Render the security and data privacy page."""

    decorators = [login_required]

    def get(self):
        show_policy = request.args.get("policy") == "1"
        context = SecurityData.get_context(show_policy=show_policy)
        return render_template("security.html", active_nav="security", **context)


class SaveConsentView(MethodView):
    """Save or revoke third-party sharing consents."""

    decorators = [login_required]

    def post(self):
        message = SecurityData.update_consents(request.form)
        flash(message, "success")
        return redirect(url_for("security.index"))


class RequestDeletionView(MethodView):
    """Submit or cancel an account deletion request."""

    decorators = [login_required]

    def post(self):
        ok, message = SecurityData.process_deletion_request(request.form)
        flash(message, "success" if ok else "error")
        return redirect(url_for("security.index"))
