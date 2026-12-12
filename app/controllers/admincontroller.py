from flask import flash, redirect, render_template, request, url_for

from app.controllers.basecontroller import BaseController
from app.models.reportmodel import Report
from app.models.severitymodel import SeverityClassifier
from app.models.usermodel import User


class AdminController(BaseController):
    def index(self):
        if not self.is_logged_in():
            return self.flash_and_redirect(
                "Please sign in as an administrator.",
                "error",
                "user.login",
                next=url_for("admin.index"),
            )
        user = User().find_by_id(self.get_current_user_id())
        if not user or user["role"] != "admin":
            return self.flash_and_redirect(
                "That page is for administrators only.", "error", "report.index"
            )
        reports = Report.priority_all()
        critical_count = sum(
            1
            for report in reports
            if report.effective_severity == "critical" and not report.is_duplicate
        )
        duplicate_count = sum(1 for report in reports if report.is_duplicate)
        return render_template(
            "admin_dashboard.html",
            active_nav="admin",
            users=User.all(),
            reports=reports,
            severities=SeverityClassifier.LEVELS,
            critical_count=critical_count,
            duplicate_count=duplicate_count,
        )

    def override_severity(self, ref):
        if not self.is_logged_in():
            return self.flash_and_redirect(
                "Please sign in as an administrator.",
                "error",
                "user.login",
                next=url_for("admin.index"),
            )
        user = User().find_by_id(self.get_current_user_id())
        if not user or user["role"] != "admin":
            return self.flash_and_redirect(
                "That page is for administrators only.", "error", "report.index"
            )
        report = Report.find_by_ref(ref)
        if not report:
            return self.flash_and_redirect(
                "That report no longer exists.", "error", "admin.index"
            )
        severity = request.form.get("severity", "").strip().lower()
        if severity == "auto":
            report.clear_override()
            flash("Automatic severity restored for " + ref + ".", "success")
        elif severity in SeverityClassifier.LEVELS:
            report.set_override(severity, user["name"])
            flash(
                ref + " set to " + SeverityClassifier.LABELS[severity] + ".",
                "success",
            )
        else:
            flash("Choose a valid severity.", "error")
        return redirect(url_for("admin.index"))
