"""
travelpro/reporting/views/dashboard_views.py
Dashboard financier — Directeur & Administrateur uniquement.
Vue centralisée : KPIs temps réel, CA mensuel, évolution 12 mois.
"""
import json
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum, Count, Q, Avg
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views import View
from django.utils import timezone

from travelpro.facturations.models import Facture, Paiement
from travelpro.clients.models import Client
from travelpro.prospects.models import Prospect
from travelpro.reporting.models import SnapshotCA, SnapshotAgent
from travelpro.global_data.enum_choices import (
    FactureStatutChoices,
    RoleChoices,
)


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


def _get_ca_mois(annee, mois):
    """CA encaissé (factures PAYEE) pour un mois donné."""
    return Facture.objects.filter(
        statut=FactureStatutChoices.PAYEE,
        updated_at__year=annee,
        updated_at__month=mois,
    ).aggregate(total=Sum("montant_ttc"))["total"] or Decimal("0")


def _get_evolution_12_mois():
    """Retourne les données CA des 12 derniers mois."""
    today = date.today()
    mois_data = []

    for i in range(11, -1, -1):
        # Calculer le mois i mois en arrière
        if today.month - i <= 0:
            annee = today.year - 1
            mois = today.month - i + 12
        else:
            annee = today.year
            mois = today.month - i

        # D'abord chercher le snapshot existant
        snapshot = SnapshotCA.objects.filter(annee=annee, mois=mois).first()

        if snapshot:
            ca_enc = float(snapshot.ca_encaisse)
            ca_fac = float(snapshot.ca_facture)
        else:
            # Calculer à la volée si pas de snapshot
            factures_mois = Facture.objects.filter(
                created_at__year=annee,
                created_at__month=mois,
            )
            ca_enc = float(
                factures_mois.filter(statut=FactureStatutChoices.PAYEE)
                .aggregate(t=Sum("montant_ttc"))["t"] or 0
            )
            ca_fac = float(
                factures_mois.aggregate(t=Sum("montant_ttc"))["t"] or 0
            )

        mois_noms = {
            1: "Jan", 2: "Fév", 3: "Mar", 4: "Avr",
            5: "Mai", 6: "Juin", 7: "Juil", 8: "Août",
            9: "Sep", 10: "Oct", 11: "Nov", 12: "Déc",
        }
        mois_data.append({
            "label": f"{mois_noms[mois]} {str(annee)[2:]}",
            "annee": annee,
            "mois": mois,
            "ca_encaisse": ca_enc,
            "ca_facture": ca_fac,
        })

    return mois_data


def _get_kpis_temps_reel():
    """Calcule les KPIs en temps réel."""
    today = date.today()
    annee = today.year
    mois = today.month

    # CA mois en cours (factures PAYEE)
    ca_mois = Facture.objects.filter(
        statut=FactureStatutChoices.PAYEE,
        updated_at__year=annee,
        updated_at__month=mois,
    ).aggregate(total=Sum("montant_ttc"))["total"] or Decimal("0")

    # CA année en cours
    ca_annee = Facture.objects.filter(
        statut=FactureStatutChoices.PAYEE,
        updated_at__year=annee,
    ).aggregate(total=Sum("montant_ttc"))["total"] or Decimal("0")

    # Factures en attente de validation
    nb_soumises = Facture.objects.filter(
        statut=FactureStatutChoices.SOUMISE
    ).count()
    montant_soumises = Facture.objects.filter(
        statut=FactureStatutChoices.SOUMISE
    ).aggregate(total=Sum("montant_ttc"))["total"] or Decimal("0")

    # Factures validées non payées
    nb_validees_non_payees = Facture.objects.filter(
        statut=FactureStatutChoices.VALIDEE
    ).count()
    montant_validees_non_payees = Facture.objects.filter(
        statut=FactureStatutChoices.VALIDEE
    ).aggregate(total=Sum("montant_ttc"))["total"] or Decimal("0")

    # Impayés en retard (EN_RETARD + VALIDEE avec echéance dépassée)
    impayes = Facture.objects.filter(
        statut__in=[FactureStatutChoices.EN_RETARD, FactureStatutChoices.VALIDEE],
        date_echeance__lt=today,
    )
    nb_impayes = impayes.count()
    montant_impayes = impayes.aggregate(
        total=Sum("montant_ttc")
    )["total"] or Decimal("0")

    # Nouveaux clients du mois
    nb_nouveaux_clients = Client.objects.filter(
        date_conversion__year=annee,
        date_conversion__month=mois,
    ).count()

    # Nouveaux prospects du mois
    nb_nouveaux_prospects = Prospect.objects.filter(
        created_at__year=annee,
        created_at__month=mois,
    ).count()

    # Taux de recouvrement global (toutes périodes)
    total_facture = Facture.objects.exclude(
        statut=FactureStatutChoices.ANNULEE
    ).aggregate(total=Sum("montant_ttc"))["total"] or Decimal("1")
    total_encaisse = Facture.objects.filter(
        statut=FactureStatutChoices.PAYEE
    ).aggregate(total=Sum("montant_ttc"))["total"] or Decimal("0")
    taux_recouvrement = round(float(total_encaisse / total_facture * 100), 1)

    return {
        "ca_mois": float(ca_mois),
        "ca_annee": float(ca_annee),
        "nb_soumises": nb_soumises,
        "montant_soumises": float(montant_soumises),
        "nb_validees_non_payees": nb_validees_non_payees,
        "montant_validees_non_payees": float(montant_validees_non_payees),
        "nb_impayes": nb_impayes,
        "montant_impayes": float(montant_impayes),
        "nb_nouveaux_clients": nb_nouveaux_clients,
        "nb_nouveaux_prospects": nb_nouveaux_prospects,
        "taux_recouvrement": taux_recouvrement,
    }


class DashboardFinancierView(LoginRequiredMixin, View):
    """
    GET → Page principale du dashboard financier.
    Accessible : Directeur, Administrateur.
    """
    login_url = "users:login"
    template_name = "dashboard/page/reporting/dashboard_financier.html"

    ROLES_AUTORISES = [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]

    def get(self, request):
        user = request.user
        if user.role not in self.ROLES_AUTORISES:
            return redirect("users:dashboard")

        kpis = _get_kpis_temps_reel()
        evolution = _get_evolution_12_mois()

        context = {
            "kpis": kpis,
            "evolution_json": json.dumps(evolution),
            "today": date.today(),
            "mois_courant": date.today().strftime("%B %Y"),
        }
        return render(request, self.template_name, context)


class DashboardKPIsAPIView(LoginRequiredMixin, View):
    """
    GET → KPIs en temps réel (JSON).
    Utilisé pour le rafraîchissement automatique via JS.
    """
    login_url = "users:login"

    def get(self, request):
        if request.user.role not in [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        kpis = _get_kpis_temps_reel()
        evolution = _get_evolution_12_mois()
        return _json_ok({
            "kpis": kpis,
            "evolution": evolution,
        })