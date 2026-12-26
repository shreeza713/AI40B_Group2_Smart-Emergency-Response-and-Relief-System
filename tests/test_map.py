"""Tests for the map, facilities and safe routes feature (User Story 3.2 / 3.3)."""

import pytest


def test_map_page_requires_login(client):
    response = client.get("/map")
    assert response.status_code in (301, 302, 303, 307, 308)
    assert "login" in (response.headers.get("Location") or "").lower()
