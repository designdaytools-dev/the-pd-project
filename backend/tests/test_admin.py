import pytest
from django.contrib.auth import get_user_model
from django.test import Client


@pytest.mark.django_db
def test_admin_login_renders_unfold_theme(client: Client) -> None:
    response = client.get("/admin/login/")

    assert response.status_code == 200
    html = response.content.decode()
    assert "The PD Project" in html
    assert "unfold" in html


@pytest.mark.django_db
def test_school_add_admin_view_renders_flag_checkboxes(client: Client) -> None:
    user_model = get_user_model()
    admin_user = user_model.objects.create_superuser(
        username="testadmin",
        email="testadmin@example.com",
        password=None,
    )
    client.force_login(admin_user)

    response = client.get("/admin/schools/school/add/")

    assert response.status_code == 200
    html = response.content.decode()
    assert "flag_insights" in html
    assert "flag_ai_enabled" in html
    assert "allowed_email_domains_text" in html
