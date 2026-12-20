"""End-to-end tests for separate User and Admin authentication, registration, and OTP."""

import re
import uuid

import pytest

from app import create_app
from app.models.user import User
from app.utils.db import get_db_connection


@pytest.fixture()
def app():
    application = create_app(testing=True)
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def cleanup_test_users(app):
    """Delete any test users created during a test run without touching id=1."""
    created_emails = []
    yield created_emails

    if not created_emails:
        return

    with app.app_context():
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                for email in created_emails:
                    cursor.execute(
                        "DELETE FROM users WHERE LOWER(TRIM(email)) = %s AND id != 1",
                        (email.lower(),),
                    )
            conn.commit()
        finally:
            conn.close()


def _unique_user_payload():
    suffix = uuid.uuid4().hex[:8]
    digits = str(int(suffix, 16))[:10].ljust(10, "5")
    return {
        "fullname": f"Test User {suffix}",
        "email": f"test_{suffix}@example.com",
        "phone": f"98{digits[:8]}",
        "password": "ValidPass@123",
        "confirm_password": "ValidPass@123",
    }


def _extract_dev_otp(html_bytes: bytes) -> str:
    html = html_bytes.decode("utf-8", errors="ignore")
    match = re.search(r"Local verification OTP:\s*<strong>(\d{6})</strong>", html)
    assert match, "Expected local verification OTP in verify_otp response"
    return match.group(1)


def test_unauthenticated_routes_redirect(client):
    assert client.get("/").headers["Location"].endswith("/login")
    assert client.get("/dashboard").headers["Location"].endswith("/login")
    assert client.get("/report").headers["Location"].endswith("/login")
    assert client.get("/map").headers["Location"].endswith("/login")
    assert client.get("/incidents").headers["Location"].endswith("/login")
    assert client.get("/alerts").headers["Location"].endswith("/login")
    assert client.get("/security").headers["Location"].endswith("/login")
    assert client.get("/admin").headers["Location"].endswith("/admin/login")
    assert client.get("/admin/dashboard").headers["Location"].endswith("/admin/login")


def test_registration_validation_errors(app, client, cleanup_test_users):
    base = _unique_user_payload()
    cleanup_test_users.append(base["email"])

    # Weak password (no uppercase, no special char, too short)
    weak = dict(base, password="abc", confirm_password="abc")
    resp = client.post("/register", data=weak, follow_redirects=True)
    assert b"at least 7 characters" in resp.data
    with app.app_context():
        assert User.find_by_email(base["email"]) is None

    # Mismatched confirm password
    mismatch = dict(base, confirm_password="OtherPass@123")
    resp = client.post("/register", data=mismatch, follow_redirects=True)
    assert b"Passwords do not match" in resp.data
    with app.app_context():
        assert User.find_by_email(base["email"]) is None

    # Predefined admin email blocked
    admin_attempt = dict(base, email="adminresponza@gmail.com")
    resp = client.post("/register", data=admin_attempt, follow_redirects=True)
    assert b"cannot be used for user registration" in resp.data


def test_full_user_registration_otp_login_and_access_control(
    app, client, cleanup_test_users
):
    payload = _unique_user_payload()
    cleanup_test_users.append(payload["email"])

    # Attempt privilege escalation via form field role=admin -> must be ignored
    reg_payload = dict(payload, role="admin")
    resp = client.post("/register", data=reg_payload, follow_redirects=True)
    assert resp.status_code == 200
    assert b"OTP Verification" in resp.data

    with app.app_context():
        saved = User.find_by_email(payload["email"])
        assert saved is not None
        assert saved["role"] == "user"
        assert saved["is_verified"] == 0
        assert saved["password_hash"] != payload["password"]
        assert User.verify_password(payload["password"], saved["password_hash"])

    # Duplicate email and phone rejected
    dup_email = _unique_user_payload()
    dup_email["email"] = payload["email"]
    cleanup_test_users.append(dup_email["email"])
    resp_dup_e = client.post("/register", data=dup_email, follow_redirects=True)
    assert b"email address already exists" in resp_dup_e.data

    dup_phone = _unique_user_payload()
    dup_phone["phone"] = payload["phone"]
    cleanup_test_users.append(dup_phone["email"])
    resp_dup_p = client.post("/register", data=dup_phone, follow_redirects=True)
    assert b"phone number already exists" in resp_dup_p.data

    # Login before OTP verification must be blocked and redirect to /verify-otp
    resp_unverified = client.post(
        "/login",
        data={"identity": payload["email"], "password": payload["password"]},
        follow_redirects=True,
    )
    assert b"OTP Verification" in resp_unverified.data
    otp_code = _extract_dev_otp(resp_unverified.data)

    # Wrong OTP fails
    resp_bad_otp = client.post(
        "/verify-otp",
        data={"identity": payload["email"], "otp": "000000"},
        follow_redirects=True,
    )
    assert b"Invalid OTP code" in resp_bad_otp.data

    # Valid OTP activates account
    resp_good_otp = client.post(
        "/verify-otp",
        data={"identity": payload["email"], "otp": otp_code},
        follow_redirects=True,
    )
    assert b"Account verified and activated" in resp_good_otp.data

    with app.app_context():
        activated = User.find_by_email(payload["email"])
        assert activated["is_verified"] == 1

    # Regular user CANNOT log in via Admin Login portal
    resp_admin_try = client.post(
        "/admin/login",
        data={"email": payload["email"], "password": payload["password"]},
        follow_redirects=True,
    )
    assert b"not authorized to access the admin portal" in resp_admin_try.data

    # Log in via User Login with email
    resp_login_email = client.post(
        "/login",
        data={"identity": payload["email"], "password": payload["password"]},
        follow_redirects=True,
    )
    assert b"Emergency Operations Overview" in resp_login_email.data
    assert payload["fullname"].encode() in resp_login_email.data

    # Logged-in regular user CANNOT access Admin Dashboard
    resp_admin_page = client.get("/admin/dashboard", follow_redirects=True)
    assert b"not authorized to access the admin dashboard" in resp_admin_page.data
    assert b"Emergency Operations Overview" in resp_admin_page.data

    # Logout clears session
    resp_logout = client.post("/logout", follow_redirects=True)
    assert b"You have been logged out" in resp_logout.data
    assert client.get("/dashboard").headers["Location"].endswith("/login")

    # Log in via User Login with phone number
    resp_login_phone = client.post(
        "/login",
        data={"identity": payload["phone"], "password": payload["password"]},
        follow_redirects=True,
    )
    assert b"Emergency Operations Overview" in resp_login_phone.data


def test_predefined_admin_exists_and_separate_admin_portal(
    app, client, cleanup_test_users
):
    # Verify predefined admin record in responza_db
    with app.app_context():
        admin_row = User.find_by_email("adminresponza@gmail.com")
        assert admin_row is not None
        assert admin_row["role"] == "admin"
        assert admin_row["is_verified"] == 1

    # Create an isolated test admin account to test full Admin Login without altering id=1
    suffix = uuid.uuid4().hex[:8]
    test_admin_email = f"admin_{suffix}@example.com"
    test_admin_pw = "AdminPass@999"
    cleanup_test_users.append(test_admin_email)

    app.config["ADMIN_EMAIL"] = test_admin_email
    app.config["ADMIN_PASSWORD"] = test_admin_pw

    # Admin CANNOT log in via regular User Login page
    with app.app_context():
        User.ensure_admin_account(
            email=test_admin_email,
            full_name="Test Admin",
            password=test_admin_pw,
        )

    resp_user_portal = client.post(
        "/login",
        data={"identity": test_admin_email, "password": test_admin_pw},
        follow_redirects=True,
    )
    assert b"Admin Login portal" in resp_user_portal.data
    assert client.get("/dashboard").headers["Location"].endswith("/login")

    # Wrong admin password rejected
    resp_bad_admin = client.post(
        "/admin/login",
        data={"email": test_admin_email, "password": "WrongPassword@1"},
        follow_redirects=True,
    )
    assert b"Invalid admin email or password" in resp_bad_admin.data

    # Valid admin login redirects to Admin Dashboard
    resp_admin_ok = client.post(
        "/admin/login",
        data={"email": test_admin_email, "password": test_admin_pw},
        follow_redirects=True,
    )
    assert b"Admin panel" in resp_admin_ok.data
    assert b"Test Admin" in resp_admin_ok.data

    # Admin is NOT treated as a regular user on /dashboard
    resp_user_dash = client.get("/dashboard", follow_redirects=True)
    assert b"Administrators must use the Admin Dashboard" in resp_user_dash.data
    assert b"Admin panel" in resp_user_dash.data

    # Admin logout clears session
    resp_admin_out = client.post("/admin/logout", follow_redirects=True)
    assert b"logged out of the admin portal" in resp_admin_out.data
    assert client.get("/admin/dashboard").headers["Location"].endswith("/admin/login")
