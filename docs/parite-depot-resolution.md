# Parité entre le dépôt et la résolution

Invariant du projet : un lot accepté au dépôt (`GameTurns.submit`, dont le
contrôle est `knowledge.validate`) ne doit jamais faire lever `InvalidTurn` ou
`UnsupportedScenario` à la résolution. Sinon, tout le tour gelé échoue, sans
résultat officiel. Ce document mesure les écarts profil par profil, classe
chaque code de refus et planifie les lots de correction. Les lots P1
([NBL-D55](decisions.md#nbl-d55--blocage-dune-mine-et-relevé-repris-à-la-capture-dans-les-profils-ordinaires-acceptée-le-13-décembre-2026))
et P4 ([NBL-D89](decisions.md#nbl-d89--main-dœuvre-dune-mine-selon-d13-dans-les-profils-du-blocage-acceptée-le-13-décembre-2026))
sont réalisés.

## Méthode

Le fuzz [`tests/parite_fuzz.py`](../tests/parite_fuzz.py) tire, pour chaque
profil, de petites galaxies de trois Empereurs : trois à cinq mondes en anneau,
mines possédées ou neutres, protections, flottes en paix ou en guerre et
parfois une enveloppe vide, selon ce que le profil admet. Il joue quatre tours :

- tours 4 et 6 : chaque joueur tire des ordres variés parmi les actions
  raccordées du profil. Le contrôle du dépôt les filtre comme un joueur le
  ferait : les ordres cités en erreur sont retirés, puis le lot est validé de
  nouveau. Seul un lot accepté est gelé ;
- tours 5 et 7 : aucun ordre.

Chaque tour est d’abord résolu sans ordre. Un refus de résolution est classé
ainsi :

- **ouverture** : l’instantané tiré refuse déjà le tour 4 sans ordre ;
- **automatique** : après au moins un tour résolu, l’état refuse un tour sans ordre ;
- **ordres** : le tour sans ordre passerait, mais le lot accepté au dépôt le fait refuser.

Les refus d’ouverture et automatiques sont tous deux des refus sans ordre :
aucun diagnostic de dépôt ne peut les prévenir. Une galaxie s’arrête à son
premier refus. Chaque galaxie a sa graine ; l’empreinte du résultat de chaque
tour résolu est conservée, ce qui permet de comparer deux versions du moteur
galaxie par galaxie.

La variante à Pirate (`--pirates`) tire `piratage-automatique/1`,
`neutralisation-mines/1`, `rapport-chargements-mp/1` et `tresors-statiques/3`
avec P en Pirate et une flotte de 8 à 20 VC du Pirate en guerre en plus :
le piratage automatique (R02 § VI.2.2) y prend des flottes dans environ un
tiers des galaxies dès le tour 4.

```sh
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000            # moteur actuel
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --avant    # comportement antérieur à P1 (et à P4)
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --avant-p4 # après P1, avant P4
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --pirates  # variante à Pirate
```

Le fuzz différentiel compare deux moteurs lancés dans des processus séparés.
Chacun écrit ses traces (`--traces`), puis `--comparer` vérifie que chaque tour
résolu par la référence l’est à l’identique, et qu’un refus de la référence
autre qu’un code de P1 ou de P4 (`P1_CODES`, `P4_CODES`) reste le même :

```sh
git worktree add --detach /tmp/wt-main-ref origin/main
PYTHONPATH=/tmp/wt-main-ref/src:tests python3 tests/parite_fuzz.py 1000 --traces > main.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --traces > candidat.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py --comparer main.json candidat.json
git worktree remove /tmp/wt-main-ref
```

### Profils mesurés

`local_pilot.provision_pilot` accepte tout profil cohérent avec le dossier de
départ et `start_setup` ne fixe pas de profil. Le lanceur fictif
`examples/recette_multirole.py` lance réellement `fin-pilote-sans-tresors/1`
(v1, défaut), `pilote-ordinaire/6` (v6), `pilote-ordinaire/7` (v7),
`tresors-web/1`, `tresors-traversee-trou-noir/1`,
`chargements-mp-concurrents/1` et `rapport-chargements-mp/1`. Ce dernier est le
profil le plus complet de la chaîne : il reprend tous les maillons non
Missionnaire et non Explorateur. `pilote-ordinaire/3` sert à la
[recette pilote intégrale](recette-pilote-integrale.md). Les maillons
intermédiaires `capture-ordinaire/1`, `mines-conventions/1`,
`mines-population-locale/1` et `neutralisation-mines/1` situent l’apparition de
chaque règle. Les profils à trésors ne sont pas tirés : ils ajoutent des gardes
de contenants sans changer les règles mesurées.

## Mesures avant P1

1 000 galaxies par profil, état du moteur à `d2d696d`. Une cellule `a/o` donne
les refus sans ordre (ouverture + automatique) et les refus dus aux ordres. Le
point marque un code absent.

| Code | trajet/1 | v1 | capture/1 | p3 | mines-conv/1 | p4 | p5 | mines-pop/1 | v6 (p6) | v7 (p7) | neutr-mines/1 | rapport-mp/1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `blocage_industriel_minier_hors_tranche` | · | · | · | 190/26 | 183/31 | 163/22 | 151/24 | 145/85 | 170/76 | 169/93 | 163/80 | 160/85 |
| `blocage_industriel_variable_hors_tranche` | · | · | · | 41/62 | 57/56 | 44/80 | 45/89 | 36/91 | 37/86 | 55/96 | 49/119 | 60/116 |
| `industrie_et_main_d_oeuvre_miniere_hors_tranche` | · | · | 145/9 | 160/10 | 178/14 | 194/12 | 199/12 | · | · | · | · | · |
| `interaction_en_trajet_hors_tranche` | 0/98 | 0/105 | 0/35 | 0/42 | 0/46 | 0/49 | 0/31 | 0/59 | 0/53 | 0/46 | 0/72 | 0/62 |
| `enveloppe_tierce_sur_monde_protege_hors_tranche` | · | · | 45/2 | 57/4 | 54/3 | 38/2 | 56/3 | 62/9 | 63/7 | · | · | · |
| `enveloppe_protection_neutre_hors_tranche` | · | · | 34/1 | 32/0 | 41/2 | 50/2 | 26/3 | 36/11 | 38/7 | 40/8 | 34/5 | · |
| `capture_de_flotte_vide_sur_monde_protege` | 162/20 | 160/15 | · | · | · | · | · | · | · | · | · | · |
| `blocage_production_hors_tranche` | · | · | 283/53 | · | · | · | · | · | · | · | · | · |
| `surpopulation_a_l_arrivee` | 0/141 | 0/154 | · | · | · | · | · | · | · | · | · | · |
| `capture_ordinaire_de_mine_hors_tranche` | · | · | 75/26 | 69/16 | · | · | · | · | · | · | · | · |
| `surpopulation_et_mine_hors_tranche` | · | · | 0/4 | 0/10 | 0/14 | 0/8 | 0/10 | 0/20 | 0/14 | 0/27 | 0/25 | 0/24 |
| `enveloppe_plusieurs_camps_hors_tranche` | · | · | 10/1 | 13/1 | 18/1 | 22/0 | 29/7 | 16/5 | 22/6 | · | · | · |
| `emigration_et_blocage_hors_tranche` | · | · | · | 0/12 | 0/24 | 0/14 | 0/10 | 0/11 | 0/21 | 0/17 | 0/22 | 0/20 |
| `fuite_combat_hors_tranche` | 0/46 | 0/53 | 0/18 | 0/1 | · | 0/1 | 0/1 | 0/4 | 0/3 | 0/3 | 0/2 | 0/7 |
| `quantite_chargement_mp_hors_tranche` | · | · | 0/6 | 0/7 | 0/7 | 0/9 | 0/6 | 0/16 | 0/12 | 0/21 | 0/28 | 0/17 |
| `posture_enveloppe_capturee_hors_tranche` | · | · | 7/5 | 11/0 | 9/1 | 11/4 | 13/8 | 13/6 | 12/10 | · | · | · |
| `budget_de_production_insuffisant` | · | · | 0/1 | 0/9 | 0/8 | 0/9 | 0/14 | 0/9 | 0/11 | 0/11 | 0/11 | 0/16 |
| `neutralisation_miniere_hors_tranche` | · | · | · | · | 7/4 | 7/6 | 13/2 | 7/5 | 16/2 | 15/8 | · | · |
| `combat_flotte_detruite_hors_tranche` | 0/22 | 0/19 | 0/9 | 0/7 | 0/12 | 0/10 | · | · | · | · | · | · |
| `combat_flotte_vide_hors_tranche` | 0/4 | 0/5 | 0/1 | 0/1 | 0/1 | 0/4 | 0/1 | 0/6 | 0/1 | 0/10 | 0/13 | 0/10 |
| `croissance_et_main_d_oeuvre_miniere_hors_tranche` | · | · | 13/0 | 14/0 | · | · | · | · | · | · | · | · |
| `compteur_capture_miniere_hors_tranche` | · | · | 0/9 | 0/10 | · | · | · | · | · | · | · | · |
| `fuite_flotte_detruite_hors_tranche` | · | · | · | 0/5 | 0/7 | 0/7 | · | · | · | · | · | · |
| `emigration_et_mine_hors_tranche` | · | · | 0/3 | 0/3 | 0/1 | 0/4 | 0/1 | · | · | · | · | · |
| `fuite_combat_non_isole_hors_tranche` | · | · | · | · | 0/1 | 0/2 | 0/1 | 0/1 | 0/1 | 0/3 | 0/2 | 0/1 |
| `traversee_monde_vise_hors_tranche` | · | · | · | · | 0/1 | · | · | 0/3 | 0/2 | 0/2 | 0/1 | 0/1 |
| `embuscade_flotte_detruite_hors_tranche` | · | · | · | · | · | · | · | 0/1 | 0/2 | 0/3 | · | 0/2 |
| `repartition_protections_mixtes_hors_tranche` | · | · | · | · | 0/1 | 0/2 | 0/3 | · | · | · | · | · |
| `combat_multilateral_hors_tranche` | 0/1 | 0/3 | · | · | · | · | · | · | · | · | · | · |
| `enveloppe_monde_sans_population_hors_tranche` | · | · | · | · | · | 1/0 | 0/2 | · | 1/0 | · | · | · |
| `tirs_concentres_hors_tranche` | · | · | · | 0/1 | · | · | · | · | · | · | · | · |
| `tirs_concentres_protections_hors_tranche` | · | · | · | · | · | 0/1 | · | · | · | · | · | · |

Lecture :

- **Sans ordre**, les profils du blocage échouent surtout sur
  `blocage_industriel_minier_hors_tranche` : 1 494 refus sur 3 615. Ce sont des
  VC en guerre sur une mine industrielle d’un autre joueur. Vient ensuite
  `blocage_industriel_variable_hors_tranche` : 424 refus. Dans ces galaxies
  d’Empereurs, la sonde de phase montre qu’ils naissent tous à l’étape de
  capture : prise ou neutralisation d’un monde assiégé, ou enveloppe attribuée.
  Avec un Pirate, le piratage automatique en produit aussi : une flotte prise
  change l’orbite relevée (voir [la variante à Pirate](#variante-à-pirate)).
  Dans les profils sans D13,
  `industrie_et_main_d_oeuvre_miniere_hors_tranche` est aussi fréquent :
  une mine dont la population limite les industries actives.
- **Après un tour résolu**, les refus sans ordre sont rares : 9 à 17 pour
  1 000 galaxies, tous des codes de main-d’œuvre minière dans les profils sans
  D13, et aucun dans les profils avec D13. Les états d’ouverture tirés au
  hasard ne sont pas tous atteignables en partie. Ils servent de témoin des
  refus sans ordre, comme dans les revues M3.
- **Avec ordres**, 22 à 34 % des tours dont le lot a été accepté échouent.
  Les codes principaux sont `blocage_industriel_variable_hors_tranche`
  (arrivée, tir ou construction sur un site relevé), `interaction_en_trajet`,
  `emigration_et_blocage`, la surpopulation à l’arrivée et
  `budget_de_production_insuffisant`. Ce dernier vient de l’aperçu, qui ignore
  les postures adverses.

## Classement des codes

- **(a)** la règle est raccordée ailleurs et peut être étendue, comme en M3 ;
- **(b)** un refus au dépôt (diagnostic) suffit à rétablir la parité ;
- **(c)** il faut une règle nouvelle (décision).

Pour un refus sans ordre, seules (a) et (c) conviennent.

| Code | Nature | Classe | Règle ou piste | Lot |
| --- | --- | --- | --- | --- |
| `blocage_industriel_minier_hors_tranche` | sans ordre surtout | (a) | NBL-D51 (`BlockadeWindow(mines=True)`, `restrict`) | **P1** |
| `blocage_industriel_variable_hors_tranche`, étapes de capture et de piratage | sans ordre | (a) | NBL-D50 (`retake`) | **P1** |
| `blocage_industriel_variable_hors_tranche`, en cours de tour | ordres (arrivée, départ, tir, construction, sondage, transfert) | (c) | Budget engagé au poids 1, relevé repris pour l’activité après chaque phase (généraliser D50). Un diagnostic ne suffit pas : l’auteur de l’ordre ne connaît pas la posture adverse, et l’ordre peut venir d’un autre joueur. | P2 |
| `emigration_et_blocage_hors_tranche` | ordres | (c) | Même règle que P2 : l’émigration change la population, pas le budget déjà engagé. | P2 |
| `enveloppe_tierce_sur_monde_protege_hors_tranche`, `enveloppe_plusieurs_camps_hors_tranche`, `posture_enveloppe_capturee_hors_tranche`, `enveloppe_monde_sans_population_hors_tranche` | sans ordre surtout | (a) | NBL-D15 (`capture-enveloppes/1`) appliquée là où la base refuse, comme NBL-D52, pour ne pas toucher la projection des rencontres des tours résolus. | P3 |
| `enveloppe_protection_neutre_hors_tranche` | sans ordre | (a) | `enveloppes-protections-neutres/1` | P3 |
| `neutralisation_miniere_hors_tranche` | sans ordre | (a) | `neutralisation-mines/1` (NBL-D52 le fait pour M3) | P3 |
| `industrie_et_main_d_oeuvre_miniere_hors_tranche`, `croissance_et_main_d_oeuvre_miniere_hors_tranche`, `emigration_et_mine_hors_tranche` | sans ordre surtout | (a) | NBL-D13 à la seule mise au point (`mine_workforce_settlement_supported`) : même résultat sur les tours déjà résolus ; le rapport ne publie pas `active` et le budget suivant n’en dépend pas, d’où aucun format changé (NBL-D89). Hors blocage (`capture-ordinaire/1`), reste à P5. | **P4** |
| `capture_ordinaire_de_mine_hors_tranche`, `compteur_capture_miniere_hors_tranche` | sans ordre et ordres | (a) | NBL-D09 (`mines-conventions/1`) pour `capture-ordinaire/1` et `pilote-ordinaire/3` | P5 |
| `blocage_production_hors_tranche` | sans ordre surtout | (a) | Blocage IV.7 de `blocage-industriel/1`. Ne concerne que `capture-ordinaire/1` et `fuite-directe/1`, que le lanceur n’ouvre pas. | P5 |
| `capture_de_flotte_vide_sur_monde_protege` | sans ordre et ordres | (b) puis (a) | Refuser au dépôt un transfert qui vide sa flotte sur un monde protégé d’un autre joueur, puis D15 dans les profils de trajet. | P5 |
| `surpopulation_a_l_arrivee`, `surpopulation_et_mine_hors_tranche` | ordres | (b) partiel, (c) | Le dépôt refuse déjà le dépassement certain. Restent les arrivées d’autres joueurs et les cibles non observées. Il faut une règle pour l’excédent d’arrivée. | P6 |
| `quantite_chargement_mp_hors_tranche` | ordres | (b) | Borner au dépôt la quantité chargée par la capacité connue après ses propres transferts. | P6 |
| `interaction_en_trajet_hors_tranche` | ordres | (b) partiel, (c) | Le dépôt peut refuser un trajet qui traverse un monde protégé connu d’un autre joueur. Les trajets croisés d’autres joueurs demandent une règle. | P6 |
| `budget_de_production_insuffisant` | ordres | (c) | L’aperçu ignore les postures adverses (M09d, D51). Il faut une règle d’exécution partielle, par exemple dans l’ordre de saisie, ou publier la pression subie. | P7 |
| `combat_flotte_detruite`, `fuite_flotte_detruite`, `fuite_combat`, `combat_flotte_vide`, `embuscade_flotte_detruite`, `fuite_combat_non_isole`, `combat_multilateral`, `tirs_concentres*`, `repartition_protections_mixtes`, `traversee_monde_vise` | ordres | (a) dans les profils anciens, (c) ailleurs | `flottes-videes/1`, `tirs-concentres/1`, `tirs-protections-mixtes/1`. Le reste relève des limites du combat. | P8 |

## Plan des lots

Les lots vont du plus fréquent et du plus sûr au plus délicat. Chacun garde
identiques les tours déjà résolus, avec le test différentiel du fuzz. Une
nouvelle version de profil n’est créée que si un résultat ou un rapport déjà
produit changerait. P4 est avancé juste après P1 : dans les profils sans D13,
P1 déplace au tour suivant un refus sans ordre sur une mine assiégée (voir
[les limites](#limites)), que seul P4 lève.

1. **P1 — NBL-D55, réalisé.** Blocage d’une mine (D51) et relevé repris aux
   étapes de capture et de piratage (D50), dans tous les profils où
   `blockade_supported` est vrai.
2. **P4 — NBL-D89, réalisé.** Main-d’œuvre minière D13 à la mise au point des
   profils du blocage sans D13 (`blocage-industriel/1`, `pilote-ordinaire/3` à
   `/5`, `mines-conventions/1`, `annulation-embuscade/1`, `embuscade-orbite/1`,
   `flottes-videes/1`, `nommage-mondes/1`, `sondage-cargaison/2`, `tirs-*` et
   les quatre profils Robotron), sur place, sans format publié changé.
3. **P2 — Blocage variable en cours de tour (décision).** Le budget reste engagé
   au poids 1. Le relevé est repris pour l’activité de la mise au point chaque
   fois que l’orbite, le propriétaire, la défense ou la population d’un site
   change. C’est désormais le premier refus des profils lançables : 18 % des tours
   avec ordres de `rapport-chargements-mp/1` et 19 % de ceux de v7. Ce lot couvre aussi
   `emigration_et_blocage`.
4. **P3 — Enveloppes et neutralisation minière (extension).** D15,
   protections neutres et neutralisation d’une mine disputée, appliquées dans
   les profils v6 et v7 et leurs prédécesseurs, là seulement où la base refuse.
5. **P5 — Profils anciens.** D09 et blocage IV.7 dans `capture-ordinaire/1`
   et `pilote-ordinaire/3`, main-d’œuvre minière de `capture-ordinaire/1`
   (hors blocage, donc hors P4), et diagnostic de dépôt sur une enveloppe vidée
   sur un monde protégé. Priorité faible : le lanceur n’ouvre pas ces profils.
6. **P6 — Diagnostics de dépôt (b).** Chargement de MP, trajets par un monde
   protégé connu et surpopulation certaine.
7. **P7 — Budget sous posture cachée (décision).** Exécution partielle ou
   publication de la pression subie.
8. **P8 — Limites du combat.**

## P1 — NBL-D55 réalisé

Changements du moteur (`src/nebula/coloniser.py`, `src/nebula/_blockade_turn.py`) :

- `mine_blockade_supported` et `blockade_retake_supported` valent
  `blockade_supported` : le périmètre est exactement celui de ce prédicat,
  c’est-à-dire `blocage-industriel/1` et tout profil qui en reprend le blocage
  industriel. `missionnaire-conversion/1`, qui avait déjà ces deux règles, ne
  change pas. Aucun profil n’est créé ni renommé (voir la politique de version
  de [NBL-D55](decisions.md#nbl-d55--blocage-dune-mine-et-relevé-repris-à-la-capture-dans-les-profils-ordinaires-acceptée-le-13-décembre-2026),
  confirmée par le propriétaire du projet le 13 décembre 2026).
- `BlockadeWindow` relève toujours les mines ; le paramètre `mines`, la branche
  `_unsurveyed` et le refus `blocage_industriel_minier_hors_tranche` du
  relevé, devenus inatteignables, sont retirés. Sans D13, l’activité d’une
  mine perd le blocage (`restrict`) comme avec D13.
- L’instantané suivant n’admet une activité de mine inférieure au maximum,
  sans D13, que si elle vaut ce maximum moins le blocage de son orbite
  (`settled_activity`) : c’est la valeur que la mise au point a publiée,
  puisque l’orbite de fin de tour est celle de l’instantané. Elle ne limite pas
  le budget. Depuis P4, toute activité jusqu’au maximum est admise (voir
  [P4](#p4--nbl-d89-réalisé)).
- `BlockadeWindow.retake` est appelé à l’étape de capture et, depuis la
  correction I2, à l’étape du piratage automatique pour les mondes dont une
  flotte a été prise, pour tout profil du blocage.

Mesures après P1, même fuzz et mêmes graines :

| Profil | Auto. avant | Auto. après | Ordres avant | Ordres après | Tours résolus avant → après |
|---|---|---|---|---|---|
| `trajet-ordinaire/1` | 162+0 | 162+0 | 332 (22 %) | 332 (22 %) | 2342 → 2342 |
| `fin-pilote-sans-tresors/1` | 160+0 | 160+0 | 354 (24 %) | 354 (24 %) | 2282 → 2282 |
| `capture-ordinaire/1` | 600+12 | 600+12 | 183 (27 %) | 183 (27 %) | 968 → 968 |
| `pilote-ordinaire/3` | 578+9 | 513+10 | 227 (34 %) | 287 (38 %) | 884 → 916 |
| `mines-conventions/1` | 530+17 | 411+18 | 235 (31 %) | 342 (38 %) | 1040 → 1103 |
| `pilote-ordinaire/4` | 516+14 | 417+16 | 248 (31 %) | 342 (38 %) | 1078 → 1108 |
| `pilote-ordinaire/5` | 520+12 | 430+13 | 228 (29 %) | 310 (35 %) | 1120 → 1162 |
| `mines-population-locale/1` | 315+0 | 165+0 | 342 (30 %) | 477 (36 %) | 1592 → 1678 |
| `pilote-ordinaire/6` | 359+0 | 195+0 | 314 (29 %) | 458 (36 %) | 1514 → 1622 |
| `pilote-ordinaire/7` | 279+0 | 72+0 | 348 (28 %) | 533 (36 %) | 1750 → 1876 |
| `neutralisation-mines/1` | 246+0 | 36+0 | 380 (30 %) | 562 (37 %) | 1750 → 1890 |
| `rapport-chargements-mp/1` | 220+0 | 0+0 | 361 (27 %) | 549 (34 %) | 1936 → 2092 |

| Code | trajet/1 | v1 | capture/1 | p3 | mines-conv/1 | p4 | p5 | mines-pop/1 | v6 (p6) | v7 (p7) | neutr-mines/1 | rapport-mp/1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `blocage_industriel_variable_hors_tranche` | · | · | · | 0/115 | 0/134 | 0/141 | 0/160 | 0/241 | 0/230 | 0/286 | 0/275 | 0/286 |
| `industrie_et_main_d_oeuvre_miniere_hors_tranche` | · | · | 145/9 | 220/10 | 250/17 | 271/13 | 272/13 | · | · | · | · | · |
| `interaction_en_trajet_hors_tranche` | 0/98 | 0/105 | 0/35 | 0/45 | 0/51 | 0/57 | 0/31 | 0/68 | 0/70 | 0/59 | 0/84 | 0/75 |
| `enveloppe_tierce_sur_monde_protege_hors_tranche` | · | · | 45/2 | 60/5 | 66/3 | 41/2 | 62/3 | 69/10 | 73/7 | · | · | · |
| `emigration_et_blocage_hors_tranche` | · | · | · | 0/30 | 0/42 | 0/43 | 0/27 | 0/43 | 0/52 | 0/52 | 0/75 | 0/73 |
| `enveloppe_protection_neutre_hors_tranche` | · | · | 34/1 | 38/0 | 52/2 | 53/2 | 32/3 | 39/11 | 44/7 | 44/9 | 36/5 | · |
| `capture_de_flotte_vide_sur_monde_protege` | 162/20 | 160/15 | · | · | · | · | · | · | · | · | · | · |
| `blocage_production_hors_tranche` | · | · | 283/53 | · | · | · | · | · | · | · | · | · |
| `surpopulation_a_l_arrivee` | 0/141 | 0/154 | · | · | · | · | · | · | · | · | · | · |
| `budget_de_production_insuffisant` | · | · | 0/1 | 0/17 | 0/35 | 0/23 | 0/27 | 0/28 | 0/31 | 0/37 | 0/41 | 0/40 |
| `capture_ordinaire_de_mine_hors_tranche` | · | · | 75/26 | 152/16 | · | · | · | · | · | · | · | · |
| `enveloppe_plusieurs_camps_hors_tranche` | · | · | 10/1 | 25/1 | 25/1 | 37/0 | 40/7 | 23/6 | 38/6 | · | · | · |
| `surpopulation_et_mine_hors_tranche` | · | · | 0/4 | 0/11 | 0/15 | 0/8 | 0/12 | 0/23 | 0/16 | 0/33 | 0/28 | 0/27 |
| `neutralisation_miniere_hors_tranche` | · | · | · | · | 18/4 | 15/6 | 21/2 | 16/5 | 25/2 | 28/8 | · | · |
| `fuite_combat_hors_tranche` | 0/46 | 0/53 | 0/18 | 0/1 | · | 0/2 | 0/2 | 0/7 | 0/4 | 0/4 | 0/3 | 0/7 |
| `quantite_chargement_mp_hors_tranche` | · | · | 0/6 | 0/7 | 0/7 | 0/9 | 0/7 | 0/17 | 0/13 | 0/24 | 0/32 | 0/21 |
| `posture_enveloppe_capturee_hors_tranche` | · | · | 7/5 | 11/0 | 18/1 | 15/4 | 16/8 | 18/7 | 14/12 | · | · | · |
| `combat_flotte_detruite_hors_tranche` | 0/22 | 0/19 | 0/9 | 0/8 | 0/15 | 0/10 | · | · | · | · | · | · |
| `combat_flotte_vide_hors_tranche` | 0/4 | 0/5 | 0/1 | 0/1 | 0/1 | 0/4 | 0/1 | 0/6 | 0/2 | 0/11 | 0/14 | 0/15 |
| `croissance_et_main_d_oeuvre_miniere_hors_tranche` | · | · | 13/0 | 17/0 | · | · | · | · | · | · | · | · |
| `fuite_flotte_detruite_hors_tranche` | · | · | · | 0/6 | 0/10 | 0/9 | · | · | · | · | · | · |
| `compteur_capture_miniere_hors_tranche` | · | · | 0/9 | 0/10 | · | · | · | · | · | · | · | · |
| `fuite_combat_non_isole_hors_tranche` | · | · | · | · | 0/1 | 0/2 | 0/1 | 0/1 | 0/1 | 0/4 | 0/3 | 0/1 |
| `emigration_et_mine_hors_tranche` | · | · | 0/3 | 0/3 | 0/1 | 0/4 | 0/1 | · | · | · | · | · |
| `embuscade_flotte_detruite_hors_tranche` | · | · | · | · | · | · | · | 0/1 | 0/3 | 0/4 | 0/1 | 0/3 |
| `traversee_monde_vise_hors_tranche` | · | · | · | · | 0/1 | · | · | 0/3 | 0/2 | 0/2 | 0/1 | 0/1 |
| `repartition_protections_mixtes_hors_tranche` | · | · | · | · | 0/1 | 0/2 | 0/3 | · | · | · | · | · |
| `combat_multilateral_hors_tranche` | 0/1 | 0/3 | · | · | · | · | · | · | · | · | · | · |
| `enveloppe_monde_sans_population_hors_tranche` | · | · | · | · | · | 1/0 | 0/2 | · | 1/0 | · | · | · |
| `tirs_concentres_hors_tranche` | · | · | · | 0/1 | · | · | · | · | · | · | · | · |
| `tirs_concentres_protections_hors_tranche` | · | · | · | · | · | 0/1 | · | · | · | · | · | · |

- Sans ordre : les refus `minier` et `variable` disparaissent des galaxies
  d’Empereurs. Dans celles de `rapport-chargements-mp/1`, aucun tour sans ordre
  n’échoue plus (220 → 0). Avec un Pirate, la reprise à la capture seule en
  laissait : voir [la variante à Pirate](#variante-à-pirate).
  Dans v7, les refus passent de 279 à 72 ; dans les neuf profils du blocage,
  de 3 615 à 2 296 (−36 %). Les galaxies libérées atteignent parfois un autre
  refus existant, surtout la main-d’œuvre minière sans D13 (P4).
- Avec ordres : le taux de refus monte de 27 à 34 % dans
  `rapport-chargements-mp/1`. Les galaxies libérées gardent un siège actif, et
  tout ordre qui change l’orbite relevée sort de la tranche
  (`blocage_industriel_variable_hors_tranche`, P2). Le nombre de tours résolus
  augmente partout (1 936 → 2 092).
- Les profils sans blocage (trajet, v1, `capture-ordinaire/1`) sont identiques.

Preuves ([tests](../tests/test_parite_depot_resolution.py)) :

- oracle R02 p. 22 sur une mine dans `blocage-industriel/1` : 24 UP, 25 UP
  refusées, 25 industries actives, 23 sans défense, tour suivant à 25 UP ;
  oracle avec D13 ; refus maintenus d’une arrivée en guerre et d’une émigration
  sur le site ;
- reprise à la capture dans `mines-conventions/1`, v7 et
  `rapport-chargements-mp/1` : 8 UP bloquées, prise par P, 10 industries
  actives ; mine reprise au compteur 1 ; neutralisation d’un monde disputé ;
- reprise au piratage dans `piratage-automatique/1`, `tresors-statiques/3` et
  `rapport-chargements-mp/1` : 5 UP bloquées au poids 1, flotte d’E prise par
  le Pirate, 0 industrie active ; même cas sur une mine D13 ;
- instantané suivant : l’activité publiée d’une mine bloquée sans D13 est
  admise, une autre valeur inférieure au maximum est refusée ;
- limite sans D13 (voir [les limites](#limites)) : le tour du siège se résout,
  le tour suivant sans ordre est refusé ; avec D13, il se résout ;
- fuzz de quatre tours, dont deux sans ordre, sur 150 galaxies et trois profils,
  joué avant P1 (comportement antérieur rétabli par `before_p1`) puis après.
  Chaque tour résolu avant P1 garde la même empreinte de résultat. Aucun refus
  sans ordre `minier` ou `variable` ne reste. Les refus sans ordre diminuent et
  les tours sans ordre résolus augmentent. Même contrôle sur 100 galaxies à
  Pirate de `piratage-automatique/1` et `tresors-statiques/3`. Durée : environ
  5 s.

Les tests existants qui attendaient l’ancien refus attendent désormais le
résultat D55 (`test_blockade_turn`, bases `mines-conventions/1` de
`test_missionnaire_conversion`). Ceux où la flotte en guerre arrive, ou vide la
flotte adverse, sur une mine attendent `blocage_industriel_variable_hors_tranche` :
`test_black_hole_traversal`, `test_treasure_black_hole_turn` et
`test_fleet_destruction_turn`. Leur intention est conservée : pas de nouveau
tirage, refus hors tranche.

### Variante à Pirate

Le relevé n’était d’abord repris qu’à l’étape de capture. Le piratage
automatique, sans ordre, change ensuite l’orbite d’un monde assiégé : la
flotte prise passe au Pirate, en guerre. Dans `tresors-statiques/3`, le Pirate
qui prend une flotte en paix sur une mine assiégée faisait ainsi refuser le
tour (`blocage_industriel_variable_hors_tranche`). La reprise est désormais
appliquée aussi à l’étape du piratage, par le même mécanisme et dans les mêmes
profils. 1 000 galaxies à Pirate par profil ; une cellule donne les refus sans
ordre (dont `variable`), les refus dus aux ordres et les tours résolus :

| Profil | `origin/main` | P1, capture seule | P1, capture et piratage |
|---|---|---|---|
| `piratage-automatique/1` | 381 (87) · 358 · 1240 | 123 (46) · 594 · 1352 | 77 (0) · 637 · 1366 |
| `neutralisation-mines/1` | 386 (95) · 342 · 1292 | 104 (45) · 605 · 1400 | 59 (0) · 650 · 1402 |
| `rapport-chargements-mp/1` | 363 (122) · 343 · 1362 | 62 (62) · 625 · 1478 | 0 (0) · 686 · 1484 |
| `tresors-statiques/3` | 351 (109) · 368 · 1324 | 59 (59) · 643 · 1440 | 0 (0) · 698 · 1466 |

Sous `origin/main`, les autres refus sans ordre de ces galaxies sont
`blocage_industriel_minier_hors_tranche` (241 à 244). Les refus sans ordre qui
restent dans `piratage-automatique/1` et `neutralisation-mines/1` sont
`enveloppe_protection_neutre_hors_tranche` et
`neutralisation_miniere_hors_tranche` (P3). Aucun refus « automatique » après
un tour résolu n’apparaît, avant comme après.

### Fuzz différentiel contre `origin/main`

Moteur `origin/main` (`d2d696d`) et moteur candidat lancés dans des processus
séparés, avec les mêmes graines :

| Variante | Galaxies | Tours résolus, référence → candidat | Refus de P1 dans la référence, dont l’issue change | Tour résolu ou autre refus changé |
|---|---|---|---|---|
| Empereurs, 12 profils mesurés | 12 000 | 18 256 → 19 039 | 3 235, 2 440 | 0 |
| Pirate, 4 profils | 4 000 | 5 218 → 5 718 | 2 102, 1 665 | 0 |
| Empereurs, 12 autres profils du blocage ou du piratage | 7 200 | 7 277 → 7 617 | 2 176, 1 662 | 0 |

Les 12 autres profils sont `blocage-industriel/1`, `tirs-concentres/1`,
`tirs-protections/1`, `tirs-protections-mixtes/1`, `flottes-videes/1`,
`embuscade-orbite/1`, `annulation-embuscade/1`, `nommage-mondes/1`,
`sondage-cargaison/2`, `missionnaire-conversion/1`, `pillage-du-pirate/1` et
`tresors-piratage/1`, à 600 galaxies chacun. Les traces d’Empereurs du
candidat sont identiques octet pour octet à celles de P1 avant la correction
I2 : les mesures des tableaux précédents restent valables. Rejeu et reprise
entre versions : 12 118 résolutions de `origin/main` (300 galaxies par profil,
les deux variantes), encodées par le codec des points de reprise, sont
décodées et recalculées par le candidat avec la même empreinte de résultat.
Aucun instantané produit par le moteur n’est refusé par
`industrie_active_miniere_initiale_hors_tranche`.

## P4 — NBL-D89 réalisé

Changements du moteur (`src/nebula/coloniser.py`, `src/nebula/_blockade_turn.py`) :

- `mine_workforce_settlement_supported` vaut `local_mining_workforce_supported`
  ou `blockade_supported`. Là où il est vrai, la mise au point d’une mine
  possédée suit D13 : extraction à partir de la population nette après
  émigration et naissances, moins les ouvriers des autres tâches (et, dans les
  profils Robotron, les robots construits au tour, NBL-D79) ; industries
  actives `min(industries, MP, population − ouvriers − extraction)`, moins le
  blocage relevé (D55). Les refus `industrie_et_main_d_oeuvre_miniere_hors_tranche`,
  `emigration_et_mine_hors_tranche` et `croissance_et_main_d_oeuvre_miniere_hors_tranche`
  n’existent plus dans ces profils.
- `local_mining_workforce_supported` ne change pas : le rapport des profils sans
  D13 propre ne publie toujours pas l’activité (`IndustryMineDetails`), l’aperçu
  ne la lit pas, et le budget d’ouverture reste `min(industries, population, MP)`
  moins le blocage du poids 1. Aucun format publié ne change.
- L’instantané d’un profil du blocage admet toute activité entière d’une mine
  jusqu’à son maximum (au lieu du seul maximum moins le blocage de son orbite,
  D55) : elle ne limite pas le budget. `settled_activity` et
  `_settled_mine_activity`, devenus inutiles, sont retirés.
- `tests/parite_fuzz.py` : `before_p4` (option `--avant-p4`) rétablit le moteur
  antérieur à P4 ; `before_p1` retire désormais P1 et P4. `compare_traces`
  admet qu’un refus de `P4_CODES` de la référence change.

Pourquoi un tour déjà résolu ne change pas : les trois refus levaient dès que
les migrants, les naissances ou l’extraction auraient changé l’extraction ou les
industries actives. Quand aucun ne levait, l’extraction et l’activité de D13
sont égales aux valeurs de l’ancien calcul, qui les encadrent.

### Mesures, 1 000 galaxies par profil mesuré

Mêmes graines que P1. Une cellule `a → b` donne la référence (`origin/main`,
`5cffcff`) puis le candidat. « Levés » compte, parmi les refus P4 de la
référence, ceux dont le tour se résout désormais : pour un refus sans ordre, le
tour sans ordre ; pour un refus dû aux ordres, le tour avec le lot accepté au
dépôt.

| Profil | Refus P4 sans ordre → levés | Refus P4 sur lots acceptés → levés | Sans ordre (ouv.+auto.) | Ordres | Tours résolus |
|---|---|---|---|---|---|
| `capture-ordinaire/1` (hors blocage) | 158 → 0 | 12 → 0 | 600+12 → 600+12 | 183 (27 %) → 183 (27 %) | 968 → 968 |
| `pilote-ordinaire/3` | 237 → 237 | 13 → 13 | 513+10 → 286+0 | 287 (38 %) → 428 (39 %) | 916 → 1348 |
| `mines-conventions/1` | 250 → 250 | 18 → 18 | 411+18 → 179+0 | 342 (38 %) → 489 (38 %) | 1103 → 1564 |
| `pilote-ordinaire/4` | 271 → 271 | 17 → 17 | 417+16 → 162+0 | 342 (38 %) → 496 (38 %) | 1108 → 1638 |
| `pilote-ordinaire/5` | 272 → 272 | 14 → 14 | 430+13 → 171+0 | 310 (35 %) → 464 (35 %) | 1162 → 1696 |

Les sept autres profils mesurés (`trajet-ordinaire/1`, v1, `mines-population-locale/1`,
v6, v7, `neutralisation-mines/1`, `rapport-chargements-mp/1`) ont des traces
identiques octet pour octet, comme les quatre profils de la variante à Pirate,
tous dotés de D13.

Autres profils du blocage sans D13, 600 galaxies chacun :

| Profil | Refus P4 sans ordre → levés | Refus P4 sur lots acceptés → levés | Sans ordre (ouv.+auto.) | Ordres | Tours résolus |
|---|---|---|---|---|---|
| `blocage-industriel/1` | 139 → 139 | 16 → 16 | 299+6 → 166+0 | 187 (41 %) → 254 (38 %) | 542 → 844 |
| `tirs-concentres/1` | 139 → 139 | 11 → 11 | 295+1 → 157+0 | 183 (39 %) → 275 (41 %) | 581 → 808 |
| `tirs-protections/1` | 164 → 164 | 7 → 7 | 326+7 → 169+0 | 157 (36 %) → 260 (39 %) | 548 → 826 |
| `tirs-protections-mixtes/1` | 138 → 138 | 12 → 12 | 255+6 → 123+0 | 210 (40 %) → 293 (40 %) | 636 → 896 |
| `sondage-cargaison/2` | 143 → 143 | 8 → 8 | 318+6 → 181+0 | 167 (38 %) → 252 (38 %) | 531 → 818 |
| `flottes-videes/1` | 156 → 156 | 8 → 8 | 273+9 → 126+0 | 180 (35 %) → 273 (37 %) | 647 → 938 |
| `embuscade-orbite/1` | 170 → 170 | 12 → 12 | 270+14 → 114+0 | 201 (41 %) → 309 (42 %) | 563 → 858 |
| `annulation-embuscade/1` | 142 → 142 | 10 → 10 | 242+14 → 114+0 | 223 (43 %) → 309 (42 %) | 592 → 852 |
| `nommage-mondes/1` | 154 → 154 | 13 → 13 | 264+7 → 117+0 | 190 (37 %) → 279 (37 %) | 641 → 944 |
| `robotron-combat/1` | 158 → 158 | 12 → 12 | 244+8 → 94+0 | 214 (40 %) → 305 (39 %) | 643 → 958 |
| `robotron-robots/1` | 170 → 170 | 13 → 13 | 266+12 → 108+0 | 200 (40 %) → 290 (38 %) | 602 → 966 |
| `robotron-construction/1` | 141 → 141 | 11 → 11 | 228+8 → 95+0 | 184 (31 %) → 261 (32 %) | 797 → 1104 |
| `robotron-attaque/1` | 167 → 167 | 16 → 16 | 277+9 → 119+0 | 179 (35 %) → 271 (35 %) | 649 → 988 |

Les profils Robotron et `missionnaire-conversion/1` sont tirés avec un ensemble
de robots ou de convertis vide (Empereurs seuls, sans ordre de robots ni de
conversion). `missionnaire-conversion/1`, `pillage-du-pirate/1` et
`tresors-piratage/1`, dotés de D13, ont des traces identiques.

- Dans les 17 profils du blocage sans D13 mesurés, aucun refus de main-d’œuvre
  minière ne reste, avec ou sans ordre, et aucun refus « automatique » après un
  tour résolu ne reste (164 → 0) : le refus déplacé au tour suivant par P1
  (voir [les limites](#limites)) a disparu. Les refus sans ordre restants sont
  des refus d’ouverture d’autres lots : enveloppes et neutralisation minière
  (P3), capture d’une mine sans D09 (`capture_ordinaire_de_mine_hors_tranche`,
  P5, aussi dans `blocage-industriel/1`, `tirs-concentres/1`,
  `tirs-protections/1` et `sondage-cargaison/2`).
- Lots acceptés au dépôt : les 211 refus P4 dus aux ordres sont tous levés.
  Le taux de refus avec ordres reste de 32 à 42 % : les galaxies libérées
  atteignent les refus existants, surtout le blocage variable (P2),
  `emigration_et_blocage` (P2), les trajets (P6) et le budget (P7).
- `capture-ordinaire/1`, sans blocage, ne change pas (P5).

### Fuzz différentiel contre `origin/main`

Moteur `origin/main` (`5cffcff`) et moteur candidat lancés dans des processus
séparés, avec les mêmes graines :

| Variante | Galaxies | Tours résolus, référence → candidat | Refus P4 de la référence, dont l’issue change | Tour résolu ou autre refus changé |
|---|---|---|---|---|
| Empereurs, 12 profils mesurés | 12 000 | 19 039 → 20 996 | 1 262, 1 092 (les 170 autres dans `capture-ordinaire/1`) | 0 |
| Pirate, 4 profils | 4 000 | 5 718 → 5 718 (identique) | 0 | 0 |
| Empereurs, 16 autres profils | 9 600 | 11 204 → 15 032 | 2 130, 2 130 | 0 |

Les 16 autres profils sont les 13 du tableau précédent, plus
`missionnaire-conversion/1`, `pillage-du-pirate/1` et `tresors-piratage/1`.
Les traces du candidat sous `--avant-p4` sont identiques octet pour octet à
celles d’`origin/main` (Empereurs, 12 et 16 profils). Rejeu et reprise entre
versions : 13 366 résolutions d’`origin/main` (300 galaxies par profil, les
28 profils d’Empereurs et les 4 profils à Pirate), dont l’instantané, les
ordres gelés et le résultat sont encodés par le codec des points de reprise,
sont décodées et recalculées par le candidat : même empreinte, même résultat
encodé, et le résultat décodé égale le résultat recalculé.

Preuves ([tests](../tests/test_parite_depot_resolution.py)) :

- siège d’une mine sans D13 (limite de P1) : même premier tour avant et après
  P4 ; avant, le tour suivant sans ordre est refusé ; après, il se résout
  (4 UP bloquées, activité 0, 5 MP), comme dans `mines-population-locale/1`, et
  les trois tours sans ordre suivants aussi ;
- émigration depuis une mine dans `mines-conventions/1` : refusée avant P4,
  résolue après (5 habitants, 9 MP, activité 0) ; le rapport garde
  `IndustryMineDetails` ; au tour suivant, 1 UP reste engageable ; tours
  suivants sans ordre résolus ;
- naissance dans `blocage-industriel/1`, sans D08 : refusée avant P4, résolue
  après avec la même mine que `mines-conventions/1` (8 habitants, 13 MP) ;
- l’instantané admet toute activité jusqu’au maximum, pas au-delà ;
- fuzz de quatre tours sur 150 galaxies de `blocage-industriel/1`,
  `pilote-ordinaire/3` et `mines-conventions/1`, joué avant puis après P4 :
  aucun tour résolu ne change, tous les refus P4 changent d’issue, aucun ne
  reste.

Tests ajustés, intention conservée : `test_mining_conventions_turn`
(l’échec atomique SQLite après une prise provisoire s’appuie désormais sur
`capture-ordinaire/1`, hors blocage), `test_local_mining_workforce_turn`,
`test_missionnaire_conversion` (la base `mines-conventions/1` trouve la même
activité que M3), et les tests Robotron dont la base levait : la garde du
dépôt refuse toujours ces lots (`main_d_oeuvre_miniere_hors_tranche`), elle
est seulement devenue prudente.

## Limites

- **Refus sans ordre déplacé, sans D13 : levé par P4.** Sous P1 seul, le siège
  d’une mine dont la population limite l’extraction menait à un refus sans
  ordre au tour suivant. A0, mine d’A de capacité 1 au compteur 1, a
  10 industries, 5 habitants (plafond 5), 3 MP et 1 VI ; B y a 10 VC en
  guerre. Avant P1, le tour 4 est refusé
  (`blocage_industriel_minier_hors_tranche`). Sous P1, il se résout : activité
  0, 4 MP ; le tour 5, sans ordre, était refusé
  (`industrie_et_main_d_oeuvre_miniere_hors_tranche`). Depuis P4, il se résout
  aussi (activité 0, 5 MP).
- **Activité sans effet sur le budget, sans D13 propre (P4).** Dans les
  profils du blocage sans D13 propre, l’activité D13 de la mise au point
  compte dans le motif de score `industries_actives` du tour, mais ne limite pas le budget du
  tour suivant, que le rapport ne permet pas de prévoir : une mine dont tous
  les habitants ont extrait garde `min(industries, population, MP)` UP. Dans
  les profils dotés de D13, l’activité publiée limite ce budget. Rendre le
  budget conforme demanderait de publier l’activité, donc un nouveau format
  et de nouvelles versions de profil.
- **Hors blocage.** `capture-ordinaire/1` garde ses refus de main-d’œuvre
  minière (170 sur 1 000 galaxies) : il n’a ni blocage ni D08 (P5).
- **Garde Robotron prudente.** La garde du dépôt de `robotron-combat/1` et
  successeurs refuse encore les lots qui faisaient lever la base
  (`main_d_oeuvre_miniere_hors_tranche`), et l’instantané garde la réserve
  d’une mine robotisée industrielle (NBL-D76). Refus devenus excessifs, à
  relâcher dans un lot de parité.
- **Limite de NBL-D51 étendue.** Là où D13 s’applique (v6, v7,
  `rapport-chargements-mp/1` et les autres profils du blocage dotés de D13),
  une mine dont l’assiégeant passe en paix au poids 1 reste limitée par
  l’`active` publié au tour précédent, alors qu’un monde ordinaire retrouve
  tout son budget.
- Les galaxies tirées ne comptent que des Empereurs et, dans la variante, un
  Pirate, sans trésor, déclaration, cadeau, pillage, MEVA ni convertis. Les
  ordres propres au Pirate (pillage, déclarations) ne sont pas tirés. Le dépôt est contrôlé par
  `knowledge.validate` sur une vue reconstruite comme `project_report`.
  Les contrôles propres à `GameTurns.submit` (destinataires, Pirate, MEVA)
  ne s’appliquent pas aux ordres tirés.
- Les instantanés d’ouverture ne sont pas tous atteignables en partie. Les
  refus « automatiques » après un tour résolu, seuls certains d’être
  atteignables, sont rares.
- P1 libère des tours qui échouaient. Il fait donc apparaître plus souvent les
  refus suivants, surtout le blocage variable avec ordres (P2). L’aperçu
  ignore toujours la posture adverse : une mine assiégée peut faire refuser
  `budget_de_production_insuffisant`, comme un monde ordinaire (P7).
