"""
travelpro/users/views/verify_email_view.py
"""
import logging

from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect
from django.shortcuts import render
from django.views import View

from travelpro.users.models import User
from travelpro.users.views.register_view import (
    _generate_and_store_otp,
    _send_otp_email,
    _send_welcome_email,
)

logger = logging.getLogger(__name__)


class VerifyEmailView(View):
    """
    Vérification OTP après inscription.
    Si correct : active le compte + envoie email de bienvenue
    + connecte l'utilisateur + redirige vers home.
    """

    template_name = "home/auth/verify_email.html"

    def get(self, request):
        email = request.session.get("pending_email", "")
        if not email:
            return redirect("users:register")
        return render(request, self.template_name, {"email": email})

    def post(self, request):
        email    = request.POST.get("email", "").strip().lower()
        otp_code = request.POST.get("otp_code", "").strip()

        stored       = request.session.get("otp_code")
        stored_email = request.session.get("pending_email", "")

        if not otp_code or len(otp_code) != 6:
            return render(request, self.template_name, {
                "email": email,
                "error": "Veuillez entrer le code complet à 6 chiffres.",
            })

        if email != stored_email:
            return render(request, self.template_name, {
                "email": email,
                "error": "Session invalide. Veuillez recommencer l'inscription.",
            })

        if otp_code != stored:
            logger.warning("OTP incorrect pour %s", email)
            return render(request, self.template_name, {
                "email": email,
                "error": "Code incorrect. Vérifiez votre email ou demandez un nouveau code.",
            })

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return render(request, self.template_name, {
                "email": email,
                "error": "Compte introuvable. Veuillez vous réinscrire.",
            })

        user.is_active = True
        user.save(update_fields=["is_active"])

        # Email de bienvenue (non bloquant)
        try:
            _send_welcome_email(user)
        except Exception as e:
            logger.warning("Échec envoi email bienvenue pour %s : %s", email, e)

        # Nettoyage session
        request.session.pop("otp_code", None)
        request.session.pop("pending_email", None)

        # Connexion avec backend explicite pour éviter les conflits multi-backend
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, f"Bienvenue {user.get_full_name()} ! Votre compte est activé.")
        logger.info("Compte vérifié et activé : %s", email)
        return redirect("users:home")


class ResendOtpView(View):
    """Renvoie un nouveau code OTP depuis la page de vérification."""

    def post(self, request):
        email = request.POST.get("email", "").strip().lower()

        if not email:
            messages.error(request, "Email introuvable. Veuillez recommencer.")
            return redirect("users:register")

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            messages.error(request, "Compte introuvable. Veuillez vous réinscrire.")
            return redirect("users:register")

        otp_code = _generate_and_store_otp(request, email)
        request.session["pending_email"] = email

        success = _send_otp_email(user, otp_code)
        if success:
            messages.success(request, "Un nouveau code a été envoyé à votre adresse email.")
        else:
            logger.error("Échec renvoi OTP à %s", email)
            messages.error(request, "Problème d'envoi. Vérifiez votre connexion et réessayez.")

        return redirect("users:verify_email")