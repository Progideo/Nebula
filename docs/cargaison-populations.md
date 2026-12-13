# Cargaison de populations — plan et lot C1

Mécanique commune à toutes les classes : une flotte transporte des populations (non-convertis N, convertis C et
P, robots R) en plus des MP. Préalable du chargement de robots (R8) et du transport de convertis du
Missionnaire. Décisions [NBL-D108 à NBL-D113](decisions.md).

## Sources

[PDF R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) :

| Référence | Contenu |
| --- | --- |
| § V.3 pp. 23–24 | Cargaison mixte (`[2,7N,3C,2R]`) ; ordres « F_f C (x) MP/P/N/C/R » et « F_f D (x) MP/P/N/C/R » ; pour charger, « il faut être propriétaire du monde » ou chargeur déclaré ; décharger des populations : propriétaire, déchargeur déclaré, ou monde sans population (prise du monde) ; robots et humains déchargés ensemble s’entre-tuent, « il en va de même si des populations humaines sont déchargées sur un monde robotisé » ; « C x P » et « D x P » gardent la proportion C/N |
| § IV.3.5 p. 18 | Place : 1 par VC, CAR par VT (4 VC et 2 VT à CAR 3 portent 10) |
| § IV.4 p. 18 | Statistiques « Cargaison transportée » distinctes des « Populations » |
| § IV.6 p. 21 | Arrivées : au plus 10 au-delà de la limite du monde |
| § VI.1 p. 27 | Empereur : 1 point par 10 populations contrôlées (sur ses mondes) |
| § VII.1.2 p. 37 | Défense d’une flotte multipliée par (1 + cargaison / place) ; VC détruits d’abord pour garder la plus grande cargaison |
| § VII.3.3 p. 42 | Déclarations « CP:j », « DP:j », « NCP », « NDP » (chargeur, déchargeur de populations) |
| § VIII.1 pp. 46–47 | Poids 5 : émigration et déchargement des populations, « comptées comme des populations émigrées » ; poids 13 : chargement des MP, puis des populations N, C, R, et résolution des conflits de chargement |
| p. 52 | Notation `F_8 "..." [4N]=3T` pour ses flottes ; `[?]=3` pour celles des autres |

## État du code avant C1

`Fleet` ne porte que des MP (`cargo_mp`). Le chargement de MP (poids 13, `_logistics_turn.plan_mp`), les
déclarations de chargeur de MP et les PC (M5) existent. Aucun profil ne transportait de population : les
documents du Missionnaire (« C x C », « D x C », « C x P », « D x P ») et du Robotron (R8) notaient cette limite.
Le combat (`duel.NavalForce`) connaît une cargaison homogène, les MP.

## Plan

| Lot | Périmètre | Sources | Résultat attendu |
| --- | --- | --- | --- |
| **C1** (ce lot) | Profil `cargaison-populations/1` (base R7) ; « F_f C (x) N » au poids 13 après les MP et « F_f D (x) N » au poids 5 sur son propre monde, place et limite d’arrivée ; cargaison dans l’instantané, le résultat, le point de reprise, le rapport (propriétaire seul) et le brouillon ; le reste hors tranche, refusé au dépôt quand prévisible | § V.3 ; § IV.3.5 ; § IV.6 ; § VIII.1 | NBL-D108 à NBL-D113 |
| C2 | Combat et pertes d’une flotte chargée : cargaison totale (MP + populations) dans la défense, partage de la perte, flotte détruite ou capturée ; sondage et cession de vaisseaux d’une flotte chargée | § VII.1.2 p. 37 ; § VII.4 ; NBL-D19 | Levées `tir_sur_cargaison_populations_hors_tranche` et `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` retirées ; arbitrage du partage MP/populations |
| C3 | Déclarations « CP:j », « DP:j », « NCP », « NDP » ; chargement et déchargement sur le monde d’autrui ; chargements concurrents (plusieurs flottes, plusieurs joueurs) | § V.3 ; § VII.3.3 ; § VIII.1 p. 47 | Partage du stock de population, comme celui des MP (lot des chargements concurrents) |
| C4 | Déchargement sur un monde sans population : prise du monde | § V.3 p. 24 | Capture par déchargement, articulée avec l’émigration (NBL-D13) |
| C5 | Convertis : « C x C », « D x C », « C x P », « D x P » (prorata NBL-D53), sur la chaîne du Missionnaire (maillon reprenant `population_cargo_supported`) | § V.3 ; § VI.3 | Convertis transportés, Foi à l’arrivée |
| R8 | Robots : « C x R », « D x R » ; conflit robots–humains au déchargement | § V.3 ; § VI.5.1 ; § VIII.1 | Reprend C1 (et C2 si possible) dans la chaîne du Robotron |

Chaque lot reprend le précédent dans un nouveau profil ; la matrice des `*_supported` et d’`action_supported`
des profils existants reste identique. Restent hors du plan : trous noirs et cargaison (traversée refusée dans la
chaîne), piratage et cadeaux d’une flotte chargée (classes absentes de la chaîne).

## Lot C1

- **Profil** : `cargaison-populations/1`, prédicats `robotron_population_cargo_supported` et
  `population_cargo_supported` ; `robotron_bomb_supported` vaut aussi pour lui. Actions
  `charger_non_convertis` et `decharger_non_convertis` (catalogue : poids 13 et 5, non exclusives).
- **État** : `Snapshot.population_cargo` / `Resolution.population_cargo`, `PopulationCargo(fleet, count)` ;
  `None` hors du profil (empreinte du lot gelé et point de reprise sans le champ). Contrôle d’instantané
  `check_population_cargo` : tri, flotte connue et possédée, MP + non-convertis dans la place, pas de bombe à bord.
- **Résolution** : poids 5, `_unload_populations` (arrivées d’émigrants) ; poids 13, MP puis
  `_load_populations` ; chaque phase vérifie qu’une flotte chargée ne perd ni vaisseau ni propriétaire
  (`_follow_population_cargo`) ; un tir sur une flotte chargée lève avant le poids 14.
- **Dépôt et aperçu** : `_population_cargo_diagnostics` (propre monde vu au tour, mine, monde robotisé,
  cargaison, limite d’arrivée) et `population_cargo_refusals` (mêmes codes qu’à la résolution) ; garde de R2 :
  place des MP diminuée des non-convertis, déchargements comptés dans les arrivées. Conditions d’aperçu :
  possession aux poids 5 et 13, déchargement avant déplacement, comptés comme émigrés, MP d’abord, un habitant reste.
- **Publication** : `OwnPopulationFleet` au seul propriétaire ; page de rapport
  « FE · 3 VC + 2 VT · 0 MP + 5 non-convertis en cargaison » ; l’ouverture du tour suivant vérifie la cargaison
  contre le résultat et contre les rapports publiés.
- **Pilote et reprise** : `local_pilot` amorce `population_cargo=()` et le transmet d’un tour à l’autre ; le point
  de reprise décode le champ strictement et vérifie la cargaison finale (ouverture − déchargements + chargements,
  dans la place).
- **Brouillon web** : « Charger / Décharger des populations non converties », quantité facultative, sur son
  monde ordinaire non robotisé ; déchargement proposé aux seules flottes chargées.

### Mesures

Invariant de NBL-D70 (un lot accepté, résolu seul puis suivi de trois tours sans ordre, ne lève jamais, sauf
information cachée), sur les vrais rapports publiés :

| Générateur | Tirage | Lots acceptés | Levées d’un lot seul |
| --- | --- | --- | --- |
| Recette (`run_fuzz` avec `cargo_state`, `cargo_orders`, `check_turn` et `foreign_fire`, trois tours sans ordre) | graines 1 à 12, 800 parties chacune | 46 555 (78 760 ordres ; 9 959 chargements et 5 264 déchargements acceptés au dépôt) | 0 ; 220 par un monde non observé (196 `emigration_vers_monde_robotise_hors_tranche`, 13 `interaction_en_trajet_hors_tranche`, 9 `surpopulation_et_mine_hors_tranche`, 2 `surpopulation_a_l_arrivee`) ; 158 par information cachée, tous `tir_sur_cargaison_populations_hors_tranche` (le lot passe sans ses tirs sur des flottes étrangères) |
| Mi-partie (`tests/robotron_mi_partie.py <graine × 1000> 150 7 4 cargaison`) | graines 11 000 à 14 149, 600 parties | 7 287 (50 390 ordres ; 2 594 chargements et 1 321 déchargements acceptés) | 0 ; 68 par un monde non observé ou un trou noir (33 `interaction_en_trajet_hors_tranche`, 29 `traversee_trou_noir_hors_tranche`, 5 `surpopulation_et_mine_hors_tranche`, 1 `emigration_trou_noir_hors_tranche`) ; 3 `tir_sur_cargaison_populations_hors_tranche` par information cachée |

Recette : 6 872 chargements et 4 270 déchargements résolus ; 27 490 tours sans ordre tous résolus ; aucune
cargaison incohérente (ouverture − déchargements + chargements), au-delà de la place ou publiée différemment de
l’instantané ; aucune fuite de cargaison ni d’événement de cargaison dans le rapport d’un autre joueur ; rejeu
identique ; contrôles de R3 à R7 (robots, bombes, points) à zéro. Lots combinés : seules des levées d’information
cachée entre joueurs (dont 151 `tir_sur_cargaison_populations_hors_tranche`) ; aucun
`cargaison_populations_et_perte_de_vaisseaux_hors_tranche`. Mi-partie : 4 493 chargements et 2 838 déchargements
résolus, aucune partie arrêtée.

Après la revue (tir conditionnel tranché au poids 14, § VII.1.3 p. 39), à tirage égal avant/après : recette,
graines 1 à 3, 200 parties chacune, `tir_sur_cargaison_populations_hors_tranche` d’un lot seul passe de 9 à 3
(lots combinés : 9 à 3) ; fuzz du réviseur, graines 1 à 3, 40 parties, de 12 à 4 (combinés : 13 à 4) ;
mi-partie, graines 11 000 et 12 000, 30 parties, aucun avant comme après. Toujours 0 levée d’un lot seul hors
monde non observé et information cachée ; les tirs restants sont tous directs ou conditionnels déclenchés.

Échantillon de la suite (`tests/test_cargaison_populations.py`, `FuzzTests`) : recette, graine 1, 40 parties ;
mi-partie, graine 17, 2 parties (environ 3 s).

**Matrice** : `*_supported` et `action_supported` des 95 profils existants (94 nommés et le profil par défaut)
identiques à `main` (5b45157) ; seul `cargaison-populations/1` s’ajoute, avec les deux prédicats et les deux
actions nouveaux.

**Fuzz différentiel** contre `main` (5b45157), `tests/parite_fuzz.py 300 --traces`, profils par défaut, Pirates
et chaîne du Robotron (`--profils=robotron-destructions/1,…,robotron-bombe/1`) : 6 900 galaxies, 19 746 tours
résolus, toutes identiques. L’empreinte d’un `Resolution` hachait son `repr`, où le nouveau champ apparaît
(`population_cargo=None`) : la trace du candidat retire ce seul texte avant de hacher ; aucun autre champ ne change.

### Limites

- Une flotte chargée ne tire pas, ne sonde pas, ne cède pas de vaisseaux, ne lance pas de robots et ne construit
  pas la bombe (refus au dépôt, prudents : une flotte entièrement déchargée au poids 5 reste « chargée à
  l’ouverture »). Un tir direct d’un autre joueur sur une flotte chargée arrête la résolution : information
  cachée, intervention de l’arbitre jusqu’à C2. Un tir conditionnel ne l’arrête que s’il part, c’est-à-dire si
  le propriétaire de la cible commet une agression (§ VII.1.3 p. 39) ; le moteur le tranche au poids 14.
- Face à un tir direct adverse, le propriétaire n’évite la levée qu’en déchargeant toute la cargaison au poids 5,
  sur son propre monde et sous le plafond + 10. Fuir ne sert à rien (« FK T FE » avec « FE MM M0 » lève : la
  cible est visée avant le mouvement) ; en transit, ou à la limite d’arrivée, il n’a aucun moyen. **Ce profil ne
  doit pas être ouvert en partie réelle avant C2** (combat d’une flotte chargée), à traiter avant R8 et C3.
  Piste pour C2 : résolution partielle, la cible défendant avec sa cargaison totale (§ VII.1.2 p. 37), levée
  seulement si la place restante devient inférieure à la cargaison.
- La garde du dépôt compte, pour la place d’un chargement de MP au poids 13, les non-convertis présents à
  l’ouverture même s’ils sont déchargés au poids 5 (refus prudent) : le déchargement peut échouer (monde perdu à
  l’ouverture) et laisser la cargaison à bord.
- Le brouillon ne propose « Charger » que si le monde a plus d’un habitant et si la flotte peut avoir de la
  place : la CAR n’étant pas dans la vue publiée, une flotte avec des VT est toujours proposée.
- Un seul chargement de populations par joueur et par monde ; ni monde d’autrui, ni déclaration (C3).
- Ni convertis (C5), ni robots (R8), ni déchargement sur un monde vide (C4).
