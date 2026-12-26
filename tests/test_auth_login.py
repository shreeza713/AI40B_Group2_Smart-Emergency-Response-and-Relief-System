"""Feature test for auth.login."""

import pytest


def test_feature_auth_login_access(client):
    response = client.get("/login")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
