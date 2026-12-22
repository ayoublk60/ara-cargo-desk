# ARA Cargo Desk

## Objectif
Simulateur pédagogique de laytime, demurrage et marge par cargaison de diesel en zone ARA.
Projet personnel pour montrer Python/pandas/pytest et des connaissances d'opérateur trading.

## Mon profil
Ingénieur, niveau Python prépa. Je dois comprendre chaque ligne que j'envoie sur GitHub.

## Règles pour Claude
- Petites étapes. Explique avant de coder.
- Chaque test vient d'un calcul que j'ai fait à la main : demande-le-moi avant de l'écrire.
- Si une règle de laytime est ambiguë, pose-moi la question. Ne choisis pas toi-même.
- Signale toute hypothèse métier dans le code et dans le README.
- Pas de données réelles ou sous licence. Cas fictifs, étiquetés comme tels.

## Hypothèses métier
HYPOTHÈSES D'ÉCOLE inspirées de la charte ASBATANKVOY (formulaire vierge, octobre 1977).
Ce n'est pas une charte réelle.
- Début du laytime : le plus tôt entre NOR + délai de grâce et l'arrivée à quai (clause 6)
- Délai de grâce : paramètre nor_grace_hours de CharterParty (float), 6 h par défaut, hypothèse d'école ; valeur négative refusée (ValueError), 0 accepté
- Fin du laytime : déconnexion des tuyaux (clause 11)
- Périodes exclues du laytime (clause 7) : panne ou état du navire, trajet de l'ancrage au quai, vidange du ballast ou des slops, interdiction de travailler de nuit imposée par l'armateur ou le port
- Périodes qui comptent dans le laytime : déplacement entre postes (clause 9), interdiction de nuit imposée par l'affréteur ou le destinataire (clause 7)
- Facteur 0,5 sur le taux de demurrage (le laytime n'est pas concerné) : tempête, incendie, explosion, grève ou panne chez l'affréteur ou le fournisseur (clause 8). Une période réduite compte qu'elle tombe pendant le laytime ou le demurrage : heures réduites = min(heures de demurrage ; total des heures réduites), heures facturées = demurrage − heures réduites × (1 − facteur). Hypothèse : elle retarde l'opération d'autant d'heures que sa durée (sentences d'arbitrage citées par Skuld, indice, pas règle établie). Heures communes avec une interruption pendant le laytime non comptées. Un seul facteur (sinon ValueError)
- Jours de semaine / week-ends / fériés : heures comptées en continu ("running hours", définition BIMCO 2013), tout compte ; aucun calendrier de jours fériés modélisé
- Arrivée à quai : le début du laytime utilise BERTH_ALL_FAST, avec repli sur OPS_START s'il est absent. Simplification actuelle : la fin reste OPS_END à la place de HOSES_DISCONNECTED (pas encore utilisé) ; OPS_END peut venir après la déconnexion des tuyaux, ce qui avantage l'armateur par rapport à la clause 11
- Documents de cargaison : traités pendant les opérations, pas d'attente de documents après la fin des opérations
- Contrôles de cohérence (ValueError, message en français) : OPS_END strictement après OPS_START (passé si OPS_START absent) ; fin strictement après début pour Interruption et ReducedRatePeriod ; pas de chevauchement entre interruptions ni entre périodes réduites (bout à bout accepté) ; facteur dans [0 ; 1] ; laytime alloué, délai de grâce, time bar >= 0 ; taux de demurrage > 0. Période hors fenêtre acceptée, sans effet. Chronologies incohérentes avec BERTH_ALL_FAST non contrôlées
- Attente de quai hors du contrôle de l'affréteur (clause 6) : déclarée par l'utilisateur comme Interruption de NOR + délai de grâce à BERTH_ALL_FAST ; le programme ne juge pas si elle est excusable, sans déclaration le temps compte
- Une fois en demurrage, toujours en demurrage : oui (droit anglais, exceptions possibles selon la charte ; sources : Schofield "Laytime and Demurrage", BIMCO, Steamship Mutual). Les interruptions ne retirent du temps que pendant le laytime ; pendant le demurrage, seules les ReducedRatePeriod modifient le montant
- Time bar : time_bar_days dans CharterParty, 90 jours par défaut (VALEUR FICTIVE). Réclamation dans les temps si date <= OPS_END + time_bar_days (is_claim_in_time). Ne vient pas de l'ASBATANKVOY de base ; sources : HFW "Demurrage time bar clauses", cas Amalie Essberger 2019, cours de M. Becard (cours 1, diapo 59)

## Hypothèses du module coût et marge (src/margin.py, v1)
Cargaison achetée FOB et vendue CIF. Toutes les valeurs sont fictives.
- Fret = flat rate × WS / 100 × tonnes ; aucun flat rate Worldscale réel (publiés sous licence)
- Assurance = taux × 110 % × valeur de la facture de vente (source : cours)
- Demurrage : montant reçu en entrée (compute_laytime) ; le vendeur le supporte et ne le refacture pas (hypothèse de projet)
- Lien laytime -> marge (src/cargo_result.py) : demurrage_usd reste à 0 dans CargoDeal (sinon ValueError), le moteur le calcule ; part absorbée = demurrage / marge sans demurrage, None si cette marge est nulle ou négative
- Aucun arrondi en cours de calcul, seul l'affichage arrondira
- Contrôles (ValueError) : quantité et WS > 0 ; prix FOB, prix CIF, flat rate, taux d'assurance et demurrage >= 0
- Limites : pas de financement, ni qualité, ni pertes, ni inspection, ni quantité minimale et overage du WS

## Structure
src/ code, tests/ pytest, data/ cas fictifs, README.md avec statut du projet, pytest.ini pour que les tests trouvent src/.

## À faire sur le moteur de laytime
1. ~~Déplacer le délai de grâce (6 h) dans CharterParty, comme paramètre de chaque charte, au lieu de la constante NOR_GRACE_HOURS.~~ Fait.
2. ~~Ajouter une vérification de cohérence : si OPS_END est avant le début du laytime, lever une erreur claire.~~ Couvert par la règle 1 (OPS_END strictement après OPS_START) ; non contrôlé avec BERTH_ALL_FAST.
3. ~~Gérer les périodes exclues (clause 7), le demi-taux de demurrage (clause 8) et la règle "once on demurrage".~~ Fait.
4. ~~Ajouter un champ time bar.~~ Fait.
5. ~~Noter dans le README que les montants sont en flottants (pas d'arrondi comptable) et que le changement d'heure n'est pas géré.~~ Fait.
6. Début : BERTH_ALL_FAST utilisé (fait). Fin : plus tard, détailler la fin (HOSES_DISCONNECTED, étapes après pompage : vidange, soufflage, jaugeage, échantillons, calcul des quantités), ce qui avantagerait l'affréteur. Pour l'instant, OPS_END reste la fin, par simplification.

## Axes d'amélioration (quand tout le reste sera fini)
- pandas : tableau comparant plusieurs cargaisons (détail des postes et marge). Prévu dans l'objectif du projet, pas encore utilisé.
