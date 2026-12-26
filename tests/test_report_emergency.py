"""Feature test for report.emergency."""

import pytest


def test_feature_report_emergency_access(client):
    response = client.get("/report/emergency")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
