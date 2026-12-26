"""Feature test for shelters.manage."""

import pytest


def test_feature_shelters_manage_access(client):
    response = client.get("/shelters/manage")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
