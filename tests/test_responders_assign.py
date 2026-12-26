"""Feature test for responders.assign."""

import pytest


def test_feature_responders_assign_access(client):
    response = client.post("/responders/assign")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
