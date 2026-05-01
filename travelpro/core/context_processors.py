"""
travelpro/core/context_processors.py
Processeurs de contexte globaux — données injectées dans tous les templates.
"""
from datetime import date
from django.db.models import Q

from travelpro.core.agency import get_agency_context


def sidebar_context(request):
    """
    Injecte les badges de la sidebar :
    - nb_retard : relances prospect en retard (Commercial)
    - nb_soumises : factures SOUMISES à valider (Directeur / Admin)
    - nb_impayes_sidebar : factures impayées en retard (Directeur / Admin)
    """
    if not request.user.is_authenticated:
        return {}

    ctx = {}

    try:
        from travelpro.global_data.enum_choices import FactureStatutChoices, RoleChoices
        from travelpro.facturations.models import Facture
        from travelpro.prospects.models import Prospect

        today = date.today()
        role = getattr(request.user, "role", None)

        # Badge relances en retard pour Commercial (déjà géré dans dashboard)
        if role == RoleChoices.COMMERCIAL:
            ctx["nb_retard"] = Prospect.objects.filter(
                commercial=request.user,
                date_relance__lt=today,
                statut__in=["nouveau", "en_suivi", "a_relancer"],
            ).count()

        # Badge factures à valider pour Directeur / Admin
        if role in [RoleChoices.DIRECTEUR, RoleChoices.ADMINISTRATEUR]:
            ctx["nb_soumises"] = Facture.objects.filter(
                statut=FactureStatutChoices.SOUMISE
            ).count()
            ctx["nb_impayes_sidebar"] = Facture.objects.filter(
                Q(statut=FactureStatutChoices.EN_RETARD) |
                Q(statut=FactureStatutChoices.VALIDEE, date_echeance__lt=today)
            ).count()

    except Exception:
        pass

    return ctx


def agency_context(request):
    """Injecte les informations de marque et de contact dans les templates."""
    return get_agency_context()
