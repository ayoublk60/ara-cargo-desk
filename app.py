"""Interface Streamlit du projet ARA Cargo Desk.

Aucun calcul ici : la page saisit les données, appelle compute_cargo_result
et affiche le résultat. Toutes les valeurs sont FICTIVES.

Lancement, depuis la racine du projet :
    python -m streamlit run app.py
"""

import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

# Les modules du projet sont dans src/ : on ajoute ce dossier aux endroits
# où Python cherche les imports.
sys.path.insert(0, str(Path(__file__).parent / "src"))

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

BREAKDOWN = "Panne du navire"
STORM = "Tempête"
# HYPOTHÈSE D'ÉCOLE (clause 8 de l'ASBATANKVOY) : demi-taux pour une tempête
STORM_FACTOR = 0.5

# Aide affichée sous le choix du type
EVENT_HELP = {
    BREAKDOWN: "Arrête le laytime, mais n'a plus d'effet une fois en demurrage.",
    STORM: (
        "N'arrête pas le laytime. Réduit de moitié le prix d'autant d'heures "
        "de demurrage, même si elle tombe pendant le laytime."
    ),
}


def format_number(value, decimals=0):
    """Affichage seulement : 1234567.8 -> '1 234 568'."""
    return f"{value:,.{decimals}f}".replace(",", " ").replace(".", ",")


def input_date(label, default, key=None):
    """Champ date et heure. L'heure saisie est une heure de Paris."""
    value = st.datetime_input(
        label, value=default, format="DD/MM/YYYY", step=900, key=key
    )
    return value.replace(tzinfo=PORT_TZ)


def add_event():
    """Ajoute un événement à la liste, avec un numéro jamais réutilisé."""
    st.session_state.event_ids.append(st.session_state.next_event_id)
    st.session_state.next_event_id += 1


def remove_event(event_id):
    """Retire un événement de la liste."""
    st.session_state.event_ids.remove(event_id)


def input_stoppages():
    """Saisie des pannes et des tempêtes : liste de (type, début, fin)."""
    # Streamlit relance tout le fichier à chaque clic : session_state garde
    # la liste des numéros d'événements d'une exécution à l'autre.
    if "event_ids" not in st.session_state:
        st.session_state.event_ids = []
        st.session_state.next_event_id = 1

    stoppages = []
    for event_id in st.session_state.event_ids:
        # Le numéro donne à chaque champ une clé unique : retirer un
        # événement ne mélange pas les valeurs des autres.
        with st.container(border=True):
            left, middle, right = st.columns(3)
            with left:
                kind = st.selectbox("Type", [BREAKDOWN, STORM], key=f"type_{event_id}")
                st.caption(EVENT_HELP[kind])
            with middle:
                start = input_date(
                    "Début", datetime(2026, 1, 6, 2), key=f"start_{event_id}"
                )
            with right:
                end = input_date("Fin", datetime(2026, 1, 6, 5), key=f"end_{event_id}")
                st.button(
                    "Retirer",
                    key=f"remove_{event_id}",
                    on_click=remove_event,
                    args=(event_id,),
                )
        stoppages.append((kind, start, end))

    st.button("Ajouter un événement", on_click=add_event)
    return stoppages


def show_result(result):
    """Affiche le résultat de compute_cargo_result."""
    st.header("Laytime et demurrage")
    left, right = st.columns(2)
    left.metric("Début du laytime", f"{result.laytime_start:%d/%m/%Y %H:%M}")
    right.metric("Heures utilisées", f"{format_number(result.laytime.used_hours, 2)} h")
    left.metric(
        "Heures de demurrage", f"{format_number(result.laytime.demurrage_hours, 2)} h"
    )
    right.metric(
        "Montant du demurrage", f"{format_number(result.laytime.demurrage_usd)} USD"
    )
    left.metric(
        "Dont heures à taux plein",
        f"{format_number(result.laytime.full_rate_hours, 2)} h",
    )
    right.metric(
        f"Dont heures à taux réduit ({STORM_FACTOR:.0%} du taux)",
        f"{format_number(result.laytime.reduced_rate_hours, 2)} h",
    )

    st.header("Marge")
    margin = result.margin
    st.table(
        {
            "Poste": [
                "Revenu (vente CIF)",
                "− Achat FOB",
                "− Fret",
                "− Assurance",
                "− Demurrage",
                "= Marge",
            ],
            "Montant (USD)": [
                format_number(margin.revenue_usd),
                format_number(margin.purchase_usd),
                format_number(margin.freight_usd),
                format_number(margin.insurance_usd),
                format_number(margin.demurrage_usd),
                format_number(margin.margin_usd),
            ],
        }
    )
    left, right = st.columns(2)
    left.metric("Marge par tonne", f"{format_number(margin.margin_usd_per_mt, 2)} USD/t")
    if result.demurrage_share is None:
        right.metric("Part de la marge absorbée par le demurrage", "Non applicable")
        st.info("Part non applicable : la marge sans demurrage est nulle ou négative.")
    else:
        # Le format % affiche la fraction 0.144 sous la forme 14.4%
        share = f"{result.demurrage_share:.1%}".replace(".", ",").replace("%", " %")
        right.metric("Part de la marge absorbée par le demurrage", share)


st.set_page_config(page_title="ARA Cargo Desk")
st.title("ARA Cargo Desk")
st.warning("Données fictives, hypothèses d'école")
st.write(
    "Laytime, demurrage et marge d'une cargaison de diesel vendue CIF. "
    "Le vendeur supporte le demurrage (hypothèse du projet)."
)

# --- Saisie : valeurs pré-remplies avec le cas O (fictif) --------------------
st.header("Chronologie (heure de Paris)")
left, right = st.columns(2)
with left:
    nor = input_date("NOR", datetime(2026, 1, 5, 8))
    ops_start = input_date("OPS_START", datetime(2026, 1, 5, 15))
    ops_end = input_date("OPS_END", datetime(2026, 1, 8, 14))
with right:
    has_berth = st.checkbox("Renseigner BERTH_ALL_FAST (optionnel)")
    if has_berth:
        berth = input_date("BERTH_ALL_FAST", datetime(2026, 1, 5, 15))
    else:
        st.caption("Sans BERTH_ALL_FAST, l'arrivée à quai est OPS_START.")

st.header("Pannes et tempêtes (optionnel)")
stoppages = input_stoppages()

st.header("Charte")
left, middle, right = st.columns(3)
laytime_allowed = left.number_input("Laytime alloué (h)", value=24.0)
demurrage_rate = middle.number_input("Taux de demurrage (USD/jour)", value=25_000.0)
grace_hours = right.number_input("Délai de grâce (h)", value=6.0)

st.header("Cargaison")
left, right = st.columns(2)
quantity = left.number_input("Quantité (t)", value=37_000.0)
fob_price = left.number_input("Prix FOB (USD/t)", value=700.0)
cif_price = left.number_input("Prix CIF (USD/t)", value=735.0)
flat_rate = right.number_input("Flat rate (USD/t)", value=20.0)
worldscale = right.number_input("WS (points)", value=120.0)
insurance_rate = right.number_input(
    "Taux d'assurance (0,002 = 0,2 %)", value=0.002, step=0.0005, format="%.4f"
)

# --- Calcul (fait par src/) et affichage -------------------------------------
if st.button("Calculer", type="primary"):
    events = [
        Event(EventType.NOR_TENDERED, nor),
        Event(EventType.OPS_START, ops_start),
        Event(EventType.OPS_END, ops_end),
    ]
    if has_berth:
        events.append(Event(EventType.BERTH_ALL_FAST, berth))

    try:
        charter_party = CharterParty(
            laytime_allowed_hours=laytime_allowed,
            demurrage_rate_usd_per_day=demurrage_rate,
            nor_grace_hours=grace_hours,
        )
        deal = CargoDeal(
            quantity_mt=quantity,
            fob_price_usd_per_mt=fob_price,
            cif_price_usd_per_mt=cif_price,
            flat_rate_usd_per_mt=flat_rate,
            worldscale_points=worldscale,
            insurance_rate=insurance_rate,
        )
        # Une panne devient une Interruption, une tempête une ReducedRatePeriod
        interruptions = [
            Interruption(start, end, reason=kind)
            for kind, start, end in stoppages
            if kind == BREAKDOWN
        ]
        reduced_rate_periods = [
            ReducedRatePeriod(start, end, factor=STORM_FACTOR, reason=kind)
            for kind, start, end in stoppages
            if kind == STORM
        ]
        result = compute_cargo_result(
            charter_party, events, deal, interruptions, reduced_rate_periods
        )
    except ValueError as error:
        st.error(str(error))
    else:
        show_result(result)
