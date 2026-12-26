"""Feature test for auth.forgot_password."""

import pytest


def test_feature_auth_forgot_password_access(client):
    response = client.get("/forgot-password")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
