"""Tests du module coût et marge (cargaison vendue CIF).

Cas FICTIFS. Les résultats attendus viennent de calculs faits à la main.
Hypothèses métier : voir README, section « Coût et marge ».
"""

import pytest

from margin import CargoDeal, compute_margin


def deal_cas_n(**changes):
    """Cas N (valeurs fictives). `changes` remplace un ou plusieurs champs."""
    values = dict(
        quantity_mt=37_000,
        fob_price_usd_per_mt=700,
        cif_price_usd_per_mt=735,
        flat_rate_usd_per_mt=20,  # flat rate fictif
        worldscale_points=120,  # WS 120 = 120 % du flat rate
        insurance_rate=0.002,  # 0,2 %
        demurrage_usd=6_250,  # supporté par le vendeur
    )
    values.update(changes)
    return CargoDeal(**values)


def test_cas_n_marge_avec_demurrage():
    result = compute_margin(deal_cas_n())

    # 20 x 120 / 100 = 24 $/t ; 24 x 37 000 = 888 000 USD
    assert result.freight_usd_per_mt == pytest.approx(24)
    assert result.freight_usd == pytest.approx(888_000)
    # 735 x 37 000
    assert result.revenue_usd == pytest.approx(27_195_000)
    # 700 x 37 000
    assert result.purchase_usd == pytest.approx(25_900_000)
    # 0,002 x 110 % x 27 195 000
    assert result.insurance_usd == pytest.approx(59_829)
    assert result.demurrage_usd == pytest.approx(6_250)
    # 27 195 000 - 25 900 000 - 888 000 - 59 829 - 6 250
    assert result.margin_usd == pytest.approx(340_921)
    # 340 921 / 37 000
    assert result.margin_usd_per_mt == pytest.approx(9.2140811)


def test_cas_n_marge_sans_demurrage():
    result = compute_margin(deal_cas_n(demurrage_usd=0))
    # 340 921 + 6 250
    assert result.margin_usd == pytest.approx(347_171)


# --- Contrôles de cohérence -------------------------------------------------
# Pas de calcul : on vérifie seulement que l'erreur est levée.


def test_quantite_nulle_refusee():
    with pytest.raises(ValueError, match="Quantité négative ou nulle"):
        deal_cas_n(quantity_mt=0)


def test_quantite_negative_refusee():
    with pytest.raises(ValueError, match="Quantité négative ou nulle"):
        deal_cas_n(quantity_mt=-1)


def test_prix_fob_negatif_refuse():
    with pytest.raises(ValueError, match="Prix d'achat FOB négatif"):
        deal_cas_n(fob_price_usd_per_mt=-1)


def test_prix_cif_negatif_refuse():
    with pytest.raises(ValueError, match="Prix de vente CIF négatif"):
        deal_cas_n(cif_price_usd_per_mt=-1)


def test_flat_rate_negatif_refuse():
    with pytest.raises(ValueError, match="Flat rate négatif"):
        deal_cas_n(flat_rate_usd_per_mt=-1)


def test_ws_nul_refuse():
    with pytest.raises(ValueError, match="WS négatif ou nul"):
        deal_cas_n(worldscale_points=0)


def test_ws_negatif_refuse():
    with pytest.raises(ValueError, match="WS négatif ou nul"):
        deal_cas_n(worldscale_points=-1)


def test_taux_assurance_negatif_refuse():
    with pytest.raises(ValueError, match="Taux d'assurance négatif"):
        deal_cas_n(insurance_rate=-0.001)


def test_demurrage_negatif_refuse():
    with pytest.raises(ValueError, match="Demurrage négatif"):
        deal_cas_n(demurrage_usd=-1)


def test_valeurs_a_zero_acceptees():
    # Prix FOB, prix CIF, flat rate, taux d'assurance et demurrage à 0 :
    # acceptés (pas d'erreur)
    deal_cas_n(
        fob_price_usd_per_mt=0,
        cif_price_usd_per_mt=0,
        flat_rate_usd_per_mt=0,
        insurance_rate=0,
        demurrage_usd=0,
    )
