from flask import flash, redirect, render_template, session, url_for

from app.models.reportmodel import Report
from app.models.usermodel import User


class AdminController:
    def index(self):
        user_id = session.get("user_id")
        if not user_id:
            flash("Please sign in as an administrator.", "error")
            return redirect(url_for("user.login", next=url_for("admin.index")))
        row = User().find_by_id(user_id)
        if not row or row["role"] != "admin":
            flash("That page is for administrators only.", "error")
            return redirect(url_for("report.index"))
        return render_template(
            "admin_dashboard.html",
            active_nav="admin",
            users=User.all(),
            reports=Report.all(),
        )
