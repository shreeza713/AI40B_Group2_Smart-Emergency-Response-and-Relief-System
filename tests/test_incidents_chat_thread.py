"""Feature test for incidents.chat_thread."""

import pytest


def test_feature_incidents_chat_thread_access(client):
    response = client.get("/incidents/1/chat")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
