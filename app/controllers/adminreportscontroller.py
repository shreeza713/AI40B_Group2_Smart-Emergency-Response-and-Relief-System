"""Admin-only emergency report control controllers (/admin/reports)."""

import csv
from io import StringIO
from datetime import date
import json

from flask import (
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    Response,
    session,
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
            status_choices=EmergencyReport.STATUS_CHOICES,
            selected_status=status,
            selected_type=emergency_type,
            search_query=search,
            **counts,
        )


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

        try:
            count = EmergencyReport.admin_anonymized_export_count(**filters)
        except Exception:
            current_app.logger.exception("Failed to count anonymized incident exports")
            return jsonify({"error": "Unable to prepare the export preview."}), 500

        return jsonify({"count": count})


class AdminAnonymizedExportView(MethodView):
    """Download anonymized incident data in CSV or JSON format."""

    decorators = [admin_required]

    def get(self):
        filters, error = _parse_export_filters(request.args)
        if error:
            return jsonify({"error": error}), 400

        export_format = (request.args.get("format") or "csv").strip().lower()

        try:
            records = EmergencyReport.admin_anonymized_export(
                **filters,
                export_salt=current_app.config.get(
                    "ANONYMIZED_EXPORT_SALT",
                    "",
                ),
            )
        except Exception:
            current_app.logger.exception("Failed to prepare anonymized incident export")
            return jsonify({"error": "Download failed. Please try again."}), 500

        if not records:
            return jsonify({"error": "No matching incident records found."}), 404

        filename = f"anonymized-incidents-{date.today().isoformat()}.{export_format}"
        administrator_id = session.get("user_id")

        if export_format == "json":
            body = json.dumps(records, ensure_ascii=False, indent=2)
            response = Response(
                body,
                mimetype="application/json",
                headers={
                    "Content-Disposition": f'attachment; filename="{filename}"',
                    "Cache-Control": "no-store",
                },
            )
            current_app.logger.info(
                "Anonymized incident export: administrator_id=%s format=%s records=%s",
                administrator_id,
                export_format,
                len(records),
            )
            return response

        output = StringIO(newline="")
        fieldnames = [
            "anonymous_id",
            "emergency_type",
            "severity",
            "submitted_month",
            "status",
            "is_duplicate",
        ]
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            writer.writerow(
                {
                    key: _csv_safe(value)
                    for key, value in record.items()
                }
            )

        response = Response(
            "\ufeff" + output.getvalue(),
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
            },
        )
        current_app.logger.info(
            "Anonymized incident export: administrator_id=%s format=%s records=%s",
            administrator_id,
            export_format,
            len(records),
        )
        return response


def _parse_export_filters(args):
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

    if parsed_from and parsed_to and parsed_from > parsed_to:
        return None, "The from date cannot be after the to date."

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


def _csv_safe(value):
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text
