# Cargaison de populations — plan, lots C1 et C2

Mécanique commune à toutes les classes : une flotte transporte des populations (non-convertis N, convertis C et
P, robots R) en plus des MP. Préalable du chargement de robots (R8) et du transport de convertis du
Missionnaire. Décisions [NBL-D108 à NBL-D113](decisions.md) (C1) et [NBL-D114 à NBL-D118](decisions.md) (C2).

## Sources

[PDF R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) :

| Référence | Contenu |
| --- | --- |
| § V.3 pp. 23–24 | Cargaison mixte (`[2,7N,3C,2R]`) ; ordres « F_f C (x) MP/P/N/C/R » et « F_f D (x) MP/P/N/C/R » ; pour charger, « il faut être propriétaire du monde » ou chargeur déclaré ; décharger des populations : propriétaire, déchargeur déclaré, ou monde sans population (prise du monde) ; robots et humains déchargés ensemble s’entre-tuent, « il en va de même si des populations humaines sont déchargées sur un monde robotisé » ; « C x P » et « D x P » gardent la proportion C/N |
| § IV.3.5 p. 18 | Place : 1 par VC, CAR par VT (4 VC et 2 VT à CAR 3 portent 10) |
| § IV.4 p. 18 | Statistiques « Cargaison transportée » distinctes des « Populations » |
| § IV.6 p. 21 | Arrivées : au plus 10 au-delà de la limite du monde |
| § VI.1 p. 27 | Empereur : 1 point par 10 populations contrôlées (sur ses mondes) |
| § VII.1.2 pp. 36–38 | Défense d’une flotte multipliée par (1 + C / C_m), « C = Cargaison de la flotte 2 (nombre de MP et de pop transportes) » ; VC détruits d’abord pour garder la plus grande cargaison ; exemple de Miria et GASKOR (`[12]=4+13T` → `[4]=2T` : la cargaison au-delà de la place restante est perdue) |
| § VII.1.3 p. 39 | Tir conditionnel : part si le propriétaire de la cible commet une agression (tir, attaque de robots) |
| § VII.4 p. 44 | Seules « les flottes vides » sont capturées (hors piratage) |
| § VI.1 p. 27, § VI.3 p. 28, § VI.5 p. 31 | Empereur et Antiquaire : « Il perd un point par population (convertie ou non convertie) détruite » ; Robotron : « 2 points par population détruite » |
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
| **C2** (fait) | Combat et pertes d’une flotte chargée : cargaison totale (MP + populations) dans la défense, partage de la perte, flotte détruite ou capturée ; sondage et cession de vaisseaux d’une flotte chargée | § VII.1.2 p. 37 ; § VII.4 ; § VI.1, VI.3, VI.5 | NBL-D114 à NBL-D118 ; les deux levées retirées ; MP perdues d’abord |
| C3 | Déclarations « CP:j », « DP:j », « NCP », « NDP » ; chargement et déchargement sur le monde d’autrui ; chargements concurrents (plusieurs flottes, plusieurs joueurs) | § V.3 ; § VII.3.3 ; § VIII.1 p. 47 | Partage du stock de population, comme celui des MP (lot des chargements concurrents) |
| C4 | Déchargement sur un monde sans population : prise du monde | § V.3 p. 24 | Capture par déchargement, articulée avec l’émigration (NBL-D13) |
| C5 | Convertis : « C x C », « D x C », « C x P », « D x P » (prorata NBL-D53), sur la chaîne du Missionnaire (maillon reprenant `population_cargo_supported`) | § V.3 ; § VI.3 | Convertis transportés, Foi à l’arrivée |
| R8 | Robots : « C x R », « D x R » ; conflit robots–humains au déchargement | § V.3 ; § VI.5.1 ; § VIII.1 | Reprend C1 (et C2 si possible) dans la chaîne du Robotron |

Chaque lot reprend le précédent dans un nouveau profil (C2 complète `cargaison-populations/1` sur place, jamais
ouvert en partie réelle, NBL-D114) ; la matrice des `*_supported` et d’`action_supported`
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

Les deux premiers points sont levés par le lot C2 (ci-dessous) ; ils décrivent l’état à la fin de C1.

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

## Lot C2

Combat, sondage et cession d’une flotte chargée de populations. Décisions NBL-D114 à NBL-D118.

- **Profil** : `cargaison-populations/1` complété sur place (NBL-D114) : jamais ouvert en partie réelle, proposé
  par aucun lanceur ; aucun tour résolu sous C1 ne change, puisque chaque cas nouveau levait. Prédicats,
  actions, instantané, résultat, empreinte du lot gelé et point de reprise sans champ nouveau.
- **Combat** (NBL-D115) : `resolve_combat_shots(…, carried=…)` met MP + non-convertis dans la cargaison de la
  défense (§ VII.1.2 p. 37, « nombre de MP et de pop transportes ») ; la place restante garde d’abord les
  populations, les MP perdent le surplus, puis les non-convertis. Tir isolé, concentré (NBL-D11), conditionnel
  déclenché, cible qui fuit ; une flotte chargée tire (la riposte se résout). Événements internes `perte_mp_combat`
  (MP seules désormais) et `perte_n_combat`. Exemple de R02 p. 38 avec 5 MP et 7 non-convertis : `[4N]=2T`.
- **Points** (NBL-D116) : chaque non-converti perdu est une population détruite par le tireur (Robotron +2,
  Empereur et Antiquaire −1, motif `populations_detruites`) ; tir concentré partagé au prorata de la puissance
  (NBL-D60) ; trace interne `populations_detruites_en_cargaison`. Les tirs sur les populations d’un monde restent
  à R9 ; les martyrs (convertis) à C5.
- **Sondage et cession** (NBL-D117) : admis si les vaisseaux restants (retraits du lot, CAR de l’ouverture) gardent
  la cargaison de l’ouverture ; sinon `cargaison_de_populations_hors_tranche`, au dépôt (CAR de la fiche,
  `population_cargo_deposit_refusals` dans `GameTurns.submit`) comme à la résolution (`population_cargo_refusals`
  avec `population_cargo_holds`). L’aperçu, sans la CAR, refuse si seuls des VC restent trop peu nombreux, et pose
  sinon la condition `place_de_cargaison_a_verifier`.
- **Garde interne** : `_follow_population_cargo` vérifie à chaque phase propriétaire et place (MP + non-convertis
  ≤ place) ; `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` n’est plus atteignable (mesuré : 0).
  `tir_sur_cargaison_populations_hors_tranche` n’existe plus.
- **Visibilité** (NBL-D118) : le propriétaire voit sa cargaison réduite ; les autres voient `[?]=n`, sans cargaison
  ni perte ; seul le motif privé de points du tireur compte les populations qu’il a détruites.
- **Reprise** : le point de reprise vérifie ouverture − déchargements + chargements − `perte_n_combat` ;
  `local_pilot.next_snapshot` reprend `Resolution.population_cargo` sans changement.
- Destruction complète d’une flotte chargée : toute la cargaison est perdue (place nulle) ; dans ce profil, la
  base refuse au dépôt et lève à la résolution toute destruction complète, chargée ou non (lots de plusieurs
  joueurs seulement). Capture : jamais, une flotte capturée est vide (§ VII.4 p. 44).

### Mesures du lot C2

Invariant de NBL-D70 sur les vrais rapports publiés (lot accepté, résolu seul puis trois tours sans ordre). Le
générateur `combat_orders` (dans `tests/test_cargaison_populations.py`) ajoute au lot de C1 des tirs, directs ou
conditionnels, sur les flottes chargées d’autrui et des sondages et cessions de ses flottes chargées, parfois
au-delà de la place.

| Générateur | Tirage | Lots acceptés | Cas C2 résolus | Levées d’un lot seul |
| --- | --- | --- | --- | --- |
| Recette, `cargo_orders` (celui de C1) | graines 1 à 12, 800 parties chacune | 47 702 (83 960 ordres) | 156 tirs sur une flotte chargée, 242 non-convertis perdus, 3 857 sondages ou cessions d’une flotte chargée | 0 ; 230 par un monde non observé (202 `emigration_vers_monde_robotise_hors_tranche`, 18 `interaction_en_trajet_hors_tranche`, 10 `surpopulation_et_mine_hors_tranche`) ; aucune par information cachée (C1 : 158 `tir_sur_cargaison_populations_hors_tranche`) |
| Recette, `combat_orders` | graines 1 à 12, 800 parties chacune | 46 185 (84 498 ordres) | 4 020 tirs sur une flotte chargée, 7 915 non-convertis perdus (7 915 points de motif), 5 293 sondages ou cessions | 0 ; 209 par un monde non observé (dont 2 que le classement de la recette marque « seul » : le lot, accepté, lève `emigration_vers_monde_robotise_hors_tranche` vers un monde non observé ; retirer ces émigrations donne un lot que le dépôt refuse, `surpopulation_a_l_arrivee`, car elles libéraient la place d’un déchargement) ; aucune par information cachée |
| Mi-partie (`tests/robotron_mi_partie.py <graine × 1000> 150 7 4 cargaison`) | graines 11 000 à 14 149, 600 parties | 7 286 (52 977 ordres ; 2 611 chargements et 1 276 déchargements acceptés) | 2 tirs sur une flotte chargée, 2 514 sondages ou cessions | 0 ; 75 par un monde non observé ou un trou noir (37 `traversee_trou_noir_hors_tranche`, 33 `interaction_en_trajet_hors_tranche`, 3 `surpopulation_et_mine_hors_tranche`, 2 `emigration_trou_noir_hors_tranche`) ; aucune par information cachée (C1 : 3) |

Partout : `tir_sur_cargaison_populations_hors_tranche` et `cargaison_populations_et_perte_de_vaisseaux_hors_tranche`
à 0, seul ou combiné ; aucune cargaison incohérente, au-delà de la place ou publiée différemment de l’instantané ;
populations perdues seulement une fois les MP perdues, la flotte gardant autant de non-convertis que sa place
(`partage_incoherent` à 0) ; pertes et points des populations détruites concordants ; contrôles de R3 à R7
(robots, bombes, points) à 0 sur le résultat sans ces points ; aucune fuite de cargaison ni d’événement de
cargaison ou de combat de cargaison dans le rapport d’un autre joueur ; rejeu identique ; aucune partie
arrêtée. Lots combinés : seules des levées d’information cachée entre joueurs, de la base (dont
`combat_flotte_detruite_hors_tranche`, 1 et 10, destruction complète par plusieurs joueurs).

Échantillon de la suite (`FuzzTests`) : recette, graine 1, 40 parties avec `combat_orders` ; mi-partie, graine 17,
2 parties (environ 4 s).

**Matrice** : `*_supported` et `action_supported` des 96 profils (95 nommés et le profil par défaut) identiques à
`main` (850e487), `cargaison-populations/1` compris.

**Fuzz différentiel** contre `main` (850e487), `tests/parite_fuzz.py 300 --traces`, profils par défaut, Pirates et
chaîne du Robotron (`--profils=robotron-destructions/1,…,robotron-bombe/1`) : 6 900 galaxies, 19 746 tours
résolus, toutes identiques (`_combat_turn.py` modifié : sans populations transportées, `carried` est vide et le
calcul inchangé).

### Limites du lot C2

- Une flotte chargée (ou qui charge) ne lance pas de robots et ne construit pas la bombe ; une porteuse de bombe
  ne charge pas (`cargaison_de_populations_hors_tranche`, NBL-D117).
- Sondage et cession bornés prudemment : cargaison et CAR de l’ouverture, sans les vaisseaux construits ou reçus
  au même tour, et un déchargement du même tour ne libère pas la place. L’aperçu ne connaît pas la CAR : avec des
  VT restants, il ne pose qu’une condition, le dépôt tranche.
- Destruction complète d’une flotte : limite de la base (`combat_flotte_detruite_hors_tranche`), refusée au dépôt
  au pire cas, atteinte seulement par des lots de plusieurs joueurs ; la cargaison serait entièrement perdue.
- Le motif privé `populations_detruites` du tireur renseigne le nombre de non-convertis qu’il a détruits
  (NBL-D118).
- Le générateur de mi-partie vise rarement une flotte chargée (2 tirs sur 600 parties, aucune perte) : la recette
  `combat_orders` couvre ce cas.
- Restent C3 (monde d’autrui, déclarations, chargements concurrents), C4 (monde vide), C5 (convertis : partage des
  pertes entre N et C, martyrs du Missionnaire), R8 (robots : partage des pertes à trancher) ; piratage et cadeaux
  d’une flotte chargée (NBL-D19 pour les MP) avec les classes qui les portent.
