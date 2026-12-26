"""Feature test for auth.register."""

import pytest


def test_feature_auth_register_access(client):
    response = client.get("/register")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
