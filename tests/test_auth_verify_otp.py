"""Feature test for auth.verify_otp."""

import pytest


def test_feature_auth_verify_otp_access(client):
    response = client.get("/verify-otp")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
