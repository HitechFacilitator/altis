from django.db import models
from django.utils import timezone


# ─────────────────────────────────────────────────────────────
# MANAGERS GENERIQUES
# ─────────────────────────────────────────────────────────────

class ActiveManager(models.Manager):
    """Retourne uniquement les entites actives (is_active=True)."""

    def get_queryset(self):
        return super().get_queryset().filter(is_active=True)


class AllObjectsManager(models.Manager):
    """Retourne toutes les entites, y compris inactives."""

    def get_queryset(self):
        return super().get_queryset()


# ─────────────────────────────────────────────────────────────
# MANAGER PROSPECTS
# ─────────────────────────────────────────────────────────────

class ProspectManager(ActiveManager):

    def en_retard(self):
        """Prospects avec une relance dont la date est depassee."""
        return self.get_queryset().filter(
            date_relance__lt=timezone.now().date(),
            statut__in=["nouveau", "en_suivi", "a_relancer"],
        )

    def du_jour(self):
        """Prospects a relancer aujourd'hui."""
        return self.get_queryset().filter(
            date_relance=timezone.now().date(),
        )

    def de_la_semaine(self):
        """Prospects a relancer dans les 7 prochains jours."""
        from datetime import timedelta
        today = timezone.now().date()
        end = today + timedelta(days=7)
        return self.get_queryset().filter(
            date_relance__range=[today, end],
        )

    def par_commercial(self, user):
        """Prospects assignes a un commercial specifique."""
        return self.get_queryset().filter(commercial=user)

    def nouveaux_ce_mois(self):
        """Prospects crees ce mois-ci."""
        now = timezone.now()
        return self.get_queryset().filter(
            created_at__year=now.year,
            created_at__month=now.month,
        )


# ─────────────────────────────────────────────────────────────
# MANAGER CLIENTS
# ─────────────────────────────────────────────────────────────

class ClientManager(ActiveManager):

    def vip(self):
        """Clients avec statut VIP."""
        return self.get_queryset().filter(statut="vip")

    def par_agent(self, user):
        """Clients assignes a un agent specifique."""
        return self.get_queryset().filter(agent=user)

    def nouveaux_ce_mois(self):
        """Clients convertis ce mois-ci."""
        now = timezone.now()
        return self.get_queryset().filter(
            date_conversion__year=now.year,
            date_conversion__month=now.month,
        )

    def actifs(self):
        """Clients actifs uniquement."""
        return self.get_queryset().filter(statut__in=["actif", "vip"])


# ─────────────────────────────────────────────────────────────
# MANAGER DEVIS
# ─────────────────────────────────────────────────────────────

class DevisManager(AllObjectsManager):

    def par_agent(self, user):
        return self.get_queryset().filter(agent=user)

    def acceptes(self):
        return self.get_queryset().filter(statut="accepte")

    def en_attente(self):
        return self.get_queryset().filter(statut__in=["brouillon", "envoye"])


# ─────────────────────────────────────────────────────────────
# MANAGER FACTURES
# ─────────────────────────────────────────────────────────────

class FactureManager(ActiveManager):

    def soumises(self):
        """Factures en attente de validation par le Directeur."""
        return self.get_queryset().filter(statut="soumise")

    def validees(self):
        """Factures validees par le Directeur."""
        return self.get_queryset().filter(statut="validee")

    def rejetees(self):
        """Factures rejetees a corriger."""
        return self.get_queryset().filter(statut="rejetee")

    def payees(self):
        """Factures entierement payees."""
        return self.get_queryset().filter(statut="payee")

    def en_retard(self):
        """Factures dont l'echeance est depassee et non payees."""
        return self.get_queryset().filter(
            statut__in=["validee", "soumise"],
            date_echeance__lt=timezone.now().date(),
        )

    def par_agent(self, user):
        """Factures creees par un agent specifique."""
        return self.get_queryset().filter(agent=user)

    def par_client(self, client):
        """Factures d'un client specifique."""
        return self.get_queryset().filter(client=client)

    def ca_encaisse(self):
        """CA total encaisse — somme des factures PAYEE."""
        from django.db.models import Sum
        result = self.get_queryset().filter(
            statut="payee"
        ).aggregate(total=Sum("montant_ttc"))
        return result["total"] or 0

    def ca_encaisse_par_periode(self, date_debut, date_fin):
        """CA encaisse entre deux dates."""
        from django.db.models import Sum
        result = self.get_queryset().filter(
            statut="payee",
            updated_at__date__range=[date_debut, date_fin],
        ).aggregate(total=Sum("montant_ttc"))
        return result["total"] or 0

    def ca_encaisse_annee(self, annee=None):
        """CA encaisse pour une annee donnee."""
        from django.db.models import Sum
        if annee is None:
            annee = timezone.now().year
        result = self.get_queryset().filter(
            statut="payee",
            updated_at__year=annee,
        ).aggregate(total=Sum("montant_ttc"))
        return result["total"] or 0

    def ca_encaisse_mois(self, annee=None, mois=None):
        """CA encaisse pour un mois donne."""
        from django.db.models import Sum
        now = timezone.now()
        if annee is None:
            annee = now.year
        if mois is None:
            mois = now.month
        result = self.get_queryset().filter(
            statut="payee",
            updated_at__year=annee,
            updated_at__month=mois,
        ).aggregate(total=Sum("montant_ttc"))
        return result["total"] or 0

    def ca_par_agent(self, annee=None):
        """CA encaisse groupe par agent."""
        from django.db.models import Sum, Count
        if annee is None:
            annee = timezone.now().year
        return (
            self.get_queryset()
            .filter(statut="payee", updated_at__year=annee)
            .values("agent__first_name", "agent__last_name", "agent__id")
            .annotate(
                total_ca=Sum("montant_ttc"),
                nb_factures=Count("id"),
            )
            .order_by("-total_ca")
        )

    def total_impayes(self):
        """Montant total des factures en retard."""
        from django.db.models import Sum
        result = self.en_retard().aggregate(total=Sum("montant_ttc"))
        return result["total"] or 0