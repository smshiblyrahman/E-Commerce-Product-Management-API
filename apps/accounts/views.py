# apps/accounts/views.py

import logging

from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView as BaseTokenRefreshView
from drf_spectacular.utils import extend_schema, extend_schema_view

from .permissions import IsAdmin, IsOwnerOrAdmin
from .serializers import (
    ChangePasswordSerializer,
    CustomTokenObtainPairSerializer,
    UserAdminSerializer,
    UserProfileSerializer,
    UserRegistrationSerializer,
)

User = get_user_model()
logger = logging.getLogger(__name__)


# ============================================================
# Authentication Views
# ============================================================

@extend_schema(tags=["Authentication"])
class RegisterView(generics.CreateAPIView):
    """Register a new user account."""
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Generate tokens for immediate login after registration
        refresh = RefreshToken.for_user(user)

        logger.info(f"New user registered: {user.email}")

        return Response(
            {
                "message": "Registration successful.",
                "user": UserProfileSerializer(user).data,
                "tokens": {
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                },
            },
            status=status.HTTP_201_CREATED,
        )


@extend_schema(tags=["Authentication"])
class LoginView(TokenObtainPairView):
    """Obtain JWT token pair (access + refresh) using email/password."""
    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [permissions.AllowAny]


@extend_schema(tags=["Authentication"])
class TokenRefreshView(BaseTokenRefreshView):
    """Refresh an access token using a refresh token."""
    permission_classes = [permissions.AllowAny]


@extend_schema(tags=["Authentication"])
class LogoutView(APIView):
    """Blacklist the refresh token to log out."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get("refresh")
            if not refresh_token:
                return Response(
                    {"error": {"code": "BAD_REQUEST", "message": "Refresh token is required."}},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            token = RefreshToken(refresh_token)
            token.blacklist()
            logger.info(f"User logged out: {request.user.email}")
            return Response(
                {"message": "Logout successful."},
                status=status.HTTP_200_OK,
            )
        except Exception:
            return Response(
                {"error": {"code": "BAD_REQUEST", "message": "Invalid or expired token."}},
                status=status.HTTP_400_BAD_REQUEST,
            )


# ============================================================
# Profile Views
# ============================================================

@extend_schema(tags=["User Profile"])
class ProfileView(generics.RetrieveUpdateAPIView):
    """Get or update the authenticated user's profile."""
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


@extend_schema(tags=["User Profile"])
class ChangePasswordView(APIView):
    """Change the authenticated user's password."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)

        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save()

        logger.info(f"Password changed for user: {request.user.email}")

        return Response(
            {"message": "Password changed successfully."},
            status=status.HTTP_200_OK,
        )


# ============================================================
# Admin Views
# ============================================================

@extend_schema(tags=["Admin - Users"])
@extend_schema_view(
    list=extend_schema(summary="List all users (Admin only)"),
    retrieve=extend_schema(summary="Retrieve a user (Admin only)"),
    update=extend_schema(summary="Update a user (Admin only)"),
    partial_update=extend_schema(summary="Partially update a user (Admin only)"),
    destroy=extend_schema(summary="Delete a user (Admin only)"),
)
class AdminUserViewSet(generics.ListAPIView):
    """Admin endpoint to manage all users."""
    serializer_class = UserAdminSerializer
    permission_classes = [IsAdmin]
    queryset = User.objects.all()
    filterset_fields = ["role", "is_active"]
    search_fields = ["email", "first_name", "last_name"]
    ordering_fields = ["email", "created_at", "role"]


@extend_schema(tags=["Admin - Users"])
class AdminUserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Admin endpoint: retrieve, update, or delete a specific user."""
    serializer_class = UserAdminSerializer
    permission_classes = [IsAdmin]
    queryset = User.objects.all()
    lookup_field = "id"
