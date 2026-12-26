"""Tests for the accessibility options, now part of the Settings page."""

import uuid
from unittest.mock import patch

import pytest
from flask import Flask, session

from app import create_app
from app.controllers import rolecontroller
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
def test_user_and_cleanup(app):
    created_emails = []

    def _create_verified_user():
        suffix = uuid.uuid4().hex[:8]
        digits = str(int(suffix, 16))[:8].ljust(8, "2")
        email = f"a11y_{suffix}@example.com"
        phone = f"98{digits}"
        password = "AccessPass@123"
        with app.app_context():
            user_id = User.create(
                full_name=f"Accessibility User {suffix}",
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


def test_accessibility_page_is_removed(client):
    response = client.get("/accessibility/")

    assert response.status_code == 404


def test_settings_page_has_accessibility_controls(client, test_user_and_cleanup):
    user = test_user_and_cleanup()
    _login_user(client, user)

    response = client.get("/account/settings")

    assert response.status_code == 200
    assert b'name="large_text"' in response.data
    assert b'name="voice_guidance"' in response.data
    assert b"speakGuidance()" in response.data
    assert b"processVoiceCommand()" in response.data
    assert b"Emergency services" in response.data


def test_large_text_option_is_saved(client, test_user_and_cleanup):
    user = test_user_and_cleanup()
    _login_user(client, user)

    response = client.post(
        "/account/settings",
        data={"theme_preference": "light", "font_scale": "normal", "large_text": "1"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b'data-large-text="true"' in response.data


def test_voice_guidance_option_is_saved(client, test_user_and_cleanup, app):
    user = test_user_and_cleanup()
    _login_user(client, user)

    response = client.post(
        "/account/settings",
        data={"theme_preference": "light", "font_scale": "normal", "voice_guidance": "1"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    with client.session_transaction() as session:
        assert session.get("voice_guidance") is True


def test_accessibility_options_can_be_disabled(client, test_user_and_cleanup):
    user = test_user_and_cleanup()
    _login_user(client, user)

    client.post(
        "/account/settings",
        data={"theme_preference": "light", "large_text": "1", "voice_guidance": "1"},
        follow_redirects=True,
    )
    response = client.post(
        "/account/settings",
        data={"theme_preference": "light"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b'data-large-text="false"' in response.data
    with client.session_transaction() as session:
        assert not session.get("voice_guidance")


def test_generated_donation_payment_details_are_nonfunctional_demo_values():
    with patch.object(rolecontroller.secrets, "randbelow", return_value=23456):
        details = rolecontroller._demo_donation_payment_details()

    assert details["cash_phone"] == "DEMO ONLY: +977-98-DEMO-123456 (not callable)"
    assert "not a real bank" in details["online_provider"]
    assert details["online_account_number"] == "DEMO-ACCT-123456"


def test_online_demo_qr_contains_requested_amount_and_nonpayment_marker():
    application = Flask(__name__)
    application.secret_key = "test"
    with application.test_request_context("/workspace/donations?receipt=DON-00042"):
        session["user_id"] = 7
        session["user_role"] = "user"
        with (
            patch.object(rolecontroller.DonationModel, "recent_for_user", return_value=[]),
            patch.object(rolecontroller.DonationModel, "summary", return_value={}),
            patch.object(
                rolecontroller.DonationModel,
                "payment_settings",
                return_value={
                    "cash_location": "",
                    "cash_phone": "",
                    "online_provider": "",
                    "online_account_name": "",
                    "online_account_number": "",
                    "online_qr_payload": "",
                },
            ),
            patch.object(
                rolecontroller.DonationModel,
                "find_for_user",
                return_value={
                    "receipt_no": "DON-00042",
                    "donation_type": "Online",
                    "amount": 275.5,
                },
            ),
            patch.object(
                rolecontroller, "_qr_data_uri", side_effect=lambda payload: payload
            ),
        ):
            context = rolecontroller.RoleDonationsView()._context()

    assert "DEMO ONLY - NOT A PAYMENT" in context["demo_payment_qr"]
    assert "Amount NPR 275.50" in context["demo_payment_qr"]
    assert context["cash_is_demo"] is True
    assert context["online_is_demo"] is True
