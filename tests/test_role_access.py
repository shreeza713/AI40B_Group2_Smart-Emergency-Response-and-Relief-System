"""Tests for User Story 1.5: role-based feature access."""

import pytest

from app import create_app
from app.models.role import RoleModel
from app.models.user import User


@pytest.fixture()
def app():
    return create_app(testing=True)


@pytest.fixture()
def client(app):
    return app.test_client()


def _login(client, user_id=987654):
    with client.session_transaction() as sess:
        sess["user_id"] = user_id
        sess["user_role"] = "user"
        sess["auth_portal"] = "user"


def _mock_user(monkeypatch, user_id=987654):
    user = {
        "id": user_id,
        "full_name": "Role Test",
        "email": "role_test@example.com",
        "role": "user",
        "is_verified": 1,
    }
    monkeypatch.setattr(
        User, "find_by_id", staticmethod(lambda uid: user if uid == user_id else None)
    )


def _grant(monkeypatch, *roles):
    monkeypatch.setattr(
        RoleModel,
        "get_user_roles",
        staticmethod(lambda user_id=None, account_role="user": list(roles)),
    )


def test_default_role_is_victim(app):
    with app.app_context():
        # No saved role rows for this user id, so the default applies.
        assert RoleModel.get_user_roles(987655, "user") == ["victim"]


def test_default_role_gets_victim_pages(client, monkeypatch):
    _login(client)
    _mock_user(monkeypatch)
    _grant(monkeypatch, "victim")

    assert client.get("/report/sos").status_code == 200
    assert client.get("/incidents/").status_code == 200
    assert client.get("/workspace/analytics").headers["Location"].endswith("/dashboard")
    assert client.get("/account/volunteer-registration").headers["Location"].endswith(
        "/dashboard"
    )


def test_researcher_role_gets_research_pages_only(client, monkeypatch):
    _login(client)
    _mock_user(monkeypatch)
    _grant(monkeypatch, "researcher")

    assert client.get("/workspace/analytics").status_code == 200
    assert client.get("/report/sos").headers["Location"].endswith("/dashboard")
    assert client.get("/incidents/").headers["Location"].endswith("/dashboard")
    assert client.get("/hazards/").headers["Location"].endswith("/dashboard")


def test_volunteer_role_gets_volunteer_page(client, monkeypatch):
    _login(client)
    _mock_user(monkeypatch)
    _grant(monkeypatch, "volunteer")

    assert client.get("/account/volunteer-registration").status_code == 200
    assert client.get("/workspace/analytics").headers["Location"].endswith("/dashboard")


def test_victim_plus_volunteer_gets_both(client, monkeypatch):
    _login(client)
    _mock_user(monkeypatch)
    _grant(monkeypatch, "victim", "volunteer")

    assert client.get("/report/sos").status_code == 200
    assert client.get("/account/volunteer-registration").status_code == 200


def test_sidebar_hides_unassigned_role_links(client, monkeypatch):
    _login(client)
    _mock_user(monkeypatch)
    _grant(monkeypatch, "victim")

    html = client.get("/dashboard").data.decode("utf-8")
    sidebar = html.split("<aside", 1)[1].split("</aside>", 1)[0]

    assert 'href="/report/"' in sidebar
    assert 'href="/workspace/analytics"' not in sidebar
    assert 'href="/account/volunteer-registration"' not in sidebar
    assert 'href="/workspace/donations"' not in sidebar


def test_admin_keeps_every_feature(app):
    with app.app_context():
        keys = RoleModel.get_user_roles(1, "admin")
        assert "researcher" in keys
        assert "volunteer" in keys
