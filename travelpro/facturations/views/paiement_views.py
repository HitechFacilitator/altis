"""
travelpro/facturations/views/paiement_views.py
Enregistrement des paiements sur factures VALIDEES — Agent uniquement.
"""
import json
import logging
from datetime import date, datetime

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.views import View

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


def _format_date(date_value):
    """
    Convertit une date en chaîne formatée (DD/MM/YYYY).
    Gère à la fois les objets date et les chaînes.
    """
    if not date_value:
        return ""
    if isinstance(date_value, str):
        try:
            date_value = datetime.strptime(date_value, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            return date_value
    if hasattr(date_value, "strftime"):
        return date_value.strftime("%d/%m/%Y")
    return str(date_value)


def _facture_to_dict(f):
    """Sérialisation partielle pour retour après paiement."""
    return {
        "id": str(f.id),
        "numero": f.numero,
        "statut": f.statut,
        "statut_display": f.get_statut_display(),
        "montant_ttc": str(f.montant_ttc),
        "montant_paye": str(f.montant_paye),
        "solde_restant": str(f.solde_restant()),
        "est_entierement_payee": f.est_entierement_payee(),
        "devise": f.devise,
    }


class PaiementCreateView(LoginRequiredMixin, View):
    """
    POST → enregistre un paiement sur une facture VALIDEE.
    - Met à jour montant_paye sur la facture
    - Bascule automatiquement en PAYEE si solde = 0
    """
    login_url = "users:login"

    def post(self, request, pk):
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
            qs = Facture.objects.all()
            if user.role == RoleChoices.AGENT_VOYAGE:
                qs = qs.filter(agent=user)
            facture = qs.get(id=pk)
        except Facture.DoesNotExist:
            return _json_err("Facture introuvable.", status=404)

        if facture.statut != FactureStatutChoices.VALIDEE:
            return _json_err("Les paiements ne peuvent être enregistrés que sur une facture VALIDÉE.")

        # ✅ CORRIGÉ : conversion de la date string → date
        date_paiement_parsed = _parse_date(data.get("date_paiement"))

        try:
            paiement = Paiement.objects.create(
                facture=facture,
                date_paiement=date_paiement_parsed,
                montant=data.get("montant"),
                mode_paiement=data.get("mode_paiement"),
                reference=data.get("reference", "").strip(),
                enregistre_par=user,
            )
            # Recharger la facture pour avoir les valeurs à jour
            facture.refresh_from_db()

            logger.info(
                "Paiement enregistré : %s %s sur facture %s par %s",
                paiement.montant, facture.devise, facture.numero, user.email
            )

            return _json_ok(
                {
                    "facture": _facture_to_dict(facture),
                    "paiement": {
                        "id": str(paiement.id),
                        "date_paiement": _format_date(paiement.date_paiement),
                        "montant": str(paiement.montant),
                        "mode_paiement": paiement.mode_paiement,
                        "mode_paiement_display": paiement.get_mode_paiement_display(),
                        "reference": paiement.reference,
                        "enregistre_par_nom": user.get_full_name(),
                    }
                },
                message=f"Paiement de {paiement.montant} {facture.devise} enregistré."
                        + (" La facture est soldée." if facture.statut == FactureStatutChoices.PAYEE else "")
            )
        except ValueError as e:
            return _json_err(str(e))
        except Exception as e:
            logger.error("Erreur enregistrement paiement : %s", e)
            return _json_err("Erreur lors de l'enregistrement du paiement.")

    def _validate(self, data):
        errors = {}
        if not data.get("date_paiement"):
            errors["date_paiement"] = "La date de paiement est obligatoire."
        if not data.get("montant"):
            errors["montant"] = "Le montant est obligatoire."
        else:
            try:
                val = float(data["montant"])
                if val <= 0:
                    errors["montant"] = "Le montant doit être positif."
            except (TypeError, ValueError):
                errors["montant"] = "Montant invalide."
        if not data.get("mode_paiement"):
            errors["mode_paiement"] = "Le mode de paiement est obligatoire."
        return errors