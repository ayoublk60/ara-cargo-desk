"""Tests des messages d'erreur en français et en anglais.

Pas de calcul ici : on vérifie seulement le texte des messages.
Les versions françaises sont déjà vérifiées par les autres fichiers de tests.
"""

from datetime import datetime

import pytest

from cargo_result import compute_cargo_result
from errors import BilingualError
from laytime import compute_laytime
from margin import CargoDeal
from models import (
    PORT_TZ,
    CharterParty,
    Event,
    EventType,
    Interruption,
    ReducedRatePeriod,
)


def hour(value):
    """Mardi 6 janvier 2026 à l'heure donnée (heure de Paris)."""
    return datetime(2026, 1, 6, value, tzinfo=PORT_TZ)


def charter_party(**changes):
    values = {"laytime_allowed_hours": 24, "demurrage_rate_usd_per_day": 25_000}
    return CharterParty(**(values | changes))


def deal(**changes):
    values = {
        "quantity_mt": 37_000,
        "fob_price_usd_per_mt": 700,
        "cif_price_usd_per_mt": 735,
        "flat_rate_usd_per_mt": 20,
        "worldscale_points": 120,
        "insurance_rate": 0.002,
    }
    return CargoDeal(**(values | changes))


def events(ops_end=20):
    return [
        Event(EventType.NOR_TENDERED, hour(1)),
        Event(EventType.OPS_START, hour(8)),
        Event(EventType.OPS_END, hour(ops_end)),
    ]


def storm(start, end, factor=0.5):
    return ReducedRatePeriod(hour(start), hour(end), factor, "storm")


def breakdown(start, end):
    return Interruption(hour(start), hour(end), "breakdown")


def test_l_erreur_bilingue_reste_une_value_error():
    error = BilingualError(fr="Bonjour", en="Hello")
    assert isinstance(error, ValueError)
    assert str(error) == "Bonjour"
    assert error.fr == "Bonjour"
    assert error.en == "Hello"


# Chaque ligne : une action qui doit échouer, et son message en anglais.
# lambda retarde l'action : elle est lancée dans le test, pas ici.
@pytest.mark.parametrize(
    "action, message",
    [
        (
            lambda: charter_party(laytime_allowed_hours=-1),
            "Negative laytime allowed: -1 h",
        ),
        (
            lambda: charter_party(demurrage_rate_usd_per_day=0),
            "Demurrage rate must be above zero: 0 USD/day",
        ),
        (lambda: charter_party(nor_grace_hours=-1), "Negative grace period: -1 h"),
        (lambda: charter_party(time_bar_days=-1), "Negative time bar: -1 days"),
        (
            lambda: breakdown(5, 2),
            'Interruption "breakdown": the end (06/01/2026 02:00) must be after '
            "the start (06/01/2026 05:00)",
        ),
        (
            lambda: storm(5, 2),
            'Reduced-rate period "storm": the end (06/01/2026 02:00) must be after '
            "the start (06/01/2026 05:00)",
        ),
        (
            lambda: storm(2, 5, factor=1.5),
            'Reduced-rate factor outside [0, 1] for "storm": 1.5',
        ),
        (
            lambda: compute_laytime(charter_party(), events()[:2]),
            "Missing event: OPS_END",
        ),
        (
            lambda: compute_laytime(charter_party(), events(ops_end=7)),
            "OPS_END (06/01/2026 07:00) must be after OPS_START (06/01/2026 08:00)",
        ),
        (
            lambda: compute_laytime(
                charter_party(), events(), [breakdown(2, 5), breakdown(4, 6)]
            ),
            'Overlapping interruptions: "breakdown" '
            '(06/01/2026 02:00 - 06/01/2026 05:00) and "breakdown" '
            "(06/01/2026 04:00 - 06/01/2026 06:00)",
        ),
        (
            lambda: compute_laytime(
                charter_party(), events(), (), [storm(2, 5), storm(4, 6)]
            ),
            'Overlapping reduced-rate periods: "storm" '
            '(06/01/2026 02:00 - 06/01/2026 05:00) and "storm" '
            "(06/01/2026 04:00 - 06/01/2026 06:00)",
        ),
        (
            lambda: compute_laytime(
                charter_party(), events(), (), [storm(2, 3), storm(4, 5, factor=0.2)]
            ),
            "Different reduced-rate factors: [0.2, 0.5]",
        ),
        (lambda: deal(quantity_mt=0), "Quantity must be above zero: 0 t"),
        (
            lambda: deal(fob_price_usd_per_mt=-1),
            "Negative FOB purchase price: -1 USD/t",
        ),
        (lambda: deal(cif_price_usd_per_mt=-1), "Negative CIF sale price: -1 USD/t"),
        (lambda: deal(flat_rate_usd_per_mt=-1), "Negative flat rate: -1 USD/t"),
        (lambda: deal(worldscale_points=0), "WS must be above zero: 0"),
        (lambda: deal(insurance_rate=-1), "Negative insurance rate: -1"),
        (lambda: deal(demurrage_usd=-1), "Negative demurrage: -1 USD"),
        (
            lambda: compute_cargo_result(
                charter_party(), events(), deal(demurrage_usd=6_250)
            ),
            "Demurrage already entered in the cargo: 6250 USD. "
            "It must stay at 0, because the laytime engine calculates it",
        ),
    ],
)
def test_message_en_anglais(action, message):
    with pytest.raises(BilingualError) as caught:
        action()
    assert caught.value.en == message
