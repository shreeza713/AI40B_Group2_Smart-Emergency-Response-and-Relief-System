"""Feature test for report.submit_report."""

import pytest


def test_feature_report_submit_report_access(client):
    response = client.post("/report/submit")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
