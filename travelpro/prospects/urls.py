"""
travelpro/prospects/urls.py
"""
from django.urls import path
from travelpro.prospects.views.prospect_views import (
    ProspectListView,
    ProspectCreateView,
    ProspectDetailView,
    ProspectUpdateView,
    ProspectDeleteView,
    ProspectAddNoteView,
    ProspectConvertView,
)

app_name = "prospects"

urlpatterns = [
    # ── Liste + page principale ──────────────────────────────
    path("", ProspectListView.as_view(), name="list"),

    # ── CRUD JSON (pour modals) ──────────────────────────────
    path("creer/",                    ProspectCreateView.as_view(),  name="create"),
    path("<uuid:pk>/detail/",         ProspectDetailView.as_view(),  name="detail"),
    path("<uuid:pk>/modifier/",       ProspectUpdateView.as_view(),  name="update"),
    path("<uuid:pk>/supprimer/",      ProspectDeleteView.as_view(),  name="delete"),
    path("<uuid:pk>/ajouter-note/",   ProspectAddNoteView.as_view(), name="add_note"),
    path("<uuid:pk>/convertir/",      ProspectConvertView.as_view(), name="convert"),
]