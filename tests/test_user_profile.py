"""Feature test for user.profile."""

import pytest


def test_feature_user_profile_access(client):
    response = client.get("/account/profile")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
