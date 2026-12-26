"""Tests for the security and data privacy feature (User Story 1.2)."""

import pytest


def test_security_page_requires_login(client):
    response = client.get("/security")
    assert response.status_code in (301, 302, 303, 307, 308)
    assert "login" in (response.headers.get("Location") or "").lower()
