import os
import uuid
from functools import wraps

from flask import current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename

from app.models.role import RoleModel
from app.models.user import User
from app.utils.translations import (
    LANGUAGE_COOKIE_NAME,
    clear_session_preserving_language,
)

from app.models.volunteerprofilemodel import (
    VOLUNTEER_SKILL_OPTIONS,
    VolunteerProfileModel,
)

PHOTO_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}
PHOTO_MAX_BYTES = 5 * 1024 * 1024


def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)

    return wrapped_view


def admin_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        user = get_current_user()
        if not user:
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("auth.login"))
        if (user.get("role") or "").lower() != "admin":
            flash("Admin access is required.", "error")
            return redirect(url_for("user.profile"))
        return view_func(*args, **kwargs)

    return wrapped_view


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return User.find_by_id(user_id)


def render_profile_page(force_admin_layout: bool = False):
    user = get_current_user() or {}
    full_name = user.get("full_name") or ""
    role = (user.get("role") or "user").lower()
    is_admin = role == "admin"

    # The admin portal uses its own layout and sidebar.
    base_template = "admin_base.html" if is_admin else "base.html"
    role_keys = RoleModel.get_user_roles(user.get("id"), role)

    return render_template(
        "account/profile.html",
        user=user,
        user_name=full_name,
        user_role=role,
        user_initials=User.get_initials(full_name),
        profile_photo_url=_profile_photo_url(user),
        is_authenticated=bool(session.get("user_id")),
        is_admin=is_admin,
        base_template=base_template,
        role_keys=role_keys,
        role_labels=RoleModel.get_role_labels(role_keys),
        role_catalog=RoleModel.get_role_catalog(),
    )


def _avatars_folder() -> str:
    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], "avatars")
    os.makedirs(folder, exist_ok=True)
    return folder


def _profile_photo_url(user):
    photo = (user or {}).get("profile_photo")
    if not photo:
        return None
    return url_for("static", filename=f"uploads/avatars/{photo}")


def _remove_photo_file(filename: str) -> None:
    if not filename:
        return
    safe_name = secure_filename(filename)
    if not safe_name:
        return
    path = os.path.join(_avatars_folder(), safe_name)
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        current_app.logger.warning("Could not delete old profile photo")


def _save_profile_photo(file_storage):
    """Validate and save an uploaded profile image. Returns (filename, error)."""
    if not file_storage or not file_storage.filename:
        return None, None

    original_name = secure_filename(file_storage.filename)
    if "." not in original_name:
        return None, "Please choose a valid image file (JPG, PNG, GIF or WEBP)."

    extension = original_name.rsplit(".", 1)[1].lower()
    if extension not in PHOTO_EXTENSIONS:
        return None, "Photo must be a JPG, PNG, GIF or WEBP image."

    file_storage.stream.seek(0, os.SEEK_END)
    size = file_storage.stream.tell()
    file_storage.stream.seek(0)
    if size > PHOTO_MAX_BYTES:
        return None, "Photo must be 5 MB or smaller."
    if size == 0:
        return None, "The selected photo file is empty."

    filename = f"{uuid.uuid4().hex}.{extension}"
    file_storage.save(os.path.join(_avatars_folder(), filename))
    return filename, None


def handle_profile_update(form_data, redirect_endpoint: str = "user.profile"):
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("auth.login"))

    full_name = (form_data.get("full_name") or "").strip()
    phone = (form_data.get("phone") or "").strip()
    department = (form_data.get("department") or "").strip()

    if not full_name:
        flash("Full name is required.", "error")
        return redirect(url_for(redirect_endpoint))

    if phone:
        valid_phone, phone_error = User.validate_phone(phone)
        if not valid_phone:
            flash(phone_error, "error")
            return redirect(url_for(redirect_endpoint))

    current_user = User.find_by_id(user_id) or {}
    old_photo = current_user.get("profile_photo")
    remove_photo = form_data.get("remove_photo") == "1"
    uploaded = request.files.get("profile_photo")
    photo_message = None

    new_photo, photo_error = _save_profile_photo(uploaded)
    if photo_error:
        flash(photo_error, "error")
        return redirect(url_for(redirect_endpoint))

    User.update_profile(
        user_id=user_id,
        full_name=full_name,
        phone=phone,
        department=department,
    )

    _save_roles_from_form(form_data, user_id, (current_user.get("role") or "user").lower())

    if new_photo:
        User.update_profile_photo(user_id, new_photo)
        if old_photo and old_photo != new_photo:
            _remove_photo_file(old_photo)
        photo_message = "Profile photo updated."
    elif remove_photo and old_photo:
        User.update_profile_photo(user_id, None)
        _remove_photo_file(old_photo)
        photo_message = "Profile photo removed."

    flash(
        "Profile updated successfully." + (f" {photo_message}" if photo_message else ""),
        "success",
    )
    return redirect(url_for(redirect_endpoint))

def _save_roles_from_form(form_data, user_id, account_role: str = "user"):
    """Save selected role checkboxes when a profile or settings form is posted."""
    if account_role == "admin":
        return None
    if not form_data.get("roles_present"):
        return None
    raw_roles = form_data.getlist("roles") if hasattr(form_data, "getlist") else []
    try:
        return RoleModel.set_user_roles(user_id, raw_roles)
    except Exception:
        current_app.logger.exception("Could not save selected roles")
        return None


def render_settings_page(force_admin_layout: bool = False):
    user = get_current_user() or {}
    full_name = user.get("full_name") or ""
    role = (user.get("role") or "user").lower()
    is_admin = role == "admin"
    base_template = "admin_base.html" if is_admin else "base.html"
    role_keys = RoleModel.get_user_roles(user.get("id"), role)

    return render_template(
        "account/settings.html",
        user=user,
        user_name=full_name,
        user_role=role,
        user_initials=User.get_initials(full_name),
        theme_preference=user.get("theme_preference") or "light",
        email_alerts=bool(user.get("email_alerts", True)),
        is_authenticated=bool(session.get("user_id")),
        is_admin=is_admin,
        base_template=base_template,
        active_nav="settings",
        role_keys=role_keys,
        role_labels=RoleModel.get_role_labels(role_keys),
        role_catalog=RoleModel.get_role_catalog(),
        accessibility={
            "large_text": bool(session.get("large_text")),
            "voice_guidance": bool(session.get("voice_guidance")),
        },
        redirect_endpoint=(
            "admin.settings" if (force_admin_layout or is_admin) else "user.settings"
        ),
    )


def handle_settings_update(form_data, redirect_endpoint: str = "user.settings"):
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("auth.login"))

    theme = form_data.get("theme_preference", "light")
    if theme not in User.ALLOWED_THEMES:
        theme = "light"

    font_scale = form_data.get("font_scale", "normal")
    if font_scale not in User.ALLOWED_FONT_SCALES:
        font_scale = "normal"

    email_alerts = bool(form_data.get("email_alerts"))
    sms_alerts = bool(form_data.get("sms_alerts"))
    reduce_motion = bool(form_data.get("reduce_motion"))
    session["large_text"] = bool(form_data.get("large_text"))
    session["voice_guidance"] = bool(form_data.get("voice_guidance"))
    User.update_settings(
        user_id=user_id,
        theme_preference=theme,
        email_alerts=email_alerts,
        sms_alerts=sms_alerts,
        font_scale=font_scale,
        reduce_motion=reduce_motion,
    )
    current_user = User.find_by_id(user_id) or {}
    _save_roles_from_form(
        form_data, user_id, (current_user.get("role") or "user").lower()
    )
    flash("Settings saved.", "success")
    return redirect(url_for(redirect_endpoint))


def render_volunteer_registration():
    user = get_current_user()
    if not user:
        flash("Please sign in to continue.", "warning")
        return redirect(url_for("auth.login"))
    if (user.get("role") or "").lower() == "admin":
        flash("Volunteer registration is for non-admin accounts.", "error")
        return redirect(url_for("admin.profile"))

    return render_template(
        "account/volunteer_registration.html",
        profile=VolunteerProfileModel.get_for_user(user["id"]),
        skill_options=VOLUNTEER_SKILL_OPTIONS,
        active_nav="profile",
    )


def handle_volunteer_registration(form_data):
    user = get_current_user()
    if not user:
        flash("Please sign in to continue.", "warning")
        return redirect(url_for("auth.login"))
    if (user.get("role") or "").lower() == "admin":
        flash("Volunteer registration is for non-admin accounts.", "error")
        return redirect(url_for("admin.profile"))

    try:
        VolunteerProfileModel.save_for_user(
            user_id=user["id"],
            skills=form_data.getlist("skills"),
            other_skill=form_data.get("other_skill", ""),
            availability=form_data.get("availability", ""),
            location=form_data.get("location", ""),
            latitude=form_data.get("latitude", ""),
            longitude=form_data.get("longitude", ""),
        )
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("user.volunteer_registration"))

    flash("Volunteer registration saved.", "success")
    return redirect(url_for("user.volunteer_registration"))



def handle_account_deletion(form_data, redirect_endpoint: str = "user.profile"):
    """Delete the signed-in user's own account after username confirmation."""
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("auth.login"))

    user = User.find_by_id(user_id) or {}
    if (user.get("role") or "").lower() == "admin":
        flash("The administrator account cannot be deleted.", "error")
        return redirect(url_for(redirect_endpoint))

    confirm = (form_data.get("confirm_username") or "").strip()
    allowed_names = {
        (user.get("full_name") or "").strip().lower(),
        (user.get("email") or "").strip().lower(),
    }
    if not confirm or confirm.lower() not in allowed_names:
        flash("Type your username exactly to delete your account.", "error")
        return redirect(url_for(redirect_endpoint))

    ok, message = User.admin_delete(user_id)
    if ok:
        photo = user.get("profile_photo")
        if photo:
            _remove_photo_file(photo)
        clear_session_preserving_language(
            session, request.cookies.get(LANGUAGE_COOKIE_NAME)
        )
        flash("Your account has been deleted.", "success")
        return redirect(url_for("auth.login"))

    flash(message, "error")
    return redirect(url_for(redirect_endpoint))
