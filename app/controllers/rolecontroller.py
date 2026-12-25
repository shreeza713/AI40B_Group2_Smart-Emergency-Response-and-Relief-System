"""Role workspace and role-specific feature pages (User Stories 1.5 and 6-10)."""

import csv
import io
from collections import Counter

from flask import Response, flash, redirect, render_template, request, session, url_for
from flask.views import MethodView

from app.models.assignmentmodel import AssignmentModel
from app.models.disasterriskmodel import DisasterRiskModel
from app.models.donationmodel import DonationModel
from app.models.emergency_report import EmergencyReport
from app.models.feedbackmodel import FeedbackModel
from app.models.role import RoleModel
from app.models.user import User
from app.utils.auth_guards import login_required, role_feature_required
from app.utils.db import get_db_connection


def _session_account():
    user_id = session.get("user_id")
    role = (session.get("user_role") or "").lower()
    user = User.find_by_id(user_id) if user_id else {}
    role_keys = RoleModel.get_user_roles(user_id, role)
    return user or {}, role, role_keys


def _base_template():
    role = (session.get("user_role") or "").lower()
    return "admin_base.html" if role == "admin" else "base.html"


class RoleWorkspaceView(MethodView):
    """Show the role-based features available to the signed-in account."""

    decorators = [login_required]

    def get(self):
        user, role, role_keys = _session_account()
        features = RoleModel.features_for(role, role_keys)
        return render_template(
            "workspace.html",
            active_nav="workspace",
            profile_user=user,
            account_role=role,
            role_keys=role_keys,
            role_labels=RoleModel.get_role_labels(role_keys),
            role_catalog=RoleModel.get_role_catalog(),
            features=features,
            base_template=_base_template(),
        )


class RoleSheltersView(MethodView):
    """Show relief camp shelter availability (User Story 6.2)."""

    decorators = [login_required, role_feature_required("shelters")]

    def get(self):
        camps = []
        try:
            connection = get_db_connection()
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT id, camp_name, location, capacity,
                               COALESCE(occupancy, 0) AS occupancy,
                               is_active
                        FROM relief_camps
                        WHERE is_active = 1
                        ORDER BY camp_name
                        """
                    )
                    camps = list(cursor.fetchall() or [])
            finally:
                connection.close()
        except Exception:
            camps = []

        for camp in camps:
            capacity = int(camp.get("capacity") or 0)
            occupied = int(camp.get("occupancy") or 0)
            camp["available"] = max(capacity - occupied, 0) if capacity else 0
            if capacity and occupied >= capacity:
                camp["status"] = "Full"
            elif capacity and occupied >= capacity * 0.85:
                camp["status"] = "Almost full"
            else:
                camp["status"] = "Open"

        return render_template(
            "role_shelters.html",
            active_nav="workspace",
            camps=camps,
            base_template=_base_template(),
        )


class RoleDonationsView(MethodView):
    """Record donations and show the public ledger (User Story 7.2)."""

    decorators = [login_required, role_feature_required("donations")]

    def _context(self):
        try:
            donations = DonationModel.recent()
            summary = DonationModel.summary()
        except Exception:
            donations = []
            summary = {"donation_count": 0, "cash_total": 0.0, "in_kind_units": 0}
        is_admin_view = (session.get("user_role") or "").lower() == "admin"
        return {
            "active_nav": "admin_donations" if is_admin_view else "workspace",
            "donations": donations,
            "summary": summary,
            "is_admin_view": is_admin_view,
            "base_template": _base_template(),
        }

    def get(self):
        return render_template("role_donations.html", **self._context())

    def post(self):
        user, _role, _role_keys = _session_account()
        try:
            donation = DonationModel.create(
                user_id=user.get("id"),
                donor_name=request.form.get("donor_name", ""),
                donation_type=request.form.get("donation_type", "Cash"),
                amount=request.form.get("amount"),
                item_name=request.form.get("item_name", ""),
                quantity=request.form.get("quantity"),
                note=request.form.get("note", ""),
            )
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("roles.donations"))
        except Exception:
            flash("Unable to save the donation right now.", "error")
            return redirect(url_for("roles.donations"))

        flash(
            f"Thank you! Digital receipt {donation['receipt_no']} was created.",
            "success",
        )
        return redirect(url_for("roles.donations"))


class RoleFeedbackView(MethodView):
    """Rate and comment on a resolved response (User Story 10.1)."""

    decorators = [login_required, role_feature_required("feedback")]

    def _context(self):
        user, _role, _role_keys = _session_account()
        reports = []
        try:
            reports = EmergencyReport.recent_by_user(user.get("id"), limit=20) or []
        except Exception:
            reports = []
        try:
            feedback = FeedbackModel.recent()
            summary = FeedbackModel.summary()
        except Exception:
            feedback = []
            summary = {"feedback_count": 0, "average_rating": 0}
        return {
            "active_nav": "workspace",
            "reports": reports,
            "feedback": feedback,
            "summary": summary,
            "base_template": _base_template(),
        }

    def get(self):
        return render_template("role_feedback.html", **self._context())

    def post(self):
        user, _role, _role_keys = _session_account()
        try:
            FeedbackModel.create(
                user_id=user.get("id"),
                rating=request.form.get("rating"),
                report_reference=request.form.get("report_reference", ""),
                comments=request.form.get("comments", ""),
            )
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("roles.feedback"))
        except Exception:
            flash("Unable to save feedback right now.", "error")
            return redirect(url_for("roles.feedback"))

        flash("Thank you for your feedback.", "success")
        return redirect(url_for("roles.feedback"))


def _analytics_rows(report_type: str = "all", status: str = "all") -> list:
    rows = EmergencyReport.admin_list(status="all") or []
    filtered = []
    for row in rows:
        if report_type != "all" and row.get("emergency_type") != report_type:
            continue
        if status != "all" and row.get("status") != status:
            continue
        filtered.append(row)
    return filtered


class RoleAnalyticsView(MethodView):
    """Response metrics and anonymized incident trends (User Stories 8.5, 9.2, 9.3)."""

    decorators = [login_required, role_feature_required("risk_scores")]

    def get(self):
        report_type = request.args.get("type", "all").strip() or "all"
        status = request.args.get("status", "all").strip() or "all"

        try:
            rows = _analytics_rows(report_type, status)
        except Exception:
            rows = []

        type_counts = Counter(row.get("emergency_type") or "Other" for row in rows)
        status_counts = Counter(row.get("status") or "Submitted" for row in rows)
        severity_counts = Counter(
            row.get("effective_severity")
            or row.get("severity")
            or "Low"
            for row in rows
        )

        return render_template(
            "role_analytics.html",
            active_nav="workspace",
            reports=rows[:50],
            total=len(rows),
            type_counts=sorted(type_counts.items(), key=lambda item: -item[1]),
            status_counts=sorted(status_counts.items(), key=lambda item: -item[1]),
            severity_counts=sorted(severity_counts.items(), key=lambda item: -item[1]),
            selected_type=report_type,
            selected_status=status,
            emergency_types=EmergencyReport.EMERGENCY_TYPES,
            status_choices=EmergencyReport.STATUS_CHOICES,
            base_template=_base_template(),
        )


class RoleAnalyticsExportView(MethodView):
    """Export anonymized incident data as CSV (User Story 9.3)."""

    decorators = [login_required, role_feature_required("analytics_export")]

    def get(self):
        report_type = request.args.get("type", "all").strip() or "all"
        status = request.args.get("status", "all").strip() or "all"

        try:
            rows = _analytics_rows(report_type, status)
        except Exception:
            rows = []

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            [
                "reference_id",
                "emergency_type",
                "severity",
                "status",
                "submitted_at",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    row.get("reference_id") or "",
                    row.get("emergency_type") or "",
                    row.get("effective_severity")
                    or row.get("severity")
                    or "",
                    row.get("status") or "",
                    row.get("submitted_at") or "",
                ]
            )

        response = Response(buffer.getvalue(), mimetype="text/csv")
        response.headers["Content-Disposition"] = (
            "attachment; filename=responza_anonymized_incidents.csv"
        )
        return response


def _risk_scores():
    """Backwards-compatible alias for the disaster risk model (Story 8.5)."""
    return DisasterRiskModel.score_regions()



class RoleAssignmentsView(MethodView):
    """Show responder assignments and allow accept or decline (User Story 8.3)."""

    decorators = [login_required, role_feature_required("responder_tasks")]

    def get(self):
        try:
            assignments = AssignmentModel.get_all()
        except Exception:
            assignments = []
        return render_template(
            "role_assignments.html",
            active_nav="workspace",
            assignments=assignments,
            base_template=_base_template(),
        )


class RoleAssignmentActionView(MethodView):
    """Accept or decline a pending responder assignment."""

    decorators = [login_required, role_feature_required("responder_tasks")]

    def post(self, assignment_id: int):
        decision = request.form.get("decision", "")
        status = "Accepted" if decision == "accept" else (
            "Declined" if decision == "decline" else ""
        )
        if not status:
            flash("Choose accept or decline.", "error")
            return redirect(url_for("roles.assignments"))

        ok = AssignmentModel.update(assignment_id, status)
        flash(
            f"Assignment {status.lower()}." if ok else "Unable to update assignment.",
            "success" if ok else "error",
        )
        return redirect(url_for("roles.assignments"))
