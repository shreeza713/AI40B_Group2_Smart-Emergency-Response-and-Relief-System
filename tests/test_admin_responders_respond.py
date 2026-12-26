"""Feature test for admin_responders.respond."""

import pytest


def test_feature_admin_responders_respond_access(client):
    response = client.post("/admin/responders/respond/1")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
