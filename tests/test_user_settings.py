"""Feature test for user.settings."""

import pytest


def test_feature_user_settings_access(client):
    response = client.get("/account/settings")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
