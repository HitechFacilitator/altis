"""
travelpro/global_data/email.py
Fonctions d'envoi d'emails transactionnels (texte brut).
Pour les emails avec template HTML, voir travelpro/users/views/register_view.py
"""
from django.core.mail import send_mail
from django.conf import settings


def _site_name() -> str:
    return getattr(settings, "SITE_NAME", "Atlis")


def send_relance_prospect(prospect):
    """
    Notifie le Commercial qu'un prospect est à relancer.
    """
    site_name = _site_name()
    sujet = f"[{site_name}] Relance prospect : {prospect.nom_complet}"
    message = (
        f"Bonjour {prospect.commercial.get_full_name()},\n\n"
        f"Le prospect {prospect.nom_complet} est à relancer aujourd'hui.\n"
        f"Destinations souhaitées : {prospect.destinations}\n"
        f"Budget estimé : {prospect.budget_estime}\n\n"
        f"Connectez-vous à TravelPro pour accéder à la fiche.\n\n"
        f"L'équipe {site_name}"
    )
    send_mail(
        subject=sujet,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[prospect.commercial.email],
        fail_silently=True,
    )


def send_facture_soumise(facture):
    """
    Notifie tous les Directeurs actifs qu'une facture attend leur validation.
    """
    # Import local pour éviter les imports circulaires
    from travelpro.users.models import User
    from travelpro.global_data.enum_choices import RoleChoices

    directeurs = User.objects.filter(
        role=RoleChoices.DIRECTEUR,
        is_active=True,
    )
    destinataires = list(directeurs.values_list("email", flat=True))
    if not destinataires:
        return

    site_name = _site_name()
    sujet = f"[{site_name}] Facture {facture.numero} soumise à validation"
    message = (
        f"Bonjour,\n\n"
        f"L'agent {facture.agent.get_full_name()} a soumis la facture "
        f"{facture.numero} pour validation.\n"
        f"Client : {facture.client.nom_complet}\n"
        f"Montant TTC : {facture.montant_ttc} {facture.devise}\n"
        f"Échéance : {facture.date_echeance}\n\n"
        f"Connectez-vous à TravelPro pour valider ou rejeter.\n\n"
        f"L'équipe {site_name}"
    )
    send_mail(
        subject=sujet,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=destinataires,
        fail_silently=True,
    )


def send_facture_validee(facture):
    """
    Notifie l'Agent de voyage que sa facture a été validée.
    """
    site_name = _site_name()
    sujet = f"[{site_name}] Facture {facture.numero} validée"
    message = (
        f"Bonjour {facture.agent.get_full_name()},\n\n"
        f"Votre facture {facture.numero} a été validée par le Directeur.\n"
        f"Client : {facture.client.nom_complet}\n"
        f"Montant TTC : {facture.montant_ttc} {facture.devise}\n\n"
        f"Vous pouvez maintenant enregistrer les paiements.\n\n"
        f"L'équipe {site_name}"
    )
    send_mail(
        subject=sujet,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[facture.agent.email],
        fail_silently=True,
    )


def send_facture_rejetee(facture):
    """
    Notifie l'Agent de voyage que sa facture a été rejetée avec le motif.
    """
    site_name = _site_name()
    sujet = f"[{site_name}] Facture {facture.numero} rejetée"
    message = (
        f"Bonjour {facture.agent.get_full_name()},\n\n"
        f"Votre facture {facture.numero} a été rejetée par le Directeur.\n"
        f"Motif : {facture.motif_rejet}\n\n"
        f"Veuillez corriger les informations et resoumettre la facture.\n\n"
        f"L'équipe {site_name}"
    )
    send_mail(
        subject=sujet,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[facture.agent.email],
        fail_silently=True,
    )

def send_relance_impaye(facture):
    """Envoie un email de relance au client pour une facture impayée."""
    from django.core.mail import send_mail
    from django.conf import settings

    sujet = f"Relance paiement — Facture {facture.numero}"
    corps = (
        f"Bonjour {facture.client.nom_complet},\n\n"
        f"Nous vous relançons concernant la facture {facture.numero} "
        f"d'un montant de {facture.solde_restant()} {facture.devise}, "
        f"dont l'échéance était le {facture.date_echeance.strftime('%d/%m/%Y')}.\n\n"
        f"Merci de régulariser votre situation au plus tôt.\n\n"
        f"L'équipe TravelPro"
    )
    send_mail(
        sujet,
        corps,
        settings.DEFAULT_FROM_EMAIL,
        [facture.client.email],
        fail_silently=True,
    )

    
def send_bienvenue_utilisateur(user, mot_de_passe_provisoire: str):
    """
    Envoie les identifiants de connexion à un nouvel utilisateur créé par l'admin.
    """
    site_name = _site_name()
    sujet = f"[{site_name}] Vos identifiants de connexion"
    message = (
        f"Bonjour {user.get_full_name()},\n\n"
        f"Votre compte {site_name} a été créé.\n\n"
        f"Email : {user.email}\n"
        f"Mot de passe provisoire : {mot_de_passe_provisoire}\n"
        f"Rôle : {user.get_role_display()}\n\n"
        f"Veuillez vous connecter et changer votre mot de passe.\n"
        f"Lien : {settings.SITE_URL}/connexion/\n\n"
        f"L'équipe {site_name}"
    )
    send_mail(
        subject=sujet,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )
