import pytest
from django.test import Client


@pytest.mark.django_db
def test_admin_login_renders_unfold_theme(client: Client) -> None:
    response = client.get("/admin/login/")

    assert response.status_code == 200
    html = response.content.decode()
    assert "The PD Project" in html
    assert "unfold" in html
