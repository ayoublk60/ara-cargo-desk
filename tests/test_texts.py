"""Tests des textes et des formats de l'interface (aucun calcul métier)."""

from texts import TEXTS, format_number, format_percent


def test_memes_cles_dans_les_deux_langues():
    # Une clé oubliée dans une langue ferait planter l'interface
    assert TEXTS["en"].keys() == TEXTS["fr"].keys()


def test_format_des_nombres():
    assert format_number(1234567.8, "en") == "1,234,568"
    assert format_number(1234567.8, "fr") == "1 234 568"
    assert format_number(1234.5, "en", 2) == "1,234.50"
    assert format_number(1234.5, "fr", 2) == "1 234,50"


def test_format_des_pourcentages():
    assert format_percent(0.144, "en", 1) == "14.4%"
    assert format_percent(0.144, "fr", 1) == "14,4 %"
