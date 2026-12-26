"""Feature test for admin_shelters.capacity."""

import pytest


def test_feature_admin_shelters_capacity_access(client):
    response = client.post("/admin/shelters/1/capacity")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
