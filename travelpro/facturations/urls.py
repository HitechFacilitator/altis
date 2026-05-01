"""
travelpro/facturations/urls.py
"""
from django.urls import path
from travelpro.facturations.views.devis_views import (
    DevisListView,
    DevisDetailView,
    DevisCreateView,
    DevisUpdateView,
    DevisAccepterView,
    DevisRefuserView,
    DevisConvertirFactureView,
)
from travelpro.facturations.views.facture_views import (
    FactureListView,
    FactureDetailView,
    FactureSoumettreView,
    FactureValiderView,
    FactureRejeterView,
    FactureAnnulerView,
    FactureExportPDFView,
)
from travelpro.facturations.views.paiement_views import (
    PaiementCreateView,
)

app_name = "facturations"

urlpatterns = [
    # ── Devis ────────────────────────────────────────────────
    path("devis/",                              DevisListView.as_view(),             name="devis_list"),
    path("devis/creer/",                        DevisCreateView.as_view(),           name="devis_create"),
    path("devis/<uuid:pk>/detail/",             DevisDetailView.as_view(),           name="devis_detail"),
    path("devis/<uuid:pk>/modifier/",           DevisUpdateView.as_view(),           name="devis_update"),
    path("devis/<uuid:pk>/accepter/",           DevisAccepterView.as_view(),         name="devis_accepter"),
    path("devis/<uuid:pk>/refuser/",            DevisRefuserView.as_view(),          name="devis_refuser"),
    path("devis/<uuid:pk>/convertir-facture/",  DevisConvertirFactureView.as_view(), name="devis_convertir"),

    # ── Factures ─────────────────────────────────────────────
    path("factures/",                           FactureListView.as_view(),           name="facture_list"),
    path("factures/<uuid:pk>/detail/",          FactureDetailView.as_view(),         name="facture_detail"),
    path("factures/<uuid:pk>/soumettre/",       FactureSoumettreView.as_view(),      name="facture_soumettre"),
    path("factures/<uuid:pk>/valider/",         FactureValiderView.as_view(),        name="facture_valider"),
    path("factures/<uuid:pk>/rejeter/",         FactureRejeterView.as_view(),        name="facture_rejeter"),
    path("factures/<uuid:pk>/annuler/",         FactureAnnulerView.as_view(),        name="facture_annuler"),
    path("factures/<uuid:pk>/export-pdf/",      FactureExportPDFView.as_view(),      name="facture_export_pdf"),

    # ── Paiements ────────────────────────────────────────────
    path("factures/<uuid:pk>/paiement/",        PaiementCreateView.as_view(),        name="paiement_create"),
]