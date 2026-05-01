from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from travelpro.core.models import BaseModel
from travelpro.global_data.enum_choices import (
    DevisStatutChoices,
    FactureStatutChoices,
    ModePaiementChoices,
)
from travelpro.global_data.db_functions import (
    DevisManager,
    FactureManager,
    AllObjectsManager,
)
from travelpro.global_data.utils import (
    generate_numero_devis,
    generate_numero_facture,
    calculate_ttc,
)


# ─────────────────────────────────────────────────────────────
# DEVIS
# ─────────────────────────────────────────────────────────────

class Devis(BaseModel):
    """
    Proposition commerciale chiffree presentee au client avant engagement.
    Cree par l'Agent de voyage.
    Peut etre converti en Facture si le client accepte.
    """

    client = models.ForeignKey(
        "clients.Client",
        on_delete=models.PROTECT,
        related_name="devis",
        verbose_name="Client",
        db_index=True,
    )
    agent = models.ForeignKey(
        "users.User",
        on_delete=models.PROTECT,
        related_name="devis_crees",
        verbose_name="Agent de voyage",
        limit_choices_to={"role": "agent_voyage"},
        db_index=True,
    )
    numero = models.CharField(
        max_length=20,
        unique=True,
        editable=False,
        verbose_name="Numero de devis",
        help_text="Format automatique : DEV-AAAA-XXXX",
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
    montant_ht = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Montant HT",
    )
    taux_tva = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="Taux TVA (%)",
        help_text="Ex: 19.25 pour 19.25%",
    )
    montant_ttc = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        editable=False,
        verbose_name="Montant TTC (calcule automatiquement)",
    )
    devise = models.CharField(
        max_length=10,
        default="FCFA",
        verbose_name="Devise",
    )
    date_validite = models.DateField(
        verbose_name="Date limite de validite du devis",
    )
    statut = models.CharField(
        max_length=20,
        choices=DevisStatutChoices.choices,
        default=DevisStatutChoices.BROUILLON,
        verbose_name="Statut",
        db_index=True,
    )

    objects = DevisManager()
    all_objects = AllObjectsManager()

    class Meta:
        verbose_name = "Devis"
        verbose_name_plural = "Devis"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.numero} — {self.client.nom_complet} ({self.get_statut_display()})"

    def save(self, *args, **kwargs):
        if not self.numero:
            self.numero = generate_numero_devis()
        self.montant_ttc = calculate_ttc(self.montant_ht, self.taux_tva)
        super().save(*args, **kwargs)

    def est_expire(self) -> bool:
        from datetime import date
        return self.date_validite < date.today()

    def convertir_en_facture(self, date_echeance):
        """
        Convertit ce devis ACCEPTE en facture BROUILLON.
        Retourne la facture creee.
        """
        if self.statut != DevisStatutChoices.ACCEPTE:
            raise ValueError("Seuls les devis ACCEPTES peuvent etre convertis en facture.")

        facture = Facture.objects.create(
            devis_origine=self,
            client=self.client,
            agent=self.agent,
            destination=self.destination,
            date_depart=self.date_depart,
            date_retour=self.date_retour,
            nb_voyageurs=self.nb_voyageurs,
            prestations=self.prestations,
            montant_ht=self.montant_ht,
            taux_tva=self.taux_tva,
            devise=self.devise,
            date_echeance=date_echeance,
        )
        return facture


# ─────────────────────────────────────────────────────────────
# FACTURE
# ─────────────────────────────────────────────────────────────

class Facture(BaseModel):
    """
    Document comptable officiel emis par l'Agent de voyage.

    Cycle de statut :
      BROUILLON  → creee par l'Agent, non encore soumise
      SOUMISE    → soumise au Directeur pour validation
      VALIDEE    → approuvee par le Directeur, paiement autorise
      REJETEE    → rejetee par le Directeur, correction requise
      PAYEE      → montant integral encaisse, CA comptabilise
      EN_RETARD  → echeance depassee sans paiement integral
      ANNULEE    → annulee par l'Administrateur

    Regles metier :
      - Seul le Directeur peut valider ou rejeter (statut SOUMISE)
      - Seul l'Agent peut enregistrer des paiements (statut VALIDEE)
      - Le CA n'est comptabilise que sur les factures PAYEE
    """

    devis_origine = models.OneToOneField(
        Devis,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="facture",
        verbose_name="Devis d'origine",
    )
    client = models.ForeignKey(
        "clients.Client",
        on_delete=models.PROTECT,
        related_name="factures",
        verbose_name="Client",
        db_index=True,
    )
    agent = models.ForeignKey(
        "users.User",
        on_delete=models.PROTECT,
        related_name="factures_creees",
        verbose_name="Agent de voyage",
        limit_choices_to={"role": "agent_voyage"},
        db_index=True,
    )
    validee_par = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="factures_traitees",
        verbose_name="Traitee par (Directeur)",
        limit_choices_to={"role": "directeur"},
    )
    numero = models.CharField(
        max_length=20,
        unique=True,
        editable=False,
        verbose_name="Numero de facture",
        help_text="Format automatique : FAC-AAAA-XXXX",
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
    )
    montant_ht = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Montant HT",
    )
    taux_tva = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="Taux TVA (%)",
    )
    montant_ttc = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        editable=False,
        verbose_name="Montant TTC",
    )
    montant_paye = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="Montant deja paye",
    )
    devise = models.CharField(
        max_length=10,
        default="FCFA",
        verbose_name="Devise",
    )
    date_emission = models.DateField(
        auto_now_add=True,
        verbose_name="Date d'emission",
    )
    date_echeance = models.DateField(
        verbose_name="Date d'echeance",
        db_index=True,
    )
    statut = models.CharField(
        max_length=20,
        choices=FactureStatutChoices.choices,
        default=FactureStatutChoices.BROUILLON,
        verbose_name="Statut",
        db_index=True,
    )
    motif_rejet = models.TextField(
        blank=True,
        verbose_name="Motif de rejet",
        help_text="Obligatoire si la facture est rejetee par le Directeur",
    )

    objects = FactureManager()
    all_objects = AllObjectsManager()

    class Meta:
        verbose_name = "Facture"
        verbose_name_plural = "Factures"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["statut", "date_echeance"]),
            models.Index(fields=["agent", "statut"]),
            models.Index(fields=["client", "statut"]),
        ]

    def __str__(self):
        return f"{self.numero} — {self.client.nom_complet} ({self.get_statut_display()})"

    def save(self, *args, **kwargs):
        if not self.numero:
            self.numero = generate_numero_facture()
        self.montant_ttc = calculate_ttc(self.montant_ht, self.taux_tva)
        super().save(*args, **kwargs)

    def solde_restant(self) -> Decimal:
        """Retourne le solde restant a payer."""
        return self.montant_ttc - self.montant_paye

    def est_entierement_payee(self) -> bool:
        """True si le montant paye couvre le montant TTC."""
        return self.montant_paye >= self.montant_ttc

    def est_en_retard(self) -> bool:
        """True si l'echeance est depassee et la facture non soldee."""
        from datetime import date
        return (
            self.date_echeance < date.today()
            and self.statut not in [
                FactureStatutChoices.PAYEE,
                FactureStatutChoices.ANNULEE,
            ]
        )

    def soumettre_validation(self):
        """
        Soumet la facture au Directeur pour validation.
        Autorise depuis BROUILLON ou REJETEE.
        """
        from travelpro.global_data.email import send_facture_soumise

        if self.statut not in [
            FactureStatutChoices.BROUILLON,
            FactureStatutChoices.REJETEE,
        ]:
            raise ValueError(
                "Seules les factures BROUILLON ou REJETEES peuvent etre soumises."
            )
        self.statut = FactureStatutChoices.SOUMISE
        self.motif_rejet = ""
        self.save(update_fields=["statut", "motif_rejet", "updated_at"])
        send_facture_soumise(self)

    def marquer_payee(self):
        """Bascule en PAYEE automatiquement si le solde est nul."""
        if self.est_entierement_payee():
            self.statut = FactureStatutChoices.PAYEE
            self.save(update_fields=["statut", "updated_at"])

    def annuler(self):
        """Annule la facture — reservee a l'Administrateur."""
        if self.statut == FactureStatutChoices.PAYEE:
            raise ValueError("Une facture PAYEE ne peut pas etre annulee.")
        self.statut = FactureStatutChoices.ANNULEE
        self.save(update_fields=["statut", "updated_at"])


# ─────────────────────────────────────────────────────────────
# PAIEMENT
# ─────────────────────────────────────────────────────────────

class Paiement(BaseModel):
    """
    Enregistrement d'un reglement partiel ou total sur une facture VALIDEE.
    Cree par l'Agent de voyage.

    A chaque creation :
      - Verifie que la facture est VALIDEE
      - Met a jour montant_paye sur la facture
      - Bascule la facture en PAYEE si solde = 0

    Immutable apres creation — ni modification ni suppression.
    """

    facture = models.ForeignKey(
        Facture,
        on_delete=models.PROTECT,
        related_name="paiements",
        verbose_name="Facture",
        db_index=True,
    )
    date_paiement = models.DateField(
        verbose_name="Date de paiement",
    )
    montant = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Montant du paiement",
    )
    mode_paiement = models.CharField(
        max_length=20,
        choices=ModePaiementChoices.choices,
        verbose_name="Mode de paiement",
    )
    reference = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Reference de transaction",
        help_text="Numero de virement, reference cheque, etc.",
    )
    enregistre_par = models.ForeignKey(
        "users.User",
        on_delete=models.PROTECT,
        related_name="paiements_enregistres",
        verbose_name="Enregistre par",
        limit_choices_to={"role": "agent_voyage"},
    )

    objects = AllObjectsManager()

    class Meta:
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"
        ordering = ["-date_paiement"]

    def __str__(self):
        return (
            f"Paiement {self.montant} {self.facture.devise} — "
            f"Facture {self.facture.numero} "
            f"le {self.date_paiement}"
        )

    def save(self, *args, **kwargs):
        if not self.pk:
            if self.facture.statut != FactureStatutChoices.VALIDEE:
                raise ValueError(
                    "Un paiement ne peut etre enregistre que sur une facture VALIDEE."
                )
            if self.montant > self.facture.solde_restant():
                raise ValueError(
                    f"Le montant du paiement ({self.montant}) "
                    f"depasse le solde restant ({self.facture.solde_restant()})."
                )
            super().save(*args, **kwargs)
            self.facture.montant_paye += self.montant
            self.facture.save(update_fields=["montant_paye", "updated_at"])
            self.facture.marquer_payee()
        else:
            super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Les paiements sont immuables — suppression interdite."""
        raise PermissionError(
            "Les paiements ne peuvent pas etre supprimes. "
            "Contactez l'administrateur."
        )