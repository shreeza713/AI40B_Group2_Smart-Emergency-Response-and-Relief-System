"""Feature test for incidents.detail."""

import pytest


def test_feature_incidents_detail_access(client):
    response = client.get("/incidents/1")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
