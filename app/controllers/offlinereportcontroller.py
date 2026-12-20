"""Offline & SMS emergency report controllers (/offline-report)."""

from flask import (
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

from app.utils.auth_guards import login_required
from app.utils.offlinereport_data import OfflineReportData


def _wants_json() -> bool:
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


class OfflineReportView(MethodView):
    """Render the offline & SMS reporting page."""

    decorators = [login_required]

    def get(self):
        user_id = session.get("user_id")
        number = current_app.config.get("EMERGENCY_SMS_NUMBER", "")
        return render_template(
            "offlinereport.html",
            active_nav="offline_report",
            emergency_types=OfflineReportData.EMERGENCY_TYPES,
            reports=OfflineReportData.list_for_user(user_id),
            battery_saver=OfflineReportData.get_battery_saver(user_id),
            sms_number=number,
            sms_template=OfflineReportData.build_sms_message(),
            min_description_length=OfflineReportData.MIN_DESCRIPTION_LENGTH,
            max_description_length=OfflineReportData.MAX_DESCRIPTION_LENGTH,
        )


class SubmitOfflineReportView(MethodView):
    """Store an offline emergency report and mark it for verification."""

    decorators = [login_required]

    def post(self):
        user_id = session.get("user_id")
        ok, cleaned, error = OfflineReportData.validate_payload(
            request.form.get("emergency_type", ""),
            request.form.get("location", ""),
            request.form.get("description", ""),
        )

        if not ok:
            if _wants_json():
                return jsonify({"ok": False, "error": error}), 400
            flash(error, "error")
            return redirect(url_for("offline_report.index"))

        report = OfflineReportData.create_report(
            user_id=user_id,
            emergency_type=cleaned["emergency_type"],
            location=cleaned["location"],
            description=cleaned["description"],
            source="offline",
            contact_phone=request.form.get("contact_phone", ""),
            synced=True,
        )

        message = (
            "Offline report saved and marked as Pending Verification. "
            f"Reference ID: {report['reference_id']}."
        )
        if _wants_json():
            return jsonify(
                {
                    "ok": True,
                    "reference_id": report["reference_id"],
                    "verification_status": report["verification_status"],
                    "message": message,
                }
            )
        flash(message, "success")
        return redirect(url_for("offline_report.index"))


class SmsReportView(MethodView):
    """Record an SMS emergency report and mark it for verification."""

    decorators = [login_required]

    def post(self):
        user_id = session.get("user_id")
        message_text = request.form.get("message", "")
        contact_phone = request.form.get("contact_phone", "")

        report, error = OfflineReportData.create_sms_report(
            user_id=user_id,
            message=message_text,
            contact_phone=contact_phone,
        )
        if error:
            if _wants_json():
                return jsonify({"ok": False, "error": error}), 400
            flash(error, "error")
            return redirect(url_for("offline_report.index"))

        message = (
            "SMS report recorded and marked as Pending Verification. "
            f"Reference ID: {report['reference_id']}."
        )
        if _wants_json():
            return jsonify(
                {
                    "ok": True,
                    "reference_id": report["reference_id"],
                    "verification_status": report["verification_status"],
                    "message": message,
                }
            )
        flash(message, "success")
        return redirect(url_for("offline_report.index"))


class SyncOfflineReportsView(MethodView):
    """Sync queued local reports or pending offline reports when online."""

    decorators = [login_required]

    def post(self):
        user_id = session.get("user_id")
        payload = request.get_json(silent=True)

        queued_reports = None
        if isinstance(payload, dict) and "reports" in payload:
            queued_reports = payload.get("reports") or []
        elif isinstance(payload, list):
            queued_reports = payload

        synced, errors = OfflineReportData.sync_pending(user_id, queued_reports)
        response = {
            "ok": len(errors) == 0 or len(synced) > 0,
            "synced_count": len(synced),
            "reference_ids": [item["reference_id"] for item in synced],
            "verification_status": "Pending Verification",
            "errors": errors,
        }
        if synced:
            response["message"] = (
                f"Synced {len(synced)} report(s). "
                "Synced offline reports are marked as Pending Verification."
            )
        elif errors:
            response["message"] = errors[0]
        else:
            response["message"] = "No pending offline reports to sync."

        if _wants_json() or request.is_json:
            return jsonify(response), 200 if response["ok"] else 400

        flash(response["message"], "success" if response["ok"] else "error")
        return redirect(url_for("offline_report.index"))


class BatterySaverView(MethodView):
    """Turn battery-saver mode on or off for the current user."""

    decorators = [login_required]

    def post(self):
        user_id = session.get("user_id")
        if request.is_json:
            raw = (request.get_json(silent=True) or {}).get("enabled")
        else:
            # A checked checkbox sends enabled=1; an unchecked one sends nothing.
            raw = request.form.get("enabled")
        if isinstance(raw, bool):
            enabled = raw
        else:
            enabled = str(raw or "").strip().lower() in {"1", "true", "on", "yes"}

        saved = OfflineReportData.set_battery_saver(user_id, enabled)
        message = (
            "Battery-saver mode is on. Background sync checks are reduced."
            if saved
            else "Battery-saver mode is off. Background sync is active."
        )

        if _wants_json() or request.is_json:
            return jsonify({"ok": True, "battery_saver": saved, "message": message})

        flash(message, "success")
        return redirect(url_for("offline_report.index"))
