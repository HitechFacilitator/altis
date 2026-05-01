"""
travelpro/clients/views/client_views.py
Vues clients pour le Commercial (après conversion) et l'Agent de voyage.
Réponses JSON pour interactions modals (SPA-like).
"""
import json
import logging
from datetime import date

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views import View
from django.core.paginator import Paginator
from django.db.models import Q

from travelpro.clients.models import Client
from travelpro.prospects.models import Prospect
from travelpro.global_data.enum_choices import (
    ClientStatutChoices,
    RoleChoices,
    ProspectStatutChoices,
)

logger = logging.getLogger(__name__)


# ─── helpers JSON ─────────────────────────────────────────────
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


def _client_to_dict(c):
    """Sérialise un client pour le JSON."""
    date_naissance = ""
    if c.date_naissance:
        date_naissance = c.date_naissance.isoformat() if hasattr(c.date_naissance, "isoformat") else str(c.date_naissance)

    expiration_passeport = ""
    if c.expiration_passeport:
        expiration_passeport = c.expiration_passeport.isoformat() if hasattr(c.expiration_passeport, "isoformat") else str(c.expiration_passeport)

    date_conversion = ""
    if c.date_conversion:
        date_conversion = c.date_conversion.strftime("%d/%m/%Y") if hasattr(c.date_conversion, "strftime") else str(c.date_conversion)

    created_at = ""
    if c.created_at:
        created_at = c.created_at.strftime("%d/%m/%Y") if hasattr(c.created_at, "strftime") else str(c.created_at)

    return {
        "id": str(c.id),
        "nom_complet": c.nom_complet,
        "email": c.email,
        "telephone": c.telephone,
        "adresse": c.adresse,
        "date_naissance": date_naissance,
        "num_passeport": c.num_passeport,
        "expiration_passeport": expiration_passeport,
        "preferences_voyage": c.preferences_voyage,
        "statut": c.statut,
        "statut_display": c.get_statut_display(),
        "date_conversion": date_conversion,
        "created_at": created_at,
        "passeport_expire": c.passeport_expire(),
        "passeport_expire_bientot": c.passeport_expire_bientot(),
        "prospect_id": str(c.prospect_origine_id) if c.prospect_origine_id else "",
        "agent_nom": c.agent.get_full_name() if c.agent else "Non assigné",
    }


# ─────────────────────────────────────────────────────────────
# CLIENT LIST VIEW
# ─────────────────────────────────────────────────────────────

class ClientListView(LoginRequiredMixin, View):
    login_url = "users:login"
    template_name = "dashboard/page/client/client_manage.html"

    def get(self, request):
        user = request.user
        qs = self._get_queryset(user)

        search = request.GET.get("q", "").strip()
        statut = request.GET.get("statut", "")

        if search:
            qs = qs.filter(
                Q(nom_complet__icontains=search)
                | Q(email__icontains=search)
                | Q(telephone__icontains=search)
            )
        if statut:
            qs = qs.filter(statut=statut)

        paginator = Paginator(qs.order_by("-date_conversion"), 15)
        page_obj = paginator.get_page(request.GET.get("page", 1))

        # Liste des agents pour le modal d'assignation (Admin seulement)
        agents = []
        if user.role == RoleChoices.ADMINISTRATEUR:
            from travelpro.users.models import User
            agents = User.objects.filter(role=RoleChoices.AGENT_VOYAGE, is_active=True).order_by("last_name")

        context = {
            "page_obj": page_obj,
            "clients": page_obj.object_list,
            "search": search,
            "statut_filtre": statut,
            "statut_choices": ClientStatutChoices.choices,
            "total": qs.count(),
            "agents": agents,
        }
        return render(request, self.template_name, context)

    def _get_queryset(self, user):
        if user.role == RoleChoices.COMMERCIAL:
            return Client.objects.filter(
                prospect_origine__commercial=user
            ).select_related("agent", "prospect_origine")
        elif user.role == RoleChoices.AGENT_VOYAGE:
            return Client.objects.filter(
                agent=user
            ).select_related("agent", "prospect_origine")
        elif user.role == RoleChoices.ADMINISTRATEUR:
            return Client.objects.all().select_related("agent", "prospect_origine")
        return Client.objects.none()


# ─────────────────────────────────────────────────────────────
# CLIENT DETAIL VIEW
# ─────────────────────────────────────────────────────────────

class ClientDetailView(LoginRequiredMixin, View):
    login_url = "users:login"

    def get(self, request, pk):
        client = self._get_client(request.user, pk)
        if client is None:
            return _json_err("Client introuvable.", status=404)

        voyages = list(
            client.voyages.order_by("-date_depart").values(
                "id", "destination", "date_depart", "date_retour",
                "nb_voyageurs", "prestations"
            )
        )
        for v in voyages:
            v["date_depart"] = v["date_depart"].strftime("%d/%m/%Y") if v["date_depart"] else ""
            v["date_retour"] = v["date_retour"].strftime("%d/%m/%Y") if v["date_retour"] else ""
            v["id"] = str(v["id"])

        return _json_ok({
            "client": _client_to_dict(client),
            "voyages": voyages,
        })

    def _get_client(self, user, pk):
        try:
            qs = Client.objects.all()
            if user.role == RoleChoices.COMMERCIAL:
                qs = qs.filter(prospect_origine__commercial=user)
            elif user.role == RoleChoices.AGENT_VOYAGE:
                qs = qs.filter(agent=user)
            return qs.get(id=pk)
        except Client.DoesNotExist:
            return None


# ─────────────────────────────────────────────────────────────
# CLIENT UPDATE VIEW
# ─────────────────────────────────────────────────────────────

class ClientUpdateView(LoginRequiredMixin, View):
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role not in [RoleChoices.AGENT_VOYAGE, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            data = request.POST

        try:
            qs = Client.objects.all()
            if user.role == RoleChoices.AGENT_VOYAGE:
                qs = qs.filter(agent=user)
            client = qs.get(id=pk)
        except Client.DoesNotExist:
            return _json_err("Client introuvable.", status=404)

        errors = self._validate(data)
        if errors:
            return _json_err("Données invalides.", errors=errors)

        client.adresse = data.get("adresse", client.adresse).strip()
        client.date_naissance = data.get("date_naissance") or None
        client.num_passeport = data.get("num_passeport", client.num_passeport).strip()
        client.expiration_passeport = data.get("expiration_passeport") or None
        client.preferences_voyage = data.get("preferences_voyage", client.preferences_voyage).strip()
        client.statut = data.get("statut", client.statut)
        client.save()

        logger.info("Client mis à jour : %s par %s", client.nom_complet, user.email)
        return _json_ok(
            {"client": _client_to_dict(client)},
            message=f"Client « {client.nom_complet} » mis à jour."
        )

    def _validate(self, data):
        errors = {}
        exp = data.get("expiration_passeport")
        if exp:
            try:
                from datetime import datetime
                datetime.strptime(exp, "%Y-%m-%d")
            except ValueError:
                errors["expiration_passeport"] = "Format de date invalide (AAAA-MM-JJ)."
        return errors


# ─────────────────────────────────────────────────────────────
# CLIENT ASSIGN AGENT VIEW  (Admin uniquement)
# ─────────────────────────────────────────────────────────────

class ClientAssignAgentView(LoginRequiredMixin, View):
    """
    POST → assigne (ou désassigne) un agent de voyage à un client.
    Accessible uniquement à l'Administrateur.
    """
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role != RoleChoices.ADMINISTRATEUR:
            return _json_err("Permission refusée.", status=403)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            data = request.POST

        try:
            client = Client.objects.get(id=pk)
        except Client.DoesNotExist:
            return _json_err("Client introuvable.", status=404)

        agent_id = data.get("agent_id", "").strip()

        if agent_id:
            from travelpro.users.models import User
            try:
                agent = User.objects.get(id=agent_id, role=RoleChoices.AGENT_VOYAGE, is_active=True)
                client.agent = agent
                msg = f"Agent « {agent.get_full_name()} » assigné à {client.nom_complet}."
            except User.DoesNotExist:
                return _json_err("Agent introuvable.", status=404)
        else:
            client.agent = None
            msg = f"Agent retiré pour {client.nom_complet}."

        client.save(update_fields=["agent", "updated_at"])
        logger.info("Agent assigné : %s → %s par %s", client.nom_complet, agent_id or "None", user.email)

        return _json_ok({"client": _client_to_dict(client)}, message=msg)


# ─────────────────────────────────────────────────────────────
# CLIENT ARCHIVE VIEW  (Admin uniquement)
# ─────────────────────────────────────────────────────────────

class ClientArchiveView(LoginRequiredMixin, View):
    """
    POST → soft-delete (is_active=False) d'un client.
    Accessible uniquement à l'Administrateur.
    """
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role != RoleChoices.ADMINISTRATEUR:
            return _json_err("Permission refusée.", status=403)

        try:
            client = Client.objects.get(id=pk)
        except Client.DoesNotExist:
            return _json_err("Client introuvable.", status=404)

        nom = client.nom_complet
        client.soft_delete()  # méthode héritée de BaseModel
        logger.info("Client archivé : %s par %s", nom, user.email)
        return _json_ok(message=f"Client « {nom} » archivé.")