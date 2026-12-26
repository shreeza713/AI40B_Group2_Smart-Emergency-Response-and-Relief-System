"""Admin panel controllers (/admin/login, /admin/dashboard, /admin/logout)."""

from datetime import date, datetime, timedelta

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

from app.controllers.mapcontroller import build_map_page_context
from app.controllers.usercontroller import (
    handle_profile_update,
    handle_settings_update,
    render_profile_page,
    render_settings_page,
)
from app.models.emergency_report import EmergencyReport
from app.models.Responsetimemetric import ResponseTimeMetric
from app.models.user import User
from app.utils.auth_guards import admin_required
from app.utils.safety_data import SafetyData
from app.utils.translations import (
    LANGUAGE_COOKIE_NAME,
    SUPPORTED_LANGUAGES,
    clear_session_preserving_language,
)


class AdminLoginView(MethodView):
    """Render the separate Admin Login page and authenticate the administrator."""

    def get(self):
        if (
            session.get("user_id")
            and session.get("user_role") == "admin"
            and session.get("auth_portal") == "admin"
        ):
            return redirect(url_for("admin.dashboard"))
        return render_template("admin_login.html")

    def post(self):
        email = User.normalize_email(request.form.get("email", ""))
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter your email and password.", "error")
            return render_template("admin_login.html")

        try:
            admin_email = (current_app.config.get("ADMIN_EMAIL") or "").strip().lower()

            if email != admin_email:
                user_check = User.find_by_email(email)
                if user_check and user_check.get("role") != "admin":
                    flash(
                        "You are not authorized to access the admin portal.",
                        "error",
                    )
                else:
                    flash("Invalid admin email or password.", "error")
                return render_template("admin_login.html")

            user = User.find_by_email(admin_email)
            if not user:
                user = User.ensure_admin_account(
                    email=admin_email,
                    password=current_app.config.get("ADMIN_PASSWORD", ""),
                    password_hash=current_app.config.get("ADMIN_PASSWORD_HASH", ""),
                )

            if not user:
                flash("Invalid admin email or password.", "error")
                return render_template("admin_login.html")

            if user.get("role") != "admin":
                flash(
                    "You are not authorized to access the admin portal.",
                    "error",
                )
                return render_template("admin_login.html")

            locked_until = user.get("locked_until")
            if locked_until and locked_until > datetime.now():
                flash(
                    "Your account is temporarily locked. Please try again later.",
                    "error",
                )
                return render_template("admin_login.html")

            if not User.verify_password(password, user.get("password_hash")):
                User.record_failed_login(user["id"])
                flash("Invalid admin email or password.", "error")
                return render_template("admin_login.html")

            if not user.get("is_verified"):
                flash("Your admin account is not verified or active.", "error")
                return render_template("admin_login.html")

            User.reset_failed_logins(user["id"])

            preserved_lang = clear_session_preserving_language(
                session, request.cookies.get(LANGUAGE_COOKIE_NAME)
            )
            db_lang = user.get("preferred_language")
            if preserved_lang in SUPPORTED_LANGUAGES:
                session["lang"] = preserved_lang
                if db_lang != preserved_lang:
                    User.update_preferred_language(user["id"], preserved_lang)
            elif db_lang in SUPPORTED_LANGUAGES:
                session["lang"] = db_lang

            session["user_id"] = user["id"]
            session["user_role"] = "admin"
            session["user_name"] = user["full_name"]
            session["user_email"] = user.get("email")
            session["auth_portal"] = "admin"

            flash("Admin login successful!", "success")
            return redirect(url_for("admin.dashboard"))

        except Exception:
            current_app.logger.exception("Admin login failed")
            flash(
                "Unable to log in. Please check the server error.",
                "error",
            )
            return render_template("admin_login.html")


def _build_live_map_context():
    selected_type = request.args.get("type", "all").strip()
    selected_status = request.args.get("status", "active").strip()
    selected_region = request.args.get("region", "").strip()

    map_error = False
    try:
        map_data = EmergencyReport.list_for_live_map(
            emergency_type=selected_type,
            status=selected_status,
            region=selected_region,
        )
    except Exception:
        current_app.logger.exception("Failed to load live map incidents from MySQL")
        map_error = True
        map_data = {
            "incidents": [],
            "unmapped_incidents": [],
            "mapped_count": 0,
            "unmapped_count": 0,
            "total_matching": 0,
        }

    return {
        "map_data": map_data,
        "map_error": map_error,
        "emergency_types": EmergencyReport.EMERGENCY_TYPES,
        "status_choices": EmergencyReport.STATUS_CHOICES,
        "selected_type": selected_type,
        "selected_status": selected_status,
        "selected_region": selected_region,
        "refreshed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


class AdminView(MethodView):
    """Render the protected Admin Dashboard with embedded Live Incident Map."""

    decorators = [admin_required]

    def get(self):
        safety_summary = SafetyData.get_admin_safety_summary()
        map_context = _build_live_map_context()

        user_counts = {
            "total_users": 0,
            "verified_users": 0,
            "pending_users": 0,
            "locked_users": 0,
        }
        report_counts = {
            "total_reports": 0,
            "active_reports": 0,
            "critical_reports": 0,
        }
        pending_accounts = []
        recent_reports = []
        try:
            user_counts = User.admin_get_counts()
            report_counts = EmergencyReport.admin_counts()
            pending_accounts = [
                u for u in User.admin_list(status="pending") if u.get("role") != "admin"
            ][:5]
            recent_reports = EmergencyReport.admin_list(status="all")[:5]
        except Exception:
            current_app.logger.exception("Failed to load admin dashboard counts")

        try:
            from app.models.announcementmodel import AnnouncementModel

            active_announcement_count = len(AnnouncementModel.get_active())
        except Exception:
            active_announcement_count = 0

        response_metrics = ResponseTimeMetric.empty_summary("day")
        try:
            today = date.today()
            response_metrics = ResponseTimeMetric.summarize(
                start=today - timedelta(days=29),
                end=today,
                group="day",
            )
        except Exception:
            current_app.logger.exception("Failed to load response time summary")

        return render_template(
            "admin.html",
            active_nav="admin",
            pending_accounts=pending_accounts,
            recent_reports=recent_reports,
            active_announcement_count=active_announcement_count,
            response_metrics=response_metrics,
            **safety_summary,
            **map_context,
            **user_counts,
            **report_counts,
        )


class AdminLiveMapView(MethodView):
    """Render the unified Map page for administrators."""

    decorators = [admin_required]

    def get(self):
        context = build_map_page_context()
        context["active_nav"] = "admin_map"
        return render_template(
            "map.html",
            base_template="admin_base.html",
            **context,
        )


class AdminIncidentsFeedView(MethodView):
    """Return real-time MySQL incident markers as JSON for the Admin Live Map."""

    decorators = [admin_required]

    def get(self):
        selected_type = request.args.get("type", "all").strip()
        selected_status = request.args.get("status", "active").strip()
        selected_region = request.args.get("region", "").strip()

        try:
            data = EmergencyReport.list_for_live_map(
                emergency_type=selected_type,
                status=selected_status,
                region=selected_region,
            )
            data["refreshed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return jsonify(data), 200
        except Exception:
            current_app.logger.exception("Live map JSON feed query failed")
            return (
                jsonify({"error": "Unable to load live incidents from MySQL."}),
                503,
            )


class AdminProfileView(MethodView):
    """Render and update the administrator profile page."""

    decorators = [admin_required]

    def get(self):
        return render_profile_page(force_admin_layout=True)

    def post(self):
        return handle_profile_update(
            request.form, redirect_endpoint="admin.profile"
        )


class AdminSettingsView(MethodView):
    """Render and update the administrator settings page."""

    decorators = [admin_required]

    def get(self):
        return render_settings_page(force_admin_layout=True)

    def post(self):
        return handle_settings_update(
            request.form, redirect_endpoint="admin.settings"
        )


class AdminLogoutView(MethodView):
    """Log out the current administrator session."""

    def get(self):
        # Typing /admin/logout in the URL bar must not log the user out.
        # Logout is only performed via the manual Sign Out button (POST).
        return redirect(url_for("admin.login"))

    def post(self):
        clear_session_preserving_language(
            session, request.cookies.get(LANGUAGE_COOKIE_NAME)
        )
        flash("You have been logged out of the admin portal.", "success")
        return redirect(url_for("admin.login"))
