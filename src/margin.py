"""Coût et marge d'une cargaison vendue CIF (v1).

Toutes les valeurs utilisées avec ce module sont FICTIVES.
Les règles appliquées sont des HYPOTHÈSES MÉTIER, listées dans le README
(section « Coût et marge »).

Le demurrage est une entrée : on y passe le montant renvoyé par
compute_laytime (module laytime). Ce module ne dépend pas de laytime.
"""

from dataclasses import dataclass

from errors import BilingualError

# HYPOTHÈSE MÉTIER (source : cours) : l'assurance couvre 110 % de la valeur
# de la facture de vente CIF.
INSURANCE_COVER = 1.10


@dataclass
class CargoDeal:
    """Les entrées d'une cargaison achetée FOB et vendue CIF (valeurs fictives)."""

    quantity_mt: float  # tonnes métriques
    fob_price_usd_per_mt: float  # prix d'achat FOB, USD/t
    cif_price_usd_per_mt: float  # prix de vente CIF, USD/t
    flat_rate_usd_per_mt: float  # flat rate Worldscale, USD/t (fictif)
    worldscale_points: float  # WS en points : 120 = 120 % du flat rate
    insurance_rate: float  # taux d'assurance : 0,2 % = 0.002
    # HYPOTHÈSE DU PROJET : le vendeur supporte le demurrage et ne le
    # refacture pas à l'acheteur. 0 par défaut : compute_cargo_result le
    # remplace par le montant calculé par le moteur de laytime.
    demurrage_usd: float = 0

    def __post_init__(self):
        """Contrôles de cohérence, faits automatiquement à la création.

        Les valeurs à 0 sont acceptées, sauf pour la quantité et le WS.
        """
        if self.quantity_mt <= 0:
            raise BilingualError(
                fr=f"Quantité négative ou nulle : {self.quantity_mt} t",
                en=f"Quantity must be above zero: {self.quantity_mt} t",
            )
        if self.fob_price_usd_per_mt < 0:
            raise BilingualError(
                fr=f"Prix d'achat FOB négatif : {self.fob_price_usd_per_mt} USD/t",
                en=f"Negative FOB purchase price: {self.fob_price_usd_per_mt} USD/t",
            )
        if self.cif_price_usd_per_mt < 0:
            raise BilingualError(
                fr=f"Prix de vente CIF négatif : {self.cif_price_usd_per_mt} USD/t",
                en=f"Negative CIF sale price: {self.cif_price_usd_per_mt} USD/t",
            )
        if self.flat_rate_usd_per_mt < 0:
            raise BilingualError(
                fr=f"Flat rate négatif : {self.flat_rate_usd_per_mt} USD/t",
                en=f"Negative flat rate: {self.flat_rate_usd_per_mt} USD/t",
            )
        if self.worldscale_points <= 0:
            raise BilingualError(
                fr=f"WS négatif ou nul : {self.worldscale_points}",
                en=f"WS must be above zero: {self.worldscale_points}",
            )
        if self.insurance_rate < 0:
            raise BilingualError(
                fr=f"Taux d'assurance négatif : {self.insurance_rate}",
                en=f"Negative insurance rate: {self.insurance_rate}",
            )
        if self.demurrage_usd < 0:
            raise BilingualError(
                fr=f"Demurrage négatif : {self.demurrage_usd} USD",
                en=f"Negative demurrage: {self.demurrage_usd} USD",
            )


@dataclass
class MarginBreakdown:
    """Le détail de chaque poste, en USD (sauf mention USD/t)."""

    revenue_usd: float
    purchase_usd: float
    freight_usd_per_mt: float
    freight_usd: float
    insurance_usd: float
    demurrage_usd: float
    margin_usd: float
    margin_usd_per_mt: float


def compute_margin(deal):
    """Calcule le détail de la marge d'une cargaison vendue CIF.

    HYPOTHÈSES MÉTIER (voir README) :
    - revenu = prix CIF x tonnes ;
    - achat = prix FOB x tonnes ;
    - fret = flat rate x WS / 100 x tonnes ;
    - assurance = taux x 110 % x valeur de la facture de vente (le revenu) ;
    - marge = revenu - achat - fret - assurance - demurrage ;
    - pas de financement, de qualité, de pertes, d'inspection, ni de
      quantité minimale ou d'overage du WS ;
    - aucun arrondi : on garde les flottants, seul l'affichage arrondira.
    """
    revenue = deal.cif_price_usd_per_mt * deal.quantity_mt
    purchase = deal.fob_price_usd_per_mt * deal.quantity_mt
    freight_per_mt = deal.flat_rate_usd_per_mt * deal.worldscale_points / 100
    freight = freight_per_mt * deal.quantity_mt
    insurance = deal.insurance_rate * INSURANCE_COVER * revenue
    margin = revenue - purchase - freight - insurance - deal.demurrage_usd

    return MarginBreakdown(
        revenue_usd=revenue,
        purchase_usd=purchase,
        freight_usd_per_mt=freight_per_mt,
        freight_usd=freight,
        insurance_usd=insurance,
        demurrage_usd=deal.demurrage_usd,
        margin_usd=margin,
        margin_usd_per_mt=margin / deal.quantity_mt,
    )
