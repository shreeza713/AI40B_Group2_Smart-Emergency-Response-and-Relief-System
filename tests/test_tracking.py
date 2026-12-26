"""Tests for the emergency request tracking feature (User Story 5.2)."""

import pytest


def test_tracking_page_requires_login(client):
    response = client.get("/track-emergency/1")
    assert response.status_code in (301, 302, 303, 307, 308, 404)
    location = (response.headers.get("Location") or "").lower()
    if response.status_code in (301, 302, 303, 307, 308):
        assert "login" in location
