from django.db import models
from travelpro.core.models import BaseModel
from travelpro.global_data.enum_choices import ClientStatutChoices
from travelpro.global_data.db_functions import ClientManager, AllObjectsManager
from datetime import date, timedelta


# ─────────────────────────────────────────────────────────────
# CLIENT
# ─────────────────────────────────────────────────────────────

class Client(BaseModel):
    """
    Personne ayant formalise son engagement avec l'agence.
    Cree lors de la conversion d'un prospect par le Commercial.
    Suivi et gere par un Agent de voyage.
    """

    prospect_origine = models.OneToOneField(
        "prospects.Prospect",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="client_converti",
        verbose_name="Prospect d'origine",
    )
    nom_complet = models.CharField(
        max_length=200,
        verbose_name="Nom complet",
    )
    email = models.EmailField(
        unique=True,
        verbose_name="Email",
        db_index=True,
    )
    telephone = models.CharField(
        max_length=30,
        blank=True,
        verbose_name="Telephone",
    )
    adresse = models.TextField(
        blank=True,
        verbose_name="Adresse postale",
    )
    date_naissance = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de naissance",
    )
    num_passeport = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Numero de passeport / CNI",
    )
    expiration_passeport = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date d'expiration du passeport",
    )
    preferences_voyage = models.TextField(
        blank=True,
        verbose_name="Preferences de voyage",
        help_text="Type d'hebergement, budget habituel, destinations favorites...",
    )
    statut = models.CharField(
        max_length=20,
        choices=ClientStatutChoices.choices,
        default=ClientStatutChoices.ACTIF,
        verbose_name="Statut",
        db_index=True,
    )
    agent = models.ForeignKey(
        "users.User",
        on_delete=models.PROTECT,
        related_name="clients",
        verbose_name="Agent de voyage assigne",
        limit_choices_to={"role": "agent_voyage"},
        null=True,
        blank=True,
        db_index=True,
    )
    date_conversion = models.DateField(
        auto_now_add=True,
        verbose_name="Date de conversion",
    )

    objects = ClientManager()
    all_objects = AllObjectsManager()

    class Meta:
        verbose_name = "Client"
        verbose_name_plural = "Clients"
        ordering = ["-date_conversion"]
        indexes = [
            models.Index(fields=["statut", "agent"]),
        ]

    def __str__(self):
        return f"{self.nom_complet} ({self.get_statut_display()})"

    def ca_total(self):
        """CA total encaisse pour ce client (factures PAYEE uniquement)."""
        from django.db.models import Sum
        result = self.factures.filter(statut="payee").aggregate(
            total=Sum("montant_ttc")
        )
        return result["total"] or 0

    def get_historique_voyages(self):
        """Historique des voyages lies a des factures PAYEE."""
        return self.voyages.filter(
            facture__statut="payee"
        ).select_related("facture").order_by("-date_depart")

    def passeport_expire(self) -> bool:
        """True si le passeport est expire."""
        if not self.expiration_passeport:
            return False
        
        # Si c'est une chaîne, la convertir en date
        if isinstance(self.expiration_passeport, str):
            try:
                from datetime import datetime
                expiration = datetime.strptime(self.expiration_passeport, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                return False
        else:
            expiration = self.expiration_passeport
            
        return expiration < date.today()

    def passeport_expire_bientot(self, jours=90) -> bool:
        """True si le passeport expire dans moins de N jours."""
        if not self.expiration_passeport:
            return False
        
        # Si c'est une chaîne, la convertir en date
        if isinstance(self.expiration_passeport, str):
            try:
                from datetime import datetime
                expiration = datetime.strptime(self.expiration_passeport, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                return False
        else:
            expiration = self.expiration_passeport
            
        return expiration <= date.today() + timedelta(days=jours)


# ─────────────────────────────────────────────────────────────
# VOYAGE — historique des sejours
# ─────────────────────────────────────────────────────────────

class Voyage(BaseModel):
    """
    Sejour effectue ou programme pour un client.
    Lie a une facture PAYEE.
    Constitue l'historique de voyages du client.
    Cree par l'Agent de voyage.
    """

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="voyages",
        verbose_name="Client",
        db_index=True,
    )
    destination = models.CharField(
        max_length=200,
        verbose_name="Destination",
    )
    date_depart = models.DateField(
        verbose_name="Date de depart",
    )
    date_retour = models.DateField(
        verbose_name="Date de retour",
    )
    nb_voyageurs = models.PositiveIntegerField(
        default=1,
        verbose_name="Nombre de voyageurs",
    )
    prestations = models.TextField(
        blank=True,
        verbose_name="Prestations incluses",
        help_text="Vol, hotel, transferts, activites, visa...",
    )
    facture = models.ForeignKey(
        "facturations.Facture",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="voyages",
        verbose_name="Facture associee",
    )

    objects = AllObjectsManager()

    class Meta:
        verbose_name = "Voyage"
        verbose_name_plural = "Voyages"
        ordering = ["-date_depart"]

    def __str__(self):
        return (
            f"{self.client.nom_complet} — "
            f"{self.destination} "
            f"({self.date_depart} → {self.date_retour})"
        )

    def duree_sejour(self) -> int:
        """Retourne la duree du sejour en jours."""
        if self.date_depart and self.date_retour:
            return (self.date_retour - self.date_depart).days
        return 0