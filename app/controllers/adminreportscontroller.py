"""Admin-only emergency report control controllers (/admin/reports)."""

from flask import current_app, flash, redirect, render_template, request, url_for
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
