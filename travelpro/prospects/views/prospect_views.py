"""
travelpro/prospects/views/prospect_views.py
CRUD Prospects — réponses JSON pour interactions modals (SPA-like).
"""
import json
import logging
from datetime import date
from decimal import Decimal, InvalidOperation

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views import View
from django.core.paginator import Paginator
from django.db.models import Q

from travelpro.prospects.models import Prospect, NoteProspect
from travelpro.global_data.enum_choices import (
    ProspectStatutChoices,
    OrigineProspectChoices,
    TypeActionChoices,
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


def _prospect_to_dict(p):
    """Sérialise un prospect pour le JSON."""
    date_relance = ""
    if p.date_relance:
        if hasattr(p.date_relance, 'isoformat'):
            date_relance = p.date_relance.isoformat()
        else:
            date_relance = str(p.date_relance)

    created_at = ""
    if p.created_at:
        if hasattr(p.created_at, 'strftime'):
            created_at = p.created_at.strftime("%d/%m/%Y")
        else:
            created_at = str(p.created_at)

    return {
        "id": str(p.id),
        "nom_complet": p.nom_complet,
        "email": p.email,
        "telephone": p.telephone,
        "origine": p.origine,
        "origine_display": p.get_origine_display(),
        "destinations": p.destinations,
        "budget_estime": str(p.budget_estime) if p.budget_estime else "",
        "statut": p.statut,
        "statut_display": p.get_statut_display(),
        "date_relance": date_relance,
        "notes_initiales": p.notes_initiales,
        "created_at": created_at,
        "relance_en_retard": p.relance_en_retard(),
    }


class ProspectListView(LoginRequiredMixin, View):
    """
    GET  → page HTML avec la liste des prospects
    """
    login_url = "users:login"
    template_name = "dashboard/page/prospect/prospect_manage.html"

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

        paginator = Paginator(qs.order_by("-created_at"), 15)
        page_obj = paginator.get_page(request.GET.get("page", 1))

        context = {
            "page_obj": page_obj,
            "prospects": page_obj.object_list,
            "search": search,
            "statut_filtre": statut,
            "statut_choices": ProspectStatutChoices.choices,
            "origine_choices": OrigineProspectChoices.choices,
            "type_action_choices": TypeActionChoices.choices,
            "total": qs.count(),
            "agents": self._get_agents(),
            "topbar_action": '''
                <button class="topbar-btn-primary" id="btnOuvrirCreer">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
                    stroke="currentColor" stroke-width="2.5">
                    <line x1="12" y1="5" x2="12" y2="19"/>
                    <line x1="5" y1="12" x2="19" y2="12"/>
                </svg>
                Nouveau prospect
                </button>
        ''',
        }
        return render(request, self.template_name, context)

    def _get_queryset(self, user):
        if user.role == RoleChoices.COMMERCIAL:
            return Prospect.objects.filter(commercial=user)
        elif user.role == RoleChoices.ADMINISTRATEUR:
            return Prospect.objects.all()
        return Prospect.objects.none()

    def _get_agents(self):
        from travelpro.users.models import User
        return User.objects.filter(
            role=RoleChoices.AGENT_VOYAGE,
            is_active=True
        ).order_by("last_name", "first_name")


class ProspectCreateView(LoginRequiredMixin, View):
    """
    POST → crée un prospect, répond JSON
    """
    login_url = "users:login"

    def post(self, request):
        user = request.user
        if user.role not in [RoleChoices.COMMERCIAL, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            data = request.POST

        errors = self._validate(data)
        if errors:
            return _json_err("Données invalides.", errors=errors)

        try:
            prospect = Prospect.objects.create(
                nom_complet=data.get("nom_complet", "").strip(),
                email=data.get("email", "").strip().lower(),
                telephone=data.get("telephone", "").strip(),
                origine=data.get("origine", OrigineProspectChoices.AUTRE),
                destinations=data.get("destinations", "").strip(),
                # ✅ CORRIGÉ : conversion string → Decimal
                budget_estime=_parse_decimal(data.get("budget_estime")) if data.get("budget_estime") else None,
                statut=data.get("statut", ProspectStatutChoices.NOUVEAU),
                # ✅ CORRIGÉ : conversion string → date
                date_relance=_parse_date(data.get("date_relance")),
                commercial=user if user.role == RoleChoices.COMMERCIAL else self._get_commercial(data),
                notes_initiales=data.get("notes_initiales", "").strip(),
            )
            logger.info("Prospect créé : %s par %s", prospect.nom_complet, user.email)
            return _json_ok(
                {"prospect": _prospect_to_dict(prospect)},
                message=f"Prospect « {prospect.nom_complet} » créé avec succès."
            )
        except Exception as e:
            logger.error("Erreur création prospect : %s", e)
            return _json_err("Erreur lors de la création. Veuillez réessayer.")

    def _validate(self, data):
        errors = {}
        if not data.get("nom_complet", "").strip():
            errors["nom_complet"] = "Le nom complet est obligatoire."
        if not data.get("email", "").strip():
            errors["email"] = "L'email est obligatoire."
        return errors

    def _get_commercial(self, data):
        from travelpro.users.models import User
        commercial_id = data.get("commercial_id")
        if commercial_id:
            return get_object_or_404(User, id=commercial_id, role=RoleChoices.COMMERCIAL)
        raise ValueError("Commercial non spécifié.")


class ProspectDetailView(LoginRequiredMixin, View):
    """
    GET → données JSON d'un prospect (pour remplir le modal édition)
    """
    login_url = "users:login"

    def get(self, request, pk):
        prospect = self._get_prospect(request.user, pk)
        if prospect is None:
            return _json_err("Prospect introuvable.", status=404)

        notes = list(prospect.notes.order_by("-created_at").values(
            "id", "contenu", "type_action", "created_at",
            "auteur__first_name", "auteur__last_name"
        ))
        for n in notes:
            n["created_at"] = n["created_at"].strftime("%d/%m/%Y %H:%M")
            n["auteur_nom"] = f"{n.pop('auteur__first_name')} {n.pop('auteur__last_name')}"

        return _json_ok({
            "prospect": _prospect_to_dict(prospect),
            "notes": notes,
        })

    def _get_prospect(self, user, pk):
        try:
            qs = Prospect.objects.all()
            if user.role == RoleChoices.COMMERCIAL:
                qs = qs.filter(commercial=user)
            return qs.get(id=pk)
        except Prospect.DoesNotExist:
            return None


class ProspectUpdateView(LoginRequiredMixin, View):
    """
    PUT/PATCH → met à jour un prospect, répond JSON
    """
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role not in [RoleChoices.COMMERCIAL, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            data = request.POST

        try:
            qs = Prospect.objects.all()
            if user.role == RoleChoices.COMMERCIAL:
                qs = qs.filter(commercial=user)
            prospect = qs.get(id=pk)
        except Prospect.DoesNotExist:
            return _json_err("Prospect introuvable.", status=404)

        errors = self._validate(data)
        if errors:
            return _json_err("Données invalides.", errors=errors)

        prospect.nom_complet = data.get("nom_complet", prospect.nom_complet).strip()
        prospect.email = data.get("email", prospect.email).strip().lower()
        prospect.telephone = data.get("telephone", prospect.telephone).strip()
        prospect.origine = data.get("origine", prospect.origine)
        prospect.destinations = data.get("destinations", prospect.destinations).strip()
        # ✅ CORRIGÉ : conversion string → Decimal avec fallback sur la valeur existante
        prospect.budget_estime = _parse_decimal(data.get("budget_estime")) if data.get("budget_estime") else None
        prospect.statut = data.get("statut", prospect.statut)
        # ✅ CORRIGÉ : conversion string → date avec fallback sur la valeur existante
        prospect.date_relance = _parse_date(data.get("date_relance")) or prospect.date_relance
        prospect.notes_initiales = data.get("notes_initiales", prospect.notes_initiales).strip()

        prospect.save()
        logger.info("Prospect mis à jour : %s par %s", prospect.nom_complet, user.email)
        return _json_ok(
            {"prospect": _prospect_to_dict(prospect)},
            message=f"Prospect « {prospect.nom_complet} » mis à jour."
        )

    def _validate(self, data):
        errors = {}
        if not data.get("nom_complet", "").strip():
            errors["nom_complet"] = "Le nom complet est obligatoire."
        if not data.get("email", "").strip():
            errors["email"] = "L'email est obligatoire."
        return errors


class ProspectDeleteView(LoginRequiredMixin, View):
    """
    DELETE → suppression soft (is_active=False), répond JSON
    """
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role not in [RoleChoices.COMMERCIAL, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            qs = Prospect.objects.all()
            if user.role == RoleChoices.COMMERCIAL:
                qs = qs.filter(commercial=user)
            prospect = qs.get(id=pk)
        except Prospect.DoesNotExist:
            return _json_err("Prospect introuvable.", status=404)

        nom = prospect.nom_complet
        prospect.soft_delete()
        logger.info("Prospect archivé : %s par %s", nom, user.email)
        return _json_ok(message=f"Prospect « {nom} » archivé.")


class ProspectAddNoteView(LoginRequiredMixin, View):
    """
    POST → ajoute une note au journal du prospect, répond JSON
    """
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            data = request.POST

        contenu = data.get("contenu", "").strip()
        type_action = data.get("type_action", TypeActionChoices.AUTRE)

        if not contenu:
            return _json_err("Le contenu de la note est obligatoire.")

        try:
            qs = Prospect.objects.all()
            if user.role == RoleChoices.COMMERCIAL:
                qs = qs.filter(commercial=user)
            prospect = qs.get(id=pk)
        except Prospect.DoesNotExist:
            return _json_err("Prospect introuvable.", status=404)

        note = NoteProspect.objects.create(
            prospect=prospect,
            auteur=user,
            contenu=contenu,
            type_action=type_action,
        )

        return _json_ok({
            "note": {
                "id": str(note.id),
                "contenu": note.contenu,
                "type_action": note.type_action,
                "type_action_display": note.get_type_action_display(),
                "created_at": note.created_at.strftime("%d/%m/%Y %H:%M"),
                "auteur_nom": user.get_full_name(),
            }
        }, message="Note ajoutée.")


class ProspectConvertView(LoginRequiredMixin, View):
    """
    POST → convertit un prospect en client.
    - Change le statut du prospect à CONVERTI
    - Crée la fiche Client avec informations complémentaires et agent assigné
    - Répond JSON
    """
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role not in [RoleChoices.COMMERCIAL, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            qs = Prospect.objects.all()
            if user.role == RoleChoices.COMMERCIAL:
                qs = qs.filter(commercial=user)
            prospect = qs.get(id=pk)
        except Prospect.DoesNotExist:
            return _json_err("Prospect introuvable.", status=404)

        if not prospect.est_convertible():
            return _json_err("Ce prospect est déjà converti.")

        from travelpro.clients.models import Client
        if Client.objects.filter(email=prospect.email).exists():
            return _json_err(
                "Un client avec cet email existe déjà.",
                errors={"email": "Email déjà utilisé par un client existant."}
            )

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            data = {}

        # Résolution de l'agent sélectionné dans le formulaire de conversion
        agent = None
        agent_id = data.get("agent_id", "").strip()
        if agent_id:
            from travelpro.users.models import User as UserModel
            try:
                agent = UserModel.objects.get(
                    id=agent_id,
                    role=RoleChoices.AGENT_VOYAGE,
                    is_active=True,
                )
            except UserModel.DoesNotExist:
                return _json_err(
                    "Agent introuvable.",
                    errors={"agent_id": "Cet agent n'existe pas ou est inactif."}
                )

        from travelpro.global_data.enum_choices import ClientStatutChoices

        client = Client.objects.create(
            prospect_origine=prospect,
            nom_complet=prospect.nom_complet,
            email=prospect.email,
            telephone=prospect.telephone,
            adresse=data.get("adresse", "").strip(),
            # ✅ CORRIGÉ : conversion string → date
            date_naissance=_parse_date(data.get("date_naissance")),
            num_passeport=data.get("num_passeport", "").strip(),
            # ✅ CORRIGÉ : conversion string → date
            expiration_passeport=_parse_date(data.get("expiration_passeport")),
            preferences_voyage=data.get("preferences_voyage", prospect.destinations).strip(),
            statut=ClientStatutChoices.ACTIF,
            agent=agent,
        )

        prospect.statut = ProspectStatutChoices.CONVERTI
        prospect.save(update_fields=["statut", "updated_at"])

        logger.info(
            "Prospect converti en client : %s → Client#%s par %s (agent : %s)",
            prospect.nom_complet,
            client.id,
            user.email,
            agent.get_full_name() if agent else "non assigné",
        )

        return _json_ok(
            {
                "prospect": _prospect_to_dict(prospect),
                "client_id": str(client.id),
            },
            message=f"Prospect « {prospect.nom_complet} » converti en client avec succès."
        )