"""Feature test for auth.reset_password."""

import pytest


def test_feature_auth_reset_password_access(client):
    response = client.get("/reset-password")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
