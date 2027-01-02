"""Tests for disaster risk scores and response trends (User Story 8.5 / 9.2)."""

import pytest


def test_risk_scores_page_requires_login(client):
    response = client.get("/workspace/risk-scores")
    assert response.status_code in (301, 302, 303, 307, 308)
    assert "login" in (response.headers.get("Location") or "").lower()
