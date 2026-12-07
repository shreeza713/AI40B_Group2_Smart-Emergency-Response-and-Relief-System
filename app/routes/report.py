

"""Report & SOS routes (/report, /report/sos, /report/request-help)."""

import os
import json
import uuid
from datetime import datetime
from urllib.parse import quote

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
    current_app,
)

from werkzeug.utils import secure_filename

from app.utils.safety_data import (
    ALLOWED_HELP_TYPES,
    EMERGENCY_SERVICES,
    record_help_request,
)

from app.utils.sos_data import (
    ALERTS,
    DEFAULT_LOCATION,
    EMERGENCY_TYPES,
    create_sos_alert,
    heard_trigger,
)


report_bp = Blueprint("report", __name__, url_prefix="/report")


# --------------------------------------------------
# REPORT SETTINGS
# --------------------------------------------------

ALLOWED_EXTENSIONS = {
    "jpg", "jpeg", "png", "gif",
    "mp4", "mov", "webm"
}

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB per file
MAX_ATTACHMENTS = 5

EMERGENCY_CATEGORIES = [
    "Medical",
    "Fire",
    "Flood",
    "Earthquake",
    "Road Accident",
    "Rescue",
    "Other",
]

HAZARD_CATEGORIES = [
    "Blocked Road",
    "Fire Hazard",
    "Structural Damage",
    "Flooded Area",
    "Landslide",
    "Other",
]


# --------------------------------------------------
# FILE PATHS
# --------------------------------------------------

def get_reports_file():
    data_folder = os.path.join(
        current_app.root_path, "data"
    )

    os.makedirs(data_folder, exist_ok=True)

    return os.path.join(data_folder, "reports.json")


def get_upload_folder():
    upload_folder = os.path.join(
        current_app.static_folder, "uploads"
    )

    os.makedirs(upload_folder, exist_ok=True)

    return upload_folder


# --------------------------------------------------
# JSON STORAGE
# --------------------------------------------------

def load_reports():
    file_path = get_reports_file()

    if not os.path.exists(file_path):
        return []

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            reports = json.load(file)

        return reports if isinstance(reports, list) else []

    except (json.JSONDecodeError, OSError):
        current_app.logger.exception("Could not read reports.json")
        return []


def save_reports(reports):
    file_path = get_reports_file()

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(reports, file, indent=4)


def save_report(report):
    reports = load_reports()
    reports.append(report)
    save_reports(reports)


def get_hazard_reports():
    return [
        report for report in load_reports()
        if report.get("report_type") == "hazard"
    ]


# --------------------------------------------------
# ATTACHMENT VALIDATION
# --------------------------------------------------

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def save_attachments(files):
    files = [
        file for file in files
        if file and file.filename
    ]

    if len(files) > MAX_ATTACHMENTS:
        raise ValueError("You can upload a maximum of 5 files.")

    upload_folder = get_upload_folder()
    saved_files = []

    for file in files:
        if not allowed_file(file.filename):
            raise ValueError(
                "Only JPG, JPEG, PNG, GIF, MP4, MOV and WEBM files are allowed."
            )

        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)

        if file_size > MAX_FILE_SIZE:
            raise ValueError(
                "Each attachment must be 10 MB or smaller."
            )

        original_name = secure_filename(file.filename)

        if not original_name:
            raise ValueError("Invalid attachment filename.")

        extension = original_name.rsplit(".", 1)[1].lower()
        unique_name = f"{uuid.uuid4().hex}.{extension}"

        file.save(
            os.path.join(upload_folder, unique_name)
        )

        saved_files.append(unique_name)

    return saved_files


# --------------------------------------------------
# REPORT PAGE
# --------------------------------------------------

@report_bp.route("/", strict_slashes=False)
def index():
    return render_template(
        "report.html",
        active_nav="report",
        help_types=ALLOWED_HELP_TYPES,
        services=EMERGENCY_SERVICES,
        emergency_categories=EMERGENCY_CATEGORIES,
        hazard_categories=HAZARD_CATEGORIES,
        sms_link=get_sms_link(),
    )


# --------------------------------------------------
# SMS REPORTING
# --------------------------------------------------

def get_sms_link():
    message = (
        "RES PONZA EMERGENCY REPORT\n"
        "Please describe your emergency and location.\n"
        "Include your name and the assistance required."
    )

    # Configure this number in your Flask app config.
    number = current_app.config.get(
        "EMERGENCY_SMS_NUMBER", ""
    )

    return f"sms:{number}?body={quote(message)}"


# --------------------------------------------------
# SUBMIT EMERGENCY / HAZARD REPORT
# --------------------------------------------------

@report_bp.route("/submit", methods=["POST"])
def submit_report():

    report_type = request.form.get("report_type", "")

    if report_type not in ["emergency", "hazard"]:
        flash("Invalid report type.", "error")
        return redirect(url_for("report.index"))

    title = request.form.get("title", "").strip()
    category = request.form.get("category", "").strip()
    location = request.form.get("location", "").strip()
    description = request.form.get("description", "").strip()

    if not all([title, category, location, description]):
        flash("Please complete all required fields.", "error")
        return redirect(url_for("report.index"))

    if len(title) > 120 or len(location) > 200 or len(description) > 3000:
        flash("One or more fields exceed the allowed length.", "error")
        return redirect(url_for("report.index"))

    if report_type == "emergency":
        if category not in EMERGENCY_CATEGORIES:
            flash("Invalid emergency category.", "error")
            return redirect(url_for("report.index"))

    if report_type == "hazard":
        if category not in HAZARD_CATEGORIES:
            flash("Invalid hazard category.", "error")
            return redirect(url_for("report.index"))

    try:
        attachments = save_attachments(
            request.files.getlist("attachments")
        )

        report = {
            "id": uuid.uuid4().hex,
            "report_type": report_type,
            "title": title,
            "category": category,
            "location": location,
            "description": description,
            "attachments": attachments,
            "status": (
                "Pending Verification"
                if report_type == "hazard"
                else "Reported"
            ),
            "created_at": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
        }

        save_report(report)

        if report_type == "hazard":
            flash(
                "Hazard report submitted. It is waiting for moderator verification.",
                "success",
            )
        else:
            flash(
                "Emergency report submitted successfully.",
                "success",
            )

    except ValueError as error:
        flash(str(error), "error")

    except OSError:
        current_app.logger.exception("Report upload failed")
        flash("Unable to save your report. Please try again.", "error")

    return redirect(url_for("report.index"))


# --------------------------------------------------
# EXISTING SOS ROUTES
# --------------------------------------------------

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
            error = (
                'No trigger word heard. Say or type '
                '"help", "SOS" or "emergency" in the voice box.'
            )
        else:
            alert = create_sos_alert(selected, mode, command)

            return redirect(
                url_for("report.sos_sent", ref=alert["ref"])
            )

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


# --------------------------------------------------
# EXISTING REQUEST HELP ROUTE
# --------------------------------------------------

@report_bp.route("/request-help", methods=["POST"])
def request_help():
    emergency_type = request.form.get("emergency_type", "")

    ok, message = record_help_request(emergency_type)

    flash(message, "success" if ok else "error")

    return redirect(url_for("report.index"))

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
