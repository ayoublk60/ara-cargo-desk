"""Modèle de données minimal : navire, cargaison, charte-partie, événements.

Toutes les données utilisées avec ce modèle sont fictives.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from zoneinfo import ZoneInfo

from errors import BilingualError

# HYPOTHÈSE MÉTIER : toutes les heures sont exprimées dans le fuseau de Paris
# (Europe/Paris, avec passage heure d'été / heure d'hiver).
# Choix de simplification : les ports ARA sont dans ce même fuseau.
PORT_TZ = ZoneInfo("Europe/Paris")


def check_period(kind_fr, kind_en, start, end, reason):
    """Lève une erreur (ValueError) si la fin n'est pas strictement après le début."""
    if end <= start:
        raise BilingualError(
            fr=f'{kind_fr} "{reason}" : la fin ({end:%d/%m/%Y %H:%M}) doit être '
            f"après le début ({start:%d/%m/%Y %H:%M})",
            en=f'{kind_en} "{reason}": the end ({end:%d/%m/%Y %H:%M}) must be '
            f"after the start ({start:%d/%m/%Y %H:%M})",
        )


@dataclass
class Vessel:
    """Le navire (caractéristiques fictives)."""

    name: str
    loa_m: float  # longueur hors tout (Length Overall), en mètres
    beam_m: float  # largeur, en mètres
    max_draft_m: float  # tirant d'eau maximal, en mètres
    dwt_max_mt: float  # port en lourd maximal (deadweight), en tonnes métriques


@dataclass
class Cargo:
    """La cargaison."""

    product: str  # ex. "diesel"
    quantity_mt: float  # tonnes métriques


@dataclass
class CharterParty:
    """Les termes commerciaux de la charte-partie."""

    # HYPOTHÈSE MÉTIER : le laytime autorisé est une durée fixe en heures,
    # pas un calcul à partir d'une cadence (tonnes par jour).
    laytime_allowed_hours: float
    demurrage_rate_usd_per_day: float
    # HYPOTHÈSE DU PROJET : délai pour réclamer le demurrage, en jours après
    # OPS_END. 90 jours est une VALEUR FICTIVE par défaut (ordre de grandeur
    # cité dans la pratique ; chaque charte fixe sa propre durée, voir README).
    # Champ avec valeur par défaut : il doit venir après les autres.
    time_bar_days: int = 90
    # HYPOTHÈSE D'ÉCOLE : délai de grâce après la NOR, en heures (clause 6 de
    # l'ASBATANKVOY : 6 h par défaut). Chaque charte peut fixer le sien.
    # Valeur négative refusée (voir __post_init__).
    nor_grace_hours: float = 6

    def __post_init__(self):
        """Contrôles de cohérence, faits automatiquement à la création.

        Les valeurs à 0 sont acceptées, sauf pour le taux de demurrage.
        """
        if self.laytime_allowed_hours < 0:
            raise BilingualError(
                fr=f"Laytime alloué négatif : {self.laytime_allowed_hours} h",
                en=f"Negative laytime allowed: {self.laytime_allowed_hours} h",
            )
        if self.demurrage_rate_usd_per_day <= 0:
            raise BilingualError(
                fr="Taux de demurrage négatif ou nul : "
                f"{self.demurrage_rate_usd_per_day} USD/jour",
                en="Demurrage rate must be above zero: "
                f"{self.demurrage_rate_usd_per_day} USD/day",
            )
        if self.nor_grace_hours < 0:
            raise BilingualError(
                fr=f"Délai de grâce négatif : {self.nor_grace_hours} h",
                en=f"Negative grace period: {self.nor_grace_hours} h",
            )
        if self.time_bar_days < 0:
            raise BilingualError(
                fr=f"Time bar négatif : {self.time_bar_days} jours",
                en=f"Negative time bar: {self.time_bar_days} days",
            )


class EventType(Enum):
    """Les types d'événements de la chronologie."""

    NOR_TENDERED = "NOR"
    OPS_START = "début chargement/déchargement"
    OPS_END = "fin chargement/déchargement"
    # Événements de l'ASBATANKVOY (hypothèses d'école, voir README).
    # BERTH_ALL_FAST sert au début du laytime (OPS_START à défaut).
    # HOSES_DISCONNECTED n'est pas encore utilisé : la fin reste OPS_END.
    BERTH_ALL_FAST = "arrivée à quai"  # navire amarré au poste (clause 6)
    HOSES_DISCONNECTED = "déconnexion des tuyaux"  # fin du laytime (clause 11)


@dataclass
class Event:
    """Un événement daté de la chronologie (timestamp en heure de Paris)."""

    type: EventType
    timestamp: datetime


@dataclass
class Interruption:
    """Une période d'arrêt (dates en heure de Paris).

    Ex. : panne du navire, vidange du ballast (clause 7 de l'ASBATANKVOY,
    hypothèses d'école, voir README).
    """

    start: datetime
    end: datetime
    reason: str  # motif, en texte libre (ex. "panne du navire")

    def __post_init__(self):
        check_period(
            "Interruption", "Interruption", self.start, self.end, self.reason
        )


@dataclass
class ReducedRatePeriod:
    """Une période où le taux de demurrage est réduit (dates en heure de Paris).

    Ex. : tempête, incendie, grève, avec un facteur 0.5 (clause 8 de
    l'ASBATANKVOY, hypothèses d'école, voir README).
    """

    start: datetime
    end: datetime
    factor: float  # multiplicateur du taux (ex. 0.5 = demi-taux)
    reason: str  # motif, en texte libre (ex. "tempête")

    def __post_init__(self):
        check_period(
            "Période à taux réduit",
            "Reduced-rate period",
            self.start,
            self.end,
            self.reason,
        )
        # Bornes comprises : 0 (demurrage non facturé) et 1 (pas de réduction)
        if not 0 <= self.factor <= 1:
            raise BilingualError(
                fr=f'Facteur de taux réduit hors de [0 ; 1] pour "{self.reason}" : '
                f"{self.factor}",
                en=f'Reduced-rate factor outside [0, 1] for "{self.reason}": '
                f"{self.factor}",
            )
