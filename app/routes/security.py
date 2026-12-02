"""Security & data privacy blueprint (Story 1.2)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.services.security_service import (
    get_security_context,
    process_deletion_request,
    update_consents,
)

security_bp = Blueprint("security", __name__, url_prefix="/security")


@security_bp.route("/", strict_slashes=False)
def security_home():
    show_policy = request.args.get("policy") == "1"
    context = get_security_context(show_policy=show_policy)
    return render_template("pages/security.html", active_nav="security", **context)


@security_bp.route("/consent", methods=["POST"])
def save_consent():
    message = update_consents(request.form)
    flash(message, "success")
    return redirect(url_for("security.security_home"))


@security_bp.route("/deletion", methods=["POST"])
def request_deletion():
    ok, message = process_deletion_request(request.form)
    flash(message, "success" if ok else "error")
    return redirect(url_for("security.security_home"))
