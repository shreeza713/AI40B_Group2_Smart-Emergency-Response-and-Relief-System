"""Community hazard reporting controllers (/hazards)."""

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

from app.models.hazardreportmodel import (
    HAZARD_CATEGORIES,
    CommunityHazardModel,
)
from app.models.notificationmodel import NotificationModel
from app.models.reportmodel import ReportModel
from app.utils.auth_guards import admin_required, login_required

# JSON hazard reports use different labels than the community hazard table.
_JSON_HAZARD_CATEGORY_MAP = {
    "blocked road": "Blocked road",
    "fire hazard": "Fire",
    "structural damage": "Structural damage",
    "flooded area": "Flood",
    "landslide": "Landslide",
    "other": "Other",
}


def _migrate_json_hazard_reports(moderator_id):
    """Copy legacy JSON hazard reports into the community hazard table."""
    if not moderator_id:
        return
    try:
        CommunityHazardModel.ensure_schema()
        existing = {
            (row.get("description") or "").strip()
            for row in CommunityHazardModel.list_by_status(None)
        }
    except Exception:
        return

    for report in ReportModel.hazard_reports():
        description = (report.get("description") or "").strip()
        if not description or description in existing:
            continue
        category = _JSON_HAZARD_CATEGORY_MAP.get(
            (report.get("category") or "").strip().lower(), "Other"
        )
        location = (report.get("location") or "").strip() or "Unknown"
        try:
            CommunityHazardModel.create(
                user_id=moderator_id,
                category=category,
                description=description,
                location=location,
            )
            existing.add(description)
        except Exception:
            continue


def _current_user_id():
    return session.get("user_id")


class HazardListView(MethodView):
    """List verified hazards and let a user add a new one."""

    decorators = [login_required]

    def get(self):
        try:
            CommunityHazardModel.ensure_schema()
            user_id = _current_user_id()
            verified = CommunityHazardModel.list_by_status("verified")
            pending = CommunityHazardModel.list_by_status("pending")
            own = [item for item in pending if item["user_id"] == user_id]
            confirmed = CommunityHazardModel.list_confirmed_by(user_id)
        except Exception:
            current_app.logger.exception("Failed to load community hazards")
            verified, own, confirmed = [], [], set()
            flash("Unable to load hazard reports right now.", "error")

        return render_template(
            "hazards.html",
            active_nav="hazards",
            categories=HAZARD_CATEGORIES,
            verified_hazards=verified,
            pending_hazards=own,
            confirmed_ids=confirmed,
        )


class HazardCreateView(MethodView):
    """Accept a hazard report and hold it for moderator verification."""

    decorators = [login_required]

    def post(self):
        latitude = request.form.get("latitude", type=float)
        longitude = request.form.get("longitude", type=float)

        try:
            CommunityHazardModel.create(
                user_id=_current_user_id(),
                category=request.form.get("category", ""),
                description=request.form.get("description", ""),
                location=request.form.get("location", ""),
                latitude=latitude,
                longitude=longitude,
            )
        except ValueError as error:
            flash(str(error), "error")
            return redirect(url_for("hazards.index"))

        try:
            NotificationModel.create_notification(
                user_id=_current_user_id(),
                title="Hazard reported",
                message="Your hazard report was submitted for review.",
                area=request.form.get("location", ""),
                severity="warning",
                link=url_for("hazards.index"),
            )
        except Exception:
            current_app.logger.exception("Failed to send hazard notification")

        flash(
            "Hazard reported. It appears on the map after a moderator verifies it.",
            "success",
        )
        return redirect(url_for("hazards.index"))


class HazardConfirmView(MethodView):
    """Let a user confirm or upvote an existing hazard report."""

    decorators = [login_required]

    def post(self, hazard_id):
        try:
            added = CommunityHazardModel.confirm(hazard_id, _current_user_id())
        except Exception:
            current_app.logger.exception("Failed to confirm hazard %s", hazard_id)
            flash("Unable to confirm this hazard.", "error")
            return redirect(url_for("hazards.index"))

        if added:
            flash("Thank you. Your confirmation was added.", "success")
        else:
            flash("You already confirmed this hazard.", "info")
        return redirect(url_for("hazards.index"))


class AdminHazardListView(MethodView):
    """Moderator page: verify or reject reported hazards."""

    decorators = [admin_required]

    def get(self):
        try:
            CommunityHazardModel.ensure_schema()
            _migrate_json_hazard_reports(_current_user_id())
            pending = CommunityHazardModel.list_by_status("pending")
            verified = CommunityHazardModel.list_by_status("verified")
            rejected = CommunityHazardModel.list_by_status("rejected")

            # Keep the attachments and title from the original JSON hazard reports.
            json_reports = {
                (report.get("description") or "").strip(): report
                for report in ReportModel.hazard_reports()
            }
            for group in (pending, verified, rejected):
                for hazard in group:
                    original = json_reports.get(
                        (hazard.get("description") or "").strip(), {}
                    )
                    hazard["attachments"] = original.get("attachments") or []
                    hazard["report_title"] = original.get("title") or ""
        except Exception:
            current_app.logger.exception("Failed to load hazards for moderation")
            pending, verified, rejected = [], [], []
            flash("Unable to load hazard reports right now.", "error")

        return render_template(
            "admin_hazards.html",
            active_nav="admin_hazards",
            pending_hazards=pending,
            verified_hazards=verified,
            rejected_hazards=rejected,
        )


class AdminHazardActionView(MethodView):
    """Apply a moderator decision to one hazard report."""

    decorators = [admin_required]

    def post(self, hazard_id, action):
        status = "verified" if action == "verify" else "rejected"
        if action not in ("verify", "reject"):
            flash("Unknown moderation action.", "error")
            return redirect(url_for("hazards.admin"))

        try:
            CommunityHazardModel.set_status(hazard_id, status, _current_user_id())
        except Exception:
            current_app.logger.exception("Failed to moderate hazard %s", hazard_id)
            flash("Unable to update this hazard.", "error")
            return redirect(url_for("hazards.admin"))

        flash(f"Hazard {status}.", "success")
        return redirect(url_for("hazards.admin"))
