"""
travelpro/reporting/urls.py
URLs du module Reporting / Dashboard financier.
"""
from django.urls import path

from travelpro.reporting.views.agent_views import CAParAgentAPIView, CAParAgentView
from travelpro.reporting.views.dashboard_views import DashboardFinancierView, DashboardKPIsAPIView
from travelpro.reporting.views.export_views import ExportAgentsCSVView, ExportCACSVView, ExportImpayesCSVView
from travelpro.reporting.views.impayes_views import ImpayesListView, RelanceEmailView


app_name = "reporting"

urlpatterns = [
    # ── Dashboard principal ──────────────────────
    path(
        "",
        DashboardFinancierView.as_view(),
        name="dashboard",
    ),
    path(
        "api/kpis/",
        DashboardKPIsAPIView.as_view(),
        name="api_kpis",
    ),

    # ── CA par agent ─────────────────────────────
    path(
        "agents/",
        CAParAgentView.as_view(),
        name="ca_par_agent",
    ),
    path(
        "agents/api/",
        CAParAgentAPIView.as_view(),
        name="api_agents",
    ),

    # ── Impayés ──────────────────────────────────
    path(
        "impayes/",
        ImpayesListView.as_view(),
        name="impayes",
    ),
    path(
        "impayes/<uuid:pk>/relancer/",
        RelanceEmailView.as_view(),
        name="relancer_impaye",
    ),

    # ── Exports CSV ──────────────────────────────
    path(
        "export/ca/",
        ExportCACSVView.as_view(),
        name="export_ca_csv",
    ),
    path(
        "export/agents/",
        ExportAgentsCSVView.as_view(),
        name="export_agents_csv",
    ),
    path(
        "export/impayes/",
        ExportImpayesCSVView.as_view(),
        name="export_impayes_csv",
    ),
]