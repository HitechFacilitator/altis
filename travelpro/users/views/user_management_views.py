"""
travelpro/users/views/user_management_views.py

Gestion des utilisateurs par l'Administrateur.
- Liste paginée avec recherche et filtre par rôle
- Création d'un compte (tous rôles sauf COMMERCIAL via register)
- Modification du rôle et des informations
- Activation / désactivation (soft delete)
- Réinitialisation du mot de passe
"""
import json
import logging
import secrets
import string

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import render
from django.views import View
from django.core.paginator import Paginator
from django.db.models import Q

from travelpro.users.models import User
from travelpro.global_data.enum_choices import RoleChoices

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# HELPERS JSON
# ─────────────────────────────────────────────

def _json_ok(data=None, message="Succès", status=200):
    payload = {"success": True, "message": message}
    if data:
        payload.update(data)
    return JsonResponse(payload, status=status)


def _json_err(message="Erreur", errors=None, status=400):
    payload = {"success": False, "message": message}
    if errors:
        payload["errors"] = errors
    return JsonResponse(payload, status=status)


def _require_admin(user):
    """Retourne True si l'utilisateur est administrateur."""
    return user.role == RoleChoices.ADMINISTRATEUR


def _generate_password(length=12):
    """Génère un mot de passe sécurisé aléatoire."""
    alphabet = string.ascii_letters + string.digits + "!@#$%"
    while True:
        pwd = "".join(secrets.choice(alphabet) for _ in range(length))
        # Au moins 1 majuscule, 1 minuscule, 1 chiffre, 1 spécial
        if (any(c.isupper() for c in pwd)
                and any(c.islower() for c in pwd)
                and any(c.isdigit() for c in pwd)
                and any(c in "!@#$%" for c in pwd)):
            return pwd


def _user_to_dict(u):
    """Sérialise un utilisateur pour les réponses JSON."""
    return {
        "id": str(u.id),
        "first_name": u.first_name,
        "last_name": u.last_name,
        "full_name": u.get_full_name(),
        "email": u.email,
        "phone": u.phone or "",
        "role": u.role,
        "role_display": u.get_role_display(),
        "is_active": u.is_active,
        "date_joined": u.date_joined.strftime("%d/%m/%Y") if u.date_joined else "",
        "last_login": u.last_login.strftime("%d/%m/%Y %H:%M") if u.last_login else "Jamais",
    }


# ─────────────────────────────────────────────
# LIST VIEW
# ─────────────────────────────────────────────

class UserListView(LoginRequiredMixin, View):
    """
    GET → page HTML liste des utilisateurs.
    Accessible uniquement à l'Administrateur.
    """
    login_url = "users:login"
    template_name = "dashboard/page/users/user_manage.html"

    def get(self, request):
        if not _require_admin(request.user):
            from django.shortcuts import redirect
            return redirect("users:dashboard")

        qs = User.all_objects.all()

        search = request.GET.get("q", "").strip()
        role_filtre = request.GET.get("role", "")
        statut_filtre = request.GET.get("statut", "")

        if search:
            qs = qs.filter(
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
                | Q(phone__icontains=search)
            )
        if role_filtre:
            qs = qs.filter(role=role_filtre)
        if statut_filtre == "actif":
            qs = qs.filter(is_active=True)
        elif statut_filtre == "inactif":
            qs = qs.filter(is_active=False)

        qs = qs.order_by("last_name", "first_name")

        paginator = Paginator(qs, 15)
        page_obj = paginator.get_page(request.GET.get("page", 1))

        # Comptes par rôle pour les stats
        stats = {
            "total": User.all_objects.count(),
            "actifs": User.all_objects.filter(is_active=True).count(),
            "inactifs": User.all_objects.filter(is_active=False).count(),
        }
        for role_val, _ in RoleChoices.choices:
            stats[role_val] = User.all_objects.filter(role=role_val).count()

        # Génération du bouton topbar_action pour les administrateurs
        topbar_action = ''
        if _require_admin(request.user):
            topbar_action = '''
            <button class="topbar-btn-primary" onclick="openModal('modalCreer')">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                <line x1="12" y1="5" x2="12" y2="19"/>
                <line x1="5" y1="12" x2="19" y2="12"/>
              </svg>
              Nouvel utilisateur
            </button>
            '''

        context = {
            "page_obj": page_obj,
            "users": page_obj.object_list,
            "search": search,
            "role_filtre": role_filtre,
            "statut_filtre": statut_filtre,
            "role_choices": RoleChoices.choices,
            "total": qs.count(),
            "stats": stats,
            "topbar_action": topbar_action,
        }
        return render(request, self.template_name, context)


# ─────────────────────────────────────────────
# DETAIL VIEW (JSON)
# ─────────────────────────────────────────────

class UserDetailView(LoginRequiredMixin, View):
    """GET → données JSON d'un utilisateur."""
    login_url = "users:login"

    def get(self, request, pk):
        if not _require_admin(request.user):
            return _json_err("Permission refusée.", status=403)

        try:
            user = User.all_objects.get(id=pk)
        except User.DoesNotExist:
            return _json_err("Utilisateur introuvable.", status=404)

        return _json_ok({"user": _user_to_dict(user)})


# ─────────────────────────────────────────────
# CREATE VIEW
# ─────────────────────────────────────────────

class UserCreateView(LoginRequiredMixin, View):
    """
    POST → crée un compte utilisateur.
    L'admin choisit le rôle, le système génère un mot de passe temporaire
    et envoie les identifiants par email.
    """
    login_url = "users:login"

    def post(self, request):
        if not _require_admin(request.user):
            return _json_err("Permission refusée.", status=403)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return _json_err("Données invalides.")

        errors = self._validate(data)
        if errors:
            return _json_err("Données invalides.", errors=errors)

        email = data.get("email", "").strip().lower()
        if User.all_objects.filter(email=email).exists():
            return _json_err(
                "Cet email est déjà utilisé.",
                errors={"email": "Adresse email déjà enregistrée."}
            )

        temp_password = _generate_password()

        try:
            user = User.objects.create_user(
                email=email,
                password=temp_password,
                first_name=data.get("first_name", "").strip(),
                last_name=data.get("last_name", "").strip(),
                phone=data.get("phone", "").strip(),
                role=data.get("role"),
                is_active=True,
            )

            # Envoi email de bienvenue avec identifiants
            try:
                from travelpro.global_data.email import send_bienvenue_utilisateur
                send_bienvenue_utilisateur(user, temp_password)
            except Exception as e:
                logger.warning("Email de bienvenue non envoyé : %s", e)

            logger.info(
                "Utilisateur créé : %s (%s) par %s",
                user.email, user.get_role_display(), request.user.email
            )
            return _json_ok(
                {"user": _user_to_dict(user)},
                message=f"Compte de {user.get_full_name()} créé avec succès."
            )
        except Exception as e:
            logger.error("Erreur création utilisateur : %s", e)
            return _json_err("Erreur lors de la création du compte.")

    def _validate(self, data):
        errors = {}
        if not data.get("first_name", "").strip():
            errors["first_name"] = "Le prénom est obligatoire."
        if not data.get("last_name", "").strip():
            errors["last_name"] = "Le nom est obligatoire."
        email = data.get("email", "").strip()
        if not email:
            errors["email"] = "L'email est obligatoire."
        elif "@" not in email:
            errors["email"] = "Adresse email invalide."
        if not data.get("role"):
            errors["role"] = "Le rôle est obligatoire."
        elif data.get("role") not in dict(RoleChoices.choices):
            errors["role"] = "Rôle invalide."
        return errors


# ─────────────────────────────────────────────
# UPDATE VIEW
# ─────────────────────────────────────────────

class UserUpdateView(LoginRequiredMixin, View):
    """
    POST → modifie les informations d'un utilisateur.
    Permet de changer le rôle, le téléphone, le prénom, le nom.
    Ne modifie pas l'email ni le mot de passe.
    """
    login_url = "users:login"

    def post(self, request, pk):
        if not _require_admin(request.user):
            return _json_err("Permission refusée.", status=403)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return _json_err("Données invalides.")

        try:
            user = User.all_objects.get(id=pk)
        except User.DoesNotExist:
            return _json_err("Utilisateur introuvable.", status=404)

        # Empêcher l'admin de modifier son propre rôle
        if str(user.id) == str(request.user.id) and data.get("role") != user.role:
            return _json_err("Vous ne pouvez pas modifier votre propre rôle.")

        errors = self._validate(data)
        if errors:
            return _json_err("Données invalides.", errors=errors)

        user.first_name = data.get("first_name", user.first_name).strip()
        user.last_name = data.get("last_name", user.last_name).strip()
        user.phone = data.get("phone", user.phone or "").strip()
        user.role = data.get("role", user.role)
        user.save(update_fields=["first_name", "last_name", "phone", "role", "updated_at"])

        logger.info(
            "Utilisateur modifié : %s par %s",
            user.email, request.user.email
        )
        return _json_ok(
            {"user": _user_to_dict(user)},
            message=f"Compte de {user.get_full_name()} mis à jour."
        )

    def _validate(self, data):
        errors = {}
        if not data.get("first_name", "").strip():
            errors["first_name"] = "Le prénom est obligatoire."
        if not data.get("last_name", "").strip():
            errors["last_name"] = "Le nom est obligatoire."
        if data.get("role") and data.get("role") not in dict(RoleChoices.choices):
            errors["role"] = "Rôle invalide."
        return errors


# ─────────────────────────────────────────────
# TOGGLE ACTIVE VIEW
# ─────────────────────────────────────────────

class UserToggleActiveView(LoginRequiredMixin, View):
    """
    POST → active ou désactive un compte utilisateur.
    L'admin ne peut pas se désactiver lui-même.
    """
    login_url = "users:login"

    def post(self, request, pk):
        if not _require_admin(request.user):
            return _json_err("Permission refusée.", status=403)

        try:
            user = User.all_objects.get(id=pk)
        except User.DoesNotExist:
            return _json_err("Utilisateur introuvable.", status=404)

        if str(user.id) == str(request.user.id):
            return _json_err("Vous ne pouvez pas désactiver votre propre compte.")

        if user.is_active:
            user.soft_delete()
            action = "désactivé"
        else:
            user.restore()
            action = "activé"

        logger.info(
            "Compte %s : %s par %s",
            action, user.email, request.user.email
        )
        return _json_ok(
            {"user": _user_to_dict(user)},
            message=f"Compte de {user.get_full_name()} {action}."
        )


# ─────────────────────────────────────────────
# RESET PASSWORD VIEW
# ─────────────────────────────────────────────

class UserResetPasswordView(LoginRequiredMixin, View):
    """
    POST → génère un nouveau mot de passe temporaire et l'envoie par email.
    """
    login_url = "users:login"

    def post(self, request, pk):
        if not _require_admin(request.user):
            return _json_err("Permission refusée.", status=403)

        try:
            user = User.all_objects.get(id=pk)
        except User.DoesNotExist:
            return _json_err("Utilisateur introuvable.", status=404)

        temp_password = _generate_password()
        user.set_password(temp_password)
        user.save(update_fields=["password", "updated_at"])

        try:
            from travelpro.global_data.email import send_reset_password_admin
            send_reset_password_admin(user, temp_password)
        except Exception as e:
            logger.warning("Email reset non envoyé pour %s : %s", user.email, e)

        logger.info(
            "Mot de passe réinitialisé pour %s par %s",
            user.email, request.user.email
        )
        return _json_ok(
            message=f"Nouveau mot de passe envoyé à {user.email}."
        )