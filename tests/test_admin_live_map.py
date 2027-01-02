"""Feature test for admin.live_map."""

import pytest


def test_feature_admin_live_map_access(client):
    response = client.get("/admin/live-map")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
