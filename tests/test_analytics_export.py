"""Tests for anonymized incident export (User Story 9.3)."""

import pytest


def test_analytics_export_requires_login(client):
    response = client.get("/workspace/analytics/export.csv")
    assert response.status_code in (301, 302, 303, 307, 308)
    assert "login" in (response.headers.get("Location") or "").lower()
