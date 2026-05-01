import uuid
from django.db import models
from travelpro.global_data.enum_choices import LogActionChoices


# ─────────────────────────────────────────────────────────────
# BASEMODEL — classe abstraite parente de tous les modeles
# abstract = True → aucune table generee en base de donnees
# ─────────────────────────────────────────────────────────────

class BaseModel(models.Model):
    """
    Classe abstraite commune a tous les modeles de TravelPro.

    Fournit :
      - id       : UUID4 autogenere — cle primaire universelle
      - created_at : horodatage de creation (auto)
      - updated_at : horodatage de derniere modification (auto)
      - is_active  : flag de desactivation douce (soft delete)

    Aucune table n'est creee pour cette classe (abstract = True).
    Toutes les classes metier heritent de BaseModel.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name="Identifiant unique",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de creation",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Date de modification",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Actif",
        db_index=True,
    )

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def __str__(self):
        return str(self.id)

    def soft_delete(self):
        """
        Desactivation douce : passe is_active a False.
        Les donnees restent en base — aucune suppression physique.
        """
        self.is_active = False
        self.save(update_fields=["is_active", "updated_at"])

    def restore(self):
        """Restaure une entite desactivee."""
        self.is_active = True
        self.save(update_fields=["is_active", "updated_at"])


# ─────────────────────────────────────────────────────────────
# AGENCE CONFIG — parametres globaux de l'agence (singleton)
# ─────────────────────────────────────────────────────────────

class AgenceConfig(BaseModel):
    """
    Configuration globale de l'agence de voyage.
    Utilisee dans les factures PDF, les emails et l'interface.
    Un seul enregistrement actif a la fois.
    Gere par l'Administrateur.
    """

    nom_commercial = models.CharField(
        max_length=200,
        verbose_name="Nom commercial",
    )
    adresse = models.TextField(
        verbose_name="Adresse complete",
    )
    telephone = models.CharField(
        max_length=30,
        verbose_name="Telephone",
    )
    email_contact = models.EmailField(
        verbose_name="Email de contact",
    )
    num_rccm = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Numero RCCM / Registre du commerce",
    )
    logo = models.ImageField(
        upload_to="agence/logo/",
        null=True,
        blank=True,
        verbose_name="Logo de l'agence",
    )
    devise = models.CharField(
        max_length=10,
        default="FCFA",
        verbose_name="Devise",
    )
    mentions_legales = models.TextField(
        blank=True,
        verbose_name="Mentions legales",
        help_text="Texte affiche en pied de facture PDF",
    )
    delai_session_minutes = models.PositiveIntegerField(
        default=30,
        verbose_name="Duree de session (minutes)",
        help_text="Deconnexion automatique apres inactivite",
    )

    class Meta:
        verbose_name = "Configuration agence"
        verbose_name_plural = "Configuration agence"

    def __str__(self):
        return self.nom_commercial

    @classmethod
    def get_config(cls):
        """Retourne la configuration active de l'agence (singleton)."""
        return cls.objects.filter(is_active=True).first()


# ─────────────────────────────────────────────────────────────
# LOG ACTIVITE — journal immutable de toutes les actions
# ─────────────────────────────────────────────────────────────

class LogActivite(BaseModel):
    """
    Journal d'activite immutable du systeme.
    Enregistre automatiquement toutes les actions importantes.
    Ne peut etre ni modifie ni supprime apres creation.
    Consultable par l'Administrateur uniquement.
    """

    utilisateur = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="logs",
        verbose_name="Utilisateur",
    )
    action = models.CharField(
        max_length=50,
        choices=LogActionChoices.choices,
        verbose_name="Type d'action",
        db_index=True,
    )
    modele_cible = models.CharField(
        max_length=100,
        verbose_name="Modele concerne",
        help_text="Ex: Facture, Prospect, Client...",
        db_index=True,
    )
    objet_id = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="ID de l'objet concerne",
    )
    description = models.TextField(
        verbose_name="Description de l'action",
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="Adresse IP",
    )

    class Meta:
        verbose_name = "Log d'activite"
        verbose_name_plural = "Logs d'activite"
        ordering = ["-created_at"]

    def __str__(self):
        user = self.utilisateur.get_full_name() if self.utilisateur else "Systeme"
        return (
            f"[{self.get_action_display()}] "
            f"{user} — {self.modele_cible} "
            f"({self.created_at:%d/%m/%Y %H:%M})"
        )

    def save(self, *args, **kwargs):
        """Interdit toute modification apres creation — les logs sont immuables."""
        if self.pk:
            raise PermissionError(
                "Les logs d'activite sont immuables et ne peuvent pas etre modifies."
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Interdit la suppression des logs."""
        raise PermissionError(
            "Les logs d'activite ne peuvent pas etre supprimes."
        )