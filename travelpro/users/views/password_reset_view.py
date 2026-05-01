"""
travelpro/users/views/password_reset_view.py
"""
import logging

from django.contrib import messages
from django.shortcuts import redirect
from django.shortcuts import render
from django.views import View

from travelpro.users.models import User
from travelpro.users.views.register_view import (
    _generate_and_store_otp,
    _send_reset_otp_email,
)

logger = logging.getLogger(__name__)


class PasswordResetView(View):
    """
    Étape 1 — L'utilisateur entre son email.
    Un OTP lui est envoyé pour réinitialiser son mot de passe.
    On ne révèle jamais si l'email existe (sécurité anti-énumération).
    """

    template_name = "home/auth/password_reset.html"

    def get(self, request):
        return render(request, self.template_name)

    def post(self, request):
        email = request.POST.get("email", "").strip().lower()

        if not email:
            return render(request, self.template_name, {
                "error": "Veuillez entrer votre adresse email.",
            })

        # Envoi silencieux : on ne révèle pas si l'email est connu
        try:
            user = User.objects.get(email=email, is_active=True)
            otp_code = _generate_and_store_otp(request, email, prefix="reset_")
            _send_reset_otp_email(user, otp_code)
            request.session["reset_email"] = email
            logger.info("OTP de réinitialisation envoyé à : %s", email)
        except User.DoesNotExist:
            logger.warning("Réinitialisation pour email inconnu : %s", email)
            # On ne fait rien mais on affiche quand même le succès

        # Toujours afficher le même message (pas de fuite d'information)
        return render(request, self.template_name, {
            "sent": True,
            "email": email,
        })


class PasswordResetConfirmView(View):
    """
    Étape 2 — Saisie du code OTP + nouveau mot de passe.
    Valide le code, met à jour le mot de passe, redirige vers login.
    """

    template_name = "home/auth/password_reset_confirm.html"

    def get(self, request):
        email = request.session.get("reset_email", "")
        if not email:
            # Pas de session active → retour étape 1
            return redirect("users:password_reset")
        return render(request, self.template_name, {"email": email})

    def post(self, request):
        otp_code      = request.POST.get("otp_code", "").strip()
        new_password1 = request.POST.get("new_password1", "")
        new_password2 = request.POST.get("new_password2", "")
        email         = request.session.get("reset_email", "")

        if not email:
            return redirect("users:password_reset")

        stored = request.session.get("reset_otp_code")
        errors = {}

        # Validation OTP
        if not otp_code or len(otp_code) != 6:
            errors["otp_code"] = "Veuillez entrer le code complet à 6 chiffres."
        elif otp_code != stored:
            errors["otp_code"] = "Code incorrect ou expiré. Demandez un nouveau code."

        # Validation mot de passe
        if not new_password1:
            errors["new_password1"] = "Le mot de passe est obligatoire."
        elif len(new_password1) < 8:
            errors["new_password1"] = "Le mot de passe doit contenir au moins 8 caractères."

        if new_password1 != new_password2:
            errors["new_password2"] = "Les mots de passe ne correspondent pas."

        if errors:
            return render(request, self.template_name, {
                "errors": errors,
                "email": email,
            })

        try:
            user = User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            messages.error(request, "Compte introuvable. Veuillez recommencer.")
            return redirect("users:password_reset")

        user.set_password(new_password1)
        user.save(update_fields=["password"])

        # Nettoyage session
        request.session.pop("reset_otp_code", None)
        request.session.pop("reset_email", None)

        messages.success(request, "Mot de passe modifié avec succès. Vous pouvez vous connecter.")
        logger.info("Mot de passe réinitialisé pour : %s", email)
        return redirect("users:login")