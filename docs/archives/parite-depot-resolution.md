# Parité entre le dépôt et la résolution

Invariant du projet : un lot accepté au dépôt (`GameTurns.submit`, dont le
contrôle est `knowledge.validate`) ne doit jamais faire lever `InvalidTurn` ou
`UnsupportedScenario` à la résolution. Sinon, tout le tour gelé échoue, sans
résultat officiel. Ce document mesure les écarts profil par profil, classe
chaque code de refus et planifie les lots de correction. Les lots P1
([NBL-D55](../decisions/mondes.md#nbl-d55--blocage-dune-mine-et-relevé-repris-à-la-capture-dans-les-profils-ordinaires-acceptée-le-13-décembre-2026)),
P4 ([NBL-D89](../decisions/mondes.md#nbl-d89--main-dœuvre-dune-mine-selon-d13-dans-les-profils-du-blocage-acceptée-le-13-décembre-2026)),
P2 ([NBL-D103](../decisions/deroulement-du-tour.md#nbl-d103--relevé-du-blocage-repris-après-chaque-phase-budget-engagé-au-poids-1-acceptée-le-13-décembre-2026))
P3 ([NBL-D105](../decisions/captures.md#nbl-d105--règles-complètes-de-capture-là-où-la-base-refuse-acceptée-le-13-décembre-2026)),
P5 ([NBL-D106](../decisions/mondes.md#nbl-d106--d09-blocage-iv7-et-main-dœuvre-minière-dans-les-profils-anciens-là-où-la-base-refuse-acceptée-le-13-décembre-2026),
[NBL-D107](../decisions/captures.md#nbl-d107--enveloppe-sur-un-monde-protégé-hors-capture-acceptée-le-13-décembre-2026)),
P6 ([NBL-D156](../decisions/controle-des-ordres.md#nbl-d156--lot-p6--trajet-par-un-monde-protégé-ou-occupé-connu-refusé-au-dépôt-acceptée-le-14-décembre-2026)
à [NBL-D159](decisions-des-lots.md#nbl-d159--lot-p6--ordres-déjà-refusés-exclus-politique-de-version-et-mesure-acceptée-le-14-décembre-2026)),
P7 ([NBL-D160](../decisions/deroulement-du-tour.md#nbl-d160--lot-p7--budget-du-poids-1-insuffisant-ordres-exécutés-par-poids-puis-dans-lordre-de-saisie-acceptée-le-14-décembre-2026)
à [NBL-D162](decisions-des-lots.md#nbl-d162--lot-p7--le-point-de-reprise-recalcule-les-refus-du-budget-acceptée-le-14-décembre-2026))
et P8 ([NBL-D163](../decisions/combat.md#nbl-d163--lot-p8--règles-complètes-du-combat-des-profils-récents-là-où-le-profil-refusait-acceptée-le-14-décembre-2026)
à [NBL-D169](decisions-des-lots.md#nbl-d169--lot-p8--correction-sur-place-point-de-reprise-et-garde-du-dépôt-acceptée-le-14-décembre-2026))
sont réalisés. [NBL-D104](../decisions/README.md)
corrige au dépôt le coût des industries quand le rapport ne publie pas la classe
(voir [plus bas](#nbl-d104--coût-de-la-classe-au-dépôt)).

## Méthode

Le fuzz `tests/parite_fuzz.py` tire, pour chaque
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
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --avant    # comportement antérieur à P1 (et à P4, P2)
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --avant-p4 # après P1, avant P4 (et P2)
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --avant-p2 # après P4, avant P2 (et P3)
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --avant-p3 # après P2, avant P3 (et P5)
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --avant-p5 # après P3, avant P5
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --avant-p6 # après P5, dépôt d'avant P6 (et sans P7)
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --avant-p7 # après P6, résolution d'avant P7 (et P8)
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --avant-p8 # après P7, combat d'avant P8
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 600 --profils=capture-ordinaire/1,trajet-ordinaire/1 --sans-ordre=5
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --pirates  # variante à Pirate
```

Le fuzz différentiel compare deux moteurs lancés dans des processus séparés.
Chacun écrit ses traces (`--traces`), puis `--comparer` vérifie que chaque tour
résolu par la référence l’est à l’identique, et qu’un refus de la référence
autre qu’un code de P1 à P8 (`P1_CODES`, `P4_CODES`, `P2_CODES`, `P3_CODES`, `P5_CODES`, `P6_CODES`, `P7_CODES`, `P8_CODES`)
reste le même ; avec `--expliquer-p6`, un refus qui change doit s’expliquer par un lot nouvellement refusé au dépôt
qui levait seul (voir [P6](#p6--diagnostics-de-dépôt-réalisé)) ; avec `--seul-p7`, seul un refus de `P7_CODES`
peut changer (voir [P7](#p7--budget-du-poids-1-réalisé)) ; avec `--seul-p8`, seul un refus de `P8_CODES`
(voir [P8](#p8--limites-du-combat-réalisé)) :

```sh
git worktree add --detach /tmp/wt-main-ref origin/main
PYTHONPATH=/tmp/wt-main-ref/src:tests python3 tests/parite_fuzz.py 1000 --traces > main.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 1000 --traces > candidat.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py --comparer main.json candidat.json
git worktree remove /tmp/wt-main-ref
```

L’empreinte d’un tour résolu est celle du `repr` du résultat, sans le champ `robot_cargo` quand il vaut `None`
(lot R8, NBL-D136 : absent hors `robotron-cargaison/1`) ; les traces se comparent ainsi à celles d’un moteur
antérieur au lot R8.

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
| `blocage_industriel_variable_hors_tranche`, en cours de tour | ordres (arrivée, départ, tir, construction, sondage, transfert) | (c) | Budget engagé au poids 1, relevé repris pour l’activité après chaque phase (généraliser D50). Un diagnostic ne suffit pas : l’auteur de l’ordre ne connaît pas la posture adverse, et l’ordre peut venir d’un autre joueur. | **P2** |
| `emigration_et_blocage_hors_tranche` | ordres | (c) | Même règle que P2 : l’émigration change la population, pas le budget déjà engagé. | **P2** |
| `enveloppe_tierce_sur_monde_protege_hors_tranche`, `enveloppe_plusieurs_camps_hors_tranche`, `posture_enveloppe_capturee_hors_tranche`, `enveloppe_monde_sans_population_hors_tranche` | sans ordre surtout | (a) | NBL-D15 (`capture-enveloppes/1`) appliquée là où la base refuse, comme NBL-D52, pour ne pas toucher la projection des rencontres des tours résolus. | **P3** |
| `enveloppe_protection_neutre_hors_tranche` | sans ordre | (a) | `enveloppes-protections-neutres/1` | **P3** |
| `neutralisation_miniere_hors_tranche` | sans ordre | (a) | `neutralisation-mines/1` (NBL-D52 le fait pour M3) | **P3** |
| `industrie_et_main_d_oeuvre_miniere_hors_tranche`, `croissance_et_main_d_oeuvre_miniere_hors_tranche`, `emigration_et_mine_hors_tranche` | sans ordre surtout | (a) | NBL-D13 à la seule mise au point (`mine_workforce_settlement_supported`) : même résultat sur les tours déjà résolus ; le rapport ne publie pas `active` et le budget suivant n’en dépend pas, d’où aucun format changé (NBL-D89). Hors blocage (`capture-ordinaire/1`), reste à P5. | **P4** |
| `capture_ordinaire_de_mine_hors_tranche`, `compteur_capture_miniere_hors_tranche` | sans ordre et ordres | (a) | NBL-D09 (`mines-conventions/1`) pour `capture-ordinaire/1` et `pilote-ordinaire/3` ; réalisé dans tout profil doté de mines | **P5** |
| `blocage_production_hors_tranche` | sans ordre surtout | (a) | Blocage IV.7 de `blocage-industriel/1`. Ne concerne que `capture-ordinaire/1` et `fuite-directe/1`, que le lanceur n’ouvre pas. | **P5** |
| `capture_de_flotte_vide_sur_monde_protege` | sans ordre et ordres | (b) puis (a) | Refuser au dépôt un transfert qui vide sa flotte sur un monde protégé d’un autre joueur, puis D15 dans les profils de trajet. Réalisé : D15 seule (NBL-D107) et une condition non bloquante au dépôt ; le refus serait excessif. | **P5** |
| `surpopulation_a_l_arrivee`, `surpopulation_et_mine_hors_tranche` | ordres | (b) partiel, (c) | Réalisé (NBL-D158) : le dépôt refuse aussi le dépassement certain par les seuls ordres de l’auteur sur un monde observé, d’autrui compris. Restent les arrivées d’autres joueurs et les cibles non observées ; il faut une règle pour l’excédent d’arrivée. | **P6** |
| `quantite_chargement_mp_hors_tranche` | ordres | (b) | Réalisé (NBL-D157) : quantité bornée au dépôt par la place connue après ses propres transferts (CAR de la fiche) et, sans partage, par le stock du monde. | **P6** |
| `interaction_en_trajet_hors_tranche` | ordres | (b) partiel, (c) | Réalisé (NBL-D156) : le dépôt refuse un trajet qui traverse un monde protégé connu d’un autre joueur, ou, sans embuscade, occupé par un autre camp. Les trajets croisés d’autres joueurs demandent une règle. | **P6** |
| `budget_de_production_insuffisant` | ordres | (c) | L’aperçu ignore les postures adverses (M09d, D51) et les pertes de la surpopulation d’ouverture. Réalisé (NBL-D160) : un lot dans le budget publié s’exécute par poids puis dans l’ordre de saisie ; les ordres qui ne tiennent plus dans le budget du poids 1 sont refusés (`budget_du_poids_1_insuffisant`), pas le tour. | **P7** |
| `combat_flotte_detruite`, `fuite_flotte_detruite`, `fuite_combat`, `combat_flotte_vide`, `embuscade_flotte_detruite`, `fuite_combat_non_isole`, `combat_multilateral`, `tirs_concentres*`, `repartition_protections_mixtes`, `traversee_monde_vise` | ordres | (a) destruction, chaînes, D11, fuite directe, D12 ; (c) tir vide, fuite par trajet ou sous plusieurs tirs, traversée, embuscade, protections sous plusieurs tirs | Réalisé (NBL-D163 à NBL-D169) : règles de `combat-chaines/1`, `tirs-concentres/1`, `flottes-videes/1`, `fuite-directe/1` et `tirs-protections-mixtes/1` en repli dans les 97 profils du tir, là où le profil levait ; tir vide sans effet (`flotte_vide`, `cible_vide`). Aucun refus au dépôt : une garde au pire cas refuserait 85 % de lots qui se résolvent. | **P8** |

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
3. **P2 — NBL-D103, réalisé.** Le budget reste engagé au poids 1. Le relevé est
   repris pour l’activité de la mise au point chaque fois que l’orbite, le
   propriétaire, la défense ou la population d’un site change, dans tous les
   profils du blocage, sur place. Avant P2, c’était le premier refus des profils
   lançables : 18 % des tours avec ordres de `rapport-chargements-mp/1` et 19 % de
   ceux de v7. Ce lot couvre aussi `emigration_et_blocage`, et relâche la garde du
   dépôt du Robotron.
4. **P3 — NBL-D105, réalisé.** D15, protections neutres et neutralisation
   d’une mine disputée, appliquées dans les profils v6 et v7 et leurs
   prédécesseurs (tous les profils de la capture ordinaire, Missionnaire M3–M4
   et Robotron compris), là seulement où la base refuse. Avant P3, c’étaient
   tous les refus sans ordre de v6 (195 sur 1 000 galaxies) et de v7 (72).
5. **P5 — NBL-D106 et NBL-D107, réalisé.** D09 et blocage IV.7 dans `capture-ordinaire/1`
   et `pilote-ordinaire/3`, main-d’œuvre minière de `capture-ordinaire/1`
   (hors blocage, donc hors P4), et diagnostic de dépôt sur une enveloppe vidée
   sur un monde protégé. Étendu, par la même preuve, aux profils anciens qui
   portaient les mêmes refus (voir [P5](#p5--nbl-d106-réalisé)).
6. **P6 — NBL-D156 à NBL-D159, réalisé.** Diagnostics de dépôt (b) : chargement de
   MP, trajets par un monde protégé connu et surpopulation certaine, refusés au
   dépôt dans tous les profils, sur place (voir [P6](#p6--diagnostics-de-dépôt-réalisé)).
7. **P7 — NBL-D160 à NBL-D162, réalisé.** Budget du poids 1 plus bas que le budget
   publié (posture adverse cachée, surpopulation d’ouverture) : exécution partielle par
   poids puis dans l’ordre de saisie, dans tous les profils concernés, sur place (voir
   [P7](#p7--budget-du-poids-1-réalisé)).
8. **P8 — NBL-D163 à NBL-D169, réalisé.** Limites du combat au poids 14 : destruction, fuite,
   chaînes et tirs concentrés, protections mixtes en repli des profils récents (a) ; tir d’une
   flotte vide ou sur une enveloppe, fuite par trajet ou sous plusieurs tirs, traversée d’un monde
   visé, flotte vidée par une embuscade et tirs concentrés sur les protections (c). Le tir sur une
   enveloppe publiée vide, y compris gardée par le propriétaire d’un monde protégé (NBL-D107), est
   sans effet sur elle mais reste une agression (il déclenche les tirs conditionnels du propriétaire
   visé), avec une condition de dépôt (`cible_vide_au_rapport`) ; un refus serait excessif,
   l’enveloppe pouvant recevoir des VC aux poids 3 ou 11 (voir [P8](#p8--limites-du-combat-réalisé)).
9. **G — NBL-D191 à NBL-D197, réalisé.** Gardes du dépôt du Robotron et du Jihad relâchées là où la base résout
   depuis P1 à P8 : combat, tirs concentrés sur les protections, budget sous blocage (resserré), flotte vidée,
   capture d’un monde industriel, main-d’œuvre d’une mine humaine (voir [G](#g--gardes-relâchées)).

## P1 — NBL-D55 réalisé

Changements du moteur (`src/nebula/coloniser.py`, `src/nebula/_blockade_turn.py`) :

- `mine_blockade_supported` et `blockade_retake_supported` valent
  `blockade_supported` : le périmètre est exactement celui de ce prédicat,
  c’est-à-dire `blocage-industriel/1` et tout profil qui en reprend le blocage
  industriel. `missionnaire-conversion/1`, qui avait déjà ces deux règles, ne
  change pas. Aucun profil n’est créé ni renommé (voir la politique de version
  de [NBL-D55](../decisions/mondes.md#nbl-d55--blocage-dune-mine-et-relevé-repris-à-la-capture-dans-les-profils-ordinaires-acceptée-le-13-décembre-2026),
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

Preuves ([tests](../../tests/partie/test_parite_depot_resolution.py)) :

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

Preuves ([tests](../../tests/partie/test_parite_depot_resolution.py)) :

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

## P2 — NBL-D103 réalisé

Changements du moteur (`src/nebula/_blockade_turn.py`, `src/nebula/coloniser.py`) :

- `blockade_follow_supported` vaut `blockade_supported` : 68 des 94 profils
  nommés, les mêmes que P1. La matrice des `*_supported` et d’`action_supported`
  de tous les profils est inchangée, ce prédicat mis à part.
- `BlockadeWindow.follow` reprend le relevé à la fin de chaque phase (`frame`),
  au lieu de `require_stable`, qui levait `blocage_industriel_variable_hors_tranche`.
  Un site dont l’orbite, le propriétaire, la défense, les industries, le plafond ou
  la population changent est relevé de nouveau ; un site qui n’est plus exposé
  sort du relevé ; un monde qui le devient y entre. Avant la mise au point,
  `BlockadeWindow.check` soumet le relevé de fin de tour au même contrôle d’orbite
  qu’au poids 1 (une flotte neutre armée lève `flotte_neutre_hors_tranche_de_blocage`,
  au lieu de faire échouer le calcul). `budgets`, le relevé du poids 1, ne change
  pas : il fixe toujours les dépenses du tour. La reprise aux étapes de capture et de
  piratage (D50, D55) est gardée, désormais redondante.
- `emigration_et_blocage_hors_tranche` n’est plus levé dans ces profils.
- `require_stable` et ce refus restent pour la seule mesure : `before_p2`
  (`--avant-p2`) de `tests/parite_fuzz.py` les rétablit ;
  `before_p4` et `before_p1` retirent aussi P2. `compare_traces` admet qu’un refus
  de `P2_CODES` de la référence change.

Pourquoi un tour déjà résolu ne change pas : quand le relevé ne change pas,
`follow` ne fait rien ; dès qu’il changeait, `require_stable` faisait refuser le
tour. Le budget, l’événement `blocage_industriel` du poids 1, l’aperçu et les
rapports ne changent pas ; aucun format publié ne change.

### Mesures, 1 000 galaxies par profil mesuré

Mêmes graines que P1 et P4. Une cellule `a → b` donne la référence
(`origin/main`, `3995ad5`) puis le candidat. « Levés » compte, parmi les refus P2
de la référence, tous dus à un lot accepté au dépôt, ceux dont le tour se résout
désormais ; les autres s’arrêtent sur un refus suivant.

| Profil | Refus P2 sur lots acceptés → levés | Sans ordre (ouv.+auto.) | Ordres | Tours résolus |
|---|---|---|---|---|
| `trajet-ordinaire/1` | 0 → 0 | 162+0 → 162+0 | 332 (22 %) → 332 (22 %) | 2342 → 2342 |
| `fin-pilote-sans-tresors/1` | 0 → 0 | 160+0 → 160+0 | 354 (24 %) → 354 (24 %) | 2282 → 2282 |
| `capture-ordinaire/1` | 0 → 0 | 600+12 → 600+12 | 183 (27 %) → 183 (27 %) | 968 → 968 |
| `pilote-ordinaire/3` | 247 → 172 | 286+0 → 286+0 | 428 (39 %) → 301 (24 %) | 1348 → 1882 |
| `mines-conventions/1` | 297 → 233 | 179+0 → 179+0 | 489 (38 %) → 309 (21 %) | 1564 → 2288 |
| `pilote-ordinaire/4` | 303 → 249 | 162+0 → 162+0 | 496 (38 %) → 299 (20 %) | 1638 → 2406 |
| `pilote-ordinaire/5` | 306 → 246 | 171+0 → 171+0 | 464 (35 %) → 273 (18 %) | 1696 → 2456 |
| `mines-population-locale/1` | 284 → 236 | 165+0 → 165+0 | 477 (36 %) → 280 (19 %) | 1678 → 2448 |
| `pilote-ordinaire/6` | 282 → 229 | 195+0 → 195+0 | 458 (36 %) → 273 (19 %) | 1622 → 2356 |
| `pilote-ordinaire/7` | 338 → 290 | 72+0 → 72+0 | 533 (36 %) → 292 (17 %) | 1876 → 2806 |
| `neutralisation-mines/1` | 350 → 296 | 36+0 → 36+0 | 562 (37 %) → 315 (18 %) | 1890 → 2848 |
| `rapport-chargements-mp/1` | 359 → 307 | 0+0 → 0+0 | 549 (34 %) → 285 (16 %) | 2092 → 3070 |

Les refus sans ordre ne changent nulle part : P2 ne lève que des refus dus aux
ordres. Dans les profils du blocage, le taux de refus des tours avec ordres
passe de 34 à 39 % à 16 à 24 % ; dans `rapport-chargements-mp/1`, de 34 à 16 %,
et dans v7 de 36 à 17 %. Aucun refus `blocage_industriel_variable_hors_tranche`
ni `emigration_et_blocage_hors_tranche` ne reste, et aucun code de refus nouveau
n’apparaît. Les galaxies libérées atteignent surtout `budget_de_production_insuffisant`
(P7 ; 323 refus de plus sur les 12 profils), `interaction_en_trajet` (P6 ; 198
de plus) et `surpopulation_et_mine` (P6 ; 95 de plus). Les trois profils sans
blocage sont identiques.

Variante à Pirate, 1 000 galaxies par profil :

| Profil | Refus P2 sur lots acceptés → levés | Sans ordre (ouv.+auto.) | Ordres | Tours résolus |
|---|---|---|---|---|
| `piratage-automatique/1` | 404 → 306 | 77+0 → 77+0 | 637 (48 %) → 404 (26 %) | 1366 → 2332 |
| `neutralisation-mines/1` | 426 → 352 | 59+0 → 59+0 | 650 (48 %) → 363 (22 %) | 1402 → 2550 |
| `rapport-chargements-mp/1` | 433 → 362 | 0+0 → 0+0 | 686 (48 %) → 405 (23 %) | 1484 → 2668 |
| `tresors-statiques/3` | 425 → 341 | 0+0 → 0+0 | 698 (49 %) → 420 (25 %) | 1466 → 2586 |

Autres profils du blocage, 600 galaxies chacun (les profils Robotron et
`missionnaire-conversion/1` avec un ensemble de robots, de bombes ou de convertis
vide, Empereurs seuls) :

| Profil | Refus P2 sur lots acceptés → levés | Sans ordre (ouv.+auto.) | Ordres | Tours résolus |
|---|---|---|---|---|
| `blocage-industriel/1` | 141 → 94 | 166+0 → 166+0 | 254 (38 %) → 187 (25 %) | 844 → 1124 |
| `tirs-concentres/1` | 152 → 114 | 157+0 → 157+0 | 275 (41 %) → 189 (25 %) | 808 → 1140 |
| `tirs-protections/1` | 130 → 93 | 169+0 → 169+0 | 260 (39 %) → 190 (25 %) | 826 → 1112 |
| `tirs-protections-mixtes/1` | 175 → 142 | 123+0 → 123+0 | 293 (40 %) → 174 (20 %) | 896 → 1358 |
| `sondage-cargaison/2` | 140 → 107 | 181+0 → 181+0 | 252 (38 %) → 173 (23 %) | 818 → 1144 |
| `flottes-videes/1` | 172 → 137 | 126+0 → 126+0 | 273 (37 %) → 172 (20 %) | 938 → 1360 |
| `embuscade-orbite/1` | 201 → 157 | 114+0 → 114+0 | 309 (42 %) → 179 (21 %) | 858 → 1354 |
| `annulation-embuscade/1` | 184 → 156 | 114+0 → 114+0 | 309 (42 %) → 190 (22 %) | 852 → 1338 |
| `nommage-mondes/1` | 170 → 132 | 117+0 → 117+0 | 279 (37 %) → 176 (20 %) | 944 → 1366 |
| `robotron-combat/1` | 179 → 136 | 94+0 → 94+0 | 305 (39 %) → 207 (23 %) | 958 → 1380 |
| `pillage-du-pirate/1` | 221 → 179 | 27+0 → 27+0 | 328 (36 %) → 177 (17 %) | 1164 → 1718 |
| `tresors-piratage/1` | 221 → 193 | 0+0 → 0+0 | 350 (37 %) → 183 (17 %) | 1172 → 1806 |
| `robotron-robots/1` | 175 → 137 | 108+0 → 108+0 | 290 (38 %) → 182 (21 %) | 966 → 1390 |
| `robotron-construction/1` | 154 → 121 | 95+0 → 95+0 | 261 (32 %) → 159 (17 %) | 1104 → 1504 |
| `robotron-attaque/1` | 158 → 132 | 119+0 → 119+0 | 271 (35 %) → 167 (19 %) | 988 → 1402 |
| `robotron-emigration/1` | 179 → 146 | 100+0 → 100+0 | 293 (38 %) → 194 (22 %) | 944 → 1378 |
| `robotron-bombe/1` | 172 → 124 | 112+0 → 112+0 | 288 (38 %) → 190 (22 %) | 930 → 1318 |
| `missionnaire-conversion/1` | 163 → 136 | 111+0 → 111+0 | 297 (40 %) → 187 (22 %) | 896 → 1326 |

### Fuzz différentiel contre `origin/main`

Moteur `origin/main` (`3995ad5`) et moteur candidat lancés dans des processus
séparés, avec les mêmes graines :

| Variante | Galaxies | Tours résolus, référence → candidat | Refus P2 de la référence, dont l’issue change, dont résolus | Tour résolu ou autre refus changé |
|---|---|---|---|---|
| Empereurs, 12 profils mesurés | 12 000 | 20 996 → 28 152 | 2 766, 2 766, 2 258 | 0 |
| Pirate, 4 profils | 4 000 | 5 718 → 10 136 | 1 688, 1 688, 1 361 | 0 |
| Empereurs, 18 autres profils | 10 800 | 16 906 → 24 518 | 3 087, 3 087, 2 436 | 0 |

Les 170 refus P4 de `capture-ordinaire/1` (hors blocage) ne changent pas. Les
traces du candidat sous `--avant-p2` sont identiques octet pour octet à celles
d’`origin/main` (Empereurs, 12 et 18 profils). Rejeu et reprise entre versions :
17 065 résolutions d’`origin/main` (150 galaxies par profil, les 30 profils
d’Empereurs et les 4 profils à Pirate), dont l’instantané, les ordres gelés et le
résultat sont encodés par le codec des points de reprise, sont décodées et
recalculées par le candidat : même résultat, même résultat encodé.

### Garde du dépôt du Robotron

`src/nebula/_combat_guard.py` ne refuse plus `blocage_industriel_variable_hors_tranche`
(ordre qui change le relevé d’un monde exposé, attaque de robots, largage et
construction de la bombe), `emigration_et_blocage_hors_tranche` ni
`blocage_industriel_minier_hors_tranche` (mise en guerre sur une mine, sans objet
depuis P1). Le diagnostic `emigration_et_blocage_hors_tranche` de
`src/nebula/_draft_html.py` est retiré. Restent le budget du poids 1 sous blocage
(`budget_sous_blocage_hors_tranche`) et le contrôle de capture.

Le fuzz sans biais de `test_robotron_combat` a montré qu’un refus du blocage
couvrait une limite de la garde : « VI M_m C x I » sur une mine assiégée consomme
des VI au poids 7 (coût de la classe) ; si le monde perd toutes ses protections,
la capture le neutralise (`neutralisation_miniere_hors_tranche`). Le contrôle de
capture compte désormais ces VI perdus. Le même décompte retire aussi de faux refus
`capture_en_orbite_hors_tranche` : `main` comptait encore les VI construits puis
convertis (6 lots sur 47 156 et 20 sur 65 289 dans les générateurs de la revue,
vérifiés seuls puis suivis de 3 tours sans ordre).

Invariant de NBL-D70 (un lot accepté, résolu seul puis suivi de tours sans
ordre, ne lève pas hors information cachée), mesuré par les générateurs de la
garde :

| Générateur | Référence (`origin/main`) | Candidat |
|---|---|---|
| `run_fuzz` de `test_robotron_combat`, graines 1 à 6, 200 parties chacune | 3 726 lots acceptés (9 172 ordres) ; 0 levée seule ; 72 par un monde non observé, dont 30 `blocage_industriel_variable` et 24 `emigration_et_blocage` ; refus de la garde : 631 blocage variable, 140 émigration, 18 blocage minier | 5 116 lots acceptés (13 686 ordres) ; 0 levée seule ; 26 par un monde non observé ; aucun refus de ces trois codes |
| Même générateur, graines 1 à 12 | — | 10 158 lots acceptés (27 107 ordres) ; 0 levée seule ; 55 par un monde non observé (trajets, surpopulation, 2 neutralisations de mine) |
| Mi-partie (`tests/robotron_mi_partie.py <graine> 250 -1 5 <variante>`), six variantes (R2 à R7), graines 11 à 13 | 4 500 parties, 80 385 lots acceptés (452 744 ordres) ; 0 levée seule ; 1 243 par un monde non observé | 4 500 parties, 80 465 lots acceptés (455 967 ordres) ; 0 levée seule ; 1 255 par un monde non observé |
| Mi-partie, graines 11 à 16 | — | 9 000 parties, 161 062 lots acceptés (911 362 ordres) ; 0 levée seule |

La mi-partie, dont les tours d’amorce passent par le dépôt et la résolution réels,
diverge entre les deux moteurs : ses chiffres ne se comparent qu’en ordre de
grandeur. Avant la correction des VI convertis, le générateur sans biais
trouvait 3 levées seules (`neutralisation_miniere_hors_tranche`, graines 2 et 3).

### Preuves

[Tests](../../tests/partie/test_parite_depot_resolution.py), `VariableBlockadeTests` : oracle
R02 p. 22 de `blocage-industriel/1` (A0, 30 industries, 100 habitants, 25 MP,
3 VI, 1 VP ; 2 VC d’A en paix, 10 VC de B en guerre ; 24 UP), chaque cas refusé
sous `before_p2` et résolu depuis :

- départ de B (poids 14) : 25 UP toujours refusées, 25 industries actives ;
  1 seule après 24 UP de recherche ;
- arrivée de B en guerre (poids 14) : 25 UP engageables, 24 industries actives,
  0 après 25 UP ; aucun événement `blocage_industriel` ;
- sondage (poids 2) : 23 ; construction d’1 VI (poids 3) : 24 ; plafond relevé
  (poids 4) : 23 ; transfert VP vers VI (poids 11) : 25 ; tir de B sur FA, 9 VC
  (poids 14) : FA garde 4 VC, 25 ;
- émigration d’1 habitant (poids 5) : 100 habitants après croissance, 24 MP,
  23 industries actives ;
- capture après une arrivée : B prend A0 sans protection, 25 industries actives ;
- mine D13 de v7 : 26 MP, 25 industries actives publiées ; au tour suivant,
  25 UP passent, 26 sont refusées (limite de NBL-D51) ;
- relevé inchangé : même résultat avant et après P2 ;
- fuzz de quatre tours sur 150 galaxies de `pilote-ordinaire/3`, v7 et
  `rapport-chargements-mp/1`, joué avant puis après P2 : aucun tour résolu ne
  change, tous les refus P2 changent d’issue, aucun ne reste.

Tests ajustés, intention conservée : `test_blockade_turn` (les ordres hors
tranche se résolvent avec l’activité attendue), `test_fleet_destruction_turn`
(le tour va jusqu’au refus d’enveloppe de P3), `test_protection_fire_turn` (le tir
laisse 3 VI : 0 industrie active), `test_protection_probes_turn`,
`test_black_hole_traversal` et `test_treasure_black_hole_turn` (la sonde en guerre
prend la mine, un seul tirage par clé), et les tests de garde du Robotron, qui
vérifient le refus sous `before_p2` puis la résolution et le dépôt accepté.

## NBL-D104 — Coût de la classe au dépôt

Défaut trouvé par la revue de P2, présent sur `main` (f377ba2) : le rapport du tour zéro
ne joint pas la classe (`own_role`) aux détails du monde de départ, ni aucun rapport
celle du Pirate ou de l’Explorateur (hors de `INDUSTRY_COST_ROLES`). Le contrôle du
dépôt prenait alors le coût le plus bas des classes (4 VI, 4 UP de l’Empereur) pour
« VI M_m C x I » et « M_m C x I ». Un Robotron, un Antiquaire, un Marchand ou un Pirate
(6 VI, 5 UP) et un Missionnaire (5 VI, 5 UP) voyaient accepter un lot que la résolution
refusait (`vi_de_conversion_insuffisants`, `budget_de_production_insuffisant`), en
violation de NBL-D70 dans les profils du Robotron et de l’invariant de ce document
ailleurs.

Correctif : `GameTurns.submit` passe à `validate` la classe du joueur, lue dans sa fiche
(`own_role`). Le coût exact de la classe s’applique quand le rapport ne la publie pas ;
les codes sont ceux du contrôle existant. Résolution, aperçu, formats publiés et
`*_supported` sont inchangés.

### Mesures

Tour 1 seul, toutes les classes admises de chacun des 75 profils où une industrie se
construit ou se transforme, 300 galaxies par profil et par classe (galaxies de
`parite_fuzz.random_state` au tour 1, rapport du joueur A sans classe, ordres
d’industrie, de VI et de transfert de VI, lot filtré par le dépôt puis résolu seul ;
script de mesure hors du dépôt) :

| Classe | Avant : lots levés par le coût | Après : lots levés par le coût | Lots nouvellement refusés, résolus sans lever |
|---|---|---|---|
| Empereur | 0 sur 539 | 0 sur 539 | — |
| Antiquaire | 220 sur 554 (156 budget, 64 VI) | 0 sur 339 | 0 sur 220 |
| Marchand | 143 sur 338 (109 budget, 34 VI) | 0 sur 199 | 0 sur 143 |
| Missionnaire | 21 sur 37 | 0 sur 16 | 0 sur 21 |
| Pirate (tout tour) | 28 VI sur 261 (et 100 budget, en partie dus au coût) | 0 VI ; 34 budget sur 169, voir ci-dessous | 0 sur 97 |
| Robotron (5 profils) | 6 sur 11 | 0 sur 5 | 0 sur 6 |

La revue, avec un générateur plus large (VI vers une flotte après une conversion), a
trouvé 12 lots sur 271 (graine 2) et 23 sur 424 (graine 3) nouvellement refusés par
`vi_connus_insuffisants` qui ne lèvent pas : la résolution y refuse seulement l’ordre
(`vi_insuffisants`), que le dépôt refuse déjà dès le tour 2 quand la classe est publiée.

Les levées restantes (`budget_de_production_insuffisant` surtout) touchent l’Empereur
comme les autres classes (69 lots sur 539 ; dans les profils du Pirate, 41 sur 276
pour l’Empereur, 34 sur 169 pour le Pirate, 32 sur 181 pour l’Antiquaire) : posture
adverse cachée au poids 1 (P7), sans lien avec le coût, que le dépôt contrôle
désormais exactement. Les profils de l’Explorateur ne raccordent pas
d’industrie.

Mi-partie du Robotron sans amorce, tours 1 à 4 tirés du seul rapport publié
(`tests/robotron_mi_partie.py <graine> 200 0 4 <variante>`, graines 11 et 12, six
variantes de R2 à R7, 2 400 parties) :

| | `main` | Candidat |
|---|---|---|
| Lots acceptés | 35 215 | 35 190 (278 593 ordres) |
| Levées seules | 137 (127 `vi_de_conversion_insuffisants`, 10 `budget_de_production_insuffisant`) | 0 |
| Levées par un monde non observé | 644 | 644 |

Mesure habituelle de NBL-D70 (`13 150 -1 5`, variantes R2 et R7) : 0 levée seule,
5 200 lots acceptés. La résolution n’étant pas modifiée, aucun tour résolu ne change ;
les points de reprise conservent les ordres acceptés sans nouveau contrôle.

### Preuves

[Tests](../../tests/regles/test_robotron_combat.py), `TurnZeroIndustryCostTests`, sur un vrai
départ de `robotron-combat/1` (rapports du tour zéro) : « M_m C 2 VI » et « VI M_m C 1 I »
d’un Robotron à 2 VI refusés au dépôt (`vi_de_conversion_insuffisants`), le même lot
gelé levant à la résolution ; le même lot à 4 VI accepté et résolu (0 VI, 11 industries) ;
un Empereur à 2 VI accepté et résolu ; un Antiquaire à 2 VI refusé ; « M_m C 2 I » sur
8 UP refusé au Robotron (`budget_connu_insuffisant`), accepté et résolu pour l’Empereur ;
« M_m T x VI F_f » après conversion compté sur 6 VI. `MidGameFuzzTests` joue le tour 1 de
100 parties (5 levées seules sur 400 lots avant NBL-D104). [`test_industry_turn`](../../tests/regles/test_industry_turn.py)
vérifie `validate` pour les sept classes, rapport sans classe ou classe Pirate publiée.

## P3 — NBL-D105 réalisé

Changements du moteur (`src/nebula/_capture_turn.py`, `src/nebula/coloniser.py`) :

- `capture_fallback_supported` vaut `capture_supported` : 70 des 94 profils nommés. La
  matrice des `*_supported` et d’`action_supported` des 94 profils est inchangée, ce
  prédicat mis à part. L’effet ne touche que les 45 profils qui ne portent pas déjà les
  trois règles (voir [NBL-D105](../decisions/captures.md#nbl-d105--règles-complètes-de-capture-là-où-la-base-refuse-acceptée-le-13-décembre-2026)) ;
  `enveloppes-protections-neutres/1`, ses 21 successeurs et `missionnaire-deconversion/1`
  à `missionnaire-jihad/1` ont des traces identiques.
- `classify_with_fallback` classe d’abord un monde avec les règles du profil ; si la base
  refuse une enveloppe (`enveloppe_*_hors_tranche`), le monde, et lui seul, est classé
  avec D15 et les protections du neutre. `plan_ordinary_capture(fallback=True)` ne refuse
  plus la posture d’une enveloppe prise (`posture_enveloppe_capturee_hors_tranche`) ni la
  neutralisation d’une mine disputée (`neutralisation_miniere_hors_tranche`) : la mine est
  neutralisée comme dans `neutralisation-mines/1` (`_remove_mine_possession`).
- `empty_fleet_capture_supported` et la projection des rencontres ne changent pas.
- `tests/parite_fuzz.py` : `before_p3` (`--avant-p3`) rétablit le moteur antérieur à P3 ;
  `before_p2`, `before_p4` et `before_p1` retirent aussi P3. `compare_traces` admet qu’un
  refus de `P3_CODES` de la référence change.

Pourquoi un tour déjà résolu ne change pas : le classement de la capture (propriétaire du
monde, attributaire des enveloppes) ne dépend pas des drapeaux des règles complètes, qui ne
font que refuser ; l’application (posture en guerre d’une enveloppe prise, mine neutralisée)
est celle que la base appliquait déjà quand elle ne refusait pas. Un monde classé par la base
garde donc son issue. Aucun format publié ne change.

### Mesures, 1 000 galaxies par profil mesuré

Mêmes graines que P1, P4 et P2. Une cellule `a → b` donne la référence (`origin/main`,
`7e5a815`) puis le candidat. « Levés » compte, parmi les refus P3 de la référence, ceux dont le
tour se résout désormais : pour un refus sans ordre, le tour sans ordre ; pour un refus dû aux
ordres, le tour avec le lot accepté au dépôt.

| Profil | Refus P3 sans ordre → levés | Refus P3 sur lots acceptés → levés | Sans ordre (ouv.+auto.) | Ordres | Tours résolus |
|---|---|---|---|---|---|
| `trajet-ordinaire/1` | 0 → 0 | 0 → 0 | 162+0 → 162+0 | 332 (22 %) → 332 (22 %) | 2342 → 2342 |
| `fin-pilote-sans-tresors/1` | 0 → 0 | 0 → 0 | 160+0 → 160+0 | 354 (24 %) → 354 (24 %) | 2282 → 2282 |
| `capture-ordinaire/1` | 96 → 59 | 9 → 9 | 600+12 → 541+13 | 183 (27 %) → 217 (28 %) | 968 → 1103 |
| `pilote-ordinaire/3` | 134 → 116 | 19 → 19 | 286+0 → 170+0 | 301 (24 %) → 350 (24 %) | 1882 → 2190 |
| `mines-conventions/1` | 179 → 179 | 42 → 42 | 179+0 → 0+0 | 309 (21 %) → 364 (20 %) | 2288 → 2828 |
| `pilote-ordinaire/4` | 162 → 162 | 42 → 42 | 162+0 → 0+0 | 299 (20 %) → 337 (19 %) | 2406 → 2934 |
| `pilote-ordinaire/5` | 171 → 171 | 70 → 70 | 171+0 → 0+0 | 273 (18 %) → 289 (16 %) | 2456 → 3094 |
| `mines-population-locale/1` | 165 → 165 | 70 → 70 | 165+0 → 0+0 | 280 (19 %) → 280 (15 %) | 2448 → 3108 |
| `pilote-ordinaire/6` | 195 → 195 | 67 → 67 | 195+0 → 0+0 | 273 (19 %) → 293 (16 %) | 2356 → 3062 |
| `pilote-ordinaire/7` | 72 → 72 | 30 → 30 | 72+0 → 0+0 | 292 (17 %) → 292 (16 %) | 2806 → 3076 |
| `neutralisation-mines/1` | 36 → 36 | 9 → 9 | 36+0 → 0+0 | 315 (18 %) → 318 (18 %) | 2848 → 2984 |
| `rapport-chargements-mp/1` | 0 → 0 | 0 → 0 | 0+0 → 0+0 | 285 (16 %) → 285 (16 %) | 3070 → 3070 |

- Sans ordre : dans les huit profils mesurés dotés de D09 (`mines-conventions/1` à
  `rapport-chargements-mp/1`), aucun tour sans ordre n’échoue plus (980 refus → 0) ; v6 passe
  de 195 à 0 et v7 de 72 à 0. Sur les 12 profils, les refus sans ordre passent de 2 200 à 1 046 ;
  ceux qui restent relèvent de P5 : `capture_de_flotte_vide_sur_monde_protege` (trajets, v1),
  `blocage_production_hors_tranche`, main-d’œuvre minière hors blocage (`capture-ordinaire/1`) et
  `capture_ordinaire_de_mine_hors_tranche` (`capture-ordinaire/1`, `pilote-ordinaire/3`), que les
  galaxies libérées atteignent plus souvent. Aucun refus « automatique » nouveau n’apparaît hors
  de `capture-ordinaire/1` (12 → 13, main-d’œuvre minière hors blocage, P5).
- Avec ordres : les 358 refus P3 dus à des lots acceptés sont tous levés ; le taux de refus des
  tours avec ordres reste de 15 à 28 % (16 % dans v6 et v7). Les galaxies libérées atteignent les
  refus existants, surtout `interaction_en_trajet` (P6, +164 sur les 12 profils),
  `quantite_chargement_mp` (P6, +120), `budget_de_production_insuffisant` (P7, +103) et
  `combat_flotte_vide_hors_tranche` (levé par P8 ; +72 : un tir sur une enveloppe qui reste en orbite).
  Aucun code de refus nouveau n’apparaît.
- Les deux profils sans capture (trajet, v1) et `rapport-chargements-mp/1` sont identiques.

Variante à Pirate, 1 000 galaxies par profil :

| Profil | Refus P3 sans ordre → levés | Refus P3 sur lots acceptés → levés | Sans ordre (ouv.+auto.) | Ordres | Tours résolus |
|---|---|---|---|---|---|
| `piratage-automatique/1` | 77 → 77 | 50 → 50 | 77+0 → 0+0 | 404 (26 %) → 387 (22 %) | 2332 → 2692 |
| `neutralisation-mines/1` | 59 → 59 | 14 → 14 | 59+0 → 0+0 | 363 (22 %) → 375 (21 %) | 2550 → 2750 |
| `rapport-chargements-mp/1` | 0 → 0 | 0 → 0 | 0+0 → 0+0 | 405 (23 %) → 405 (23 %) | 2668 → 2668 |
| `tresors-statiques/3` | 0 → 0 | 0 → 0 | 0+0 → 0+0 | 420 (25 %) → 420 (25 %) | 2586 → 2586 |

Autres profils de la capture, 600 galaxies chacun (Missionnaire et Robotron avec un ensemble de
convertis, de robots ou de bombes vide, Empereurs seuls), profils qui changent :

| Profil | Refus P3 sans ordre → levés | Refus P3 sur lots acceptés → levés | Sans ordre (ouv.+auto.) | Ordres | Tours résolus |
|---|---|---|---|---|---|
| `annulation-embuscade/1` | 114 → 114 | 45 → 45 | 114+0 → 0+0 | 190 (22 %) → 201 (18 %) | 1338 → 1772 |
| `blocage-industriel/1` | 79 → 74 | 9 → 9 | 166+0 → 92+0 | 187 (25 %) → 222 (25 %) | 1124 → 1304 |
| `cadeaux-flottes/1` | 48 → 48 | 19 → 19 | 48+0 → 0+0 | 168 (17 %) → 166 (15 %) | 1682 → 1868 |
| `cadeaux-mondes/1` | 34 → 34 | 27 → 27 | 34+0 → 0+0 | 195 (19 %) → 177 (16 %) | 1658 → 1842 |
| `capture-enveloppes/1` | 29 → 29 | 20 → 20 | 29+0 → 0+0 | 186 (18 %) → 173 (16 %) | 1682 → 1838 |
| `cargaison-changement-proprietaire/1` | 38 → 38 | 12 → 12 | 38+0 → 0+0 | 162 (16 %) → 167 (15 %) | 1742 → 1872 |
| `declarations-pilleurs/1` | 39 → 39 | 14 → 14 | 39+0 → 0+0 | 181 (18 %) → 187 (17 %) | 1664 → 1806 |
| `embuscade-orbite/1` | 114 → 114 | 43 → 43 | 114+0 → 0+0 | 179 (21 %) → 186 (17 %) | 1354 → 1790 |
| `emigration-trou-noir/1` | 91 → 91 | 39 → 39 | 91+0 → 0+0 | 180 (20 %) → 190 (18 %) | 1464 → 1780 |
| `flottes-videes/1` | 126 → 126 | 32 → 32 | 126+0 → 0+0 | 172 (20 %) → 196 (18 %) | 1360 → 1794 |
| `fuite-directe/1` | 60 → 39 | 9 → 6 | 368+7 → 329+9 | 114 (30 %) → 122 (27 %) | 524 → 652 |
| `marchand-livraisons/1` | 123 → 123 | 33 → 33 | 123+0 → 0+0 | 152 (18 %) → 169 (15 %) | 1428 → 1854 |
| `marchand-transformation-vt-flottes/1` | 49 → 49 | 15 → 15 | 49+0 → 0+0 | 156 (15 %) → 155 (14 %) | 1712 → 1912 |
| `marchand-transformation-vt-mondes/1` | 30 → 30 | 11 → 11 | 30+0 → 0+0 | 178 (17 %) → 178 (16 %) | 1712 → 1830 |
| `marchand-transformation-vt/1` | 98 → 98 | 40 → 40 | 98+0 → 0+0 | 154 (17 %) → 167 (15 %) | 1486 → 1852 |
| `missionnaire-conversion/1` | 111 → 111 | 22 → 22 | 111+0 → 0+0 | 187 (22 %) → 217 (21 %) | 1326 → 1678 |
| `missionnaire-emigration/1` | 104 → 104 | 28 → 28 | 104+0 → 0+0 | 190 (22 %) → 211 (20 %) | 1382 → 1728 |
| `nommage-mondes/1` | 117 → 117 | 41 → 41 | 117+0 → 0+0 | 176 (20 %) → 191 (18 %) | 1366 → 1796 |
| `noms-connus/1` | 40 → 40 | 18 → 18 | 40+0 → 0+0 | 174 (17 %) → 170 (15 %) | 1684 → 1860 |
| `noms-geles/1` | 34 → 34 | 18 → 18 | 34+0 → 0+0 | 184 (18 %) → 181 (17 %) | 1658 → 1818 |
| `pillage-du-pirate/1` | 27 → 27 | 18 → 18 | 27+0 → 0+0 | 177 (17 %) → 171 (16 %) | 1718 → 1852 |
| `pillage-ordinaire/1` | 40 → 40 | 20 → 20 | 40+0 → 0+0 | 177 (17 %) → 169 (15 %) | 1670 → 1852 |
| `pillages-concurrents/1` | 35 → 35 | 18 → 18 | 35+0 → 0+0 | 174 (17 %) → 165 (15 %) | 1714 → 1880 |
| `piratage-automatique/1` | 37 → 37 | 18 → 18 | 37+0 → 0+0 | 175 (17 %) → 171 (16 %) | 1690 → 1846 |
| `robotron-attaque/1` | 119 → 119 | 20 → 20 | 119+0 → 0+0 | 167 (19 %) → 208 (19 %) | 1402 → 1750 |
| `robotron-bombe/1` | 112 → 112 | 22 → 22 | 112+0 → 0+0 | 190 (22 %) → 227 (22 %) | 1318 → 1640 |
| `robotron-combat/1` | 94 → 94 | 31 → 31 | 94+0 → 0+0 | 207 (23 %) → 226 (21 %) | 1380 → 1694 |
| `robotron-construction/1` | 95 → 95 | 22 → 22 | 95+0 → 0+0 | 159 (17 %) → 175 (16 %) | 1504 → 1834 |
| `robotron-emigration/1` | 100 → 100 | 18 → 18 | 100+0 → 0+0 | 194 (22 %) → 229 (22 %) | 1378 → 1654 |
| `robotron-robots/1` | 108 → 108 | 20 → 20 | 108+0 → 0+0 | 182 (21 %) → 222 (21 %) | 1390 → 1692 |
| `sondage-cargaison/2` | 97 → 88 | 14 → 12 | 181+0 → 93+0 | 173 (23 %) → 212 (24 %) | 1144 → 1376 |
| `sondage-protections/1` | 36 → 36 | 16 → 16 | 36+0 → 0+0 | 159 (15 %) → 158 (14 %) | 1774 → 1910 |
| `tirs-concentres/1` | 89 → 79 | 12 → 12 | 157+0 → 78+0 | 189 (25 %) → 219 (24 %) | 1140 → 1358 |
| `tirs-protections-mixtes/1` | 123 → 123 | 38 → 38 | 123+0 → 0+0 | 174 (20 %) → 193 (18 %) | 1358 → 1794 |
| `tirs-protections/1` | 87 → 79 | 12 → 12 | 169+0 → 90+0 | 190 (25 %) → 219 (25 %) | 1112 → 1348 |
| `traversee-trou-noir/1` | 102 → 102 | 43 → 43 | 102+0 → 0+0 | 177 (20 %) → 181 (17 %) | 1448 → 1826 |

Les 24 autres profils mesurés (`enveloppes-protections-neutres/1` et ses successeurs,
`missionnaire-deconversion/1` à `missionnaire-jihad/1`) ont des traces identiques. Dans
`blocage-industriel/1`, `fuite-directe/1`, `sondage-cargaison/2`, `tirs-concentres/1` et
`tirs-protections/1`, sans D09, les
refus sans ordre restants sont `capture_ordinaire_de_mine_hors_tranche` et, hors blocage, la
main-d’œuvre minière (P5).

### Fuzz différentiel contre `origin/main`

Moteur `origin/main` (`7e5a815`) et moteur candidat lancés dans des processus séparés, avec les
mêmes graines :

| Variante | Galaxies | Tours résolus, référence → candidat | Refus P3 de la référence, dont l’issue change, dont résolus | Tour résolu ou autre refus changé |
|---|---|---|---|---|
| Empereurs, 12 profils mesurés | 12 000 | 28 152 → 32 073 | 1 568, 1 568, 1 194 | 0 |
| Pirate, 4 profils | 4 000 | 10 136 → 10 696 | 200, 200, 163 | 0 |
| Empereurs, 60 autres profils de la capture | 36 000 | 95 738 → 105 204 | 3 616, 3 616, 2 827 | 0 |

Les traces du candidat sous `--avant-p3` sont identiques octet pour octet à celles
d’`origin/main` (les trois variantes). Les 262 refus P4 de `capture-ordinaire/1` et
`fuite-directe/1` (hors blocage) ne changent pas. Rejeu et reprise entre versions : 45 015 résolutions d’`origin/main` (150 galaxies × 72 profils,
variante Empereurs) ont été encodées par le codec de `_checkpoint`, puis décodées et recalculées par le
candidat : 45 015 résultats encodés identiques, 45 015 états décodés égaux, 0 écart. Un refus de
l’ancien moteur n’enregistre aucune résolution : le tour gelé reste gelé (mêmes ordres, même
fermeture) et, rouvert par le moteur corrigé, se résout puis se publie sans doublon (test de reprise
SQLite de `test_fleet_destruction_turn`).

### Garde du dépôt du Robotron

`src/nebula/_combat_guard.py` lit le prédicat de la base (`combat_guard(…, profile)`, passé par
`GameTurns.submit`). Là où il est vrai :

- le contrôle de capture classe chaque hypothèse avec `classify_with_fallback` ; il ne signale
  plus le changement de camp d’une enveloppe ni la neutralisation d’une mine, que la base tranche
  désormais, mais seulement celui d’un monde industriel ;
- l’attaque de robots n’est plus refusée au seul titre d’une enveloppe en orbite (NBL-D88), ni le
  largage de la bombe au titre d’une enveloppe et d’une flotte armée sur le monde vidé (NBL-D102) ;
- l’émigration de robots vers un monde neutre n’est plus refusée au titre d’une flotte étrangère
  publiée ou d’une enveloppe propre en orbite (NBL-D95) : toutes les issues (monde robotisé, humains
  restants, monde vidé) se résolvent depuis NBL-D103 et NBL-D105.

Le « jumeau » (la même hypothèse sans le lot, qui excuse un lot quand la base lèverait de toute
façon) reste classé avec les règles d’avant P3 (`fallback=False`). Sinon, une hypothèse que la base
levait avant P3 sans le lot n’excuse plus rien, et un lot que `origin/main` acceptait, comme
« SET_PEACE » d’une flotte d’E sur son monde industriel J0 qui porte une enveloppe d’E et 6 VC de J,
serait refusé (`capture_en_orbite_hors_tranche`) alors que la base le résout. La revue en a mesuré
10 sur 23 883 lots ; après correction, aucun lot accepté par `origin/main` n’est refusé (9 336 lots)
et NBL-D70 tient (12 022 lots, 0 levée seule).

Le diagnostic `capture_en_orbite_hors_tranche` de `src/nebula/_draft_html.py` ne parle plus des
flottes vides. Restent le budget du poids 1 sous blocage, le changement de camp d’un monde
industriel, le départ d’une flotte vidée par son propre lot et l’arrivée en guerre dans un monde
non observé.

Invariant de NBL-D70, mesuré par la mi-partie (`tests/robotron_mi_partie.py <graine> 250 -1 5
<variante>`, six variantes de R2 à R7, graines 11 à 13) :

| Moteur | Parties | Lots acceptés (ordres) | Levée seule | Monde non observé | Refus de la garde (ROBOT_ATTACK, DROP_BOMB, EMIGRATE_ROBOTS, SET_WAR, MOVE, TRANSFER_VC) |
|---|---|---|---|---|---|
| `origin/main` | 4 500 | 80 665 (455 566) | 0 | 1 276 | 61 133 (2 054, 82, 72, 4 067, 5 765, 1 318) |
| candidat | 4 500 | 81 321 (476 492) | 0 | 1 298 | 39 902 (0, 0, 1, 152, 3 469, 13) |

Les deux parcours divergent dès qu’un lot change d’acceptation (l’amorce passe par le dépôt) : seuls
les ordres de grandeur se comparent. Mesure non biaisée par `run_fuzz` de `test_robotron_combat`
(graines 1 à 6, 200 parties) : lots acceptés 5 092 (13 651 ordres) → 7 093 (18 927 ordres), amorces
écartées 328 → 0, tours avec ordres résolus 2 344/2 385 → 3 249/3 305, levée seule 0 → 0, monde non
observé 31 → 43 (exception d’information cachée de NBL-D70), diagnostics
`capture_en_orbite_hors_tranche` 186 sur 21 223 → 271 sur 28 696. Aucun lot accepté ne lève seul, ni
ce tour ni les trois tours suivants sans ordre : NBL-D70 tient.

### Preuves

[Tests](../../tests/partie/test_parite_depot_resolution.py), `P3CaptureTests`, sur une galaxie A0 (A), N, E0 (E) :
chaque cas est refusé sous `before_p3` avec son code, puis résolu avec l’issue de
`enveloppes-protections-neutres/1` dans v6, v7, `mines-conventions/1` ou `pilote-ordinaire/3`, et les trois
tours suivants sans ordre se résolvent :

- enveloppe d’A sur N (à E, 10 habitants, 2 VI) : E la prend, en guerre (`enveloppe_tierce_sur_monde_protege`) ;
- FA (4 VC d’A) et FE (2 VC d’E) en guerre sur N : N neutralisé avec 10 habitants, enveloppe de P neutre
  (`enveloppe_plusieurs_camps`) ;
- FA seule en guerre, enveloppe d’E en paix : A prend N et l’enveloppe, en guerre (`posture_enveloppe_capturee`) ;
- N neutre et vide : A prend l’enveloppe, N reste neutre (`enveloppe_monde_sans_population`) ;
- N neutre, vide, 1 VI, dans v7, `neutralisation-mines/1` et v6 : enveloppe neutre (`enveloppe_protection_neutre`) ;
- N, mine d’E (capacité 2, compteur 6, 10 habitants, 7 MP) disputée par FA et FE : neutre, 10 habitants,
  7 MP, capacité 2, sans compteur ni extraction (`neutralisation_miniere`) ;
- trois situations que la base classait : même résultat avant et après P3 ;
- `capture_fallback_supported` vaut `capture_supported` pour les 94 profils ; `empty_fleet_capture_supported`
  reste faux dans v6, `mines-conventions/1`, R2 et M3 ;
- `P3FuzzTests` : quatre tours sur 150 galaxies de `mines-conventions/1`, v6 et v7, joués avant puis après P3 :
  aucun tour résolu ne change, tous les refus P3 changent d’issue, aucun ne reste, ni aucun refus sans ordre.

Reprise : `test_fleet_destruction_turn` résout un tour gelé et refusé sous `before_p3` dans une partie
SQLite, la rouvre et le résout puis le publie avec le moteur corrigé (enveloppe FB prise par A).

Tests ajustés, intention conservée (refus vérifié sous `before_p3`, puis issue attendue) :
`test_capture_turn`, `test_empty_fleet_capture_turn`, `test_neutral_protected_envelopes_turn`,
`test_mine_neutralisation_turn`, `test_mining_conventions_turn`, `test_fleet_destruction_turn`,
`test_missionnaire_conversion` (la base de M3 refusait, M3 résolvait : comparaison faite avec la base
d’avant P3), `test_missionnaire_deconversion`, et les tests de garde de `test_robotron_combat`,
`test_robotron_robots`, `test_robotron_attaque`, `test_robotron_bombe` et `test_robotron_emigration`, qui
vérifient le refus sous `before_p3`, puis le dépôt accepté et la résolution du lot suivi de tours sans ordre.


## P5 — NBL-D106 réalisé

Après P3, les seuls refus sans ordre des 12 profils mesurés venaient de P5 : `capture-ordinaire/1` (541 refus
d’ouverture et 13 automatiques sur 1 000 galaxies : blocage, main-d’œuvre minière, prise d’une mine),
`pilote-ordinaire/3` (170, prise d’une mine), `trajet-ordinaire/1` et v1 (162 et 160, enveloppe sur un monde
protégé). Les mêmes refus touchaient les profils anciens non mesurés : `fuite-directe/1`, les profils du
blocage sans D09 (`blocage-industriel/1`, `tirs-concentres/1`, `tirs-protections/1`, `sondage-cargaison/2`) et
les profils antérieurs à la capture (`construction-vc/1` à `combat-chaines/1`).

Changements du moteur (`src/nebula/coloniser.py`) :

- quatre prédicats nouveaux ; la matrice des `*_supported` et d’`action_supported` des 95 profils (94 nommés et
  le profil par défaut) est inchangée pour tous les prédicats existants. `mine_capture_fallback_supported` et
  `mine_workforce_fallback_supported` valent `mining_supported` (82 profils), `blockade_fallback_supported`
  vaut `capture_supported` (70), `empty_fleet_fallback_supported` vaut `construction_supported` (94) ;
- **D09** (NBL-D106) : `capture_mines` vaut `mine_conventions` ou le nouveau prédicat ; la prise d’une mine,
  à l’étape de capture ou par émigration, démarre le compteur du preneur (`_start_mine_possession`), sans
  croissance ni extraction au tour ; une mine disputée est neutralisée (NBL-D105) ;
- **blocage IV.7** (NBL-D106) : `_blockade_rules` rend `blocage-industriel/1` pour `capture-ordinaire/1` et
  `fuite-directe/1` ; le relevé du poids 1, sa reprise après chaque phase, le contrôle de fin de tour et la
  restriction de l’activité suivent les prédicats de ce profil. `guard_industrial_blockade` ne sert plus que
  sous `before_p5` ;
- **main-d’œuvre** (NBL-D106) : la mise au point applique D13 (NBL-D89) là où le profil a des mines ;
  l’instantané admet toute activité entière d’une mine jusqu’à son maximum ;
- **enveloppe sur un monde protégé, hors capture** (NBL-D107) : `_neutralize_empty_fleets(fallback=True)`
  donne l’enveloppe au propriétaire du monde (en paix), ou la rend neutre (en guerre) sur un monde neutre ;
- dépôt (`src/nebula/knowledge.py`, `src/nebula/_draft_html.py`) : condition non bloquante
  `enveloppe_prise_sur_monde_protege` quand le lot vide une flotte du joueur sur un monde protégé publié d’un
  autre joueur ou du neutre ;
- `tests/parite_fuzz.py` : `before_p5` (`--avant-p5`) rétablit le moteur antérieur ; `before_p3`, donc
  `before_p2`, `before_p4` et `before_p1`, retirent aussi P5 ; `P5_CODES` et `lot_of` (les codes de
  main-d’œuvre restent comptés sous P4) ; `--profils=…` tire des profils nommés, `--sans-ordre=N` ajoute
  N tours sans ordre ; les profils Missionnaire et Robotron reçoivent des registres vides (convertis, Jihad,
  robots, bombes), sans changer les autres profils.

Pourquoi un tour déjà résolu ne change pas : la prise d’une mine sans D09, une enveloppe sur un monde protégé
hors capture et toute VC adverse en guerre sur un monde industriel hors des profils du blocage faisaient
refuser le tour. Sans elles, le relevé du blocage reste vide (même condition que l’ancienne garde, contrôlée
au poids 1, au poids 5 et après la capture, dernière étape qui change l’orbite dans ces profils) et
l’activité vaut `min(industries, MP, population)`. Les refus de main-d’œuvre levaient dès que l’ancien calcul
différait de D13 (NBL-D89). Aucun format publié ne change.

### Mesures

Mêmes graines que P1 à P3. Chaque galaxie joue les tours 4 et 6 avec ordres, puis 5, 7 et 8 à 12 sans ordre
(`--sans-ordre=6` ; le tour 13 dépasse le tour final 12 et lève `fin_de_partie`, exclu des comptes). Une
cellule `a → b` donne la référence (`origin/main`, `cc42e60`) puis le candidat. « Levés » compte, parmi les
refus P5 de la référence (codes de `P5_CODES` et de main-d’œuvre), ceux dont le tour sans ordre se résout
(sans ordre) ou dont le tour avec le lot accepté se résout (lots acceptés).

Profils mesurés, 1 000 galaxies chacun :

| Profil | Refus P5 sans ordre → levés | Refus P5 sur lots acceptés → levés | Sans ordre (ouv.+auto.) | Ordres | Tours résolus |
|---|---|---|---|---|---|
| `trajet-ordinaire/1` | 162 → 162 | 20 → 20 | 162+0 → 0+0 | 332 (22 %) → 387 (21 %) | 4366 → 5280 |
| `fin-pilote-sans-tresors/1` | 160 → 160 | 15 → 15 | 160+0 → 0+0 | 354 (24 %) → 420 (24 %) | 4712 → 5616 |
| `capture-ordinaire/1` | 564 → 564 | 123 → 110 | 541+23 → 0+0 | 217 (28 %) → 364 (20 %) | 1996 → 5420 |
| `pilote-ordinaire/3` | 170 → 170 | 78 → 75 | 170+0 → 0+0 | 350 (24 %) → 367 (21 %) | 4590 → 6003 |

Les huit autres profils mesurés (`mines-conventions/1` à `rapport-chargements-mp/1`) ont des traces
identiques octet pour octet. **Aucun des 12 profils mesurés n’a plus de refus sans ordre**, ni à l’ouverture
ni après un tour résolu, sur sept tours sans ordre par galaxie (avant P5 : 1 033 à l’ouverture et 23
automatiques). Les 16 refus P5 de lots acceptés qui ne se résolvent pas s’arrêtent plus loin sur un autre
refus (P6 à P8). Les galaxies libérées atteignent surtout `interaction_en_trajet` (P6, +143),
`budget_de_production_insuffisant` (P7, +110 : le blocage de `capture-ordinaire/1` est caché au dépôt comme
dans les profils du blocage), `fuite_combat` (+60), `surpopulation_a_l_arrivee` (+57) et
`combat_flotte_vide_hors_tranche` (levé par P8 ; +46 : tir sur une enveloppe gardée par son propriétaire). Aucun code de
refus nouveau n’apparaît.

Autres profils de la capture, 600 galaxies chacun, profils qui changent :

| Profil | Refus P5 sans ordre → levés | Refus P5 sur lots acceptés → levés | Sans ordre (ouv.+auto.) | Ordres | Tours résolus |
|---|---|---|---|---|---|
| `blocage-industriel/1` | 92 → 92 | 55 → 53 | 92+0 → 0+0 | 222 (25 %) → 210 (20 %) | 2448 → 3270 |
| `fuite-directe/1` | 345 → 345 | 64 → 53 | 329+16 → 0+0 | 122 (27 %) → 216 (20 %) | 1192 → 3226 |
| `sondage-cargaison/2` | 93 → 93 | 58 → 58 | 93+0 → 0+0 | 212 (24 %) → 201 (18 %) | 2556 → 3382 |
| `tirs-concentres/1` | 78 → 78 | 50 → 49 | 78+0 → 0+0 | 219 (24 %) → 212 (20 %) | 2570 → 3254 |
| `tirs-protections/1` | 90 → 90 | 49 → 49 | 90+0 → 0+0 | 219 (25 %) → 216 (20 %) | 2512 → 3270 |

Les 55 autres profils de la capture ont des traces identiques ; les dix profils Missionnaire (M3 à M7) et
Robotron (R3 à R7), dont l’ouverture exige des registres, ont été rejoués avec des registres vides : traces
identiques aussi (6 600 galaxies avec `robotron-combat/1`, 35 768 tours résolus de part et d’autre).

Profils antérieurs à la capture (enveloppes, et main-d’œuvre et D09 pour ceux qui ont des mines), 600 galaxies
chacun :

| Profil | Refus P5 sans ordre → levés | Refus P5 sur lots acceptés → levés | Sans ordre (ouv.+auto.) | Ordres | Tours résolus |
|---|---|---|---|---|---|
| `construction-vc/1` | 94 → 94 | 0 → 0 | 94+0 → 0+0 | 83 (8 %) → 100 (9 %) | 3484 → 4116 |
| `sondage-vc/1` | 96 → 96 | 6 → 6 | 96+0 → 0+0 | 97 (10 %) → 106 (9 %) | 3370 → 4078 |
| `transferts-flottes/1` | 100 → 100 | 15 → 15 | 100+0 → 0+0 | 119 (12 %) → 126 (11 %) | 3190 → 3942 |
| `duel-tour/1` | 90 → 90 | 9 → 9 | 90+0 → 0+0 | 180 (19 %) → 202 (18 %) | 2824 → 3390 |
| `construction-vaisseaux/1` | 101 → 101 | 15 → 15 | 101+0 → 0+0 | 176 (20 %) → 192 (18 %) | 2738 → 3440 |
| `missionnaire-possession/1` | 100 → 100 | 9 → 9 | 100+0 → 0+0 | 202 (23 %) → 233 (22 %) | 2574 → 3160 |
| `robotron-destructions/1` | 90 → 90 | 14 → 14 | 90+0 → 0+0 | 198 (22 %) → 226 (21 %) | 2692 → 3206 |
| `mines-ordinaires/1` | 292 → 292 | 37 → 36 | 262+30 → 0+0 | 123 (21 %) → 190 (17 %) | 1678 → 3474 |
| `logistique-mp/1` | 288 → 288 | 23 → 22 | 273+15 → 0+0 | 141 (25 %) → 254 (24 %) | 1530 → 3008 |
| `transferts-ordinaires/1` | 279 → 279 | 31 → 31 | 256+23 → 0+0 | 151 (26 %) → 275 (26 %) | 1538 → 2864 |
| `radar-ordinaire/1` | 313 → 313 | 27 → 22 | 291+22 → 0+0 | 129 (24 %) → 254 (24 %) | 1440 → 3004 |
| `recherche-dep-car/1` | 295 → 295 | 28 → 28 | 279+16 → 0+0 | 147 (27 %) → 260 (25 %) | 1421 → 2948 |
| `pilote-ordinaire/2` | 289 → 289 | 34 → 29 | 268+21 → 0+0 | 144 (26 %) → 252 (24 %) | 1653 → 3350 |
| `industries-ordinaires/1` | 297 → 297 | 32 → 31 | 276+21 → 0+0 | 133 (24 %) → 251 (23 %) | 1518 → 3042 |
| `plafond-population/1` | 283 → 283 | 37 → 36 | 265+18 → 0+0 | 136 (24 %) → 218 (20 %) | 1609 → 3242 |
| `recherche-att-def/1` | 274 → 274 | 33 → 33 | 246+28 → 0+0 | 140 (23 %) → 204 (19 %) | 1676 → 3346 |
| `recherche-rad-ali/1` | 291 → 291 | 32 → 29 | 275+16 → 0+0 | 133 (24 %) → 206 (19 %) | 1537 → 3316 |
| `combat-chaines/1` | 290 → 290 | 39 → 35 | 273+17 → 0+0 | 137 (25 %) → 231 (22 %) | 1525 → 3146 |

Les profils de l’Explorateur et `missionnaire-convertis/1` refusent l’ouverture tirée (registres propres) et ne
sont pas mesurés. La variante à Pirate (4 profils, 1 000 galaxies, 21 523 tours résolus) est identique octet pour
octet : ses profils portent déjà toutes ces règles.

### Fuzz différentiel contre `origin/main`

Moteur `origin/main` (`cc42e60`) et moteur candidat lancés dans des processus séparés, mêmes graines, sept tours
sans ordre par galaxie :

| Variante | Galaxies | Tours résolus, référence → candidat | Refus P5 de la référence, dont l’issue change, dont résolus | Refus de main-d’œuvre (P4) hors blocage, changés, résolus | Tour résolu ou autre refus changé |
|---|---|---|---|---|---|
| Empereurs, 12 profils mesurés | 12 000 | 65 492 → 72 147 | 1 080, 1 080, 805 | 212, 212, 195 | 0 |
| Pirate, 4 profils | 4 000 | 21 523 → 21 523 (identique) | 0 | 0 | 0 |
| Empereurs, 60 autres profils de la capture | 36 000 | 175 590 → 180 714 | 857, 857, 678 | 117, 117, 95 | 0 |
| Missionnaire et Robotron, registres vides (11 profils) | 6 600 | 35 768 → 35 768 (identique) | 0 | 0 | 0 |
| Empereurs, 18 profils antérieurs à la capture | 10 800 | 37 997 → 60 072 | 2 038, 2 038, 1 593 | 2 245, 2 245, 1 840 | 0 |

Les traces du candidat sous `--avant-p5` sont identiques octet pour octet à celles d’`origin/main` (Empereurs,
12, 60 et 18 profils, et Missionnaire et Robotron). Rejeu et reprise entre versions : 14 382 résolutions
d’`origin/main` (150 galaxies × 27 profils touchés, neuf tours), dont l’instantané, les ordres gelés et le
résultat sont encodés par le codec des points de reprise (`_checkpoint`), sont décodées et recalculées par le
candidat : 14 382 résultats encodés identiques et 14 382 états décodés égaux. Un refus de l’ancien moteur
n’enregistre aucune résolution : le tour gelé reste gelé et, rouvert par le moteur corrigé, se résout
(`test_mining_conventions_turn` garde l’atomicité SQLite sous `before_p5`).

### Dépôt : condition sur une enveloppe vidée

Le refus au dépôt prévu (classe (b)) n’est pas ajouté : la résolution tranche désormais l’enveloppe (NBL-D107),
et un refus serait excessif. La condition `enveloppe_prise_sur_monde_protege` avertit seulement. Sur
3 000 galaxies (`trajet-ordinaire/1`, v1, `transferts-flottes/1`), 30 lots acceptés la portent : avant P5, 23
étaient refusés à la résolution pour ce code et 7 pour un autre (trajet, combat, fuite) ; après, les 23 se
résolvent et les 7 gardent leur refus.

### Garde du dépôt du Robotron et NBL-D70

La garde (`src/nebula/_combat_guard.py`) ne s’applique qu’aux profils de `robotron-combat/1` et suivants, qui
portent déjà D09, le blocage, D13 à la mise au point et la capture : les quatre prédicats nouveaux n’y changent
rien (`_blockade_rules` rend le profil lui-même, `capture_mines` valait déjà vrai), ni pour le contrôle de
capture, ni pour son « jumeau ». Les traces Robotron du fuzz sont identiques ; l’invariant de NBL-D70 n’est pas
touché. `robotron-destructions/1`, profil de trajet sans garde, suit NBL-D107.

### Preuves

[Tests](../../tests/partie/test_parite_depot_resolution.py) : chaque code est refusé sous `before_p5`, puis résolu avec une
valeur chiffrée, et les trois tours suivants sans ordre se résolvent.

- `P5MineCaptureTests` : prise d’une mine par 4 VC dans `capture-ordinaire/1`, `pilote-ordinaire/3` et
  `blocage-industriel/1` (compteur 1, 7 MP, capacité 2, 10 habitants, compteur 4 trois tours plus tard ; même
  mine que `mines-conventions/1`) ; mine disputée neutralisée ; prise d’une mine neutre par émigration de
  2 habitants (compteur 1, 5 MP), aussi dans `fuite-directe/1` ;
- `P5BlockadeTests` : 8 VC d’A contre 2 VI d’E dans `capture-ordinaire/1` et `fuite-directe/1` : 4 UP
  bloquées, 6 industries actives, 7 UP refusées, 6 acceptées, même issue que `blocage-industriel/1` ; flotte en
  paix ou du propriétaire : même résultat avant et après ;
- `P5MineWorkforceTests` : extracteurs retirés des industries (2 industries actives sur 5, 13 MP, 5 UP
  engageables au tour suivant) ; naissance comptée (8 habitants, 13 MP, comme `mines-conventions/1`) ;
- `P5EnvelopeTests` : enveloppe sur le monde protégé d’un autre joueur (prise, en paix), du propriétaire
  (gardée), d’un monde neutre (neutre, en guerre), dans `trajet-ordinaire/1`, v1 et `construction-vc/1` ;
  condition de dépôt, lot accepté, refusé sous `before_p5`, résolu (FB à 3 VC, FA à E) ;
- `P5ProfilesTests` : valeur des quatre prédicats pour tous les profils nommés, prédicats existants inchangés ;
- `P5FuzzTests` : huit tours (quatre derniers sans ordre) sur 120 galaxies de `capture-ordinaire/1`,
  `pilote-ordinaire/3` et `trajet-ordinaire/1`, avant puis après P5 : aucun tour résolu ne change, tous les
  refus P5 et de main-d’œuvre changent d’issue, aucun ne reste, ni aucun refus sans ordre.

Tests ajustés, intention conservée (refus vérifié sous `before_p5`, puis issue chiffrée) : `test_blockade_turn`,
`test_capture_turn`, `test_construction_vc`, `test_mining_conventions_turn` (dont l’atomicité SQLite après une
prise provisoire, désormais jouée sous `before_p5`), `test_mining_turn`, `test_vessel_transfers`, et
`test_explorer_meva_mines_turn` (substitut de `_neutralize_empty_fleets` à la nouvelle signature).

### Limites de P5

- Comme NBL-D89 : dans les profils sans D13 propre, l’activité d’une mine n’est pas publiée et ne limite pas le
  budget suivant.
- Comme dans les profils du blocage, le dépôt de `capture-ordinaire/1` et `fuite-directe/1` ignore le blocage
  adverse (P7) : `budget_de_production_insuffisant` y apparaît désormais (1 → 80 refus de lots acceptés dans
  `capture-ordinaire/1`).
- Une enveloppe gardée par son propriétaire sur son monde protégé, hors capture, peut être visée par un tir
  accepté au dépôt et lever `combat_flotte_vide_hors_tranche` (levé par P8 : le tir est sans effet, NBL-D164).
- Les profils de l’Explorateur et `missionnaire-convertis/1` ne sont pas tirés par le fuzz.

## P6 — Diagnostics de dépôt réalisé

P6 ([NBL-D156](../decisions/controle-des-ordres.md#nbl-d156--lot-p6--trajet-par-un-monde-protégé-ou-occupé-connu-refusé-au-dépôt-acceptée-le-14-décembre-2026)
à [NBL-D159](decisions-des-lots.md#nbl-d159--lot-p6--ordres-déjà-refusés-exclus-politique-de-version-et-mesure-acceptée-le-14-décembre-2026))
traite les trois codes de classe (b) par un refus au dépôt, dans tous les profils, sur place. Seul le dépôt change
(`knowledge.validate`, donc `GameTurns.submit` et l’aperçu du brouillon) ; la résolution n’est pas touchée. Le
refus reprend le code de la résolution et ne se fonde que sur les ordres de l’auteur et ce que son rapport publie
au tour.

Changements :

- `src/nebula/knowledge.py` : `_author_parity`, appelé en fin de `validate` sur les ordres que rien d’autre ne
  cite en erreur (NBL-D159) ; prédicat `author_parity_supported` (vrai partout, faux sous `before_p6`) ;
  paramètre `own_car` (CAR de la fiche). Quand une émigration est refusée pour surpopulation, la condition
  `place_a_verifier_au_poids_5` sur le même ordre est retirée ;
- `src/nebula/turns.py` : `submit` passe la CAR de la fiche du joueur à `validate`, comme la classe (NBL-D104) ;
- `src/nebula/_draft_html.py` : messages du brouillon pour `interaction_en_trajet_hors_tranche` et
  `quantite_chargement_mp_hors_tranche`, message de `surpopulation_a_l_arrivee` réécrit (la place est le plafond,
  plus dix là où la surpopulation est admise) ;
- `tests/parite_fuzz.py` : `before_p6` (`--avant-p6`) rétablit le dépôt antérieur ; `before_p5`, donc tous les
  `before_*` antérieurs, l’inclut ; `P6_CODES` ; le dépôt du fuzz reçoit la CAR de la fiche ; `--expliquer-p6`
  (voir plus bas).

Les trois contrôles :

- **trajet** (NBL-D156) : un monde traversé (ni départ ni arrivée), observé au tour, qui n’est pas à l’auteur et
  porte des VI ou des VP publiés, fait refuser le trajet, sauf si l’auteur y tire sur les protections ou peut y
  prendre un monde neutre au poids 5 (émigration ou déchargement de populations) ; sans embuscade
  (`fleet_ambush_supported` faux), une flotte publiée d’un autre camp sur ce monde aussi. Une flotte que le lot
  peut vider (sondages, transferts sortants) ne traverse rien et n’est pas refusée ;
- **chargement de MP** (NBL-D157) : une quantité explicite chargée sur un monde propre observé, que l’ouverture
  ne peut pas vider, est bornée par la place libre au plus haut (VC et VT après le lot, CAR de la fiche, cargaison
  au plus bas, populations transportées) et, sans partage des chargements et sans flotte d’un autre camp en orbite,
  par le stock au plus haut (MP publiées, plus les déchargements propres, moins les UP que le lot y dépense) ;
- **surpopulation** (NBL-D158) : une émigration vers un monde observé au tour est refusée quand la population au
  poids 5 au plus bas, plus les émigrants du lot vers ce monde, dépasse le plafond (plus 10 hors mine dans les
  profils de la population). Sur le monde d’un autre joueur, la population au plus bas retire tout ce que le
  budget publié du propriétaire lui permet de faire partir ou d’ajouter au plafond. Dans les profils de la
  population, son propre monde et un monde neutre restent au contrôle existant (`place_a_verifier_au_poids_5`).

Pourquoi un tour déjà résolu ne change pas (NBL-D55) : la résolution, les rapports, les résultats et le codec des
points de reprise sont inchangés, aucun format publié ne change, et ni la restauration ni le rejeu ne repassent
par le dépôt : un lot déjà gelé se résout comme avant. Dans le fuzz différentiel, chaque lot que P6 refuse désormais
faisait lever la résolution lorsqu’il était seul joueur à jouer ; la revue a trouvé une exception hors des profils
lançables (MEVA qui vide la flotte avant un trajet, voir les limites).

### Mesures

Mêmes graines que P1 à P5 : 1 000 galaxies par profil, tours 4 et 6 avec ordres, 5 et 7 sans ordre ; les 12
profils mesurés et trois profils lançables de plus (`tresors-web/1`, `tresors-traversee-trou-noir/1`,
`chargements-mp-concurrents/1`). La référence est `origin/main` (`4747358`), c’est-à-dire le dépôt
d’avant P6. Une cellule donne les refus de résolution dus aux ordres, référence → candidat.

| Profil | `interaction_en_trajet` | `quantite_chargement_mp` | `surpopulation_a_l_arrivee` | `surpopulation_et_mine` | Refus dus aux ordres | Tours résolus |
|---|---|---|---|---|---|---|
| `trajet-ordinaire/1` | 115 → 23 | · | 173 → 115 | · | 387 (21 %) → 254 (14 %) | 2828 → 3242 |
| `fin-pilote-sans-tresors/1` | 127 → 18 | · | 179 → 101 | · | 420 (24 %) → 242 (13 %) | 2716 → 3272 |
| `capture-ordinaire/1` | 117 → 19 | 28 → 0 | · | 38 → 37 | 364 (20 %) → 251 (13 %) | 2876 → 3238 |
| `pilote-ordinaire/3` | 126 → 24 | 35 → 1 | · | 45 → 42 | 367 (21 %) → 233 (13 %) | 2838 → 3238 |
| `mines-conventions/1` | 109 → 14 | 29 → 1 | · | 35 → 38 | 364 (20 %) → 247 (13 %) | 2828 → 3196 |
| `pilote-ordinaire/4` | 113 → 16 | 38 → 0 | · | 30 → 29 | 337 (19 %) → 207 (11 %) | 2934 → 3342 |
| `pilote-ordinaire/5` | 87 → 52 | 26 → 1 | · | 38 → 34 | 289 (16 %) → 224 (12 %) | 3094 → 3282 |
| `mines-population-locale/1` | 117 → 70 | 37 → 1 | · | 36 → 35 | 280 (15 %) → 200 (11 %) | 3108 → 3360 |
| `pilote-ordinaire/6` (v6) | 116 → 69 | 36 → 1 | · | 34 → 32 | 293 (16 %) → 210 (11 %) | 3062 → 3306 |
| `pilote-ordinaire/7` (v7) | 95 → 50 | 31 → 0 | · | 50 → 45 | 292 (16 %) → 211 (11 %) | 3076 → 3314 |
| `neutralisation-mines/1` | 110 → 64 | 49 → 0 | · | 38 → 35 | 318 (18 %) → 226 (12 %) | 2984 → 3268 |
| `rapport-chargements-mp/1` | 102 → 53 | 30 → 0 | · | 42 → 39 | 285 (16 %) → 202 (11 %) | 3070 → 3332 |
| `tresors-web/1` | 108 → 64 | 32 → 0 | · | 39 → 35 | 288 (16 %) → 206 (11 %) | 3068 → 3306 |
| `tresors-traversee-trou-noir/1` | 98 → 54 | 41 → 1 | · | 41 → 40 | 302 (16 %) → 220 (12 %) | 3068 → 3304 |
| `chargements-mp-concurrents/1` | 111 → 61 | 24 → 0 | · | 41 → 38 | 291 (16 %) → 217 (12 %) | 3060 → 3300 |
| **Total** | **1 651 → 651** | **436 → 6** | **352 → 216** | **507 → 479** | | **44 610 → 49 300** |

La colonne candidat compte aussi les galaxies libérées qui atteignent ces codes plus loin. Parmi les 2 946 refus P6
de la référence, 2 344 venaient d’un lot qui levait seul (les autres joueurs sans ordre) : trajet 1 059,
chargement 436, surpopulation 351, surpopulation sur une mine 498.

Ce qui reste après P6 (refus du candidat, classés par monde visé ; un lot peut viser plusieurs mondes) :

- `interaction_en_trajet` : 649 des 651 viennent de deux lots (trajets croisés d’autres joueurs, information
  cachée) ; les deux autres, d’une flotte publiée d’un autre camp dans un profil à embuscade ;
- `quantite_chargement_mp` : 6, d’un lot seul où une flotte d’un autre camp en orbite laisse le stock non borné
  (elle pourrait y décharger) ;
- `surpopulation_a_l_arrivee` : 208 vers un monde non observé au tour, 17 vers le monde d’un autre joueur dont le
  budget publié couvre l’excédent, 3 vers son propre monde ;
- `surpopulation_et_mine` : 447 vers un monde non observé au tour, 31 vers la mine d’un autre joueur dont le budget
  couvre l’excédent, 8 vers son propre monde ou un monde neutre, que le contrôle existant des profils de la
  population laisse en condition (pertes d’ouverture tirées au sort).

**Nouveaux refus au dépôt et refus excessifs.** On rejoue chaque galaxie de la référence et on contrôle chaque lot
accepté avec le dépôt candidat. 2 007 lots (par code) sont désormais refusés : trajet 1 342, chargement 461,
surpopulation 151, surpopulation sur une mine 53. **Aucun** ne se résolvait dans la référence : refus excessifs
mesurés, 0 %. Rejoué seul (les autres joueurs sans ordre), le lot lève le même code dans 1 926 cas (96 %) ; dans
les 81 autres, il lève d’abord un autre code (budget sous posture cachée, combat, fuite) que la résolution examine
plus tôt. Les cas où le refus serait excessif ne sont pas tirés par le fuzz (voir [les limites](#limites-de-p6)).

### Fuzz différentiel contre `origin/main`

Moteur `origin/main` (`4747358`) et candidat dans des processus séparés, mêmes graines. `--comparer … --expliquer-p6`
exige que chaque tour résolu de la référence le reste à l’identique ; un refus P6 de la référence peut se résoudre ou
s’arrêter plus loin, et tout refus qui change (P6 ou autre) doit s’expliquer : le fuzz rejoue la galaxie avec le dépôt
antérieur (`deposit_changes`), et chaque lot dont l’acceptation change doit lever seul (tour refusé, lot seul refusé).

| Variante | Galaxies | Tours résolus, référence → candidat | Refus P6 de la référence, changés (tous expliqués), résolus | Autres refus changés (tous expliqués) | Tour résolu changé, changement inexpliqué |
|---|---|---|---|---|---|
| Empereurs, `parite_fuzz.py 300 --traces` (12 profils) | 3 600 | 10 558 → 11 822 | 742, 440, 421 | 11 | 0 |
| Empereurs, 15 profils lançables, 1 000 galaxies | 15 000 | 44 610 → 49 300 | 2 946, 1 655, 1 603 | 41 | 0 |
| Empereurs, 88 autres profils, 150 galaxies | 13 200 | 35 234 → 39 042 | 2 380, 1 338, 1 297 | 35 | 0 |
| Pirate, 4 profils, 300 galaxies | 1 200 | 3 224 → 3 596 | 244, 131, 125 | 5 | 0 |

Les traces du candidat sous `--avant-p6` sont identiques octet pour octet à celles d’`origin/main` (300 galaxies des
12 profils, 150 galaxies des 88 autres). Un « autre refus changé » est un tour que la référence refusait pour un
code hors P6 (budget, combat…) alors qu’un lot du tour levait seul un code P6 : ce lot est désormais refusé au dépôt.

```sh
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces --avant-p6 > avant.json   # = origin/main
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces > candidat.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py --comparer avant.json candidat.json --expliquer-p6
```

### Garde du dépôt du Robotron et NBL-D70

La garde (`src/nebula/_combat_guard.py`) n’est pas touchée ; elle refusait déjà, dans ses profils, un sur-ensemble de
ces trajets. P6 ne fait qu’ajouter des refus au dépôt : il ne peut pas rendre acceptable un lot que la garde refuse,
et l’invariant de NBL-D70 tient.

### Preuves

[Tests](../../tests/partie/test_parite_depot_resolution.py) : chaque cas passe par le dépôt réel (`GameTurns.submit`, sauf
dans les profils des trésors, dont l’ouverture exige des registres) ; un lot refusé par P6 est accepté sous
`before_p6` et lève le même code à la résolution.

- `P6TransitTests` : trajet par un monde protégé (VI d’un autre joueur, VP du neutre) refusé dans
  `trajet-ordinaire/1`, v1, v7 et `rapport-chargements-mp/1` ; par son propre monde protégé, accepté et résolu ; par
  un monde vu au tour précédent seulement, accepté ; par un monde neutre protégé où l’auteur émigre, accepté et
  résolu (le monde est pris au poids 5) ; flotte publiée d’un autre camp refusée dans `trajet-ordinaire/1` et v1,
  acceptée et résolue avec l’embuscade (v7, `rapport-chargements-mp/1`) ; flotte vidée par son lot acceptée, restée
  sur place ;
- `P6LoadTests` : dans v7, `rapport-chargements-mp/1` et `chargements-mp-concurrents/1`, chargement dans un VT
  plein refusé (CAR de la fiche, aussi par le dépôt réel), accepté par l’aperçu sans CAR ; flotte de VC bornée même
  sans CAR ; un transfert de VT ou un déchargement propre fait la place (accepté, résolu) ; dans v7, sans partage,
  le stock après « A0 C 2 DEP » borne le chargement, pas avec une flotte d’un autre camp en orbite ni avec partage ;
- `P6CrowdingTests` : sans les règles de la surpopulation (`trajet-ordinaire/1`, v1), arrivée au-delà du plafond
  sur son propre monde, un monde neutre ou celui d’un autre joueur refusée ; ses propres départs font la place
  (accepté, résolu) ; un budget publié du propriétaire laisse accepter ; dans v7, mine d’un autre joueur sans budget
  refusée (la condition `place_a_verifier_au_poids_5` d’avant P6 est remplacée), avec budget acceptée sous
  condition ; un ordre refusé pour une autre raison ne compte pas (NBL-D159) ;
- `P6FuzzTests` : 150 galaxies de v1, v7 et `rapport-chargements-mp/1`, avant puis après P6 : aucun tour résolu ne
  change, chaque changement s’explique et chaque lot nouvellement refusé lève seul.

Les fuzz différentiels de P1 à P5 jouent leur candidat sous `before_p6` : P6 y est mesuré à part.

Test ajusté, intention conservée : `test_merchant_reload_turn` déposait la reprise de B (1 MP d’un monde à stock nul,
que les marchands A et C livrent au poids 8) avec des rapports sans flottes d’autrui ; ses rapports publient
désormais, comme `project_report`, les flottes des marchands en orbite de B0, qui lèvent la borne de stock.

### Limites de P6

- Relevé par la revue indépendante :
  - une MEVA du poids 12 qui vide la flotte n’est pas déduite avant un trajet (`explorateur-meva/1`, non lançable) :
    refus excessif d’un ordre sans effet (*levé par le lot Q, bloc E*, Q38, NBL-D256) ;
  - une traversée concertée (« Z m » ou retrait de toutes les protections par le propriétaire au même tour) est
    refusée alors qu’elle se résout : environ 0,2 % des lots changés dans un fuzz qui provoque ces coopérations bien
    plus qu’une partie réelle (v6, v7, `rapport-chargements-mp/1`, `tresors-web/1`) ; pire cas assumé par NBL-D156
    (*relâché en partie par le lot Q, bloc E*, Q37, NBL-D251) ;
  - sous-refus sans régression : la place des VT n’est pas bornée par la CAR investie au même tour, et, dans les
    profils à posture de guerre, les VC transférés par ses propres flottes ne comptent pas pour une flotte qui se
    vide ;
  - l’exception « tir sur les protections depuis le monde traversé » est sans portée : un tel lot lève déjà
    `traversee_monde_vise_hors_tranche` (limite antérieure ; depuis P8, NBL-D166, le trajet passe si le tir détruit
    les protections).

- **Pire cas du trajet** (NBL-D156) : le refus suppose que le propriétaire du monde traversé n’en retire pas les
  protections avant le poids 14, qu’aucun tiers ne les détruit et, dans `annulation-embuscade/1`,
  `pilote-ordinaire/5` et leurs successeurs, que le propriétaire ne déclare pas « Z m » sur ce monde. Une traversée
  concertée avec lui est donc refusée alors qu’elle se résoudrait ; l’auteur passe en deux déplacements. Le fuzz
  ne tire pas ces cas.
  *Relâché en partie par le lot Q, bloc E* (Q37, NBL-D251) : dans les profils des trajets croisés, un monde protégé
  d’un autre joueur non neutre est toléré dans le sous-cas mesuré, puisque la résolution le résout (embuscade, « Z m »
  ou retrait).
- **Pire cas du chargement** (NBL-D157) : des VC ou des VT reçus d’un autre joueur au poids 11 sont ignorés. Une
  flotte vidée par les tirs adverses avant le poids 13 ne lève pas : la résolution refuse alors le chargement sans
  lever. L’aperçu, sans la CAR de la fiche, ne borne pas une flotte qui garde des VT.
- **Information cachée** : trajets croisés d’autres joueurs, mondes non observés au tour, arrivées d’autres joueurs
  et budget du propriétaire d’un monde visé ne fondent aucun refus et lèvent encore. L’excédent d’arrivée demande
  une règle (classe (c)), hors de P6.
- Le fuzz ne tire ni « Z m », ni cadeaux de vaisseaux, ni déclarations, ni ordres du Pirate.

## P7 — Budget du poids 1 réalisé

P7 ([NBL-D160](../decisions/deroulement-du-tour.md#nbl-d160--lot-p7--budget-du-poids-1-insuffisant-ordres-exécutés-par-poids-puis-dans-lordre-de-saisie-acceptée-le-14-décembre-2026)
à [NBL-D162](decisions-des-lots.md#nbl-d162--lot-p7--le-point-de-reprise-recalcule-les-refus-du-budget-acceptée-le-14-décembre-2026))
traite `budget_de_production_insuffisant`, le dernier code de classe (c) des ordres avant P8. Le budget des UP d’un
monde est fixé au poids 1 : le blocage y dépend de postures adverses déclarées au même poids (R02 § VIII.1 p. 46,
« immédiatement actives »), et la surpopulation d’ouverture y tire les pertes au sort (§ IV.6). Le rapport ne
publie ni l’un ni l’autre ; le dépôt contrôle le budget publié, `min(industries, population, MP)`, limité par
l’activité D13 publiée. Un lot accepté pouvait donc faire refuser tout le tour.

Règle (NBL-D160) : quand les dépenses d’un monde dépassent le budget du poids 1 sans dépasser le budget
d’ouverture, ses ordres s’exécutent par poids (constructions, recherche et robots au poids 3, plafond au poids 4,
émigrations au poids 5, industries au poids 6), puis, à poids égal, dans l’ordre de saisie (rang dans le lot gelé,
comme NBL-D40) ; un ordre qui dépasse le reste est refusé en entier, sans dépense ni évènement
(`budget_du_poids_1_insuffisant`, issue non appliquée), et les suivants sont encore examinés. Au-delà du budget
d’ouverture, le tour lève comme avant : le dépôt refuse ce lot (`budget_connu_insuffisant`). La décision
« Exécuter dans l’ordre de saisie » (NBL-D40, acceptée le 12 décembre 2026) ne vise que les MEVA d’une flotte au
poids 12 et ne tranche pas le budget ; P7 en reprend la règle. Publier la pression subie ne suffirait pas : le
relevé du tour précédent ne dit rien des postures du poids 1 du tour même (voir les lectures écartées de NBL-D160).

Changements :

- `src/nebula/coloniser.py` : `hidden_budget_supported` (profils du blocage, `capture-ordinaire/1` et
  `fuite-directe/1` compris, et profils de la population), `HIDDEN_BUDGET_REFUSAL`, `weight_one_budget`,
  `opening_budgets`, `production_claims` et `budget_refusals` (partagés avec le point de reprise) ;
  `_check_orders` rend aussi les ordres refusés ; `resolve_turn` enregistre leur issue, les retire du lot et
  contrôle de nouveau le reste ;
- `src/nebula/_checkpoint.py` : `_valid_result_budget` recalcule ces refus à la restauration (NBL-D162) ;
- `tests/parite_fuzz.py` : `before_p7` (`--avant-p7`), inclus dans `before_p6`, donc dans tous les `before_*`
  antérieurs ; `P7_CODES` ; `compare_traces(…, only={"p7"})` et `--comparer … --seul-p7`.

Le dépôt, l’aperçu et la garde du Robotron ne changent pas.

Pourquoi un tour déjà résolu ne change pas (NBL-D55, NBL-D161) : la règle n’agit qu’au dernier contrôle du lot,
juste après le poids 1, là où ces tours levaient `budget_de_production_insuffisant` ; quand le budget suffit,
`budget_refusals` ne rend rien et le chemin est le même. Le format publié ne change pas : le motif est une issue du
champ `outcomes` ; le rapport publie l’ordre comme non appliqué, sans motif (`OwnOutcome`). Un point de reprise
antérieur n’a aucune issue de ce motif, et son recalcul n’en trouve aucune : rejeu et restauration sont identiques.

### Mesures

Mêmes graines que P1 à P6 : 1 000 galaxies par profil, tours 4 et 6 avec ordres, 5 et 7 sans ordre ; les 12
profils mesurés et les trois profils lançables de plus. La référence est `main` (`dae5ed6`), c’est-à-dire après P6.
Une cellule donne référence → candidat.

| Profil | `budget_de_production_insuffisant` | Refus dus aux ordres | Tours résolus |
|---|---|---|---|
| `trajet-ordinaire/1` | · | 254 (14 %) → 254 (14 %) | 3242 → 3242 |
| `fin-pilote-sans-tresors/1` (v1) | · | 242 (13 %) → 242 (13 %) | 3272 → 3272 |
| `capture-ordinaire/1` | 84 → 0 | 251 (13 %) → 178 (9 %) | 3238 → 3472 |
| `pilote-ordinaire/3` | 100 → 0 | 233 (13 %) → 143 (7 %) | 3238 → 3550 |
| `mines-conventions/1` | 116 → 0 | 247 (13 %) → 156 (8 %) | 3196 → 3518 |
| `pilote-ordinaire/4` | 81 → 0 | 207 (11 %) → 140 (7 %) | 3342 → 3580 |
| `pilote-ordinaire/5` | 103 → 0 | 224 (12 %) → 139 (7 %) | 3282 → 3580 |
| `mines-population-locale/1` | 62 → 0 | 200 (11 %) → 147 (8 %) | 3360 → 3552 |
| `pilote-ordinaire/6` (v6) | 78 → 0 | 210 (11 %) → 146 (8 %) | 3306 → 3550 |
| `pilote-ordinaire/7` (v7) | 84 → 0 | 211 (11 %) → 137 (7 %) | 3314 → 3574 |
| `neutralisation-mines/1` | 94 → 0 | 226 (12 %) → 149 (8 %) | 3268 → 3544 |
| `rapport-chargements-mp/1` | 78 → 0 | 202 (11 %) → 137 (7 %) | 3332 → 3570 |
| `tresors-web/1` | 77 → 0 | 206 (11 %) → 139 (7 %) | 3306 → 3570 |
| `tresors-traversee-trou-noir/1` | 78 → 0 | 220 (12 %) → 161 (8 %) | 3304 → 3510 |
| `chargements-mp-concurrents/1` | 83 → 0 | 217 (12 %) → 146 (8 %) | 3300 → 3566 |
| **Total** | **1 118 → 0** | **3 350 → 2 414** | **49 300 → 52 650** |

Avant P7, `budget_de_production_insuffisant` était, dans les profils lançables autres que v1, le premier code des
refus dus aux ordres (77 à 84 pour 1 000 galaxies, 35 à 40 % de ces refus), comme dans leurs prédécesseurs depuis
`capture-ordinaire/1`, sauf `mines-population-locale/1` (deuxième) ; v1 et `trajet-ordinaire/1` ne le connaissent
pas (ni blocage ni surpopulation). Tous ces refus naissent des ordres, aucun à l’ouverture ni après un
tour sans ordre.

Devenir des 1 118 refus : 1 005 tours se résolvent (936 galaxies jusqu’au tour 7, 69 s’arrêtent plus loin) ; 113
s’arrêtent au même tour sur un autre refus, en général masqué par le budget, parfois causé par le refus de NBL-D160 lui-même (`interaction_en_trajet` 44, `combat_flotte_vide` 18,
`surpopulation_et_mine` 16, `combat_flotte_detruite` 14, autres codes du combat, de la fuite et du trajet 20,
`monde_vide_apres_emigration` 1, voir les limites).

Cause, comptée par monde et par tour (13 profils où la règle s’applique, 1 000 galaxies) : 1 230 exécutions
partielles, dont 1 197 sous le seul blocage, 20 sous la seule surpopulation d’ouverture et 13 sous les deux ; 1 475
des 1 567 ordres de production de ces mondes sont refusés.

Dans les 88 autres profils (150 galaxies), le code levait 835 fois (Robotron 87, Missionnaire 53, cargaison 23,
autres 672) et ne lève plus ; dans la variante à Pirate, 182 des 190 refus changent. Les 8 qui restent sont des
industries du Pirate (5 UP l’industrie) que le dépôt du fuzz, sans la classe de la fiche, compte au coût de
l’Empereur : `GameTurns.submit` les refuse (`budget_connu_insuffisant`, NBL-D104).

### Fuzz différentiel contre `main`

Moteur `main` (`dae5ed6`) et candidat dans des processus séparés, mêmes graines. `--comparer … --seul-p7` exige que
chaque tour résolu de la référence le reste à l’identique, et qu’un refus de la référence autre que
`budget_de_production_insuffisant` reste le même.

| Variante | Galaxies | Tours résolus, référence → candidat | Refus P7 de la référence, changés, résolus | Tour résolu ou autre refus changé |
|---|---|---|---|---|
| Empereurs, `parite_fuzz.py 300 --traces` (12 profils) | 3 600 | 11 822 → 12 612 | 258, 258, 235 | 0 |
| Empereurs, 15 profils lançables, 1 000 galaxies | 15 000 | 49 300 → 52 650 | 1 118, 1 118, 1 005 | 0 |
| Empereurs, 88 autres profils, 150 galaxies | 13 200 | 39 042 → 41 588 | 835, 835, 766 | 0 |
| Pirate, 4 profils, 300 galaxies | 1 200 | 3 596 → 4 178 | 190, 182, 164 | 0 |

Les traces du candidat sous `--avant-p7` sont identiques octet pour octet à celles de `main` (300 galaxies des 12
profils, 1 000 galaxies des 15 profils, 150 galaxies des 88 autres).

```sh
git worktree add --detach /tmp/wt-main-ref main
PYTHONPATH=/tmp/wt-main-ref/src:tests python3 tests/parite_fuzz.py 300 --traces > main.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces > candidat.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py --comparer main.json candidat.json --seul-p7
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces --avant-p7 | cmp - main.json
```

### Garde du dépôt du Robotron et NBL-D70

La garde (`src/nebula/_combat_guard.py`) n’est pas touchée. Elle refuse toujours au dépôt un lot dont les dépenses
dépassent le budget au pire du blocage (`budget_sous_blocage_hors_tranche`) ou des pertes d’ouverture
(`budget_de_production_insuffisant`) ; la base ne lève plus dans ces cas, et ces refus deviennent excessifs, sans
risque pour l’invariant de NBL-D70 : P7 ne fait lever aucun tour qui se résolvait sur `main` ; un tour qui levait
`budget_de_production_insuffisant` peut lever un autre code (voir les limites).

### Preuves

[Tests](../../tests/partie/test_parite_depot_resolution.py) :

- `P7BudgetTests` : dans `capture-ordinaire/1`, v6, v7 et `rapport-chargements-mp/1`, le lot passe le dépôt réel
  (`GameTurns.submit`, `validate` avec la CAR dans les profils des trésors) et lève sous `before_p7` ; l’industrie du
  poids 6, saisie la première, est refusée après la recherche, les VI et le plafond ; à poids égal, l’ordre de saisie
  décide, et un ordre plus petit qui suit passe encore ; sans blocage, l’ordre de saisie ne change rien ; au-delà du
  budget publié, le dépôt refuse et le tour lève ; une émigration refusée laisse population et stock ; dans v7, les
  pertes de la surpopulation d’ouverture donnent le même refus, selon le tirage ; même règle dans
  `robotron-combat/1`, `robotron-cargaison/1`, `robotron-tirs/1`, `cargaison-populations/2` et `/3` et
  `missionnaire-conversion/1` ; profils couverts par `hidden_budget_supported` ;
- `P7CheckpointTests` : partie durable dans v7, reprise SQLite (recalcul), dossier de rejeu d’arbitrage identique ; un
  point dont le motif est changé ou effacé est refusé (`point_de_reprise_incoherent`) ; hors de la règle, aucun refus
  de ce motif n’est admis ;
- `P7FuzzTests` : 150 galaxies de v7 et `rapport-chargements-mp/1`, sans puis avec P7 : aucun tour résolu ni autre
  refus ne change, chaque refus `budget_de_production_insuffisant` change et aucun ne subsiste.

Tests ajustés, intention conservée : les oracles qui attendaient la levée du tour sous le blocage ou après les pertes
d’ouverture (`test_blockade_turn`, `test_capture_turn`, `test_population_turn`, `test_missionnaire_conversion`, les
classes P1, P2 et P5 de `test_parite_depot_resolution`, la garde de `test_robotron_combat`) vérifient désormais
l’issue `budget_du_poids_1_insuffisant`, la levée sous `before_p7`, et, quand ils en avaient une, la levée au-delà du
budget publié. Les fuzz de P1 à P6 jouent leur candidat sous `before_p6`, qui retire aussi P7 : P7 est mesuré à part.

### Limites de P7

- **Ordre dépendant d’un ordre refusé.** Un ordre refusé ne compense plus ce qu’un autre ordre supposait : une
  émigration vers son propre monde qui équilibrait ses départs (`monde_vide_apres_emigration`, 1 tour sur 1 118), des
  VC ou des VT construits pour un transfert ou un chargement, une émigration de départ ou un relèvement du plafond
  refusés qui mènent à `surpopulation_et_mine_hors_tranche`. Le tour, qui levait déjà, lève alors un autre code.
  Mesure de la revue (refus neutralisés, 100 profils × 1 000 galaxies) : 34 tours lèvent à cause du refus lui-même
  (`surpopulation_et_mine` 17, `combat_flotte_vide` 8, `quantite_chargement_mp` 4, `monde_vide_apres_emigration` 3,
  autres 2), dont 4 dans les profils lançables. Le contrôle de surpopulation certaine (NBL-D158) peut donc laisser
  passer un tel lot : le blocage reste une information cachée.
- **Refus du dépôt de P6 devenus excessifs** (NBL-D161) : la borne de stock d’un chargement (NBL-D157) retire les UP
  du lot, que P7 peut ne pas dépenser sur un monde en surpopulation d’ouverture ; la surpopulation certaine
  (NBL-D158) compte des émigrants que P7 peut retenir sur un monde sous blocage ou surpeuplé. Le refus reste sûr.
  Mesure : parmi les 1 579 lots que P6 refuse (1 000 galaxies des 13 profils de la règle), 5, rejoués seuls avec le
  dépôt d’avant P6, se résolvent désormais ; tous pour `surpopulation_et_mine_hors_tranche` (NBL-D158), aucun pour
  la borne de stock.
- **Aperçu inchangé** : il ne signale pas qu’un ordre peut être refusé sous un blocage possible (flotte d’un autre
  camp publiée en orbite, posture cachée) ; l’ordre de saisie y est la seule priorité dont dispose le joueur.
  *Levé par le lot Q, bloc F (Q41, NBL-D263)* : le brouillon, l’aperçu et le rappel avant envoi signalent les ordres
  que le budget au pire refuserait.
- **Activité minière non publiée** : là où D13 s’applique, le budget d’ouverture compte l’activité de l’instantané,
  même quand le rapport ne la publie pas (`activite_miniere_non_publiee`, condition du dépôt) ; un lot au-delà de
  cette activité lève encore. Le fuzz n’en tire aucun.

## P8 — Limites du combat réalisé

P8 ([NBL-D163](../decisions/combat.md#nbl-d163--lot-p8--règles-complètes-du-combat-des-profils-récents-là-où-le-profil-refusait-acceptée-le-14-décembre-2026)
à [NBL-D169](decisions-des-lots.md#nbl-d169--lot-p8--correction-sur-place-point-de-reprise-et-garde-du-dépôt-acceptée-le-14-décembre-2026))
traite les refus du combat au poids 14 : `combat_flotte_detruite`, `fuite_flotte_detruite`, `fuite_combat`,
`combat_flotte_vide`, `embuscade_flotte_detruite`, `fuite_combat_non_isole`, `combat_multilateral`,
`tirs_concentres` et `tirs_concentres_protections`, `repartition_protections_mixtes` et `traversee_monde_vise`
(`P8_CODES`, suffixe `_hors_tranche`). Après P7, c’étaient 944 des 2 414 refus dus aux ordres des 15 profils lançables
(39 %), et le tir sur une enveloppe publiée vide (`combat_flotte_vide`) en était le premier code du combat dans chacun.

### Classement mesuré

Chaque levée a été rejouée avec le seul lot de son auteur (les autres joueurs sans ordre) : si elle lève encore, un
refus au dépôt pourrait la prévenir (b) ; sinon, elle naît de la combinaison des lots, information cachée à l’auteur.
1 000 galaxies des 15 profils lançables, référence `main` (`214d23c`). Les colonnes comptent des tours refusés (une
levée par galaxie, le fuzz s’arrêtant au premier refus) :

| Code | Refus | Lot seul | Lots combinés | Classe retenue | Décision |
|---|---|---|---|---|---|
| `combat_flotte_vide` | 314 | 275 (tir sur une enveloppe publiée) | 37 (cible vidée par son propriétaire) ; 2 tireurs vides | (c) | NBL-D164 |
| `fuite_combat` | 250 | 0 | 250 | (a) saut direct, (c) trajet | NBL-D163, NBL-D165 |
| `combat_flotte_detruite` | 194 | 175 | 19 | (a) | NBL-D163 |
| `fuite_flotte_detruite` | 60 | 0 | 60 | (a) | NBL-D163 |
| `embuscade_flotte_detruite` | 43 | 42 | 1 | (c) | NBL-D167 |
| `fuite_combat_non_isole` | 37 | 0 | 37 | (c) | NBL-D165 |
| `traversee_monde_vise` | 20 | 15 | 5 | (c) | NBL-D166 |
| `repartition_protections_mixtes` | 11 | 10 | 1 | (a) | NBL-D163 |
| `combat_multilateral` | 7 | 1 | 6 | (a) | NBL-D163 |
| `tirs_concentres` | 4 | 4 | 0 | (a) | NBL-D163 |
| `tirs_concentres_protections` | 4 | 0 | 4 | (c) | NBL-D168 |

Un refus au dépôt (classe (b)) a été écarté pour tous les codes. Les fuites et les tirs à plusieurs naissent toujours,
ou presque, de la combinaison des lots. Pour la destruction, une garde au pire cas, comme
`tir_destruction_complete_hors_tranche` de la garde du Robotron, refuserait 2 653 des 4 855 lots avec tir ; 390 lots
seulement levaient seuls la destruction, soit 85 % de refus excessifs. Cette mesure compte des lots, non des tours :
chaque lot avec tir est rejoué seul à chaque tour avec ordres, y compris quand le tour combiné ne levait pas la
destruction, et `fuite_flotte_detruite` y compte avec `combat_flotte_detruite` ; les 175 du tableau sont des tours.
Elle porte sur les 15 profils lançables seuls (pas leurs prédécesseurs). La garde simulée prend ATT 1 et la DEF
inconnue (DEF 1) ; c’est l’ATT et la DEF réels de tous les joueurs de ces galaxies (aucun lot n’a un autre ATT) :
refaite avec l’ATT et la DEF réels, la mesure donne les mêmes nombres. Pour l’enveloppe, l’auteur ne sait pas si son
propriétaire y versera des VC aux poids 3 ou 11 : le dépôt l’avertit seulement (`cible_vide_au_rapport`, condition non
bloquante). La règle de la destruction, des chaînes, de D11, de la fuite directe et de D12 existe déjà dans un profil
plus récent (classe (a)) ; les autres cas suivent le texte de R02 (classe (c), NBL-D164 à NBL-D168).

### Changements

Prédicat `combat_fallback_supported` (`src/nebula/coloniser.py`) : vrai dans les 97 profils dotés du tir de flotte
(`duel_supported`), faux sous `before_p8`. Seule la résolution du poids 14 change, et seulement là où le profil levait :

- `src/nebula/_combat_turn.py` : `resolve_combat_shots(…, fallback=True)` admet chaînes et cycles, tirs concentrés
  (D11), flotte vidée (M10b), fuite par saut direct ou par trajet, sous un ou plusieurs tirs (NBL-D165) ; un tir dont
  la flotte tireuse ou la cible est vide avant les tirs devient un tir sans effet (`Shot.idle`, motifs `flotte_vide`
  et `cible_vide`, NBL-D164), retiré des tirs ; le tir d’une flotte armée sur une cible vide reste une agression
  (`firing_orders` : il déclenche les tirs conditionnels du propriétaire visé), celui d’une flotte vide non ;
- `src/nebula/duel.py` : `resolve_concentrated(…, fleeing=…)` divise par deux le CDef d’une cible en fuite ;
- `src/nebula/_protection_turn.py` : `plan_protection_shots(…, concentrated=True)` additionne les tirs sur les
  protections d’un même monde (D11), répartit la perte en VI et VP (D12), puis la partage entre tireurs au prorata
  (NBL-D60, NBL-D168) ; D12 s’applique aussi aux protections mixtes d’un tir seul (NBL-D163) ;
- `src/nebula/_ambush_turn.py` : `plan_fleet_ambushes(…, fallback=True)` admet la flotte vidée, qui ne subit plus
  d’étape après ; `resolve_turn` l’immobilise sur le monde de l’embuscade, publie les sauts jusqu’à ce monde et donne
  au trajet l’issue `flotte_vide` (NBL-D167) ;
- la traversée d’un monde dont les protections sont visées n’est plus refusée : le trajet lit l’état d’après les tirs
  (NBL-D166) ;
- `src/nebula/knowledge.py` et `src/nebula/_draft_html.py` : la condition
  `protections_mixtes_destruction_totale_a_verifier` disparaît sous la règle ; la condition non bloquante
  `cible_vide_au_rapport` signale un tir sur une flotte d’autrui publiée sans vaisseau : sans effet sur elle si elle
  n’en reçoit pas, mais une agression s’il est direct ;
- `src/nebula/_checkpoint.py` : `_valid_result_combat_fallback` recalcule les tirs sans effet, sans tir ni perte
  publiés sur leur cible, et déduit des évènements d’embuscade et de perte le trajet arrêté (NBL-D169) ;
- `tests/parite_fuzz.py` : `before_p8` (`--avant-p8`), inclus dans `before_p7`, donc dans tous les `before_*`
  antérieurs ; `P8_CODES` ; `compare_traces(…, only={"p8"})` et `--comparer … --seul-p8`.

Pourquoi un tour déjà résolu ne change pas (NBL-D55, NBL-D169) : quand le profil ne lève pas, chaque cible a un seul
tireur, aucune n’est vidée, aucune n’est en fuite hors des sauts directs déjà admis, aucune flotte n’est vide et
aucune embuscade ne vide sa victime ; chaînes, D11 (une seule puissance, un seul arrondi), destruction admise, défense
de fuite et D12 donnent alors le même calcul, dans le même ordre d’évènements. Le format publié ne change pas : les
motifs sont des issues du champ `outcomes`, publiées sans motif (`OwnOutcome`), et les évènements nouveaux sont de
types existants. Aucun nouveau profil n’est créé : le précédent de NBL-D114 suppose un tour résolu qui change.

### Mesures

Mêmes graines que P1 à P7 : 1 000 galaxies par profil, tours 4 et 6 avec ordres, 5 et 7 sans ordre. La référence est
`main` (`214d23c`), c’est-à-dire après P7. Une cellule donne référence → candidat ; « · » vaut zéro.

| Profil | Refus de `P8_CODES` | Refus dus aux ordres | Tours résolus |
|---|---|---|---|
| `trajet-ordinaire/1` | 116 → · | 254 (14 %) → 143 (7 %) | 3242 → 3592 |
| `fin-pilote-sans-tresors/1` (v1) | 123 → · | 242 (13 %) → 129 (7 %) | 3272 → 3642 |
| `capture-ordinaire/1` | 119 → · | 178 (9 %) → 62 (3 %) | 3472 → 3820 |
| `pilote-ordinaire/3` | 75 → · | 143 (7 %) → 72 (4 %) | 3550 → 3794 |
| `mines-conventions/1` | 94 → · | 156 (8 %) → 67 (3 %) | 3518 → 3818 |
| `pilote-ordinaire/4` | 85 → · | 140 (7 %) → 56 (3 %) | 3580 → 3844 |
| `pilote-ordinaire/5` | 38 → · | 139 (7 %) → 104 (5 %) | 3580 → 3704 |
| `mines-population-locale/1` | 34 → · | 147 (8 %) → 117 (6 %) | 3552 → 3648 |
| `pilote-ordinaire/6` (v6) | 32 → · | 146 (8 %) → 117 (6 %) | 3550 → 3646 |
| `pilote-ordinaire/7` (v7) | 34 → · | 137 (7 %) → 106 (5 %) | 3574 → 3684 |
| `neutralisation-mines/1` | 38 → · | 149 (8 %) → 113 (6 %) | 3544 → 3670 |
| `rapport-chargements-mp/1` | 35 → · | 137 (7 %) → 108 (6 %) | 3570 → 3672 |
| `tresors-web/1` | 31 → · | 139 (7 %) → 111 (6 %) | 3570 → 3674 |
| `tresors-traversee-trou-noir/1` | 54 → · | 161 (8 %) → 115 (6 %) | 3510 → 3656 |
| `chargements-mp-concurrents/1` | 36 → · | 146 (8 %) → 115 (6 %) | 3566 → 3668 |
| **Total** | **944 → 0** | **2 414 → 1 535** | **52 650 → 55 532** |

Après P8, les refus dus aux ordres des profils lançables sont `interaction_en_trajet` (767), `surpopulation_et_mine`
(530), `surpopulation_a_l_arrivee` (226) et quelques autres (12) ; plus aucun code du combat. Aucun refus d’ouverture ni
automatique dans ces profils, avant comme après.

Devenir des 944 refus : 910 tours se résolvent (879 galaxies jusqu’au tour 7 ; 31 s’arrêtent plus loin, sur
`interaction_en_trajet` 11, `surpopulation_a_l_arrivee` 10, `surpopulation_et_mine` 10) ; 34 s’arrêtent au même tour sur
un autre refus que le combat masquait (`interaction_en_trajet` 33, `embuscade_multiple_ou_neutre` 1).

Dans les 85 autres profils lançables par le fuzz (150 galaxies ; 9 autres refusent l’ouverture, 1 350 galaxies avant
comme après), les codes de P8 levaient 726 fois et ne lèvent plus : 705 tours se résolvent, 21 s’arrêtent au même tour
sur `interaction_en_trajet` ; refus dus aux ordres 1 856 → 1 170, tours résolus 39 956 → 42 184. Dans la variante à
Pirate (300 galaxies), 53 → 0 : 48 se résolvent, 5 s’arrêtent sur `interaction_en_trajet` ; tours résolus 4 178 → 4 350.

Sans ordre (`--sans-ordre=5`, 300 galaxies) : aucun refus d’ouverture ; seul `fin_de_partie` apparaît, plus souvent
(1 251 → 1 357), parce que plus de galaxies atteignent le dernier tour.

### Fuzz différentiel contre `main`

Moteur `main` (`214d23c`) et candidat dans des processus séparés, mêmes graines. `--comparer … --seul-p8` exige que
chaque tour résolu de la référence le reste à l’identique, et qu’un refus de la référence hors de `P8_CODES` reste le
même.

| Variante | Galaxies | Tours résolus, référence → candidat | Refus P8 de la référence, changés, résolus | Tour résolu ou autre refus changé |
|---|---|---|---|---|
| Empereurs, `parite_fuzz.py 300 --traces` (12 profils) | 3 600 | 12 612 → 13 380 | 246, 246, 239 | 0 |
| Empereurs, 15 profils lançables, 1 000 galaxies | 15 000 | 52 650 → 55 532 | 944, 944, 910 | 0 |
| Empereurs, 85 autres profils, 150 galaxies | 12 750 | 39 956 → 42 184 | 726, 726, 705 | 0 |
| Pirate, 4 profils, 300 galaxies | 1 200 | 4 178 → 4 350 | 53, 53, 48 | 0 |
| Empereurs, 15 profils lançables, 300 galaxies | 4 500 | 15 788 → 16 658 | 278, 278, 269 | 0 |
| Idem, `--sans-ordre=5` (tours 8 à 12 sans ordre) | 4 500 | 33 427 → 35 511 | 278, 278, 269 | 0 |

Les traces du candidat sous `--avant-p8` sont identiques à celles de `main` : octet pour octet pour les 300 galaxies
des 12 profils et pour les deux variantes à 300 galaxies des 15 profils lançables, à l’égalité JSON près pour les trois
autres variantes.

Le tir sur une enveloppe compté comme agression (NBL-D164) ne change que des tours qui levaient sur `main` : le tableau
est le même avant et après ce choix. Il change le contenu de 5 tours résolus sur les 15 000 galaxies des 15 profils
lançables, tous dans des galaxies que `main` arrêtait sur un code de `P8_CODES` (riposte conditionnelle du propriétaire
visé), sans changer aucun statut ; aucune trace des 85 autres profils ni de la variante à Pirate ne change.

```sh
git worktree add --detach /tmp/wt-main-ref main
PYTHONPATH=/tmp/wt-main-ref/src:tests python3 tests/parite_fuzz.py 300 --traces > main.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces > candidat.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py --comparer main.json candidat.json --seul-p8
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces --avant-p8 | cmp - main.json
```

Différentiel des modules de test : les tests de `main` ont été joués avec la source de `main` puis avec celle du
candidat, un crochet consignant chaque appel de `resolve_turn` (empreinte de l’état et du lot, tirages, résultat). Des
78 253 appels que `main` résout et que le candidat rejoue, 78 233 donnent le même résultat aux mêmes tirages. Les 20
autres viennent du fuzz de `JihadOverkillTests`, pas d’un tour résolu qui changerait : le test tire ses galaxies d’un
`rng` partagé et joue chacune sous sa propre graine (`outcome(state, batch, seed)`). Après une galaxie que `main`
arrêtait sur un code de P8 et que le candidat poursuit, le `rng` se décale ; un même état et un même lot reviennent
alors sous la graine d’une autre galaxie, donc avec d’autres tirages. Les 478
levées qui changent sont toutes des codes de `P8_CODES` (`combat_flotte_detruite` 196, `combat_flotte_vide` 148,
`fuite_combat` 46, `fuite_flotte_detruite` 33, autres 55). Les 30 échecs et l’erreur des tests de `main` avec le candidat
sont les oracles qui attendaient ces levées (voir les tests ajustés).

### Garde du dépôt du Robotron et NBL-D70

La garde (`src/nebula/_combat_guard.py`) et celle du Jihad ne sont pas touchées. Elles refusent toujours au pire cas le
tir qui peut vider sa cible (`tir_destruction_complete_hors_tranche`), le tir sur une enveloppe publiée
(`combat_flotte_vide_hors_tranche`) et la répartition mixte incertaine (`repartition_protections_mixtes_hors_tranche`,
NBL-D155). La base ne lève plus dans ces cas : ces refus deviennent excessifs, sans risque pour l’invariant de NBL-D70,
puisque P8 n’ajoute aucune levée.

### Point de reprise

`_valid_result_combat_fallback`, appelée par `_restore_turn` après le recalcul du budget, recalcule ce qui est
nouveau : sur les flottes de la phase qui précède le cadre « 14 », chaque ordre de tir dont la flotte tireuse est vide
porte `flotte_vide`, sinon chaque ordre dont la cible est vide porte `cible_vide`, et aucun autre ordre de tir ne porte
ces motifs. Un tir sans effet ne publie ni `tir_flotte` ni perte de son fait (évènement `perte_*` sur sa cible au nom
du tireur) ; la cible d’un tir `cible_vide` ne subit aucune perte de combat (`perte_*_combat`, `tir_concentre`) et
reste vide au cadre « 14 ». Les trajets arrêtés ne sont pas lus dans les motifs, mais déduits des évènements : une
flotte qui subit une `embuscade` et dont les vaisseaux du cadre d’avant « 14 », moins ses `perte_vc_*` et `perte_vt_*`
de combat et d’embuscade, tombent à zéro a un trajet arrêté. Ce trajet doit porter une seule issue, non appliquée,
`flotte_vide`, ne publier aucun `saut_trajet` après l’embuscade et finir vide, au cadre « 14 », sur le monde de
l’embuscade. Hors de `combat_fallback_supported`, aucun de ces cas n’est admis. Mesure : 300 galaxies des 15 profils,
15 788 résultats sans P8 et 16 658 avec P8 passent tous le recalcul ; 117 tirs sans effet et 15 trajets arrêtés chez
le candidat. Parties durables (4 galaxies par profil des 97 profils dotés du tir, deux tours avec ordres et un sans) :
les 248 parties créées avec `main` et les 248 créées avec le candidat se rouvrent, se restaurent et se rejouent avec le
candidat (666 et 696 tours) ; les 12 parties que `main` arrêtait sur un code de P8 se résolvent avec le candidat
(dont 6 `combat_flotte_vide` et 1 `embuscade_flotte_detruite`) et leur point de reprise se restaure.

### Preuves

[Tests](../../tests/partie/test_parite_depot_resolution.py) ; chaque cas lève sous `before_p8` :

- `P8CombatTests` : dans v1, la flotte vidée reste en orbite comme enveloppe ; un saut direct fuit (CD 1/2) là où le
  profil n’avait pas de fuite ; une fuite vidée ne part pas ; plusieurs tirs suivent les chaînes et D11 (un seul
  arrondi) ; dans `mines-conventions/1`, les protections mixtes suivent D12 ;
- `P8EmptyFleetTests` : le tir sur une enveloppe publiée est sans effet (`cible_vide`) et le dépôt l’accepte avec la
  condition `cible_vide_au_rapport` ; une enveloppe qui reçoit des VC au poids 11 est touchée comme avant ; le tir sur
  une enveloppe est une agression qui déclenche le tir conditionnel du propriétaire visé ; une flotte tireuse vide ne
  le déclenche pas ; un tireur vidé par ses propres transferts est sans effet (`flotte_vide`) ;
- `P8FleeTests` : un trajet fuit depuis son monde de départ ; une cible en fuite sous plusieurs tirs garde sa défense
  de fuite ;
- `P8TraversalTests` : un trajet par un monde dont les protections sont détruites passe ; s’il en reste, il lève
  `interaction_en_trajet_hors_tranche` ;
- `P8AmbushTests` : dans v7, une flotte vidée par une embuscade reste sur le monde de l’embuscade, et l’enveloppe est
  prise à la capture ;
- `P8ProtectionConcentrationTests` : deux joueurs sur les mêmes protections (un arrondi, parts au prorata) ; le dépôt
  refuse toujours deux tirs du même auteur ;
- `P8ProfilesTests` : `combat_fallback_supported` vaut `duel_supported` dans tous les profils nommés ;
- `P8CheckpointTests` : partie durable dans v7, reprise SQLite (recalcul), dossier de rejeu d’arbitrage identique ; un
  motif changé est refusé (`point_de_reprise_incoherent`) ; un trajet arrêté déplacé est refusé ; un trajet arrêté
  déclaré appliqué, sans motif, avec la flotte déplacée et un saut de plus, est reconnu par ses évènements et refusé ;
  des pertes ou un `tir_flotte` ajoutés à un tir sans effet sont refusés ; hors de la règle, aucun cas n’est admis ;
- `P8FuzzTests` : 150 galaxies de v1, v7 et `rapport-chargements-mp/1`, sans puis avec P8 : aucun tour résolu ni
  autre refus ne change, chaque refus de `P8_CODES` change et aucun ne subsiste.

Tests ajustés, intention conservée : les oracles qui attendaient une levée du combat vérifient la levée sous
`before_p8`, puis l’issue de la règle (`test_ambush_turn`, `test_combat_chains_turn`, `test_combat_tour`,
`test_concentrated_fire_turn`, `test_flee_turn`, `test_fleet_destruction_turn`, `test_route_turn`,
`test_mixed_protections_turn`, `test_protection_fire_turn`) ; dans les tests du Robotron et du Missionnaire, le refus
de la garde au dépôt est inchangé, la levée est vérifiée sous `before_p8`, puis le tour se résout. Dans
`test_protection_fire_turn`, la traversée d’un monde visé lève désormais `interaction_en_trajet_hors_tranche` quand des
protections restent. Le fuzz de `test_robotron_destructions` ignore les pertes communes, sans tireur. Le fuzz de P7
joue son candidat sous `before_p8`.

### Limites de P8

- **Gardes devenues excessives** : celles du Robotron et du Jihad refusaient encore la destruction possible, le tir sur
  une enveloppe publiée et la répartition mixte incertaine (voir plus haut). *Levé par le lot G* (NBL-D191, voir
  [G — gardes relâchées](#g--gardes-relâchées)).
- **Double annonce cosmétique** : dans les profils du Robotron et du Jihad, un tir sur une enveloppe publiée reçoit à la
  fois la condition `cible_vide_au_rapport` de l’aperçu et le refus de la garde (`combat_flotte_vide_hors_tranche`).
  Le refus l’emporte, le lot est refusé ; la condition, qui annonce un tir sans effet, y est sans objet. *Levé par le
  lot G* : le refus n’est plus rendu, seule la condition reste.
- **Deux tirs du même auteur sur les mêmes protections** : le dépôt les refuse toujours
  (`tirs_concentres_protections_hors_tranche`), alors que la résolution sait les additionner (NBL-D168). Refus sûr,
  désormais excessif ; l’auteur peut réunir ses flottes. *Lot G* (NBL-D192) : relâché dans les profils de la garde et
  du Jihad ; gardé ailleurs.
- **Points du Robotron d’une perte commune** : dans `robotron-destructions/1`, la perte d’une flotte sous plusieurs
  tirs (D11) est commune, sans tireur ; comme NBL-D67 ne compte que les tirs isolés, elle ne rapporte pas de points au
  Robotron. *Réglé par le lot Q* (NBL-D220) : parts de NBL-D68 et VI ou VP de NBL-D69, comme dans `robotron-combat/1`.
- **Trésor en embuscade** : une flotte qui porte un trésor et subit une embuscade reste refusée
  (`contenant_de_tresor_non_statique`) ; le fuzz n’en tire pas. *Levé par le lot Q, bloc D (NBL-D247).*
- **Refus démasqués** : `interaction_en_trajet` (trajets croisés, protections restantes après un tir) et la
  surpopulation à l’arrivée, information cachée, sont désormais les seuls refus dus aux ordres des profils lançables ;
  ils demandent une règle (hors de P8).
- **Point de reprise** : comme NBL-D162, le recalcul fait confiance aux cadres de phase stockés (flottes d’avant le
  poids 14, évènement `embuscade`). Il ne recalcule ni le combat, ni les embuscades, ni le déclenchement des tirs
  conditionnels (par exemple la riposte à un tir sur une enveloppe, NBL-D164) : une contrefaçon qui efface ces
  évènements de façon cohérente passe encore, comme sur `main`. Le lot « Reprise croisée » recoupe en plus les
  chiffres des rapports publiés stockés avec le résultat (NBL-D186), sans reprojection ; il ne recalcule toujours
  ni le combat ni les cadres.

## G — gardes relâchées

Lot G, [NBL-D191](decisions-des-lots.md#nbl-d191--lot-g--garde-du-combat-relâchée-destruction-complète-cible-vide-répartition-mixte-acceptée-le-17-décembre-2026)
à [NBL-D197](decisions-des-lots.md#nbl-d197--lot-g--correction-sur-place-mesures-et-limites-acceptée-le-17-décembre-2026).
Depuis P1 à P8, la base résout plusieurs situations que les gardes du dépôt du Robotron (NBL-D70) et du Jihad
(NBL-D63, NBL-D134) refusaient encore. Le lot G ne change que le dépôt, sur place : aucun fichier de la résolution
n’est touché, aucun tour résolu, aucun format publié ni aucun rejeu ne change. Chaque relâchement retire un refus :
tout lot accepté sur `main` l’est encore.

| Code | Décision | Changement |
|---|---|---|
| `tir_destruction_complete_hors_tranche`, `tir_en_jihad_destruction_complete_hors_tranche` (Robotron, Jihad, C5) | NBL-D191 | supprimé là où `combat_fallback_supported` |
| `combat_flotte_vide_hors_tranche`, `repartition_protections_mixtes_hors_tranche` | NBL-D191 | supprimé (NBL-D164, D12) |
| `tirs_concentres_protections_hors_tranche` | NBL-D192 | supprimé dans les profils de la garde et du Jihad |
| `budget_sous_blocage_hors_tranche` | NBL-D193 | resserré : seulement si un autre ordre du lot dépend de la dépense |
| `deplacement_flotte_videe_hors_tranche` | NBL-D194 | supprimé sous la capture complète |
| `capture_en_orbite_hors_tranche` (monde industriel, tir sur un monde, mise en guerre) | NBL-D195 | resserré : seulement une levée de la capture |
| `main_d_oeuvre_miniere_hors_tranche` | NBL-D196 | resserré : mine robotisée, ou touchée par un ordre de robots |

### Mesure

`tests/gardes_mesure.py` tire des galaxies en milieu de partie (générateurs de `robotron_mi_partie.py` pour les onze
profils de la garde, `robotron-combat/1` à `robotron-tirs/1` et `cargaison-populations/1` à `/3` ; fuzz du Jihad, de
C5 et des martyrs pour `missionnaire-jihad/1`, `missionnaire-cargaison/1`, `missionnaire-tirs/1`). Chaque lot est
redéposé sans ses ordres refusés pour un autre motif, jusqu’à ne garder que des refus de garde ; chaque code est
contourné seul (avec, s’il le faut, les gardes qu’il masquait), puis le sous-lot est résolu seul et 3 tours sans
ordre. Les lots acceptés sont aussi résolus seuls (invariant NBL-D70). « Levées » : réelles / dues à un monde non
observé.

Graine 11, 60 parties par profil du Robotron et 240 galaxies par profil du Missionnaire, `main` (`26f50a1`) puis la
branche :

| code | refus avant | excessifs avant | levées avant (réelles/non obs.) | refus après | excessifs après | levées après |
|---|---|---|---|---|---|---|
| (lots acceptés) | acceptés 13380 | | 0/134 | acceptés 14264 | | 0/144 |
| tir_destruction_complete_hors_tranche | 3006 | 3000 | 0/2 | 0 | 0 | 0/0 |
| tir_en_jihad_destruction_complete_hors_tranche | 1168 | 1168 | 0/0 | 0 | 0 | 0/0 |
| combat_flotte_vide_hors_tranche | 1 | 1 | 0/0 | 0 | 0 | 0/0 |
| repartition_protections_mixtes_hors_tranche | 20 | 19 | 0/1 | 0 | 0 | 0/0 |
| tirs_concentres_protections_hors_tranche | 88 | 81 | 0/0 | 0 | 0 | 0/0 |
| budget_sous_blocage_hors_tranche | 43 | 41 | 0/0 | 30 | 26 | 0/0 |
| capture_en_orbite_hors_tranche | 21 | 20 | 0/1 | 0 | 0 | 0/0 |
| deplacement_flotte_videe_hors_tranche | 25 | 24 | 0/1 | 0 | 0 | 0/0 |
| main_d_oeuvre_miniere_hors_tranche | 153 | 133 | 18/0 | 139 | 109 | 20/2 |
| ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche | 0 | 0 | 0/0 | 1 | 1 | 0/0 |
| quantite_chargement_mp_hors_tranche | 136 | 96 | 26/3 | 131 | 101 | 22/1 |
| conflit_chargement_mp_hors_tranche | 282 | 151 | 109/2 | 353 | 201 | 117/7 |
| arrivee_en_guerre_monde_non_observe_hors_tranche | 593 | 518 | 0/35 | 589 | 518 | 0/41 |
| vc_de_bombe_insuffisants | 380 | 344 | 8/6 | 344 | 315 | 6/6 |
| bombe_cargaison_hors_tranche | 241 | 153 | 70/2 | 220 | 134 | 72/3 |
| attaque_robots_cargaison_hors_tranche | 207 | 42 | 161/1 | 222 | 40 | 174/0 |

Codes gardés, pour comparaison : leurs refus contournés lèvent vraiment (cargaison et flotte vidée de l’attaque de
robots et de la bombe, quantités de MP de P6) ou relèvent de l’information cachée (monde non observé).

Simulation massive (branche) :

- **NBL-D70, mi-partie** (`robotron_mi_partie.py`, graines 21 et 22, 150 parties par mode, 5 à 10 tours d’amorce puis
  5 tours d’ordres, chaque lot accepté résolu seul puis 3 tours sans ordre) : 3 300 parties des onze profils de la
  garde, 55 227 lots acceptés, **0 levée « SEUL »**, 0 information cachée de cargaison, 777 levées par un monde non
  observé (classe inchangée), aucun rejeu différent, aucune fuite, aucune partie arrêtée.
- **Mesure des gardes** (`gardes_mesure.py tout 12 120`) : 2 760 galaxies (1 320 du Robotron, 1 440 du Missionnaire),
  8 160 tours mesurés, 28 551 lots acceptés, **0 levée réelle** (266 par un monde non observé), aucun code relâché
  rendu, 11 160 flottes vidées par un tir accepté et résolues.
- **Fuzz différentiel** (`parite_fuzz.py 300 --traces` et `200 --traces --pirates`, `main` `26f50a1` et la branche dans
  des processus séparés) : 3 600 + 800 galaxies, traces identiques octet pour octet (13 380 + 2 902 tours résolus,
  aucun changé). Les profils de `parite_fuzz.py` ne passent pas par les gardes relâchées : le différentiel montre que
  la résolution et les dépôts hors garde sont inchangés.

Rejouer :

```sh
PYTHONPATH=src:tests python3 tests/gardes_mesure.py tout 11 60 --profils
PYTHONPATH=<src de main>:tests python3 tests/gardes_mesure.py tout 11 60 --profils   # colonne « avant »
PYTHONPATH=src:tests python3 tests/robotron_mi_partie.py 21 150 -1 5 <mode>         # NBL-D70, par mode
PYTHONPATH=<src de main>:<tests de main> python3 <tests de main>/parite_fuzz.py 300 --traces > ref.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces > cand.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py --comparer ref.json cand.json
```

### Limites de G

- **Budget sous blocage** : resserré, pas supprimé. Un ordre qui consomme la production refusée au poids 1 lève
  (`vi_de_conversion_insuffisants`, `monde_vide_apres_transformation_hors_tranche`, trouvés par le fuzz du lot) ;
  le critère de dépendance est large (tout autre ordre sur le monde, sur une flotte de son orbite ou renforcée,
  toute émigration ou recherche payée par le monde bloqué), d’où des refus encore excessifs.  *Resserré encore par le lot Q, bloc E* (NBL-D261) : les autres flottes de l’orbite ne dépendent plus.
- **Main-d’œuvre d’une mine robotisée** : gardée (invariant NBL-D76 vérifié par la base) ; contournée, elle lève
  (`mine_robotisee_main_d_oeuvre_hors_tranche`), mais reste aussi souvent excessive. *Laissée par le lot Q, bloc E* (Q32, NBL-D250).
- **Tirs concentrés hors de la garde** : les profils sans l’invariant NBL-D70 (dont v1, v6, v7,
  `rapport-chargements-mp/1`, `missionnaire-penalites/1` et antérieurs) gardent le refus, sûr mais excessif depuis
  NBL-D168 ; le relâcher changerait les dépôts des profils lançables (différentiel à expliquer, hors du temps du lot).
  *Relâché par le lot Q, bloc E* (Q29, NBL-D254) : refus limité aux profils sans `combat_fallback_supported`.
- **Bornes de P6** (NBL-D157 chargement de MP, NBL-D158 surpopulation certaine, NBL-D161) : non traitées. Mesurées
  au dépôt de la garde (`quantite_chargement_mp_hors_tranche`, `conflit_chargement_mp_hors_tranche`), elles sont en
  partie excessives mais lèvent souvent quand on les contourne ; un resserrement demande d’isoler les sous-cas qui
  lèvent, profil lançable par profil lançable.
  *Lot Q, bloc E* (Q27, NBL-D260) : hors garde, aucun refus excessif mesuré ; dans la garde, seuls les conflits de
  chargement explicites dans la place et le stock au plus bas sont relâchés.
- **NBL-D144** (`ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche`) : un seul refus mesuré, excessif ;
  non relâché (échantillon trop petit). *Resserré par le lot Q, bloc E* (Q28, NBL-D259 ; famille `dxr` :
  806 → 508 refus). **NBL-D102** : les refus de capture de la bombe étaient déjà levés par P3.
  **NBL-D152** : la garde de capture des tirs sur un monde est relâchée avec NBL-D195.
- **Arrivée en guerre dans un monde non observé** : souvent excessive dans la mesure, mais l’issue dépend de l’état
  non observé (information cachée) ; gardée.
- **Information cachée, un cas nouveau** : les ordres des autres joueurs (tirs concentrés de plusieurs joueurs,
  trajets croisés) et les mondes non observés restent des limites de la base. Le lot en rend un nouveau atteignable :
  un tir accepté d’un joueur qui vide la flotte d’une attaque de robots d’un autre joueur lève au tour combiné
  `attaque_robots_flotte_videe_hors_tranche` (11 cas sur 2 932 paires de lots acceptés en orbite disputée, revue
  du lot ; voir NBL-D191). Le tir sur les protections d’un joueur et sur les populations d’un autre
  (`tir_monde_et_protections_hors_tranche`) existait déjà sur un monde sans industrie ; NBL-D195 le rend aussi
  atteignable sur un monde industriel. Correction de la base à prévoir dans un lot suivant. *Réglé par le lot H*
  (NBL-D198, NBL-D199) : voir [H — tours combinés](#h--tours-combinés).

## H — tours combinés

Lot H, [NBL-D198](../decisions/combat.md#nbl-d198--lot-h--attaque-de-robots-dune-flotte-vidée-par-les-tirs-sans-effet-acceptée-le-17-décembre-2026)
à [NBL-D200](decisions-des-lots.md#nbl-d200--lot-h--correction-sur-place-point-de-reprise-et-mesures-des-tours-combinés-acceptée-le-17-décembre-2026).
NBL-D70 garantit qu’un lot accepté ne fait pas lever la résolution s’il est résolu seul ; la combinaison des lots
acceptés de plusieurs joueurs pouvait encore lever (information cachée admise par NBL-D70). Le lot H mesure ces
levées et fait résoudre par la base les deux classes les plus fréquentes, sur place (NBL-D55) :

| Classe (code levé au tour combiné) | Règle | Décision |
|---|---|---|
| `attaque_robots_flotte_videe_hors_tranche` : un tir d’autrui vide la flotte d’une attaque de robots | l’attaque ne lance aucun robot, issue non appliquée `flotte_vide` | NBL-D198 |
| `tir_monde_et_protections_hors_tranche` : un joueur tire sur les protections, un autre sur les populations ou les industries | protections d’abord (§ VIII.1 p. 47, phase 1), puis le tir sur le monde sur les VP ou VI restants | NBL-D199 |

### Mesure

`tests/tours_combines_mesure.py`. Familles : `scenes` (orbite disputée, générateur de la revue de G ; deux ou trois
joueurs de l’orbite déposent chacun un lot, rejoué au dépôt réel jusqu’à l’acceptation ; un lot qui lève seul ou dans
les 3 tours sans ordre suivants est écarté ; chaque paire et le triplet sont résolus ensemble), `martyrs`
(`missionnaire-tirs/1`, tir sur les protections d’un joueur et tir sur le monde d’un autre, avec convertis) et
`parties` (mi-partie des onze modes de `robotron_mi_partie.py`, tous les lots acceptés ensemble puis chaque paire).
Tours combinés levés, `main` (`6071684`) puis la branche, mêmes lots (dépôt inchangé) :

| Code | scènes Robotron (graine 7, 4 × 3 000 scènes, 8 672 tours) avant → après | scènes `cargaison-populations/1` à `/3` (graine 7, 3 × 3 000, 6 232 tours) | `martyrs` (graine 9, 1 500 galaxies, 1 317 tours) | `parties` (graine 21, 60 par mode, 13 136 tours) |
|---|---|---|---|---|
| `attaque_robots_flotte_videe_hors_tranche` | 64 → **0** | 67 → **0** | — | 0 → 0 |
| `tir_monde_et_protections_hors_tranche` | 25 → **0** | 0 → 0 | 1 317 → **0** | 0 → 0 |
| `attaques_robots_concurrentes_hors_tranche` (NBL-D86) | 18 → 18 | 25 → 25 | — | 0 → 0 |
| `emigrations_robots_concurrentes_hors_tranche` (NBL-D93) | 3 → 3 | 0 → 0 | — | 0 → 0 |
| `interaction_en_trajet_hors_tranche` | 0 → 0 | 0 → 0 | — | 82 → 82 |

Par profil des scènes (avant) : `attaque_robots_flotte_videe_hors_tranche` 30 (`robotron-attaque/1`), 14
(`robotron-cargaison/1`), 20 (`robotron-tirs/1`), 16, 22, 29 (`cargaison-populations/1` à `/3`) ; aucun dans
`robotron-combat/1`, sans attaque de robots. Les générateurs de mi-partie ne produisent pas ces combinaisons ; la
levée combinée la plus fréquente y est `interaction_en_trajet_hors_tranche` (trajets croisés, inchangée). Les
profils lançables de `parite_fuzz.py` n’ont ni attaque de robots ni tir sur un monde : aucun de leurs refus « dus aux
ordres » n’est d’une classe de H.

**Différentiel** (processus séparés, `main` puis la branche) : `tours_combines_mesure.py --comparer` sur les trois
familles de traces : 8 583 + 6 165 tours combinés résolus identiques, 0 écart interdit ; seuls changent les 89 + 67
+ 1 317 tours qui levaient une classe de H, désormais résolus. `parite_fuzz.py 300 --traces` et
`150 --pirates --traces` : fichiers identiques octet pour octet (3 600 + 600 galaxies, 13 380 + 2 172 tours résolus).
Mi-partie (`parties`, graine 21) : compteurs identiques sur `main` et la branche ; les 106 lots qui lèvent seuls y
sont les mêmes (codes `interaction_en_trajet_hors_tranche` et `traversee_trou_noir_hors_tranche` sur un
échantillon : information cachée de NBL-D70, inchangée par H).

**Reprise** : chaque tour nouvellement résolu passe par un cycle réel (dépôts des joueurs, clôture, résolution,
publication) puis `_checkpoint.capture` et `restore` : 89 + 67 + 1 317 reprises exactes, 0 échec.

**Simulation massive** (branche, graine 8, 7 × 4 000 scènes ; graine 22 en mi-partie) : 20 012 tours combinés de
scènes, 0 levée des classes de H, 190 tours où joue une règle de H, 190 reprises exactes ; restent 56
`attaques_robots_concurrentes_hors_tranche`, 4 `emigrations_robots_concurrentes_hors_tranche`, 3
`emigration_robots_et_populations_hors_tranche`. Mi-partie : 13 039 tours combinés, seules 76
`interaction_en_trajet_hors_tranche`.

Rejouer :

```sh
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes 7 3000                  # compteurs et reprises
PYTHONPATH=<src de main>:tests python3 tests/tours_combines_mesure.py scenes 7 3000 --traces > ref.json
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes 7 3000 --traces > cand.json
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py --comparer ref.json cand.json
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py martyrs 9 1500 [--traces]
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py parties 21 60
```

### Limites de H

- **Attaques de robots concurrentes** (`attaques_robots_concurrentes_hors_tranche`, NBL-D86) : désormais la première
  levée combinée des scènes (43 sur 14 904 tours, graine 7). R02 § VI.5.1 ne règle que le duel d’un attaquant contre
  les robots du monde ; l’ordre entre deux attaquants et les populations n’est pas tranché. *Réglée par le lot I*
  (NBL-D201, [I — concurrences](#i--concurrences)).
- **Émigrations de robots concurrentes**, ou robots et populations vers un même monde (NBL-D93) : rares (3 à 7).
  Non traitées.
- **Trajets croisés** (`interaction_en_trajet_hors_tranche`) : première levée combinée en mi-partie (82 sur
  13 136) ; hors des profils où P8 et NBL-D165 la résolvent. Non traitée.
- **Flotte vidée de ses VT après avoir transformé tous ses VC** : elle lance ses robots et lève toujours
  `attaque_robots_flotte_videe_hors_tranche` ; aucun cas dans la mesure.
- **Attaque sans robot d’une flotte non vide** (tous les VC à transformer détruits) : issue appliquée avec un
  `attaque_robots` de 0. *Réglée par le lot Q* (NBL-D222) : non appliquée, `vc_d_attaque_insuffisants`.
- **Point de reprise** : le plan des tirs sur un monde lit les pertes publiées des tirs sur les protections, sans
  refaire leur calcul (même limite que NBL-D162).
- Les scènes sont des orbites tirées au hasard, non toutes atteignables en partie ; la chaîne du Jihad
  (`missionnaire-jihad/1`, `missionnaire-cargaison/1`) n’a ni attaque de robots ni tir sur un monde et n’est pas
  mesurée par H.

## I — concurrences

Lot I ([NBL-D201](../decisions/README.md), [NBL-D202](../decisions/README.md)) : la classe la plus fréquente des tours combinés qui
levaient encore après H, deux joueurs qui lancent des robots sur un même monde au même tour
(`attaques_robots_concurrentes_hors_tranche`, NBL-D86), est résolue par la base.

### Règle

Robots lancés après les tirs du poids 14 (NBL-D85), additionnés par joueur (NBL-D86) ; conflit A4 entre les forces
lancées (et les robots du propriétaire d’un monde robotisé) : la plus nombreuse garde sa force moins la somme des
autres, à égalité aucune. Monde robotisé : le vainqueur garde la différence et prend le monde, sans vainqueur le monde
devient neutre et vide. Monde humain ou vide : les survivants attaquent ensuite les populations comme une attaque
seule. R02 § VI.5.1 pp. 31–32, § VIII.1 p. 47 ; A4 (référence 2002). Lectures écartées (ordre fixe des attaques,
prorata des populations, populations comptées comme une force A4) : voir NBL-D201.

### Revue : condition et rejeu

Le conflit ne joue que sur un monde que rien n'a touché avant lui (`robot_clash_disturbed`, NBL-D201) : ni robots
changés aux poids précédents (robotisation, déchargement, émigration, capture), ni tir sur ses populations au poids 14 ;
sinon le tour lève encore `attaques_robots_concurrentes_hors_tranche`. Le point de reprise recalcule cette condition et
rejoue tout le conflit (pertes, prise, monde vidé, assaut des survivants, cadre « 14 », `robots`), NBL-D202. Mesure de
la revue (graine 7, 7 × 1 500 scènes, 7 544 tours combinés) : `main` 24 levées, branche 2 (les deux sur un monde
touché avant le conflit) ; 22 tours nouvellement résolus, 7 522 identiques, 0 écart interdit ; `scenes 7 400
--reprise-tous` : 1 961 reprises exactes, aucun `REPRISE_*`.

### Mesure

Même outil que H (`tests/tours_combines_mesure.py`, `CODES_I`). Tours combinés levés, `main` (`df22183`) puis la
branche, mêmes lots (dépôt inchangé) :

| Code | scènes (graine 7, 7 × 3 000 scènes, 14 904 tours) avant → après | `parties` (graine 21, 10 par mode, 2 221 tours) |
|---|---|---|
| `attaques_robots_concurrentes_hors_tranche` (NBL-D86) | 43 → **0** (avant la condition ; 24 → 2 après, graine 7, 1 500 scènes) | 0 → 0 |
| `emigrations_robots_concurrentes_hors_tranche` (NBL-D93) | 3 → 3 | 0 → 0 |
| `emigration_robots_et_populations_hors_tranche` (NBL-D93) | 0 → 0 | 0 → 0 |
| `interaction_en_trajet_hors_tranche` | 0 → 0 | 11 → 11 |

**Différentiel** (processus séparés, `main` puis la branche) : `tours_combines_mesure.py --comparer` sur les scènes :
14 861 tours identiques, 43 nouvellement résolus (tous levaient `attaques_robots_concurrentes_hors_tranche`),
0 écart interdit. `parite_fuzz.py 300 --traces` et `150 --pirates --traces` : fichiers identiques octet pour octet
(3 600 + 600 galaxies, 13 380 tours résolus). `parties 21 10` : compteurs identiques.

**Reprise** : chaque tour combiné où deux joueurs lancent des robots sur un même monde passe, comme les règles de H,
par un cycle réel puis `_checkpoint.capture` et `restore` : 199 reprises exactes (156 tours où joue une règle de H,
43 nouvellement résolus par I), 0 échec (graine 7).
Graine 8 (7 × 4 000 scènes, 20 012 tours combinés) : 0 `attaques_robots_concurrentes_hors_tranche` (56 avant
I d’après la mesure de H), 246 tours où joue une règle de H ou de I, 246 reprises exactes ; restent 4
`emigrations_robots_concurrentes_hors_tranche` et 3 `emigration_robots_et_populations_hors_tranche`.

**Contrefaçons refusées** (`point_de_reprise_incoherent`) : perte du conflit gonflée, pertes du conflit retirées
(monde humain et monde robotisé d’un tiers) ; `flotte_vide` posé avec `attaque_robots` retiré et `perte_vc_combat`
gonflé alors que le cadre « 14 » montre encore des VC (durcissement de la revue de H).

Rejouer :

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_attaques_concurrentes.py tests/test_tours_combines.py
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes 7 3000                  # compteurs et reprises
PYTHONPATH=<src de main>:tests python3 tests/tours_combines_mesure.py scenes 7 3000 --traces > ref.json
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes 7 3000 --traces > cand.json
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py --comparer ref.json cand.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces > fuzz.json                 # et --pirates 150
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py parties 21 10
```

### Limites de I

- **Émigrations de robots concurrentes** (`emigrations_robots_concurrentes_hors_tranche`, NBL-D93 ; 3 sur 14 904) et
  robots et populations vers un même monde (`emigration_robots_et_populations_hors_tranche`) : non traitées. Plusieurs
  chemins du poids 5 (émigration, déchargement de R8, contrôle du dépôt de `knowledge`) supposent un seul expéditeur
  de robots par monde ; la même règle A4 s’y appliquerait (robots d’abord, puis les survivants contre les
  populations émigrées), à faire dans un lot suivant.
- **Trajets croisés** (`interaction_en_trajet_hors_tranche`) : inchangé, première levée combinée en mi-partie.
- **Point de reprise** : la force d’un monde robotisé est lue au cadre d’avant « 14 » et l’ensemble robotisé dans
  l’instantané ; un tir sur les populations de ce monde, ou sa robotisation au poids 5, au même tour que deux attaques
  concurrentes, ferait refuser la reprise (aucun cas dans la mesure). Le combat des survivants contre les populations
  n’est contrôlé que par les contrôles de R5 et R8, comme une attaque seule.

## J — émigrations concurrentes

Lot J ([NBL-D203](../decisions/README.md), [NBL-D204](../decisions/README.md), [NBL-D205](../decisions/README.md)) : les deux classes du poids 5
qui levaient encore après I, robots de plusieurs joueurs arrivés sur un même monde
(`emigrations_robots_concurrentes_hors_tranche`, NBL-D93, NBL-D140) et robots et populations arrivés sur un même monde
(`emigration_robots_et_populations_hors_tranche`), sont résolues par la base sur un monde **neutre**. Les 7 cas de la
graine 8 (7 × 4 000 scènes) sont tous de ce type : N, neutre et vide, où M émigre des robots de M0 pendant que J ou E
y décharge des robots, ou que E ou P y décharge des non-convertis.

### Règle

Robots arrivés (émigrés et déchargés, additionnés par joueur) : conflit A4 entre les joueurs, comme au poids 14
(NBL-D201), puis les survivants du vainqueur comme une émigration seule (NBL-D203). Avec des populations arrivées :
populations d’abord (capture par émigration de § IV.2), puis les robots contre toute la population du monde, comme
une attaque de robots (§ VII.4 p. 44, NBL-D204). R02 § IV.2 p. 14, § VII.4 p. 44, § VIII.1 p. 46, § VI.5.1 p. 32 ;
lectures écartées (ordre fixe, prorata, populations comme force A4, robots d’abord) : voir NBL-D203 et NBL-D204.
Restent levés : monde possédé ou robotisé, un même joueur qui envoie robots et populations, convertis arrivés.

### Point de reprise

Le point de reprise rejoue le conflit du poids 5 de chaque monde concerné (pertes, capture par émigration, assaut,
cadre « 5 », tués attendus) et, comblant la lacune relevée par la revue du lot I, l’issue d’une attaque de robots
seule sur un monde non touché avant elle (prise, survivants, `robots`, monde vidé, populations tuées), NBL-D205.

### Mesure

Même outil que H et I (`tests/tours_combines_mesure.py`, `CODES_J` ; les tours où arrivent sur un même monde les
robots de plusieurs joueurs, ou des robots et des populations, passent aussi par la reprise). Mesures faites après les
dernières modifications du code, processus séparés, `main` (`3db230a`) puis la branche, mêmes lots (dépôt inchangé) :

| Code | graine 8, 7 × 4 000 scènes (20 012 tours) | graine 13, 7 × 3 000 scènes (15 051 tours) | `parties 21 10` |
|---|---|---|---|
| `emigrations_robots_concurrentes_hors_tranche` (NBL-D93) | 4 → **0** | 6 → **0** | 0 → 0 |
| `emigration_robots_et_populations_hors_tranche` (NBL-D93, NBL-D140) | 3 → **0** | 1 → **0** | 0 → 0 |
| `attaques_robots_concurrentes_hors_tranche` (NBL-D201, monde touché) | 0 → 0 | 1 → 1 | 0 → 0 |
| `interaction_en_trajet_hors_tranche` | 0 → 0 | 0 → 0 | 11 → 11 |

**Différentiel** (`--comparer`) : graine 8, 20 005 tours identiques, 7 nouvellement résolus, 0 écart interdit ;
graine 13, 15 044 identiques, 7 nouvellement résolus, 0 écart interdit. `parite_fuzz.py 300 --traces` (3 600
galaxies) et `300 --traces --pirates` (1 200) : fichiers identiques octet pour octet. `parties 21 10` : compteurs
identiques.

**Reprises** (`--reprise-tous`, aucun `REPRISE_*`) : 1 961 (graine 7, 400 scènes), 2 029 (graine 8, 400), 2 090
(graine 11, 400), 2 972 (graine 8, 4 000 scènes `cargaison`, dont les 7 tours nouvellement résolus) ; graine 13,
3 000 scènes `cargaison` : 20 reprises exactes des tours où joue une règle de H, I ou J.

**Contrefaçons refusées** (`point_de_reprise_incoherent`) : au poids 5, perte du conflit gonflée ou retirée, prise
retirée ou réattribuée, survivants changés, propriétaire du monde changé, populations tuées retirées, capture par
émigration réattribuée ; pour une attaque de robots seule (scripts de la revue du lot I), prise retirée ou réattribuée
(avec ou sans le monde), propriétaire inchangé, survivants modifiés, monde retiré de `robots`,
`monde_vide_apres_attaque` ou `populations_tuees` retirés.

Rejouer :

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_emigrations_concurrentes.py tests/test_tours_combines.py
mkdir -p /tmp/devJ/main && git archive main | tar -x -C /tmp/devJ/main
(cd /tmp/devJ/main && PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes 8 4000 --traces > ref.json)
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes 8 4000 --traces > cand.json
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py --comparer /tmp/devJ/main/ref.json cand.json
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes 8 400 --reprise-tous
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces > fuzz.json                 # et --pirates
```

### Limites de J

- Robots de plusieurs joueurs, ou robots et populations, vers un monde **possédé** ou robotisé (le propriétaire qui
  renforce son monde robotisé et un déchargeur déclaré qui y décharge) : toujours levés ; aucun cas mesuré.
- Le dépôt n’a pas changé : un lot ne contient que les ordres d’un joueur, et la garde NBL-D70 projette ce lot seul ;
  `knowledge` refuse toujours robots et populations d’un même joueur vers un même monde.
- Point de reprise : l’attaque de robots seule sur un monde touché avant elle n’est contrôlée que par R5 et R8 ; une
  contrefaçon du cadre d’un monde que l’attaque ne vise pas n’est pas recalculée par ce contrôle.
- Trajets croisés (`interaction_en_trajet_hors_tranche`) : non traités par J ; voir [K — trajets croisés](#k--trajets-croisés).

## K — trajets croisés

Lot K ([NBL-D206](../decisions/README.md), [NBL-D207](../decisions/README.md)) : `interaction_en_trajet_hors_tranche` était, après J, la
première levée due à la combinaison des lots de plusieurs joueurs (82 tours combinés sur `parties 21 60`, 11 sur
`parties 21 10`). Dans les profils de la garde NBL-D70, qui n’ont pas d’embuscade, un trajet levait dès qu’un monde
traversé recevait le mouvement d’une flotte d’un autre joueur, information que le dépôt ne peut pas connaître.

### Classement

`parties 21 60` sur `main` (82 levées), cause au monde traversé, lue sur l’état du poids 14 (outil de classement
hors dépôt, `transit_outside_slice` instrumenté) :

| Cause | Tours | Traitement |
|---|---|---|
| arrivée d’un saut (« F_f M_m ») d’un autre joueur | 42 | résolu (NBL-D206) |
| arrivée d’un trajet d’un autre joueur | 14 | résolu |
| traversée du même monde par le trajet d’un autre joueur | 4 | résolu |
| arrivées des deux sortes | 1 | résolu |
| VI ou VP d’un autre joueur construits au même tour sur le monde traversé | 20 | levée maintenue |
| protections construites et arrivées | 1 | levée maintenue |

Quatre graines (21 à 24, 15 parties par mode, `main`) : 66 arrivées sur 84 (79 %), 18 protections. Aucune flotte
tierce qui part du monde traversé ni protection restante après un tir.

### Règle

Une flotte qui arrive, part ou traverse a reçu un ordre exclusif et ne fait pas d’embuscade (R02 § VII.1.5 p. 40) ;
les mouvements du poids 14 sont simultanés (§ VIII p. 45, § VIII.1 p. 47). Le mouvement d’un autre joueur vers un monde
traversé, ou à travers lui, n’est donc pas une interaction : chaque trajet se résout comme seul. Lèvent toujours : une
flotte d’un autre camp présente sur le monde avant les déplacements, des protections d’un autre camp après les tirs.
Lectures écartées (embuscade ou combat de la flotte qui arrive, chronologie des sauts, publication des flottes de
passage) : NBL-D206. Hors des profils de la garde (`trajet-ordinaire/1` et sa chaîne, profils à embuscade,
Missionnaire), rien ne change.

### Point de reprise et dépôt

`_valid_crossed_routes` rejoue chaque trajet concerné et chacun des mouvements qui le croisent : sauts publiés égaux au
trajet, position au cadre « 14 », issue, flotte vidée par les tirs, et absence de flotte tierce présente au départ sur
le monde traversé (sinon le tour aurait levé), NBL-D207. Le dépôt est inchangé : ses refus de trajet portent sur des
flottes présentes et des protections publiées, qui lèvent toujours.

### Mesure

Mesures faites après les dernières modifications du code, processus séparés, `main` (`061107e`) puis la branche.
`parties … --traces` fait avancer chaque partie comme avant K (un tour où joue K compte comme une levée) : les deux
moteurs jouent les mêmes parties, comparées tour par tour ; la référence se lance avec le `src` de `main` et les
outils de la branche.

| Mesure | `main` | K | Différentiel (`--comparer`) |
|---|---|---|---|
| `parties 21 60` (13 136 tours combinés) | 82 | **21** | 13 075 identiques, 61 nouvellement résolus, 0 écart interdit |
| `parties 22 20` (4 277) | 25 | **11** | 4 263 identiques, 14 nouvellement résolus, 0 écart interdit |
| `parties 23 20` (4 321) | 17 | **6** | 4 310 identiques, 11 nouvellement résolus, 0 écart interdit |
| `parties 21 10` (2 221) | 11 | **2** | 2 212 identiques, 9 nouvellement résolus, 0 écart interdit |

`lot_seul_leve` (NBL-D70) identique en mode `--traces` (parties avançant comme avant K, donc mêmes tours des deux
côtés) : 106 (21 × 60), 47 (22 × 20), 12 (21 × 10). Restent, sur `parties 21 60`, les
21 levées des protections construites au même tour (classement refait sur la branche : 20 protections, 1 protections
et arrivées).

**Autres différentiels** : `scenes 8 1500 --traces` (7 393 tours, aucun trajet dans le générateur) : 7 393
identiques, 0 écart interdit. `parite_fuzz.py 300 --traces` (3 600 galaxies) et `300 --traces --pirates` : fichiers
identiques octet pour octet ; compteurs de `parite_fuzz.py 300` identiques.

**Reprises** (aucun `REPRISE_*`) : `parties … --traces --reprise`, chaque tour combiné où joue K passe par un cycle
réel ouvert sur les rapports publiés du tour précédent puis par le point de reprise : 61 (21 × 60), 14 (22 × 20), 11
(23 × 20), 9 (21 × 10), tous exacts. `scenes --reprise-tous` : 2 029 (graine 8, 400 scènes), 1 961 (graine 7, 400).

**Contrefaçons refusées** (`point_de_reprise_incoherent`) : saut retiré ou déplacé, trajet arrêté au monde traversé ou
arrivé ailleurs, arrivée de l’autre joueur déplacée, son déplacement retiré, flotte tierce ajoutée sur le monde
traversé.

Rejouer :

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_trajets_croises.py tests/test_tours_combines.py
mkdir -p /tmp/devK/main && git archive main | tar -x -C /tmp/devK/main
PYTHONPATH=/tmp/devK/main/src:tests python3 tests/tours_combines_mesure.py parties 21 60 --traces > ref.json
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py parties 21 60 --traces --reprise > cand.json
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py --comparer ref.json cand.json
```

### Limites de K

- Protections d’un autre joueur construites au même tour sur le monde traversé (21 sur 82) : l’embuscade des VI et VP
  n’existe dans aucun profil sans embuscade ; levée maintenue. *Levé par le lot Q, bloc D (NBL-D244)* : les
  protections d’un joueur embusquent (`plan_shield_ambushes`) ; seules celles d’un monde neutre lèvent encore.
- Flotte d’un autre camp présente sur le monde traversé avant les déplacements, même si elle part ou est en paix :
  levée maintenue (aucun cas combiné mesuré ; le dépôt refuse le cas publié, NBL-D156). *Levé en partie par le lot Q,
  bloc D (NBL-D246)* : vide, en paix, partie ou avec un ordre exclusif, elle n’interagit plus ; seule une flotte en
  guerre immobile sans ordre exclusif lève encore.
- Profils hors de la garde NBL-D70 : `parite_fuzz.py` (12 profils lançables, sans embuscade) compte 167 levées
  « dues aux ordres » de ce code sur 300 galaxies ; un classement instrumenté (levées de `transit_outside_slice` vues
  sur les mêmes 300 galaxies, 35) en attribue 34 au mouvement d’un autre joueur, comme ici, et 1 à des protections. Ces profils (`trajet-ordinaire/1`, `pilote-ordinaire/*`,
  `mines-conventions/1`, …) et les profils à embuscade (`plan_fleet_ambushes`) ne sont pas touchés :
  les y étendre demande un comparateur de `parite_fuzz.py` admettant ces tours. Levé en partie par L (ci-dessous).
- Le joueur dont la flotte arrive sur un monde traversé n’apprend pas le passage (R02 p. 40 le publie entre
  accolades) : format publié inchangé, comme pour une flotte en paix des profils à embuscade.
- Point de reprise : les protections du monde traversé ne sont pas recalculées (cadres publiés). *Levé par le lot Q,
  bloc B (NBL-D231).*


## L — trajets des profils lançables

Lot L ([NBL-D208](../decisions/README.md), [NBL-D209](../decisions/README.md), [NBL-D210](../decisions/README.md)) : K ne jouait que dans les
profils de la garde NBL-D70. Dans les profils lançables, `parite_fuzz.py 300` comptait 167 levées
`interaction_en_trajet_hors_tranche` dues aux ordres (110 avec `--pirates`), celles qui toucheront les vraies parties.

### Classement

Les 35 du classement de K ne voyaient que `transit_outside_slice`, appelé par les 6 profils sans embuscade ; les 6
profils à embuscade lèvent le même code dans `plan_fleet_ambushes` (132). Cause au monde traversé, `main`, par tour
(outil hors dépôt `/tmp/devL/outils/classer_fuzz.py`) :

| Profil | `main` | arrivées, traversées (± départ) | départ seul | flotte immobile | protections | L |
|---|---|---|---|---|---|---|
| `trajet-ordinaire/1` | 4 | 4 | – | – | – | 0 |
| `fin-pilote-sans-tresors/1` | 7 | 6 | – | – | 1 | 1 |
| `capture-ordinaire/1` | 8 | 8 | – | – | – | 0 |
| `pilote-ordinaire/3` | 8 | 8 | – | – | – | 0 |
| `mines-conventions/1` | 3 | 3 | – | – | – | 0 |
| `pilote-ordinaire/4` | 5 | 5 | – | – | – | 0 |
| `pilote-ordinaire/5` | 22 | 7 | 14 | 1 | – | 7 |
| `mines-population-locale/1` | 22 | 7 | 12 | 3 | – | 11 |
| `pilote-ordinaire/6` (v6) | 25 | 11 | 8 | 6 | – | 8 |
| `pilote-ordinaire/7` (v7) | 20 | 5 | 14 | 1 | – | 6 |
| `neutralisation-mines/1` | 20 | 7 | 11 | 2 | – | 7 |
| `rapport-chargements-mp/1` | 23 | 14 | 6 | 2 | 1 | 6 |
| **total** | **167** | 85 | 65 | 15 | 2 | **46** |
| `--pirates` : `piratage-automatique/1` | 24 | 13 | 11 | – | – | 8 |
| `neutralisation-mines/1` | 30 | 15 | 9 | 5 | 1 | 10 |
| `rapport-chargements-mp/1` | 26 | 12 | 9 | 5 | – | 8 |
| `tresors-statiques/3` | 30 | 17 | 9 | 3 | 1 | 8 |
| **total `--pirates`** | **110** | 57 | 38 | 13 | 2 | **34** |

Colonne L : levées restantes sur la branche (les tours nouvellement résolus en font apparaître d’autres plus loin).
Restes classés (`/tmp/devL/outils/classer_restes.py`) : sans pirates, flotte d’un autre camp immobile (en paix ou
avec un ordre exclusif) sur le monde croisé 23, trajet croisé pris en embuscade par une flotte immobile 20,
mouvement croisé pris en embuscade 1, protections 2 ; `--pirates` : 17, 15, 0, 2.

### Règle

Celle de K, étendue (`crossed_routes_supported`) : chaîne lançable sans embuscade (et `robotron-destructions/1`), tous les profils à embuscade, où le
départ d’une flotte d’un autre camp qui se trouvait sur le monde traversé n’est pas non plus une interaction (elle ne
fait pas d’embuscade, § VII.1.5 p. 40). Lèvent toujours : flotte d’un autre camp qui reste sur un monde traversé du
trajet croisé, annulation `Z m` sur ce monde, protections, embuscade du trajet croisé ou d’un mouvement qui le croise.
Trous noirs : la sortie tirée compte comme une arrivée. Alliances : non lues par L (une flotte alliée qui reste fait
lever). Missionnaire, Explorateurs, maillons non lançables sans embuscade : inchangés.

Protections construites au même tour (NBL-D210) : présentes au poids 14 (construites au poids 3, § VIII.1), elles
embusqueraient (§ VII.1.5) ; aucun profil ne sait le faire : levée maintenue.

### Point de reprise et dépôt

`_valid_crossed_routes` couvre les nouveaux profils ; dans les profils à embuscade, départs, flottes non vidées,
trajet arrêté par une embuscade, flottes qui restent, `Z m`, et absence d’embuscade sur les trajets contrôlés.
Durcissement : l’auteur de chaque tir publié sur une flotte contrôlée avait un ordre de tir sur elle et aucun ordre de
mouvement. Le dépôt est inchangé : ses refus de trajet portent sur ce qui lève toujours.

### Mesure

Mesures faites après les dernières modifications du code, processus séparés : référence avec le `src` de `main`
(`f292a59`, K) et les outils de la branche, candidat sur la branche.

| Mesure | `main` | L | Différentiel (`--comparer … --seul-l`) |
|---|---|---|---|
| `parite_fuzz.py 300 --traces` (12 profils, 3 600 galaxies) | 167 | **46** | 3 478 identiques, 122 refus L résolus (sur 167), 0 écart |
| `parite_fuzz.py 300 --traces --pirates` (4 profils, 1 200) | 110 | **34** | 1 124 identiques, 76 refus L résolus (sur 110), 0 écart |
| `parite_fuzz.py 300 --traces --profils=robotron-destructions/1` | 7 | **1** | 294 identiques, 6 résolus, 0 écart |

Tours résolus : 13 380 → 13 748 et 4 350 → 4 576. Chaque refus L qui change se résout à son tour ; les tours
résolus de la référence sont identiques (empreintes). Les tours nouvellement résolus font apparaître plus loin
d’autres refus (surpopulation, etc.), admis par le comparateur après le tour L.

**Profils de la garde (K)** : `tours_combines_mesure.py parties 21 60 --traces` : 13 136 identiques, 0 écart interdit
(L ne change rien à ces profils ; 21 levées, `lot_seul_leve` 106 identiques en mode `--traces`). `scenes 8 1500
--traces` : 7 393 identiques, 0 écart interdit.

**Reprises** (aucun `REPRISE_*`) : `parite_fuzz.py 300 --reprise-l` : 123 tours où joue L, tous exacts (cycle réel,
ouverture avec noms gelés et amorce des trésors, puis point de reprise) ; `--pirates` : 80 ; `robotron-destructions/1`
: 6. `parties 21 60 --traces --reprise` : 61 tours de K, tous exacts avec le point de reprise durci. `scenes 8 400
--reprise-tous` : 2 029 ; `scenes 7 400 --reprise-tous` : 1 961.

**Contrefaçons refusées** (`point_de_reprise_incoherent`) : voir NBL-D209 (`tests/test_trajets_lancables.py`).

Rejouer :

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_trajets_lancables.py tests/test_trajets_croises.py
mkdir -p /tmp/devL/main && git archive main | tar -x -C /tmp/devL/main
PYTHONPATH=/tmp/devL/main/src:tests python3 tests/parite_fuzz.py 300 --traces > ref.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces > cand.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py --comparer ref.json cand.json --seul-l
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --reprise-l          # et --pirates
```

### Limites de L

- Flotte d’un autre camp qui reste sur le monde croisé, même en paix, alliée ou avec un ordre exclusif : levée
  maintenue (≈ 40 des 80 levées restantes, `parite_fuzz` avec et sans `--pirates`) ; la résoudre demande au point de
  reprise de recalculer posture et exclusivité depuis les cadres.
- Embuscade sur le trajet croisé ou sur un mouvement qui le croise : levée maintenue (36 : trajet croisé pris en
  embuscade 20 + 15 avec `--pirates`, mouvement croisant pris en embuscade 1 ; correction de la revue, le texte
  initial disait 35) ; le point de reprise ne recalcule pas l’embuscade. Repris par M (NBL-D213).
- Protections construites au même tour (NBL-D210) et protections publiées : levée maintenue. *Levé par le lot Q,
  bloc D (NBL-D244)*, sauf protections d’un monde neutre.
- Chaîne du Missionnaire, Explorateurs, maillons non lançables sans embuscade : non touchés.
- Comme K, le joueur dont la flotte arrive n’apprend pas le passage de l’autre (format publié inchangé).

## M — flottes présentes sur un monde croisé

Lot M ([NBL-D211](../decisions/README.md), [NBL-D212](../decisions/README.md), [NBL-D213](../decisions/README.md)) : après L, 46 levées
`interaction_en_trajet_hors_tranche` dues aux ordres restaient dans `parite_fuzz.py 300` (34 avec `--pirates`), toutes
dans les profils à embuscade sauf 1 (protections).

### Classement

Restes de L (`/tmp/devL/outils/classer_restes.py`) : flotte d’un autre camp immobile sur le monde croisé, sans
embuscade du trajet, 23 (17 en `--pirates`) ; trajet croisé pris en embuscade 20 (15) ; mouvement croisant pris en
embuscade 1 (0) ; protections 2 (2). Levées dues aux ordres, par profil :

| Profil | L (`main`) | M |
|---|---|---|
| `fin-pilote-sans-tresors/1` | 1 | 1 |
| `pilote-ordinaire/5` | 7 | 1 |
| `mines-population-locale/1` | 11 | 1 |
| `pilote-ordinaire/6` (v6) | 8 | 0 |
| `pilote-ordinaire/7` (v7) | 6 | 1 |
| `neutralisation-mines/1` | 7 | 1 |
| `rapport-chargements-mp/1` | 6 | 1 |
| autres profils de `parite_fuzz.py` | 0 | 0 |
| **total** | **46** | **6** |
| `--pirates` : `piratage-automatique/1` | 8 | 2 |
| `neutralisation-mines/1` | 10 | 1 |
| `rapport-chargements-mp/1` | 8 | 1 |
| `tresors-statiques/3` | 8 | 1 |
| **total `--pirates`** | **34** | **5** |
| `--profils=embuscade-orbite/1,traversee-trou-noir/1,alliances/1` | 3 + 4 + 1 = 8 | 0 + 1 + 0 = 1 |

Restes de M (`/tmp/devM/outils/classer_m.py`) : sans pirates, flotte en guerre avec un ordre exclusif (NBL-D212) 3,
seconde flotte en guerre ou mouvement croisant pris en embuscade 1, protections 2 (dont 1 sans embuscade) ;
`--pirates` : 1, 2, 2 ; profils nommés : 0, 1, 0.

### Règle

Seules les flottes en embuscade interagissent avec un trajet (R02 § VII.1.5 pp. 39-40). Dans les profils à embuscade
de `crossed_routes_supported`, une flotte d’un autre camp qui reste sur un monde traversé du trajet croisé ne fait plus
lever si elle est en paix (§ VII.3.4 p. 43) ou alliée du joueur du trajet (§ VII.3.1 p. 42, NBL-D211), ni si elle est
l’auteure d’une embuscade ordinaire sur ce trajet, que le calcul existant résout comme seule (NBL-D213). Lèvent
toujours : flotte en guerre avec un ordre exclusif (NBL-D212), embuscade multiple, mouvement croisant pris en
embuscade, `Z m`, protections. Profils sans embuscade, Missionnaire, Explorateurs : inchangés.

### Point de reprise et dépôt

`_valid_crossed_routes` recalcule l’admission depuis les cadres et le résultat : posture au cadre qui précède « 14 »,
alliances publiées, flotte auteure unique au monde de l’embuscade sans ordre exclusif appliqué, trajectoire exacte de
l’embuscade (NBL-D213). Le dépôt est inchangé (NBL-D70 non touché).

### Mesure

Mesures faites après les dernières modifications du code, processus séparés : référence avec le `src` de `main`
(`c2f5470`, L) et les outils de la branche, candidat sur la branche.

| Mesure | `main` | M | Différentiel (`--comparer … --seul-m`) |
|---|---|---|---|
| `parite_fuzz.py 300 --traces` (12 profils, 3 600 galaxies) | 46 | **6** | 3 560 identiques, 40 refus M résolus (sur 46), 0 écart |
| `parite_fuzz.py 300 --traces --pirates` (4 profils, 1 200) | 34 | **5** | 1 171 identiques, 29 résolus (sur 34), 0 écart |
| `--profils=embuscade-orbite/1,traversee-trou-noir/1,alliances/1` (900) | 8 | **1** | 893 identiques, 7 résolus, 0 écart |

Tours résolus : 13 748 → 13 868, 4 576 → 4 664, 3 458 → 3 484. Sans `--seul-m`, le comparateur donne aussi 0 écart.

**Profils de la garde (K)** : `tours_combines_mesure.py parties 21 60 --traces --comparer` : 13 136 identiques, 0 écart
interdit ; `scenes 8 1500 --traces --comparer` : 7 393 identiques, 0 écart interdit.

**Reprises** (aucun `REPRISE_*`) : `parite_fuzz.py 300 --reprise-m` : 40 tours où joue M, tous exacts ; `--pirates` :
30 ; profils nommés : 6 exacts et 1 `depot_refuse_au_cycle` (`alliances/1`, voir les limites). `parties 21 60
--reprise` (sans `--traces`) : 63 tours de K, tous exacts ; la mesure de L (61) était faite en mode `--traces`, où
les parties avancent comme avant K : les deux nombres ne se comparent pas. `scenes 8 400 --reprise-tous` : 2 029 ;
`scenes 7 400 --reprise-tous` : 1 961.

**Contrefaçons refusées** (`point_de_reprise_incoherent`) : voir NBL-D213 (`tests/test_flottes_presentes.py`) ; lot N :
une auteure d’embuscade dont un ordre exclusif est resté au lot (NBL-D212).

Rejouer :

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_flottes_presentes.py tests/test_trajets_lancables.py
mkdir -p /tmp/devM/main && git archive main | tar -x -C /tmp/devM/main
PYTHONPATH=/tmp/devM/main/src:tests python3 tests/parite_fuzz.py 300 --traces > ref.json   # et --pirates, --profils=…
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces > cand.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py --comparer ref.json cand.json --seul-m
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --reprise-m          # et --pirates ; --base=<graine>
```

### Limites de M

- Flotte en guerre avec un ordre exclusif restée sur le monde croisé : levée maintenue (NBL-D212 ; 3 + 1). *Levé par
  le lot Q, bloc D (NBL-D242).*
- Embuscade multiple, mouvement croisant pris en embuscade, `Z m`, protections : levée maintenue. *Levés par O
  (mouvement croisant) et par le lot Q, bloc D (NBL-D243 à NBL-D245).*
- Les montants d’une embuscade ne sont pas recalculés par le point de reprise (comme pour toute embuscade). *Levé par
  le lot Q, bloc B (NBL-D226).*
- `--reprise-l` et `--reprise-m` sur `alliances/1` finissent souvent en `depot_refuse_au_cycle` : l’ouverture de
  `parite_fuzz` reprend les rapports de `test_cargaison_declarations`, qui ne font pas connaître les autres joueurs ;
  le dépôt du cycle réel refuse alors des lots que le filtre du fuzz acceptait (déclarations visant un autre joueur).
  Le tour n’est pas repris ; ce n’est pas un écart du point de reprise.
- Comme K et L, format publié inchangé : le joueur dont la flotte reste n’apprend rien du passage.

## O — embuscades multiples

Lot O ([NBL-D214](../decisions/README.md), [NBL-D215](../decisions/README.md), [NBL-D216](../decisions/README.md)) : après M et N,
`parite_fuzz.py 300` levait encore 6 `interaction_en_trajet_hors_tranche` dues aux ordres (5 avec `--pirates`, 1 dans
les profils nommés).

### Classement

Outil hors dépôt `/tmp/devO/outils/classer_o.py` (dérivé de `classer_m.py`, par appel de `plan_fleet_ambushes`),
sur six séries de 300 galaxies (bases 20261213, 7 et 99, avec et sans `--pirates`) :

| Classe | 20261213 | `--pirates` | 7 | `--pirates` | 99 | `--pirates` | Après O (20261213 / 7) |
|---|---|---|---|---|---|---|---|
| flotte en guerre avec un ordre exclusif (NBL-D212) | 3 | 1 | 5 | 7 | 6 | 1 | inchangé |
| protections (NBL-D210) ou levée hors croisement | 1 | 2 | 6 | 3 | 0 | 4 | inchangé |
| mouvement croisant pris en embuscade (NBL-D214) | 1 | 2 | 1 | 2 | 0 | 1 | 0 / 0 / 0 / 1 (*) |
| deux flottes en guerre au même monde (NBL-D215) | 0 | 0 | 0 | 1 | 0 | 1 | inchangé |
| sans embuscade (`transit_outside_slice`) | 1 | 0 | 3 | 0 | 0 | 0 | inchangé |

(*) Le cas restant de la base 7 `--pirates` a aussi une flotte à ordre exclusif sur le trajet croisé (NBL-D212).
Aucun cas de plusieurs embuscades sur plusieurs mondes traversés n’a été tiré.

### Règle

Un mouvement qui croise un trajet croisé ne fait que passer (NBL-D208) ; s’il est lui-même pris en embuscade, son
embuscade se calcule sur lui seul par le calcul existant (§ VII.1.5 p. 40 : « chacune se prendra les dégâts »), si son
trajet remplit la condition de NBL-D213 (aucune `Z m`, seule son auteure y reste en guerre). L’embuscade par plusieurs
flottes lève toujours : le calcul existant ne la traite pas (NBL-D215).

### Point de reprise et dépôt

`_valid_crossed_routes` contrôle le trajet du mouvement croisant pris en embuscade comme celui de NBL-D213
(`ambush_author` : auteure unique, sans ordre exclusif resté au lot, trajectoire exacte, `flotte_vide` si vidée), et
refuse un mouvement croisant non-trajet publié avec une embuscade. Dépôt inchangé (NBL-D70 non touché).
Correctif P : quand le trajet croisé est vidé par les tirs du poids 14, le mouvement croisant pris en embuscade
est contrôlé de même (`ambush_author`) au lieu d’être refusé à tort ; la résolution ne change pas.

### Mesure

Mesures faites après les dernières modifications du code, processus séparés : référence avec le `src` de `main`
(`7bdd93c`, N) et les outils de la branche, candidat sur la branche.

| Mesure | Différentiel (`--comparer … --seul-o`) | Tours résolus (`main` → O) |
|---|---|---|
| `parite_fuzz.py 300 --traces` (base 20261213, 3 600 galaxies) | 3 599 identiques, 1 refus O résolu (sur 6), 0 écart | 13 868 → 13 872 |
| idem `--base=7` | 3 599 identiques, 1 résolu (sur 15), 0 écart | 13 786 → 13 790 |
| `--pirates` (base 20261213, 1 200) | 1 198 identiques, 2 résolus (sur 5), 0 écart | 4 664 → 4 672 |
| `--pirates --base=7` | 1 199 identiques, 1 résolu (sur 13), 0 écart | 4 620 → 4 624 |
| `--profils=embuscade-orbite/1,traversee-trou-noir/1,alliances/1` (900) | 899 identiques, 1 résolu (sur 1), 0 écart | 3 484 → 3 488 |

Sans `--seul-o`, le comparateur donne aussi 0 écart (seuls des refus `interaction_en_trajet_hors_tranche`, de la
famille P6, changent).

**Reprises** (aucun `REPRISE_*`) : `--reprise-o` : 1 (base 20261213), 2 (`--pirates`), 1 (base 7), 1 (base 7
`--pirates`), 1 (profils nommés), tous exacts ; `--reprise-m` : 41 exacts, `--pirates` 32 ; `--reprise-l` : 165,
`--pirates` 114 ; `tours_combines_mesure.py scenes 8 400 --reprise-tous` : 2 029 exacts.

**Contrefaçons refusées** : voir NBL-D214 (`tests/test_embuscades_multiples.py`).

Rejouer :

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_embuscades_multiples.py tests/test_flottes_presentes.py
mkdir -p /tmp/devO/main && git archive main | tar -x -C /tmp/devO/main
PYTHONPATH=/tmp/devO/main/src:tests python3 tests/parite_fuzz.py 300 --traces --base=7 > ref.json  # et --pirates, --profils=…
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces --base=7 > cand.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py --comparer ref.json cand.json --seul-o
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --reprise-o --base=7          # et --pirates
```

### Limites de O

- Embuscade par plusieurs flottes (même monde ou plusieurs mondes traversés) : levée maintenue (NBL-D215). *Levé
  par le lot Q, bloc D (NBL-D243)* : tir concentré, embuscades dans l’ordre du trajet.
- Flotte en guerre avec un ordre exclusif (NBL-D212), protections (NBL-D210), `Z m` : levée maintenue. *Levés par le
  lot Q, bloc D (NBL-D242, NBL-D244, NBL-D245).*
- Un mouvement croisant pris en embuscade dont le trajet a une autre flotte d’un autre camp restée en guerre, même
  avec un ordre exclusif, lève toujours (condition de NBL-D213 appliquée à son trajet). *Depuis le lot Q, bloc D :
  une flotte en guerre sans ordre exclusif y est une auteure de plus (NBL-D243) ; avec un ordre exclusif, elle est
  tolérée (NBL-D242).*
- Les montants d’une embuscade ne sont pas recalculés par le point de reprise (comme pour toute embuscade). *Levé par
  le lot Q, bloc B (NBL-D226).*
- Peu de cas : 6 tours nouvellement résolus sur les cinq séries mesurées.

## Lot Q — bloc A

Lot Q, bloc A ([NBL-D217](../decisions/README.md) à [NBL-D224](../decisions/README.md)) : arbitrages de règle ouverts avant le profil de
partie complète (points Q1 à Q6 de l’inventaire, et volet règle de Q16, Q19, Q21, Q22).

### Règles

| Point | Décision | Code | Profils touchés |
|---|---|---|---|
| Q1 | +4 en ATT du Jihad contre la seule cible (NBL-D63 confirmée, NBL-D217) | aucun | aucun |
| Q2 | Monde non protégé tenu en guerre par son propriétaire et ses alliés déclarés : reste au propriétaire (NBL-D218) | `ordinary_capture`, `_checkpoint._valid_allied_captures` | `alliances/1` |
| Q3 | −1 par humain tué par les robots émigrés d’un Empereur ou d’un Antiquaire (NBL-D219) | score, `_valid_result_robot_cargo` | `robotron-emigration/1` à `robotron-tirs/1` |
| Q4 | Part du Robotron d’une perte commune, VI et VP, dans R1 (NBL-D220) | score | `robotron-destructions/1` |
| Q5 | « T x R I » de l’ancien propriétaire : `possession_requise` (NBL-D221) | poids 6, `_valid_result_robot_transforms` | `robotron-cargaison/1`, `robotron-tirs/1` |
| Q6 | Attaque sans robot, flotte non vide : `vc_d_attaque_insuffisants` (NBL-D222) | poids 14, `_valid_result_robot_attacks` | `robotron-attaque/1` à `robotron-tirs/1`, `cargaison-populations/1` à `/3` |
| Q16, Q19, Q21, Q22 | Règles tranchées pour les blocs moteur (NBL-D223) | aucun | aucun |

Aucun de ces profils n’est proposé par un lanceur d’`examples/` : correction sur place (NBL-D55, précédent NBL-D114 /
NBL-D154). Aucun motif ni évènement nouveau : le format publié est identique. Aucun paramètre nouveau. Le dépôt n’est
pas touché (NBL-D70 inchangé). Aucun point n’a demandé de nouveau format : rien n’est reporté pour cette raison.

### Mesure

Processus séparés : référence `main` (`e9c9b0d`, copie `git archive` dans `/tmp/q/main`, outils de `main`), candidat
la branche.

| Mesure | Résultat |
|---|---|
| `parite_fuzz.py 300 --traces` (3 600 galaxies) | fichiers identiques octet pour octet ; 13 872 tours résolus des deux côtés |
| `parite_fuzz.py 300 --traces --pirates` (1 200) | identiques octet pour octet ; 4 672 tours résolus |
| `parite_fuzz.py 300 --traces --profils=alliances/1` | 292 galaxies identiques, 8 changent (Q2), aucun refus changé ; 1 162 tours résolus des deux côtés |
| `tours_combines_mesure.py scenes 8 1500 --traces` | 7 290 tours identiques, 103 changent : tous Q6 (attaque 28, cargaison 9, tirs 9, c1 16, c3 19, c4 22), tous résolus des deux côtés ; aucune levée changée |
| `tours_combines_mesure.py parties 21 10 --traces` | identiques octet pour octet (2 221 entrées de trace), compteurs identiques |
| `robotron_mi_partie.py 11 40 -1 5 <mode>` (`attaque`, `emigration`, `robotron-cargaison`, `robotron-tirs`) | 0 levée seule des deux côtés, mêmes levées par monde non observé ; seul écart : `attaques_resolues` 120 → 119 (`attaque`, une attaque sans robot désormais refusée, Q6) |
| Différentiel `robotron-destructions/1` (`/tmp/q/tools/diff_r1.py`, 1 000 galaxies, 3 996 tours) | 3 909 identiques ; 25 tours changent de motif (Q4 : tir concentré avec un Robotron), 62 tours suivants par le total reporté ; aucun monde, évènement publié, issue ou refus changé |

`gardes_mesure.py` n’a pas été relancé : le bloc ne touche ni la garde ni le dépôt.

**Tours qui changent, expliqués** :
- Q2 (`/tmp/q/tools/q2.py`) : 20 tours où la règle joue dans les 8 galaxies (10 avec ordres, 10 sans ordre) ; chaque
  fois un monde d’un joueur où lui et un joueur qui l’a déclaré allié sont seuls en guerre, neutralisé sur `main`
  (`neutralisation_monde_dispute`), gardé sur la branche. Les autres tours de ces galaxies changent par voie de
  conséquence.
- Q6 : 103 tours combinés, chacun avec une attaque dont tous les VC à transformer sont détruits, flotte non vide :
  issue appliquée et `attaque_robots` de 0 sur `main`, non appliquée `vc_d_attaque_insuffisants` sur la branche.
- Q4 : 25 tours, motif `vaisseaux_detruits` d’un Robotron qui participe à un tir concentré.
- Q3 et Q5 : aucun cas dans les séries différentielles (les scènes n’émigrent pas de robots d’un Empereur et ne
  croisent pas « D x R » et « T x R I ») ; couverts par les tests ciblés et par le fuzz de `robotron-emigration/1`
  (9 humains tués par des robots émigrés hors Robotron sur 50 parties, oracle exact).

**Reprises** : Q2, 14 tours repris exacts (10 sans ordre, 4 avec les lots que le dépôt du cycle accepte ; 6 tours
réduits n’ont plus la règle) ; Q6, 103 tours sur 103 repris exacts (`cycle_restore`). Contrefaçons refusées : voir
NBL-D218, NBL-D219, NBL-D221, NBL-D222 (`tests/test_lot_q.py`, `tests/test_tours_combines.py`).

Rejouer :

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_lot_q.py tests/test_tours_combines.py
mkdir -p /tmp/q/main && git archive main | tar -x -C /tmp/q/main
(cd /tmp/q/main && PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces > ref.json)   # et --pirates, --profils=alliances/1
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces > cand.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py --comparer ref.json cand.json
(cd /tmp/q/main && PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes 8 1500 --traces > sc_ref.json)
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes 8 1500 --traces > sc_cand.json
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py --comparer sc_ref.json sc_cand.json   # 103 écarts, tous Q6
```

### Limites du bloc A

- Q2 : les autres captures ne sont toujours pas recalculées par le point de reprise ; seule la condition de NBL-D218
  l’est. Les familles Missionnaire, Robotron et trésors n’ont pas d’alliances (NBL-D178, inchangé).
- Q3 : dans `robotron-emigration/1` et `robotron-bombe/1`, le motif `populations_detruites` de l’Empereur et de
  l’Antiquaire n’est pas recalculé par le point de reprise (niveau existant).
- Q4 : le motif `vaisseaux_detruits` n’est pas recalculé par le point de reprise (niveau existant).
- Q5 : « T x VI I » (poids 7) et « C x I » (poids 6) de l’ancien propriétaire d’un monde pris au poids 5 ne sont pas
  contrôlés sur la possession.
- Q16, Q19, Q21, Q22 : règles tranchées (NBL-D223), levées maintenues jusqu’aux blocs moteur.

## Lot Q — bloc B

Lot Q, bloc B ([NBL-D225](../decisions/README.md) à [NBL-D233](../decisions/README.md)) : trous du point de reprise (points Q7 à Q13 de
l’inventaire). Le point de reprise ne rejoue pas la résolution : il contrôle le `Resolution` stocké contre
l’instantané, le lot gelé et le plan de tirages. Ce bloc ajoute des contrôles. Il ne change ni la résolution, ni le
format publié, ni le dépôt (NBL-D70 inchangé, NBL-D55 : aucune version de profil nouvelle). Les paramètres nouveaux
des outils sont tous optionnels. Les doubles de `BlockadeWindow`, `plan_piracy` et `_apply_piracy` ne sont pas touchés.

### Règles

| Point | Contrôle | Code | Contrefaçons refusées (`point_de_reprise_incoherent`) |
|---|---|---|---|
| Q7 | Embuscade de tout trajet recalculée par `plan_fleet_ambushes` (ou `transit_outside_slice`), sur l’état d’avant les déplacements du poids 14 (NBL-D225) | `_valid_result_routes` | embuscade retirée d’un trajet qui continue (`neutralisation-mines/1`, graine 23) ; embuscade retirée d’un trajet vidé (`pilote-ordinaire/6`, graine 0) |
| Q8 | Montants des embuscades recalculés ; combat lu (NBL-D226) | `_valid_result_routes` | perte de VC −1, +1 |
| Q9 a | Motif `populations_detruites` recalculé hors registre `robot_cargo` (NBL-D227) | `_valid_destroyed_populations` | motif du Robotron −2, +2 |
| Q9 b | Évènements du conflit sur un monde rejoué : exactement le bloc rejoué (NBL-D228) | `_valid_concurrent_robot_attacks`, `_valid_robot_emigration_clashes` | doublon de `populations_tuees`, `robots_detruits`, `capture_robots` juste avant le bloc, motif accordé ou non |
| Q9 c | Attaque seule d’un monde touché rejouée sur l’état du moment (NBL-D228) | `_world_at_attack`, `_robot_assault` | survivants, propriétaire, capture retirée, populations tuées réduites (`robotron-tirs/1`) |
| Q10 | `capture_emigration` du poids 5 groupées, dans l’ordre des mondes, avant les conflits des robots arrivés (NBL-D229) | `_valid_emigration_captures_ordered` | capture déplacée après le bloc rejoué ; avant le déchargement |
| Q11 | Registre final des convertis recalculé ; étape « Conversion » rejouée par `_apply_conversion` (NBL-D230) | `_valid_result_converts` | +5, −1, monde ajouté, monde retiré, conversion gonflée avec registre accordé |
| Q12 | Martyrs en cargaison : exacts sans tir concentré, bornés sinon (NBL-D232) | `_valid_cargo_martyrs` | martyrs et motif retirés ; martyr imputé au propriétaire |
| Q13 | VI et VP des mondes traversés recalculés depuis l’instantané et le lot gelé (NBL-D231) | `_protections_before_fourteen` | instantané avec 2 VI de P sur W3, cadres accordés (la résolution lève) ; même instantané, cadres sans VI ; cadres avec 2 VI que l’instantané n’a pas |

Avant correction, chacune de ces contrefaçons était acceptée par le point de reprise (`None`) ; tests dans
`tests/test_lot_q_reprise.py` (14 tests).

### Mesure

**Reprises.** Chaque tour résolu par le cycle réel est repris depuis son point de reprise. Un faux refus est un tour
légitime que le point de reprise refuse.

| Outil | Tours repris exacts | Faux refus |
|---|---|---|
| `parite_fuzz.py 300 --reprise-tous`, bases 20261213 / 7 / 99 | 6 936 / 6 895 / 6 883 | 0 |
| idem `--pirates` | 2 336 / 2 312 / 2 308 | 0 |
| `parite_fuzz.py 300 --reprise-l`, bases 20261213 / 7 / 99 | 165 / 199 / 161 | 0 |
| idem `--pirates` | 114 / 126 / 112 | 0 |
| `parite_fuzz.py 300 --reprise-m`, bases 20261213 / 7 / 99 | 41 / 34 / 26 | 0 |
| idem `--pirates` | 32 / 25 / 32 | 0 |
| `parite_fuzz.py 300 --reprise-o`, bases 20261213 / 7 / 99 | 1 / 1 / 0 | 0 |
| idem `--pirates` | 2 / 1 / 0 | 0 |
| `parite_fuzz.py 300 --reprise-embuscades`, bases 20261213 / 7 / 99 | 34 / 27 / 30 | 0 |
| idem `--pirates` | 31 / 27 / 41 | 0 |
| `parite_fuzz.py 300 --profils=embuscade-orbite/1,traversee-trou-noir/1,alliances/1` : `-tous` / `-l` / `-m` / `-o` / `-embuscades` | 1 232 / 36 / 7 / 1 / 6 | 0 |
| `tours_combines_mesure.py scenes 8 1500 --reprise-tous` | 7 393 (tous les tours combinés résolus) | 0 |
| `tours_combines_mesure.py parties 21 60 --reprise-tous` | 13 099 (13 119 tours, 20 levés à la résolution) | 0 |
| `robotron_mi_partie.py 11 40 -1 5 <mode> --reprise` : `attaque`, `emigration`, `bombe`, `cargaison`, `cargaison-c3`, `cargaison-c4`, `robotron-cargaison`, `robotron-tirs` | 494, 497, 509, 500, 507, 499, 505, 506 (tous les tours résolus) | 0 |
| `reprise_lot_q_mesure.py 1 300` (chaîne du Missionnaire : conversion, émigration, déconversion, Jihad) | 3 531 (875, 861, 895, 900) | 0 |
| `fuzz_game(…, restore=True)` de `test_missionnaire_cargaison`, 300 parties | 900 / 900 | 0 |
| `fuzz_game(…, restore_all=True)` de `test_missionnaire_tirs`, 300 parties (1 196 convertis tués, 766 martyrs) | 885 / 885 | 0 |

Dans `alliances/1`, le dépôt du cycle refuse des lots du générateur (`depot_refuse_au_cycle` : 512 sous `--reprise-tous`,
21 sous `--reprise-l`) : ces tours ne sont pas résolus et n’atteignent pas le point de reprise. Le décompte est le même
sur `1f5d14d` (21 sous `--reprise-l`). La chaîne du Missionnaire a 28 tours levés à la résolution
(`surpopulation_et_mine_hors_tranche`, comportement de la base), non comptés.

**Résolution inchangée.** Référence `1f5d14d` (bloc A, copie `git archive` dans `/tmp/q/b_base`, outils de la
référence), candidat la branche, processus séparés.

| Mesure | Résultat |
|---|---|
| `parite_fuzz.py 300 --traces`, bases 20261213 / 7 / 99 (3 600 galaxies chacune) | identiques octet pour octet ; 13 872 / 13 790 / 13 766 tours résolus des deux côtés |
| idem `--pirates` (1 200 galaxies) | identiques octet pour octet ; 4 672 / 4 624 / 4 616 tours |
| `--profils=embuscade-orbite/1,traversee-trou-noir/1,alliances/1` | identiques octet pour octet ; 3 488 tours |
| `tours_combines_mesure.py scenes 8 1500 --traces` | identiques octet pour octet (7 393 tours) |
| `tours_combines_mesure.py parties 21 10 --traces` | identiques octet pour octet (2 221 entrées) |

Rejouer :

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_lot_q_reprise.py
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --reprise-tous --base=7       # et --pirates, --reprise-l/-m/-o/-embuscades
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py parties 21 60 --reprise-tous
PYTHONPATH=src:tests python3 tests/robotron_mi_partie.py 11 40 -1 5 robotron-tirs --reprise
PYTHONPATH=src:tests python3 tests/reprise_lot_q_mesure.py 1 300
mkdir -p /tmp/q/b_base && git archive 1f5d14d | tar -x -C /tmp/q/b_base
(cd /tmp/q/b_base && PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces > ref.json)
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --traces > cand.json
PYTHONPATH=src:tests python3 tests/parite_fuzz.py --comparer /tmp/q/b_base/ref.json cand.json
```

### Limites du bloc B

- Q8 : le combat du poids 14 n’est pas recalculé : tirs de flotte, tirs concentrés, tirs sur les protections et sur
  les mondes, cargaison au poids 14. Ses montants restent lus des évènements, sous les contrôles existants. Le refaire
  demande un lot dédié (effort L).
- Q11 : une émigration vers un trou noir (`emigration_perdue`) ne publie pas les convertis partis. Sur ce tour, le
  registre du monde est seulement encadré, et l’étape « Conversion » n’est pas rejouée. La déconversion et la mortalité
  par surpopulation sont lues de leurs évènements.
- Q12 : avec un tir concentré sur la flotte, les martyrs de chaque auteur sont bornés, non exacts : le partage N / C
  entre les tireurs n’est pas refait.
- Q13 : seuls les mondes traversés sont recalculés. Les pertes de VI et VP du poids 14 restent lues des évènements.
- Q9 : les attaques concurrentes sur un monde touché lèvent toujours à la résolution (NBL-D201). Le point de reprise
  refuse donc tout résultat de ce cas.
- Q7 : les pertes de combat du poids 14 qui précèdent les déplacements sont lues, non recalculées (même limite que Q8).

## Lot Q — bloc C

Lot Q, bloc C ([NBL-D234](../decisions/README.md) à [NBL-D241](../decisions/README.md)) : robots et émigrations (points Q14 à Q19 de
l’inventaire). Corrections sur place (NBL-D55) : seuls changent des tours qui levaient ; format publié identique
(aucun type d’évènement nouveau ; Q19 publie plusieurs groupes `*_par_bombe` d’un même monde, types existants) ;
dépôt non touché. NBL-D114 n’est pas utilisée. Paramètres nouveaux tous facultatifs ; les doubles de
`BlockadeWindow`, `plan_piracy` et `_apply_piracy` ne sont pas touchés.

### Règles

| Point | Décision | Code | Levée avant → après | Contrefaçons refusées (`point_de_reprise_incoherent`) |
|---|---|---|---|---|
| Q14 | Conflit A4 au poids 5 sur un monde possédé ou robotisé (robots du monde avec leur propriétaire), puis attaque de toute la population (NBL-D234) | `_resolve_robot_emigrations(neutral=, built=)`, `_concurrent_robot_attacks(phase=, emptied=)`, `_robot_meetings` | `emigrations_robots_concurrentes_hors_tranche`, `emigration_robots_et_populations_hors_tranche` → résolus (restent : même joueur robots et populations, convertis) | population sans pertes, lecture séquentielle, perte retirée ou changée, monde vidé retiré de `robots`, prise retirée ou réattribuée, propriétaire changé, populations tuées retirées ou réduites |
| Q15 | Règle écrite (convertis = populations, partage N / C de NBL-D53) ; non codée : aucun profil n’a convertis et robots (NBL-D235) | — | inchangé (inatteignable) | — |
| Q16 | Humains contre les robots du monde, 4 contre 1 (NBL-D223, NBL-D236) | `_humans_on_robots` | `emigration_vers_monde_robotise_hors_tranche` → résolu en R6+ (restent : R3 à R5, mine robotisée) | tués ou robots détruits changés, monde gardé dans `robots`, propriétaire changé |
| Q17 | Conflit lu sur le monde du moment, sans condition (NBL-D237) | `_robot_attack_conflict` | `attaques_robots_concurrentes_hors_tranche` → résolu | conflit lu sur l’ouverture, perte du propriétaire changée |
| Q18 | Robots lancés, flotte vide (NBL-D238) | `_resolve_robot_attacks` | `attaque_robots_flotte_videe_hors_tranche` → résolu (inatteignable) | — (contrôle de `flotte_vide` étendu, sans cas légitime à reprendre) |
| Q19 | Bombe d’abord, robots sur le monde rasé ; bombes partagées à parts égales (NBL-D223, NBL-D239) | `_resolve_deferred_attacks`, `bomb_shares`, `_resolve_bombs` | `bombes_concurrentes_hors_tranche`, `bombe_et_attaque_robots_hors_tranche` (deux joueurs) → résolus | conflit avant la bombe, monde laissé rasé et neutre, tout au premier largueur, partage inégal |

Tests : `tests/test_lot_q_robots.py` (22 tests) ; tests existants adaptés à la règle nouvelle :
`test_attaques_concurrentes.py` (`DisturbedWorldTests`), `test_emigrations_concurrentes.py`,
`test_robotron_bombe.py`, `test_robotron_cargaison.py`, `test_robotron_emigration.py` (vérificateurs de fuzz : Q16
recalculé indépendamment, robots d’un monde bombé et attaqué).

### Mesure

**Différentiel de résolution.** Référence `2c29f86` (bloc B, copie dans `/tmp/q/c_base`), candidat la branche,
processus séparés.

| Mesure | Résultat |
|---|---|
| `parite_fuzz.py 300 --traces`, bases 20261213 / 7 | identiques octet pour octet |
| idem `--pirates` | identiques octet pour octet |
| `tours_combines_mesure.py scenes 8 3000 --traces` | 14 900 tours identiques, aucune levée |
| `tours_combines_mesure.py scenes 13 3000 --traces` | 15 050 identiques ; 1 nouvellement résolu (`tirs:13:101:M+K`, `attaques_robots_concurrentes_hors_tranche`, Q17) ; 0 écart interdit |
| Fuzz R9 (`fire_diff.py`, `robotron-tirs/1`, graines 1 à 8 × 200 parties, tours enregistrés sur la référence et rejoués sur le candidat) | 4 418 tours : 4 262 résolus identiques, 30 levés identiques (19 `surpopulation_a_l_arrivee`, 6 `interaction_en_trajet_hors_tranche`, 3 `emigration_vers_monde_robotise_hors_tranche` de mine robotisée, 2 `surpopulation_et_mine_hors_tranche`) ; 126 nouvellement résolus ; 0 autre changement |
| `tours_combines_mesure.py parties 21 10 --traces` ; `robotron_mi_partie.py 11 40 -1 5 <mode>` | identiques en `robots`, `construction`, `attaque` ; ailleurs les parties divergent. Première divergence de chaque mode (`pa_trace.py`, `mi_trace.py`) : un tour combiné où la référence lève `emigration_vers_monde_robotise_hors_tranche` (Q16 : `cargaison-c3` des parties, `emigration`, `cargaison`, `cargaison-c3`, `cargaison-c4`, `robotron-cargaison`, `robotron-tirs`) ou `bombe_et_attaque_robots_hors_tranche` (Q19 : `bombe`), que le candidat résout ; la partie avance alors autrement, et les suivantes aussi (générateur aléatoire partagé) |

Levées des tours combinés du fuzz R9 par motif (graines 1 à 8, tours de la référence) :

| Motif | Avant | Après |
|---|---|---|
| `bombes_concurrentes_hors_tranche` | 63 | 0 |
| `bombe_et_attaque_robots_hors_tranche` | 20 | 0 |
| `emigration_robots_et_populations_hors_tranche` | 19 | 0 |
| `emigrations_robots_concurrentes_hors_tranche` | 13 | 0 |
| `emigration_vers_monde_robotise_hors_tranche` | 14 | 3 (mine robotisée) |
| `surpopulation_a_l_arrivee`, `interaction_en_trajet_hors_tranche`, `surpopulation_et_mine_hors_tranche` | 19, 6, 2 | 19, 6, 2 |

Sur les parties de `robotron_mi_partie.py` (tous les modes) et `parties 21 10`, les pas où une levée de bloc C
apparaît : 31 dans la référence (30 Q16, 1 Q19), 6 dans le candidat (6 Q16, toutes de mine robotisée).
`attaques_robots_concurrentes_hors_tranche` (Q17) : 1 → 0 (scènes, graine 13).

**Reprises.** Chaque tour résolu passe par le cycle réel et le point de reprise. Un faux refus est un tour légitime
refusé.

| Outil | Tours repris exacts | Faux refus |
|---|---|---|
| `parite_fuzz.py 300 --reprise-tous` | 6 936 | 0 |
| idem `--pirates` | 2 336 | 0 |
| `tours_combines_mesure.py scenes 8 1500 --reprise-tous` | 7 393 | 0 |
| `tours_combines_mesure.py parties 21 60 --reprise-tous` | 13 150 (13 173 tours, 23 levés à la résolution) | 0 |
| `robotron_mi_partie.py 11 40 -1 5 <mode> --reprise` : `robots`, `construction`, `attaque`, `emigration`, `bombe`, `cargaison`, `cargaison-c3`, `cargaison-c4`, `robotron-cargaison`, `robotron-tirs` | 477, 510, 494, 491, 508, 492, 499, 484, 502, 501 | 0 |
| `fire_diff.py replay --reprise` : tours nouvellement résolus du fuzz R9 (graines 1 à 8) | 119 (7 lots refusés par le dépôt du cycle, `depot_refuse_au_cycle`, n’atteignent pas le point de reprise) | 0 |
| `fire_diff.py live <graine> 20` (tout tour résolu d’une partie R9, cycle réel) | 458 (graines 1 à 4 : 113, 114, 120, 111 ; dont 6 mondes bombés par deux joueurs, `q19_bombes`) | 0 |

Rejouer :

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_lot_q_robots.py
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py parties 21 60 --reprise-tous
PYTHONPATH=src:tests python3 tests/robotron_mi_partie.py 11 40 -1 5 robotron-tirs --reprise
mkdir -p /tmp/q/c_base && git archive 2c29f86 | tar -x -C /tmp/q/c_base
(cd /tmp/q/c_base && PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes 13 3000 --traces > ref.json)
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes 13 3000 --traces > cand.json
```

### Limites du bloc C

- Q15 : règle écrite, non codée ; la levée demeure (inatteignable sans profil qui combine convertis et robots).
- Q16 : la levée demeure dans les profils R3 à R5 (pas de rejeu du poids 5 des robots dans leur point de reprise),
  sur une mine robotisée (main-d’œuvre et compteurs non tranchés), et pour « D x N » sur un monde robotisé
  (`dechargement_sur_monde_robotise_hors_tranche`).
- Q14, Q19 : un même joueur qui envoie robots et populations vers un monde, ou qui largue une bombe et lance des
  robots sur un même monde, lève toujours (refusé au dépôt).
- Q18 : inatteignable (les VC sont détruits avant les VT) ; testé en appel direct seulement.
- Point de reprise : le combat du poids 14 et les tirs sur les populations restent lus de leurs évènements (NBL-D226).

## Lot Q — bloc D

Lot Q, bloc D ([NBL-D242](../decisions/README.md) à [NBL-D249](../decisions/README.md)) : trajets, embuscades, protections et trésor
(points Q20 à Q26 de l’inventaire ; Q21 et Q22 tranchés par NBL-D223). Corrections sur place (NBL-D55) : chaque
règle ne joue que là où le profil levait (`interaction_en_trajet_hors_tranche`,
`embuscade_multiple_ou_neutre_hors_tranche`, `protections_absentes_hors_tranche`,
`contenant_de_tresor_non_statique`) ; aucun type d’évènement ni motif nouveau (nouveautés de contenu : NBL-D243,
NBL-D244, NBL-D248) ; dépôt non touché. NBL-D114 n’est pas utilisée. Paramètres nouveaux tous facultatifs
(`extended`, `exclusive`, `idle`) et transmis seulement dans leurs profils ; les doubles de `BlockadeWindow`,
`plan_piracy` et `_apply_piracy` ne sont pas touchés.

### Règles

| Point | Décision | Code | Levée avant → après | Contrefaçons refusées (`point_de_reprise_incoherent`) |
|---|---|---|---|---|
| Q20 | Flotte en guerre à ordre exclusif resté au lot : laisse passer le trajet croisé (NBL-D242) | `_ambush_turn._clear(exclusive=)`, `plan_fleet_ambushes(extended=)` | `interaction_en_trajet_hors_tranche` → résolu | embuscade ajoutée par la flotte à ordre exclusif ; refus du poids 1 publié à tort |
| Q21 | Plusieurs auteures : un tir concentré par monde, dans l’ordre du trajet ; pertes partagées (NBL-D60) (NBL-D223, NBL-D243) | `duel.resolve_concentrated_ambush`, `_ambush_turn._strike`, `AmbushLeg`, `route_trail` | `embuscade_multiple_ou_neutre_hors_tranche` → résolu (reste : flotte neutre) ; trajets croisés pris en embuscade → résolus | perte à une seule auteure, part ±1, auteure passée en paix, embuscade retirée, auteures de deux mondes échangées, flotte armée plantée aux cadres |
| Q22 | VI et VP d’un monde traversé embusquent (force d’un VC, ATT du propriétaire), sauf `Z m`, alliance ou ordre exclusif (NBL-D223, NBL-D244) | `_ambush_turn._shield_force`, `_plan(extended=)`, `plan_shield_ambushes` ; `transit_outside_slice(exclusive=)` | `interaction_en_trajet_hors_tranche` → résolu (reste : monde neutre) | embuscade des protections retirée, perte imputée à une flotte, VI et VP effacés des cadres |
| Q23 | Tir sur des protections absentes : sans effet, `cible_vide` (NBL-D248) | `plan_protection_shots(idle=)`, `ProtectionShot.idle` ; `_checkpoint._valid_protection_fire_idle` | `protections_absentes_hors_tranche` → résolu | VI ajoutés à un monde vide, issue passée appliquée, `cible_vide` pour un tir réel |
| Q24 | `Z m` sur un monde d’un trajet croisé : règle ordinaire de `Z m` (NBL-D245) | `_clear` (flottes du déclarant), `_plan` | `interaction_en_trajet_hors_tranche` → résolu (reste : forces tierces, possession changée, inchangés) | embuscade ajoutée sur le monde annulé |
| Q25 | Profils sans embuscade de flotte : flotte vide, en paix, partante ou à ordre exclusif ignorée ; flotte en guerre immobile lève toujours (NBL-D246) | `transit_outside_slice(exclusive=)` | `interaction_en_trajet_hors_tranche` → résolu en partie | flotte en paix ou partie passée en guerre aux cadres |
| Q26 | Porteur de trésor pris en embuscade : repère avancé ; vidé, enveloppe attribuable D15 (NBL-D247) | `treasure_ambush_supported`, `advance_treasure_orbit(ambush=)` | `contenant_de_tresor_non_statique` (embuscade) → résolu | embuscade retirée du trajet du porteur |

Point de reprise (NBL-D249) : `_valid_result_routes` rejoue les fonctions de la résolution (`plan_fleet_ambushes`
avec `extended`, `transit_outside_slice` avec `exclusive`, `plan_shield_ambushes`) et compare `route_trail` ; il
exige qu’une flotte armée d’un monde traversé vienne de l’instantané ou d’un ordre du lot gelé ; `_valid_crossed_routes`
lui délègue les flottes restées, les `Z m` et les embuscades des trajets croisés.

Tests : `tests/test_lot_q_trajets.py` (19 tests, dont galaxies du fuzz rejouées par le cycle réel et leurs
contrefaçons) ; tests existants adaptés (`test_ambush_turn.py`, `test_embuscades_multiples.py`,
`test_flottes_presentes.py`, `test_trajets_lancables.py`, `test_trajets_croises.py`, `test_protection_fire_turn.py`,
`test_treasure_route_turn.py`, `test_ambush_suppression_turn.py`, `test_route_turn.py`, `test_lot_q_reprise.py`,
`test_tours_combines.py`, `test_capture_turn.py`, `test_parite_depot_resolution.py`) : les cas qui levaient lèvent
sous `parite_fuzz.before_d()` et se résolvent sans ; `before_p8` (donc toute la chaîne `before_p1` à `before_p8`)
retire aussi le bloc D, postérieur au lot P. Suite complète : 1 840 tests, OK.

### Mesure

**Différentiel de résolution.** Référence `15dd049` (bloc C, copie dans `/tmp/q/d_base`), candidat la branche
(`/tmp/q/d_cand`), processus séparés.

| Mesure | Résultat |
|---|---|
| `parite_fuzz.py 300 --traces`, bases 20261213 / 7 / 99 | 0 écart ; 6 / 4 / 16 tours nouvellement résolus, tous des levées du bloc |
| idem `--pirates` | 0 écart ; 14 / 4 / 13 tours nouvellement résolus, tous des levées du bloc |
| `parite_fuzz.py --seul-d` (candidat avec et sans `before_d`) | mêmes 57 tours ; tous les autres identiques |
| `tours_combines_mesure.py scenes 8 3000 --traces` | 14 900 tours identiques octet pour octet |
| `tours_combines_mesure.py scenes 13 3000 --traces` | 15 051 tours identiques octet pour octet |
| `tours_combines_mesure.py parties 21 60 --traces` (la partie avance sous `before_d` côté candidat, NBL-D249) | 13 107 identiques ; 12 nouvellement résolus ; 10 levés autrement (8 `embuscade_revisite_extremite_hors_tranche`, 2 `cargaison_populations_et_perte_de_vaisseaux_hors_tranche`, tous `interaction_en_trajet_hors_tranche` avant) ; 0 écart interdit |

Les 57 tours du fuzz (`interaction_en_trajet_hors_tranche` 49, `embuscade_multiple_ou_neutre_hors_tranche` 8),
attribués en retirant une règle à la fois : Q20 27, Q21 12 (dont 4 où une auteure a une part nulle), Q22 22
(2 tours relèvent de deux points). Q23 à Q26 n’apparaissent pas dans le fuzz : tests dédiés.

Levées par motif (tous les tours combinés et lots seuls de `parties 21 60` et de `robotron_mi_partie.py 11 40 -1 5`
dans tous les modes ; parties divergentes, donc ordres de grandeur) :

| Motif | Avant | Après |
|---|---|---|
| `interaction_en_trajet_hors_tranche` | 589 | 67 |
| `protections_absentes_hors_tranche` | 3 | 0 |
| `embuscade_multiple_ou_neutre_hors_tranche` (fuzz) | 8 | 0 |
| `embuscade_revisite_extremite_hors_tranche` (nouvelle, levée déplacée) | 0 | 44 |
| `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` (levée déplacée) | 0 | 17 |
| `bombe_flotte_videe_hors_tranche` (levée déplacée) | 0 | 4 |

`parties 21 60` seules : `combine:interaction_en_trajet_hors_tranche` 23 → 12 ; `lot_seul_leve` 128 → 40 (dont
`interaction_en_trajet_hors_tranche` 73 → 8). Les `interaction_en_trajet_hors_tranche` restantes (classées par
`classer_d.py`) sont toutes des flottes en guerre immobiles dans un profil sans embuscade de flotte (Q25 maintenu)
ou des mondes neutres.

**Reprises.** Chaque tour résolu passe par le cycle réel et le point de reprise. Un faux refus est un tour légitime
refusé.

| Outil | Tours repris exacts (bases 20261213 / 7) | Faux refus |
|---|---|---|
| `parite_fuzz.py 300 --reprise-tous` | 6 944 / 6 920 | 0 |
| idem `--pirates` | 2 342 / 2 336 | 0 |
| `parite_fuzz.py 300 --reprise-d` (tours où joue une règle du bloc) ; `--pirates` | 6 / 16 ; 4 / 14 | 0 |
| `--reprise-embuscades` ; `--pirates` | 37 / 38 ; 34 / 36 | 0 |
| `--reprise-l` ; `--pirates` | 170 / 210 ; 115 / 137 | 0 |
| `--reprise-m` ; `--pirates` | 34 / 31 ; 32 / 25 | 0 |
| `--reprise-o` ; `--pirates` | 1 / 1 ; 2 / 2 | 0 |
| `tours_combines_mesure.py scenes 8 1500 --reprise-tous` | 7 393 | 0 |
| `tours_combines_mesure.py parties 21 60 --reprise-tous` | 13 293 | 0 |
| `robotron_mi_partie.py 11 40 -1 5 <mode> --reprise` : (base), `robots`, `construction`, `attaque`, `emigration`, `bombe`, `cargaison`, `cargaison-c3`, `cargaison-c4`, `robotron-cargaison`, `robotron-tirs` | 499, 495, 497, 494, 475, 510, 512, 484, 509, 499, 489 | 0 |

Rejouer :

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_lot_q_trajets.py
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --seul-d --base=7
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --reprise-d --pirates --base=7
mkdir -p /tmp/q/d_base && git archive 15dd049 | tar -x -C /tmp/q/d_base
(cd /tmp/q/d_base && PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py parties 21 60 --traces > ref.json)
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py parties 21 60 --traces > cand.json
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py --comparer ref.json cand.json
```

### Limites du bloc D

- Monde ou flotte neutre sur un trajet : lève toujours (`interaction_en_trajet_hors_tranche`,
  `embuscade_multiple_ou_neutre_hors_tranche`) ; c’est une limite, pas une règle : R02 § VII.2 dit que le joueur
  neutre « ne se défend jamais. Cependant, il fera des embuscades avec ses vaisseaux », mais son niveau d’ATT n’est
  pas tranché. L’embuscade neutre reste à faire dans un futur profil (rédaction corrigée après la revue du lot Q,
  NBL-D243, NBL-D244).
- Q25 : dans les profils sans embuscade de flotte, une flotte en guerre, immobile et sans ordre exclusif lève
  toujours : y introduire l’embuscade de flotte serait une règle nouvelle pour ces profils.
- Trajet qui revisite son départ ou son arrivée sur un monde d’embuscade : lève
  (`embuscade_revisite_extremite_hors_tranche`) ; des tours levaient avant pour une autre raison.
- Levées déplacées : un tour qui levait au trajet peut lever plus loin (`cargaison_populations_et_perte_de_vaisseaux`,
  `bombe_flotte_videe`) quand l’embuscade vide une flotte chargée ; ces règles restent hors tranche.
- Dépôt (NBL-D156) inchangé : le refus d’un trajet par un monde où sont publiées des protections ou une flotte en paix
  d’un autre camp devient excessif dans les profils de la règle (bloc E).
  *Relâché en partie par le bloc E* (NBL-D251) : protections d’un autre joueur non neutre dans le sous-cas mesuré, flotte
  publiée vide ; une flotte publiée armée (en paix ou alliée comprise, posture non publiée) reste refusée.
- Points d’un Robotron pour les vaisseaux détruits par ses protections en embuscade : comptés à la résolution, non
  recalculés au point de reprise (comme les autres points du poids 14, NBL-D226).
- Ordre exclusif des protections : aucun ordre de tir des VI ou VP n’existe ; le cas est vide.
- `Z m` avec forces tierces sur un trajet croisé : lève toujours (`annulation_embuscade_forces_tierces_hors_tranche`).
- Une auteure dont la part de perte est nulle n’est pas publiée ; le point de reprise la retrouve par le rejeu.
- Le combat du poids 14 et les tirs restent lus de leurs évènements au point de reprise (NBL-D226).

## Lot Q — bloc E

Lot Q, bloc E ([NBL-D250](../decisions/README.md) à [NBL-D261](../decisions/README.md)) : dépôt, refus excessifs et fuites (points Q27
à Q39 de l’inventaire, et relâchement de NBL-D156 permis par le bloc D). Seul le dépôt change, sur place (NBL-D55) :
`knowledge.validate` (donc l’aperçu), `GameTurns.submit` et la garde `_combat_guard.combat_guard`. Aucun fichier de la
résolution ni du point de reprise n’est touché ; codes de refus existants ; paramètres nouveaux facultatifs ; les
doubles de `BlockadeWindow`, `plan_piracy` et `_apply_piracy` ne sont pas touchés.

Règle (NBL-D70) : un refus n’est relâché que pour un sous-cas où la résolution ne lève jamais seule, au tour du lot
et aux trois tours suivants sans ordre ; l’information cachée (ordres d’autrui, mondes non observés, posture et
alliances d’autrui) reste l’exception connue. Une fuite est fermée en refusant au dépôt ce que la résolution lèverait.

### Règles

| Point | Décision | Code | Refus (mesure) avant → après | Nouvellement acceptés ; levées |
|---|---|---|---|---|
| Q37, NBL-D156 | Traversée d’un monde protégé d’un autre joueur non neutre, peuplé, sans autre ordre du lot sur lui ni sur la flotte (hors posture et apports), trajet sans revisite d’une extrémité, flotte sans population ni bombe : tolérée dans les profils des trajets croisés (NBL-D251) | `knowledge.shield_transit_tolerated` (dépôt et garde) | `tout` 452 → 245 ; `parite` 1 035 → 944 ; `parite-pirates` 337 → 301 | 154 ; 93 ; 36 — 0 levée réelle |
| NBL-D156 | Flotte d’un autre camp publiée vide, non visée par le lot : ne fait plus refuser (profils des trajets croisés) (NBL-D251) | `knowledge.transit_fleet_armed` | (compté avec la ligne précédente) | idem |
| fuite | Monde propre protégé que l’ouverture peut vider : refusé hors garde (NBL-D251) | `knowledge.own_shield_may_turn_neutral` | — | — |
| fuite | Monde neutre protégé « pris » par une émigration que le blocage du poids 1 peut refuser : refusé (NBL-D251) | `knowledge.emigration_may_be_blocked` | `parite-pirates` : levées des lots acceptés 13 → 12 | — |
| Q38 | MEVA du poids 12 déduite avant le trajet, quand les VC au poids 12 sont exacts (NBL-D256) | `knowledge.meva_before_route` | (profil non lançable, test) | — |
| Q29 | Tirs concentrés sur des protections acceptés dans tout profil de `combat_fallback_supported` (NBL-D254) | `knowledge.concentrated_protection_fire_refused` | `parite-pirates` 3 → 0 | 3 — 0 levée |
| Q33 | Plafond de toutes les technologies, d’après la fiche (niveau et crédit), et DEP après recherche, hors garde (NBL-D252) | `_combat_guard.fiche_research_refusals` (appelée par `submit`) | fuite fermée (tests) | — |
| Q34 | ALI au-delà de 1 sans renseignements : refusé partout (NBL-D253) | idem | `parite` 0 → 4 (4 levées réelles des lots acceptés fermées : 40 → 36) ; `parite-pirates` 0 → 3 (16 → 12, avec la ligne de l’émigration) | — |
| Q35 | Crédit non publié : écart accepté (NBL-D255) | — | — | — |
| Q36 | Le brouillon lit la classe et la CAR de la fiche (NBL-D257) | `PlayerTurn.fiche_role`, `fiche_car` ; `preview(own_role=, own_car=)` | (test) | — |
| Q39 | Protections mixtes versées par le lot : fuite fermée depuis P8 (NBL-D253) | — | aucune levée | — |
| Q30 | Bombe impossible même au plus haut (VC sous 25) : sans refus (NBL-D258) | `_combat_guard.bomb_build_idle` | `tout` 280 → 92 ; `dxr` 42 → 9 | 232 ; 34 — 0 levée réelle |
| Q28 | « D x R » qui prend le monde à coup sûr : transferts vers VP et VI acceptés (NBL-D259) ; *resserré après la revue* : aucune arrivée d’autrui possible au poids 5 ni robots constructibles par le propriétaire (NBL-D265) | `knowledge.robot_landing_certain` | `dxr` 806 → 508 ; après NBL-D265 : 802 | 268 — 0 levée ; après NBL-D265 : 2 — 0 levée |
| Q27 | Plusieurs chargements explicites dans la place et le stock au plus bas : acceptés (garde) (NBL-D260) | `_combat_guard.loads_share_stock` | `tout` 269 → 254 | 10 — 0 levée |
| Q31 | Dépendance du budget sous blocage resserrée au monde et aux flottes renforcées (NBL-D261) | `_combat_guard._budget_dependents` | `dxr` 132 → 115 ; `tout` 25 → 34 (parties divergentes) | 16 ; 1 — 0 levée |
| Q32 | Main-d’œuvre d’une mine robotisée : laissée (NBL-D250) | — | `tout` 96 → 105 (parties divergentes) | — |

Tests : `tests/test_lot_q_depot.py` (17 tests : relâchements, refus maintenus, levées sous `before_e`, galaxie 221
de `parite_fuzz.py --base=99`) ; tests adaptés : `test_gardes_relachees.py` (tirs concentrés hors garde),
`test_robotron_cargaison.py` (transferts sur un monde pris à coup sûr), `test_parite_depot_resolution.py` (trajet
par un monde protégé d’E sous `before_e` ; deux tirs du même auteur sur les mêmes protections ; `before_p8` et le
fuzz de P8 retirent aussi le bloc E, postérieur), `test_robotron_bombe.py` (bombe impossible acceptée, sans effet),
`test_cargaison_capture.py` (l’oracle de C4 écarte un monde où des robots émigrent au même poids 5 : règle des robots,
cas atteint parce que le dépôt change les parties tirées ; aucune levée). Suite complète : 1 857 tests, OK.

### Mesure

**Dépôt, refus avant et après** (`tests/gardes_mesure.py`, graine 11, candidat avec et sans `--avant-e`, même
processus d’outil ; pour `tout`, `parite` et `parite-pirates`, le côté `--avant-e` redonne à l’identique la sortie
de la référence `d7fb6fb` copiée dans `/tmp/q/e_base`, chacune dans son processus ; la famille `dxr`, nouvelle, n’existe
que du côté candidat). Les parties divergent dès qu’un lot change : seuls les lignes
« (nouveau) code » et leurs levées sont exactes ; les autres comptes sont des ordres de grandeur.

| Famille | Lots acceptés avant → après | Levées réelles des lots acceptés avant → après | Nouvellement acceptés | Levées réelles parmi eux (lot seul + 3 tours sans ordre) | Non observé |
|---|---|---|---|---|---|
| `tout 11 60` | 14 293 → 14 229 | 0 → 0 | 397 (trajet 154, bombe 232, chargements 10, budget 1) | 0 | 2 (`traversee_trou_noir_hors_tranche`) |
| `parite 11 400` | 16 749 → 16 801 | 40 → 36 | 93 (trajet) | 0 | 1 (`surpopulation_et_mine_hors_tranche`, monde non observé) |
| `parite-pirates 11 400` | 6 481 → 6 500 | 16 → 12 | 39 (trajet 36, tirs concentrés 3) | 0 | 0 |
| `dxr 11 3000` | 4 781 → 4 785 | 3 → 3 | 318 (« D x R » 268, bombe 34, budget 16) | 0 | 0 |

Refus par code, avant → après (lots refusés ; refus excessifs entre parenthèses) :

| Code | `tout` | `parite` | `parite-pirates` | `dxr` |
|---|---|---|---|---|
| `interaction_en_trajet_hors_tranche` | 452 (346) → 245 (154) | 1 035 (590) → 944 (501) | 337 (205) → 301 (169) | 14 (2) → 14 (2) |
| `vc_de_bombe_insuffisants` | 280 (259) → 92 (91) | — | — | 42 (42) → 9 (9) |
| `ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche` | 1 (1) → 1 (1) | — | — | 806 (660) → 508 (415) |
| `budget_sous_blocage_hors_tranche` | 25 (25) → 34 (31) | — | — | 132 (127) → 115 (110) |
| `conflit_chargement_mp_hors_tranche` | 269 (144) → 254 (153) | — | — | 1 (0) → 1 (0) |
| `tirs_concentres_protections_hors_tranche` | — | — | 3 (3) → 0 | — |
| `niveau_ali_hors_tranche` | 1 (0) → 0 | 0 → 4 (0) | 0 → 3 (0) | 2 (0) → 2 (0) |
| `quantite_chargement_mp_hors_tranche` | 1 472 (89) → 1 382 (87) | 184 (0) → 185 (0) | 69 (0) → 69 (0) | 4 (1) → 4 (1) |
| `main_d_oeuvre_miniere_hors_tranche` | 96 (76) → 105 (84) | — | — | 9 (0) → 9 (0) |

Le premier candidat du relâchement des trajets, sans la condition « aucune revisite d’une extrémité », acceptait un
lot (sur 94) qui levait `embuscade_revisite_extremite_hors_tranche` ; la condition l’exclut.

**Fuzz** (`parite_fuzz.py 300`, référence et candidat dans deux processus ; levées dues aux ordres, tous profils) :

| Base | Sans Pirate : référence → candidat | `--pirates` : référence → candidat |
|---|---|---|
| 20261213 | 185 → 186 | 44 → 44 |
| 7 | 202 → 202 | 48 → 48 |
| 99 | 222 → 221 | 49 → 49 |

Taux de refus par ordre tiré (`/tmp/q/e_tools/fuzz_diff.py`, `before_e` puis candidat, mêmes galaxies) : 44,48 % →
44,33 %, 44,54 % → 44,40 %, 44,67 % → 44,54 % ; avec le Pirate 41,11 % → 40,97 %, 41,75 % → 41,62 %, 41,78 % →
41,70 %. Toute galaxie dont la trace change a été examinée : le trajet nouvellement accepté se résout, ainsi que le
tour sans ordre qui suit ; les tirages du tour 6 divergent ensuite et lèvent ou non sur les fuites connues de la
surpopulation (`surpopulation_a_l_arrivee`, `surpopulation_et_mine_hors_tranche`, levées des lots acceptés déjà
présentes dans la référence) : trois galaxies en plus, trois en moins. Le premier passage a trouvé la galaxie 221
(`--base=99`, `mines-conventions/1`) : une flotte vide relâchée y masquait une fuite de l’exception de NBL-D156
(émigration bloquable), fermée depuis (NBL-D251) ; 0 écart de ce type au second passage.

**Tours combinés et mi-partie** (référence et candidat dans deux processus) :

| Mesure | Référence | Candidat |
|---|---|---|
| `tours_combines_mesure.py scenes 8 3000` | 13 004 paires, 1 896 triplets, 0 levée | 13 006 paires, 1 897 triplets, 0 levée |
| `tours_combines_mesure.py parties 21 60` : `lot_seul_leve` | 40 | 39 |
| idem : paires et tous levés (information cachée entre joueurs) | 12 ; 13 | 6 ; 6 |
| `robotron_mi_partie.py 11 40 -1 5 <mode>`, onze modes : lots seuls levés (tous classés `monde_non_observe`) | 58 | 51 |
| idem : tours combinés levés (`fuzz` ; `bot`) | 66 ; 110 | 49 ; 124 |

Dans `parties 21 60`, chaque lot seul qui lève a été redéposé sous `before_e` (`/tmp/q/e_tools/tc_dig.py`) : 37 sur 39
étaient acceptés tels quels par le dépôt d’avant ; les deux autres contiennent un ordre nouvellement accepté et lèvent
`traversee_trou_noir_hors_tranche` (trou noir non observé : information cachée).

**Reprises** (candidat ; un faux refus est un tour légitime refusé par le point de reprise) :

| Outil | Tours repris exacts | Faux refus |
|---|---|---|
| `parite_fuzz.py 300 --reprise-tous`, bases 20261213 / 7 | 6 943 / 6 920 | 0 |
| idem `--pirates` | 2 342 / 2 336 | 0 |
| `tours_combines_mesure.py scenes 8 1500 --reprise-tous` | 7 396 | 0 |
| `tours_combines_mesure.py parties 21 60 --reprise-tous` | 13 237 | 0 |
| `robotron_mi_partie.py 11 40 -1 5 <mode> --reprise` : (base), `robots`, `construction`, `attaque`, `emigration`, `bombe`, `cargaison`, `cargaison-c3`, `cargaison-c4`, `robotron-cargaison`, `robotron-tirs` | 493, 501, 503, 477, 516, 493, 497, 503, 509, 482, 505 | 0 |

Rejouer :

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_lot_q_depot.py
PYTHONPATH=src:tests python3 tests/gardes_mesure.py parite 11 400
PYTHONPATH=src:tests python3 tests/gardes_mesure.py parite 11 400 --avant-e
PYTHONPATH=src:tests python3 tests/gardes_mesure.py dxr 11 3000
mkdir -p /tmp/q/e_base && git archive d7fb6fb | tar -x -C /tmp/q/e_base
(cd /tmp/q/e_base && PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --base=99)
PYTHONPATH=src:tests python3 tests/parite_fuzz.py 300 --base=99
```

### Limites du bloc E

- Flotte d’un autre camp publiée armée sur un monde traversé, dans les profils sans embuscade de flotte : toujours
  refusée, même en paix ou alliée (posture et alliances d’autrui non publiées, R5) ; la résolution la tolère en paix.
- Traversée d’un monde protégé : refusée hors du sous-cas de NBL-D251 (monde neutre, monde que l’ouverture peut vider,
  revisite d’une extrémité, flotte qui transporte populations ou bombe, autre ordre du lot sur le monde ou la flotte,
  profils hors des trajets croisés). Une traversée concertée hors de ce sous-cas (Q37) reste refusée.
- Q32 : main-d’œuvre d’une mine robotisée, refus toujours excessif en partie (NBL-D250).
- Q27 : bornes de P6 du chargement (VC et VT reçus au poids 11, CAR investie au même tour) et de la surpopulation
  (émigrants que P7 peut retenir) non relâchées ; dans la garde, `quantite_chargement_mp_hors_tranche` reste large.
- Q30 : entre les bornes (VC au plus haut ≥ 25, au plus bas < 25), `vc_de_bombe_insuffisants` reste refusé.
- Q31 : le budget sous blocage reste refusé dès qu’un ordre vise le monde ou une flotte renforcée.
- Q33, Q34 : l’aperçu ne lit pas la fiche de recherche ; ces refus n’apparaissent qu’au dépôt et encadrent le crédit
  du joueur (Q35, NBL-D255 ; publication reportée avec R4).
- Les levées des lots acceptés qui demeurent dans `parite` (36 : surpopulation, `embuscade_revisite_extremite_hors_tranche`,
  un conflit de chargement) figurent déjà dans la référence et sont hors du périmètre du bloc.
- Q28 (revue du lot Q) : NBL-D259 supposait que seuls les ordres du propriétaire jouent et ne peuvent que réduire ;
  une émigration de robots ou de populations d’un autre joueur (ou du propriétaire depuis un voisin) au poids 5
  rejoint le conflit (NBL-D234) et faisait lever un lot accepté (`protection_de_monde_neutre_hors_tranche`). Corrigé
  par NBL-D265 (voir « Lot Q — corrections de la revue »).

## Lot Q — bloc F

Lot Q, bloc F ([NBL-D262](../decisions/README.md) à [NBL-D264](../decisions/README.md)) : interface du brouillon et de l’aperçu (points
Q40 à Q42 de l’inventaire). Ni la résolution, ni le dépôt (`knowledge.validate`, `GameTurns.submit`, garde), ni le
format publié ne changent : tout ordre composé dans le brouillon est confronté aux choix du serveur
(`_draft_web._order`) puis jugé par `knowledge.validate`, comme au dépôt. Le seul ajout côté moteur est un prédicat
de lecture, `coloniser.hidden_blockade_supported`, extrait sans changement de `hidden_budget_supported`.

### Q40 — ordres proposés

Inventaire des actions du moteur (`coloniser.Action`) absentes du brouillon avant le bloc, et proposition retenue :

| Ordre | Code historique | Avant | Proposé quand (rapport publié) | Groupe |
|---|---|---|---|---|
| `annuler_embuscade` | Z m | ordre structuré seulement | son propre monde, profil M10d et suivants | monde |
| `declarer_jihad` | J:j | ordre structuré seulement | Missionnaire, joueur rencontré | ordres généraux |
| `emigrer_convertis` | M_m E x C M_n | ordre structuré seulement | son monde non robotisé avec convertis publiés | monde |
| `emigrer_populations` | M_m E x P M_n | ordre structuré seulement | son monde non robotisé | monde |
| `decharger_pc` | F_f D (x) PC | ordre structuré seulement | flotte propre qui porte des MP, monde ordinaire | flotte |
| `tir_populations` | F_f * P | ordre structuré seulement | flotte non vide en orbite d’un monde d’autrui vu au tour, non minier | flotte |
| `tir_industries` | F_f * I | ordre structuré seulement | idem | flotte |
| `charger_convertis` | F_f C (x) C | admis, jamais proposé | Missionnaire, son monde humain avec ses convertis, place libre | flotte |
| `charger_populations` | F_f C (x) P | admis, jamais proposé | son monde humain, place libre | flotte |
| `decharger_convertis` | F_f D (x) C | admis, jamais proposé | son monde, flotte qui porte des convertis | flotte |
| `decharger_populations` | F_f D (x) P | admis, jamais proposé | son monde, flotte qui porte des populations | flotte |

Après le bloc, `drafts.DRAFT_ACTIONS` couvre toutes les actions du moteur. Les quantités de « D (x) PC » et de la
cargaison sont facultatives (`OPTIONAL_QUANTITY`), comme pour les MP. Chaque formulaire porte la phase et les
conditions de l’ordre. Les textes manquants des conditions de l’aperçu (« Z m », « J:j », « E x C », « E x P ») sont
ajoutés : un aperçu qui en contenait échouait.

### Q41 — refus possible au poids 1

`knowledge.weight_one_exposure` (NBL-D263) rejoue NBL-D160 sur le budget au pire de chaque monde propre (pertes
d’ouverture maximales, toutes les flottes d’un autre camp en orbite supposées en guerre et non alliées) et désigne
les ordres que ce pire cas refuse. Ils portent la condition « Refus possible à la phase 1 » dans la liste du
brouillon, dans l’aperçu (avec le budget au pire de chaque monde) et dans le rappel avant envoi. Exemple des recettes
de P7 : N, à E, 10 UP publiées, 2 VI, et FA, 8 VC d’A : au pire 6 UP. « C 5 DEP » puis « C 2 VI » : le second est
signalé ; si FA est en guerre, c’est exactement lui que la résolution refuse.

### Q42 — alliances

Formulaire unique « Alliances » (déclaration, joueur connu), parmi les ordres généraux ; modification présélectionnée.

### Pour la refonte de l’interface

Règle du propriétaire : les ordres se créeront sur l’écran de la carte ; seuls les ordres généraux
(`drafts.GENERAL_ORDERS` : déclarations de pilleur, de chargeur de MP ou de populations, alliances, Jihad) pourront
rester ailleurs. Devront donc migrer vers la carte tous les formulaires « par monde » de `_draft_html._entry`,
y compris ceux du bloc F (« Z m », « E x C », « E x P », « D (x) PC », tirs de R9, cargaison de C5), les itinéraires
et les ordres de trésor. Le signal de Q41 devra suivre les ordres de production sur la carte et rester dans le rappel
avant envoi. Le bouton « Calculer l’aperçu », retiré par l’écran de vérification avant envoi, n’est pas rétabli :
l’aperçu complet n’est atteint que par l’opération `apercu`.

### Mesure

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_lot_q_interface.py -v
PLAYWRIGHT_BROWSERS_PATH=/tmp/pwb NEBULA_PYTHON=python3 NODE_PATH=/tmp/pw/node_modules \
  node --test tests/browser/recette_lot_q_interface.test.cjs
```

### Limites du bloc F

- Aucune maquette (consigne du propriétaire) : formulaires sobres dans le style du brouillon, en attendant la refonte.
- Les propositions du brouillon restent prudentes ou larges selon le rapport : un ordre proposé peut être refusé par
  `validate` (ex. quantité de PC au-delà de la cargaison connue) ; un ordre possible sur une information non publiée
  (monde pris au même tour, convertis d’une Foi arrivés au poids 5) n’est pas proposé et se dépose encore en ordre
  structuré.
- Q41 : le pire cas ignore une flotte d’autrui arrivée en orbite sans être publiée, et le budget au pire d’un monde
  hors du rapport ; il ne signale pas les ordres qui dépendent d’un ordre refusé (Limites de P7). Il ne lit ni les
  alliances d’autrui ni les postures (non publiées, R5).
- Q42 : le registre des alliances n’est pas publié (R5) : pas d’état courant affiché.
- Le Jihad n’est proposé qu’avec la classe du contexte de dépôt (`own_role`, profils du Missionnaire) ; sans
  contexte de dépôt, il reste un ordre structuré.

## Lot Q — corrections de la revue

Revue indépendante du lot Q : un défaut majeur (Q28) et deux mineurs, plus une rédaction ([NBL-D265](../decisions/README.md) à
[NBL-D267](../decisions/README.md), NBL-D243 et NBL-D244 reformulées).

| Point | Décision | Code | Effet |
|---|---|---|---|
| Q28, majeur | Prise « certaine » d’un « D x R » seulement sans arrivée possible d’un autre joueur au poids 5 (voisin d’autrui ou non vu au tour, flotte d’autrui en orbite) ni robots que le propriétaire peut construire au poids 3 ; sinon refus de NBL-D144 (NBL-D265) | `knowledge.robot_landing_certain` (`foreign_fleets` facultatif) | dépôt plus strict ; les deux reproductions de la revue sont refusées |
| Robots construits | Comptés dans la force du propriétaire contre un seul « D x R », avant le conflit (R02 § VIII.1 p. 46) ; NBL-D114 (profils non lançables `robotron-cargaison/1`, `robotron-tirs/1`) (NBL-D266) | `coloniser._resolve_robot_emigrations` ; `_checkpoint._valid_robot_emigration_clashes` | P garde P0 (4 robots) au lieu de le céder à M avec 6 |
| Point de reprise | Les phases des évènements publiés ne reculent jamais (NBL-D267) | `_checkpoint._valid_event_phases_ordered` | contrefaçons de déplacement entre étapes refusées |
| Rédaction | Levée de l’embuscade neutre : limite et non règle (R02 § VII.2 : « il fera des embuscades avec ses vaisseaux ») ; maintenue, à faire dans un futur profil ; dans les profils sans embuscade de flotte, NBL-D244 ne s’applique qu’aux protections | `docs/decisions.md` | — |

### Mesure

**Dépôt** (`tests/gardes_mesure.py`, `5d4b8d2` dans `/tmp/lotq_fix/base` puis candidat, chacun dans son processus ;
« (nouveau) » : lots acceptés que le dépôt d’avant le bloc E refusait sous ce code, et leurs levées) :

| Famille | Refus `ordre_sur_monde_dispute…` avant → après | « (nouveau) » `ordre_sur_monde_dispute…` avant → après ; levées réelles | Levées des lots acceptés avant → après | Nouvellement acceptés par rapport à `5d4b8d2` |
|---|---|---|---|---|
| `dxr 4242 3000` | 527 → 774 | 242 → 1 ; 0 | 1 → 1 | 0 |
| `dxr 11 3000` | 508 → 802 | 268 → 2 ; 0 | 3 → 3 | 0 |
| `tout 11 60` | 1 → 1 (sortie identique) | — | 0 → 0 (56 « non observé », inchangé) | 0 |

**Reprises** (candidat, avec une sonde qui contrôle l’ordre des phases sur chaque résultat de `resolve_turn` : 0 recul
sur 371 362 résultats ; faux refus : 0) :

| Outil | Tours repris exacts | Faux refus |
|---|---|---|
| `parite_fuzz.py 300 --reprise-tous --base=4242` / `--base=31337` | 6 900 / 6 924 | 0 |
| idem `--pirates` | 2 333 / 2 315 | 0 |
| `tours_combines_mesure.py scenes 4242 1500 --reprise-tous` | 7 471 | 0 |
| `tours_combines_mesure.py parties 21 60 --reprise-tous` | 13 237 | 0 |
| `robotron_mi_partie.py 11 40 -1 5 <mode> --reprise`, onze modes | 493, 501, 503, 477, 516, 493, 497, 503, 509, 482, 505 | 0 |

Les comptes de reprise sont ceux du bloc E et de la revue : aucune partie tirée ne change. Dans `robotron-cargaison`
et `robotron-tirs` en mi-partie, aucun tour ne réunit un « D x R » seul et des robots construits par le propriétaire
du monde visé : la règle de NBL-D266 n’est exercée que par les tests.

**Contrefaçons** (outils de la revue, `/tmp/rev_q/tools`) : `forge_fuzz.py 31337 40 pilote-ordinaire/6 --kinds=…`
(79 tours, 275 mutations) : `capture_emigration:move` 0 acceptée (5 dans la revue) ; `forge2.py scenes 4242 1500`
(7 471 tours, 44 826 mutations) : `capture_emigration:move` 0, `renfort_robots:move` 0, `capture_robots:move` 2. Une
contrefaçon acceptée passe par construction le contrôle global : les déplacements encore acceptés restent dans une
même étape (ex. deux `capture_robots` ou `deplacement` du même poids échangés). Les autres mutations acceptées
(suppressions, doublons, montants d’évènements que le point de reprise ne recalcule pas : croissance, blocage,
tirs de flotte…) sont hors du périmètre de ces corrections, comme dans la revue.

### Limites des corrections

- Q28 : le relâchement de NBL-D259 devient rare (voisins rarement vus au tour) ; il pourrait être élargi en lisant
  les mondes d’autrui non reliés à une source possible (robots, population), au prix de nouvelles hypothèses.
- NBL-D267 : un déplacement d’évènement à l’intérieur d’une même étape n’est contrôlé que par les contrôles d’étape
  existants (captures par émigration, blocs rejoués, trajets).
- Embuscade du joueur neutre (flottes et protections) : toujours levée, à faire dans un futur profil.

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
- **Hors blocage (levé par P5).** `capture-ordinaire/1` gardait ses refus de main-d’œuvre
  minière (170 sur 1 000 galaxies) : il n’a ni blocage ni D08. Depuis P5, D13 s’y applique
  à la mise au point, avec la même limite que P4 (activité non publiée, sans effet sur le budget).
- **Garde Robotron prudente.** La garde du dépôt de `robotron-combat/1` et
  successeurs refuse encore les lots qui faisaient lever la base
  (`main_d_oeuvre_miniere_hors_tranche`), et l’instantané garde la réserve
  d’une mine robotisée industrielle (NBL-D76). Depuis P2, elle ne refuse plus au
  titre du blocage variable, et depuis P3 plus au titre des enveloppes ni d’une
  mine disputée ; mais son contrôle de capture tient toujours pour risqué le
  changement de camp d’un monde industriel, que la base sait résoudre depuis P1
  et P2 (`capture_en_orbite_hors_tranche`), et elle refuse le départ d’une flotte
  vidée par son propre lot (`deplacement_flotte_videe_hors_tranche`). Refus
  devenus excessifs, *relâchés par le lot G* (NBL-D194 à NBL-D196) ; la main-d’œuvre d’une
  mine robotisée reste gardée.
- **Enveloppes et projection (P3).** Dans les profils sans D15 propre, une
  enveloppe prise par les règles complètes compte comme présence de son
  propriétaire dans la projection des rencontres, comme toute enveloppe que la
  base attribuait déjà. Une enveloppe qui reste en orbite peut être visée par un
  tir accepté au dépôt et lever `combat_flotte_vide_hors_tranche` : +72 sur
  les 12 profils mesurés. Levé par P8 : le tir est sans effet (NBL-D164).
- **Limite de NBL-D51 étendue.** Là où D13 s’applique (v6, v7,
  `rapport-chargements-mp/1` et les autres profils du blocage dotés de D13),
  une mine dont l’assiégeant passe en paix au poids 1 reste limitée par
  l’`active` publié au tour précédent, alors qu’un monde ordinaire retrouve
  tout son budget.
- **Aperçu du tour 1 (NBL-D104).** Le brouillon web, qui ne lit que le rapport,
  garde la condition `cout_classe_non_publie` et le bas de la fourchette : il accepte
  un lot que le dépôt refuse ensuite avec le coût de la classe. Le dépôt, lui, lit
  la classe propre aussi pour le plafond DEP et les transformations en VT du Marchand. *Levé par le lot Q, bloc E* (Q36,
  NBL-D257) : l’aperçu du brouillon lit la classe et la CAR de la fiche ; restent hors de l’aperçu les refus de
  recherche fondés sur le crédit (NBL-D252).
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
  refus suivants, surtout le blocage variable avec ordres, levé par P2. L’aperçu
  ignore toujours la posture adverse : une mine assiégée faisait refuser
  `budget_de_production_insuffisant`, comme un monde ordinaire. P2 libérait à
  son tour des tours qui atteignaient ce refus, devenu le premier ou le deuxième des
  profils lançables avec `interaction_en_trajet` (P6). Depuis P7, seuls les ordres
  qui ne tiennent plus dans le budget du poids 1 sont refusés.
- **Relevé de fin de tour (P2).** La mise au point lit le relevé repris après le
  poids 17 : une flotte arrivée au poids 14 bloque l’activité publiée alors qu’elle
  n’a pas gêné les dépenses des poids 2 à 7, et une flotte partie la libère alors que
  le budget du tour restait réduit. Sans D13 propre au profil, seuls l’activité
  publiée et le motif de score `industries_actives` en dépendent ; avec D13, elle
  limite aussi le budget du tour suivant (NBL-D51).
- **Protections mixtes créées par le lot (NBL-D155).** Dans `tirs-protections/1` à `pilote-ordinaire/5`
  (colonnes `mines-conv/1`, `p4`, `p5` de `repartition_protections_mixtes_hors_tranche`) et dans la chaîne du
  Missionnaire, l’aperçu n’annonce `protections_mixtes_destruction_totale_a_verifier` que pour des VI et VP
  publiés ; un lot qui verse lui-même des VI ou des VP au monde visé avant son tir peut lever sans cette condition.
  Ces profils n’ont pas l’invariant NBL-D70 et restent inchangés ; les profils de la garde (`robotron-combat/1` et
  suivants) refusent désormais ce cas au dépôt. Le différentiel `parite_fuzz.py 300 --traces` du lot est identique.
  *Sans objet depuis P8* (lot Q, bloc E, Q39, NBL-D253) : tous ces profils ont `combat_fallback_supported` ; la base
  répartit selon D12 sans lever.
