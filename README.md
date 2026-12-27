# ARA Cargo Desk

> **Statut : projet en cours.** Le moteur de laytime gère le début et la fin du laytime
> (avec l'arrivée à quai et un délai de grâce réglable par charte), les périodes exclues,
> le taux de demurrage réduit, la règle « once on demurrage », le time bar et des contrôles
> de cohérence des données. Un module coût et marge (v1) calcule la marge d'une cargaison
> vendue CIF, avec le demurrage calculé par le moteur. Toutes les règles sont des hypothèses d'école.

Simulateur pédagogique de laytime, demurrage et marge par cargaison de diesel en zone ARA
(Amsterdam-Rotterdam-Anvers).

Toutes les données sont **fictives**. Aucune donnée réelle ou sous licence.

## Portée du projet

Ce projet modélise les règles de laytime et de demurrage d'un affrètement au voyage de tanker, d'après le formulaire ASBATANKVOY (formulaire vierge de 1977, sans avenants). Il ne couvre pas le vrac sec (par exemple GENCON), qui suit d'autres règles.

Navire de référence fictif : tanker MR (Medium Range) transportant 37 000 t de diesel chargées en zone ARA (Amsterdam-Rotterdam-Anvers). Tous les cas, noms de navires, dates et montants sont fictifs et servent à illustrer les calculs.

## Scénario fictif

Je joue le rôle d'un opérateur de trading. La société achète du diesel FOB Rotterdam et le revend CIF Mohammedia (Maroc), pays qui importe son diesel faute de raffinerie en activité depuis 2015. Elle affrète un tanker MR et paie le fret, l'assurance et l'éventuel demurrage. Hypothèse fictive du contrat d'achat : l'acheteur FOB (la société) prend en charge le demurrage au chargement et ne le réclame pas au fournisseur. Prix et fret sont fictifs, et la route illustre le scénario sans prétendre être un flux observé. Le moteur calcule le laytime d'une seule escale (dans les exemples : le chargement à Rotterdam).

Hypothèse fictive du scénario : une interruption temporaire des livraisons d'un fournisseur habituel du Maroc crée une opportunité pour du diesel chargé à Rotterdam.

Acteurs : le fournisseur à Rotterdam (vend FOB), l'armateur fictif (fournit le tanker, reçoit le fret et le demurrage), l'assureur de la cargaison et le client au Maroc (achète CIF).

## Valeurs fictives

- Taux de demurrage : 25 000 USD par jour, valeur fictive. Valeur d'illustration, du même ordre de grandeur que les taux observés sur le marché des MR (de l'ordre de plusieurs dizaines de milliers de USD par jour). Dans une vraie charte, ce taux est négocié et fixé dans la partie I.
- Quantité : 37 000 t, valeur fictive, ordre de grandeur d'une cargaison de MR.
- Laytime alloué (24 h, 36 h selon les cas) : valeur fictive d'illustration, sans source de marché.
- Délai de grâce après la NOR : 6 h par défaut (hypothèse d'école, clause 6) ; 12 h dans le cas L, valeur fictive.
- Cas N (coût et marge) : prix FOB 700 USD/t, prix CIF 735 USD/t, flat rate 20 USD/t, WS 120, assurance 0,2 % : valeurs fictives. Aucun flat rate Worldscale réel n'est cité (ils sont publiés sous licence).

## Taux de demurrage et taux horaire

Le taux de demurrage est exprimé par jour (partie I de l'ASBATANKVOY) et facturé à l'heure au prorata (clause 8). Le taux horaire est donc le taux journalier divisé par 24. Le code n'arrondit jamais le résultat ; il multiplie par les heures avant de diviser par 24, pour limiter les écarts dus aux flottants.

Le taux de demurrage est distinct du taux de fret. Le fret s'exprime en points Worldscale (en pourcentage d'un tarif de référence, converti en USD par tonne) et dépend de la route et de la quantité. Le demurrage s'exprime en USD par jour et dépend du temps perdu. Les deux sont fixés dans la même charte, mais indépendamment. Le module de laytime utilise le demurrage ; le fret est utilisé par le module coût et marge.

## Structure

- `src/models.py` : modèle de données (navire, cargaison, charte-partie, événements)
- `src/laytime.py` : moteur de laytime
- `src/margin.py` : coût et marge d'une cargaison vendue CIF
- `src/cargo_result.py` : lien entre les deux, le demurrage calculé alimente la marge
- `app.py` : interface Streamlit (saisie et affichage, aucun calcul)
- `tests/` : tests pytest, avec les cas fictifs calculés à la main

Lancer les tests depuis la racine du projet :

```
python -m pytest
```

## Interface Streamlit

Lancer l'interface depuis la racine du projet :

```
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

La page est pré-remplie avec le cas O (valeurs fictives). Elle saisit la chronologie (heure
de Paris), la charte et la cargaison, puis affiche le laytime, le demurrage et le détail de
la marge. Tous les calculs sont faits par `src/`.

On peut aussi ajouter des pannes du navire (exclues du laytime, `Interruption`) et des
tempêtes (demi-taux de demurrage, `ReducedRatePeriod` de facteur 0,5). La page affiche
combien d'heures de demurrage sont à taux plein et combien à taux réduit.

## Hypothèses métier

**HYPOTHÈSES D'ÉCOLE**, inspirées de la charte ASBATANKVOY (formulaire vierge, octobre 1977).
Ce n'est pas une charte réelle, et les règles ci-dessous ne s'appliquent à aucun contrat.

### Paramètres généraux

- **Fuseau horaire** : toutes les heures sont exprimées dans le fuseau de Paris
  (`Europe/Paris`, avec passage heure d'été / heure d'hiver). On simplifie : les ports ARA
  sont dans ce même fuseau.
- **Laytime autorisé** : une durée fixe en heures, définie dans la charte-partie.
  Pas de calcul à partir d'une cadence (tonnes par jour).
- **Taux de demurrage** : un montant en USD par jour, défini dans la charte-partie.
- **Week-ends et jours fériés** : les heures sont comptées en continu ("running hours") :
  samedis, dimanches et jours fériés comptent comme les autres jours. Aucun calendrier de
  jours fériés n'est modélisé. Hypothèse d'école, cohérente avec la définition BIMCO 2013
  des "running hours" ; les chartes réelles amendées peuvent préciser d'autres conditions.
- **Montant du demurrage** : prorata horaire du taux journalier (taux × heures / 24).

### Décompte du laytime (inspiré de l'ASBATANKVOY)

- **Début** : le plus tôt entre NOR + délai de grâce et l'arrivée à quai (clause 6). Le
  délai de grâce est un paramètre de la charte (`nor_grace_hours`), 6 h par défaut,
  hypothèse d'école.
- **Fin** : la clause 11 prévoit la déconnexion des tuyaux. Simplification : le code utilise
  la fin des opérations (`OPS_END`).
- **Périodes exclues du laytime** (clause 7) : panne ou état du navire, trajet de l'ancrage
  au quai, vidange du ballast ou des slops, interdiction de travailler de nuit imposée par
  l'armateur ou le port.
- **Périodes qui comptent dans le laytime** : déplacement entre postes (clause 9),
  interdiction de nuit imposée par l'affréteur ou le destinataire (clause 7).
- **Demi-taux de demurrage** (clause 8) : facteur 0,5 sur le taux de demurrage (le laytime
  n'est pas concerné), en cas de tempête, incendie, explosion, grève ou panne chez
  l'affréteur ou le fournisseur. Voir « Taux réduit » ci-dessous pour la façon dont le
  code l'applique.

### Ce que le code applique aujourd'hui

- **Délai de grâce** : `CharterParty.nor_grace_hours`, 6 h par défaut. Chaque charte peut
  fixer le sien. Une valeur négative est refusée (`ValueError`) ; 0 est accepté.
- **Arrivée à quai** : le début du laytime utilise `BERTH_ALL_FAST`. S'il est absent de la
  chronologie, le code se replie sur `OPS_START` (simplification des premiers cas).
- **Simplification** : la fin du laytime reste `OPS_END`, à la place de la déconnexion des
  tuyaux. Le type `HOSES_DISCONNECTED` existe dans le modèle mais n'est pas encore utilisé.
- **Documents de cargaison** : hypothèse d'école, ils sont traités pendant les opérations.
  Le navire n'attend pas de documents après la fin des opérations.
- **Attente de quai hors du contrôle de l'affréteur** (clause 6) : pas de mécanisme
  dédié. L'utilisateur la déclare par une `Interruption` allant de NOR + délai de grâce jusqu'à
  `BERTH_ALL_FAST`, avec le motif « attente de quai hors du contrôle de l'affréteur ».
- **Périodes exclues** : on les passe à `compute_laytime` sous forme de liste d'`Interruption`
  (début, fin, motif). Toute interruption passée est exclue du laytime. Seule la partie
  située pendant le laytime (avant le début du demurrage) est retirée.
- **Hypothèse : once on demurrage, always on demurrage** (« une fois en demurrage,
  toujours en demurrage »). Règle du droit anglais, avec des exceptions possibles selon
  la charte. Une fois le demurrage commencé, les interruptions ne retirent plus rien : le
  demurrage court jusqu'à `OPS_END`. Seules les périodes à taux réduit peuvent encore
  modifier le montant. Sources : Schofield, *Laytime and Demurrage* ; BIMCO ;
  Steamship Mutual.
- **Interruptions qui se chevauchent** : refusées (`ValueError`), sinon une même heure
  serait retirée deux fois. Deux interruptions bout à bout sont acceptées.
- **Taux réduit** : on passe à `compute_laytime` une liste de `ReducedRatePeriod`
  (début, fin, facteur, motif). Une période compte, qu'elle tombe pendant le laytime ou
  pendant le demurrage (entre le début du laytime et `OPS_END`) :
  - heures réduites = min(heures de demurrage ; total des heures des périodes réduites)
  - heures facturées = heures de demurrage − heures réduites × (1 − facteur)

  Les heures de demurrage renvoyées restent le temps réel ; seul le montant est réduit.
  `compute_laytime_detail` donne aussi leur répartition entre taux plein et taux réduit.
- **Hypothèse** : une période à taux réduit retarde l'opération d'autant d'heures que sa
  durée. Cette règle suit des sentences d'arbitrage citées par Skuld (indice, pas règle
  établie).
- **Hypothèse** : si une période réduite chevauche une interruption pendant le laytime, les
  heures communes ne sont pas comptées comme réduites. Elles ont déjà arrêté l'horloge du
  laytime ; les compter deux fois avantagerait deux fois l'affréteur.
- **Hypothèse** : toutes les périodes réduites ont le même facteur. Sinon, le code lève une
  erreur (`ValueError`).
- **Périodes réduites qui se chevauchent** : refusées (`ValueError`). Deux périodes bout à
  bout sont acceptées.
- **Contrôles de cohérence** : le moteur refuse les données absurdes avec une `ValueError`
  et un message en français :
  - `OPS_END` pas strictement après `OPS_START` (contrôle passé si `OPS_START` est absent) ;
  - une `Interruption` ou une `ReducedRatePeriod` dont la fin n'est pas strictement après
    le début ;
  - deux interruptions, ou deux périodes réduites, qui se chevauchent ;
  - un facteur de taux réduit hors de [0 ; 1] (0 et 1 acceptés) ;
  - un laytime alloué, un délai de grâce ou un time bar négatif (0 accepté) ;
  - un taux de demurrage négatif ou nul.

  Une période qui tombe hors du laytime et du demurrage est acceptée : elle n'a aucun
  effet.

## Limites connues

- **Hypothèses d'école** : les règles sont des hypothèses d'école inspirées de
  l'ASBATANKVOY, pas un avis juridique.
- **Pas de despatch** : voir la section « Despatch : non modélisé ».
- **Début et fin du laytime simplifiés** : le début du laytime utilise l'arrivée à quai
  (`OPS_START` ou `BERTH_ALL_FAST`) et la fin utilise `OPS_END`, par simplification (la
  clause 11 prévoit la déconnexion des tuyaux). `OPS_END` peut venir après la déconnexion
  des tuyaux : ce temps compte alors dans le laytime, ce qui avantage l'armateur par
  rapport à la clause 11. Les étapes après pompage (vidange et soufflage des lignes,
  jaugeage, échantillons, calcul des quantités) ne sont pas détaillées.
- **Fin et chronologie** : le moteur termine le laytime à OPS_END ; l'événement
  HOSES_DISCONNECTED (clause 11 de l'ASBATANKVOY) existe mais n'est pas utilisé dans le
  calcul. Les chronologies incohérentes impliquant BERTH_ALL_FAST ne sont pas contrôlées.
- **Demi-taux de demurrage** : il suppose qu'un événement concerné retarde l'opération
  pendant toute sa durée ; c'est une hypothèse de projet, indiquée par des décisions
  d'arbitrage rapportées, pas une règle générale.
- **Changement d'heure non géré** : lors d'un passage heure d'été / heure d'hiver, les
  durées sont calculées en heures d'horloge, pas en temps réellement écoulé (écart
  possible d'1 h). Règle à fixer.
- **Montants en flottants** : les heures et les montants en USD sont des nombres à virgule
  (`float`), sans arrondi comptable. Un montant peut donc afficher des décimales
  inattendues (ex. `6250.000000001`).
- **Attente de quai non jugée** : le programme ne juge pas si l'attente de quai est hors du
  contrôle de l'affréteur. C'est l'utilisateur qui le déclare. S'il ne déclare rien, le
  temps d'attente compte comme laytime utilisé.
- **Time bar, valeur** : la valeur de 90 jours est fictive.
- **Time bar, documents justificatifs** : les documents justificatifs exigés (journaux de
  temps, NOR, journaux de pompage, lettres de protestation) ne sont pas modélisés.
- **Time bar, document manquant** : les conséquences d'un document manquant (réclamation
  entièrement perdue ou en partie) ne sont pas modélisées : la jurisprudence est partagée
  (Eternity 2008 contre l'avis non contraignant dans Amalie Essberger 2019).
- **Time bar, point de départ** : le point de départ réel est souvent l'achèvement du
  déchargement du dernier lot, pas `OPS_END`.

## Time bar (hypothèse du projet)

Règle retenue :

- Champ `time_bar_days` dans `CharterParty`, fixé à **90 jours** par défaut. C'est une
  **valeur fictive**.
- Une réclamation de demurrage est dans les temps si sa date est inférieure ou égale à
  `OPS_END` + `time_bar_days` : l'instant exact de la date limite compte. La fonction
  `is_claim_in_time` fait cette vérification.

Justification :

- Le formulaire ASBATANKVOY de base ne contient pas de time bar. Il est ajouté par des
  clauses supplémentaires dans les chartes réelles (ex. cas Amalie Essberger, 2019, sur
  une charte ASBATANKVOY amendée).
- Le cabinet HFW (article "Demurrage time bar clauses") indique que ce délai est souvent
  de 90 jours et qu'il court à partir de l'achèvement du déchargement. Nous utilisons
  `OPS_END` comme substitut simplifié.
- Le cours de M. Becard (cours 1, diapositive 59) mentionne qu'il existe un time bar dans
  les contrats, sans donner de durée.
- La valeur de 90 jours est donc un ordre de grandeur cité dans la pratique, pas une règle
  générale : chaque charte fixe sa propre durée.

## Pourquoi une panne du navire est exclue du laytime

Une panne du navire est un retard dont l'armateur est responsable. Le laytime est le temps alloué à l'affréteur pour charger ou décharger : il est donc mis en pause pendant la panne, et ce temps n'est pas compté dans le temps utilisé. Sans cette règle, l'affréteur paierait du demurrage pour un retard qu'il n'a pas causé. Cette règle s'inspire de la clause 7 du formulaire ASBATANKVOY (hypothèse d'école, pas une charte réelle).

Exemple : laytime autorisé 24 h, opération de 26 h au total, dont 3 h de panne du navire. Sans la panne, le calcul donnerait 2 h de demurrage. Avec la panne, le temps utilisé est de 23 h, donc 0 h de demurrage et 0 USD.

## Despatch : non modélisé

Le despatch est une somme payable par l'armateur à l'affréteur si le chargement ou le déchargement est terminé avant la fin du laytime (définition BIMCO, Laytime Definitions for Charter Parties 2013). Il n'est dû que si la charte le prévoit, le plus souvent à la moitié du taux de demurrage (Schofield, Laytime and Demurrage). Il est courant en vrac sec mais rare dans les chartes de tankers (Trans-Lex, principe X.1), et le formulaire ASBATANKVOY consulté n'en contient pas.

Pour cette raison, il n'est pas modélisé : quand le laytime n'est pas dépassé, le résultat est 0 h de demurrage et 0 USD, même s'il reste du temps de laytime inutilisé. Ce choix est une simplification liée à la portée du projet, pas une affirmation que le despatch n'existe jamais sur un tanker.

Extension possible : ajouter un facteur de despatch (par exemple 0,5) et une base de calcul "working time saved" ou "all time saved", dont le choix change le résultat.

## Coût et marge (v1)

Le module `src/margin.py` calcule la marge d'une cargaison de diesel achetée FOB et vendue
CIF. Les entrées sont regroupées dans `CargoDeal` ; `compute_margin` renvoie le détail de
chaque poste (`MarginBreakdown`), pas seulement la marge. Toutes les valeurs sont fictives.

Formules :

- revenu = prix CIF × tonnes
- achat = prix FOB × tonnes
- fret = flat rate × WS / 100 × tonnes (WS 120 = 120 % du flat rate)
- assurance = taux d'assurance × 110 % × valeur de la facture de vente (le revenu)
- marge = revenu − achat − fret − assurance − demurrage
- marge par tonne = marge / tonnes

Exemple (cas N, fictif) : 37 000 t, FOB 700 USD/t, CIF 735 USD/t, flat rate 20 USD/t,
WS 120, assurance 0,2 %, demurrage 6 250 USD. Fret 24 USD/t, soit 888 000 USD ; revenu
27 195 000 ; achat 25 900 000 ; assurance 59 829 ; marge 340 921 USD, soit environ
9,21 USD/t.

Hypothèses :

- **Demurrage** : il vient du moteur de laytime (montant renvoyé par `compute_laytime`).
  Hypothèse de projet : le vendeur le supporte et ne le refacture pas à l'acheteur.
- **Assurance** : couverture à 110 % de la valeur de la facture de vente (source : cours).
- **Arrondis** : aucun arrondi en cours de calcul, on garde les flottants ; seul
  l'affichage arrondit.
- **Contrôles de cohérence** (`ValueError`, message en français) : quantité négative ou
  nulle, prix FOB, prix CIF ou flat rate négatif, WS négatif ou nul, taux d'assurance
  négatif, demurrage négatif. Les prix, le flat rate, le taux d'assurance et le demurrage
  à 0 sont acceptés.

Limites :

- pas de coût de financement ;
- pas d'ajustement de qualité ;
- pas de pertes de produit en transport ;
- pas de frais d'inspection ;
- pas de quantité minimale ni d'overage du WS (fret calculé sur la quantité réelle, au
  même WS pour toutes les tonnes).

## Du laytime à la marge

Le module `src/cargo_result.py` relie les deux précédents : `compute_cargo_result` calcule
le demurrage avec le moteur de laytime, puis la marge avec ce montant.

Exemple d'utilisation (cas O, valeurs **fictives**), à lancer depuis le dossier `src/` :

```python
from datetime import datetime

from cargo_result import compute_cargo_result
from margin import CargoDeal
from models import PORT_TZ, CharterParty, Event, EventType

charter_party = CharterParty(
    laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000, nor_grace_hours=6
)
events = [
    Event(EventType.NOR_TENDERED, datetime(2026, 1, 5, 8, tzinfo=PORT_TZ)),
    Event(EventType.OPS_START, datetime(2026, 1, 5, 15, tzinfo=PORT_TZ)),
    Event(EventType.OPS_END, datetime(2026, 1, 8, 14, tzinfo=PORT_TZ)),
]
deal = CargoDeal(
    quantity_mt=37_000,
    fob_price_usd_per_mt=700,
    cif_price_usd_per_mt=735,
    flat_rate_usd_per_mt=20,
    worldscale_points=120,
    insurance_rate=0.002,
)

result = compute_cargo_result(charter_party, events, deal)

print(f"Laytime utilisé : {result.laytime.used_hours:.0f} h")
print(f"Demurrage : {result.laytime.demurrage_hours:.0f} h")
print(f"Demurrage : {result.laytime.demurrage_usd:.0f} USD")
print(f"Marge sans demurrage : {result.margin_without_demurrage_usd:.0f} USD")
print(f"Marge : {result.margin.margin_usd:.0f} USD")
print(f"Marge par tonne : {result.margin.margin_usd_per_mt:.5f} USD/t")
print(f"Part absorbée par le demurrage : {result.demurrage_share:.1%}")
```

Résultat :

```
Laytime utilisé : 72 h
Demurrage : 48 h
Demurrage : 50000 USD
Marge sans demurrage : 347171 USD
Marge : 297171 USD
Marge par tonne : 8.03165 USD/t
Part absorbée par le demurrage : 14.4%
```

Le laytime commence lundi 14:00 (NOR + 6 h) et l'opération finit jeudi 14:00 : 72 h, dont
48 h au-delà des 24 h allouées.

Hypothèses :

- **Demurrage supporté par le vendeur** : il ne le refacture pas à l'acheteur (hypothèse de
  projet). Tout le demurrage est donc retiré de sa marge.
- **Demurrage calculé, pas saisi** : `demurrage_usd` doit rester à 0 (valeur par défaut)
  dans `CargoDeal`. Sinon, le code lève une `ValueError`.
- **Part absorbée** = demurrage / marge sans demurrage, sous forme de fraction. Elle dépasse
  1 (100 %) si le demurrage est plus grand que cette marge. Si la marge sans demurrage est
  nulle ou négative, la part n'a pas de sens : le code renvoie `None`.
