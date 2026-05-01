"""Agency branding and contact data shared across templates and emails."""

AGENCY_DATA = {
    "name": "Atlis",
    "logo_path": "images/logo.png",
    "meta_description": (
        "Atlis — agence de voyage pour vos projets de visite, d'études et de "
        "résidence vers l'espace Schengen, le Canada, les USA, Dubaï, la Chine, "
        "la Turquie, l'Albanie et la Serbie."
    ),
    "hero_subtitle": (
        "Atlis accompagne vos projets de visite, d'études et de résidence vers "
        "l'espace Schengen, le Canada, les USA, Dubaï, la Chine, la Turquie, "
        "l'Albanie et la Serbie."
    ),
    "destinations_summary": (
        "Schengen, Canada, USA, Dubaï, Chine, Turquie, Albanie et Serbie"
    ),
    "locations_summary": "Douala • Yaoundé",
    "phones": [
        {
            "label": "France",
            "display": "+33 759474496",
            "href": "tel:+33759474496",
        },
        {
            "label": "Cameroun",
            "display": "+237 6 96 95 47 64",
            "href": "tel:+237696954764",
        },
    ],
    "primary_whatsapp_url": "https://wa.me/237696954764",
    "offices": [
        {
            "city": "Douala",
            "city_display": "Douala",
            "address": "Carrefour Bassong, immeuble Mont Baloua",
        },
        {
            "city": "Yaounde",
            "city_display": "Yaoundé",
            "address": "Madisson Essos",
        },
    ],
    "destinations": [
        {
            "flag": "🌍",
            "name": "Schengen",
            "details": "Visite, études",
        },
        {
            "flag": "🇨🇦",
            "name": "Canada",
            "details": "RP, études, visiteurs",
        },
        {
            "flag": "🇺🇸",
            "name": "USA",
            "details": "Visiteur, études",
        },
        {
            "flag": "🇦🇪",
            "name": "Dubaï",
            "details": "Voyage",
        },
        {
            "flag": "🇨🇳",
            "name": "Chine",
            "details": "Voyage",
        },
        {
            "flag": "🇹🇷",
            "name": "Turquie",
            "details": "Voyage",
        },
        {
            "flag": "🇦🇱",
            "name": "Albanie",
            "details": "Voyage",
        },
        {
            "flag": "🇷🇸",
            "name": "Serbie",
            "details": "Visite, travail",
        },
    ],
}


def get_agency_context():
    """Expose agency data to templates and other modules."""
    return {"agency": AGENCY_DATA}
