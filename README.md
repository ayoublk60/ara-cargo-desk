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

- **Début du laytime** : au plus tôt entre NOR + 6 h et le début de l'opération.
- **Fin du laytime** : à la fin de l'opération (`OPS_END`).
- **Week-ends** : SHINC, les week-ends et fériés comptent.
- **Montant du demurrage** : prorata horaire du taux journalier (taux / 24 × heures).

Pas encore fixés : exceptions (météo, panne terminal), règle « une fois en demurrage,
toujours en demurrage ».

## Limites connues

- **Changement d'heure non géré** : lors d'un passage heure d'été / heure d'hiver, les
  durées sont calculées en heures d'horloge, pas en temps réellement écoulé (écart
  possible d'1 h). Règle à fixer.
- **Montants en flottants** : les heures et les montants en USD sont des nombres à virgule
  (`float`), sans arrondi comptable. Un montant peut donc afficher des décimales
  inattendues (ex. `6250.000000001`).
