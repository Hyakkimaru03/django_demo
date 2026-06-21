import pytest
from rest_framework_simplejwt.tokens import RefreshToken

pytestmark = pytest.mark.django_db(transaction=True)


def test_me_requires_authentication(api_client):
    response = api_client.get("/api/v1/auth/me/")
    assert response.status_code == 401


def test_me_returns_current_user(auth_client, user):
    response = auth_client.get("/api/v1/auth/me/")
    assert response.status_code == 200
    assert response.data["username"] == user.username
    assert response.data["id"] == user.id


def test_jwt_from_session_requires_authentication(api_client):
    response = api_client.post("/api/v1/auth/jwt/")
    assert response.status_code == 401


def test_jwt_issued_for_logged_in_session(api_client, user):
    # as if just after a social login
    api_client.force_login(user)
    response = api_client.post("/api/v1/auth/jwt/")
    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" in response.data


def test_token_can_be_refreshed(api_client, user):
    refresh = RefreshToken.for_user(user)
    response = api_client.post(
        "/api/v1/auth/token/refresh/", {"refresh": str(refresh)}, format="json"
    )
    assert response.status_code == 200
    assert "access" in response.data


def test_blacklisted_refresh_token_is_rejected(api_client, user):
    refresh = RefreshToken.for_user(user)

    blacklisted = api_client.post(
        "/api/v1/auth/token/blacklist/", {"refresh": str(refresh)}, format="json"
    )
    assert blacklisted.status_code == 200

    reused = api_client.post(
        "/api/v1/auth/token/refresh/", {"refresh": str(refresh)}, format="json"
    )
    assert reused.status_code == 401
