from django.db import models


class RoleChoices(models.TextChoices):
    COMMERCIAL     = "commercial",     "Commercial"
    AGENT_VOYAGE   = "agent_voyage",   "Agent de voyage"
    DIRECTEUR      = "directeur",      "Directeur"
    ADMINISTRATEUR = "administrateur", "Administrateur"


class ProspectStatutChoices(models.TextChoices):
    NOUVEAU    = "nouveau",    "Nouveau"
    EN_SUIVI   = "en_suivi",   "En suivi"
    A_RELANCER = "a_relancer", "A relancer"
    SANS_SUITE = "sans_suite", "Sans suite"
    CONVERTI   = "converti",   "Converti"


class OrigineProspectChoices(models.TextChoices):
    RESEAUX_SOCIAUX = "reseaux_sociaux", "Reseaux sociaux"
    RECOMMANDATION  = "recommandation",  "Recommandation"
    SALON           = "salon",           "Salon / Evenement"
    SITE_WEB        = "site_web",        "Site web"
    TELEPHONE       = "telephone",       "Appel entrant"
    AUTRE           = "autre",           "Autre"


class TypeActionChoices(models.TextChoices):
    APPEL  = "appel",  "Appel telephonique"
    EMAIL  = "email",  "Email"
    RDV    = "rdv",    "Rendez-vous"
    AUTRE  = "autre",  "Autre"


class ClientStatutChoices(models.TextChoices):
    ACTIF   = "actif",   "Actif"
    INACTIF = "inactif", "Inactif"
    VIP     = "vip",     "VIP"


class DevisStatutChoices(models.TextChoices):
    BROUILLON = "brouillon", "Brouillon"
    ENVOYE    = "envoye",    "Envoye"
    ACCEPTE   = "accepte",   "Accepte"
    REFUSE    = "refuse",    "Refuse"
    EXPIRE    = "expire",    "Expire"


class FactureStatutChoices(models.TextChoices):
    BROUILLON = "brouillon", "Brouillon"
    SOUMISE   = "soumise",   "Soumise - en attente de validation"
    VALIDEE   = "validee",   "Validee"
    REJETEE   = "rejetee",   "Rejetee"
    PAYEE     = "payee",     "Payee"
    EN_RETARD = "en_retard", "En retard"
    ANNULEE   = "annulee",   "Annulee"


class ModePaiementChoices(models.TextChoices):
    VIREMENT     = "virement",     "Virement bancaire"
    ESPECES      = "especes",      "Especes"
    CHEQUE       = "cheque",       "Cheque"
    CARTE        = "carte",        "Carte bancaire"
    MOBILE_MONEY = "mobile_money", "Mobile Money"


class LogActionChoices(models.TextChoices):
    CONNEXION    = "connexion",    "Connexion"
    DECONNEXION  = "deconnexion",  "Deconnexion"
    CREATION     = "creation",     "Creation"
    MODIFICATION = "modification", "Modification"
    SUPPRESSION  = "suppression",  "Suppression"
    SOUMISSION   = "soumission",   "Soumission facture"
    VALIDATION   = "validation",   "Validation facture"
    REJET        = "rejet",        "Rejet facture"
    PAIEMENT     = "paiement",     "Enregistrement paiement"
    EXPORT       = "export",       "Export donnees"