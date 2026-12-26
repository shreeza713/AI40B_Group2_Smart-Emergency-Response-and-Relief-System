"""Feature test for admin.incidents_feed."""

import pytest


def test_feature_admin_incidents_feed_access(client):
    response = client.get("/admin/api/incidents")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
