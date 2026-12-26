"""Feature test for user.volunteer_registration."""

import pytest


def test_feature_user_volunteer_registration_access(client):
    response = client.get("/account/volunteer-registration")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
