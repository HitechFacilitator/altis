"""
travelpro/users/views/login_view.py
"""
import logging

from django.contrib import messages
from django.contrib.auth import authenticate
from django.contrib.auth import login
from django.shortcuts import redirect
from django.shortcuts import render
from django.views import View

logger = logging.getLogger(__name__)


class LoginView(View):
    """
    Vue de connexion par email + mot de passe.
    Après succès, redirige vers la home page.
    """

    template_name = "home/auth/login.html"

    def get(self, request):
        if request.user.is_authenticated:
            return redirect("users:home")
        return render(request, self.template_name)

    def post(self, request):
        email    = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        remember = request.POST.get("remember_me")

        if not email or not password:
            return render(request, self.template_name, {
                "error": "Veuillez renseigner votre email et votre mot de passe.",
            })

        user = authenticate(request, username=email, password=password)

        if user is None:
            logger.warning("Tentative de connexion échouée pour : %s", email)
            return render(request, self.template_name, {
                "error": "Email ou mot de passe incorrect.",
            })

        if not user.is_active:
            return render(request, self.template_name, {
                "error": "Ce compte a été désactivé. Contactez l'administrateur.",
            })

        login(request, user)

        if not remember:
            # Session expire à la fermeture du navigateur
            request.session.set_expiry(0)
        else:
            request.session.set_expiry(60 * 60 * 24 * 30)  # 30 jours

        logger.info("Connexion réussie : %s (%s)", user.email, user.get_role_display())
        messages.success(request, f"Bienvenue, {user.get_full_name()} !")
        return redirect("users:home")