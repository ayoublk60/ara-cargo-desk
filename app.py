"""Interface Streamlit du projet ARA Cargo Desk.

Aucun calcul ici : la page saisit les données, appelle compute_cargo_result
et affiche le résultat, en anglais ou en français (textes dans src/texts.py).
Toutes les valeurs sont FICTIVES.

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
from errors import BilingualError
from margin import CargoDeal
from models import (
    PORT_TZ,
    CharterParty,
    Event,
    EventType,
    Interruption,
    ReducedRatePeriod,
)
from texts import TEXTS, format_number, format_percent

LANGUAGE_NAMES = {"en": "English", "fr": "Français"}

# Codes internes, identiques dans les deux langues. Ce sont aussi des clés
# de TEXTS, qui donne le nom à afficher.
BREAKDOWN = "breakdown"
STORM = "storm"
# HYPOTHÈSE D'ÉCOLE (clause 8 de l'ASBATANKVOY) : demi-taux pour une tempête
STORM_FACTOR = 0.5


def input_date(label, default, key):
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


def input_stoppages(texts):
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
                # format_func : on garde le code, on affiche le nom traduit
                kind = st.selectbox(
                    texts["type"],
                    [BREAKDOWN, STORM],
                    format_func=lambda code: texts[code],
                    key=f"type_{event_id}",
                )
                st.caption(texts[f"{kind}_help"])
            with middle:
                start = input_date(
                    texts["start"], datetime(2026, 1, 6, 2), key=f"start_{event_id}"
                )
            with right:
                end = input_date(
                    texts["end"], datetime(2026, 1, 6, 5), key=f"end_{event_id}"
                )
                st.button(
                    texts["remove"],
                    key=f"remove_{event_id}",
                    on_click=remove_event,
                    args=(event_id,),
                )
        stoppages.append((kind, start, end))

    st.button(texts["add"], key="add_event", on_click=add_event)
    return stoppages


def show_result(result, texts, language):
    """Affiche le résultat de compute_cargo_result."""
    laytime = result.laytime
    st.header(texts["laytime_header"])
    left, right = st.columns(2)
    left.metric(texts["laytime_start"], f"{result.laytime_start:%d/%m/%Y %H:%M}")
    right.metric(
        texts["used_hours"], f"{format_number(laytime.used_hours, language, 2)} h"
    )
    left.metric(
        texts["demurrage_hours"],
        f"{format_number(laytime.demurrage_hours, language, 2)} h",
    )
    right.metric(
        texts["demurrage_amount"],
        f"{format_number(laytime.demurrage_usd, language)} USD",
    )
    left.metric(
        texts["full_rate_hours"],
        f"{format_number(laytime.full_rate_hours, language, 2)} h",
    )
    factor = format_percent(STORM_FACTOR, language)
    right.metric(
        f"{texts['reduced_rate_hours']} ({factor} {texts['of_rate']})",
        f"{format_number(laytime.reduced_rate_hours, language, 2)} h",
    )

    st.header(texts["margin_header"])
    margin = result.margin
    st.table(
        {
            texts["item"]: [
                texts["revenue"],
                texts["purchase"],
                texts["freight"],
                texts["insurance"],
                texts["demurrage"],
                texts["margin"],
            ],
            texts["amount"]: [
                format_number(margin.revenue_usd, language),
                format_number(margin.purchase_usd, language),
                format_number(margin.freight_usd, language),
                format_number(margin.insurance_usd, language),
                format_number(margin.demurrage_usd, language),
                format_number(margin.margin_usd, language),
            ],
        }
    )
    left, right = st.columns(2)
    left.metric(
        texts["margin_per_tonne"],
        f"{format_number(margin.margin_usd_per_mt, language, 2)} USD/t",
    )
    if result.demurrage_share is None:
        right.metric(texts["share"], texts["not_applicable"])
        st.info(texts["share_info"])
    else:
        right.metric(
            texts["share"], format_percent(result.demurrage_share, language, 1)
        )


st.set_page_config(page_title="ARA Cargo Desk")
# --- Langue : anglais par défaut ---------------------------------------------
# Chaque champ de la page a une clé (key) : sa valeur est gardée quand on
# change de langue, même si son nom affiché change.
language = st.radio(
    "Language / Langue",
    ["en", "fr"],
    format_func=lambda code: LANGUAGE_NAMES[code],
    horizontal=True,
    key="language",
)
texts = TEXTS[language]

st.title("ARA Cargo Desk")
st.warning(texts["warning"])
st.write(texts["intro"])

# --- Saisie : valeurs pré-remplies avec le cas O (fictif) --------------------
st.header(texts["timeline"])
left, right = st.columns(2)
with left:
    nor = input_date("NOR", datetime(2026, 1, 5, 8), key="nor")
    ops_start = input_date("OPS_START", datetime(2026, 1, 5, 15), key="ops_start")
    ops_end = input_date("OPS_END", datetime(2026, 1, 8, 14), key="ops_end")
with right:
    has_berth = st.checkbox(texts["has_berth"], key="has_berth")
    if has_berth:
        berth = input_date("BERTH_ALL_FAST", datetime(2026, 1, 5, 15), key="berth")
    else:
        st.caption(texts["no_berth"])

st.header(texts["stoppages"])
stoppages = input_stoppages(texts)

st.header(texts["charter"])
left, middle, right = st.columns(3)
laytime_allowed = left.number_input(
    texts["laytime_allowed"], value=24.0, key="laytime_allowed"
)
demurrage_rate = middle.number_input(
    texts["demurrage_rate"], value=25_000.0, key="demurrage_rate"
)
grace_hours = right.number_input(texts["grace"], value=6.0, key="grace")

st.header(texts["cargo"])
left, right = st.columns(2)
quantity = left.number_input(texts["quantity"], value=37_000.0, key="quantity")
fob_price = left.number_input(texts["fob_price"], value=700.0, key="fob_price")
cif_price = left.number_input(texts["cif_price"], value=735.0, key="cif_price")
flat_rate = right.number_input(texts["flat_rate"], value=20.0, key="flat_rate")
worldscale = right.number_input(texts["worldscale"], value=120.0, key="worldscale")
insurance_rate = right.number_input(
    texts["insurance_rate"],
    value=0.002,
    step=0.0005,
    format="%.4f",
    key="insurance_rate",
)

# --- Calcul (fait par src/) et affichage -------------------------------------
if st.button(texts["calculate"], type="primary", key="calculate"):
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
            Interruption(start, end, reason=texts[kind])
            for kind, start, end in stoppages
            if kind == BREAKDOWN
        ]
        reduced_rate_periods = [
            ReducedRatePeriod(start, end, factor=STORM_FACTOR, reason=texts[kind])
            for kind, start, end in stoppages
            if kind == STORM
        ]
        result = compute_cargo_result(
            charter_party, events, deal, interruptions, reduced_rate_periods
        )
    except BilingualError as error:
        st.error(error.en if language == "en" else error.fr)
    else:
        show_result(result, texts, language)
