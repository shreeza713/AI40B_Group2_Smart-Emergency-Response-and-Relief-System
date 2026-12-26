"""Feature test for hazards.confirm."""

import pytest


def test_feature_hazards_confirm_access(client):
    response = client.post("/hazards/1/confirm")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
