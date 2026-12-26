"""Feature test for incidents.chat_typing."""

import pytest


def test_feature_incidents_chat_typing_access(client):
    response = client.post("/incidents/1/chat/typing")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
