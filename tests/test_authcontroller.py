
"""
Tests for ResponZa Authentication Controller.

Run using:
    pytest tests/test_authcontroller.py -v
"""

import pytest
from unittest.mock import patch

from app import create_app
from app.controllers import authcontroller


@pytest.fixture
def app():
    app = create_app(testing=True)
    app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        SECRET_KEY="test-secret-key",
    )
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def get_url(app, endpoint):
    """Get URL for a registered Flask endpoint."""
    from flask import url_for

    with app.test_request_context():
        return url_for(endpoint)


# --------------------------------------------------
# LOGIN TESTS
# --------------------------------------------------

def test_login_page_loads(client, app):
    response = client.get(get_url(app, "auth.login"))
    assert response.status_code == 200


def test_login_empty_fields(client, app):
    response = client.post(
        get_url(app, "auth.login"),
        data={"identity": "", "password": ""},
    )

    assert response.status_code == 200


def test_login_invalid_user(client, app):
    with patch.object(
        authcontroller.User, "find_by_identity", return_value=None
    ):
        response = client.post(
            get_url(app, "auth.login"),
            data={
                "identity": "unknown@example.com",
                "password": "WrongPassword123!",
            },
        )

    assert response.status_code == 200


def test_login_invalid_password(client, app):
    user = {
        "id": 1,
        "password_hash": "hashed_password",
        "role": "user",
        "locked_until": None,
    }

    with patch.object(authcontroller.User, "find_by_identity", return_value=user), \
         patch.object(authcontroller.User, "verify_password", return_value=False), \
         patch.object(authcontroller.User, "record_failed_login") as failed:

        response = client.post(
            get_url(app, "auth.login"),
            data={
                "identity": "user@example.com",
                "password": "WrongPassword123!",
            },
        )

        failed.assert_called_once_with(1)

    assert response.status_code == 200


def test_login_success(client, app):
    user = {
        "id": 1,
        "full_name": "Test User",
        "email": "user@example.com",
        "phone": "9800000000",
        "password_hash": "hashed_password",
        "role": "user",
        "is_verified": 1,
        "locked_until": None,
    }

    with patch.object(authcontroller.User, "find_by_identity", return_value=user), \
         patch.object(authcontroller.User, "verify_password", return_value=True), \
         patch.object(authcontroller.User, "reset_failed_logins"):

        response = client.post(
            get_url(app, "auth.login"),
            data={
                "identity": "user@example.com",
                "password": "CorrectPassword123!",
            },
        )

    assert response.status_code == 302

    with client.session_transaction() as session:
        assert session["user_id"] == 1
        assert session["user_role"] == "user"
        assert session["auth_portal"] == "user"


# --------------------------------------------------
# REGISTRATION TESTS
# --------------------------------------------------

def test_register_page_loads(client, app):
    response = client.get(get_url(app, "auth.register"))
    assert response.status_code == 200


def test_register_invalid_fullname(client, app):
    response = client.post(
        get_url(app, "auth.register"),
        data={
            "fullname": "A",
            "email": "test@example.com",
            "phone": "9800000000",
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200


def test_register_password_mismatch(client, app):
    with patch.object(
        authcontroller.User, "validate_email",
        return_value=(True, "")
    ), patch.object(
        authcontroller.User, "validate_phone",
        return_value=(True, "")
    ), patch.object(
        authcontroller.User, "validate_password",
        return_value=(True, "")
    ):

        response = client.post(
            get_url(app, "auth.register"),
            data={
                "fullname": "Test User",
                "email": "test@example.com",
                "phone": "9800000000",
                "password": "StrongPassword123!",
                "confirm_password": "DifferentPassword123!",
            },
        )

    assert response.status_code == 200


def test_register_existing_email(client, app):
    with patch.object(
        authcontroller.User, "validate_email",
        return_value=(True, "")
    ), patch.object(
        authcontroller.User, "validate_phone",
        return_value=(True, "")
    ), patch.object(
        authcontroller.User, "validate_password",
        return_value=(True, "")
    ), patch.object(
        authcontroller.User, "find_by_email",
        return_value={"id": 1}
    ):

        response = client.post(
            get_url(app, "auth.register"),
            data={
                "fullname": "Test User",
                "email": "test@example.com",
                "phone": "9800000000",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
            },
        )

    assert response.status_code == 200


def test_register_success(client, app):
    with patch.object(
        authcontroller.User, "validate_email",
        return_value=(True, "")
    ), patch.object(
        authcontroller.User, "validate_phone",
        return_value=(True, "")
    ), patch.object(
        authcontroller.User, "validate_password",
        return_value=(True, "")
    ), patch.object(
        authcontroller.User, "find_by_email",
        return_value=None
    ), patch.object(
        authcontroller.User, "find_by_phone",
        return_value=None
    ), patch.object(
        authcontroller.User, "create",
        return_value=10
    ), patch.object(
        authcontroller.User, "set_otp"
    ), patch.object(
        authcontroller, "send_otp",
        return_value={}
    ):

        response = client.post(
            get_url(app, "auth.register"),
            data={
                "fullname": "Test User",
                "email": "test@example.com",
                "phone": "9800000000",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
            },
        )

    assert response.status_code == 302

    with client.session_transaction() as session:
        assert session["pending_verify_user_id"] == 10


# --------------------------------------------------
# OTP VERIFICATION TESTS
# --------------------------------------------------

def test_verify_otp_page_loads(client, app):
    response = client.get(get_url(app, "auth.verify_otp"))
    assert response.status_code == 200


def test_verify_otp_success(client, app):
    user = {
        "id": 10,
        "role": "user",
        "email": "test@example.com",
    }

    with client.session_transaction() as session:
        session["pending_verify_user_id"] = 10

    with patch.object(
        authcontroller.User, "find_by_id", return_value=user
    ), patch.object(
        authcontroller.User, "verify_otp",
        return_value=(True, "Verified")
    ):

        response = client.post(
            get_url(app, "auth.verify_otp"),
            data={
                "identity": "test@example.com",
                "otp": "123456",
            },
        )

    assert response.status_code == 302

    with client.session_transaction() as session:
        assert "pending_verify_user_id" not in session


def test_verify_otp_invalid(client, app):
    user = {
        "id": 10,
        "role": "user",
        "email": "test@example.com",
    }

    with client.session_transaction() as session:
        session["pending_verify_user_id"] = 10

    with patch.object(
        authcontroller.User, "find_by_id", return_value=user
    ), patch.object(
        authcontroller.User, "verify_otp",
        return_value=(False, "Invalid OTP")
    ):

        response = client.post(
            get_url(app, "auth.verify_otp"),
            data={
                "identity": "test@example.com",
                "otp": "000000",
            },
        )

    assert response.status_code == 200


# --------------------------------------------------
# RESEND OTP TESTS
# --------------------------------------------------

def test_resend_otp_success(client, app):
    user = {
        "id": 10,
        "role": "user",
        "email": "test@example.com",
        "phone": "9800000000",
        "is_verified": 0,
    }

    with client.session_transaction() as session:
        session["pending_verify_user_id"] = 10

    with patch.object(
        authcontroller.User, "find_by_id", return_value=user
    ), patch.object(
        authcontroller.User, "set_otp"
    ), patch.object(
        authcontroller, "send_otp", return_value={}
    ):

        response = client.post(
            get_url(app, "auth.resend_otp"),
            data={"identity": "test@example.com"},
        )

    assert response.status_code == 302



# --------------------------------------------------
# LOGOUT TESTS
# --------------------------------------------------

def test_logout(client, app):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["user_role"] = "user"

    response = client.post(get_url(app, "auth.logout"))

    assert response.status_code == 302

    with client.session_transaction() as session:
        assert "user_id" not in session


# --------------------------------------------------
# FORGOT PASSWORD TESTS
# --------------------------------------------------

def test_forgot_password_page_loads(client, app):
    response = client.get(get_url(app, "auth.forgot_password"))
    assert response.status_code == 200


def test_forgot_password_empty_identity(client, app):
    response = client.post(
        get_url(app, "auth.forgot_password"),
        data={"identity": ""},
    )

    assert response.status_code == 200


def test_forgot_password_valid_identity(client, app):
    response = client.post(
        get_url(app, "auth.forgot_password"),
        data={"identity": "test@example.com"},
    )

    assert response.status_code == 200
