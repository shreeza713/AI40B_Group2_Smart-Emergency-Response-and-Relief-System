def test_guides_page_is_available(client):
    response = client.get("/guides/")

    assert response.status_code == 200
    assert b"Emergency Action Guides" in response.data
    assert b"Earthquake" in response.data
