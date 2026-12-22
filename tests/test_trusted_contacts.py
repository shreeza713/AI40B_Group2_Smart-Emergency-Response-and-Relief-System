"""Tests for authenticated trusted emergency contact API operations."""

import pytest

from app import create_app
from app.models import trustedcontactmodel
from app.models.trustedcontactmodel import TrustedContactModel
from app.models.user import User


@pytest.fixture()
def app():
    return create_app(testing=True)


@pytest.fixture()
def client(app):
    return app.test_client()


def _set_session(client, user_id=23, role="user"):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_role"] = role
        session["auth_portal"] = role


def _mock_user_lookup(monkeypatch, role="user", user_id=23, email="user@example.com"):
    user = {
        "id": user_id,
        "role": role,
        "is_verified": 1,
        "full_name": "Test User",
        "email": email,
    }
    monkeypatch.setattr(
        User,
        "find_by_id",
        staticmethod(lambda requested_id: user if requested_id == user_id else None),
    )


def test_api_rejects_unauthenticated_and_admin_users(client, app, monkeypatch):
    response = client.get("/api/trusted-contacts")
    assert response.status_code == 401
    assert response.json == {"error": "Authentication required."}

    admin_email = app.config["ADMIN_EMAIL"]
    _mock_user_lookup(monkeypatch, role="admin", email=admin_email)
    _set_session(client, role="admin")

    response = client.get("/api/trusted-contacts")
    assert response.status_code == 403
    assert response.json == {"error": "Regular user access required."}


def test_list_contacts_is_scoped_to_verified_session_user(client, monkeypatch):
    _mock_user_lookup(monkeypatch)
    _set_session(client)
    requested_user_ids = []
    contacts = [{"id": 8, "name": "Sam", "phone": "123", "relationship": "Friend"}]

    monkeypatch.setattr(
        TrustedContactModel,
        "list_for_user",
        staticmethod(lambda user_id: requested_user_ids.append(user_id) or contacts),
    )

    response = client.get("/api/trusted-contacts")

    assert response.status_code == 200
    assert response.json == {"contacts": contacts}
    assert requested_user_ids == [23]


def test_create_contact_validates_json_and_returns_created_contact(client, monkeypatch):
    _mock_user_lookup(monkeypatch)
    _set_session(client)
    created = []

    def create_contact(user_id, name, phone, relationship):
        created.append((user_id, name, phone, relationship))
        return 31

    monkeypatch.setattr(
        TrustedContactModel, "create", staticmethod(create_contact)
    )

    response = client.post(
        "/api/trusted-contacts",
        data="{}",
        content_type="text/plain",
    )
    assert response.status_code == 415

    response = client.post(
        "/api/trusted-contacts",
        json={
            "name": "  Sam  ",
            "phone": "  +1 555 0100 ",
            "relationship": " Friend ",
        },
    )

    assert response.status_code == 201
    assert response.json == {
        "contact": {
            "id": 31,
            "name": "Sam",
            "phone": "+1 555 0100",
            "relationship": "Friend",
        }
    }
    assert created == [(23, "  Sam  ", "  +1 555 0100 ", " Friend ")]


def test_create_rejects_non_text_contact_fields_without_database_access(
    client, monkeypatch
):
    _mock_user_lookup(monkeypatch)
    _set_session(client)

    response = client.post(
        "/api/trusted-contacts",
        json={"name": 42, "phone": "123", "relationship": "Friend"},
    )

    assert response.status_code == 400
    assert response.json == {"error": "Name, phone, and relationship must be text."}


def test_update_and_delete_are_scoped_to_session_user(client, monkeypatch):
    _mock_user_lookup(monkeypatch)
    _set_session(client)
    updates = []
    deletes = []

    def update_contact(contact_id, user_id, name, phone, relationship):
        updates.append((contact_id, user_id, name, phone, relationship))
        return False

    def delete_contact(contact_id, user_id):
        deletes.append((contact_id, user_id))
        return True

    monkeypatch.setattr(
        TrustedContactModel, "update", staticmethod(update_contact)
    )
    monkeypatch.setattr(
        TrustedContactModel, "delete", staticmethod(delete_contact)
    )

    response = client.put(
        "/api/trusted-contacts/77",
        json={"name": "Sam", "phone": "123", "relationship": "Friend"},
    )
    assert response.status_code == 404
    assert response.json == {"error": "Trusted contact not found."}
    assert updates == [(77, 23, "Sam", "123", "Friend")]

    response = client.delete("/api/trusted-contacts/77")
    assert response.status_code == 200
    assert response.json == {"deleted": True}
    assert deletes == [(77, 23)]


def test_model_update_checks_owner_when_contact_values_are_unchanged(monkeypatch):
    class FakeCursor:
        rowcount = 0

        def __init__(self):
            self.calls = []

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def execute(self, query, params=()):
            self.calls.append((query, params))
            return self.rowcount

        def fetchone(self):
            return {"id": 77}

    class FakeConnection:
        def __init__(self):
            self.cursor_instance = FakeCursor()
            self.committed = False

        def cursor(self):
            return self.cursor_instance

        def commit(self):
            self.committed = True

        def rollback(self):
            raise AssertionError("Unexpected database rollback")

        def close(self):
            pass

    connection = FakeConnection()
    monkeypatch.setattr(
        trustedcontactmodel,
        "get_db_connection",
        lambda: connection,
    )

    updated = TrustedContactModel.update(
        77,
        23,
        "Sam",
        "123",
        "Friend",
    )

    assert updated is True
    assert "WHERE id = %s AND user_id = %s" in connection.cursor_instance.calls[0][0]
    assert connection.cursor_instance.calls[0][1][-2:] == (77, 23)
    assert "WHERE id = %s AND user_id = %s" in connection.cursor_instance.calls[1][0]
    assert connection.cursor_instance.calls[1][1] == (77, 23)
    assert connection.committed
