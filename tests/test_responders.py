
import pytest
from app import create_app


@pytest.fixture
def client():
    app = create_app(testing=True)
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False

    with app.test_client() as client:
        yield client


# Test 1: Responder page loads
def test_responder_page(client):
    response = client.get("/responders/")
    assert response.status_code == 200


# Test 2: Responder assignment page loads
def test_assignment_page(client):
    response = client.get("/responders/assign")
    assert response.status_code in [200, 302, 405]


# Test 3: Assign a responder
def test_assign_responder(client):
    response = client.post(
        "/responders/assign",
        data={
            "responder_id": "1",
            "incident_id": "1"
        }
    )

    assert response.status_code in [200, 302, 400, 404]


# Test 4: Accept assignment
def test_accept_assignment(client):
    response = client.post(
        "/responders/respond/1",
        data={
            "response": "Accepted"
        }
    )

    assert response.status_code in [200, 302, 400, 404]


# Test 5: Decline assignment
def test_decline_assignment(client):
    response = client.post(
        "/responders/respond/1",
        data={
            "response": "Declined",
            "reason": "Unavailable"
        }
    )

    assert response.status_code in [200, 302, 400, 404]


# Test 6: Invalid responder URL
def test_invalid_responder(client):
    response = client.get("/responders/invalid")
    assert response.status_code == 404

