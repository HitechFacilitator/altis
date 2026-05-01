"""
travelpro/users/urls.py
"""
from django.urls import path
from travelpro.users.views.user_management_views import (
    UserListView,
    UserDetailView,
    UserCreateView,
    UserUpdateView,
    UserToggleActiveView,
    UserResetPasswordView,
)

from travelpro.users.views.home_views import HomeView
from travelpro.users.views.login_view import LoginView
from travelpro.users.views.logout_view import LogoutView
from travelpro.users.views.register_view import RegisterView
from travelpro.users.views.verify_email_view import VerifyEmailView, ResendOtpView
from travelpro.users.views.password_reset_view import (
    PasswordResetView,
    PasswordResetConfirmView,
)
from travelpro.users.views.dashboard_view import DashboardView

app_name = "users"

urlpatterns = [
    # ── Page d'accueil ──────────────────────────────────────────
    path("", HomeView.as_view(), name="home"),

    # ── Tableau de bord ─────────────────────────────────────────
    path("dashboard/", DashboardView.as_view(), name="dashboard"),

    # ── Authentification ────────────────────────────────────────
    path("connexion/",          LoginView.as_view(),               name="login"),
    path("deconnexion/",        LogoutView.as_view(),              name="logout"),
    path("inscription/",        RegisterView.as_view(),            name="register"),

    # ── Vérification email OTP ──────────────────────────────────
    path("verifier-email/",     VerifyEmailView.as_view(),         name="verify_email"),
    path("renvoyer-otp/",       ResendOtpView.as_view(),           name="resend_otp"),

    # ── Réinitialisation mot de passe ───────────────────────────
    path("mot-de-passe-oublie/",         PasswordResetView.as_view(),        name="password_reset"),
    path("reinitialiser-mot-de-passe/",  PasswordResetConfirmView.as_view(), name="password_reset_confirm"),


    # ── Administration Utilisateurs ─────────────────────────
    path(
        "administration/utilisateurs/",
        UserListView.as_view(),
        name="user_list",
    ),
    path(
        "administration/utilisateurs/creer/",
        UserCreateView.as_view(),
        name="user_create",
    ),
    path(
        "administration/utilisateurs/<uuid:pk>/detail/",
        UserDetailView.as_view(),
        name="user_detail",
    ),
    path(
        "administration/utilisateurs/<uuid:pk>/modifier/",
        UserUpdateView.as_view(),
        name="user_update",
    ),
    path(
        "administration/utilisateurs/<uuid:pk>/toggle/",
        UserToggleActiveView.as_view(),
        name="user_toggle",
    ),
    path(
        "administration/utilisateurs/<uuid:pk>/reset-password/",
        UserResetPasswordView.as_view(),
        name="user_reset_password",
    ),
]