"""Dashboard page controller (/dashboard)."""

from flask import current_app, render_template, session
from flask.views import MethodView

from app.models.emergency_report import EmergencyReport
from app.models.guide import PreparednessGuide
from app.utils.auth_guards import user_required
from app.utils.safety_data import SafetyData

CLOSED_STATUSES = ("Resolved", "Closed")


class DashboardView(MethodView):
    """Render the User Dashboard only for authenticated regular users."""

    decorators = [user_required]

    def get(self):
        user_id = session.get("user_id")

        # Recent structured reports sent by this user.
        my_reports = []
        active_report_count = 0
        try:
            my_reports = EmergencyReport.recent_by_user(user_id, limit=50) or []
            active_report_count = sum(
                1
                for report in my_reports
                if (report.get("status") or "Submitted") not in CLOSED_STATUSES
            )
        except Exception:
            current_app.logger.debug("Could not load dashboard reports")

        total_report_count = len(my_reports)
        recent_reports = my_reports[:5]

        # Safety check-ins use the shared SafetyData account identity.
        safe_checkins = [
            item
            for item in SafetyData.checkins
            if item.get("user_id") == SafetyData.CURRENT_USER["id"]
        ]
        safe_checkin_count = len(safe_checkins)
        last_safe_checkin = safe_checkins[-1] if safe_checkins else None

        # Number of preparedness guides available.
        try:
            guides_count = len(PreparednessGuide.list_resources())
        except Exception:
            current_app.logger.debug("Could not load dashboard guide count")
            guides_count = 0

        return render_template(
            "dashboard.html",
            active_nav="dashboard",
            recent_reports=recent_reports,
            active_report_count=active_report_count,
            total_report_count=total_report_count,
            safe_checkin_count=safe_checkin_count,
            last_safe_checkin=last_safe_checkin,
            guides_count=guides_count,
        )
