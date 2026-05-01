"""
travelpro/reporting/views/export_views.py
Export CSV des données financières — Directeur & Administrateur.
"""
import csv
import logging
from datetime import date
from decimal import Decimal

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum, Q
from django.http import HttpResponse, JsonResponse
from django.views import View

from travelpro.facturations.models import Facture
from travelpro.global_data.enum_choices import FactureStatutChoices, RoleChoices

logger = logging.getLogger(__name__)


def _json_err(message="Erreur", status=400):
    return JsonResponse({"success": False, "message": message}, status=status)


class ExportCACSVView(LoginRequiredMixin, View):
    """
    GET → Export CSV du CA mensuel ou annuel.
    Accessible : Directeur, Administrateur.
    """
    login_url = "users:login"

    def get(self, request):
        if request.user.role not in [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        today = date.today()
        annee = int(request.GET.get("annee", today.year))
        mois_param = request.GET.get("mois", "")
        mois = int(mois_param) if mois_param else None

        qs = Facture.objects.select_related(
            "client", "agent", "validee_par"
        ).exclude(statut=FactureStatutChoices.ANNULEE)

        if mois:
            qs = qs.filter(created_at__year=annee, created_at__month=mois)
            periode = f"{annee}-{str(mois).zfill(2)}"
        else:
            qs = qs.filter(created_at__year=annee)
            periode = str(annee)

        nom_fichier = f"rapport_ca_travelpro_{periode}.csv"
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{nom_fichier}"'

        # BOM UTF-8 pour Excel
        response.write("\ufeff")

        writer = csv.writer(response, delimiter=";")

        # En-tête
        writer.writerow([
            "Numéro Facture",
            "Date Émission",
            "Date Échéance",
            "Client",
            "Agent de Voyage",
            "Destination",
            "Montant HT",
            "TVA (%)",
            "Montant TTC",
            "Montant Payé",
            "Solde Restant",
            "Statut",
            "Validée Par",
            "Devise",
        ])

        # Données
        for facture in qs.order_by("-created_at"):
            writer.writerow([
                facture.numero,
                facture.date_emission.strftime("%d/%m/%Y") if facture.date_emission else "",
                facture.date_echeance.strftime("%d/%m/%Y") if facture.date_echeance else "",
                facture.client.nom_complet,
                facture.agent.get_full_name(),
                facture.destination,
                str(facture.montant_ht).replace(".", ","),
                str(facture.taux_tva).replace(".", ","),
                str(facture.montant_ttc).replace(".", ","),
                str(facture.montant_paye).replace(".", ","),
                str(facture.solde_restant()).replace(".", ","),
                facture.get_statut_display(),
                facture.validee_par.get_full_name() if facture.validee_par else "",
                facture.devise,
            ])

        logger.info(
            "Export CSV CA %s généré par %s", periode, request.user.email
        )
        return response


class ExportAgentsCSVView(LoginRequiredMixin, View):
    """
    GET → Export CSV des performances par agent.
    Accessible : Directeur, Administrateur.
    """
    login_url = "users:login"

    def get(self, request):
        if request.user.role not in [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        today = date.today()
        annee = int(request.GET.get("annee", today.year))
        mois_param = request.GET.get("mois", "")
        mois = int(mois_param) if mois_param else None

        try:
            from travelpro.users.models import User
        except ImportError:
            from django.contrib.auth import get_user_model
            User = get_user_model()

        agents = User.objects.filter(
            role=RoleChoices.AGENT_VOYAGE,
        ).order_by("last_name")

        periode = f"{annee}-{str(mois).zfill(2)}" if mois else str(annee)
        nom_fichier = f"performance_agents_travelpro_{periode}.csv"
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{nom_fichier}"'
        response.write("\ufeff")

        writer = csv.writer(response, delimiter=";")
        writer.writerow([
            "Agent",
            "Email",
            "Factures Émises",
            "Factures Validées",
            "Factures Payées",
            "Montant Facturé (TTC)",
            "CA Encaissé",
            "Solde En Attente",
            "Taux de Recouvrement (%)",
        ])

        for agent in agents:
            qs = Facture.objects.filter(agent=agent)
            if mois:
                qs = qs.filter(created_at__year=annee, created_at__month=mois)
            else:
                qs = qs.filter(created_at__year=annee)

            nb_emises = qs.count()
            nb_validees = qs.filter(
                statut__in=[FactureStatutChoices.VALIDEE, FactureStatutChoices.PAYEE]
            ).count()
            nb_payees = qs.filter(statut=FactureStatutChoices.PAYEE).count()

            montant_facture = qs.exclude(
                statut=FactureStatutChoices.ANNULEE
            ).aggregate(total=Sum("montant_ttc"))["total"] or Decimal("0")

            ca_encaisse = qs.filter(
                statut=FactureStatutChoices.PAYEE
            ).aggregate(total=Sum("montant_ttc"))["total"] or Decimal("0")

            solde_attente = montant_facture - ca_encaisse
            taux = round(float(ca_encaisse / montant_facture * 100), 1) if montant_facture else 0.0

            writer.writerow([
                agent.get_full_name(),
                agent.email,
                nb_emises,
                nb_validees,
                nb_payees,
                str(montant_facture).replace(".", ","),
                str(ca_encaisse).replace(".", ","),
                str(solde_attente).replace(".", ","),
                str(taux).replace(".", ","),
            ])

        logger.info(
            "Export CSV agents %s généré par %s", periode, request.user.email
        )
        return response


class ExportImpayesCSVView(LoginRequiredMixin, View):
    """
    GET → Export CSV des impayés.
    Accessible : Directeur, Administrateur.
    """
    login_url = "users:login"

    def get(self, request):
        if request.user.role not in [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        today = date.today()
        qs = Facture.objects.filter(
            Q(statut=FactureStatutChoices.EN_RETARD) |
            Q(statut=FactureStatutChoices.VALIDEE, date_echeance__lt=today)
        ).select_related("client", "agent").order_by("date_echeance")

        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="impayes_travelpro_{today}.csv"'
        response.write("\ufeff")

        writer = csv.writer(response, delimiter=";")
        writer.writerow([
            "Numéro Facture",
            "Client",
            "Agent",
            "Destination",
            "Montant TTC",
            "Montant Payé",
            "Solde Dû",
            "Date Échéance",
            "Jours de Retard",
            "Statut",
            "Devise",
        ])

        for f in qs:
            jours = (today - f.date_echeance).days if f.date_echeance < today else 0
            writer.writerow([
                f.numero,
                f.client.nom_complet,
                f.agent.get_full_name(),
                f.destination,
                str(f.montant_ttc).replace(".", ","),
                str(f.montant_paye).replace(".", ","),
                str(f.solde_restant()).replace(".", ","),
                f.date_echeance.strftime("%d/%m/%Y") if f.date_echeance else "",
                jours,
                f.get_statut_display(),
                f.devise,
            ])

        return response