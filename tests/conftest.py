"""Shared fixtures. API tests hit adrf's async views, which do DB work in worker
threads, so they run with django_db(transaction=True)."""

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def make_user(db):
    def _make(username: str, **kwargs):
        return User.objects.create_user(username=username, password="pw-12345", **kwargs)

    return _make


@pytest.fixture
def user(make_user):
    return make_user("alice")


@pytest.fixture
def other_user(make_user):
    return make_user("bob")


def authenticate(client: APIClient, user) -> APIClient:
    access = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    return client


@pytest.fixture
def auth_client(api_client, user):
    return authenticate(api_client, user)
