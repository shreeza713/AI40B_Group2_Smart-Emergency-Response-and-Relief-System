"""Tests for offline maps and cached facilities (User Story 3.4)."""

import pytest


def test_offline_map_page_requires_login(client):
    response = client.get("/map/offline")
    assert response.status_code in (301, 302, 303, 307, 308)
    assert "login" in (response.headers.get("Location") or "").lower()


def test_offline_map_regions_requires_login(client):
    response = client.get("/map/offline/api/regions")
    assert response.status_code in (401, 301, 302, 303, 307, 308)
