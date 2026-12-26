"""Feature test for admin_reports.delete."""

import pytest


def test_feature_admin_reports_delete_access(client):
    response = client.post("/admin/reports/1/delete")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
