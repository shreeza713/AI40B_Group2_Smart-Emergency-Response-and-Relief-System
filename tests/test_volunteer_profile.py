"""Tests for authenticated volunteer profile registration."""

import re

import pytest

from app import create_app
from app.models import volunteerprofilemodel
from app.models.role import RoleModel
from app.models.user import User
from app.models.volunteerprofilemodel import VolunteerProfileModel


@pytest.fixture()
def app():
    return create_app(testing=True)


@pytest.fixture()
def client(app):
    return app.test_client()


def _login(client, user_id=23, role="user"):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_role"] = role
        session["auth_portal"] = role


def _grant_roles(monkeypatch, *roles):
    """Give the signed-in test account these roles (US 1.5 role access)."""
    monkeypatch.setattr(
        RoleModel,
        "get_user_roles",
        staticmethod(
            lambda user_id=None, account_role="user": list(roles)
        ),
    )


def _mock_user(monkeypatch, user_id=23, role="user"):
    user = {
        "id": user_id,
        "role": role,
        "full_name": "Volunteer Test",
        "email": "volunteer@example.com",
        "is_verified": 1,
    }
    monkeypatch.setattr(
        User,
        "find_by_id",
        staticmethod(lambda requested_id: user if requested_id == user_id else None),
    )


@pytest.mark.parametrize("method", ["get", "post"])
def test_registration_requires_login(client, method):
    response = getattr(client, method)("/account/volunteer-registration")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_registration_rejects_stale_session(client, monkeypatch):
    _login(client)
    monkeypatch.setattr(User, "find_by_id", staticmethod(lambda user_id: None))

    response = client.get("/account/volunteer-registration")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_registration_post_requires_csrf_token(app, client):
    app.config["WTF_CSRF_ENABLED"] = True
    _login(client)

    response = client.post(
        "/account/volunteer-registration",
        data={
            "user_id": "999",
            "skills": ["medical"],
            "availability": "1",
            "location": "Kathmandu",
        },
    )

    assert response.status_code == 400


def test_registration_page_is_linked_and_loads_saved_profile(
    client, monkeypatch
):
    _login(client)
    _mock_user(monkeypatch)
    _grant_roles(monkeypatch, "volunteer")
    requested_users = []
    profile = {
        "registered": True,
        "skills": ["first_aid"],
        "other_skill": "Translation",
        "availability": True,
        "location": "Ward 4, Kathmandu",
        "latitude": 27.7,
        "longitude": 85.3,
    }
    monkeypatch.setattr(
        VolunteerProfileModel,
        "get_for_user",
        staticmethod(lambda user_id: requested_users.append(user_id) or profile),
    )

    response = client.get("/account/volunteer-registration")

    assert response.status_code == 200
    assert b"Volunteer registration" in response.data
    assert b'name="skills"' in response.data
    assert re.search(rb'value="first_aid"\s+checked', response.data)
    assert b'<legend>Current availability</legend>' in response.data
    assert b'name="availability"' in response.data
    assert b"Translation" in response.data
    assert b"Ward 4, Kathmandu" in response.data
    assert b"Share current location" in response.data
    assert b"ask your browser for location permission" in response.data
    assert b'href="/account/volunteer-registration"' in response.data
    assert requested_users == [23]


def test_registration_post_saves_only_for_signed_in_user(client, monkeypatch):
    _login(client)
    _mock_user(monkeypatch)
    _grant_roles(monkeypatch, "volunteer")
    saved = []
    monkeypatch.setattr(
        VolunteerProfileModel,
        "save_for_user",
        staticmethod(lambda **values: saved.append(values)),
    )
    monkeypatch.setattr(
        VolunteerProfileModel,
        "get_for_user",
        staticmethod(
            lambda user_id: {
                "registered": True,
                "skills": ["medical", "first_aid"],
                "other_skill": "Translation",
                "availability": True,
                "location": "Ward 4, Kathmandu",
                "latitude": 27.7,
                "longitude": 85.3,
            }
        ),
    )

    response = client.post(
        "/account/volunteer-registration",
        data={
            "user_id": "999",
            "skills": ["medical", "first_aid"],
            "other_skill": "Translation",
            "availability": "1",
            "location": " Ward 4, Kathmandu ",
            "latitude": "27.7",
            "longitude": "85.3",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Volunteer registration saved." in response.data
    assert saved == [
        {
            "user_id": 23,
            "skills": ["medical", "first_aid"],
            "other_skill": "Translation",
            "availability": "1",
            "location": " Ward 4, Kathmandu ",
            "latitude": "27.7",
            "longitude": "85.3",
        }
    ]


def test_registration_shows_validation_error(client, monkeypatch):
    _login(client)
    _mock_user(monkeypatch)
    _grant_roles(monkeypatch, "volunteer")
    monkeypatch.setattr(
        VolunteerProfileModel,
        "get_for_user",
        staticmethod(
            lambda user_id: {
                "registered": False,
                "skills": [],
                "other_skill": "",
                "availability": False,
                "location": "",
                "latitude": None,
                "longitude": None,
            }
        ),
    )

    response = client.post(
        "/account/volunteer-registration",
        data={
            "skills": ["invalid"],
            "availability": "1",
            "location": "Kathmandu",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Choose skills from the list." in response.data
    assert b'role="alert"' in response.data


def test_admin_cannot_register_as_volunteer(client, monkeypatch):
    _login(client, role="admin")
    _mock_user(monkeypatch, role="admin")

    response = client.get("/account/volunteer-registration")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin/profile")


@pytest.mark.parametrize(
    ("values", "message"),
    [
        (
            {
                "skills": ["medical"],
                "other_skill": "",
                "availability": "1",
                "location": "Kathmandu",
                "latitude": "27.7",
                "longitude": "",
            },
            "Enter both coordinates or leave both blank.",
        ),
        (
            {
                "skills": ["unknown"],
                "other_skill": "",
                "availability": "1",
                "location": "Kathmandu",
                "latitude": "",
                "longitude": "",
            },
            "Choose skills from the list.",
        ),
        (
            {
                "skills": ["medical"],
                "other_skill": "",
                "availability": "sometimes",
                "location": "Kathmandu",
                "latitude": "",
                "longitude": "",
            },
            "Choose whether you are currently available.",
        ),
        (
            {
                "skills": ["medical"],
                "other_skill": "",
                "availability": "1",
                "location": "x" * 256,
                "latitude": "",
                "longitude": "",
            },
            "Location must be 255 characters or fewer.",
        ),
        (
            {
                "skills": ["medical"],
                "other_skill": "",
                "availability": "1",
                "location": "Kathmandu",
                "latitude": "90.1",
                "longitude": "85.3",
            },
            "Latitude must be between -90 and 90 degrees.",
        ),
        (
            {
                "skills": ["medical"],
                "other_skill": "",
                "availability": "1",
                "location": "Kathmandu",
                "latitude": "27.7",
                "longitude": "180.1",
            },
            "Longitude must be between -180 and 180 degrees.",
        ),
    ],
)
def test_model_rejects_invalid_registration_values(values, message):
    with pytest.raises(ValueError, match=message):
        VolunteerProfileModel._clean_profile(**values)


def test_model_normalizes_valid_registration_values():
    profile = VolunteerProfileModel._clean_profile(
        skills=["medical", "medical", "first_aid"],
        other_skill="  Translation  ",
        availability="1",
        location=" Ward 4, Kathmandu ",
        latitude="27.7",
        longitude="85.3",
    )

    assert profile == {
        "skills": ["medical", "first_aid", "other:Translation"],
        "availability": True,
        "location": "Ward 4, Kathmandu",
        "latitude": 27.7,
        "longitude": 85.3,
    }


def test_model_save_scopes_profile_and_skills_to_owner(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.calls = []

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def execute(self, query, params=()):
            self.calls.append((query, params))
            return 1

    class FakeConnection:
        def __init__(self):
            self.cursor_instance = FakeCursor()
            self.committed = False
            self.rolled_back = False
            self.closed = False

        def cursor(self):
            return self.cursor_instance

        def commit(self):
            self.committed = True

        def rollback(self):
            self.rolled_back = True

        def close(self):
            self.closed = True

    connection = FakeConnection()
    monkeypatch.setattr(
        volunteerprofilemodel,
        "get_db_connection",
        lambda: connection,
    )

    VolunteerProfileModel.save_for_user(
        user_id=23,
        skills=["medical", "first_aid"],
        other_skill="Translation",
        availability="1",
        location="Kathmandu",
        latitude="27.7",
        longitude="85.3",
    )

    calls = connection.cursor_instance.calls
    assert "INSERT INTO volunteer_profiles" in calls[0][0]
    assert calls[0][1][0] == 23
    assert calls[1] == (
        "DELETE FROM volunteer_profile_skills WHERE user_id = %s",
        (23,),
    )
    assert [params for query, params in calls[2:]] == [
        (23, "medical"),
        (23, "first_aid"),
        (23, "other:Translation"),
    ]
    assert connection.committed
    assert not connection.rolled_back
    assert connection.closed


def test_model_reads_profile_and_skills_only_for_requested_owner(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.calls = []
            self.result = None

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def execute(self, query, params=()):
            self.calls.append((query, params))
            if "FROM volunteer_profiles" in query:
                self.result = {
                    "availability": 1,
                    "location": "Kathmandu",
                    "latitude": 27.7,
                    "longitude": 85.3,
                }
            else:
                self.result = [{"skill": "medical"}, {"skill": "other:Translation"}]

        def fetchone(self):
            return self.result

        def fetchall(self):
            return self.result

    class FakeConnection:
        def __init__(self):
            self.cursor_instance = FakeCursor()
            self.closed = False

        def cursor(self):
            return self.cursor_instance

        def close(self):
            self.closed = True

    connection = FakeConnection()
    monkeypatch.setattr(
        volunteerprofilemodel,
        "get_db_connection",
        lambda: connection,
    )

    profile = VolunteerProfileModel.get_for_user(41)

    assert profile == {
        "registered": True,
        "skills": ["medical"],
        "other_skill": "Translation",
        "availability": True,
        "location": "Kathmandu",
        "latitude": 27.7,
        "longitude": 85.3,
    }
    assert [params for _, params in connection.cursor_instance.calls] == [
        (41,),
        (41,),
    ]
    assert connection.closed
