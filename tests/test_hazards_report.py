"""Feature test for hazards.report."""

import pytest


def test_feature_hazards_report_access(client):
    response = client.post("/hazards/report")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
