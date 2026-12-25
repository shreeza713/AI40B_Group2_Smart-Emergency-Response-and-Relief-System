"""Role workspace and role-specific feature pages (User Stories 1.5 and 6-10)."""

import csv
import io
import json
import time
import urllib.request
from collections import Counter
from datetime import datetime

from flask import Response, flash, redirect, render_template, request, session, url_for
from flask.views import MethodView

from app.models.assignmentmodel import AssignmentModel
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


# Regions used by the predictive risk score page (User Story 8.5).
RISK_REGIONS = (
    {
        "key": "kathmandu",
        "name": "Kathmandu Valley",
        "lat": 27.7172,
        "lng": 85.3240,
        "keywords": ("kathmandu",),
    },
    {
        "key": "pokhara",
        "name": "Pokhara",
        "lat": 28.2096,
        "lng": 83.9856,
        "keywords": ("pokhara", "kaski"),
    },
    {
        "key": "chitwan",
        "name": "Chitwan",
        "lat": 27.5291,
        "lng": 84.3542,
        "keywords": ("chitwan", "bharatpur"),
    },
    {
        "key": "birgunj",
        "name": "Birgunj",
        "lat": 27.0104,
        "lng": 84.8770,
        "keywords": ("birgunj", "parsa"),
    },
    {
        "key": "biratnagar",
        "name": "Biratnagar",
        "lat": 26.4525,
        "lng": 87.2718,
        "keywords": ("biratnagar", "morang"),
    },
    {
        "key": "nepalgunj",
        "name": "Nepalgunj",
        "lat": 28.0500,
        "lng": 81.6167,
        "keywords": ("nepalgunj", "banke"),
    },
)

_SEVERITY_WEIGHT = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}
_WEATHER_CACHE = {"at": 0.0, "data": {}}
_WEATHER_TTL_SECONDS = 600

_RISK_ACTIONS = {
    "High": "Pre-position rescue teams, medical kits and water in this region now.",
    "Medium": "Stage supplies at the nearest depot and monitor updates.",
    "Low": "Keep normal stock. Review again on the next update.",
}

_RISK_RESOURCES = {
    "High": ["Rescue team", "Medical kits", "Drinking water", "Temporary shelter"],
    "Medium": ["Drinking water", "Food packs", "First aid kits"],
    "Low": ["Routine stock check"],
}


def _map_point(lat: float, lng: float) -> dict:
    """Project a Nepal coordinate into the page map area (400 x 240)."""
    x = 24 + ((lng - 80.0) / 8.5) * 352
    y = 216 - ((lat - 26.0) / 3.0) * 192
    return {"x": round(x, 1), "y": round(y, 1)}


def _live_weather(regions) -> tuple[dict, bool]:
    """Fetch current rain and wind from Open-Meteo. Returns (data, is_live)."""
    now = time.time()
    if _WEATHER_CACHE["data"] and now - _WEATHER_CACHE["at"] < _WEATHER_TTL_SECONDS:
        return _WEATHER_CACHE["data"], True

    lats = ",".join(str(region["lat"]) for region in regions)
    lngs = ",".join(str(region["lng"]) for region in regions)
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lats}&longitude={lngs}"
        "&current=precipitation,wind_speed_10m,weather_code"
        "&timezone=auto"
    )
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "ResponZa/1.0"})
        with urllib.request.urlopen(request, timeout=2.5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        items = payload if isinstance(payload, list) else [payload]
        weather = {}
        for region, item in zip(regions, items):
            current = (item or {}).get("current") or {}
            weather[region["key"]] = {
                "rain": float(current.get("precipitation") or 0),
                "wind": float(current.get("wind_speed_10m") or 0),
                "code": current.get("weather_code"),
            }
        if not weather:
            raise ValueError("empty weather payload")
        _WEATHER_CACHE["at"] = now
        _WEATHER_CACHE["data"] = weather
        return weather, True
    except Exception:
        return {}, False


def _weather_label(rain: float, wind: float) -> str:
    if rain >= 7.5:
        return "Heavy rain"
    if rain >= 2.5:
        return "Moderate rain"
    if rain > 0.2:
        return "Light rain"
    if wind >= 40:
        return "Strong wind"
    if wind >= 25:
        return "Breezy"
    return "Calm and dry"


def _risk_scores():
    """Build regional risk scores from incident history and live weather."""
    try:
        reports = EmergencyReport.admin_list(status="all") or []
    except Exception:
        reports = []

    weather, weather_is_live = _live_weather(RISK_REGIONS)
    regions = []

    for region in RISK_REGIONS:
        incidents = 0
        incident_weight = 0
        for report in reports:
            location = (report.get("location") or "").lower()
            if not any(word in location for word in region["keywords"]):
                continue
            incidents += 1
            severity = (
                report.get("effective_severity")
                or report.get("severity")
                or "Low"
            )
            incident_weight += _SEVERITY_WEIGHT.get(severity, 1)

        historical_score = min(60.0, incident_weight * 6.0)

        weather_data = weather.get(region["key"]) or {}
        rain = float(weather_data.get("rain") or 0)
        wind = float(weather_data.get("wind") or 0)
        weather_score = min(40.0, rain * 4.0 + wind * 0.45)

        score = int(round(min(100.0, historical_score + weather_score)))
        if score >= 70:
            level = "High"
        elif score >= 45:
            level = "Medium"
        else:
            level = "Low"

        point = _map_point(region["lat"], region["lng"])
        regions.append(
            {
                "key": region["key"],
                "name": region["name"],
                "score": score,
                "level": level,
                "incidents": incidents,
                "historical_score": int(round(historical_score)),
                "weather_score": int(round(weather_score)),
                "rain": round(rain, 1),
                "wind": round(wind, 1),
                "weather_label": _weather_label(rain, wind) if weather_data else "Weather unavailable",
                "action": _RISK_ACTIONS[level],
                "resources": _RISK_RESOURCES[level],
                "x": point["x"],
                "y": point["y"],
            }
        )

    regions.sort(key=lambda item: -item["score"])
    return regions, weather_is_live


class RoleRiskScoresView(MethodView):
    """Predictive disaster risk scores (User Story 8.5, Relief Planner)."""

    decorators = [login_required, role_feature_required("predictive_risk")]

    def get(self):
        regions, weather_is_live = _risk_scores()
        average_score = (
            int(round(sum(item["score"] for item in regions) / len(regions)))
            if regions
            else 0
        )
        high_regions = [item for item in regions if item["level"] == "High"]
        medium_regions = [item for item in regions if item["level"] == "Medium"]
        return render_template(
            "role_risk_scores.html",
            active_nav="risk_scores",
            regions=regions,
            average_score=average_score,
            top_region=regions[0] if regions else None,
            high_regions=high_regions,
            medium_regions=medium_regions,
            weather_is_live=weather_is_live,
            updated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
            base_template=_base_template(),
        )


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
