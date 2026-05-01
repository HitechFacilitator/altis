from django.db import models
from travelpro.core.models import BaseModel
from travelpro.global_data.db_functions import AllObjectsManager


# ─────────────────────────────────────────────────────────────
# SNAPSHOT CA — instantane mensuel du chiffre d'affaires
# ─────────────────────────────────────────────────────────────

class SnapshotCA(BaseModel):
    """
    Instantane mensuel du chiffre d'affaires de l'agence.
    Genere automatiquement en fin de mois (tache periodique).
    Permet de tracer l'evolution du CA sans recalculer l'historique.
    Consultable par le Directeur et l'Administrateur.
    """

    annee = models.PositiveIntegerField(
        verbose_name="Annee",
        db_index=True,
    )
    mois = models.PositiveIntegerField(
        verbose_name="Mois (1-12)",
        db_index=True,
    )
    ca_encaisse = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        verbose_name="CA encaisse (factures PAYEE)",
    )
    ca_facture = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        verbose_name="CA facture (toutes factures emises)",
    )
    nb_factures_emises = models.PositiveIntegerField(
        default=0,
        verbose_name="Nombre de factures emises",
    )
    nb_factures_payees = models.PositiveIntegerField(
        default=0,
        verbose_name="Nombre de factures payees",
    )
    nb_nouveaux_clients = models.PositiveIntegerField(
        default=0,
        verbose_name="Nombre de nouveaux clients",
    )
    nb_nouveaux_prospects = models.PositiveIntegerField(
        default=0,
        verbose_name="Nombre de nouveaux prospects",
    )
    montant_impayes = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        verbose_name="Montant total des impayes",
    )
    devise = models.CharField(
        max_length=10,
        default="FCFA",
        verbose_name="Devise",
    )

    objects = AllObjectsManager()

    class Meta:
        verbose_name = "Snapshot CA mensuel"
        verbose_name_plural = "Snapshots CA mensuels"
        ordering = ["-annee", "-mois"]
        unique_together = [["annee", "mois"]]

    def __str__(self):
        return f"CA {self.get_nom_mois()} {self.annee} : {self.ca_encaisse} {self.devise}"

    def get_nom_mois(self) -> str:
        """Retourne le nom du mois en francais."""
        mois_noms = {
            1: "Janvier", 2: "Fevrier", 3: "Mars", 4: "Avril",
            5: "Mai", 6: "Juin", 7: "Juillet", 8: "Aout",
            9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Decembre",
        }
        return mois_noms.get(self.mois, str(self.mois))

    def taux_recouvrement(self) -> float:
        """
        Retourne le taux de recouvrement en pourcentage.
        CA encaisse / CA facture * 100
        """
        if not self.ca_facture:
            return 0.0
        return round(float(self.ca_encaisse / self.ca_facture * 100), 2)

    @classmethod
    def generer_snapshot_mois(cls, annee: int, mois: int):
        """
        Genere ou met a jour le snapshot d'un mois donne.
        A appeler depuis une tache periodique (ex: Celery beat).
        """
        from django.db.models import Sum, Count
        from facturations.models import Facture
        from clients.models import Client
        from prospects.models import Prospect

        factures_mois = Facture.objects.filter(
            created_at__year=annee,
            created_at__month=mois,
        )
        ca_enc = factures_mois.filter(statut="payee").aggregate(
            t=Sum("montant_ttc")
        )["t"] or 0
        ca_fac = factures_mois.aggregate(
            t=Sum("montant_ttc")
        )["t"] or 0
        nb_emises = factures_mois.count()
        nb_payees = factures_mois.filter(statut="payee").count()

        nouveaux_clients = Client.objects.filter(
            date_conversion__year=annee,
            date_conversion__month=mois,
        ).count()
        nouveaux_prospects = Prospect.objects.filter(
            created_at__year=annee,
            created_at__month=mois,
        ).count()
        impayes = Facture.objects.en_retard().aggregate(
            t=Sum("montant_ttc")
        )["t"] or 0

        snapshot, _ = cls.objects.update_or_create(
            annee=annee,
            mois=mois,
            defaults={
                "ca_encaisse":           ca_enc,
                "ca_facture":            ca_fac,
                "nb_factures_emises":    nb_emises,
                "nb_factures_payees":    nb_payees,
                "nb_nouveaux_clients":   nouveaux_clients,
                "nb_nouveaux_prospects": nouveaux_prospects,
                "montant_impayes":       impayes,
            },
        )
        return snapshot


# ─────────────────────────────────────────────────────────────
# SNAPSHOT AGENT — performance mensuelle par agent
# ─────────────────────────────────────────────────────────────

class SnapshotAgent(BaseModel):
    """
    Performance mensuelle d'un Agent de voyage.
    Genere automatiquement en meme temps que SnapshotCA.
    Consultable par le Directeur et l'Administrateur.
    """

    snapshot_ca = models.ForeignKey(
        SnapshotCA,
        on_delete=models.CASCADE,
        related_name="performances_agents",
        verbose_name="Snapshot CA du mois",
    )
    agent = models.ForeignKey(
        "users.User",
        on_delete=models.PROTECT,
        related_name="snapshots_performance",
        verbose_name="Agent de voyage",
        limit_choices_to={"role": "agent_voyage"},
        db_index=True,
    )
    ca_encaisse = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        verbose_name="CA encaisse par cet agent",
    )
    nb_factures_emises = models.PositiveIntegerField(
        default=0,
        verbose_name="Nombre de factures emises",
    )
    nb_factures_payees = models.PositiveIntegerField(
        default=0,
        verbose_name="Nombre de factures payees",
    )
    nb_clients_actifs = models.PositiveIntegerField(
        default=0,
        verbose_name="Nombre de clients actifs",
    )
    nb_devis_crees = models.PositiveIntegerField(
        default=0,
        verbose_name="Nombre de devis crees",
    )

    objects = AllObjectsManager()

    class Meta:
        verbose_name = "Snapshot performance agent"
        verbose_name_plural = "Snapshots performance agents"
        ordering = ["-snapshot_ca__annee", "-snapshot_ca__mois", "-ca_encaisse"]
        unique_together = [["snapshot_ca", "agent"]]

    def __str__(self):
        return (
            f"{self.agent.get_full_name()} — "
            f"{self.snapshot_ca.get_nom_mois()} {self.snapshot_ca.annee} : "
            f"{self.ca_encaisse} {self.snapshot_ca.devise}"
        )

    def taux_recouvrement(self) -> float:
        """Taux de recouvrement personnel de l'agent."""
        if not self.nb_factures_emises:
            return 0.0
        return round(self.nb_factures_payees / self.nb_factures_emises * 100, 2)