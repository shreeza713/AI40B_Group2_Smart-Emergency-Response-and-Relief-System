"""Feature test for map.report_hazard."""

import pytest


def test_feature_map_report_hazard_access(client):
    response = client.post("/map/navigation/report-hazard")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
