import enum


class RoleEnum(enum.Enum):
    COMMERCIAL     = "commercial"
    AGENT_VOYAGE   = "agent_voyage"
    DIRECTEUR      = "directeur"
    ADMINISTRATEUR = "administrateur"


class ProspectStatutEnum(enum.Enum):
    NOUVEAU    = "nouveau"
    EN_SUIVI   = "en_suivi"
    A_RELANCER = "a_relancer"
    SANS_SUITE = "sans_suite"
    CONVERTI   = "converti"


class OrigineProspectEnum(enum.Enum):
    RESEAUX_SOCIAUX = "reseaux_sociaux"
    RECOMMANDATION  = "recommandation"
    SALON           = "salon"
    SITE_WEB        = "site_web"
    TELEPHONE       = "telephone"
    AUTRE           = "autre"


class TypeActionEnum(enum.Enum):
    APPEL  = "appel"
    EMAIL  = "email"
    RDV    = "rdv"
    AUTRE  = "autre"


class ClientStatutEnum(enum.Enum):
    ACTIF   = "actif"
    INACTIF = "inactif"
    VIP     = "vip"


class DevisStatutEnum(enum.Enum):
    BROUILLON = "brouillon"
    ENVOYE    = "envoye"
    ACCEPTE   = "accepte"
    REFUSE    = "refuse"
    EXPIRE    = "expire"


class FactureStatutEnum(enum.Enum):
    BROUILLON = "brouillon"
    SOUMISE   = "soumise"
    VALIDEE   = "validee"
    REJETEE   = "rejetee"
    PAYEE     = "payee"
    EN_RETARD = "en_retard"
    ANNULEE   = "annulee"


class ModePaiementEnum(enum.Enum):
    VIREMENT     = "virement"
    ESPECES      = "especes"
    CHEQUE       = "cheque"
    CARTE        = "carte"
    MOBILE_MONEY = "mobile_money"


class LogActionEnum(enum.Enum):
    CONNEXION    = "connexion"
    DECONNEXION  = "deconnexion"
    CREATION     = "creation"
    MODIFICATION = "modification"
    SUPPRESSION  = "suppression"
    SOUMISSION   = "soumission"
    VALIDATION   = "validation"
    REJET        = "rejet"
    PAIEMENT     = "paiement"
    EXPORT       = "export"