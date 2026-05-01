import uuid
from datetime import date
from decimal import Decimal
from django.utils import timezone


def generate_uuid():
    """Genere un UUID4 unique."""
    return uuid.uuid4()


def generate_numero_devis():
    """
    Genere un numero de devis unique au format DEV-AAAA-XXXX.
    Exemple : DEV-2025-0001
    """
    from travelpro.facturations.models import Devis  # ✅
    annee = timezone.now().year
    count = Devis.objects.filter(created_at__year=annee).count() + 1
    return f"DEV-{annee}-{str(count).zfill(4)}"


def generate_numero_facture():
    """
    Genere un numero de facture unique au format FAC-AAAA-XXXX.
    Exemple : FAC-2025-0001
    """
    from travelpro.facturations.models import Facture 
    annee = timezone.now().year
    count = Facture.objects.filter(created_at__year=annee).count() + 1
    return f"FAC-{annee}-{str(count).zfill(4)}"


def calculate_ttc(montant_ht: Decimal, taux_tva: Decimal) -> Decimal:
    """
    Calcule le montant TTC.
    taux_tva : valeur en pourcentage (ex: 19.25 pour 19.25%)
    """
    return (montant_ht * (1 + taux_tva / Decimal("100"))).quantize(Decimal("0.01"))


def is_date_passed(d: date) -> bool:
    """Verifie si une date est passee par rapport a aujourd'hui."""
    return d < date.today()


def get_client_ip(request) -> str:
    """Recupere l'adresse IP reelle du client depuis la requete HTTP."""
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def format_montant(montant, devise="FCFA") -> str:
    """Formate un montant avec separateur de milliers."""
    if montant is None:
        return f"0 {devise}"
    return f"{montant:,.0f} {devise}".replace(",", " ")


def log_action(request, action: str, modele_cible: str, objet_id: str, description: str):
    """
    Enregistre une action dans les logs d'activite.
    A appeler depuis les vues apres toute action importante.
    """
    from travelpro.core.models import LogActivite  # ✅
    LogActivite.objects.create(
        utilisateur=request.user if request.user.is_authenticated else None,
        action=action,
        modele_cible=modele_cible,
        objet_id=str(objet_id),
        description=description,
        ip_address=get_client_ip(request),
    )