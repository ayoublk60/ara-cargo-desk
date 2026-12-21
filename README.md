# ARA Cargo Desk

> **Statut : projet en cours.** Le moteur de laytime n'est pas encore écrit.

Simulateur pédagogique de laytime, demurrage et marge par cargaison de diesel en zone ARA
(Amsterdam-Rotterdam-Anvers).

Toutes les données sont **fictives**. Aucune donnée réelle ou sous licence.

## Structure

- `src/` : code
- `tests/` : tests pytest
- `data/` : cas fictifs

## Hypothèses métier

À valider avec une vraie clause de charte-partie. Cette liste sera complétée au fur et à mesure.

- **Fuseau horaire** : toutes les heures sont exprimées dans le fuseau de Paris
  (`Europe/Paris`, avec passage heure d'été / heure d'hiver). On simplifie : les ports ARA
  sont dans ce même fuseau.
- **Laytime autorisé** : une durée fixe en heures, définie dans la charte-partie.
  Pas de calcul à partir d'une cadence (tonnes par jour).
- **Taux de demurrage** : un montant en USD par jour, défini dans la charte-partie.

Pas encore fixés : début du laytime (NOR + délai de grâce), SHINC/SHEX, exceptions
(météo, panne terminal), règle « une fois en demurrage, toujours en demurrage ».
