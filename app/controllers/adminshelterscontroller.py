from flask import current_app, flash, redirect, render_template, request, url_for
from flask.views import MethodView

from app.models.sheltermodel import ShelterModel
from app.models.user import User
from app.utils.auth_guards import admin_required


class AdminSheltersView(MethodView):
    decorators = [admin_required]

    def get(self):
        shelters = []
        load_error = False
        try:
            shelters = ShelterModel.list_all()
        except Exception:
            current_app.logger.exception("Failed to load admin shelters")
            load_error = True
            flash("Unable to load shelter capacities from MySQL.", "error")

        return render_template(
            "admin_shelters.html",
            active_nav="admin_shelters",
            shelters=shelters,
            summary=ShelterModel.summarize(shelters),
            load_error=load_error,
        )


class AdminShelterCapacityView(MethodView):
    decorators = [admin_required]

    def post(self, shelter_id: int):
        try:
            ok, message = ShelterModel.update_capacity(
                shelter_id,
                request.form.get("capacity", ""),
            )
            flash(message, "success" if ok else "error")
        except Exception:
            current_app.logger.exception("Failed to update shelter capacity")
            flash("Unable to update shelter capacity.", "error")

        return redirect(url_for("admin_shelters.index"))


class AdminShelterManagerView(MethodView):
    decorators = [admin_required]

    def post(self, shelter_id: int):
        email = (request.form.get("manager_email") or "").strip()
        try:
            if not email:
                ok, message = ShelterModel.assign_manager(shelter_id, None)
                flash(message, "success" if ok else "error")
                return redirect(url_for("admin_shelters.index"))

            user = User.find_by_email(email)
            if not user:
                flash("No user account found with that email.", "error")
                return redirect(url_for("admin_shelters.index"))

            ok, message = ShelterModel.assign_manager(shelter_id, user["id"])
            flash(message, "success" if ok else "error")
        except Exception:
            current_app.logger.exception("Failed to assign shelter manager")
            flash("Unable to update the shelter manager.", "error")

        return redirect(url_for("admin_shelters.index"))
