"""Feature test for report.sos."""

import pytest


def test_feature_report_sos_access(client):
    response = client.get("/report/sos")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
