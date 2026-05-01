"""
travelpro/users/views/dashboard_view.py
"""
import logging
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render
from django.views import View
from django.db.models import Count, Q
from datetime import date, timedelta

logger = logging.getLogger(__name__)


class DashboardView(LoginRequiredMixin, View):
    """
    Tableau de bord principal.
    Le contenu affiché dépend du rôle de l'utilisateur connecté.
    """
    login_url = "users:login"

    def get(self, request):
        user = request.user
        context = self._build_context(user)
        return render(request, "dashboard/index.html", context)

    def _build_context(self, user):
        """Construit le contexte selon le rôle."""
        from travelpro.global_data.enum_choices import RoleChoices
        context = {"user": user}

        if user.role == RoleChoices.COMMERCIAL:
            context.update(self._context_commercial(user))
        elif user.role == RoleChoices.AGENT_VOYAGE:
            context.update(self._context_agent(user))
        elif user.role == RoleChoices.DIRECTEUR:
            context.update(self._context_directeur(user))
        elif user.role == RoleChoices.ADMINISTRATEUR:
            context.update(self._context_admin(user))

        return context

    def _context_commercial(self, user):
        """Statistiques et données pour le Commercial."""
        try:
            from travelpro.prospects.models import Prospect
            from travelpro.global_data.enum_choices import ProspectStatutChoices

            today = date.today()
            week_end = today + timedelta(days=7)

            prospects_qs = Prospect.objects.filter(commercial=user)

            stats = {
                "total": prospects_qs.count(),
                "nouveau": prospects_qs.filter(statut=ProspectStatutChoices.NOUVEAU).count(),
                "en_suivi": prospects_qs.filter(statut=ProspectStatutChoices.EN_SUIVI).count(),
                "a_relancer": prospects_qs.filter(statut=ProspectStatutChoices.A_RELANCER).count(),
                "converti": prospects_qs.filter(statut=ProspectStatutChoices.CONVERTI).count(),
            }

            relances_retard = prospects_qs.filter(
                date_relance__lt=today,
                statut__in=[
                    ProspectStatutChoices.NOUVEAU,
                    ProspectStatutChoices.EN_SUIVI,
                    ProspectStatutChoices.A_RELANCER,
                ]
            ).order_by("date_relance")[:5]

            relances_jour = prospects_qs.filter(
                date_relance=today
            ).order_by("nom_complet")[:5]

            relances_semaine = prospects_qs.filter(
                date_relance__gt=today,
                date_relance__lte=week_end,
            ).order_by("date_relance")[:5]

            derniers_prospects = prospects_qs.exclude(
                statut=ProspectStatutChoices.CONVERTI
            ).order_by("-created_at")[:8]

            return {
                "stats": stats,
                "relances_retard": relances_retard,
                "relances_jour": relances_jour,
                "relances_semaine": relances_semaine,
                "derniers_prospects": derniers_prospects,
                "nb_retard": relances_retard.count(),
                "nb_jour": relances_jour.count(),
            }
        except Exception as e:
            logger.error("Erreur context commercial : %s", e)
            return {"stats": {}, "derniers_prospects": []}

    def _context_agent(self, user):
        """Statistiques pour l'Agent de voyage."""
        return {"stats": {}}

    def _context_directeur(self, user):
        """Statistiques pour le Directeur."""
        return {"stats": {}}

    def _context_admin(self, user):
        """Statistiques pour l'Administrateur."""
        try:
            from travelpro.users.models import User
            from travelpro.prospects.models import Prospect

            return {
                "stats": {
                    "total_users": User.objects.filter(is_active=True).count(),
                    "total_prospects": Prospect.objects.count(),
                }
            }
        except Exception as e:
            logger.error("Erreur context admin : %s", e)
            return {"stats": {}}