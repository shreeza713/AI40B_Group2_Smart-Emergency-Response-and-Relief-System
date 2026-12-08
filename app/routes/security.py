<<<<<<< HEAD
"""Security & data privacy routes (/security) — Story 1.2."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.utils.security_data import (
    get_security_context,
    process_deletion_request,
    update_consents,
)

security_bp = Blueprint("security", __name__, url_prefix="/security")


@security_bp.route("/", strict_slashes=False)
def index():
    show_policy = request.args.get("policy") == "1"
    context = get_security_context(show_policy=show_policy)
    return render_template("security.html", active_nav="security", **context)


@security_bp.route("/consent", methods=["POST"])
def save_consent():
    message = update_consents(request.form)
    flash(message, "success")
    return redirect(url_for("security.index"))


@security_bp.route("/deletion", methods=["POST"])
def request_deletion():
    ok, message = process_deletion_request(request.form)
    flash(message, "success" if ok else "error")
    return redirect(url_for("security.index"))
=======
"""Route paths for security & data privacy (/security)."""

from app.controllers.securitycontroller import (
    RequestDeletionView,
    SaveConsentView,
    SecurityView,
)
from app.routes.base import RouteGroup


class SecurityRoutes(RouteGroup):
    name = "security"
    url_prefix = "/security"
    routes = (
        ("/", SecurityView, "index", {"strict_slashes": False}),
        ("/consent", SaveConsentView, "save_consent"),
        ("/deletion", RequestDeletionView, "request_deletion"),
    )


security_bp = SecurityRoutes(__name__).blueprint
>>>>>>> origin/main
