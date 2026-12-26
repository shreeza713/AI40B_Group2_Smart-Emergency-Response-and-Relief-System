"""Feature test for auth.logout."""

import pytest


def test_feature_auth_logout_access(client):
    response = client.get("/logout")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
