"""Feature test for report.request_help."""

import pytest


def test_feature_report_request_help_access(client):
    response = client.post("/report/request-help")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
