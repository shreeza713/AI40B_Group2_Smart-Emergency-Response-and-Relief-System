from datetime import datetime, timezone
from functools import wraps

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

from app.models.sheltermodel import ShelterModel
from app.utils.auth_guards import (
    _load_verified_session_user,
    login_required,
    user_required,
)


def _api_login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        try:
            user, _ = _load_verified_session_user()
        except Exception:
            current_app.logger.exception(
                "Could not verify session for shelter availability"
            )
            return jsonify(error="Unable to verify your session."), 503
        if not user:
            return jsonify(error="Please sign in to view shelter availability."), 401
        return view_func(*args, **kwargs)

    return wrapped


class SheltersView(MethodView):
    decorators = [login_required]

    def get(self):
        shelters = []
        load_error = False
        try:
            shelters = ShelterModel.list_public()
        except Exception:
            current_app.logger.exception("Failed to load shelter availability")
            load_error = True
            flash("Unable to load shelter availability from MySQL.", "error")

        return render_template(
            "shelters.html",
            active_nav="shelters",
            shelters=shelters,
            summary=ShelterModel.summarize(shelters),
            load_error=load_error,
        )


class ShelterAvailabilityApiView(MethodView):
    decorators = [_api_login_required]

    def get(self):
        try:
            shelters = ShelterModel.list_public()
        except Exception:
            current_app.logger.exception("Failed to load shelter availability")
            return jsonify(error="Unable to load shelter availability."), 500

        return jsonify(
            shelters=shelters,
            summary=ShelterModel.summarize(shelters),
            updated_at=datetime.now(timezone.utc).isoformat(),
        )


class ShelterManagerView(MethodView):
    decorators = [user_required]

    def get(self):
        shelter = None
        occupants = []
        try:
            shelter = ShelterModel.find_by_manager(session.get("user_id"))
            if shelter:
                occupants = ShelterModel.list_occupants(shelter["id"])
        except Exception:
            current_app.logger.exception("Failed to load shelter manager page")
            flash("Unable to load your shelter details.", "error")

        return render_template(
            "shelter_manage.html",
            active_nav="shelters",
            shelter=shelter,
            occupants=occupants,
        )


class ShelterOccupantAddView(MethodView):
    decorators = [user_required]

    def post(self):
        try:
            shelter = ShelterModel.find_by_manager(session.get("user_id"))
            if not shelter:
                flash("No shelter is assigned to your account.", "error")
                return redirect(url_for("shelters.manage"))

            ok, message = ShelterModel.register_occupant(
                shelter["id"],
                request.form.get("full_name", ""),
                request.form.get("phone", ""),
                request.form.get("people_count", "1"),
                session.get("user_id"),
            )
            flash(message, "success" if ok else "error")
        except Exception:
            current_app.logger.exception("Failed to register shelter occupant")
            flash("Unable to register the occupant.", "error")

        return redirect(url_for("shelters.manage"))


class ShelterOccupantLeaveView(MethodView):
    decorators = [user_required]

    def post(self, occupant_id: int):
        try:
            shelter = ShelterModel.find_by_manager(session.get("user_id"))
            if not shelter:
                flash("No shelter is assigned to your account.", "error")
                return redirect(url_for("shelters.manage"))

            removed = ShelterModel.remove_occupant(shelter["id"], occupant_id)
            flash(
                "Occupant deregistered." if removed else "Occupant not found.",
                "success" if removed else "error",
            )
        except Exception:
            current_app.logger.exception("Failed to deregister shelter occupant")
            flash("Unable to deregister the occupant.", "error")

        return redirect(url_for("shelters.manage"))
