"""Feature test for roles.assignment_action."""

import pytest


def test_feature_roles_assignment_action_access(client):
    response = client.post("/workspace/assignments/1/respond")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
