"""
travelpro/clients/urls.py
"""
from django.urls import path
from travelpro.clients.views.client_views import (
    ClientListView,
    ClientDetailView,
    ClientUpdateView,
    ClientAssignAgentView,
    ClientArchiveView,
)

app_name = "clients"

urlpatterns = [
    # ── Liste ────────────────────────────────────────────────
    path("", ClientListView.as_view(), name="list"),
    # ── JSON (pour modals) ───────────────────────────────────
    path("<uuid:pk>/detail/",   ClientDetailView.as_view(),    name="detail"),
    path("<uuid:pk>/modifier/", ClientUpdateView.as_view(),    name="update"),
    path("<uuid:pk>/assigner/", ClientAssignAgentView.as_view(), name="assign"),
    path("<uuid:pk>/archiver/", ClientArchiveView.as_view(),   name="archive"),
]