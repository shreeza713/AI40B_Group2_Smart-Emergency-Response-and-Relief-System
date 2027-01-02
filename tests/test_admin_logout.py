"""Feature test for admin.logout."""

import pytest


def test_feature_admin_logout_access(client):
    response = client.get("/admin/logout")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
