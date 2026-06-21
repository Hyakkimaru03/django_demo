from django.urls import path
from rest_framework_simplejwt.views import (
    TokenBlacklistView,
    TokenRefreshView,
    TokenVerifyView,
)

from .views import JWTFromSessionView, MeView, PostLoginView

app_name = "accounts"

urlpatterns = [
    path("post-login/", PostLoginView.as_view(), name="post-login"),
    path("jwt/", JWTFromSessionView.as_view(), name="jwt-from-session"),
    path("me/", MeView.as_view(), name="me"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("token/verify/", TokenVerifyView.as_view(), name="token-verify"),
    # logout / revoke: POST a refresh token to blacklist it
    path("token/blacklist/", TokenBlacklistView.as_view(), name="token-blacklist"),
]
