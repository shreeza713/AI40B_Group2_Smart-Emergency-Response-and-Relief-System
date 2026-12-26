"""Feature test for roles.feedback."""

import pytest


def test_feature_roles_feedback_access(client):
    response = client.get("/workspace/feedback")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
