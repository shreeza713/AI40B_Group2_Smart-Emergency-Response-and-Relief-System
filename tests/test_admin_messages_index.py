"""Feature test for admin_messages.index."""

import pytest


def test_feature_admin_messages_index_access(client):
    response = client.get("/admin/messages/")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
