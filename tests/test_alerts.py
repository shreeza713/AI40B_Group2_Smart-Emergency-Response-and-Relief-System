"""Tests for disaster alerts and safety check-ins (User Story 4.1 / 4.2 / 4.3)."""

import pytest


def test_alerts_page_requires_login(client):
    response = client.get("/alerts")
    assert response.status_code in (301, 302, 303, 307, 308)
    assert "login" in (response.headers.get("Location") or "").lower()


def test_alerts_notifications_requires_login(client):
    response = client.get("/alerts/notifications")
    assert response.status_code in (301, 302, 303, 307, 308)
    assert "login" in (response.headers.get("Location") or "").lower()


def test_alerts_history_requires_login(client):
    response = client.get("/alerts/history")
    assert response.status_code in (301, 302, 303, 307, 308)
    assert "login" in (response.headers.get("Location") or "").lower()
