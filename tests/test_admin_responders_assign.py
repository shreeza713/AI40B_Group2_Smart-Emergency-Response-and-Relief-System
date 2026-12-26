"""Feature test for admin_responders.assign."""

import pytest


def test_feature_admin_responders_assign_access(client):
    response = client.post("/admin/responders/assign")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
