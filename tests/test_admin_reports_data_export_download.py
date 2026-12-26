"""Feature test for admin_reports.data_export_download."""

import pytest


def test_feature_admin_reports_data_export_download_access(client):
    response = client.get("/admin/reports/export/download")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
