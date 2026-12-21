"""Tests du moteur de laytime.

Cas FICTIFS. Les résultats attendus viennent de calculs faits à la main
(sauf mention contraire dans le test).

Règles testées (hypothèses métier, voir README) :
- le laytime démarre au plus tôt entre NOR + délai de grâce (6 h par défaut,
  réglable par charte) et l'arrivée à quai
  (BERTH_ALL_FAST, ou OPS_START à défaut) ;
- il se termine à la fin de l'opération (OPS_END) ;
- running hours : les heures sont comptées en continu, week-ends et jours
  fériés compris ;
- demurrage = heures au-delà du laytime autorisé, payé au prorata horaire
  du taux journalier ;
- périodes exclues (Interruption), taux réduit (ReducedRatePeriod),
  "once on demurrage" et time bar : voir chaque test.

Dates : le lundi 5 janvier 2026 sert de "lundi". Les cas de laytime n'ont
pas de changement d'heure ; le time bar (janvier -> avril) en traverse un.
"""

from datetime import datetime

import pytest

from laytime import compute_laytime, is_claim_in_time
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


def test_cas_a_sans_demurrage():
    # Laytime autorisé 36 h, taux 25 000 USD/jour
    charter_party = CharterParty(
        laytime_allowed_hours=36, demurrage_rate_usd_per_day=25_000
    )
    events = [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 6, 9)),  # mardi 09:00
    ]

    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charter_party, events
    )

    # Départ = min(lundi 14:00, lundi 15:00) = lundi 14:00 -> mardi 09:00
    assert used_hours == pytest.approx(19)
    assert demurrage_hours == pytest.approx(0)
    assert demurrage_usd == pytest.approx(0)


def test_cas_b_avec_demurrage():
    # Laytime autorisé 24 h, taux 25 000 USD/jour
    charter_party = CharterParty(
        laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000
    )
    events = [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 22)),  # lundi 22:00
        Event(EventType.OPS_START, paris(2026, 1, 6, 5)),  # mardi 05:00
        Event(EventType.OPS_END, paris(2026, 1, 7, 10)),  # mercredi 10:00
    ]

    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charter_party, events
    )

    # Départ = min(mardi 04:00, mardi 05:00) = mardi 04:00 -> mercredi 10:00
    assert used_hours == pytest.approx(30)
    # 30 h - 24 h autorisées
    assert demurrage_hours == pytest.approx(6)
    # 25 000 / 24 * 6
    assert demurrage_usd == pytest.approx(6_250)


def test_cas_c_panne_navire_exclue():
    # Laytime autorisé 24 h, taux 25 000 USD/jour
    charter_party = CharterParty(
        laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000
    )
    events = [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        # Arrivée à quai, représentée par OPS_START (simplification actuelle)
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 6, 20)),  # mardi 20:00
    ]
    # Panne du navire : exclue du laytime (clause 7)
    interruptions = [
        Interruption(
            start=paris(2026, 1, 6, 2),  # mardi 02:00
            end=paris(2026, 1, 6, 5),  # mardi 05:00
            reason="panne du navire",
        ),
    ]

    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charter_party, events, interruptions=interruptions
    )

    # Départ = min(lundi 14:00, lundi 15:00) = lundi 14:00 -> mardi 20:00 = 30 h
    # 30 h - 3 h de panne = 27 h
    assert used_hours == pytest.approx(27)
    # 27 h - 24 h autorisées
    assert demurrage_hours == pytest.approx(3)
    # 25 000 / 24 * 3
    assert demurrage_usd == pytest.approx(3_125)


def test_cas_d_tempete_demi_taux_pendant_demurrage():
    # Laytime autorisé 24 h, taux 25 000 USD/jour
    charter_party = CharterParty(
        laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000
    )
    events = [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        # Arrivée à quai, représentée par OPS_START (simplification actuelle)
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 7, 2)),  # mercredi 02:00
    ]
    # Tempête : demi-taux, seulement pour le temps passé en demurrage (clause 8)
    reduced_rate_periods = [
        ReducedRatePeriod(
            start=paris(2026, 1, 6, 20),  # mardi 20:00
            end=paris(2026, 1, 6, 22),  # mardi 22:00
            factor=0.5,
            reason="tempête",
        ),
    ]

    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charter_party, events, reduced_rate_periods=reduced_rate_periods
    )

    # Départ = min(lundi 14:00, lundi 15:00) = lundi 14:00 -> mercredi 02:00
    assert used_hours == pytest.approx(36)
    # 36 h - 24 h autorisées ; demurrage à partir de mardi 14:00
    # (temps réel, la tempête ne réduit pas les heures)
    assert demurrage_hours == pytest.approx(12)
    # 10 h à taux plein + 2 h de tempête à demi-taux = 11 458,33 USD
    assert demurrage_usd == pytest.approx((10 + 2 * 0.5) * 25_000 / 24)


def test_cas_e_panne_pendant_demurrage_non_retiree():
    # Laytime autorisé 24 h, taux 25 000 USD/jour
    charter_party = CharterParty(
        laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000
    )
    events = [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        # Arrivée à quai, représentée par OPS_START (simplification actuelle)
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 7, 2)),  # mercredi 02:00
    ]
    # Panne du navire pendant le demurrage : once on demurrage, always on
    # demurrage -> elle ne retire rien
    interruptions = [
        Interruption(
            start=paris(2026, 1, 6, 20),  # mardi 20:00
            end=paris(2026, 1, 6, 22),  # mardi 22:00
            reason="panne du navire",
        ),
    ]

    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charter_party, events, interruptions=interruptions
    )

    # Départ = lundi 14:00 -> mercredi 02:00 = 36 h ; demurrage dès mardi 14:00,
    # la panne de mardi 20:00-22:00 tombe dans le demurrage : rien n'est retiré
    assert used_hours == pytest.approx(36)
    # 36 h - 24 h autorisées
    assert demurrage_hours == pytest.approx(12)
    # 25 000 / 24 * 12
    assert demurrage_usd == pytest.approx(12_500)


def test_cas_f_tempete_pendant_laytime_demi_taux():
    # Laytime autorisé 24 h, taux 25 000 USD/jour
    charter_party = CharterParty(
        laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000
    )
    events = [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        # Arrivée à quai, représentée par OPS_START (simplification actuelle)
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 7, 2)),  # mercredi 02:00
    ]
    # Tempête pendant le laytime : elle retarde l'opération, donc le
    # demi-taux s'applique quand même sur une partie du demurrage
    reduced_rate_periods = [
        ReducedRatePeriod(
            start=paris(2026, 1, 6, 8),  # mardi 08:00
            end=paris(2026, 1, 6, 10),  # mardi 10:00
            factor=0.5,
            reason="tempête",
        ),
    ]

    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charter_party, events, reduced_rate_periods=reduced_rate_periods
    )

    # Départ = lundi 14:00 -> mercredi 02:00 = 36 h
    assert used_hours == pytest.approx(36)
    # 36 h - 24 h autorisées
    assert demurrage_hours == pytest.approx(12)
    # heures réduites = min(12 h de demurrage ; 2 h de tempête) = 2 h
    # (12 - 2 x 0,5) x 25 000 / 24 = 11 458,33 USD
    assert demurrage_usd == pytest.approx((12 - 2 * 0.5) * 25_000 / 24)


def events_cas_g_h():
    """Chronologie commune aux cas G et H."""
    return [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        Event(EventType.BERTH_ALL_FAST, paris(2026, 1, 5, 20)),  # lundi 20:00
        Event(EventType.OPS_START, paris(2026, 1, 5, 21)),  # lundi 21:00
        Event(EventType.OPS_END, paris(2026, 1, 6, 22)),  # mardi 22:00
    ]


def test_cas_g_attente_de_quai_declaree():
    # Laytime autorisé 24 h, taux 25 000 USD/jour
    charter_party = CharterParty(
        laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000
    )
    # Attente de quai déclarée par l'utilisateur : de NOR + 6 h
    # jusqu'à BERTH_ALL_FAST (clause 6)
    interruptions = [
        Interruption(
            start=paris(2026, 1, 5, 14),  # lundi 14:00
            end=paris(2026, 1, 5, 20),  # lundi 20:00
            reason="attente de quai hors du contrôle de l'affréteur",
        ),
    ]

    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charter_party, events_cas_g_h(), interruptions=interruptions
    )

    # Départ = min(lundi 14:00, lundi 20:00) = lundi 14:00 -> mardi 22:00 = 32 h
    # 32 h - 6 h d'attente de quai = 26 h
    assert used_hours == pytest.approx(26)
    # 26 h - 24 h autorisées
    assert demurrage_hours == pytest.approx(2)
    # 25 000 / 24 * 2
    assert demurrage_usd == pytest.approx(25_000 / 24 * 2)


def test_cas_h_attente_de_quai_non_declaree():
    # Même chronologie que G, mais aucune interruption déclarée :
    # l'attente de quai compte comme laytime utilisé
    charter_party = CharterParty(
        laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000
    )

    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charter_party, events_cas_g_h()
    )

    # Départ = min(lundi 14:00, lundi 20:00) = lundi 14:00 -> mardi 22:00 = 32 h
    assert used_hours == pytest.approx(32)
    # 32 h - 24 h autorisées
    assert demurrage_hours == pytest.approx(8)
    # 25 000 / 24 * 8
    assert demurrage_usd == pytest.approx(25_000 / 24 * 8)


def test_cas_i_arrivee_a_quai_avant_nor_plus_6h():
    # Distingue BERTH_ALL_FAST et OPS_START : l'arrivée à quai tombe avant
    # NOR + 6 h et avant OPS_START.
    # ATTENTION : valeurs calculées par l'assistant, à vérifier à la main.
    charter_party = CharterParty(
        laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000
    )
    events = [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        Event(EventType.BERTH_ALL_FAST, paris(2026, 1, 5, 10)),  # lundi 10:00
        Event(EventType.OPS_START, paris(2026, 1, 5, 13)),  # lundi 13:00
        Event(EventType.OPS_END, paris(2026, 1, 6, 14)),  # mardi 14:00
    ]

    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charter_party, events
    )

    # Départ = min(NOR + 6 h = lundi 14:00, BERTH_ALL_FAST = lundi 10:00)
    # = lundi 10:00 -> mardi 14:00 = 28 h
    assert used_hours == pytest.approx(28)
    # 28 h - 24 h autorisées
    assert demurrage_hours == pytest.approx(4)
    # 25 000 / 24 * 4 = 4 166,67 USD
    assert demurrage_usd == pytest.approx(25_000 / 24 * 4)



def test_cas_j_exclusion_l_emporte_sur_taux_reduit_pendant_laytime():
    # Laytime autorisé 24 h, taux 25 000 USD/jour
    charter_party = CharterParty(
        laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000
    )
    events = [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        # Arrivée à quai après NOR + 6 h : le laytime démarre bien à 14:00
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 7, 2)),  # mercredi 02:00
    ]
    # Panne du navire pendant le laytime : exclue
    interruptions = [
        Interruption(
            start=paris(2026, 1, 5, 20),  # lundi 20:00
            end=paris(2026, 1, 5, 23),  # lundi 23:00
            reason="panne du navire",
        ),
    ]
    # Tempête qui chevauche la fin de la panne (lundi 22:00-23:00)
    reduced_rate_periods = [
        ReducedRatePeriod(
            start=paris(2026, 1, 5, 22),  # lundi 22:00
            end=paris(2026, 1, 6, 1),  # mardi 01:00
            factor=0.5,
            reason="tempête",
        ),
    ]

    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charter_party,
        events,
        interruptions=interruptions,
        reduced_rate_periods=reduced_rate_periods,
    )

    # Départ lundi 14:00 -> mercredi 02:00 = 36 h ; 36 h - 3 h de panne = 33 h
    assert used_hours == pytest.approx(33)
    # Demurrage dès mardi 17:00 (6 h avant la panne + 18 h après) : 33 - 24 = 9 h
    assert demurrage_hours == pytest.approx(9)
    # 3 h de tempête, dont 1 h pendant la panne -> 2 h retenues
    # (9 - 2 x 0,5) x 25 000 / 24 = 8 333,33 USD
    assert demurrage_usd == pytest.approx((9 - 2 * 0.5) * 25_000 / 24)


# --- Délai de grâce réglable par charte -------------------------------------
# Mêmes dates pour les deux tests ; seul le délai de grâce de la charte change.


def events_cas_l():
    return [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        Event(EventType.OPS_START, paris(2026, 1, 6, 10)),  # mardi 10:00
        Event(EventType.OPS_END, paris(2026, 1, 7, 2)),  # mercredi 02:00
    ]


def test_cas_l_delai_de_grace_12_h():
    # Délai de grâce de la charte : 12 h (valeur fictive)
    cp = CharterParty(
        laytime_allowed_hours=24,
        demurrage_rate_usd_per_day=25_000,
        nor_grace_hours=12,
    )
    used, demurrage_hours, demurrage_usd = compute_laytime(cp, events_cas_l())
    # Départ = min(NOR + 12 h = lundi 20:00, OPS_START = mardi 10:00) = lundi 20:00
    # lundi 20:00 -> mercredi 02:00 = 30 h
    assert used == 30
    # 30 h - 24 h autorisées
    assert demurrage_hours == 6
    # 25 000 x 6 / 24
    assert demurrage_usd == pytest.approx(6_250)


def test_cas_l_delai_de_grace_par_defaut_6_h():
    # Pas de délai indiqué : 6 h par défaut
    cp = CharterParty(laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000)
    used, demurrage_hours, demurrage_usd = compute_laytime(cp, events_cas_l())
    # Départ = min(NOR + 6 h = lundi 14:00, OPS_START = mardi 10:00) = lundi 14:00
    # lundi 14:00 -> mercredi 02:00 = 36 h
    assert used == 36
    # 36 h - 24 h autorisées
    assert demurrage_hours == 12
    # 25 000 x 12 / 24
    assert demurrage_usd == pytest.approx(12_500)


# --- Time bar ---------------------------------------------------------------
# HYPOTHÈSE DU PROJET : 90 jours est une VALEUR FICTIVE (ordre de grandeur
# cité dans la pratique, chaque charte fixe sa propre durée, voir README).
# Date limite = OPS_END + 90 jours = mardi 7 avril 2026 à 02:00 (heure de Paris).


def charter_party_time_bar_90_jours():
    return CharterParty(
        laytime_allowed_hours=24,
        demurrage_rate_usd_per_day=25_000,
        time_bar_days=90,  # valeur fictive
    )


def events_time_bar():
    return [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 7, 2)),  # mercredi 7 janvier 02:00
    ]


def test_time_bar_reclamation_a_la_date_limite_dans_les_temps():
    # Réclamation le 7 avril 2026 à 02:00 : égale à la date limite -> dans les temps
    claim_date = paris(2026, 4, 7, 2)
    assert is_claim_in_time(
        charter_party_time_bar_90_jours(), events_time_bar(), claim_date
    )


def test_time_bar_reclamation_une_heure_apres_hors_delai():
    # Réclamation le 7 avril 2026 à 03:00 : 1 h après la date limite -> hors délai
    claim_date = paris(2026, 4, 7, 3)
    assert not is_claim_in_time(
        charter_party_time_bar_90_jours(), events_time_bar(), claim_date
    )


# --- Contrôles de cohérence : valeurs de la charte (règles 7 et 8) ----------
# Pas de calcul : on vérifie seulement que l'erreur est levée.


def test_charte_laytime_alloue_negatif_refuse():
    with pytest.raises(ValueError, match="Laytime alloué négatif"):
        CharterParty(laytime_allowed_hours=-1, demurrage_rate_usd_per_day=25_000)


def test_charte_taux_de_demurrage_nul_refuse():
    with pytest.raises(ValueError, match="Taux de demurrage négatif ou nul"):
        CharterParty(laytime_allowed_hours=24, demurrage_rate_usd_per_day=0)


def test_charte_taux_de_demurrage_negatif_refuse():
    with pytest.raises(ValueError, match="Taux de demurrage négatif ou nul"):
        CharterParty(laytime_allowed_hours=24, demurrage_rate_usd_per_day=-1)


def test_charte_delai_de_grace_negatif_refuse():
    with pytest.raises(ValueError, match="Délai de grâce négatif"):
        CharterParty(
            laytime_allowed_hours=24,
            demurrage_rate_usd_per_day=25_000,
            nor_grace_hours=-1,
        )


def test_charte_time_bar_negatif_refuse():
    with pytest.raises(ValueError, match="Time bar négatif"):
        CharterParty(
            laytime_allowed_hours=24,
            demurrage_rate_usd_per_day=25_000,
            time_bar_days=-1,
        )


def test_charte_valeurs_a_zero_acceptees():
    # Laytime alloué, délai de grâce et time bar à 0 : acceptés (pas d'erreur)
    CharterParty(
        laytime_allowed_hours=0,
        demurrage_rate_usd_per_day=25_000,
        nor_grace_hours=0,
        time_bar_days=0,
    )


# --- Contrôles de cohérence : périodes prises une à une (règles 2, 4, 6) ----
# La fin doit être strictement après le début (fin = début est refusé).


def test_interruption_fin_avant_debut_refusee():
    with pytest.raises(ValueError, match="la fin .* doit être après le début"):
        Interruption(paris(2026, 1, 5, 12), paris(2026, 1, 5, 10), "panne du navire")


def test_interruption_fin_egale_debut_refusee():
    with pytest.raises(ValueError, match="la fin .* doit être après le début"):
        Interruption(paris(2026, 1, 5, 10), paris(2026, 1, 5, 10), "panne du navire")


def test_periode_reduite_fin_avant_debut_refusee():
    with pytest.raises(ValueError, match="la fin .* doit être après le début"):
        ReducedRatePeriod(paris(2026, 1, 5, 12), paris(2026, 1, 5, 10), 0.5, "tempête")


def test_periode_reduite_fin_egale_debut_refusee():
    with pytest.raises(ValueError, match="la fin .* doit être après le début"):
        ReducedRatePeriod(paris(2026, 1, 5, 10), paris(2026, 1, 5, 10), 0.5, "tempête")


def test_facteur_negatif_refuse():
    with pytest.raises(ValueError, match="Facteur de taux réduit hors de"):
        ReducedRatePeriod(paris(2026, 1, 5, 10), paris(2026, 1, 5, 12), -0.5, "tempête")


def test_facteur_superieur_a_1_refuse():
    with pytest.raises(ValueError, match="Facteur de taux réduit hors de"):
        ReducedRatePeriod(paris(2026, 1, 5, 10), paris(2026, 1, 5, 12), 1.5, "tempête")


def test_facteurs_0_et_1_acceptes():
    # Bornes comprises : pas d'erreur
    ReducedRatePeriod(paris(2026, 1, 5, 10), paris(2026, 1, 5, 12), 0, "tempête")
    ReducedRatePeriod(paris(2026, 1, 5, 10), paris(2026, 1, 5, 12), 1, "tempête")


# --- Contrôles de cohérence : chronologie et chevauchements (règles 1, 3, 5)
# Les tests "acceptés" reprennent des cas déjà calculés à la main (A, C, D, H).


def charte_24h():
    return CharterParty(laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000)


def test_ops_end_avant_ops_start_refuse():
    events = [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 5, 12)),  # lundi 12:00
    ]
    with pytest.raises(ValueError, match="OPS_END .* doit être après OPS_START"):
        compute_laytime(charte_24h(), events)


def test_ops_end_egal_ops_start_refuse():
    events = [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 5, 15)),  # lundi 15:00
    ]
    with pytest.raises(ValueError, match="OPS_END .* doit être après OPS_START"):
        compute_laytime(charte_24h(), events)


def test_ops_start_absent_avec_berth_all_fast_accepte():
    # Chronologie du cas H sans OPS_START : la règle 1 ne s'applique pas,
    # et le calcul (qui part de BERTH_ALL_FAST) donne les valeurs du cas H.
    events = [
        e for e in events_cas_g_h() if e.type != EventType.OPS_START
    ]
    used_hours, demurrage_hours, demurrage_usd = compute_laytime(charte_24h(), events)
    assert used_hours == pytest.approx(32)
    assert demurrage_hours == pytest.approx(8)
    assert demurrage_usd == pytest.approx(25_000 / 24 * 8)


def events_cas_c():
    return [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 6, 20)),  # mardi 20:00
    ]


def test_interruptions_qui_se_chevauchent_refusees():
    interruptions = [
        Interruption(paris(2026, 1, 6, 2), paris(2026, 1, 6, 5), "panne du navire"),
        Interruption(paris(2026, 1, 6, 4), paris(2026, 1, 6, 6), "vidange du ballast"),
    ]
    with pytest.raises(ValueError, match="Interruptions qui se chevauchent"):
        compute_laytime(charte_24h(), events_cas_c(), interruptions=interruptions)


def test_interruptions_bout_a_bout_acceptees():
    # Panne du cas C (mardi 02:00-05:00) coupée en deux à 04:00 :
    # pas de chevauchement, mêmes valeurs que le cas C.
    interruptions = [
        Interruption(paris(2026, 1, 6, 2), paris(2026, 1, 6, 4), "panne du navire"),
        Interruption(paris(2026, 1, 6, 4), paris(2026, 1, 6, 5), "panne du navire"),
    ]
    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charte_24h(), events_cas_c(), interruptions=interruptions
    )
    assert used_hours == pytest.approx(27)
    assert demurrage_hours == pytest.approx(3)
    assert demurrage_usd == pytest.approx(3_125)


def events_cas_d():
    return [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 7, 2)),  # mercredi 02:00
    ]


def test_periodes_reduites_qui_se_chevauchent_refusees():
    periods = [
        ReducedRatePeriod(paris(2026, 1, 6, 20), paris(2026, 1, 6, 22), 0.5, "tempête"),
        ReducedRatePeriod(paris(2026, 1, 6, 21), paris(2026, 1, 6, 23), 0.5, "grève"),
    ]
    with pytest.raises(ValueError, match="Périodes à taux réduit qui se chevauchent"):
        compute_laytime(charte_24h(), events_cas_d(), reduced_rate_periods=periods)


def test_periodes_reduites_bout_a_bout_acceptees():
    # Tempête du cas D (mardi 20:00-22:00) coupée en deux à 21:00 :
    # pas de chevauchement, mêmes valeurs que le cas D.
    periods = [
        ReducedRatePeriod(paris(2026, 1, 6, 20), paris(2026, 1, 6, 21), 0.5, "tempête"),
        ReducedRatePeriod(paris(2026, 1, 6, 21), paris(2026, 1, 6, 22), 0.5, "tempête"),
    ]
    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charte_24h(), events_cas_d(), reduced_rate_periods=periods
    )
    assert used_hours == pytest.approx(36)
    assert demurrage_hours == pytest.approx(12)
    assert demurrage_usd == pytest.approx((10 + 2 * 0.5) * 25_000 / 24)


def test_periodes_hors_fenetre_acceptees_sans_effet():
    # Chronologie du cas A (laytime lundi 14:00 -> mardi 09:00).
    # Interruption avant le laytime et après OPS_END, tempête après OPS_END :
    # acceptées, sans effet -> mêmes valeurs que le cas A.
    charter_party = CharterParty(
        laytime_allowed_hours=36, demurrage_rate_usd_per_day=25_000
    )
    events = [
        Event(EventType.NOR_TENDERED, paris(2026, 1, 5, 8)),  # lundi 08:00
        Event(EventType.OPS_START, paris(2026, 1, 5, 15)),  # lundi 15:00
        Event(EventType.OPS_END, paris(2026, 1, 6, 9)),  # mardi 09:00
    ]
    interruptions = [
        Interruption(paris(2026, 1, 5, 8), paris(2026, 1, 5, 10), "panne du navire"),
        Interruption(paris(2026, 1, 6, 10), paris(2026, 1, 6, 12), "panne du navire"),
    ]
    periods = [
        ReducedRatePeriod(paris(2026, 1, 6, 10), paris(2026, 1, 6, 12), 0.5, "tempête"),
    ]
    used_hours, demurrage_hours, demurrage_usd = compute_laytime(
        charter_party,
        events,
        interruptions=interruptions,
        reduced_rate_periods=periods,
    )
    assert used_hours == pytest.approx(19)
    assert demurrage_hours == pytest.approx(0)
    assert demurrage_usd == pytest.approx(0)
