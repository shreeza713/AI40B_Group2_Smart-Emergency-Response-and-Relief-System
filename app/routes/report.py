<<<<<<< HEAD
"""Report & SOS routes (/report, /report/sos, /report/request-help)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.utils.safety_data import ALLOWED_HELP_TYPES, EMERGENCY_SERVICES, record_help_request
from app.utils.sos_data import (
    ALERTS,
    DEFAULT_LOCATION,
    EMERGENCY_TYPES,
    create_sos_alert,
    heard_trigger,
)

report_bp = Blueprint("report", __name__, url_prefix="/report")


@report_bp.route("/", strict_slashes=False)
def index():
    return render_template(
        "report.html",
        active_nav="report",
        help_types=ALLOWED_HELP_TYPES,
        services=EMERGENCY_SERVICES,
    )


@report_bp.route("/sos", methods=["GET", "POST"])
def sos():
    error = None
    selected = "not-sure"
    command = ""

    if request.method == "POST":
        selected = request.form.get("etype", "not-sure")
        mode = request.form.get("mode", "tap")
        command = request.form.get("command", "").strip()

        if mode == "voice" and not heard_trigger(command):
            error = 'No trigger word heard. Say or type "help", "SOS" or "emergency" in the voice box.'
        else:
            alert = create_sos_alert(selected, mode, command)
            return redirect(url_for("report.sos_sent", ref=alert["ref"]))

    return render_template(
        "sos.html",
        active_nav="report",
        types=EMERGENCY_TYPES,
        selected=selected,
        command=command,
        error=error,
        loc=DEFAULT_LOCATION,
    )


@report_bp.route("/sos/sent/<ref>")
def sos_sent(ref):
    alert = ALERTS.get(ref)
    status = 200 if alert else 404
    return (
        render_template(
            "sos_sent.html",
            active_nav="report",
            alert=alert,
            loc=DEFAULT_LOCATION,
        ),
        status,
    )


@report_bp.route("/request-help", methods=["POST"])
def request_help():
    emergency_type = request.form.get("emergency_type", "")
    ok, message = record_help_request(emergency_type)
    flash(message, "success" if ok else "error")
    return redirect(url_for("report.index"))
=======
"""Route paths for reports and SOS (/report)."""

from app.controllers.reportcontroller import (
    ReportView,
    RequestHelpView,
    SosSentView,
    SosView,
    SubmitReportView,
)
from app.routes.base import RouteGroup


class ReportRoutes(RouteGroup):
    name = "report"
    url_prefix = "/report"
    routes = (
        ("/", ReportView, "index", {"strict_slashes": False}),
        ("/submit", SubmitReportView, "submit_report"),
        ("/sos", SosView, "sos"),
        ("/sos/sent/<ref>", SosSentView, "sos_sent"),
        ("/request-help", RequestHelpView, "request_help"),
    )


report_bp = ReportRoutes(__name__).blueprint
>>>>>>> origin/main
