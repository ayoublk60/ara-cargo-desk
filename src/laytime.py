"""Moteur de laytime : heures utilisées, heures de demurrage, montant en USD.

Les règles appliquées sont des HYPOTHÈSES MÉTIER, listées dans le README.
"""

from datetime import timedelta

from models import CharterParty, Event, EventType

# HYPOTHÈSE MÉTIER : délai de grâce de 6 h après la NOR.
NOR_GRACE_HOURS = 6


def find_timestamp(events, event_type):
    """Renvoie la date du premier événement du type demandé."""
    for event in events:
        if event.type == event_type:
            return event.timestamp
    raise ValueError(f"Événement manquant : {event_type.name}")


def compute_laytime(charter_party: CharterParty, events: list[Event]):
    """Calcule (heures utilisées, heures de demurrage, montant USD).

    HYPOTHÈSES MÉTIER :
    - début du laytime = au plus tôt entre NOR + 6 h et le début de l'opération ;
    - fin du laytime = fin de l'opération (OPS_END) ;
    - SHINC : tout le temps compte, week-ends compris ;
    - montant = prorata horaire du taux journalier.

    Limite connue : Python calcule l'écart entre deux dates du même fuseau
    en heures d'horloge. Lors d'un changement d'heure, le résultat peut
    différer d'une heure du temps réellement écoulé. Règle à fixer.
    """
    nor = find_timestamp(events, EventType.NOR_TENDERED)
    ops_start = find_timestamp(events, EventType.OPS_START)
    ops_end = find_timestamp(events, EventType.OPS_END)

    laytime_start = min(nor + timedelta(hours=NOR_GRACE_HOURS), ops_start)

    # total_seconds() donne la durée en secondes ; / 3600 pour des heures
    used_hours = (ops_end - laytime_start).total_seconds() / 3600

    # Pas de demurrage négatif : si on finit avant, c'est 0
    demurrage_hours = max(0, used_hours - charter_party.laytime_allowed_hours)

    demurrage_usd = charter_party.demurrage_rate_usd_per_day / 24 * demurrage_hours

    return used_hours, demurrage_hours, demurrage_usd
