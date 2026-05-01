"""
travelpro/users/views/register_view.py
"""
import logging
import random
import string

from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.shortcuts import redirect
from django.shortcuts import render
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.views import View

from travelpro.users.models import User
from travelpro.global_data.enum_choices import RoleChoices

logger = logging.getLogger(__name__)


def _generate_otp(length: int = 6) -> str:
    """Génère un code OTP numérique aléatoire."""
    return "".join(random.choices(string.digits, k=length))


def _generate_and_store_otp(request, email: str, prefix: str = "") -> str:
    """Génère un OTP, le stocke en session et retourne le code."""
    otp_code = _generate_otp()
    session_key = f"{prefix}otp_code"
    request.session[session_key] = otp_code
    request.session.set_expiry(60 * 10)  # 10 minutes
    return otp_code


def _send_html_email(subject, template_name, context, recipient_list):
    """
    Envoie un email en utilisant un template HTML.
    Retourne True si succès, False sinon.
    """
    try:
        html_message = render_to_string(template_name, context)
        plain_message = strip_tags(html_message)

        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipient_list,
            html_message=html_message,
            fail_silently=False,
        )
        return True
    except Exception as e:
        logger.error("Erreur envoi email '%s' à %s : %s", subject, recipient_list, e)
        return False


def _send_otp_email(user, otp_code: str) -> bool:
    """Envoie le code OTP de vérification d'email."""
    context = {
        "user": user,
        "otp_code": otp_code,
        "site_url": settings.SITE_URL,
        "site_name": getattr(settings, "SITE_NAME", "DB Travel Agency"),
    }
    return _send_html_email(
        subject="[DB Travel Agency] Code de vérification de votre email",
        template_name="home/email/verification_email.html",
        context=context,
        recipient_list=[user.email],
    )


def _send_reset_otp_email(user, otp_code: str) -> bool:
    """Envoie le code OTP de réinitialisation de mot de passe."""
    context = {
        "user": user,
        "otp_code": otp_code,
        "site_url": settings.SITE_URL,
        "site_name": getattr(settings, "SITE_NAME", "DB Travel Agency"),
    }
    return _send_html_email(
        subject="[DB Travel Agency] Code de réinitialisation de mot de passe",
        template_name="home/email/password_reset_email.html",
        context=context,
        recipient_list=[user.email],
    )


def _send_welcome_email(user) -> bool:
    """Envoie l'email de bienvenue après activation du compte."""
    context = {
        "user": user,
        "site_url": settings.SITE_URL,
        "site_name": getattr(settings, "SITE_NAME", "DB Travel Agency"),
        "login_url": f"{settings.SITE_URL}/connexion/",
        "features": [
            "Gérer vos dossiers de voyage et visas",
            "Suivre vos prospects et clients",
            "Créer et gérer vos devis et factures",
        ],
    }
    return _send_html_email(
        subject="[DB Travel Agency] Bienvenue sur notre plateforme !",
        template_name="home/email/welcome_email.html",
        context=context,
        recipient_list=[user.email],
    )


class RegisterView(View):
    """Inscription d'un nouvel utilisateur avec vérification OTP."""

    template_name = "home/auth/register.html"

    def get(self, request):
        if request.user.is_authenticated:
            return redirect("users:home")
        return render(request, self.template_name)

    def post(self, request):
        first_name = request.POST.get("first_name", "").strip()
        last_name  = request.POST.get("last_name", "").strip()
        email      = request.POST.get("email", "").strip().lower()
        phone      = request.POST.get("phone", "").strip()
        password1  = request.POST.get("password1", "")
        password2  = request.POST.get("password2", "")

        errors = {}

        if not first_name:
            errors["first_name"] = "Le prénom est obligatoire."
        if not last_name:
            errors["last_name"] = "Le nom est obligatoire."
        if not email:
            errors["email"] = "L'adresse email est obligatoire."
        elif User.objects.filter(email=email).exists():
            errors["email"] = "Cette adresse email est déjà utilisée."
        if not password1:
            errors["password1"] = "Le mot de passe est obligatoire."
        elif len(password1) < 8:
            errors["password1"] = "Le mot de passe doit contenir au moins 8 caractères."
        if password1 != password2:
            errors["password2"] = "Les mots de passe ne correspondent pas."

        if errors:
            return render(request, self.template_name, {
                "errors": errors,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "phone": phone,
            })

        # Supprime tout ancien compte inactif pour cet email (re-inscription)
        User.objects.filter(email=email, is_active=False).delete()

        user = User.objects.create_user(
            email=email,
            password=password1,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role=RoleChoices.COMMERCIAL,
            is_active=False,
        )

        # Stocker l'email en session AVANT d'envoyer l'OTP
        request.session["pending_email"] = email

        otp_code = _generate_and_store_otp(request, email)

        success = _send_otp_email(user, otp_code)
        if not success:
            logger.error("Échec envoi OTP à %s", email)
            user.delete()
            request.session.pop("pending_email", None)
            return render(request, self.template_name, {
                "errors": {"email": "Problème technique lors de l'envoi de l'email. Réessayez plus tard."},
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "phone": phone,
            })

        logger.info("Nouveau compte créé (en attente vérification) : %s", email)
        messages.info(request, f"Un code de vérification a été envoyé à {email}.")
        return redirect("users:verify_email")