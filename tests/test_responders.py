"""Tests for recommendations based on registered volunteer profiles."""

import pytest

from app import create_app
from app.controllers.responderscontroller import RespondersController
from app.models.announcementmodel import AnnouncementModel
from app.models.assignmentmodel import AssignmentModel
from app.models.respondermodel import ResponderModel
from app.models.user import User
from app.models.volunteerprofilemodel import VolunteerProfileModel


ADMIN_EMAIL = "dispatcher@example.com"


def _registered_volunteers():
    return [
        {
            "id": 41,
            "name": "Near Medic",
            "location": "Kathmandu",
            "lat": 27.7172,
            "lon": 85.3240,
            "available": True,
            "skills": ["Medical care", "First aid"],
            "skill_codes": ["medical", "first_aid"],
            "equipment": [],
        },
        {
            "id": 42,
            "name": "Medic Without GPS",
            "location": "Lalitpur",
            "lat": None,
            "lon": None,
            "available": True,
            "skills": ["Medical care"],
            "skill_codes": ["medical"],
            "equipment": [],
        },
        {
            "id": 43,
            "name": "Unavailable Medic",
            "location": "Bhaktapur",
            "lat": 27.6710,
            "lon": 85.4298,
            "available": False,
            "skills": ["Medical care"],
            "skill_codes": ["medical"],
            "equipment": [],
        },
        {
            "id": 44,
            "name": "Available Fire Volunteer",
            "location": "Kathmandu",
            "lat": 27.7100,
            "lon": 85.3100,
            "available": True,
            "skills": ["Fire safety"],
            "skill_codes": ["fire_safety"],
            "equipment": [],
        },
    ]


@pytest.fixture()
def app(monkeypatch):
    application = create_app(testing=True)
    application.config["ADMIN_EMAIL"] = ADMIN_EMAIL
    monkeypatch.setattr(
        VolunteerProfileModel,
        "list_for_dispatch",
        staticmethod(_registered_volunteers),
    )
    monkeypatch.setattr(
        AnnouncementModel,
        "get_active",
        classmethod(lambda cls: []),
    )
    monkeypatch.setattr(AssignmentModel, "assignments", [])
    return application


@pytest.fixture()
def client(app):
    return app.test_client()


def _login(client, monkeypatch, role="admin"):
    user = {
        "id": 7,
        "email": ADMIN_EMAIL if role == "admin" else "volunteer@example.com",
        "full_name": "Dispatch Admin" if role == "admin" else "Volunteer",
        "role": role,
        "is_verified": 1,
    }
    monkeypatch.setattr(
        User,
        "find_by_id",
        staticmethod(lambda user_id: user if user_id == 7 else None),
    )
    with client.session_transaction() as session:
        session["user_id"] = 7
        session["user_role"] = role
        session["auth_portal"] = role


def test_dispatch_pages_require_admin(client, monkeypatch):
    response = client.get("/responders/")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin/login")

    _login(client, monkeypatch, role="user")
    response = client.get("/responders/")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")


def test_responder_page_shows_registered_available_volunteers(
    client, monkeypatch
):
    _login(client, monkeypatch)

    response = client.get("/responders/")

    assert response.status_code == 200
    assert b"Near Medic" in response.data
    assert b"Medic Without GPS" in response.data
    assert b"Unavailable Medic" not in response.data
    assert b"Available Fire Volunteer" not in response.data
    assert b"Not collected in volunteer registration" in response.data
    assert b"Not provided" in response.data


def test_recommendations_match_registered_skills_and_rank_known_locations(app):
    with app.app_context():
        incident, recommendations = RespondersController.get_recommendations()

    assert incident["skills"] == ["medical"]
    assert incident["equipment"] == []
    assert [responder["id"] for responder in recommendations] == [41, 42]
    assert recommendations[0]["distance"] == 0
    assert recommendations[1]["distance"] is None


def test_assign_uses_registered_volunteer_and_rejects_unavailable(
    client, monkeypatch
):
    _login(client, monkeypatch)
    assigned = client.post(
        "/responders/assign",
        data={"responder_id": "41"},
        follow_redirects=True,
    )

    assert assigned.status_code == 200
    assert b"Responder assigned successfully!" in assigned.data
    assert AssignmentModel.get_all()[0]["responder_id"] == 41
    assert AssignmentModel.get_all()[0]["responder_name"] == "Near Medic"

    rejected = client.post(
        "/responders/assign",
        data={"responder_id": "43"},
        follow_redirects=True,
    )
    assert b"Responder is unavailable or unsuitable." in rejected.data
    assert len(AssignmentModel.get_all()) == 1


def test_responder_model_reads_registered_profile_rows(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.query = ""

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def execute(self, query):
            self.query = query

        def fetchall(self):
            return [
                {
                    "id": 41,
                    "name": "Near Medic",
                    "location": "Kathmandu",
                    "lat": 27.7172,
                    "lon": 85.3240,
                    "available": 1,
                    "skill": "medical",
                },
                {
                    "id": 41,
                    "name": "Near Medic",
                    "location": "Kathmandu",
                    "lat": 27.7172,
                    "lon": 85.3240,
                    "available": 1,
                    "skill": "other:Translation",
                },
            ]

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
        "app.models.volunteerprofilemodel.get_db_connection",
        lambda: connection,
    )

    volunteers = ResponderModel.get_all()

    assert len(volunteers) == 1
    assert volunteers[0]["id"] == 41
    assert volunteers[0]["skills"] == ["Medical care", "Translation"]
    assert volunteers[0]["skill_codes"] == ["medical"]
    assert "JOIN volunteer_profile_skills" in connection.cursor_instance.query
    assert "u.role = 'user' AND u.is_verified = 1" in connection.cursor_instance.query
    assert connection.closed
