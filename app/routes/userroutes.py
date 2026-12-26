from flask import Blueprint, request
from app.utils.auth_guards import role_feature_required
from app.controllers.usercontroller import (
    handle_account_deletion,
    handle_profile_update,
    handle_settings_update,
    login_required,
    render_profile_page,
    render_settings_page,
    handle_volunteer_registration,
    render_volunteer_registration,
)

user_bp = Blueprint("user", __name__, url_prefix="/account")


@user_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        return handle_profile_update(request.form, redirect_endpoint="user.profile")
    return render_profile_page(force_admin_layout=False)


@user_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        return handle_settings_update(request.form, redirect_endpoint="user.settings")
    return render_settings_page(force_admin_layout=False)


@user_bp.route("/delete-account", methods=["POST"])
@login_required
def delete_account():
    return handle_account_deletion(request.form, redirect_endpoint="user.profile")


@user_bp.route("/volunteer-registration", methods=["GET", "POST"])
@login_required
@role_feature_required("volunteer_registration")
def volunteer_registration():
    if request.method == "POST":
        return handle_volunteer_registration(request.form)
    return render_volunteer_registration()


