
"""Routes for alerts and safety check-ins."""

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from app.utils.safety_data import (
    add_emergency_contact,
    get_user_alerts_context,
    record_safe_checkin,
)

alerts_bp = Blueprint("alerts", __name__)


# Alerts page
@alerts_bp.route("/alerts", methods=["GET"])
def index():

    context = get_user_alerts_context()

    # Ensure the template receives all required variables
    context.setdefault("app_name", current_app.config.get("APP_NAME", "ResponZa"))
    context.setdefault("region", "Kathmandu")
    context.setdefault("notifications", [])
    context.setdefault("contacts", [])

    context["active_nav"] = "alerts"
    context["active_page"] = "alerts"

    return render_template("alerts.html", **context)


# Mark yourself as safe
@alerts_bp.route("/alerts/mark-safe", methods=["POST"])
def mark_safe():

    region = request.form.get("region", "Kathmandu")

    record_safe_checkin(region)

    flash(
        "You are safe! Your check-in has been recorded.",
        "success"
    )

    return redirect(url_for("alerts.index"))


# Add emergency contact
@alerts_bp.route("/alerts/add-contact", methods=["POST"])
def add_contact():

    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    relationship = request.form.get("relationship", "").strip()

    ok, message = add_emergency_contact(
        name,
        phone,
        relationship
    )

    flash(
        message,
        "success" if ok else "error"
    )

    return redirect(url_for("alerts.index"))


# Safety history
@alerts_bp.route("/alerts/history", methods=["GET"])
def history():

    context = get_user_alerts_context()

    return render_template(
        "history.html",
        active_nav="alerts",
        checkins=context.get("checkins", [])
    )
