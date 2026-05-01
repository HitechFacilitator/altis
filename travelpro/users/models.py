from django.contrib.auth.models import AbstractUser
from django.db import models

from travelpro.core.models import BaseModel
from travelpro.global_data.enum_choices import RoleChoices
from travelpro.global_data.db_functions import ActiveManager, AllObjectsManager

from travelpro.users.managers import (
    UserManager,
    CommercialManager,
    AgentVoyageManager,
    DirecteurManager,
    AdministrateurManager,
)


# ─────────────────────────────────────────────────────────────
# USER — classe parent commune a tous les roles
# ─────────────────────────────────────────────────────────────

class User(AbstractUser, BaseModel):
    """
    Utilisateur de base commun a tous les roles.

    Herite de :
      - AbstractUser  : authentification Django native (password, permissions...)
      - BaseModel     : UUID, created_at, updated_at, is_active, soft_delete

    Authentification par email (USERNAME_FIELD = "email").
    Le champ username est desactive.

    Les 4 roles sont geres via le champ role + 4 modeles Proxy.
    """

    username = None

    email = models.EmailField(
        unique=True,
        verbose_name="Adresse email",
    )
    first_name = models.CharField(
        max_length=100,
        verbose_name="Prenom",
    )
    last_name = models.CharField(
        max_length=100,
        verbose_name="Nom",
    )
    phone = models.CharField(
        max_length=30,
        blank=True,
        verbose_name="Telephone",
    )
    role = models.CharField(
        max_length=30,
        choices=RoleChoices.choices,
        verbose_name="Role",
        db_index=True,
    )

    USERNAME_FIELD  = "email"
    REQUIRED_FIELDS = ["first_name", "last_name", "role"]

    objects        = UserManager()
    active_objects = ActiveManager()
    all_objects    = AllObjectsManager()

    class Meta:
        verbose_name        = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
        ordering            = ["last_name", "first_name"]

    def __str__(self):
        return f"{self.get_full_name()} ({self.get_role_display()})"

    def has_role(self, role: str) -> bool:
        """Verifie si l'utilisateur possede un role specifique."""
        return self.role == role

    @property
    def is_commercial(self) -> bool:
        return self.role == RoleChoices.COMMERCIAL

    @property
    def is_agent_voyage(self) -> bool:
        return self.role == RoleChoices.AGENT_VOYAGE

    @property
    def is_directeur(self) -> bool:
        return self.role == RoleChoices.DIRECTEUR

    @property
    def is_administrateur(self) -> bool:
        return self.role == RoleChoices.ADMINISTRATEUR


# ─────────────────────────────────────────────────────────────
# PROXY : Commercial
# ─────────────────────────────────────────────────────────────

class Commercial(User):
    """
    Proxy — Commercial.
    Responsable de la prospection et de la conversion des prospects en clients.
    Ne peut pas creer de factures ni valider quoi que ce soit.
    """

    objects = CommercialManager()

    class Meta:
        proxy               = True
        verbose_name        = "Commercial"
        verbose_name_plural = "Commerciaux"

    def get_prospects_actifs(self):
        from prospects.models import Prospect
        return Prospect.objects.par_commercial(self).exclude(statut="converti")

    def get_relances_en_retard(self):
        from prospects.models import Prospect
        return Prospect.objects.en_retard().filter(commercial=self)

    def get_relances_du_jour(self):
        from prospects.models import Prospect
        return Prospect.objects.du_jour().filter(commercial=self)

    def convertir_prospect_en_client(self, prospect, agent=None, **client_data):
        """
        Convertit un prospect en client.
        Archive le prospect (statut CONVERTI) et cree la fiche client.
        """
        from clients.models import Client
        from travelpro.global_data.enum_choices import ProspectStatutChoices

        if not prospect.est_convertible():
            raise ValueError("Ce prospect est deja converti.")

        client = Client.objects.create(
            prospect_origine=prospect,
            nom_complet=prospect.nom_complet,
            email=prospect.email,
            telephone=prospect.telephone,
            agent=agent,
            **client_data,
        )
        prospect.statut = ProspectStatutChoices.CONVERTI
        prospect.save(update_fields=["statut", "updated_at"])
        return client


# ─────────────────────────────────────────────────────────────
# PROXY : AgentVoyage
# ─────────────────────────────────────────────────────────────

class AgentVoyage(User):
    """
    Proxy — Agent de voyage.
    Cree les devis et factures.
    Soumet les factures au Directeur pour validation.
    Enregistre les paiements sur les factures VALIDEES.
    Ne peut pas valider lui-meme ses propres factures.
    """

    objects = AgentVoyageManager()

    class Meta:
        proxy               = True
        verbose_name        = "Agent de voyage"
        verbose_name_plural = "Agents de voyage"

    def get_clients(self):
        from clients.models import Client
        return Client.objects.par_agent(self)

    def get_factures_brouillon(self):
        from travelpro.facturations.models import Facture
        from travelpro.global_data.enum_choices import FactureStatutChoices
        return Facture.objects.par_agent(self).filter(
            statut=FactureStatutChoices.BROUILLON
        )

    def get_factures_soumises(self):
        from facturations.models import Facture
        from travelpro.global_data.enum_choices import FactureStatutChoices
        return Facture.objects.par_agent(self).filter(
            statut=FactureStatutChoices.SOUMISE
        )

    def get_factures_rejetees(self):
        from facturations.models import Facture
        from travelpro.global_data.enum_choices import FactureStatutChoices
        return Facture.objects.par_agent(self).filter(
            statut=FactureStatutChoices.REJETEE
        )

    def get_ca_personnel(self):
        from facturations.models import Facture
        return Facture.objects.par_agent(self).ca_encaisse()


# ─────────────────────────────────────────────────────────────
# PROXY : Directeur
# ─────────────────────────────────────────────────────────────

class Directeur(User):
    """
    Proxy — Directeur.
    Valide ou rejette les factures soumises par les Agents.
    Consulte le chiffre d'affaires, les tableaux de bord et les rapports.
    """

    objects = DirecteurManager()

    class Meta:
        proxy               = True
        verbose_name        = "Directeur"
        verbose_name_plural = "Directeurs"

    def valider_facture(self, facture):
        """
        Valide une facture SOUMISE.
        Passe le statut a VALIDEE et notifie l'Agent.
        """
        from travelpro.global_data.enum_choices import FactureStatutChoices
        from travelpro.global_data.email import send_facture_validee

        if facture.statut != FactureStatutChoices.SOUMISE:
            raise ValueError("Seules les factures SOUMISES peuvent etre validees.")

        facture.statut      = FactureStatutChoices.VALIDEE
        facture.validee_par = self
        facture.save(update_fields=["statut", "validee_par", "updated_at"])
        send_facture_validee(facture)

    def rejeter_facture(self, facture, motif: str):
        """
        Rejette une facture SOUMISE avec un motif obligatoire.
        Passe le statut a REJETEE et notifie l'Agent.
        """
        from travelpro.global_data.enum_choices import FactureStatutChoices
        from travelpro.global_data.email import send_facture_rejetee

        if facture.statut != FactureStatutChoices.SOUMISE:
            raise ValueError("Seules les factures SOUMISES peuvent etre rejetees.")
        if not motif or not motif.strip():
            raise ValueError("Le motif de rejet est obligatoire.")

        facture.statut      = FactureStatutChoices.REJETEE
        facture.motif_rejet = motif.strip()
        facture.validee_par = self
        facture.save(update_fields=["statut", "motif_rejet", "validee_par", "updated_at"])
        send_facture_rejetee(facture)

    def get_factures_a_valider(self):
        from facturations.models import Facture
        return Facture.objects.soumises()

    def get_ca_global(self):
        from facturations.models import Facture
        return Facture.objects.ca_encaisse()

    def get_ca_mois(self):
        from facturations.models import Facture
        return Facture.objects.ca_encaisse_mois()

    def get_ca_annee(self, annee=None):
        from facturations.models import Facture
        return Facture.objects.ca_encaisse_annee(annee)

    def get_ca_par_agent(self, annee=None):
        from facturations.models import Facture
        return Facture.objects.ca_par_agent(annee)

    def get_impayes(self):
        from facturations.models import Facture
        return Facture.objects.en_retard()


# ─────────────────────────────────────────────────────────────
# PROXY : Administrateur
# ─────────────────────────────────────────────────────────────

class Administrateur(User):
    """
    Proxy — Administrateur.
    Vue globale sur l'ensemble du systeme.
    Gere les comptes utilisateurs, la configuration et les logs.
    N'intervient pas dans les workflows metier.
    """

    objects = AdministrateurManager()

    class Meta:
        proxy               = True
        verbose_name        = "Administrateur"
        verbose_name_plural = "Administrateurs"

    def creer_utilisateur(self, email, password, role, **kwargs):
        """Cree un nouveau compte utilisateur avec envoi des identifiants."""
        from travelpro.global_data.email import send_bienvenue_utilisateur
        user = User.objects.create_user(
            email=email,
            password=password,
            role=role,
            **kwargs,
        )
        send_bienvenue_utilisateur(user, password)
        return user

    def desactiver_compte(self, user):
        """Desactive un compte sans supprimer les donnees."""
        user.soft_delete()

    def reactiver_compte(self, user):
        """Reactive un compte desactive."""
        user.restore()

    def get_tous_utilisateurs(self):
        return User.all_objects.all()

    def get_tous_prospects(self):
        from prospects.models import Prospect
        return Prospect.objects.all()

    def get_tous_clients(self):
        from clients.models import Client
        return Client.objects.all()

    def get_toutes_factures(self):
        from facturations.models import Facture
        return Facture.objects.all()

    def get_logs(self):
        from travelpro.core.models import LogActivite
        return LogActivite.objects.all()