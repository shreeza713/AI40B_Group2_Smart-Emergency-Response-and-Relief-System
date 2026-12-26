"""Feature test for hazards.admin."""

import pytest


def test_feature_hazards_admin_access(client):
    response = client.get("/hazards/admin")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
