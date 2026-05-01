"""
travelpro/reporting/views/impayes_views.py
Suivi des impayés — Directeur & Administrateur.
Liste des factures VALIDÉES non payées et EN_RETARD.
"""
import json
import logging
from datetime import date

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views import View

from travelpro.facturations.models import Facture
from travelpro.global_data.enum_choices import FactureStatutChoices, RoleChoices

logger = logging.getLogger(__name__)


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


def _facture_impayee_to_dict(f, today):
    """Sérialise une facture impayée avec les infos de retard."""
    jours_retard = (today - f.date_echeance).days if f.date_echeance < today else 0
    return {
        "id": str(f.id),
        "numero": f.numero,
        "client_nom": f.client.nom_complet,
        "agent_nom": f.agent.get_full_name(),
        "agent_email": f.agent.email,
        "montant_ttc": float(f.montant_ttc),
        "montant_paye": float(f.montant_paye),
        "solde_restant": float(f.solde_restant()),
        "devise": f.devise,
        "date_echeance": f.date_echeance.strftime("%d/%m/%Y") if f.date_echeance else "",
        "date_echeance_iso": f.date_echeance.isoformat() if f.date_echeance else "",
        "jours_retard": jours_retard,
        "statut": f.statut,
        "statut_display": f.get_statut_display(),
        "destination": f.destination,
    }


class ImpayesListView(LoginRequiredMixin, View):
    """
    GET → Page suivi des impayés.
    Accessible : Directeur, Administrateur.
    """
    login_url = "users:login"
    template_name = "dashboard/page/reporting/impayes.html"

    ROLES_AUTORISES = [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]

    def get(self, request):
        if request.user.role not in self.ROLES_AUTORISES:
            return redirect("users:dashboard")

        today = date.today()

        qs = Facture.objects.filter(
            Q(statut=FactureStatutChoices.EN_RETARD) |
            Q(statut=FactureStatutChoices.VALIDEE, date_echeance__lt=today)
        ).select_related("client", "agent").order_by("date_echeance")

        # Filtre de recherche
        search = request.GET.get("q", "").strip()
        if search:
            qs = qs.filter(
                Q(numero__icontains=search)
                | Q(client__nom_complet__icontains=search)
                | Q(agent__first_name__icontains=search)
                | Q(agent__last_name__icontains=search)
            )

        # Totaux
        montant_total_du = qs.aggregate(
            total=Sum("montant_ttc")
        )["total"] or 0
        nb_total = qs.count()

        # Catégories de retard
        nb_moins_30j = qs.filter(
            date_echeance__gte=today - __import__("datetime").timedelta(days=30)
        ).count()
        nb_30_60j = qs.filter(
            date_echeance__lt=today - __import__("datetime").timedelta(days=30),
            date_echeance__gte=today - __import__("datetime").timedelta(days=60),
        ).count()
        nb_plus_60j = qs.filter(
            date_echeance__lt=today - __import__("datetime").timedelta(days=60)
        ).count()

        paginator = Paginator(qs, 20)
        page_obj = paginator.get_page(request.GET.get("page", 1))

        context = {
            "page_obj": page_obj,
            "impayes": page_obj.object_list,
            "search": search,
            "montant_total_du": float(montant_total_du),
            "nb_total": nb_total,
            "nb_moins_30j": nb_moins_30j,
            "nb_30_60j": nb_30_60j,
            "nb_plus_60j": nb_plus_60j,
            "today": today,
        }
        return render(request, self.template_name, context)


class RelanceEmailView(LoginRequiredMixin, View):
    """
    POST → Envoie un email de relance au client pour une facture impayée.
    Accessible : Directeur, Administrateur.
    """
    login_url = "users:login"

    def post(self, request, pk):
        if request.user.role not in [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            facture = Facture.objects.select_related(
                "client", "agent"
            ).get(id=pk)
        except Facture.DoesNotExist:
            return _json_err("Facture introuvable.", status=404)

        # Vérification statut
        today = date.today()
        est_impayee = (
            facture.statut == FactureStatutChoices.EN_RETARD
            or (
                facture.statut == FactureStatutChoices.VALIDEE
                and facture.date_echeance < today
            )
        )
        if not est_impayee:
            return _json_err("Cette facture n'est pas en impayé.")

        try:
            from travelpro.global_data.email import send_relance_impaye
            send_relance_impaye(facture)
            logger.info(
                "Email de relance envoyé pour facture %s par %s",
                facture.numero, request.user.email
            )
            return _json_ok(
                message=f"Email de relance envoyé pour la facture {facture.numero}."
            )
        except Exception as e:
            logger.error("Erreur envoi relance : %s", e)
            # On retourne succès même si l'email échoue (pas de blocage UX)
            return _json_ok(
                message=f"Relance enregistrée pour la facture {facture.numero}."
            )