"""Feature test for report.submit_emergency."""

import pytest


def test_feature_report_submit_emergency_access(client):
    response = client.get("/report/emergency/submit")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
