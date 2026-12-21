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

## Hypothèses métier (à valider avec une vraie clause de charte-partie)
- Début du laytime : NOR + délai de grâce (à fixer)
- Jours de semaine / week-ends / fériés : à fixer (SHINC ou SHEX)
- Exceptions (météo, panne terminal) : à fixer
- Une fois en demurrage, toujours en demurrage : oui/non à fixer

## Structure
src/ code, tests/ pytest, data/ cas fictifs, README.md avec statut du projet.

## À faire sur le moteur de laytime
1. Déplacer le délai de grâce (6 h) dans CharterParty, comme paramètre de chaque charte, au lieu de la constante NOR_GRACE_HOURS.
2. Ajouter une vérification de cohérence : si OPS_END est avant le début du laytime, lever une erreur claire.
3. Gérer les arrêts et exceptions (météo, panne terminal) et la règle "once on demurrage".
4. Ajouter un champ time bar.
5. Noter dans le README que les montants sont en flottants (pas d'arrondi comptable) et que le changement d'heure n'est pas géré.
