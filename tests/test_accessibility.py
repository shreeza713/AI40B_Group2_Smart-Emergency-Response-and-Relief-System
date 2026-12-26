from unittest.mock import patch

import pytest
from flask import Flask, session
from jinja2 import ChoiceLoader, DictLoader, Environment, FileSystemLoader

from app import create_app
from app.controllers import rolecontroller
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def app():
    application = create_app(testing=True)
    yield application


@pytest.fixture
def client(app):
    return app.test_client()


def test_accessibility_page_loads(client):
    response = client.get("/accessibility/")

    assert response.status_code == 200


def test_accessibility_page_contains_title(client):
    response = client.get("/accessibility/")

    assert b"Accessibility" in response.data


def test_donor_can_open_donations_from_accessibility_page(client, app):
    @app.context_processor
    def donor_context():
        return {
            "is_authenticated": True,
            "has_feature": lambda feature: feature == "donations",
        }

    response = client.get("/accessibility/")

    assert response.status_code == 200
    assert b'href="/workspace/donations"' in response.data
    assert b'"donations": "/workspace/donations"' in response.data


def test_donations_are_hidden_from_the_user_workspace():
    environment = Environment(
        loader=ChoiceLoader(
            [
                FileSystemLoader(str(PROJECT_ROOT / "app" / "templates")),
                DictLoader({"empty_base.html": "{% block content %}{% endblock %}"}),
            ]
        )
    )
    template = environment.get_template("workspace.html")

    rendered = template.render(
        base_template="empty_base.html",
        app_name="ResponZa",
        account_role="user",
        role_keys=[],
        is_admin=False,
        region="Test Area",
        features=[
            {
                "key": "donations",
                "endpoint": "roles.donations",
                "story": "7.2",
            },
            {
                "key": "feedback",
                "endpoint": "roles.feedback",
                "story": "10.1",
            },
        ],
        t=lambda key, **kwargs: f"{key}:{kwargs.get('count', '')}",
        url_for=lambda endpoint: f"/{endpoint}",
    )

    assert "features.label_donations" not in rendered
    assert "features.label_feedback" in rendered
    assert "workspace.available:1" in rendered


@pytest.mark.parametrize(
    ("role", "expected_feature_keys"),
    [
        ("user", ["feedback"]),
        ("admin", ["donations", "feedback"]),
    ],
)
def test_workspace_backend_filters_donations_for_users(
    role, expected_feature_keys
):
    features = [
        {"key": "donations", "endpoint": "roles.donations"},
        {"key": "feedback", "endpoint": "roles.feedback"},
    ]
    app = Flask(__name__)
    app.secret_key = "test"

    with app.test_request_context("/workspace"):
        session["user_role"] = role
        with (
            patch.object(
                rolecontroller,
                "_session_account",
                return_value=({}, role, ["donor"]),
            ),
            patch.object(
                rolecontroller.RoleModel, "features_for", return_value=features
            ),
            patch.object(
                rolecontroller.RoleModel, "get_role_labels", return_value=[]
            ),
            patch.object(
                rolecontroller.RoleModel, "get_role_catalog", return_value=[]
            ),
            patch.object(
                rolecontroller,
                "render_template",
                side_effect=lambda _template, **context: context,
            ),
        ):
            context = rolecontroller.RoleWorkspaceView().get()

    assert [feature["key"] for feature in context["features"]] == expected_feature_keys


def test_generated_donation_payment_details_are_nonfunctional_demo_values():
    with patch.object(rolecontroller.secrets, "randbelow", return_value=23456):
        details = rolecontroller._demo_donation_payment_details()

    assert details["cash_phone"] == "DEMO ONLY: +977-98-DEMO-123456 (not callable)"
    assert "not a real bank" in details["online_provider"]
    assert details["online_account_number"] == "DEMO-ACCT-123456"


def test_online_demo_qr_contains_requested_amount_and_nonpayment_marker():
    application = Flask(__name__)
    application.secret_key = "test"
    with application.test_request_context(
        "/workspace/donations?receipt=DON-00042"
    ):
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


def test_large_text_setting_is_saved(client):
    response = client.post(
        "/accessibility/save",
        data={"large_text": "on"},
        follow_redirects=True
    )

    assert response.status_code == 200


def test_voice_guidance_setting_is_saved(client):
    response = client.post(
        "/accessibility/save",
        data={"voice_guidance": "on"},
        follow_redirects=True
    )

    assert response.status_code == 200


def test_multiple_accessibility_settings_are_saved(client):
    response = client.post(
        "/accessibility/save",
        data={
            "large_text": "on",
            "voice_guidance": "on"
        },
        follow_redirects=True
    )

    assert response.status_code == 200


def test_settings_can_be_disabled(client):
    response = client.post(
        "/accessibility/save",
        data={},
        follow_redirects=True
    )

    assert response.status_code == 200
