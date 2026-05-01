from django.db import models
from travelpro.core.models import BaseModel
from travelpro.global_data.enum_choices import (
    ProspectStatutChoices,
    OrigineProspectChoices,
    TypeActionChoices,
)
from travelpro.global_data.db_functions import ProspectManager, AllObjectsManager


# ─────────────────────────────────────────────────────────────
# PROSPECT
# ─────────────────────────────────────────────────────────────

class Prospect(BaseModel):
    """
    Contact ayant manifeste un interet pour les services de l'agence
    sans encore avoir formalise d'engagement.
    Cree et suivi par le Commercial.
    """

    nom_complet = models.CharField(
        max_length=200,
        verbose_name="Nom complet",
    )
    email = models.EmailField(
        verbose_name="Email",
        db_index=True,
    )
    telephone = models.CharField(
        max_length=30,
        blank=True,
        verbose_name="Telephone",
    )
    origine = models.CharField(
        max_length=30,
        choices=OrigineProspectChoices.choices,
        default=OrigineProspectChoices.AUTRE,
        verbose_name="Origine du contact",
    )
    destinations = models.TextField(
        blank=True,
        verbose_name="Destinations souhaitees",
        help_text="Voyages ou destinations qui interessent le prospect",
    )
    budget_estime = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Budget estime",
    )
    statut = models.CharField(
        max_length=20,
        choices=ProspectStatutChoices.choices,
        default=ProspectStatutChoices.NOUVEAU,
        verbose_name="Statut",
        db_index=True,
    )
    date_relance = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de prochaine relance",
        db_index=True,
    )
    commercial = models.ForeignKey(
        "users.User",
        on_delete=models.PROTECT,
        related_name="prospects",
        verbose_name="Commercial assigne",
        limit_choices_to={"role": "commercial"},
        db_index=True,
    )
    notes_initiales = models.TextField(
        blank=True,
        verbose_name="Notes initiales",
        help_text="Observations lors du premier contact",
    )

    objects = ProspectManager()
    all_objects = AllObjectsManager()

    class Meta:
        verbose_name = "Prospect"
        verbose_name_plural = "Prospects"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["statut", "date_relance"]),
            models.Index(fields=["commercial", "statut"]),
        ]

    def __str__(self):
        return f"{self.nom_complet} — {self.get_statut_display()}"

    def relance_en_retard(self) -> bool:
        """True si la date de relance est depassee."""
        from datetime import date
        if not self.date_relance:
            return False
        return self.date_relance < date.today()

    def est_convertible(self) -> bool:
        """Un prospect est convertible s'il n'est pas deja converti."""
        return self.statut != ProspectStatutChoices.CONVERTI


# ─────────────────────────────────────────────────────────────
# NOTE PROSPECT — journal immutable des interactions
# ─────────────────────────────────────────────────────────────

class NoteProspect(BaseModel):
    """
    Entree du journal d'interaction avec un prospect.
    Immutable apres creation — aucune modification possible.
    Redige par le Commercial.
    """

    prospect = models.ForeignKey(
        Prospect,
        on_delete=models.CASCADE,
        related_name="notes",
        verbose_name="Prospect",
    )
    auteur = models.ForeignKey(
        "users.User",
        on_delete=models.PROTECT,
        related_name="notes_prospect",
        verbose_name="Auteur de la note",
    )
    contenu = models.TextField(
        verbose_name="Contenu de la note",
    )
    type_action = models.CharField(
        max_length=20,
        choices=TypeActionChoices.choices,
        default=TypeActionChoices.AUTRE,
        verbose_name="Type d'action",
    )

    objects = AllObjectsManager()

    class Meta:
        verbose_name = "Note prospect"
        verbose_name_plural = "Notes prospect"
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"[{self.get_type_action_display()}] "
            f"{self.prospect.nom_complet} "
            f"par {self.auteur.get_full_name()} "
            f"le {self.created_at:%d/%m/%Y}"
        )

    def save(self, *args, **kwargs):
        """Interdit toute modification apres creation."""
        if self.pk:
            raise PermissionError(
                "Les notes de prospect sont immutables et ne peuvent pas etre modifiees."
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Interdit la suppression des notes."""
        raise PermissionError(
            "Les notes de prospect ne peuvent pas etre supprimees."
        )