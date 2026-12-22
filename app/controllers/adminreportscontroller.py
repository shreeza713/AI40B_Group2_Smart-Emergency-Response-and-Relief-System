"""Admin-only emergency report control controllers (/admin/reports)."""

from flask import (
    current_app,
    flash,
    redirect,
    render_template,
    request,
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


class AdminReportSeverityView(MethodView):
    decorators = [admin_required]

    def post(self, report_id: int):
        severity = request.form.get("severity", "").strip()
        next_url = request.form.get("next", "").strip()
        try:
            ok = EmergencyReport.set_severity_override(
                report_id=report_id,
                severity=severity,
                admin_name=session.get("user_name") or "Admin",
            )
            if ok and severity.lower() in ("auto", "automatic", ""):
                flash("Report severity returned to automatic.", "success")
            elif ok:
                flash("Report severity override saved.", "success")
            else:
                flash("Report not found.", "error")
        except ValueError as err:
            flash(str(err), "error")
        except Exception:
            current_app.logger.exception("Failed to override report severity")
            flash("Unable to update the report severity.", "error")

        if next_url.startswith("/admin/reports"):
            return redirect(next_url)
        return redirect(url_for("admin_reports.index"))


class AdminReportEditView(MethodView):
    decorators = [admin_required]

    def get(self, report_id: int):
        report = EmergencyReport.find_admin_by_id(report_id)
        if not report:
            flash("Report not found.", "error")
            return redirect(url_for("admin_reports.index"))
        return render_template(
            "admin_report_edit.html",
            active_nav="admin_reports",
            report=report,
            emergency_types=EmergencyReport.EMERGENCY_TYPES,
            form_data={
                "emergency_type": report["emergency_type"],
                "description": report["description"],
            },
            next_url=request.args.get("next", "").strip(),
        )

    def post(self, report_id: int):
        emergency_type = request.form.get("emergency_type", "").strip()
        description = request.form.get("description", "").strip()
        next_url = request.form.get("next", "").strip()
        # Re-check the edited text before saving and re-running the analyzer.
        valid, cleaned, error = EmergencyReport.validate_analysis_payload(
            emergency_type, description
        )
        if not valid:
            report = EmergencyReport.find_admin_by_id(report_id)
            if not report:
                flash("Report not found.", "error")
                return redirect(url_for("admin_reports.index"))
            flash(error, "error")
            return (
                render_template(
                    "admin_report_edit.html",
                    active_nav="admin_reports",
                    report=report,
                    emergency_types=EmergencyReport.EMERGENCY_TYPES,
                    form_data={
                        "emergency_type": emergency_type,
                        "description": description,
                    },
                    next_url=next_url,
                ),
                400,
            )
        try:
            updated = EmergencyReport.update_details(
                report_id=report_id,
                emergency_type=cleaned["emergency_type"],
                description=cleaned["description"],
                window_minutes=current_app.config.get(
                    "DUPLICATE_REPORT_WINDOW_MINUTES", 60
                ),
                distance_km=current_app.config.get(
                    "DUPLICATE_REPORT_DISTANCE_KM", 1.0
                ),
            )
            if updated:
                flash("Report re-evaluated after edit.", "success")
            else:
                flash("Report not found.", "error")
        except ValueError as err:
            flash(str(err), "error")
        except Exception:
            current_app.logger.exception("Failed to re-evaluate report after edit")
            flash("Unable to update the report.", "error")

        if next_url.startswith("/admin/reports"):
            return redirect(next_url)
        return redirect(url_for("admin_reports.index"))
