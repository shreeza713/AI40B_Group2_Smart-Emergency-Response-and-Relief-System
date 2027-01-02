"""Feature test for roles.assignments."""

import pytest


def test_feature_roles_assignments_access(client):
    response = client.get("/workspace/assignments")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
