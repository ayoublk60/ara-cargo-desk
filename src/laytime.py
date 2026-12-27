"""Moteur de laytime : heures utilisées, heures de demurrage, montant en USD.

Les règles appliquées sont des HYPOTHÈSES MÉTIER, listées dans le README.
"""

from dataclasses import dataclass
from datetime import timedelta

from errors import BilingualError
from models import CharterParty, Event, EventType, Interruption, ReducedRatePeriod


@dataclass
class LaytimeResult:
    """Le détail du laytime, avec un nom pour chaque valeur."""

    used_hours: float
    demurrage_hours: float  # = full_rate_hours + reduced_rate_hours
    full_rate_hours: float  # heures de demurrage à taux plein
    reduced_rate_hours: float  # heures de demurrage à taux réduit
    demurrage_usd: float


def check_no_overlap(kind_fr, kind_en, periods):
    """Lève une erreur (ValueError) si deux périodes se chevauchent.

    Deux périodes bout à bout (la fin de l'une = le début de l'autre) ne se
    chevauchent pas.
    """
    ordered = sorted(periods, key=lambda period: period.start)
    for previous, following in zip(ordered, ordered[1:]):
        if following.start < previous.end:
            # Les dates sont les mêmes dans les deux langues
            first = (
                f'"{previous.reason}" '
                f"({previous.start:%d/%m/%Y %H:%M} - {previous.end:%d/%m/%Y %H:%M})"
            )
            second = (
                f'"{following.reason}" '
                f"({following.start:%d/%m/%Y %H:%M} - {following.end:%d/%m/%Y %H:%M})"
            )
            raise BilingualError(
                fr=f"{kind_fr} qui se chevauchent : {first} et {second}",
                en=f"Overlapping {kind_en}: {first} and {second}",
            )


def find_timestamp(events, event_type):
    """Renvoie la date du premier événement du type demandé."""
    for event in events:
        if event.type == event_type:
            return event.timestamp
    raise BilingualError(
        fr=f"Événement manquant : {event_type.name}",
        en=f"Missing event: {event_type.name}",
    )


def find_optional_timestamp(events, event_type):
    """Comme find_timestamp, mais renvoie None si l'événement manque."""
    for event in events:
        if event.type == event_type:
            return event.timestamp
    return None


def find_laytime_start(charter_party, events):
    """Début du laytime : au plus tôt entre NOR + délai de grâce et l'arrivée à quai."""
    nor = find_timestamp(events, EventType.NOR_TENDERED)

    # Arrivée à quai : BERTH_ALL_FAST s'il existe, sinon OPS_START
    # (simplification utilisée par les anciens cas, qui n'ont pas BERTH_ALL_FAST)
    berth = find_optional_timestamp(events, EventType.BERTH_ALL_FAST)
    if berth is None:
        berth = find_timestamp(events, EventType.OPS_START)

    return min(nor + timedelta(hours=charter_party.nor_grace_hours), berth)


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


def compute_laytime_detail(
    charter_party: CharterParty,
    events: list[Event],
    interruptions: list[Interruption] = (),  # tuple vide : pas de piège de liste partagée
    reduced_rate_periods: list[ReducedRatePeriod] = (),
):
    """Calcule le détail du laytime et du demurrage (LaytimeResult).

    HYPOTHÈSES MÉTIER :
    - début du laytime = au plus tôt entre NOR + délai de grâce de la charte
      (nor_grace_hours, 6 h par défaut, hypothèse d'école) et l'arrivée à quai
      (BERTH_ALL_FAST, ou OPS_START à défaut : simplification) ;
    - attente de quai hors du contrôle de l'affréteur (clause 6) : pas de
      mécanisme dédié. L'utilisateur la déclare par une Interruption (de
      NOR + délai de grâce à BERTH_ALL_FAST). Le programme ne juge pas si l'attente
      est excusable : si rien n'est déclaré, le temps compte ;
    - fin du laytime = fin des opérations (OPS_END), par simplification : la
      clause 11 prévoit la déconnexion des tuyaux ; OPS_END peut venir après,
      ce qui avantage l'armateur ;
    - documents de cargaison traités pendant les opérations : pas d'attente
      de documents après OPS_END ;
    - running hours (définition BIMCO 2013) : les heures sont comptées en
      continu, samedis, dimanches et jours fériés compris ; aucun calendrier
      de jours fériés n'est modélisé ;
    - montant = prorata horaire du taux journalier ;
    - toute Interruption passée ici est une période EXCLUE du laytime ;
      seule la partie située PENDANT LE LAYTIME (avant le début du
      demurrage) est retirée ;
    - once on demurrage, always on demurrage (droit anglais, exceptions
      possibles selon la charte ; sources : Schofield "Laytime and
      Demurrage", BIMCO, Steamship Mutual) : une fois le demurrage
      commencé, les interruptions ne retirent plus rien et le demurrage
      court jusqu'à OPS_END ;
    - deux interruptions qui se chevauchent sont refusées (ValueError) :
      une même heure serait retirée deux fois ;
    - taux réduit : une ReducedRatePeriod compte, qu'elle tombe pendant le
      laytime ou pendant le demurrage (entre le début du laytime et
      OPS_END). On suppose qu'elle retarde l'opération d'autant d'heures
      que sa durée. Règle tirée de sentences d'arbitrage citées par Skuld
      (indice, pas règle établie) :
        heures réduites  = min(heures de demurrage ; total des heures réduites)
        heures facturées = heures de demurrage - heures réduites x (1 - facteur)
    - les heures de demurrage renvoyées sont le temps réel : le facteur ne
      change que le montant ;
    - si une période réduite chevauche une interruption pendant le laytime,
      les heures communes ne sont pas comptées comme réduites : elles ont
      déjà arrêté l'horloge du laytime (pas de double avantage) ;
    - toutes les périodes réduites ont le même facteur (sinon ValueError) ;
    - deux périodes réduites qui se chevauchent sont refusées (ValueError) ;
    - OPS_END doit être strictement après OPS_START (ValueError sinon) ;
      contrôle passé si OPS_START est absent.
    Une période qui tombe hors du laytime et du demurrage est acceptée :
    elle n'a simplement aucun effet.

    Limites connues :
    - Python calcule l'écart entre deux dates du même fuseau en heures
      d'horloge. Lors d'un changement d'heure, le résultat peut différer
      d'une heure du temps réellement écoulé. Règle à fixer.
    """
    ops_end = find_timestamp(events, EventType.OPS_END)

    # Contrôles de cohérence de la chronologie et des périodes
    ops_start = find_optional_timestamp(events, EventType.OPS_START)
    if ops_start is not None and ops_end <= ops_start:
        raise BilingualError(
            fr=f"OPS_END ({ops_end:%d/%m/%Y %H:%M}) doit être après "
            f"OPS_START ({ops_start:%d/%m/%Y %H:%M})",
            en=f"OPS_END ({ops_end:%d/%m/%Y %H:%M}) must be after "
            f"OPS_START ({ops_start:%d/%m/%Y %H:%M})",
        )
    check_no_overlap("Interruptions", "interruptions", interruptions)
    check_no_overlap(
        "Périodes à taux réduit", "reduced-rate periods", reduced_rate_periods
    )

    laytime_start = find_laytime_start(charter_party, events)

    # Moment où le laytime autorisé est épuisé (l'horloge s'arrête pendant
    # les interruptions qui tombent dans le laytime)
    demurrage_start = find_demurrage_start(
        laytime_start, charter_party.laytime_allowed_hours, interruptions
    )

    # total_seconds() donne la durée en secondes ; / 3600 pour des heures
    gross_hours = (ops_end - laytime_start).total_seconds() / 3600

    # On ne retire les interruptions que pendant le laytime : la fenêtre
    # s'arrête au début du demurrage (ou à OPS_END s'il n'y a pas de demurrage).
    # Once on demurrage, always on demurrage : rien n'est retiré après.
    laytime_window_end = min(demurrage_start, ops_end)
    excluded_hours = 0
    for interruption in interruptions:
        excluded_hours += overlap_hours(interruption, laytime_start, laytime_window_end)

    used_hours = gross_hours - excluded_hours

    # Pas de demurrage négatif : si on finit avant, c'est 0
    demurrage_hours = max(0, used_hours - charter_party.laytime_allowed_hours)

    # Un seul facteur possible : un set ne garde que les valeurs distinctes
    factors = {period.factor for period in reduced_rate_periods}
    if len(factors) > 1:
        raise BilingualError(
            fr=f"Facteurs de taux réduit différents : {sorted(factors)}",
            en=f"Different reduced-rate factors: {sorted(factors)}",
        )

    # Total des heures réduites entre le début du laytime et OPS_END
    total_reduced_hours = 0
    for period in reduced_rate_periods:
        period_hours = overlap_hours(period, laytime_start, ops_end)
        # On retire les heures déjà exclues par une interruption pendant le
        # laytime : elles ont déjà repoussé le demurrage
        common_start = max(period.start, laytime_start)
        common_end = min(period.end, laytime_window_end)
        for interruption in interruptions:
            period_hours -= overlap_hours(interruption, common_start, common_end)
        total_reduced_hours += period_hours

    # On ne peut pas réduire plus d'heures qu'il n'y a de demurrage
    reduced_hours = min(demurrage_hours, total_reduced_hours)

    if reduced_rate_periods:
        factor = reduced_rate_periods[0].factor
    else:
        factor = 1  # pas de période réduite : taux plein
    # Ex. facteur 0.5 : chaque heure réduite "économise" une demi-heure
    billed_hours = demurrage_hours - reduced_hours * (1 - factor)
    # On multiplie par les heures avant de diviser par 24 (voir README)
    demurrage_usd = charter_party.demurrage_rate_usd_per_day * billed_hours / 24

    return LaytimeResult(
        used_hours=used_hours,
        demurrage_hours=demurrage_hours,
        full_rate_hours=demurrage_hours - reduced_hours,
        reduced_rate_hours=reduced_hours,
        demurrage_usd=demurrage_usd,
    )


def compute_laytime(charter_party, events, interruptions=(), reduced_rate_periods=()):
    """Version courte : (heures utilisées, heures de demurrage, montant USD).

    Mêmes règles et hypothèses que compute_laytime_detail.
    """
    detail = compute_laytime_detail(
        charter_party, events, interruptions, reduced_rate_periods
    )
    return detail.used_hours, detail.demurrage_hours, detail.demurrage_usd


def is_claim_in_time(charter_party: CharterParty, events: list[Event], claim_date):
    """Renvoie True si la réclamation de demurrage est dans les temps.

    HYPOTHÈSE DU PROJET (time bar) :
    - date limite = OPS_END + time_bar_days (90 jours par défaut, valeur
      fictive : chaque charte fixe sa propre durée) ;
    - la réclamation est dans les temps si sa date est inférieure ou égale
      à la date limite : l'instant exact de la date limite compte ;
    - OPS_END est un substitut simplifié de l'achèvement du déchargement.

    Limites connues : les documents justificatifs et les conséquences d'un
    document manquant ne sont pas modélisés (voir README). Comme pour le
    laytime, les jours sont ajoutés en heures d'horloge (changement d'heure
    non géré).
    """
    ops_end = find_timestamp(events, EventType.OPS_END)
    deadline = ops_end + timedelta(days=charter_party.time_bar_days)
    return claim_date <= deadline
