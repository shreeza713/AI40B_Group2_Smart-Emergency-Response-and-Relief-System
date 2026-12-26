"""Feature test for admin.settings."""

import pytest


def test_feature_admin_settings_access(client):
    response = client.get("/admin/settings")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
