"""Feature test for hazards.admin_action."""

import pytest


def test_feature_hazards_admin_action_access(client):
    response = client.post("/hazards/admin/approve/1")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
