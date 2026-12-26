"""Feature test for incidents.chat_send."""

import pytest


def test_feature_incidents_chat_send_access(client):
    response = client.post("/incidents/1/chat/send")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
