"""Role workspace and role-specific feature pages (User Stories 1.5 and 6-10)."""

import base64
import csv
import io
import secrets
from collections import Counter

from flask import (
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask.views import MethodView

import qrcode
import qrcode.image.svg

from app.models.assignmentmodel import AssignmentModel
from app.models.disasterriskmodel import DisasterRiskModel
from app.models.donationmodel import DonationModel
from app.models.emergency_report import EmergencyReport
from app.models.feedbackmodel import FeedbackModel
from app.models.notificationmodel import NotificationModel
from app.models.role import RoleModel
from app.models.user import User
from app.utils.auth_guards import admin_required, login_required, role_feature_required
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


def _qr_data_uri(data: str) -> str:
    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    image = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage)
    image_data = io.BytesIO()
    image.save(image_data)
    encoded_svg = base64.b64encode(image_data.getvalue()).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded_svg}"


def _demo_donation_payment_details() -> dict:
    """Return conspicuously non-functional payment details for demo screens."""
    suffix = secrets.randbelow(900000) + 100000
    return {
        "cash_location": "DEMO ONLY: Simulated Relief Desk, Kathmandu",
        "cash_phone": f"DEMO ONLY: +977-98-DEMO-{suffix} (not callable)",
        "online_provider": f"DEMO BANK {suffix} (not a real bank)",
        "online_account_name": f"Demo Relief Account {suffix}",
        "online_account_number": f"DEMO-ACCT-{suffix}",
    }


class RoleWorkspaceView(MethodView):
    """Show the role-based features available to the signed-in account."""

    decorators = [login_required]

    def get(self):
        user, role, role_keys = _session_account()
        features = RoleModel.features_for(role, role_keys)
        if role != "admin":
            features = [
                feature for feature in features if feature.get("key") != "donations"
            ]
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
    """Submit donations or review donation records (User Story 7.2)."""

    decorators = [login_required, role_feature_required("donations")]

    def _context(self):
        user_id = session.get("user_id")
        is_admin_view = (session.get("user_role") or "").lower() == "admin"
        try:
            donations = (
                DonationModel.recent()
                if is_admin_view
                else DonationModel.recent_for_user(user_id)
            )
            summary = DonationModel.summary()
        except Exception:
            donations = []
            summary = {"donation_count": 0, "cash_total": 0.0, "in_kind_units": 0}
        receipt = None
        receipt_qr = None
        demo_payment_qr = None
        payment_settings = DonationModel.payment_settings()
        demo_details = session.get("donation_demo_payment_details")
        if not demo_details:
            demo_details = _demo_donation_payment_details()
            session["donation_demo_payment_details"] = demo_details
        cash_is_demo = not (
            payment_settings.get("cash_location") or payment_settings.get("cash_phone")
        )
        online_is_demo = not any(
            payment_settings.get(key)
            for key in (
                "online_provider",
                "online_account_name",
                "online_account_number",
                "online_qr_payload",
            )
        )
        cash_details = {
            "location": (
                demo_details["cash_location"]
                if cash_is_demo
                else payment_settings.get("cash_location") or ""
            ),
            "phone": (
                demo_details["cash_phone"]
                if cash_is_demo
                else payment_settings.get("cash_phone") or ""
            ),
        }
        online_details = {
            "provider": (
                demo_details["online_provider"]
                if online_is_demo
                else payment_settings.get("online_provider") or ""
            ),
            "account_name": (
                demo_details["online_account_name"]
                if online_is_demo
                else payment_settings.get("online_account_name") or ""
            ),
            "account_number": (
                demo_details["online_account_number"]
                if online_is_demo
                else payment_settings.get("online_account_number") or ""
            ),
        }
        qr_payload = payment_settings.get("online_qr_payload")
        if qr_payload:
            online_details["qr"] = _qr_data_uri(qr_payload)
        if not is_admin_view:
            receipt_no = (request.args.get("receipt") or "").strip()
            if receipt_no:
                receipt = DonationModel.find_for_user(receipt_no, user_id)
                if receipt:
                    receipt_qr = _qr_data_uri(receipt["receipt_no"])
                    if receipt.get("donation_type") == "Online" and online_is_demo:
                        demo_payload = (
                            "DEMO ONLY - NOT A PAYMENT | "
                            f"Bank: {online_details['provider']} | "
                            f"Account: {online_details['account_number']} | "
                            f"Donation: {receipt['receipt_no']} | "
                            f"Amount NPR {float(receipt.get('amount') or 0):.2f}"
                        )
                        demo_payment_qr = _qr_data_uri(demo_payload)
                else:
                    flash(
                        "That donation receipt was not found for your account.",
                        "error",
                    )
        return {
            "active_nav": "admin_donations" if is_admin_view else "workspace",
            "donations": donations,
            "donation_alerts": [
                donation
                for donation in donations
                if donation.get("status") == "pending"
            ][:5]
            if is_admin_view
            else [],
            "summary": summary,
            "is_admin_view": is_admin_view,
            "receipt": receipt,
            "receipt_qr": receipt_qr,
            "demo_payment_qr": demo_payment_qr,
            "cash_details": cash_details,
            "online_details": online_details,
            "cash_is_demo": cash_is_demo,
            "online_is_demo": online_is_demo,
            "payment_settings": payment_settings if is_admin_view else None,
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

        try:
            admin_count = NotificationModel.notify_admins_donation(donation)
        except Exception:
            current_app.logger.exception(
                "Could not notify administrators about donation %s",
                donation["receipt_no"],
            )
            flash(
                "Your donation was saved for review, but the admin notification "
                "could not be sent. Please contact the administrator.",
                "error",
            )
        else:
            flash(
                f"Donation {donation['receipt_no']} was submitted and is pending "
                "admin verification.",
                "success",
            )
            if not admin_count:
                flash(
                    "No admin account received a notification. Your submission "
                    "is still available in the admin donation records.",
                    "warning",
                )
        return redirect(
            url_for("roles.donations", receipt=donation["receipt_no"])
        )


class RoleDonationReviewView(MethodView):
    """Allow administrators to accept or reject a submitted donation."""

    decorators = [admin_required]

    def post(self, donation_id: int):
        try:
            donation = DonationModel.review(
                donation_id=donation_id,
                reviewer_id=session.get("user_id"),
                decision=request.form.get("decision", ""),
                verified_amount=request.form.get("verified_amount"),
                verified_item_name=request.form.get("verified_item_name", ""),
                verified_quantity=request.form.get("verified_quantity"),
                review_note=request.form.get("review_note", ""),
            )
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("roles.donations"))
        except Exception:
            current_app.logger.exception(
                "Could not review donation %s", donation_id
            )
            flash("Unable to save the donation review.", "error")
            return redirect(url_for("roles.donations"))

        try:
            NotificationModel.notify_donation_status(donation)
        except Exception:
            current_app.logger.exception(
                "Could not notify donor about donation %s",
                donation["receipt_no"],
            )
            flash(
                "The review was saved, but the user notification could not be "
                "sent. The updated status is visible in the user's donation records.",
                "warning",
            )
        else:
            flash(
                f"Donation {donation['receipt_no']} was {donation['status']}.",
                "success",
            )
        return redirect(url_for("roles.donations"))


class RoleDonationSettingsView(MethodView):
    """Save administrator-verified donation payment instructions."""

    decorators = [admin_required]

    def post(self):
        try:
            DonationModel.save_payment_settings(
                cash_location=request.form.get("cash_location", ""),
                cash_phone=request.form.get("cash_phone", ""),
                online_provider=request.form.get("online_provider", ""),
                online_account_name=request.form.get("online_account_name", ""),
                online_account_number=request.form.get("online_account_number", ""),
                online_qr_payload=request.form.get("online_qr_payload", ""),
            )
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("roles.donations"))
        except Exception:
            current_app.logger.exception("Could not save donation payment settings")
            flash("Unable to save donation payment instructions.", "error")
            return redirect(url_for("roles.donations"))

        flash("Donation payment instructions were saved.", "success")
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

        role = (session.get("user_role") or "").lower()
        return render_template(
            "role_analytics.html",
            active_nav="admin_analytics" if role == "admin" else "workspace",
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
