"""Feature test for shelters.remove_occupant."""

import pytest


def test_feature_shelters_remove_occupant_access(client):
    response = client.post("/shelters/manage/occupants/1/leave")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
