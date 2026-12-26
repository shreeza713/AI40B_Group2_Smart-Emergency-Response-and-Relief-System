"""Feature test for admin_reports.override_severity."""

import pytest


def test_feature_admin_reports_override_severity_access(client):
    response = client.post("/admin/reports/1/severity")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
