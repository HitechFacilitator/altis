"""
travelpro/reporting/views/agent_views.py
CA par agent — Directeur & Administrateur.
Tableau de performance mensuelle et filtrage par période.
"""
import json
from datetime import date
from decimal import Decimal

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum, Count, Q
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views import View

from travelpro.facturations.models import Facture
from travelpro.clients.models import Client
from travelpro.reporting.models import SnapshotAgent, SnapshotCA
from travelpro.global_data.enum_choices import FactureStatutChoices, RoleChoices

try:
    from travelpro.users.models import User
except ImportError:
    from django.contrib.auth import get_user_model
    User = get_user_model()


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


def _get_performance_agents(annee=None, mois=None):
    """
    Calcule la performance de chaque agent de voyage.
    Si annee/mois fournis : filtrage mensuel.
    Sinon : période globale (année en cours).
    """
    today = date.today()
    annee = annee or today.year

    agents = User.objects.filter(
        role=RoleChoices.AGENT_VOYAGE,
        is_active=True,
    ).order_by("last_name", "first_name")

    resultats = []

    for agent in agents:
        qs_base = Facture.objects.filter(agent=agent)

        if mois:
            qs_base = qs_base.filter(
                created_at__year=annee,
                created_at__month=mois,
            )
        else:
            qs_base = qs_base.filter(created_at__year=annee)

        nb_emises = qs_base.count()
        nb_validees = qs_base.filter(
            statut__in=[
                FactureStatutChoices.VALIDEE,
                FactureStatutChoices.PAYEE,
            ]
        ).count()
        nb_payees = qs_base.filter(statut=FactureStatutChoices.PAYEE).count()

        montant_facture = qs_base.exclude(
            statut=FactureStatutChoices.ANNULEE
        ).aggregate(total=Sum("montant_ttc"))["total"] or Decimal("0")

        ca_encaisse = qs_base.filter(
            statut=FactureStatutChoices.PAYEE
        ).aggregate(total=Sum("montant_ttc"))["total"] or Decimal("0")

        # Clients actifs de l'agent
        nb_clients = Client.objects.filter(agent=agent).count()

        taux = round(float(ca_encaisse / montant_facture * 100), 1) if montant_facture else 0.0

        resultats.append({
            "agent_id": str(agent.id),
            "agent_nom": agent.get_full_name(),
            "agent_email": agent.email,
            "nb_factures_emises": nb_emises,
            "nb_factures_validees": nb_validees,
            "nb_factures_payees": nb_payees,
            "montant_facture": float(montant_facture),
            "ca_encaisse": float(ca_encaisse),
            "taux_recouvrement": taux,
            "nb_clients": nb_clients,
        })

    # Trier par CA encaissé décroissant
    resultats.sort(key=lambda x: x["ca_encaisse"], reverse=True)
    return resultats


class CAParAgentView(LoginRequiredMixin, View):
    """
    GET → Page CA par agent.
    Accessible : Directeur, Administrateur.
    """
    login_url = "users:login"
    template_name = "dashboard/page/reporting/ca_par_agent.html"

    ROLES_AUTORISES = [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]

    def get(self, request):
        if request.user.role not in self.ROLES_AUTORISES:
            return redirect("users:dashboard")

        today = date.today()

        # Paramètres de filtre
        annee = int(request.GET.get("annee", today.year))
        mois_param = request.GET.get("mois", "")
        mois = int(mois_param) if mois_param else None

        performances = _get_performance_agents(annee=annee, mois=mois)

        # Années disponibles pour le filtre (depuis la première facture)
        premiere_facture = Facture.objects.order_by("created_at").first()
        annee_debut = premiere_facture.created_at.year if premiere_facture else today.year
        annees_disponibles = list(range(annee_debut, today.year + 1))

        mois_noms = {
            1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril",
            5: "Mai", 6: "Juin", 7: "Juillet", 8: "Août",
            9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre",
        }

        # Totaux
        total_ca = sum(p["ca_encaisse"] for p in performances)
        total_facture = sum(p["montant_facture"] for p in performances)
        total_emises = sum(p["nb_factures_emises"] for p in performances)

        context = {
            "performances": performances,
            "performances_json": json.dumps(performances),
            "annee_selectionnee": annee,
            "mois_selectionne": mois,
            "annees_disponibles": annees_disponibles,
            "mois_noms": mois_noms,
            "total_ca": total_ca,
            "total_facture": total_facture,
            "total_emises": total_emises,
            "today": today,
        }
        return render(request, self.template_name, context)


class CAParAgentAPIView(LoginRequiredMixin, View):
    """GET → Données JSON pour filtrage dynamique."""
    login_url = "users:login"

    def get(self, request):
        if request.user.role not in [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        today = date.today()
        annee = int(request.GET.get("annee", today.year))
        mois_param = request.GET.get("mois", "")
        mois = int(mois_param) if mois_param else None

        performances = _get_performance_agents(annee=annee, mois=mois)
        return _json_ok({"performances": performances})