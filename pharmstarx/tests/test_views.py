import pytest


@pytest.mark.django_db
def test_pgx_search_page_renders(client):
    response = client.get("/pgx_search_app/")

    assert response.status_code == 200
    assert response.content