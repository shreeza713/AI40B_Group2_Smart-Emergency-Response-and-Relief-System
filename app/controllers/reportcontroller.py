"""Report & SOS controllers (/report, /report/sos, /report/request-help)."""

import os
import uuid
from datetime import datetime
from urllib.parse import quote

from flask import (
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask.views import MethodView
from werkzeug.utils import secure_filename

from app.models.emergency_report import EmergencyReport
from app.models.reportmodel import ReportModel
from app.utils.auth_guards import login_required
from app.utils.media_data import REPORTS, check_files, create_report, save_media
from app.utils.safety_data import SafetyData
from app.utils.sos_data import DEFAULT_LOCATION, EMERGENCY_TYPES, SosData


class AttachmentHandler:
    """Validate and store uploaded report attachments."""

    ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "mp4", "mov", "webm"}
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB per file
    MAX_ATTACHMENTS = 5

    @classmethod
    def upload_folder(cls) -> str:
        folder = os.path.join(current_app.static_folder, "uploads")
        os.makedirs(folder, exist_ok=True)
        return folder

    @classmethod
    def allowed_file(cls, filename: str) -> bool:
        return (
            "." in filename
            and filename.rsplit(".", 1)[1].lower() in cls.ALLOWED_EXTENSIONS
        )

    @classmethod
    def save(cls, files) -> list:
        files = [file for file in files if file and file.filename]

        if len(files) > cls.MAX_ATTACHMENTS:
            raise ValueError("You can upload a maximum of 5 files.")

        upload_folder = cls.upload_folder()
        saved_files = []

        for file in files:
            if not cls.allowed_file(file.filename):
                raise ValueError(
                    "Only JPG, JPEG, PNG, GIF, MP4, MOV and WEBM files are allowed."
                )

            file.seek(0, os.SEEK_END)
            file_size = file.tell()
            file.seek(0)

            if file_size > cls.MAX_FILE_SIZE:
                raise ValueError("Each attachment must be 10 MB or smaller.")

            original_name = secure_filename(file.filename)

            if not original_name:
                raise ValueError("Invalid attachment filename.")

            extension = original_name.rsplit(".", 1)[1].lower()
            unique_name = f"{uuid.uuid4().hex}.{extension}"

            file.save(os.path.join(upload_folder, unique_name))
            saved_files.append(unique_name)

        return saved_files


class ReportView(MethodView):
    """Render the report page."""

    decorators = [login_required]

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

    def get(self):
        recent_reports = []
        try:
            recent_reports = EmergencyReport.recent_by_user(
                session.get("user_id"), limit=5
            )
        except Exception:
            current_app.logger.warning("Could not load recent emergency reports")

        return render_template(
            "report.html",
            active_nav="report",
            help_types=SafetyData.ALLOWED_HELP_TYPES,
            services=SafetyData.EMERGENCY_SERVICES,
            emergency_categories=self.EMERGENCY_CATEGORIES,
            hazard_categories=self.HAZARD_CATEGORIES,
            structured_types=EmergencyReport.EMERGENCY_TYPES,
            severity_levels=EmergencyReport.SEVERITY_LEVELS,
            form_data={},
            duplicate_warning=None,
            recent_reports=recent_reports,
            sms_link=self._sms_link(),
        )

    @staticmethod
    def _sms_link() -> str:
        message = (
            "RES PONZA EMERGENCY REPORT\n"
            "Please describe your emergency and location.\n"
            "Include your name and the assistance required."
        )
        number = current_app.config.get("EMERGENCY_SMS_NUMBER", "")
        return f"sms:{number}?body={quote(message)}"


class SubmitReportView(MethodView):
    """Validate and store an emergency or hazard report."""

    decorators = [login_required]

    def post(self):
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
            if category not in ReportView.EMERGENCY_CATEGORIES:
                flash("Invalid emergency category.", "error")
                return redirect(url_for("report.index"))

        if report_type == "hazard":
            if category not in ReportView.HAZARD_CATEGORIES:
                flash("Invalid hazard category.", "error")
                return redirect(url_for("report.index"))

        try:
            attachments = AttachmentHandler.save(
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
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }

            ReportModel.add(report)

            if report_type == "hazard":
                flash(
                    "Hazard report submitted. It is waiting for moderator verification.",
                    "success",
                )
            else:
                flash("Emergency report submitted successfully.", "success")

        except ValueError as error:
            flash(str(error), "error")

        except OSError:
            current_app.logger.exception("Report upload failed")
            flash("Unable to save your report. Please try again.", "error")

        return redirect(url_for("report.index"))


class SosView(MethodView):
    """Render the SOS page and create SOS alerts."""

    decorators = [login_required]

    def get(self):
        return render_template(
            "sos.html",
            active_nav="report",
            types=SosData.EMERGENCY_TYPES,
            selected="not-sure",
            command="",
            error=None,
            loc=SosData.DEFAULT_LOCATION,
        )

    def post(self):
        selected = request.form.get("etype", "not-sure")
        mode = request.form.get("mode", "tap")
        command = request.form.get("command", "").strip()

        if mode == "voice" and not SosData.heard_trigger(command):
            error = (
                'No trigger word heard. Say or type '
                '"help", "SOS" or "emergency" in the voice box.'
            )
            return render_template(
                "sos.html",
                active_nav="report",
                types=SosData.EMERGENCY_TYPES,
                selected=selected,
                command=command,
                error=error,
                loc=SosData.DEFAULT_LOCATION,
            )

        alert = SosData.create_alert(selected, mode, command)
        return redirect(url_for("report.sos_sent", ref=alert["ref"]))


class SosSentView(MethodView):
    """Render the SOS confirmation page for one alert."""

    decorators = [login_required]

    def get(self, ref):
        alert = SosData.ALERTS.get(ref)
        status = 200 if alert else 404

        return (
            render_template(
                "sos_sent.html",
                active_nav="report",
                alert=alert,
                loc=SosData.DEFAULT_LOCATION,
            ),
            status,
        )

class MediaView(MethodView):
    """Render the media page and store photo/video attachments."""

    decorators = [login_required]

    def get(self):
        return render_template(
            "media.html",
            active_nav="report",
            types=EMERGENCY_TYPES,
            selected="not-sure",
            loc=DEFAULT_LOCATION,
        )

    def post(self):
        files = [
            file for file in request.files.getlist("media") if file and file.filename
        ]
        saved, error = check_files(files)
        wants_json = request.headers.get("X-Requested-With") == "XMLHttpRequest"

        if error:
            if wants_json:
                return jsonify({"ok": False, "error": error}), 400
            return (
                render_template(
                    "media.html",
                    active_nav="report",
                    types=EMERGENCY_TYPES,
                    selected=request.form.get("etype", "not-sure"),
                    loc=DEFAULT_LOCATION,
                    error=error,
                ),
                400,
            )

        compressed_names = set(request.form.getlist("compressed_names"))
        media = save_media(saved, current_app.config["UPLOAD_FOLDER"], compressed_names)
        report = create_report(
            request.form.get("etype", "not-sure"),
            request.form.get("description", ""),
            media,
        )

        if wants_json:
            return jsonify(
                {
                    "ok": True,
                    "redirect": url_for("report.media_sent", ref=report["ref"]),
                }
            )
        return redirect(url_for("report.media_sent", ref=report["ref"]))


class MediaSentView(MethodView):
    """Render the confirmation page for a stored media report."""

    decorators = [login_required]

    def get(self, ref):
        report = REPORTS.get(ref)
        status = 200 if report else 404

        return (
            render_template(
                "media_sent.html",
                active_nav="report",
                report=report,
                loc=report or DEFAULT_LOCATION,
            ),
            status,
        )


class RequestHelpView(MethodView):
    """Record an emergency help request."""

    decorators = [login_required]

    def post(self):
        emergency_type = request.form.get("emergency_type", "")
        ok, message = SafetyData.record_help_request(emergency_type)
        flash(message, "success" if ok else "error")
        return redirect(url_for("report.index"))


class StructuredEmergencyReportView(MethodView):
    """Render and process the structured emergency report form (/report/emergency)."""

    decorators = [login_required]

    @staticmethod
    def _load_recent_reports() -> list:
        try:
            return EmergencyReport.recent_by_user(session.get("user_id"), limit=5)
        except Exception:
            current_app.logger.warning("Could not load recent emergency reports")
            return []

    def _render_form(self, form_data=None, duplicate_warning=None, status=200):
        return (
            render_template(
                "emergency_report.html",
                active_nav="report",
                structured_types=EmergencyReport.EMERGENCY_TYPES,
                severity_levels=EmergencyReport.SEVERITY_LEVELS,
                min_desc_length=EmergencyReport.MIN_DESCRIPTION_LENGTH,
                max_desc_length=EmergencyReport.MAX_DESCRIPTION_LENGTH,
                form_data=form_data or {},
                duplicate_warning=duplicate_warning,
                recent_reports=self._load_recent_reports(),
            ),
            status,
        )

    def get(self):
        return self._render_form()

    def post(self):
        emergency_type = request.form.get("emergency_type", "").strip()
        severity = request.form.get("severity", "").strip()
        description = request.form.get("description", "").strip()
        location = request.form.get("location", "").strip()
        latitude_raw = request.form.get("latitude", "").strip()
        longitude_raw = request.form.get("longitude", "").strip()
        confirm_duplicate = request.form.get("confirm_duplicate", "0").strip()
        duplicate_of = request.form.get("duplicate_of", "").strip()

        form_data = {
            "emergency_type": emergency_type,
            "severity": severity,
            "description": description,
            "location": location,
            "latitude": latitude_raw,
            "longitude": longitude_raw,
        }

        valid, cleaned, error_msg = EmergencyReport.validate_payload(
            emergency_type=emergency_type,
            severity=severity,
            description=description,
            location=location,
            latitude_raw=latitude_raw,
            longitude_raw=longitude_raw,
        )
        if not valid:
            flash(error_msg, "error")
            return self._render_form(form_data=form_data, status=400)

        try:
            # Ask for confirmation before saving a report that looks like an active duplicate.
            if confirm_duplicate != "1":
                duplicate = EmergencyReport.find_potential_duplicate(
                    emergency_type=cleaned["emergency_type"],
                    description=cleaned["description"],
                    location=cleaned["location"],
                    latitude=cleaned["latitude"],
                    longitude=cleaned["longitude"],
                    window_minutes=current_app.config.get(
                        "DUPLICATE_REPORT_WINDOW_MINUTES", 60
                    ),
                    distance_km=current_app.config.get(
                        "DUPLICATE_REPORT_DISTANCE_KM", 1.0
                    ),
                )
                if duplicate:
                    flash(
                        f"A similar emergency report already exists near this location (Reference ID: {duplicate['reference_id']}). Please review and confirm if you still want to submit a separate report.",
                        "error",
                    )
                    return self._render_form(
                        form_data=form_data,
                        duplicate_warning=duplicate,
                        status=200,
                    )

            # Save runs urgency, spam, and false report checks inside the model.
            created = EmergencyReport.create(
                user_id=session["user_id"],
                emergency_type=cleaned["emergency_type"],
                severity=cleaned["severity"],
                description=cleaned["description"],
                location=cleaned["location"],
                latitude=cleaned["latitude"],
                longitude=cleaned["longitude"],
                duplicate_of=duplicate_of if confirm_duplicate == "1" else None,
            )

            flash("Emergency report submitted successfully.", "success")
            return redirect(
                url_for(
                    "report.emergency_confirmation",
                    reference_id=created["reference_id"],
                )
            )
        except Exception:
            current_app.logger.exception("Structured emergency report save failed")
            flash(
                "Unable to save your emergency report right now due to a database error. Please try again or call emergency services (100/101/102).",
                "error",
            )
            return self._render_form(form_data=form_data, status=503)


class EmergencyConfirmationView(MethodView):
    """Display confirmation details and unique reference ID for a submitted report."""

    decorators = [login_required]

    def get(self, reference_id):
        try:
            report = EmergencyReport.find_by_reference_id(reference_id)
        except Exception:
            current_app.logger.exception("Failed to load emergency confirmation")
            flash("Unable to load report confirmation from the database.", "error")
            return redirect(url_for("report.emergency"))

        if not report:
            flash("Emergency report not found.", "error")
            return redirect(url_for("report.emergency"))

        # Only the reporter or an admin can open this confirmation page.
        if (
            report.get("user_id") != session.get("user_id")
            and session.get("user_role") != "admin"
        ):
            abort(403)

        return render_template(
            "emergency_confirmation.html",
            active_nav="report",
            report=report,
        )
