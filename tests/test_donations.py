"""Tests for cash and in-kind donations (User Story 7.2)."""

import pytest


def test_donations_page_requires_login(client):
    response = client.get("/workspace/donations")
    assert response.status_code in (301, 302, 303, 307, 308)
    assert "login" in (response.headers.get("Location") or "").lower()
