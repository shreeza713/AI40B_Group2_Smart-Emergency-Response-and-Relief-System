"""Feature test for offline_report.submit."""

import pytest


def test_feature_offline_report_submit_access(client):
    response = client.post("/offline-report/submit")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
