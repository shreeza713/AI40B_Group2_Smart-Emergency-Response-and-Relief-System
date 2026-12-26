"""Tests for admin response-time metrics (User Story 9.2)."""

import pytest


def test_metrics_dashboard_requires_login(client):
    response = client.get("/admin/metrics")
    assert response.status_code in (301, 302, 303, 307, 308, 403, 404)
    location = (response.headers.get("Location") or "").lower()
    if response.status_code in (301, 302, 303, 307, 308):
        assert "login" in location
