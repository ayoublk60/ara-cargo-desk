# ARA Cargo Desk

[English](README.md) | **Français**

Simulateur pédagogique en Python : à partir de la chronologie d'une escale, il calcule le
laytime, le demurrage et la marge d'une cargaison de diesel chargée en zone ARA
(Amsterdam-Rotterdam-Anvers).

> **Données fictives, hypothèses d'école.** Aucune donnée réelle ou sous licence. Les règles
> s'inspirent du formulaire ASBATANKVOY vierge (octobre 1977) ; ce n'est ni une charte réelle
> ni un avis juridique.

**Statut : projet en cours.** Le moteur de laytime, le calcul de marge (v1) et l'interface
fonctionnent.

## Exemple de résultat

Cas O (fictif) : 24 h de laytime allouées, demurrage à 25 000 USD par jour. La NOR est
remise lundi à 8 h, l'opération finit jeudi à 14 h.

- Le laytime commence lundi à 14 h (NOR + 6 h de grâce) : **72 h utilisées**.
- 72 h − 24 h allouées = **48 h de demurrage**, soit **50 000 USD**.
- La marge passe de 347 171 à **297 171 USD** : le demurrage en absorbe 14,4 %.

![Résultat du cas O dans l'interface](docs/interface.fr.png)

## Installation et lancement

Depuis la racine du projet :

```
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

La page s'ouvre en anglais ; le choix de la langue est en haut. Elle est pré-remplie avec le
cas O. On y saisit la chronologie (heure de Paris), la
charte, la cargaison, et si besoin des pannes du navire ou des tempêtes.

Lancer les tests (chaque cas chiffré vient d'un calcul fait à la main) :

```
python -m pytest
```

Pour utiliser le moteur sans l'interface, voir l'[exemple en Python](docs/hypotheses.md#exemple-en-python).

## Scénario fictif

Je joue le rôle d'un opérateur de trading. La société achète du diesel FOB Rotterdam et le
revend CIF Mohammedia (Maroc), pays qui importe son diesel faute de raffinerie en activité
depuis 2015. Elle affrète un tanker MR (Medium Range) et paie le fret, l'assurance et
l'éventuel demurrage. Hypothèse fictive : une interruption temporaire des livraisons d'un
fournisseur habituel du Maroc crée l'opportunité.

- **Acteurs** : le fournisseur à Rotterdam (vend FOB), l'armateur (fournit le tanker, reçoit
  le fret et le demurrage), l'assureur et le client au Maroc (achète CIF).
- **Contrat d'achat** (hypothèse fictive) : l'acheteur FOB (la société) prend en charge le demurrage au
  chargement et ne le réclame pas au fournisseur.
- **Escale** : le moteur calcule le laytime d'une seule escale, ici le chargement à Rotterdam.

La route illustre le scénario sans prétendre être un flux observé.

| Donnée (valeur fictive) | Valeur |
| --- | --- |
| Quantité | 37 000 t |
| Prix FOB / prix CIF | 700 / 735 USD/t |
| Flat rate / Worldscale | 20 USD/t / WS 120 |
| Taux d'assurance | 0,2 % |
| Taux de demurrage | 25 000 USD par jour |
| Laytime alloué | 24 h (36 h dans certains tests) |
| Délai de grâce après la NOR | 6 h (12 h dans un test) |

## Règles de laytime

Chaque règle est une hypothèse d'école. Les détails et les sources sont dans
[docs/hypotheses.md](docs/hypotheses.md).

- **Début** : le plus tôt entre NOR + délai de grâce et l'arrivée à quai (clause 6).
- **Fin** : la fin des opérations (`OPS_END`), par simplification ; la clause 11 prévoit la
  déconnexion des tuyaux.
- **Laytime alloué** : une durée fixe en heures, pas une cadence en tonnes par jour.
- **Heures comptées en continu** : week-ends et jours fériés comptent. Tout est en heure de
  Paris.
- **Périodes exclues** (clause 7) : panne du navire, trajet de l'ancrage au quai, vidange du
  ballast ou des slops, interdiction de nuit imposée par l'armateur ou le port.
- **Périodes qui comptent** : déplacement entre postes (clause 9), interdiction de nuit
  imposée par l'affréteur ou le destinataire (clause 7).
- **Attente de quai hors du contrôle de l'affréteur** (clause 6) : exclue seulement si
  l'utilisateur la déclare.
- **Once on demurrage, always on demurrage** : une fois le demurrage commencé, une
  interruption ne retire plus de temps.
- **Demi-taux de demurrage** (clause 8) : tempête, incendie, explosion, grève ou panne chez
  l'affréteur ou le fournisseur. L'événement est supposé retarder l'opération de toute sa durée.
  Un seul facteur par calcul ; les heures communes avec une interruption pendant le laytime
  ne sont pas réduites.
- **Montant** : heures de demurrage × taux journalier / 24.
- **Time bar** : une réclamation est dans les temps jusqu'à 90 jours après `OPS_END` (durée
  fictive).
- **Documents de cargaison** : traités pendant les opérations, sans attente ensuite.
- **Données incohérentes** : refusées avec un message en français ou en anglais (`ValueError`).

## Coût et marge

La cargaison est achetée FOB et vendue CIF.

- revenu = prix CIF × tonnes
- achat = prix FOB × tonnes
- fret = flat rate × WS / 100 × tonnes
- assurance = taux d'assurance × 110 % × revenu
- **marge = revenu − achat − fret − assurance − demurrage**

Hypothèse du projet : le vendeur supporte tout le demurrage et ne le refacture pas à
l'acheteur.

## Limites connues

- **Portée** : tankers affrétés au voyage seulement, pas de vrac sec (par exemple GENCON).
- **Fin du laytime** : `OPS_END` peut venir après la déconnexion des tuyaux, ce qui avantage
  l'armateur. Les étapes après pompage ne sont pas détaillées.
- **Chronologies avec `BERTH_ALL_FAST`** : leur cohérence n'est pas contrôlée.
- **Attente de quai** : le programme ne juge pas si elle est excusable.
- **Changement d'heure** : non géré, écart possible d'1 h.
- **Montants** : calculés en flottants, sans arrondi comptable.
- **Time bar** : justificatifs et conséquences d'un document manquant non modélisés.
- **Despatch** : non modélisé.
- **Marge** : pas de financement, d'ajustement de qualité, de pertes en transport, de frais
  d'inspection, ni de quantité minimale ou d'overage du WS.

## Structure

- `app.py` : interface Streamlit (saisie et affichage, aucun calcul)
- `src/models.py` : modèle de données (navire, cargaison, charte-partie, événements)
- `src/laytime.py` : moteur de laytime
- `src/margin.py` : coût et marge
- `src/cargo_result.py` : lien entre les deux, le demurrage calculé alimente la marge
- `src/errors.py` : erreur avec un message en français et en anglais
- `src/texts.py` : textes de l'interface dans les deux langues
- `tests/` : tests pytest, avec les cas fictifs calculés à la main
- `docs/hypotheses.md` : hypothèses détaillées, justifications et sources
