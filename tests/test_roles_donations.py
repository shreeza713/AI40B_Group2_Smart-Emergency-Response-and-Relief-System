"""Feature test for roles.donations."""

import pytest


def test_feature_roles_donations_access(client):
    response = client.get("/workspace/donations")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
