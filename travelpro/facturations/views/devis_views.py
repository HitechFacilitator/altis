"""
travelpro/facturations/views/devis_views.py
CRUD Devis — Agent de voyage uniquement (+ Admin en lecture).
"""
from decimal import Decimal, InvalidOperation
import json
import logging
from datetime import date
from django.db.models import Exists, OuterRef

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import render
from django.views import View
from django.core.paginator import Paginator
from django.db.models import Q

from travelpro.facturations.models import Devis
from travelpro.clients.models import Client
from travelpro.global_data.enum_choices import (
    DevisStatutChoices,
    RoleChoices,
)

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


def _parse_date(value):
    """
    Convertit une string ISO (YYYY-MM-DD) en objet date.
    Retourne None si la valeur est vide ou invalide.
    """
    if not value:
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None


def _parse_decimal(value, default="0"):
    """
    Convertit une valeur en Decimal de façon sûre.
    """
    try:
        return Decimal(str(value)) if value not in (None, "") else Decimal(default)
    except (InvalidOperation, TypeError):
        return Decimal(default)

 
def _devis_to_dict(d):
    # Vérifie si ce devis a déjà généré une facture
    # (suppose que Facture a un champ ForeignKey/OneToOne 'devis_origine' vers Devis)
    from travelpro.facturations.models import Facture
    est_converti = Facture.objects.filter(devis_origine=d).exists()
 
    return {
        "id": str(d.id),
        "numero": d.numero,
        "client_id": str(d.client_id),
        "client_nom": d.client.nom_complet,
        "agent_nom": d.agent.get_full_name(),
        "destination": d.destination,
        "date_depart": d.date_depart.isoformat() if d.date_depart else "",
        "date_retour": d.date_retour.isoformat() if d.date_retour else "",
        "nb_voyageurs": d.nb_voyageurs,
        "prestations": d.prestations,
        "montant_ht": str(d.montant_ht),
        "taux_tva": str(d.taux_tva),
        "montant_ttc": str(d.montant_ttc),
        "devise": d.devise,
        "date_validite": d.date_validite.isoformat() if d.date_validite else "",
        "statut": d.statut,
        "statut_display": d.get_statut_display(),
        "est_expire": d.est_expire(),
        "est_converti": est_converti,
        "created_at": d.created_at.strftime("%d/%m/%Y") if d.created_at else "",
    }
 
class DevisListView(LoginRequiredMixin, View):
    """GET → page HTML liste des devis."""
    login_url = "users:login"
    template_name = "dashboard/page/facturation/facturation_manage.html"

    def get(self, request):
        user = request.user
        if user.role not in [RoleChoices.AGENT_VOYAGE, RoleChoices.ADMINISTRATEUR]:
            from django.shortcuts import redirect
            return redirect("users:dashboard")

        qs = self._get_queryset_with_converti(user)

        search = request.GET.get("q", "").strip()
        statut = request.GET.get("statut", "")
        if search:
            qs = qs.filter(
                Q(numero__icontains=search)
                | Q(client__nom_complet__icontains=search)
                | Q(destination__icontains=search)
            )
        if statut:
            qs = qs.filter(statut=statut)

        paginator = Paginator(qs.order_by("-created_at"), 15)
        page_obj = paginator.get_page(request.GET.get("page", 1))

        clients = self._get_clients(user)

        context = {
            "page_obj": page_obj,
            "devis_list": page_obj.object_list,
            "search": search,
            "statut_filtre": statut,
            "statut_choices": DevisStatutChoices.choices,
            "total": qs.count(),
            "clients": clients,
            "devise_defaut": "FCFA",
            "topbar_action": '''
                <button class="topbar-btn-primary" id="btnOuvrirCreer">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
                       stroke="currentColor" stroke-width="2.5">
                    <line x1="12" y1="5" x2="12" y2="19"/>
                    <line x1="5" y1="12" x2="19" y2="12"/>
                  </svg>
                  Nouveau devis
                </button>
            ''',
        }
        return render(request, self.template_name, context)

    def _get_queryset_with_converti(self, user):
        """Récupère le queryset des devis avec annotation est_converti."""
        from travelpro.facturations.models import Devis, Facture
        qs = Devis.objects.select_related("client", "agent").annotate(
            est_converti=Exists(
                Facture.objects.filter(devis_origine=OuterRef('pk'))
            )
        )
        if user.role == RoleChoices.AGENT_VOYAGE:
            return qs.filter(agent=user)
        return qs

    def _get_clients(self, user):
        """Récupère la liste des clients selon le rôle de l'utilisateur."""
        if user.role == RoleChoices.AGENT_VOYAGE:
            return Client.objects.filter(agent=user).order_by("nom_complet")
        return Client.objects.all().order_by("nom_complet")
    

class DevisDetailView(LoginRequiredMixin, View):
    """GET → données JSON d'un devis."""
    login_url = "users:login"

    def get(self, request, pk):
        devis = self._get_devis(request.user, pk)
        if devis is None:
            return _json_err("Devis introuvable.", status=404)
        return _json_ok({"devis": _devis_to_dict(devis)})

    def _get_devis(self, user, pk):
        try:
            qs = Devis.objects.select_related("client", "agent")
            if user.role == RoleChoices.AGENT_VOYAGE:
                qs = qs.filter(agent=user)
            return qs.get(id=pk)
        except Devis.DoesNotExist:
            return None


class DevisCreateView(LoginRequiredMixin, View):
    """POST → crée un devis."""
    login_url = "users:login"

    def post(self, request):
        user = request.user
        if user.role not in [RoleChoices.AGENT_VOYAGE, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return _json_err("Données invalides.")

        errors = self._validate(data)
        if errors:
            return _json_err("Données invalides.", errors=errors)

        try:
            client = Client.objects.get(id=data.get("client_id"))
        except Client.DoesNotExist:
            return _json_err("Client introuvable.", status=404)

        try:
            devis = Devis.objects.create(
                client=client,
                agent=user if user.role == RoleChoices.AGENT_VOYAGE else client.agent or user,
                destination=data.get("destination", "").strip(),
                # ✅ CORRIGÉ : conversion string → date
                date_depart=_parse_date(data.get("date_depart")),
                date_retour=_parse_date(data.get("date_retour")),
                date_validite=_parse_date(data.get("date_validite")),
                nb_voyageurs=int(data.get("nb_voyageurs", 1)),
                prestations=data.get("prestations", "").strip(),
                # ✅ CORRIGÉ : conversion string → Decimal
                montant_ht=_parse_decimal(data.get("montant_ht")),
                taux_tva=_parse_decimal(data.get("taux_tva"), default="0"),
                devise=data.get("devise", "FCFA"),
            )
            logger.info("Devis créé : %s par %s", devis.numero, user.email)
            return _json_ok(
                {"devis": _devis_to_dict(devis)},
                message=f"Devis {devis.numero} créé avec succès."
            )
        except Exception as e:
            logger.error("Erreur création devis : %s", e)
            return _json_err("Erreur lors de la création.")

    def _validate(self, data):
        errors = {}
        if not data.get("client_id"):
            errors["client_id"] = "Le client est obligatoire."
        if not data.get("destination", "").strip():
            errors["destination"] = "La destination est obligatoire."
        if not data.get("date_depart"):
            errors["date_depart"] = "La date de départ est obligatoire."
        if not data.get("date_retour"):
            errors["date_retour"] = "La date de retour est obligatoire."
        if not data.get("montant_ht"):
            errors["montant_ht"] = "Le montant HT est obligatoire."
        if not data.get("date_validite"):
            errors["date_validite"] = "La date de validité est obligatoire."
        return errors


class DevisUpdateView(LoginRequiredMixin, View):
    """POST → met à jour un devis BROUILLON."""
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role not in [RoleChoices.AGENT_VOYAGE, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return _json_err("Données invalides.")

        try:
            qs = Devis.objects.all()
            if user.role == RoleChoices.AGENT_VOYAGE:
                qs = qs.filter(agent=user)
            devis = qs.get(id=pk)
        except Devis.DoesNotExist:
            return _json_err("Devis introuvable.", status=404)

        if devis.statut not in [DevisStatutChoices.BROUILLON]:
            return _json_err("Seuls les devis BROUILLON peuvent être modifiés.")

        devis.destination = data.get("destination", devis.destination).strip()
        # ✅ CORRIGÉ : conversion string → date avec fallback sur la valeur existante
        devis.date_depart = _parse_date(data.get("date_depart")) or devis.date_depart
        devis.date_retour = _parse_date(data.get("date_retour")) or devis.date_retour
        devis.date_validite = _parse_date(data.get("date_validite")) or devis.date_validite
        devis.nb_voyageurs = int(data.get("nb_voyageurs", devis.nb_voyageurs))
        devis.prestations = data.get("prestations", devis.prestations).strip()
        # ✅ CORRIGÉ : conversion string → Decimal avec fallback sur la valeur existante
        devis.montant_ht = _parse_decimal(data.get("montant_ht")) if data.get("montant_ht") else devis.montant_ht
        devis.taux_tva = _parse_decimal(data.get("taux_tva")) if data.get("taux_tva") is not None else devis.taux_tva
        devis.devise = data.get("devise", devis.devise)
        devis.save()

        logger.info("Devis mis à jour : %s par %s", devis.numero, user.email)
        return _json_ok(
            {"devis": _devis_to_dict(devis)},
            message=f"Devis {devis.numero} mis à jour."
        )


class DevisAccepterView(LoginRequiredMixin, View):
    """POST → marque un devis comme ACCEPTE par le client."""
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role not in [RoleChoices.AGENT_VOYAGE, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            qs = Devis.objects.all()
            if user.role == RoleChoices.AGENT_VOYAGE:
                qs = qs.filter(agent=user)
            devis = qs.get(id=pk)
        except Devis.DoesNotExist:
            return _json_err("Devis introuvable.", status=404)

        if devis.statut != DevisStatutChoices.BROUILLON:
            return _json_err("Seuls les devis BROUILLON peuvent être acceptés.")

        devis.statut = DevisStatutChoices.ACCEPTE
        devis.save(update_fields=["statut", "updated_at"])
        logger.info("Devis accepté : %s par %s", devis.numero, user.email)
        return _json_ok(
            {"devis": _devis_to_dict(devis)},
            message=f"Devis {devis.numero} marqué comme accepté."
        )


class DevisRefuserView(LoginRequiredMixin, View):
    """POST → marque un devis comme REFUSE."""
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role not in [RoleChoices.AGENT_VOYAGE, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            qs = Devis.objects.all()
            if user.role == RoleChoices.AGENT_VOYAGE:
                qs = qs.filter(agent=user)
            devis = qs.get(id=pk)
        except Devis.DoesNotExist:
            return _json_err("Devis introuvable.", status=404)

        if devis.statut != DevisStatutChoices.BROUILLON:
            return _json_err("Seuls les devis BROUILLON peuvent être refusés.")

        devis.statut = DevisStatutChoices.REFUSE
        devis.save(update_fields=["statut", "updated_at"])
        logger.info("Devis refusé : %s par %s", devis.numero, user.email)
        return _json_ok(
            {"devis": _devis_to_dict(devis)},
            message=f"Devis {devis.numero} marqué comme refusé."
        )


class DevisConvertirFactureView(LoginRequiredMixin, View):
    """POST → convertit un devis ACCEPTE en facture BROUILLON."""
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role not in [RoleChoices.AGENT_VOYAGE, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            data = {}

        date_echeance = data.get("date_echeance")
        if not date_echeance:
            return _json_err(
                "La date d'échéance est obligatoire.",
                errors={"date_echeance": "Champ requis."}
            )

        # ✅ CORRIGÉ : conversion string → date pour date_echeance
        date_echeance_parsed = _parse_date(date_echeance)
        if not date_echeance_parsed:
            return _json_err(
                "Format de date invalide.",
                errors={"date_echeance": "Format attendu : YYYY-MM-DD."}
            )

        try:
            qs = Devis.objects.all()
            if user.role == RoleChoices.AGENT_VOYAGE:
                qs = qs.filter(agent=user)
            devis = qs.get(id=pk)
        except Devis.DoesNotExist:
            return _json_err("Devis introuvable.", status=404)

        try:
            facture = devis.convertir_en_facture(date_echeance=date_echeance_parsed)
            logger.info(
                "Devis %s converti en facture %s par %s",
                devis.numero, facture.numero, user.email
            )
            return _json_ok(
                {
                    "facture_id": str(facture.id),
                    "facture_numero": facture.numero,
                },
                message=f"Facture {facture.numero} créée depuis le devis {devis.numero}."
            )
        except ValueError as e:
            return _json_err(str(e))
        except Exception as e:
            logger.error("Erreur conversion devis→facture : %s", e)
            return _json_err("Erreur lors de la conversion.")