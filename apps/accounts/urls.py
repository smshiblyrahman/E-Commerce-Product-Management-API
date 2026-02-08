# apps/accounts/urls.py

from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    # Authentication
    path("register/", views.RegisterView.as_view(), name="register"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("token/refresh/", views.TokenRefreshView.as_view(), name="token-refresh"),
    path("logout/", views.LogoutView.as_view(), name="logout"),

    # Profile
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("change-password/", views.ChangePasswordView.as_view(), name="change-password"),

    # Admin user management
    path("users/", views.AdminUserViewSet.as_view(), name="user-list"),
    path("users/<uuid:id>/", views.AdminUserDetailView.as_view(), name="user-detail"),
]
