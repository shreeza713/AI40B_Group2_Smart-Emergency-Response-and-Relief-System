import pytest
from flask import Flask

from app.controllers.accessibilitycontroller import AccessibilityController


@pytest.fixture
def app():
    app = Flask(__name__)
    app.secret_key = "test-secret-key"

    app.add_url_rule(
        "/accessibility/",
        view_func=AccessibilityController.index,
        endpoint="accessibility.index"
    )

    app.add_url_rule(
        "/accessibility/save",
        view_func=AccessibilityController.save_settings,
        methods=["POST"],
        endpoint="accessibility.save_settings"
    )

    return app


@pytest.fixture
def client(app):
    return app.test_client()


def test_accessibility_page_loads(client):
    response = client.get("/accessibility/")

    assert response.status_code == 200


def test_accessibility_page_contains_title(client):
    response = client.get("/accessibility/")

    assert b"Accessibility" in response.data


def test_large_text_setting_is_saved(client):
    response = client.post(
        "/accessibility/save",
        data={"large_text": "on"},
        follow_redirects=True
    )

    assert response.status_code == 200


def test_high_contrast_setting_is_saved(client):
    response = client.post(
        "/accessibility/save",
        data={"high_contrast": "on"},
        follow_redirects=True
    )

    assert response.status_code == 200


def test_both_accessibility_settings_are_saved(client):
    response = client.post(
        "/accessibility/save",
        data={
            "large_text": "on",
            "high_contrast": "on"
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
    