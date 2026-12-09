"""Core base controller and centralized handlers for ResponZa."""

from __future__ import annotations

import math
import os
import uuid
from datetime import datetime
from urllib.parse import quote
from typing import Any

from flask import (
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask.views import MethodView
from werkzeug.utils import secure_filename


class BaseControl(MethodView):
    """Base class providing shared template rendering, form helpers, and defaults."""

    active_nav: str | None = None
    active_page: str | None = None
    template_name: str | None = None
    default_context: dict[str, Any] = {}

    def build_context(self, **kwargs: Any) -> dict[str, Any]:
        context: dict[str, Any] = dict(self.default_context)
        if self.active_nav is not None:
            context["active_nav"] = self.active_nav
        if self.active_page is not None:
            context["active_page"] = self.active_page
        context.update(kwargs)
        return context

    def render_view(
        self,
        template_name: str | None = None,
        status: int = 200,
        **kwargs: Any,
    ):
        target = template_name or self.template_name
        if not target:
            raise ValueError("No template_name configured for view.")
        rendered = render_template(target, **self.build_context(**kwargs))
        return rendered if status == 200 else (rendered, status)

    @staticmethod
    def field(name: str, default: str = "", strip: bool = True) -> str:
        value = request.form.get(name, default)
        return value.strip() if strip and isinstance(value, str) else value

    @staticmethod
    def notify_and_redirect(
        message: str,
        category: str,
        endpoint: str,
        **url_kwargs: Any,
    ):
        flash(message, category)
        return redirect(url_for(endpoint, **url_kwargs))


class PlaceholderControl(BaseControl):
    """Generic placeholder view for routes not yet wired to live data."""

    def get(self, *args: Any, **kwargs: Any):
        return self.render_view(**kwargs)

    def post(self, *args: Any, **kwargs: Any):
        return self.render_view(**kwargs)


# --- Admin ---
class BaseAdminControl(BaseControl):
    active_nav = "admin"
    template_name = "admin.html"

    def get(self):
        return self.render_view(safety_summary={})


# --- Alerts & Notifications ---
class BaseAlertsControl(BaseControl):
    active_nav = "alerts"
    active_page = "alerts"
    template_name = "heatmap.html"

    def get(self):
        return self.render_view(
            disaster_type=request.args.get("type", "all"),
            frame=request.args.get("frame", "5"),
            near_zone_id=request.args.get("near", "thamel"),
        )


class BaseMarkSafeControl(BaseControl):
    active_nav = "alerts"

    def post(self):
        self.field("region", "Kathmandu")
        return self.notify_and_redirect(
            "You are safe! Your check-in has been recorded.",
            "success",
            "alerts.notifications",
        )


class BaseAddContactControl(BaseControl):
    active_nav = "alerts"

    def post(self):
        name = self.field("name")
        phone = self.field("phone")
        relationship = self.field("relationship")
        ok = bool(name and phone)
        message = (
            "Emergency contact added."
            if ok
            else "Please provide both contact name and phone number."
        )
        return self.notify_and_redirect(
            message,
            "success" if ok else "error",
            "alerts.notifications",
            relationship=relationship,
        )


class BaseNotificationsControl(BaseControl):
    active_nav = "alerts"
    active_page = "alerts"
    template_name = "alerts.html"
    default_context = {
        "app_name": "ResponZa",
        "region": "Kathmandu",
        "notifications": [],
        "contacts": [],
    }

    def get(self):
        return self.render_view()


class BaseHistoryControl(BaseControl):
    active_nav = "alerts"
    template_name = "history.html"

    def get(self):
        return self.render_view(checkins=[])


# --- Auth ---
class BaseLoginControl(BaseControl):
    template_name = "login.html"

    @staticmethod
    def validate_password(password: str) -> str | None:
        if len(password) < 7:
            return "Password must contain at least 7 characters."
        if not any(char.isupper() for char in password):
            return "Password must contain at least one uppercase letter."
        if not any(not char.isalnum() for char in password):
            return "Password must contain at least one special character."
        return None

    def get(self):
        return self.render_view()

    def post(self):
        identity = self.field("identity")
        if not identity:
            flash("Please enter your email or phone number.", "error")
            return self.render_view()
        return self.notify_and_redirect(
            f"Signed in as {identity}.",
            "success",
            "dashboard.index",
        )


class BaseRegisterControl(BaseControl):
    template_name = "register.html"

    def get(self):
        return self.render_view()

    def post(self):
        fullname = self.field("fullname")
        password = self.field("password", strip=False)
        confirm = self.field("confirm_password", strip=False)
        if not fullname or password != confirm:
            flash("Please check your name and matching passwords.", "error")
            return self.render_view()
        return self.notify_and_redirect(
            "Account created! Please sign in.",
            "success",
            "auth.login",
        )


class BaseForgotPasswordControl(BaseControl):
    template_name = "forgot_password.html"

    def get(self):
        return self.render_view()

    def post(self):
        identity = self.field("identity")
        if not identity:
            flash("Please enter your email or phone number.", "error")
            return self.render_view()
        flash(
            "Your recovery request was received. OTP delivery is not connected yet.",
            "info",
        )
        return self.render_view()


# --- Dashboard & Map ---
class BaseDashboardControl(BaseControl):
    active_nav = "dashboard"
    template_name = "dashboard.html"

    def get(self):
        return self.render_view()


class BaseMapControl(BaseControl):
    active_nav = "map"
    template_name = "map.html"

    def get(self):
        return self.render_view()


# --- Incidents ---
class BaseIncidentsControl(BaseControl):
    active_nav = "incidents"
    template_name = "incidents.html"

    def get(self):
        return self.render_view(
            incidents=[],
            hazard_reports=[],
            pending_hazards=[],
            verified_hazards=[],
        )


class BaseIncidentDetailControl(BaseControl):
    active_nav = "incidents"
    template_name = "incident_detail.html"

    def get(self, incident_id: Any):
        if not incident_id:
            abort(404)
        return self.render_view(
            incident={"id": incident_id},
            elapsed=0,
            elapsed_label="0s",
            reported_ago="just now",
        )


# --- Reports, SOS & Media ---
class BaseAttachmentHandler:
    ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "mp4", "mov", "webm"}
    MAX_FILE_SIZE = 10 * 1024 * 1024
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
    def save(cls, files: list[Any]) -> list[str]:
        valid_files = [f for f in files if f and f.filename]
        if len(valid_files) > cls.MAX_ATTACHMENTS:
            raise ValueError("You can upload a maximum of 5 files.")

        folder = cls.upload_folder()
        saved: list[str] = []

        for file in valid_files:
            if not cls.allowed_file(file.filename):
                raise ValueError(
                    "Only JPG, JPEG, PNG, GIF, MP4, MOV and WEBM files are allowed."
                )
            file.seek(0, os.SEEK_END)
            size = file.tell()
            file.seek(0)
            if size > cls.MAX_FILE_SIZE:
                raise ValueError("Each attachment must be 10 MB or smaller.")

            safe_name = secure_filename(file.filename)
            if not safe_name:
                raise ValueError("Invalid attachment filename.")

            ext = safe_name.rsplit(".", 1)[1].lower()
            unique = f"{uuid.uuid4().hex}.{ext}"
            file.save(os.path.join(folder, unique))
            saved.append(unique)

        return saved


class BaseReportControl(BaseControl):
    active_nav = "report"
    template_name = "report.html"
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

    @staticmethod
    def sms_link() -> str:
        message = (
            "RESPONZA EMERGENCY REPORT\n"
            "Please describe your emergency and location.\n"
            "Include your name and the assistance required."
        )
        number = current_app.config.get("EMERGENCY_SMS_NUMBER", "")
        return f"sms:{number}?body={quote(message)}"

    def get(self):
        return self.render_view(
            help_types=[],
            services=[],
            emergency_categories=self.EMERGENCY_CATEGORIES,
            hazard_categories=self.HAZARD_CATEGORIES,
            sms_link=self.sms_link(),
        )


class BaseSubmitReportControl(BaseControl):
    active_nav = "report"

    def post(self):
        report_type = self.field("report_type")
        if report_type not in {"emergency", "hazard"}:
            return self.notify_and_redirect("Invalid report type.", "error", "report.index")

        title = self.field("title")
        category = self.field("category")
        location = self.field("location")
        description = self.field("description")

        if not all([title, category, location, description]):
            return self.notify_and_redirect(
                "Please complete all required fields.", "error", "report.index"
            )

        if len(title) > 120 or len(location) > 200 or len(description) > 3000:
            return self.notify_and_redirect(
                "One or more fields exceed the allowed length.", "error", "report.index"
            )

        valid_categories = (
            BaseReportControl.EMERGENCY_CATEGORIES
            if report_type == "emergency"
            else BaseReportControl.HAZARD_CATEGORIES
        )
        if category not in valid_categories:
            return self.notify_and_redirect(
                f"Invalid {report_type} category.", "error", "report.index"
            )

        try:
            attachments = BaseAttachmentHandler.save(request.files.getlist("attachments"))
            _report = {
                "id": uuid.uuid4().hex,
                "report_type": report_type,
                "title": title,
                "category": category,
                "location": location,
                "description": description,
                "attachments": attachments,
                "status": "Pending Verification" if report_type == "hazard" else "Reported",
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            msg = (
                "Hazard report submitted. It is waiting for moderator verification."
                if report_type == "hazard"
                else "Emergency report submitted successfully."
            )
            flash(msg, "success")
        except ValueError as err:
            flash(str(err), "error")
        except OSError:
            current_app.logger.exception("Report upload failed")
            flash("Unable to save your report. Please try again.", "error")

        return redirect(url_for("report.index"))


class BaseSosControl(BaseControl):
    active_nav = "report"
    template_name = "sos.html"

    def get(self):
        return self.render_view(
            types=[],
            selected="not-sure",
            command="",
            error=None,
            loc={},
        )

    def post(self):
        selected = self.field("etype", "not-sure")
        mode = self.field("mode", "tap")
        command = self.field("command")
        triggers = {"help", "sos", "emergency"}

        if mode == "voice" and not any(t in command.lower() for t in triggers):
            return self.render_view(
                types=[],
                selected=selected,
                command=command,
                error=(
                    'No trigger word heard. Say or type '
                    '"help", "SOS" or "emergency" in the voice box.'
                ),
                loc={},
            )

        ref = uuid.uuid4().hex[:8]
        return redirect(url_for("report.sos_sent", ref=ref))


class BaseSosSentControl(BaseControl):
    active_nav = "report"
    template_name = "sos_sent.html"

    def get(self, ref: str):
        return self.render_view(alert={"ref": ref}, loc={})


class BaseMediaControl(BaseControl):
    active_nav = "report"
    template_name = "media.html"

    def get(self):
        return self.render_view(types=[], selected="not-sure", loc={})

    def post(self):
        files = request.files.getlist("media")
        wants_json = request.headers.get("X-Requested-With") == "XMLHttpRequest"
        try:
            saved = BaseAttachmentHandler.save(files)
        except ValueError as err:
            if wants_json:
                return jsonify({"ok": False, "error": str(err)}), 400
            return self.render_view(
                status=400,
                types=[],
                selected=self.field("etype", "not-sure"),
                loc={},
                error=str(err),
            )

        ref = uuid.uuid4().hex[:8]
        if wants_json:
            return jsonify({"ok": True, "redirect": url_for("report.media_sent", ref=ref, count=len(saved))})
        return redirect(url_for("report.media_sent", ref=ref))


class BaseMediaSentControl(BaseControl):
    active_nav = "report"
    template_name = "media_sent.html"

    def get(self, ref: str):
        return self.render_view(report={"ref": ref}, loc={})


class BaseRequestHelpControl(BaseControl):
    active_nav = "report"

    def post(self):
        emergency_type = self.field("emergency_type")
        ok = bool(emergency_type)
        message = (
            f"Help request recorded for {emergency_type}."
            if ok
            else "Please select an emergency type."
        )
        return self.notify_and_redirect(
            message,
            "success" if ok else "error",
            "report.index",
        )


# --- Responders ---
class BaseRespondersControl(BaseControl):
    active_nav = "responders"
    template_name = "responders.html"

    @staticmethod
    def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        radius = 6371.0
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return radius * 2 * math.asin(math.sqrt(a))

    @classmethod
    def get_recommendations(cls) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        incident = {
            "id": 1,
            "type": "Medical Emergency",
            "location": "Kathmandu",
            "lat": 27.7172,
            "lon": 85.3240,
            "skills": ["medical"],
            "equipment": ["ambulance"],
        }
        return incident, []

    def get(self):
        incident, recommendations = self.get_recommendations()
        return self.render_view(
            incident=incident,
            recommendations=recommendations,
            assignments=[],
        )

    def post(self):
        responder_id = request.form.get("responder_id", type=int)
        if not responder_id:
            return self.notify_and_redirect(
                "Responder is unavailable or unsuitable.",
                "error",
                "responders.index",
            )
        return self.notify_and_redirect(
            "Responder assignment placeholder processed.",
            "success",
            "responders.index",
        )


# --- Security ---
class BaseSecurityControl(BaseControl):
    active_nav = "security"
    template_name = "security.html"

    def get(self):
        show_policy = request.args.get("policy") == "1"
        return self.render_view(show_policy=show_policy)


class BaseSaveConsentControl(BaseControl):
    active_nav = "security"

    def post(self):
        return self.notify_and_redirect(
            "Consent preferences saved.",
            "success",
            "security.index",
        )


class BaseRequestDeletionControl(BaseControl):
    active_nav = "security"

    def post(self):
        return self.notify_and_redirect(
            "Account deletion request updated.",
            "success",
            "security.index",
        )