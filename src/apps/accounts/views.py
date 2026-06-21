"""Auth endpoints. allauth runs the Google/GitHub OAuth flow; once the user has
a session, these hand back a simplejwt pair to use as a Bearer token."""

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.generic import TemplateView
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import TokenPairSerializer, UserSerializer


class JWTFromSessionView(APIView):
    """Mint a JWT pair for the logged-in session user.

    POST (not GET) so DRF's SessionAuthentication enforces CSRF — a token is a
    credential and must not be issued on a cross-site safe request. Reachable
    after a social login (see PostLoginView) or an admin login.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Mint a JWT pair for the logged-in session user",
        request=None,
        responses={200: TokenPairSerializer},
        tags=["auth"],
    )
    def post(self, request: Request) -> Response:
        refresh = RefreshToken.for_user(request.user)
        return Response({"access": str(refresh.access_token), "refresh": str(refresh)})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Get the current user",
        responses={200: UserSerializer, 401: OpenApiResponse(description="Unauthenticated")},
        tags=["auth"],
    )
    def get(self, request: Request) -> Response:
        return Response(UserSerializer(request.user).data)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class PostLoginView(TemplateView):
    """Where allauth lands after a social login: a tiny page that POSTs to the
    JWT endpoint (with the CSRF token) and shows the resulting pair."""

    template_name = "accounts/post_login.html"
