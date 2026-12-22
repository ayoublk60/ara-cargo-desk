"""Lien entre le laytime et la marge d'une cargaison vendue CIF.

Le demurrage calculé par le moteur de laytime alimente le calcul de marge.
Toutes les valeurs utilisées avec ce module sont FICTIVES.
"""

from dataclasses import dataclass, replace
from datetime import datetime

from laytime import compute_laytime, find_laytime_start
from margin import MarginBreakdown, compute_margin


@dataclass
class LaytimeResult:
    """Le résultat de compute_laytime, avec un nom pour chaque valeur."""

    used_hours: float
    demurrage_hours: float
    demurrage_usd: float


@dataclass
class CargoResult:
    """Le résultat complet d'une cargaison : laytime, marge, poids du retard."""

    laytime_start: datetime  # heure de Paris
    laytime: LaytimeResult
    margin: MarginBreakdown  # marge avec le demurrage calculé
    margin_without_demurrage_usd: float
    # Fraction : 0.144 = 14,4 %. Peut dépasser 1 si le demurrage dépasse la
    # marge. None si la marge sans demurrage est nulle ou négative.
    demurrage_share: float | None


def compute_cargo_result(
    charter_party, events, deal, interruptions=(), reduced_rate_periods=()
):
    """Calcule le laytime, puis la marge avec le demurrage obtenu.

    HYPOTHÈSES DU PROJET (voir README) :
    - le vendeur supporte tout le demurrage et ne le refacture pas ;
    - le demurrage vient du moteur : si deal.demurrage_usd n'est pas 0,
      une ValueError est levée ;
    - part absorbée = demurrage / marge sans demurrage. Si cette marge est
      nulle ou négative, la part n'a pas de sens : on renvoie None.
    """
    if deal.demurrage_usd != 0:
        raise ValueError(
            f"Demurrage déjà saisi dans la cargaison : {deal.demurrage_usd} USD. "
            "Il doit rester à 0, car le moteur de laytime le calcule"
        )

    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charter_party, events, interruptions, reduced_rate_periods
    )

    margin_without_demurrage = compute_margin(deal).margin_usd
    # replace crée une copie de deal avec le demurrage calculé : la cargaison
    # passée par l'utilisateur n'est pas modifiée
    margin = compute_margin(replace(deal, demurrage_usd=demurrage_usd))

    if margin_without_demurrage > 0:
        demurrage_share = demurrage_usd / margin_without_demurrage
    else:
        demurrage_share = None

    return CargoResult(
        laytime_start=find_laytime_start(charter_party, events),
        laytime=LaytimeResult(used_hours, demurrage_hours, demurrage_usd),
        margin=margin,
        margin_without_demurrage_usd=margin_without_demurrage,
        demurrage_share=demurrage_share,
    )
