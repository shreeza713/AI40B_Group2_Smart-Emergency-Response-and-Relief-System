"""Admin-only emergency report control controllers (/admin/reports)."""

import csv
from io import StringIO
from datetime import date, datetime, timezone
import json
import time

from flask import (
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    Response,
    session,
    stream_with_context,
    url_for,
)
from flask.views import MethodView

from app.models.emergency_report import EmergencyReport
from app.utils.auth_guards import admin_required


class AdminReportsView(MethodView):
    """List all emergency reports with filters and management controls."""

    decorators = [admin_required]

    def get(self):
        status = request.args.get("status", "all").strip()
        emergency_type = request.args.get("type", "all").strip()
        search = request.args.get("q", "").strip()

        reports = []
        try:
            # Filters come from the query string so a refresh keeps the same queue.
            reports = EmergencyReport.admin_list(
                status=status,
                emergency_type=emergency_type,
                search=search,
            )
        except Exception:
            current_app.logger.exception("Failed to load admin reports")
            flash("Unable to load emergency reports from MySQL.", "error")

        counts = {
            "total_reports": 0,
            "active_reports": 0,
            "critical_reports": 0,
            "suspected_reports": 0,
            "urgent_reports": 0,
            "escalated_reports": 0,
        }
        try:
            counts = EmergencyReport.admin_counts()
        except Exception:
            current_app.logger.exception("Failed to load admin report counts")

        return render_template(
            "admin_reports.html",
            active_nav="admin_reports",
            reports=reports,
            emergency_types=EmergencyReport.EMERGENCY_TYPES,
            severity_levels=EmergencyReport.SEVERITY_LEVELS,
            status_choices=EmergencyReport.STATUS_CHOICES,
            selected_status=status,
            selected_type=emergency_type,
            search_query=search,
            **counts,
        )


class AdminReportEditView(MethodView):
    """Edit a report's description/type and re-run its analysis."""

    decorators = [admin_required]

    @staticmethod
    def _render_form(report, form_data, next_url, status=200):
        response = render_template(
            "admin_report_edit.html",
            active_nav="admin_reports",
            report=report,
            emergency_types=EmergencyReport.EMERGENCY_TYPES,
            form_data=form_data,
            next_url=next_url,
        )
        return response, status

    def get(self, report_id: int):
        report = EmergencyReport.find_admin_by_id(report_id)
        if not report:
            abort(404)

        next_url = request.args.get("next", "").strip()
        if not next_url.startswith("/admin/reports"):
            next_url = url_for("admin_reports.index")
        return self._render_form(
            report,
            {
                "emergency_type": report.get("emergency_type", ""),
                "description": report.get("description", ""),
            },
            next_url,
        )

    def post(self, report_id: int):
        report = EmergencyReport.find_admin_by_id(report_id)
        if not report:
            abort(404)

        form_data = {
            "emergency_type": request.form.get("emergency_type", ""),
            "description": request.form.get("description", ""),
        }
        next_url = request.form.get("next", "").strip()
        if not next_url.startswith("/admin/reports"):
            next_url = url_for("admin_reports.index")

        try:
            updated_report = EmergencyReport.update_details(
                report_id=report_id,
                emergency_type=form_data["emergency_type"],
                description=form_data["description"],
            )
        except ValueError as exc:
            flash(str(exc), "error")
            return self._render_form(report, form_data, next_url, status=400)
        except Exception:
            current_app.logger.exception("Failed to edit emergency report")
            flash("Unable to update the report.", "error")
            return self._render_form(report, form_data, next_url, status=500)

        if not updated_report:
            abort(404)

        flash("Report re-evaluated after edit.", "success")
        return redirect(next_url)


class AdminReportUpdateView(MethodView):
    """Update the status and assigned resources of one report."""

    decorators = [admin_required]

    def post(self, report_id: int):
        status = request.form.get("status", "").strip()
        assigned_resources = request.form.get("assigned_resources", "").strip()
        try:
            ok = EmergencyReport.admin_update(
                report_id=report_id,
                status=status,
                assigned_resources=assigned_resources,
            )
            flash(
                "Report updated." if ok else "Report not found.",
                "success" if ok else "error",
            )
        except ValueError as err:
            flash(str(err), "error")
        except Exception:
            current_app.logger.exception("Failed to update report")
            flash("Unable to update the report.", "error")

        # Only allow redirects back inside the admin report pages.
        next_url = request.form.get("next", "").strip()
        if next_url.startswith("/admin/reports"):
            return redirect(next_url)
        return redirect(url_for("admin_reports.index"))


class AdminReportSeverityView(MethodView):
    """Save or clear an administrator's report-severity override."""

    decorators = [admin_required]

    def post(self, report_id: int):
        severity = request.form.get("severity", "").strip()
        try:
            updated = EmergencyReport.set_severity_override(
                report_id=report_id,
                severity=severity,
                admin_name=session.get("user_name") or "Admin",
            )
            if not updated:
                flash("Report not found.", "error")
            elif severity.lower() in ("auto", "automatic", ""):
                flash("Report severity returned to automatic.", "success")
            else:
                flash("Report severity override saved.", "success")
        except ValueError as exc:
            flash(str(exc), "error")
        except Exception:
            current_app.logger.exception("Failed to override report severity")
            flash("Unable to update report severity.", "error")

        next_url = request.form.get("next", "").strip()
        if next_url.startswith("/admin/reports"):
            return redirect(next_url)
        return redirect(url_for("admin_reports.index"))


class AdminReportDeleteView(MethodView):
    """Delete one emergency report."""

    decorators = [admin_required]

    def post(self, report_id: int):
        try:
            ok = EmergencyReport.admin_delete(report_id)
            flash(
                "Report deleted." if ok else "Report not found.",
                "success" if ok else "error",
            )
        except Exception:
            current_app.logger.exception("Failed to delete report")
            flash("Unable to delete the report.", "error")

        next_url = request.form.get("next", "").strip()
        if next_url.startswith("/admin/reports"):
            return redirect(next_url)
        return redirect(url_for("admin_reports.index"))


class AdminDataExportView(MethodView):
    """Render the administrator Data Export page."""

    decorators = [admin_required]

    def get(self):
        return render_template(
            "admin_data_export.html",
            active_nav="admin_data_export",
        )


class AdminAnonymizedExportPreviewView(MethodView):
    """Return the number of records matching an anonymized export request."""

    decorators = [admin_required]

    def get(self):
        filters, error = _parse_export_filters(request.args)
        if error:
            return jsonify({"error": error}), 400

        limited, retry_after = _apply_export_rate_limit(
            "last_anonymized_export_preview",
            current_app.config.get("ANONYMIZED_EXPORT_PREVIEW_MIN_INTERVAL_SECONDS", 3),
        )
        if limited:
            response = jsonify({"error": "Please wait before refreshing the export preview."})
            response.status_code = 429
            response.headers["Retry-After"] = str(retry_after)
            return response

        try:
            count = EmergencyReport.admin_anonymized_export_count(**filters)
        except Exception:
            current_app.logger.exception("Failed to count anonymized incident exports")
            return jsonify({"error": "Unable to prepare the export preview."}), 500

        return jsonify(
            {
                "count": count,
                "max_records": current_app.config.get(
                    "ANONYMIZED_EXPORT_MAX_RECORDS",
                    50000,
                ),
            }
        )


class AdminAnonymizedExportView(MethodView):
    """Download anonymized incident data in CSV or JSON format."""

    decorators = [admin_required]

    def get(self):
        filters, error = _parse_export_filters(request.args)
        if error:
            return jsonify({"error": error}), 400

        export_format = (request.args.get("format") or "csv").strip().lower()
        limited, retry_after = _apply_export_rate_limit(
            "last_anonymized_export_download",
            current_app.config.get("ANONYMIZED_EXPORT_MIN_INTERVAL_SECONDS", 30),
        )
        if limited:
            response = jsonify({"error": "Please wait before requesting another export."})
            response.status_code = 429
            response.headers["Retry-After"] = str(retry_after)
            _log_export_event(export_format, filters, 0, False, "rate_limited")
            return response

        try:
            matching_count = EmergencyReport.admin_anonymized_export_count(**filters)
        except Exception:
            current_app.logger.exception("Failed to count anonymized incident export")
            _log_export_event(export_format, filters, 0, False, "count_failed")
            return jsonify({"error": "Download failed. Please try again."}), 500

        if not matching_count:
            _log_export_event(export_format, filters, 0, False, "no_matching_records")
            return jsonify({"error": "No matching incident records found."}), 404

        maximum = current_app.config.get("ANONYMIZED_EXPORT_MAX_RECORDS", 50000)
        if matching_count > maximum:
            _log_export_event(export_format, filters, matching_count, False, "limit_exceeded")
            return jsonify(
                {
                    "error": (
                        f"Export contains {matching_count} records, above the "
                        f"maximum of {maximum}. Add filters and try again."
                    )
                }
            ), 413

        try:
            records = iter(EmergencyReport.admin_anonymized_export(**filters))
            first_record = next(records, None)
        except Exception:
            current_app.logger.exception("Failed to start anonymized incident export")
            _log_export_event(export_format, filters, matching_count, False, "query_failed")
            return jsonify({"error": "Download failed. Please try again."}), 500

        if first_record is None:
            _log_export_event(export_format, filters, 0, False, "no_matching_records")
            return jsonify({"error": "No matching incident records found."}), 404

        filename = f"anonymized-incidents-{datetime.now(timezone.utc):%Y-%m-%d}.{export_format}"
        headers = {
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store, private, max-age=0",
            "Pragma": "no-cache",
            "X-Content-Type-Options": "nosniff",
        }
        audit_state = {"logged": False}
        response = Response(
            stream_with_context(
                _stream_export(
                    records,
                    first_record,
                    export_format,
                    filters,
                    audit_state,
                )
            ),
            content_type=(
                "text/csv; charset=utf-8"
                if export_format == "csv"
                else "application/json; charset=utf-8"
            ),
            headers=headers,
        )
        response.call_on_close(lambda: _close_iterator(records))
        response.call_on_close(
            lambda: _log_unconsumed_export(export_format, filters, audit_state)
        )
        return response


def _parse_export_filters(args):
    allowed_keys = {
        "from_date",
        "to_date",
        "emergency_type",
        "severity",
        "status",
        "format",
    }
    if set(args.keys()) - allowed_keys:
        return None, "Unsupported export filter."
    if any(len(args.getlist(key)) != 1 for key in args.keys()):
        return None, "Each export filter must be supplied only once."

    from_date = (args.get("from_date") or "").strip()
    to_date = (args.get("to_date") or "").strip()
    emergency_type = (args.get("emergency_type") or "all").strip()
    severity = (args.get("severity") or "all").strip()
    status = (args.get("status") or "all").strip()
    export_format = (args.get("format") or "csv").strip().lower()

    try:
        parsed_from = date.fromisoformat(from_date) if from_date else None
        parsed_to = date.fromisoformat(to_date) if to_date else None
    except ValueError:
        return None, "Please enter valid from and to dates."

    if (from_date and parsed_from.isoformat() != from_date) or (
        to_date and parsed_to.isoformat() != to_date
    ):
        return None, "Please enter dates in YYYY-MM-DD format."

    if parsed_from and parsed_to and parsed_from > parsed_to:
        return None, "The from date cannot be after the to date."
    if (parsed_from and parsed_from > date.today()) or (
        parsed_to and parsed_to > date.today()
    ):
        return None, "Dates cannot be in the future."

    if emergency_type != "all" and emergency_type not in EmergencyReport.EMERGENCY_TYPES:
        return None, "Please select a valid emergency type."
    if severity != "all" and severity not in EmergencyReport.SEVERITY_LEVELS:
        return None, "Please select a valid severity."
    if status != "all" and status not in EmergencyReport.STATUS_CHOICES:
        return None, "Please select a valid status."
    if export_format not in ("csv", "json"):
        return None, "Please select CSV or JSON."

    return {
        "from_date": parsed_from,
        "to_date": parsed_to,
        "emergency_type": emergency_type,
        "severity": severity,
        "status": status,
    }, None


def _apply_export_rate_limit(session_key, interval_seconds):
    now = time.time()
    last_request = session.get(session_key)
    if last_request is not None:
        remaining = interval_seconds - (now - last_request)
        if remaining > 0:
            return True, max(1, int(remaining))
    session[session_key] = now
    return False, 0


def _stream_export(records, first_record, export_format, filters, audit_state):
    fieldnames = (
        "anonymous_id",
        "emergency_type",
        "severity",
        "submitted_month",
        "status",
        "is_duplicate",
    )
    exported_count = 0
    completed = False

    try:
        if export_format == "csv":
            yield "\ufeff" + _csv_row(fieldnames)
            for record in _records_with_first(records, first_record):
                row = _csv_row(
                    [_csv_safe(record.get(key, "")) for key in fieldnames],
                )
                exported_count += 1
                yield row
        else:
            yield "["
            for record in _records_with_first(records, first_record):
                if exported_count:
                    yield ","
                serialized = json.dumps(
                    record,
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
                exported_count += 1
                yield serialized
            yield "]"
        completed = True
    except Exception:
        current_app.logger.exception("Anonymized incident export stream failed")
        raise
    finally:
        _close_iterator(records)
        _log_export_event(
            export_format,
            filters,
            exported_count,
            completed,
            "completed" if completed else "stream_failed",
        )
        audit_state["logged"] = True


def _records_with_first(records, first_record):
    yield first_record
    yield from records


def _close_iterator(records):
    close = getattr(records, "close", None)
    if close is not None:
        close()


def _csv_row(values):
    output = StringIO(newline="")
    csv.writer(output).writerow(values)
    return output.getvalue()


def _log_export_event(export_format, filters, record_count, succeeded, outcome):
    current_app.logger.info(
        "Anonymized incident export audit: administrator_id=%s utc_time=%s "
        "format=%s filters=%s records=%s succeeded=%s outcome=%s",
        session.get("user_id"),
        datetime.now(timezone.utc).isoformat(),
        export_format,
        filters,
        record_count,
        succeeded,
        outcome,
    )


def _log_unconsumed_export(export_format, filters, audit_state):
    if not audit_state["logged"]:
        _log_export_event(export_format, filters, 0, False, "stream_not_consumed")
        audit_state["logged"] = True


def _csv_safe(value):
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text
