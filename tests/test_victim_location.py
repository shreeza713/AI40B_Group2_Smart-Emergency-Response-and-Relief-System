"""Tests for admin victim location monitoring (User Story 3.1)."""

import pytest


def test_victim_locations_requires_login(client):
    response = client.get("/admin/victim-locations")
    assert response.status_code in (301, 302, 303, 307, 308, 403, 404)
    location = (response.headers.get("Location") or "").lower()
    if response.status_code in (301, 302, 303, 307, 308):
        assert "login" in location
