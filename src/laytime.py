"""Moteur de laytime : heures utilisées, heures de demurrage, montant en USD.

Les règles appliquées sont des HYPOTHÈSES MÉTIER, listées dans le README.
"""

from datetime import timedelta

from models import CharterParty, Event, EventType, Interruption, ReducedRatePeriod

# HYPOTHÈSE MÉTIER : délai de grâce de 6 h après la NOR.
NOR_GRACE_HOURS = 6


def find_timestamp(events, event_type):
    """Renvoie la date du premier événement du type demandé."""
    for event in events:
        if event.type == event_type:
            return event.timestamp
    raise ValueError(f"Événement manquant : {event_type.name}")


def overlap_hours(interruption, period_start, period_end):
    """Heures de l'interruption situées entre period_start et period_end."""
    # On coupe l'interruption aux bornes de la période
    start = max(interruption.start, period_start)
    end = min(interruption.end, period_end)
    # Si la fin est avant le début, l'interruption est hors de la période
    if end <= start:
        return 0
    return (end - start).total_seconds() / 3600


def find_demurrage_start(laytime_start, allowed_hours, interruptions):
    """Renvoie le moment où le laytime autorisé est épuisé.

    L'horloge du laytime s'arrête pendant chaque interruption exclue.
    On avance dans le temps, interruption par interruption.
    """
    cursor = laytime_start
    remaining_hours = allowed_hours
    # sorted(..., key=...) trie les interruptions par date de début
    for interruption in sorted(interruptions, key=lambda i: i.start):
        # Temps qui compte entre le curseur et le début de l'interruption
        # (0 si l'interruption commence avant le curseur)
        counting_hours = max(0, (interruption.start - cursor).total_seconds() / 3600)
        if remaining_hours <= counting_hours:
            # Le laytime s'épuise avant cette interruption
            return cursor + timedelta(hours=remaining_hours)
        remaining_hours -= counting_hours
        # On saute l'interruption : l'horloge reprend à sa fin
        cursor = max(cursor, interruption.end)
    return cursor + timedelta(hours=remaining_hours)


def compute_laytime(
    charter_party: CharterParty,
    events: list[Event],
    interruptions: list[Interruption] = (),  # tuple vide : pas de piège de liste partagée
    reduced_rate_periods: list[ReducedRatePeriod] = (),
):
    """Calcule (heures utilisées, heures de demurrage, montant USD).

    HYPOTHÈSES MÉTIER :
    - début du laytime = au plus tôt entre NOR + 6 h et le début de l'opération ;
    - fin du laytime = fin de l'opération (OPS_END) ;
    - SHINC : tout le temps compte, week-ends compris ;
    - montant = prorata horaire du taux journalier ;
    - toute Interruption passée ici est une période EXCLUE du laytime ;
      seule la partie située entre le début du laytime et OPS_END est retirée ;
    - les interruptions ne se chevauchent pas entre elles (sinon une même
      heure serait retirée deux fois) ;
    - une ReducedRatePeriod multiplie le taux par son facteur, seulement
      pour la partie située dans le demurrage (une tempête pendant le
      laytime ne change rien au montant) ;
    - les heures de demurrage renvoyées sont le temps réel : le facteur ne
      change que le montant ;
    - si une période réduite chevauche une interruption, l'exclusion
      l'emporte : l'heure exclue n'est pas facturée du tout ;
    - les périodes réduites ne se chevauchent pas entre elles.

    Limites connues :
    - Python calcule l'écart entre deux dates du même fuseau en heures
      d'horloge. Lors d'un changement d'heure, le résultat peut différer
      d'une heure du temps réellement écoulé. Règle à fixer.
    - Une interruption pendant le demurrage est aussi retirée (jusqu'à
      OPS_END). Ce n'est PAS la règle "once on demurrage", qui reste à fixer.
    """
    nor = find_timestamp(events, EventType.NOR_TENDERED)
    ops_start = find_timestamp(events, EventType.OPS_START)
    ops_end = find_timestamp(events, EventType.OPS_END)

    laytime_start = min(nor + timedelta(hours=NOR_GRACE_HOURS), ops_start)

    # total_seconds() donne la durée en secondes ; / 3600 pour des heures
    gross_hours = (ops_end - laytime_start).total_seconds() / 3600

    # On retire les périodes exclues, limitées à la fenêtre du laytime
    excluded_hours = 0
    for interruption in interruptions:
        excluded_hours += overlap_hours(interruption, laytime_start, ops_end)

    used_hours = gross_hours - excluded_hours

    # Pas de demurrage négatif : si on finit avant, c'est 0
    demurrage_hours = max(0, used_hours - charter_party.laytime_allowed_hours)

    # Fenêtre de demurrage : du moment où le laytime est épuisé jusqu'à OPS_END
    demurrage_start = find_demurrage_start(
        laytime_start, charter_party.laytime_allowed_hours, interruptions
    )

    # Pour chaque période réduite, on ne garde que la partie dans le demurrage,
    # moins la partie déjà exclue par une interruption (l'exclusion l'emporte)
    discount_hours = 0
    for period in reduced_rate_periods:
        window_start = max(period.start, demurrage_start)
        window_end = min(period.end, ops_end)
        reduced_hours = overlap_hours(period, demurrage_start, ops_end)
        for interruption in interruptions:
            reduced_hours -= overlap_hours(interruption, window_start, window_end)
        # Ex. facteur 0.5 : chaque heure réduite "économise" une demi-heure
        discount_hours += reduced_hours * (1 - period.factor)

    billed_hours = demurrage_hours - discount_hours
    demurrage_usd = charter_party.demurrage_rate_usd_per_day / 24 * billed_hours

    return used_hours, demurrage_hours, demurrage_usd
