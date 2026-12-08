from django.conf import settings
from django.contrib.auth import authenticate

from rest_framework.generics import CreateAPIView
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import AllowAny
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication

from .authentication import CookieJWTAuthentication

from .serializers import LoginSerializer, RegisterSerializer


class RegisterView(CreateAPIView):
    """Register new users without requiring authentication."""

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class LoginView(APIView):
    """Authenticate users and issue JWTs in HttpOnly cookies."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        """Validate credentials and set the access and refresh cookies."""
        serializer = LoginSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {"detail": "Benutzername und Passwort sind erforderlich."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(request=request, **serializer.validated_data)
        if user is None or not user.is_active:
            return Response(
                {"detail": "Benutzername oder Passwort ist falsch."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        refresh = RefreshToken.for_user(user)
        access = refresh.access_token

        response = Response({"detail": "Login erfolgreich."})
        for name, token in (("access_token", access), ("refresh_token", refresh)):
            response.set_cookie(
                key=name,
                value=str(token),
                max_age=int(token.lifetime.total_seconds()),
                httponly=True,
                secure=not settings.DEBUG,
                samesite="Lax",
            )
        return response


class LogoutView(APIView):
    """Sign out authenticated users by clearing their token cookies."""

    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Revoke a valid refresh token owned by the user and clear both cookies."""
        raw_refresh = request.COOKIES.get("refresh_token")

        if raw_refresh:
            try:
                refresh = RefreshToken(raw_refresh)
            except TokenError:
                # Der Refresh-Token ist bereits ungültig.
                pass
            else:
                user_id = getattr(request.user, api_settings.USER_ID_FIELD)
                if str(refresh[api_settings.USER_ID_CLAIM]) == str(user_id):
                    refresh.blacklist()

        response = Response(
            {
                "detail": (
                    "Log-Out successfully! All Tokens will be deleted. "
                    "Refresh token is now invalid."
                )
            },
            status=status.HTTP_200_OK,
        )
        response.delete_cookie("access_token", path="/", samesite="Lax")
        response.delete_cookie("refresh_token", path="/", samesite="Lax")
        return response


class TokenRefreshView(APIView):
    """Issue a new access token using the refresh token cookie."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        """Validate the refresh token and replace the access token cookie."""
        raw_refresh = request.COOKIES.get("refresh_token")
        if not raw_refresh:
            return Response(
                {"detail": "Refresh token missing"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            refresh = RefreshToken(raw_refresh)
            JWTAuthentication().get_user(refresh)
        except (TokenError, AuthenticationFailed):
            return Response(
                {"detail": "Refresh token invalid"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        access = refresh.access_token

        response = Response(
            {"detail": "Token refreshed"},
            status=status.HTTP_200_OK,
        )
        response.set_cookie(
            key="access_token",
            value=str(access),
            max_age=int(access.lifetime.total_seconds()),
            httponly=True,
            secure=not settings.DEBUG,
            samesite="Lax",
        )
        return response