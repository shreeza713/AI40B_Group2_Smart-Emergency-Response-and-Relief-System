"""Automated tests for settings themes/features, profile photo upload, and sign-out confirm."""

import io
import os
import uuid

import pytest

from app import create_app
from app.models.user import User
from app.utils.db import get_db_connection

VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    b"\x00\x00\x00\x0cIDATx\x9cc```\x00\x00\x00\x04\x00\x01\xf6\x178U"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)


@pytest.fixture()
def app():
    application = create_app(testing=True)
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def test_user_and_cleanup(app):
    created_emails = []

    def _create_verified_user():
        suffix = uuid.uuid4().hex[:8]
        digits = str(int(suffix, 16))[:10].ljust(10, "2")
        email = f"set_{suffix}@example.com"
        phone = f"98{digits[:8]}"
        password = "SettingPass@123"
        with app.app_context():
            user_id = User.create(
                full_name=f"Settings User {suffix}",
                email=email,
                phone=phone,
                password=password,
                role="user",
                is_verified=1,
            )
        created_emails.append(email)
        return {"id": user_id, "email": email, "phone": phone, "password": password}

    yield _create_verified_user

    if created_emails:
        with app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    for email in created_emails:
                        cursor.execute(
                            "SELECT id, profile_photo FROM users WHERE LOWER(TRIM(email)) = %s AND id != 1",
                            (email.lower(),),
                        )
                        rows = cursor.fetchall()
                        for row in rows:
                            photo = row.get("profile_photo")
                            if photo:
                                path = os.path.join(
                                    app.config["UPLOAD_FOLDER"], "avatars", photo
                                )
                                if os.path.isfile(path):
                                    os.remove(path)
                        cursor.execute(
                            "DELETE FROM users WHERE LOWER(TRIM(email)) = %s AND id != 1",
                            (email.lower(),),
                        )
                conn.commit()
            finally:
                conn.close()


def _login_user(client, user):
    resp = client.post(
        "/login",
        data={"identity": user["email"], "password": user["password"]},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Emergency Operations Overview" in resp.data


def test_settings_page_has_themes_and_new_options(client, test_user_and_cleanup):
    user = test_user_and_cleanup()
    _login_user(client, user)

    resp = client.get("/account/settings")
    assert resp.status_code == 200
    for theme in ("light", "dark", "system", "warm", "high-contrast"):
        assert f'value="{theme}"'.encode() in resp.data
    assert b'name="font_scale"' in resp.data
    assert b'name="reduce_motion"' in resp.data
    assert b'name="sms_alerts"' in resp.data
    assert b'name="email_alerts"' in resp.data
    assert b"settings.js" in resp.data
    assert b"theme.js" in resp.data


def test_theme_and_feature_preferences_apply(app, client, test_user_and_cleanup):
    user = test_user_and_cleanup()
    _login_user(client, user)

    # Save dark theme, large text, reduce motion, SMS alerts on, email alerts off
    resp = client.post(
        "/account/settings",
        data={
            "theme_preference": "dark",
            "font_scale": "large",
            "reduce_motion": "1",
            "sms_alerts": "1",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Settings saved." in resp.data
    assert b'data-theme="dark"' in resp.data
    assert b'data-font="large"' in resp.data
    assert b'data-reduce-motion="true"' in resp.data

    with app.app_context():
        saved = User.find_by_id(user["id"])
        assert saved["theme_preference"] == "dark"
        assert saved["font_scale"] == "large"
        assert saved["reduce_motion"] == 1
        assert saved["sms_alerts"] == 1
        assert saved["email_alerts"] == 0

    # Theme applies on other pages too (sidebar/dashboard)
    dash = client.get("/dashboard")
    assert b'data-theme="dark"' in dash.data

    # Warm and high-contrast themes are accepted
    for theme in ("warm", "high-contrast", "system"):
        client.post(
            "/account/settings",
            data={"theme_preference": theme, "font_scale": "normal"},
        )
        with app.app_context():
            assert User.find_by_id(user["id"])["theme_preference"] == theme

    # Invalid theme and font values fall back safely
    client.post(
        "/account/settings",
        data={"theme_preference": "rainbow", "font_scale": "huge"},
    )
    with app.app_context():
        saved = User.find_by_id(user["id"])
        assert saved["theme_preference"] == "light"
        assert saved["font_scale"] == "normal"


def test_profile_photo_upload_replace_and_remove(app, client, test_user_and_cleanup):
    user = test_user_and_cleanup()
    _login_user(client, user)

    # Profile page has a file input for browsing computer folders
    page = client.get("/account/profile")
    assert page.status_code == 200
    assert b'enctype="multipart/form-data"' in page.data
    assert b'name="profile_photo"' in page.data
    assert b'type="file"' in page.data
    assert b"profile.js" in page.data

    # Invalid file type is rejected
    bad = client.post(
        "/account/profile",
        data={
            "full_name": "Photo Tester",
            "phone": user["phone"],
            "department": "Field",
            "profile_photo": (io.BytesIO(b"<script>alert(1)</script>"), "bad.txt"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"Photo must be a JPG, PNG, GIF or WEBP image." in bad.data
    with app.app_context():
        assert not User.find_by_id(user["id"]).get("profile_photo")

    # Valid PNG upload saves the file and shows the photo on profile + topbar
    resp = client.post(
        "/account/profile",
        data={
            "full_name": "Photo Tester",
            "phone": user["phone"],
            "department": "Field",
            "profile_photo": (io.BytesIO(VALID_PNG_BYTES), "avatar.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Profile photo updated." in resp.data

    with app.app_context():
        saved = User.find_by_id(user["id"])
        photo_name = saved["profile_photo"]
        assert photo_name
        photo_path = os.path.join(app.config["UPLOAD_FOLDER"], "avatars", photo_name)
        assert os.path.isfile(photo_path)

    assert f"/static/uploads/avatars/{photo_name}".encode() in resp.data
    assert b"Remove current photo" in resp.data

    # Remove the photo
    removed = client.post(
        "/account/profile",
        data={
            "full_name": "Photo Tester",
            "phone": user["phone"],
            "department": "Field",
            "remove_photo": "1",
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert removed.status_code == 200
    assert b"Profile photo removed." in removed.data
    with app.app_context():
        assert not User.find_by_id(user["id"]).get("profile_photo")
    assert not os.path.isfile(photo_path)


def test_signout_confirmation_modal_and_logout_flow(client, test_user_and_cleanup):
    user = test_user_and_cleanup()
    _login_user(client, user)

    page = client.get("/dashboard")
    assert b'id="logout-confirm"' in page.data
    assert b"Do you really want to sign out?" in page.data
    assert b"Yes, sign out" in page.data
    assert b"No, stay signed in" in page.data

    # Confirm "yes" path: the logout POST still ends the session
    resp = client.post("/logout", follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/login")

    # Session is gone after logout
    after = client.get("/dashboard")
    assert after.status_code == 302
    assert after.headers["Location"].endswith("/login")
