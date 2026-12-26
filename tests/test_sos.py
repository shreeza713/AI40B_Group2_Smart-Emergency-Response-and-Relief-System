"""Tests for the SOS alert feature (User Story 1.1)."""

import pytest


def test_sos_page_requires_login(client):
    response = client.get("/report/sos")
    assert response.status_code in (301, 302, 303, 307, 308)
    assert "login" in (response.headers.get("Location") or "").lower()


def test_sos_sent_page_requires_login(client):
    response = client.get("/report/sos/sent/ref123")
    assert response.status_code in (301, 302, 303, 307, 308, 404)
