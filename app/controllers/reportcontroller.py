import os
from uuid import uuid4

from flask import current_app, jsonify, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename

from app.controllers.basecontroller import BaseController
from app.models.reportmodel import Report
from app.models.sosmodel import (
    DEFAULT_LOCATION,
    EMERGENCY_TYPES,
    SosAlert,
    heard_trigger,
)


class ReportController(BaseController):
    PHOTO_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
    VIDEO_EXTENSIONS = {"mp4", "webm", "mov", "m4v"}
    MAX_PHOTOS = 3
    MAX_PHOTO_BYTES = 10 * 1024 * 1024
    MAX_VIDEO_BYTES = 25 * 1024 * 1024

    def index(self):
        return render_template("report.html", active_nav="report")

    def sos(self):
        error = None
        selected = "not-sure"
        command = ""
        if request.method == "POST":
            selected = request.form.get("etype", "not-sure")
            mode = request.form.get("mode", "tap")
            command = request.form.get("command", "").strip()
            if mode == "voice" and not heard_trigger(command):
                error = (
                    'No trigger word heard. Say or type "help", "SOS" or '
                    '"emergency" in the voice box.'
                )
            else:
                alert = SosAlert(selected, mode, command)
                alert.save()
                return redirect(url_for("report.sos_sent", ref=alert.ref))
        return render_template(
            "sos.html",
            active_nav="report",
            types=EMERGENCY_TYPES,
            selected=selected,
            command=command,
            error=error,
            loc=DEFAULT_LOCATION,
        )

    def sos_sent(self, ref):
        alert = SosAlert.find_by_ref(ref)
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

    def media(self):
        if request.method == "GET":
            return render_template(
                "media.html",
                active_nav="report",
                types=EMERGENCY_TYPES,
                selected="not-sure",
                loc=DEFAULT_LOCATION,
            )

        files = request.files.getlist("media")
        ok_files, error = self.check_files(files)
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
        saved = self.save_files(ok_files, compressed_names)
        report = Report(
            request.form.get("etype", "not-sure"),
            request.form.get("description", ""),
            saved,
        )
        report.save()

        if wants_json:
            return jsonify(
                {"ok": True, "redirect": url_for("report.media_sent", ref=report.ref)}
            )
        return redirect(url_for("report.media_sent", ref=report.ref))

    def media_sent(self, ref):
        report = Report.find_by_ref(ref)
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

    def extension_of(self, filename):
        filename = filename or ""
        if "." not in filename:
            return ""
        return filename.rsplit(".", 1)[-1].lower()

    def kind_of(self, filename):
        ext = self.extension_of(filename)
        if ext in self.PHOTO_EXTENSIONS:
            return "photo"
        if ext in self.VIDEO_EXTENSIONS:
            return "video"
        return None

    def human_size(self, size):
        if size >= 1024 * 1024:
            return "%.1f MB" % (size / (1024 * 1024))
        return "%d KB" % max(1, size // 1024)

    def check_files(self, files):
        photos = [file for file in files if self.kind_of(file.filename) == "photo"]
        videos = [file for file in files if self.kind_of(file.filename) == "video"]
        rejected = len(files) - len(photos) - len(videos)

        if rejected:
            return (
                None,
                "That file type is not allowed. Use JPG, PNG or WEBP photos, or an MP4, WEBM or MOV video.",
            )
        if not photos and not videos:
            return None, "Choose at least one photo or video to attach."
        if videos and (len(videos) > 1 or photos):
            return None, "Attach up to 3 photos or exactly 1 short video, not both."
        if len(photos) > self.MAX_PHOTOS:
            return None, "Up to 3 photos per report."
        for file in photos:
            if file.content_length and file.content_length > self.MAX_PHOTO_BYTES:
                return None, "Each photo must be 10 MB or smaller."
        for file in videos:
            if file.content_length and file.content_length > self.MAX_VIDEO_BYTES:
                return None, "The video must be 25 MB or smaller."
        return photos + videos, None

    def save_files(self, files, compressed_names):
        saved = []
        for file in files:
            name = "%s-%s" % (uuid4().hex[:8], secure_filename(file.filename))
            path = os.path.join(current_app.config["UPLOAD_FOLDER"], name)
            file.save(path)
            size = file.content_length or os.path.getsize(path)
            saved.append(
                {
                    "kind": self.kind_of(file.filename),
                    "filename": name,
                    "size": self.human_size(size),
                    "compressed": file.filename in compressed_names,
                }
            )
        return saved
