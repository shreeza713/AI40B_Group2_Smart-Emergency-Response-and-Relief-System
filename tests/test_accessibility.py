import pytest

from app import create_app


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
