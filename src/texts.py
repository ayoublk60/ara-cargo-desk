"""Textes de l'interface, en anglais et en français.

Un dictionnaire par langue, avec les mêmes clés dans les deux.
Aucun calcul ici.
"""

TEXTS = {
    "en": {
        "warning": "Fictitious data, simplified teaching assumptions",
        "intro": (
            "Laytime, demurrage and margin for a diesel cargo sold CIF. "
            "The seller bears the demurrage (project assumption)."
        ),
        # Saisie
        "timeline": "Timeline (Paris time)",
        "has_berth": "Enter BERTH_ALL_FAST (optional)",
        "no_berth": "Without BERTH_ALL_FAST, OPS_START is used as the berthing time.",
        "stoppages": "Breakdowns and storms (optional)",
        "type": "Type",
        "breakdown": "Vessel breakdown",
        "storm": "Storm",
        "breakdown_help": "Stops laytime, but has no effect once on demurrage.",
        "storm_help": (
            "Does not stop laytime. Halves the price of the same number of "
            "demurrage hours, even if it happens during laytime."
        ),
        "start": "Start",
        "end": "End",
        "remove": "Remove",
        "add": "Add an event",
        "charter": "Charter party",
        "laytime_allowed": "Laytime allowed (h)",
        "demurrage_rate": "Demurrage rate (USD/day)",
        "grace": "Grace period after NOR (h)",
        "cargo": "Cargo",
        "quantity": "Quantity (t)",
        "fob_price": "FOB price (USD/t)",
        "cif_price": "CIF price (USD/t)",
        "flat_rate": "Flat rate (USD/t)",
        "worldscale": "WS (points)",
        "insurance_rate": "Insurance rate (0.002 = 0.2%)",
        "calculate": "Calculate",
        # Résultat
        "laytime_header": "Laytime and demurrage",
        "laytime_start": "Laytime start",
        "used_hours": "Laytime used",
        "demurrage_hours": "Time on demurrage",
        "demurrage_amount": "Demurrage amount",
        "full_rate_hours": "Of which at full rate",
        "reduced_rate_hours": "Of which at reduced rate",
        "of_rate": "of the rate",
        "margin_header": "Margin",
        "item": "Item",
        "amount": "Amount (USD)",
        "revenue": "Revenue (CIF sale)",
        "purchase": "− FOB purchase",
        "freight": "− Freight",
        "insurance": "− Insurance",
        "demurrage": "− Demurrage",
        "margin": "= Margin",
        "margin_per_tonne": "Margin per tonne",
        "share": "Share of margin absorbed by demurrage",
        "not_applicable": "Not applicable",
        "share_info": (
            "Share not applicable: the margin before demurrage is zero or negative."
        ),
    },
    "fr": {
        "warning": "Données fictives, hypothèses d'école",
        "intro": (
            "Laytime, demurrage et marge d'une cargaison de diesel vendue CIF. "
            "Le vendeur supporte le demurrage (hypothèse du projet)."
        ),
        # Saisie
        "timeline": "Chronologie (heure de Paris)",
        "has_berth": "Renseigner BERTH_ALL_FAST (optionnel)",
        "no_berth": "Sans BERTH_ALL_FAST, l'arrivée à quai est OPS_START.",
        "stoppages": "Pannes et tempêtes (optionnel)",
        "type": "Type",
        "breakdown": "Panne du navire",
        "storm": "Tempête",
        "breakdown_help": (
            "Arrête le laytime, mais n'a plus d'effet une fois en demurrage."
        ),
        "storm_help": (
            "N'arrête pas le laytime. Réduit de moitié le prix d'autant d'heures "
            "de demurrage, même si elle tombe pendant le laytime."
        ),
        "start": "Début",
        "end": "Fin",
        "remove": "Retirer",
        "add": "Ajouter un événement",
        "charter": "Charte",
        "laytime_allowed": "Laytime alloué (h)",
        "demurrage_rate": "Taux de demurrage (USD/jour)",
        "grace": "Délai de grâce (h)",
        "cargo": "Cargaison",
        "quantity": "Quantité (t)",
        "fob_price": "Prix FOB (USD/t)",
        "cif_price": "Prix CIF (USD/t)",
        "flat_rate": "Flat rate (USD/t)",
        "worldscale": "WS (points)",
        "insurance_rate": "Taux d'assurance (0,002 = 0,2 %)",
        "calculate": "Calculer",
        # Résultat
        "laytime_header": "Laytime et demurrage",
        "laytime_start": "Début du laytime",
        "used_hours": "Heures utilisées",
        "demurrage_hours": "Heures de demurrage",
        "demurrage_amount": "Montant du demurrage",
        "full_rate_hours": "Dont heures à taux plein",
        "reduced_rate_hours": "Dont heures à taux réduit",
        "of_rate": "du taux",
        "margin_header": "Marge",
        "item": "Poste",
        "amount": "Montant (USD)",
        "revenue": "Revenu (vente CIF)",
        "purchase": "− Achat FOB",
        "freight": "− Fret",
        "insurance": "− Assurance",
        "demurrage": "− Demurrage",
        "margin": "= Marge",
        "margin_per_tonne": "Marge par tonne",
        "share": "Part de la marge absorbée par le demurrage",
        "not_applicable": "Non applicable",
        "share_info": (
            "Part non applicable : la marge sans demurrage est nulle ou négative."
        ),
    },
}


def format_number(value, language, decimals=0):
    """Affichage seulement : 1234.5 -> '1,234.5' en anglais, '1 234,5' en français."""
    text = f"{value:,.{decimals}f}"
    if language == "fr":
        text = text.replace(",", " ").replace(".", ",")
    return text


def format_percent(fraction, language, decimals=0):
    """Affichage seulement : 0.144 -> '14.4%' en anglais, '14,4 %' en français."""
    text = f"{fraction:.{decimals}%}"
    if language == "fr":
        text = text.replace(".", ",").replace("%", " %")
    return text
