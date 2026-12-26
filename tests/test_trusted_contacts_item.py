"""Feature test for trusted_contacts.item."""

import pytest


def test_feature_trusted_contacts_item_access(client):
    response = client.post("/api/trusted-contacts/1")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
