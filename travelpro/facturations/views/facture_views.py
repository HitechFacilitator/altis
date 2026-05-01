"""
travelpro/facturations/views/facture_views.py
Workflow Facture : Agent soumet, Directeur valide/rejette, Agent paie, export PDF.
"""
import json
import logging

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render
from django.views import View
from django.core.paginator import Paginator
from django.db.models import Q

from travelpro.facturations.models import Facture, Paiement
from travelpro.global_data.enum_choices import (
    FactureStatutChoices,
    ModePaiementChoices,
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


def _facture_to_dict(f):
    return {
        "id": str(f.id),
        "numero": f.numero,
        "client_id": str(f.client_id),
        "client_nom": f.client.nom_complet,
        "agent_nom": f.agent.get_full_name(),
        "validee_par_nom": f.validee_par.get_full_name() if f.validee_par else "",
        "destination": f.destination,
        "date_depart": f.date_depart.isoformat() if f.date_depart else "",
        "date_retour": f.date_retour.isoformat() if f.date_retour else "",
        "nb_voyageurs": f.nb_voyageurs,
        "prestations": f.prestations,
        "montant_ht": str(f.montant_ht),
        "taux_tva": str(f.taux_tva),
        "montant_ttc": str(f.montant_ttc),
        "montant_paye": str(f.montant_paye),
        "solde_restant": str(f.solde_restant()),
        "devise": f.devise,
        "date_emission": f.date_emission.strftime("%d/%m/%Y") if f.date_emission else "",
        "date_echeance": f.date_echeance.isoformat() if f.date_echeance else "",
        "statut": f.statut,
        "statut_display": f.get_statut_display(),
        "motif_rejet": f.motif_rejet,
        "est_en_retard": f.est_en_retard(),
        "est_entierement_payee": f.est_entierement_payee(),
        "created_at": f.created_at.strftime("%d/%m/%Y") if f.created_at else "",
    }


class FactureListView(LoginRequiredMixin, View):
    """GET → page HTML liste des factures (partagée Agent + Directeur + Admin)."""
    login_url = "users:login"
    template_name = "dashboard/page/facturation/facture_manage.html"

    def get(self, request):
        user = request.user
        allowed = [
            RoleChoices.AGENT_VOYAGE,
            RoleChoices.DIRECTEUR,
            RoleChoices.ADMINISTRATEUR,
        ]
        if user.role not in allowed:
            from django.shortcuts import redirect
            return redirect("users:dashboard")

        qs = self._get_queryset(user)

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

        nb_soumises = 0
        if user.role in [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]:
            nb_soumises = Facture.objects.filter(
                statut=FactureStatutChoices.SOUMISE
            ).count()

        # Topbar : badge d'alerte pour le Directeur et Admin s'il y a des factures à valider
        topbar_action = ""
        if nb_soumises:
            topbar_action = f'''
                <span class="fact-badge-alert">
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none"
                       stroke="currentColor" stroke-width="2.5">
                    <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94
                             a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
                  </svg>
                  {nb_soumises} à valider
                </span>
            '''

        context = {
            "page_obj": page_obj,
            "factures": page_obj.object_list,
            "search": search,
            "statut_filtre": statut,
            "statut_choices": FactureStatutChoices.choices,
            "mode_paiement_choices": ModePaiementChoices.choices,
            "total": qs.count(),
            "nb_soumises": nb_soumises,
            "topbar_action": topbar_action,
        }
        return render(request, self.template_name, context)

    def _get_queryset(self, user):
        qs = Facture.objects.select_related("client", "agent", "validee_par")
        if user.role == RoleChoices.AGENT_VOYAGE:
            return qs.filter(agent=user)
        return qs


class FactureDetailView(LoginRequiredMixin, View):
    """GET → données JSON d'une facture + historique paiements."""
    login_url = "users:login"

    def get(self, request, pk):
        facture = self._get_facture(request.user, pk)
        if facture is None:
            return _json_err("Facture introuvable.", status=404)

        paiements = list(
            facture.paiements.order_by("date_paiement").values(
                "id", "date_paiement", "montant", "mode_paiement", "reference",
                "enregistre_par__first_name", "enregistre_par__last_name"
            )
        )
        for p in paiements:
            p["id"] = str(p["id"])
            p["date_paiement"] = (
                p["date_paiement"].strftime("%d/%m/%Y")
                if p["date_paiement"] else ""
            )
            p["montant"] = str(p["montant"])
            p["enregistre_par_nom"] = (
                f"{p.pop('enregistre_par__first_name')} "
                f"{p.pop('enregistre_par__last_name')}"
            )

        return _json_ok({
            "facture": _facture_to_dict(facture),
            "paiements": paiements,
        })

    def _get_facture(self, user, pk):
        try:
            qs = Facture.objects.select_related("client", "agent", "validee_par")
            if user.role == RoleChoices.AGENT_VOYAGE:
                qs = qs.filter(agent=user)
            return qs.get(id=pk)
        except Facture.DoesNotExist:
            return None


class FactureSoumettreView(LoginRequiredMixin, View):
    """POST → soumet une facture BROUILLON ou REJETEE au Directeur."""
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role not in [RoleChoices.AGENT_VOYAGE, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            qs = Facture.objects.all()
            if user.role == RoleChoices.AGENT_VOYAGE:
                qs = qs.filter(agent=user)
            facture = qs.get(id=pk)
        except Facture.DoesNotExist:
            return _json_err("Facture introuvable.", status=404)

        try:
            facture.soumettre_validation()
            logger.info(
                "Facture soumise : %s par %s",
                facture.numero, user.email
            )
            return _json_ok(
                {"facture": _facture_to_dict(facture)},
                message=f"Facture {facture.numero} soumise au Directeur."
            )
        except ValueError as e:
            return _json_err(str(e))


class FactureValiderView(LoginRequiredMixin, View):
    """POST → valide une facture SOUMISE (Directeur uniquement)."""
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role not in [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            facture = Facture.objects.select_related(
                "client", "agent"
            ).get(id=pk)
        except Facture.DoesNotExist:
            return _json_err("Facture introuvable.", status=404)

        if facture.statut != FactureStatutChoices.SOUMISE:
            return _json_err("Seules les factures SOUMISES peuvent être validées.")

        facture.statut = FactureStatutChoices.VALIDEE
        facture.validee_par = user
        facture.save(update_fields=["statut", "validee_par", "updated_at"])

        try:
            from travelpro.global_data.email import send_facture_validee
            send_facture_validee(facture)
        except Exception:
            pass

        logger.info(
            "Facture validée : %s par %s",
            facture.numero, user.email
        )
        return _json_ok(
            {"facture": _facture_to_dict(facture)},
            message=f"Facture {facture.numero} validée."
        )


class FactureRejeterView(LoginRequiredMixin, View):
    """POST → rejette une facture SOUMISE avec motif obligatoire (Directeur)."""
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role not in [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]:
            return _json_err("Permission refusée.", status=403)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            data = {}

        motif = data.get("motif", "").strip()
        if not motif:
            return _json_err(
                "Le motif de rejet est obligatoire.",
                errors={"motif": "Champ requis."}
            )

        try:
            facture = Facture.objects.select_related(
                "client", "agent"
            ).get(id=pk)
        except Facture.DoesNotExist:
            return _json_err("Facture introuvable.", status=404)

        if facture.statut != FactureStatutChoices.SOUMISE:
            return _json_err("Seules les factures SOUMISES peuvent être rejetées.")

        facture.statut = FactureStatutChoices.REJETEE
        facture.motif_rejet = motif
        facture.validee_par = user
        facture.save(
            update_fields=["statut", "motif_rejet", "validee_par", "updated_at"]
        )

        try:
            from travelpro.global_data.email import send_facture_rejetee
            send_facture_rejetee(facture)
        except Exception:
            pass

        logger.info(
            "Facture rejetée : %s par %s. Motif : %s",
            facture.numero, user.email, motif
        )
        return _json_ok(
            {"facture": _facture_to_dict(facture)},
            message=f"Facture {facture.numero} rejetée."
        )


class FactureAnnulerView(LoginRequiredMixin, View):
    """POST → annule une facture (Admin uniquement)."""
    login_url = "users:login"

    def post(self, request, pk):
        user = request.user
        if user.role != RoleChoices.ADMINISTRATEUR:
            return _json_err("Permission refusée.", status=403)

        try:
            facture = Facture.objects.get(id=pk)
        except Facture.DoesNotExist:
            return _json_err("Facture introuvable.", status=404)

        try:
            facture.annuler()
            logger.info(
                "Facture annulée : %s par %s",
                facture.numero, user.email
            )
            return _json_ok(
                {"facture": _facture_to_dict(facture)},
                message=f"Facture {facture.numero} annulée."
            )
        except ValueError as e:
            return _json_err(str(e))


class FactureExportPDFView(LoginRequiredMixin, View):
    """
    GET → exporte une facture en PDF.
    ✅ RESTRICTION : uniquement si statut VALIDEE ou PAYEE.
    Accessible à l'Agent de voyage, Directeur et Administrateur.
    """
    login_url = "users:login"

    STATUTS_EXPORTABLES = [
        FactureStatutChoices.VALIDEE,
        FactureStatutChoices.PAYEE,
    ]

    def get(self, request, pk):
        user = request.user
        if user.role not in [
            RoleChoices.AGENT_VOYAGE,
            RoleChoices.ADMINISTRATEUR,
            RoleChoices.DIRECTEUR,
        ]:
            return _json_err("Permission refusée.", status=403)

        try:
            qs = Facture.objects.select_related(
                "client", "agent", "validee_par", "devis_origine"
            )
            if user.role == RoleChoices.AGENT_VOYAGE:
                qs = qs.filter(agent=user)
            facture = qs.get(id=pk)
        except Facture.DoesNotExist:
            return _json_err("Facture introuvable.", status=404)

        # ✅ NOUVEAU : vérification du statut
        if facture.statut not in self.STATUTS_EXPORTABLES:
            return _json_err(
                "L'export PDF n'est disponible que pour les factures validées ou payées.",
                status=403
            )

        try:
            from travelpro.core.models import AgenceConfig
            agence = AgenceConfig.objects.first()
        except Exception:
            agence = None

        paiements = facture.paiements.order_by("date_paiement")

        html_content = self._render_facture_html(facture, agence, paiements)

        try:
            import weasyprint
            pdf_bytes = weasyprint.HTML(
                string=html_content,
                base_url=request.build_absolute_uri('/')
            ).write_pdf()
            response = HttpResponse(pdf_bytes, content_type="application/pdf")
            # ✅ inline → ouvre dans le navigateur ; attachment → force le téléchargement
            response["Content-Disposition"] = (
                f'attachment; filename="{facture.numero}.pdf"'
            )
            logger.info(
                "Facture exportée PDF : %s par %s",
                facture.numero, user.email
            )
            return response
        except ImportError:
            logger.warning("WeasyPrint non installé — fallback HTML")
            return HttpResponse(html_content, content_type="text/html")

    def _render_facture_html(self, facture, agence, paiements):
        from django.template.loader import render_to_string
        return render_to_string(
            "dashboard/page/facturation/facture_pdf.html",
            {
                "facture": facture,
                "agence": agence,
                "paiements": paiements,
            }
        )