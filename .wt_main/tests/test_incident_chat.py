from app.models.incidentmessagemodel import IncidentMessageModel


def test_incident_detail_shows_chat_for_assigned_unit(client):
    response = client.get("/incidents/014")

    assert response.status_code == 200
    assert b"Chat with Assigned Responder" in response.data
    assert b"Rescue team R-02" in response.data


def test_chat_message_is_saved_to_selected_unit(client, app):
    response = client.post(
        "/incidents/014",
        data={"unit": "Rescue team R-02", "message": "Confirm the west entrance is clear."},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Confirm the west entrance is clear." in response.data
    with app.app_context():
        messages = IncidentMessageModel.get_for_unit("014", "Rescue team R-02")
        assert messages[0]["sender"] == "Field Coordinator"
        assert IncidentMessageModel.get_for_unit("014", "Fire unit F-04") == []


def test_incident_queue_displays_and_posts_inline_chat(client):
    page = client.get("/incidents/")
    assert page.status_code == 200
    assert b"Chat with assigned responder" in page.data

    response = client.post(
        "/incidents/014",
        data={
            "unit": "Fire unit F-04",
            "message": "Please confirm structural stability.",
            "return_to": "queue",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Please confirm structural stability." in response.data
    assert b'id="chat-014"' in response.data


def test_chat_rejects_unassigned_unit(client, app):
    response = client.post(
        "/incidents/014",
        data={"unit": "Unknown unit", "message": "Status update"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Choose an assigned responder to message." in response.data
    with app.app_context():
        assert IncidentMessageModel.get_for_unit("014", "Unknown unit") == []
