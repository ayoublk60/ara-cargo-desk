"""Tests du lien entre le laytime et la marge d'une cargaison vendue CIF.

Cas FICTIFS. Les résultats attendus viennent de calculs faits à la main.
Hypothèses métier : voir README, section « Du laytime à la marge ».
"""

from datetime import datetime

import pytest

from cargo_result import compute_cargo_result
from margin import CargoDeal
from models import (
    PORT_TZ,
    CharterParty,
    Event,
    EventType,
    Interruption,
    ReducedRatePeriod,
)


def paris(year, month, day, hour):
    """Raccourci : une date à l'heure pile, dans le fuseau de Paris."""
    return datetime(year, month, day, hour, tzinfo=PORT_TZ)


def charte_cas_o():
    return CharterParty(
        laytime_allowed_hours=24,
        demurrage_rate_usd_per_day=25_000,
        nor_grace_hours=6,
    )


def events_cas_o():
    return [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 8, 14)),  # jeudi 14:00
    ]


def deal_cas_o(**changes):
    """Cargaison du cas O, sans demurrage : c'est le moteur qui le calcule."""
    values = dict(
        quantity_mt=37_000,
        fob_price_usd_per_mt=700,
        cif_price_usd_per_mt=735,
        flat_rate_usd_per_mt=20,
        worldscale_points=120,
        insurance_rate=0.002,
    )
    values.update(changes)
    return CargoDeal(**values)


def test_cas_o_demurrage_du_laytime_dans_la_marge():
    result = compute_cargo_result(charte_cas_o(), events_cas_o(), deal_cas_o())

    # Départ = min(lundi 14:00, lundi 15:00) = lundi 14:00 -> jeudi 14:00 = 72 h
    assert result.laytime.used_hours == pytest.approx(72)
    # 72 h - 24 h autorisées
    assert result.laytime.demurrage_hours == pytest.approx(48)
    # 25 000 x 48 / 24
    assert result.laytime.demurrage_usd == pytest.approx(50_000)

    # Le demurrage du moteur est bien celui utilisé dans la marge
    assert result.margin.demurrage_usd == pytest.approx(50_000)
    assert result.margin_without_demurrage_usd == pytest.approx(347_171)
    # 347 171 - 50 000
    assert result.margin.margin_usd == pytest.approx(297_171)
    # 297 171 / 37 000 = 8,03165 (arrondi à 5 décimales)
    assert result.margin.margin_usd_per_mt == pytest.approx(8.03165, abs=0.000005)
    # 50 000 / 347 171 = 14,4 % (arrondi à 0,1 point)
    assert result.demurrage_share == pytest.approx(0.144, abs=0.0005)


def test_part_absorbee_none_si_marge_sans_demurrage_negative():
    # Prix CIF = prix FOB : le fret et l'assurance ne sont pas couverts,
    # la marge est négative même sans demurrage -> la part n'a pas de sens
    deal = deal_cas_o(cif_price_usd_per_mt=700)
    result = compute_cargo_result(charte_cas_o(), events_cas_o(), deal)
    assert result.margin_without_demurrage_usd < 0
    assert result.demurrage_share is None


def test_demurrage_saisi_dans_la_cargaison_refuse():
    # Le demurrage vient du moteur : un montant saisi à la main est refusé
    with pytest.raises(ValueError, match="Demurrage déjà saisi"):
        compute_cargo_result(
            charte_cas_o(), events_cas_o(), deal_cas_o(demurrage_usd=6_250)
        )


def test_cas_o_debut_du_laytime():
    result = compute_cargo_result(charte_cas_o(), events_cas_o(), deal_cas_o())
    # min(NOR + 6 h = lundi 14:00, OPS_START = lundi 15:00) = lundi 14:00
    assert result.laytime_start == paris(2026, 1, 5, 14)


# --- Heures de demurrage à taux plein et à taux réduit ----------------------
# Mêmes cas D, F et J que dans test_laytime.py (calculés à la main).


def events_cas_d_f_j():
    return [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 7, 2)),  # mercredi 02:00
    ]


def test_cas_d_heures_taux_plein_et_reduit():
    # Tempête mardi 20:00-22:00, pendant le demurrage
    storm = ReducedRatePeriod(paris(2026, 1, 6, 20), paris(2026, 1, 6, 22), 0.5, "tempête")
    result = compute_cargo_result(
        charte_cas_o(), events_cas_d_f_j(), deal_cas_o(), reduced_rate_periods=[storm]
    )
    # 12 h de demurrage = 10 h à taux plein + 2 h de tempête
    assert result.laytime.full_rate_hours == pytest.approx(10)
    assert result.laytime.reduced_rate_hours == pytest.approx(2)


def test_cas_f_heures_taux_plein_et_reduit():
    # Tempête mardi 08:00-10:00, pendant le laytime : même effet
    storm = ReducedRatePeriod(paris(2026, 1, 6, 8), paris(2026, 1, 6, 10), 0.5, "tempête")
    result = compute_cargo_result(
        charte_cas_o(), events_cas_d_f_j(), deal_cas_o(), reduced_rate_periods=[storm]
    )
    # 12 h de demurrage = 10 h à taux plein + 2 h à taux réduit
    assert result.laytime.full_rate_hours == pytest.approx(10)
    assert result.laytime.reduced_rate_hours == pytest.approx(2)


def test_cas_j_heures_taux_plein_et_reduit():
    # Panne lundi 20:00-23:00 ; tempête lundi 22:00 - mardi 01:00
    breakdown = Interruption(paris(2026, 1, 5, 20), paris(2026, 1, 5, 23), "panne du navire")
    storm = ReducedRatePeriod(paris(2026, 1, 5, 22), paris(2026, 1, 6, 1), 0.5, "tempête")
    result = compute_cargo_result(
        charte_cas_o(), events_cas_d_f_j(), deal_cas_o(), [breakdown], [storm]
    )
    # Tempête de 3 h dont 1 h pendant la panne -> 2 h à taux réduit
    # 9 h de demurrage - 2 h = 7 h à taux plein
    assert result.laytime.full_rate_hours == pytest.approx(7)
    assert result.laytime.reduced_rate_hours == pytest.approx(2)


def test_cas_o_sans_tempete_tout_a_taux_plein():
    result = compute_cargo_result(charte_cas_o(), events_cas_o(), deal_cas_o())
    assert result.laytime.full_rate_hours == pytest.approx(48)
    assert result.laytime.reduced_rate_hours == pytest.approx(0)
