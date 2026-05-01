from django.contrib.auth.models import BaseUserManager
from travelpro.global_data.enum_choices import RoleChoices


# ─────────────────────────────────────────────────────────────
# USER MANAGER — authentification par email
# ─────────────────────────────────────────────────────────────

class UserManager(BaseUserManager):
    """
    Manager principal de User.
    Remplace le manager Django par defaut.
    Utilise l'email comme identifiant principal au lieu du username.
    """

    def get_queryset(self):
        return super().get_queryset()

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("L'adresse email est obligatoire.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", RoleChoices.ADMINISTRATEUR)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Le superuser doit avoir is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Le superuser doit avoir is_superuser=True.")

        return self.create_user(email, password, **extra_fields)


# ─────────────────────────────────────────────────────────────
# PROXY MANAGERS — un par role
# Chacun filtre automatiquement par role
# ─────────────────────────────────────────────────────────────

class CommercialManager(UserManager):
    """
    Manager du proxy Commercial.
    Retourne uniquement les utilisateurs avec role=COMMERCIAL.
    """

    def get_queryset(self):
        return super().get_queryset().filter(
            role=RoleChoices.COMMERCIAL
        )


class AgentVoyageManager(UserManager):
    """
    Manager du proxy AgentVoyage.
    Retourne uniquement les utilisateurs avec role=AGENT_VOYAGE.
    """

    def get_queryset(self):
        return super().get_queryset().filter(
            role=RoleChoices.AGENT_VOYAGE
        )


class DirecteurManager(UserManager):
    """
    Manager du proxy Directeur.
    Retourne uniquement les utilisateurs avec role=DIRECTEUR.
    """

    def get_queryset(self):
        return super().get_queryset().filter(
            role=RoleChoices.DIRECTEUR
        )


class AdministrateurManager(UserManager):
    """
    Manager du proxy Administrateur.
    Retourne uniquement les utilisateurs avec role=ADMINISTRATEUR.
    """

    def get_queryset(self):
        return super().get_queryset().filter(
            role=RoleChoices.ADMINISTRATEUR
        )