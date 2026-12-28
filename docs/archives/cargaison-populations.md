# Cargaison de populations — plan, lots C1 à C5 et R8

Mécanique commune à toutes les classes : une flotte transporte des populations (non-convertis N, convertis C et
P, robots R) en plus des MP. Préalable du chargement de robots (R8) et du transport de convertis du
Missionnaire. Décisions [NBL-D108 à NBL-D113](../decisions/README.md) (C1), [NBL-D114 à NBL-D118](../decisions/README.md) (C2) et
[NBL-D119 à NBL-D124](../decisions/README.md) (C3), [NBL-D125 à NBL-D129](../decisions/README.md) (C4) et
[NBL-D130 à NBL-D135](../decisions/README.md) (C5) ; robots : [NBL-D136 à NBL-D144](../decisions/README.md) (R8).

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
| § VII.4 p. 44 | Seules « les flottes vides » sont capturées (hors piratage) ; un monde neutre est pris « avec ses protections par émigration », par le plus nombreux, égalité neutre ; « Un monde sans population est toujours neutre » |
| § IV.2 p. 15 | Émigration vers un monde neutre : prise par le seul émigrant ou le plus nombreux ; « capturer un monde par émigration au début d’un tour […] mais aussi de se le faire reprendre avant la fin » |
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
| **C3** (fait) | Déclarations « CP:j », « DP:j », « NCP », « NDP » ; chargement et déchargement sur le monde d’autrui ; chargements concurrents (plusieurs flottes, plusieurs joueurs) | § V.3 ; § VII.3.3 ; § VIII.1 p. 47 | NBL-D119 à NBL-D124 ; profil `cargaison-populations/2` ; partage au prorata comme les MP (NBL-D29) |
| **C4** (fait) | Déchargement sur un monde sans population : prise du monde | § V.3 p. 24 ; § IV.2 ; § VII.4 ; § VIII.1 p. 46 | NBL-D125 à NBL-D129 ; profil `cargaison-populations/3` ; prise par le chemin de l’émigration |
| **C5** (fait) | Convertis : « C x C », « D x C », « C x P », « D x P » (prorata NBL-D53), sur la chaîne du Missionnaire (maillon reprenant `population_cargo_supported`) ; combat, martyrs et points | § V.3 ; § VI.4 ; § VI.4.2 ; § VIII.1 | NBL-D130 à NBL-D135 ; profil `missionnaire-cargaison/1` sur `missionnaire-jihad/1`, avec C1 et C2 (sans C3 ni C4) |
| **R8** (fait) | Robots : « C x R », « D x R » ; conflit robots–humains au déchargement ; combat d’une flotte chargée de robots | § V.3 ; § IV.2 ; § VI.5.1 ; § VII.1.2 ; § VIII.1 | NBL-D136 à NBL-D144 ; profil `robotron-cargaison/1` sur `/3` (C1 à C4 repris) ; [lot R8](robotron.md#r8--profil-robotron-cargaison1) |

Chaque lot reprend le précédent dans un nouveau profil (C2 complète `cargaison-populations/1` sur place, jamais
ouvert en partie réelle, NBL-D114 ; C3 ajoute `cargaison-populations/2`, son format changeant, NBL-D119 ; C4 ajoute
`cargaison-populations/3`, un résultat officiel de `/2` pouvant changer, NBL-D125 ; R8 ajoute `robotron-cargaison/1`
sur `/3`, NBL-D136 ; C5 ajoute
`missionnaire-cargaison/1` sur la chaîne du Missionnaire, NBL-D130) ; la matrice des `*_supported` et d’`action_supported`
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
  (NBL-D60) ; trace interne `populations_detruites_en_cargaison`. Les tirs sur les populations d’un monde sont
  livrés par R9 (`robotron-tirs/1`, NBL-D145 à NBL-D153) ; les martyrs (convertis) à C5.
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

## Lot C3

Déclarations de chargeur et de déchargeur de populations, monde d’autrui, chargements concurrents. Décisions
NBL-D119 à NBL-D124.

- **Profil** (NBL-D119) : `cargaison-populations/2`, sur `cargaison-populations/1` (C1 et C2), prédicats
  `robotron_population_rights_supported` et `population_rights_supported` ; nouveau profil car le format change.
  Actions du poids 1 `declarer_chargeur_population` (« CP : j »), `retirer_chargeur_population` (« NCP : j »),
  `declarer_dechargeur_population` (« DP : j »), `retirer_dechargeur_population` (« NDP : j »).
- **État** : `Snapshot` et `Resolution` portent `population_loading_grants` et `population_unloading_grants`
  (paires (déclarant, bénéficiaire) triées) ; `None` ailleurs, champs omis de l’empreinte du lot gelé et du point
  de reprise ; `local_pilot` les amorce vides et les reporte d’un tour à l’autre ; l’ouverture du tour suivant les
  exige égaux au résultat.
- **Déclarations** (NBL-D120) : primitive `declarations-r02/1` sans rubrique des noms
  (`resolve_declarations_among_players`) ; droit directionnel, sur tous les mondes du déclarant, actif dès le
  poids 1, persistant jusqu’au retrait ; cible parmi les rencontres publiées au dépôt ; contradictions refusées.
- **Monde d’autrui** (NBL-D121) : chargement au poids 13 avec « CP », déchargement au poids 5 avec « DP »,
  compté comme une émigration de l’auteur vers ce monde (limite plafond + 10, le monde garde son propriétaire) ;
  un habitant reste ; sans droit, refus motivé (`autorisation_chargement_populations_requise`,
  `autorisation_dechargement_populations_requise`) ; monde neutre : lot C4.
- **Concurrence** (NBL-D122) : population chargeable (population − 1) partagée au prorata des demandes
  (min(x, place après les MP)), par joueur puis par flotte, aux plus forts restes, tirage pour un reste à égalité
  seulement. Exemple : E0 à 10 habitants, FE (E, place 5) et FJ (J, place 8) → 3 et 6.
- **Visibilité** (NBL-D123) : registres privés ; ni déclaration ni droit dans un rapport ; aperçu et brouillon :
  condition `autorisation_…_a_verifier` sur le monde d’autrui vu au tour ; destinataires = rencontres publiées.
- **Dépôt** (NBL-D124) : monde neutre, mine, monde robotisé et monde non vu refusés ; la garde compte le
  déchargement chez autrui dans les arrivées au pire cas ; plusieurs flottes d’un joueur sur un monde admises.
- **Reprise** : `_valid_result_population_rights` recalcule les registres (ouverture + déclarations du lot gelé)
  et vérifie que chaque chargement (poids 13) et déchargement (poids 5) se fait chez soi ou chez un déclarant.

### Mesures du lot C3

Invariant de NBL-D70 sur les vrais rapports publiés (lot accepté, résolu seul puis trois tours sans ordre). Le
générateur `rights_state` part de `cargo_state` (C1) avec des droits tirés (un sens sur quatre pour chaque
registre) ; `rights_orders` ajoute au lot de `combat_orders` (C2) des chargements et déchargements de ses flottes
sur les mondes d’autrui et des déclarations vers d’autres joueurs, rencontrés ou non, parfois contradictoires.

| Générateur | Tirage | Lots acceptés | Cas C3 résolus | Levées d’un lot seul |
| --- | --- | --- | --- | --- |
| Recette (`r2.run_fuzz` avec `rights_state`, `rights_orders`, `check_turn` de C3 et `foreign_fire`, trois tours sans ordre) | graines 1 à 12, 800 parties chacune | 49 302 (139 104 ordres) | 9 881 chargements dont 3 250 chez autrui, 4 504 déchargements dont 1 306 chez autrui, 1 221 mondes chargés par plusieurs flottes dont 497 par plusieurs joueurs, 24 533 changements de droit ; C2 : 3 599 tirs sur une flotte chargée, 7 238 non-convertis perdus | 0 ; 169 par un monde non observé (153 `emigration_vers_monde_robotise_hors_tranche`, 7 `surpopulation_et_mine_hors_tranche`, 6 `interaction_en_trajet_hors_tranche`, 3 `surpopulation_a_l_arrivee`) ; aucune par information cachée |
| Mi-partie (`tests/robotron_mi_partie.py <graine × 1000> 150 7 4 cargaison-c3`) | graines 11 000 à 14 149, 600 parties | 7 293 (56 147 ordres ; 4 812 chargements, 2 451 déchargements et 870 déclarations acceptés) | 13 604 chargements, 9 043 déchargements, 3 425 mondes chargés par plusieurs flottes ; 337 changements de droit | 0 ; 73 par un monde non observé ou un trou noir (37 `interaction_en_trajet_hors_tranche`, 36 `traversee_trou_noir_hors_tranche`) |

Partout : registres et droits exercés cohérents (`registre_incoherent_c3` à 0), partage conforme (chaque flotte
reçoit sa demande sauf si le monde tombe à un habitant, `partage_incoherent_c3` à 0), aucun monde vidé, cargaison
cohérente et dans la place, contrôles de C1, C2 et R3 à R7 à 0, aucune fuite de déclaration, de registre ou de
cargaison dans un rapport, rejeu identique, aucune partie arrêtée, aucun tour sans ordre levé après des lots.
Lots combinés : seules des levées d’information cachée entre joueurs, de la base (dont 18
`surpopulation_a_l_arrivee` : arrivées de plusieurs joueurs sur un même monde, NBL-D124).

Échantillon de la suite (`tests/test_cargaison_declarations.py`, `FuzzTests`) : recette, graine 1, 40 parties ;
mi-partie, graine 17, 2 parties.

**Matrice** : `*_supported` et `action_supported` des 96 profils existants (95 nommés et le profil par défaut),
`cargaison-populations/1` compris, identiques à `main` (808f311) ; seul `cargaison-populations/2` s’ajoute, avec
les deux prédicats et les quatre actions nouveaux.

**Fuzz différentiel** contre `main` (808f311), `tests/parite_fuzz.py 300 --traces` : profils par défaut (dont
`rapport-chargements-mp/1`), Pirates, chaîne du Robotron (`robotron-destructions/1` à `robotron-bombe/1`) et
profils des droits de MP et des déclarations (`droits-chargement-mp/1`, `chargements-mp-concurrents/1`,
`rapport-chargements-mp/1`, `declarations-pilleurs/1`, qui passent par le cœur refactoré de
`declarations-r02/1`) : 8 100 galaxies, 23 450 tours résolus, toutes identiques. Comme en C1, la trace du candidat
retire de `repr(Resolution)` le seul texte des deux champs nouveaux (`None`). `cargaison-populations/1`, que
`parite_fuzz` ne tire pas, est comparé par la recette de C2 (`cargo_state`, `combat_orders`, graines 1 et 2,
200 parties chacune) : 13 999 résolutions (lot seul, tours sans ordre et tours publiés) d’empreinte identique.

### Limites du lot C3

- Le générateur de mi-partie ne déclare que vers les rencontres publiées et trouve rarement une flotte en orbite
  d’un déclarant (1 chargement et 1 déchargement chez autrui sur 600 parties) : la recette couvre ces cas.
- Le registre n’est publié à personne (NBL-D123) : le bénéficiaire découvre son droit par l’issue de ses ordres.
- Droit de MP « C : j », pillage, cadeaux et alliances restent hors de la chaîne du Robotron ; charger des MP chez
  autrui y reste un refus motivé.
- Restent C4 (monde sans population, fait ci-dessous), C5 (convertis), R8 (robots).

## Lot C4

Déchargement de non-convertis sur un monde sans population, qui le prend. Décisions NBL-D125 à NBL-D129.

- **Profil** (NBL-D125) : `cargaison-populations/3`, sur `cargaison-populations/2`, prédicats
  `robotron_population_capture_supported` et `population_capture_supported` ; aucune action ni aucun champ nouveau
  (instantané, résultat, empreinte du lot gelé et point de reprise de `/2`). Nouveau profil quand même : sous `/2`, un
  déchargement accepté au dépôt sur son monde de plafond nul que l’ouverture vide est un refus motivé officiel
  (`possession_au_poids_5_requise`) ; C4 en fait une prise. `/2` reste identique.
- **Prise** (NBL-D126) : monde d’orbite neutre et sans population au poids 5, lu avant les arrivées ; les
  non-convertis rejoignent les arrivées de l’émigration (`incoming`) et la résolution de l’émigration attribue le
  monde (seul arrivant ou plus nombreux, égalité neutre ; protections comprises ; limite plafond + 10 ;
  `capture_emigration`). Déchargements et émigrations d’un joueur s’additionnent. Le nouveau propriétaire use du
  monde dans le tour (VI et VP au poids 11, MP et populations au poids 13) ; une flotte en guerre peut le reprendre à
  l’étape de capture. Exemple : N vide, 3 VI, 2 VP ; FE (E) y décharge 4 : N à E avec 4 habitants et ses protections ;
  K émigrant 3, 4 ou 5 au même tour : E (7), neutre (8), K (9).
- **Refus** (NBL-D127) : monde neutre peuplé, `dechargement_sur_monde_neutre_peuple` (refus motivé ; au dépôt si
  le monde reste peuplé dans tous les cas d’ouverture, sinon condition `prise_par_dechargement_a_verifier`) ; mine,
  `cargaison_populations_et_mine_hors_tranche` (D09 attendra le lot qui ouvre les mines à toute la cargaison).
- **Robots et visibilité** (NBL-D128) : robots émigrés et non-convertis déchargés sur un même monde,
  `emigration_robots_et_populations_hors_tranche` (refusé au dépôt pour l’auteur, information cachée sinon). Le
  déchargement reste interne ; la prise entre dans la liste « captures » de tout joueur qui voit le monde (auteur ou
  observateur), comme une émigration ; les observateurs voient le nouveau propriétaire et la population, sans flotte
  ni cargaison.
- **Dépôt et garde** : `_population_cargo_diagnostics(capture=True)` ; la garde (`_combat_guard`) compte un
  déchargement sur un monde neutre vide comme une émigration de l’auteur (contrôle de capture par cas d’ouverture,
  transfert vers les protections, capture potentielle pour MP, populations et VP).
- **Brouillon** : « Décharger des populations » proposé aux flottes chargées en orbite d’un monde neutre vu sans
  population au plus bas (`OrderChoice.vacant_world`), avec la règle de prise.
- **Reprise** : `_valid_result_population_rights` lit le droit de déchargement sur la phase qui précède le poids 5
  (monde neutre et vide, propriétaire ou déclarant), comme le moteur. `local_pilot` amorce et reporte le profil
  comme `/2`.
- **Revue** (NBL-D129) : VI et VP d’un monde neutre pris au poids 5 bornés au dépôt par son stock publié
  (`vi_connus_insuffisants`, `vp_connus_insuffisants`), aussi pour une prise par émigration dans les profils
  antérieurs ; garde de surpopulation sur un monde neutre : `max(population, déchargements) + émigrations` quand
  l’ouverture peut le vider.

### Mesures du lot C4

Invariant de NBL-D70 sur les vrais rapports publiés (lot accepté, résolu seul puis trois tours sans ordre). Le
générateur `capture_state` part de `rights_state` (C3) et vide deux mondes neutres sur trois (un sur quatre de
ceux-là garde 1 à 4 habitants sous un plafond nul, que l’ouverture peut vider) ; `capture_orders` ajoute au lot de
`rights_orders` des déchargements de ses flottes chargées sur les mondes neutres, vides ou non, parfois avec une
émigration vers le même monde ou un chargement sur le monde pris.

| Générateur | Tirage | Lots acceptés | Cas C4 résolus | Levées d’un lot seul |
| --- | --- | --- | --- | --- |
| Recette (`r2.run_fuzz` avec `capture_state`, `capture_orders`, `check_turn` de C4 et `foreign_fire`, trois tours sans ordre) | graines 1 à 12, 800 parties chacune | 49 589 (147 263 ordres ; 26 552 déchargements acceptés sur 74 465 tirés, au dépôt : 8 985 diagnostics `dechargement_sur_monde_neutre_peuple`, 2 151 `emigration_robots_et_populations_hors_tranche`) | 4 629 déchargements sur un monde neutre vide, 4 190 prises par déchargement, 30 égalités au poids 5 ; 9 053 déchargements et 11 706 chargements en tout | 0 ; 152 par un monde non observé (132 `emigration_vers_monde_robotise_hors_tranche`, 11 `interaction_en_trajet_hors_tranche`, 7 `surpopulation_et_mine_hors_tranche`, 2 `surpopulation_a_l_arrivee`) ; aucune par information cachée |
| Mi-partie (`tests/robotron_mi_partie.py <graine × 1000> 150 7 4 cargaison-c4`) | graines 11 000 à 14 149, 600 parties | 7 255 (60 276 ordres ; 6 582 chargements, 3 706 déchargements et 971 déclarations acceptés) | 1 600 déchargements sur un monde neutre vide, 1 496 prises par déchargement | 0 ; 92 par un monde non observé ou un trou noir (51 `interaction_en_trajet_hors_tranche`, 38 `traversee_trou_noir_hors_tranche`, 3 `surpopulation_et_mine_hors_tranche`) |

Partout : prise conforme à la règle de l’émigration (le plus nombreux des arrivants, déchargements et émigrations
additionnés par joueur ; égalité neutre ; `prise_incoherente` à 0), aucun déchargement accepté sur un monde neutre
peuplé, contrôles de C1 à C3 et de R3 à R7 à 0, aucune fuite de cargaison, de déclaration ou de registre dans un
rapport, rejeu identique, aucune partie arrêtée, aucun tour sans ordre levé après des lots (29 536 résolus). Lots
combinés (recette) : seules des levées d’information cachée entre joueurs, dont 40
`emigration_robots_et_populations_hors_tranche` (robots d’un joueur, déchargement d’un autre sur le même monde) et
93 `surpopulation_a_l_arrivee`.

Échantillon de la suite (`tests/test_cargaison_capture.py`, `FuzzTests`) : recette, graine 1, 40 parties ;
mi-partie, graine 17, 2 parties.

**Matrice** : `*_supported` et `action_supported` des 97 profils existants (96 nommés et le profil par défaut),
`cargaison-populations/1` et `/2` compris, identiques à `main` (ac415f6) ; seul `cargaison-populations/3`
s’ajoute, avec les deux prédicats nouveaux et les actions de `/2`.

**Fuzz différentiel** contre `main` (ac415f6), `tests/parite_fuzz.py 300 --traces` : profils par défaut, Pirates et
chaîne du Robotron (`robotron-destructions/1` à `robotron-bombe/1`) : 6 900 galaxies, 19 746 tours résolus, traces
identiques octet pour octet (aucun champ nouveau : pas de retouche de `repr`). `cargaison-populations/1` et `/2`,
que `parite_fuzz` ne tire pas, par les recettes de C2 (`cargo_state`, `combat_orders`) et de C3 (`rights_state`,
`rights_orders`), graines 1 et 2, 200 parties chacune, empreinte de chaque résolution (lot seul, tours sans ordre et
tours publiés) : 33 411 résolutions identiques (16 149 pour `/1`, 17 262 pour `/2`).

**Revue (NBL-D129)**. Différentiel `main` (ac415f6) / branche sur les recettes R2, R4 à R7, C1 à C3 (graines 1
et 2, 150 parties par famille, dépôt réel et lot seul à chaque tour) : 2 400 parties identiques (les recettes ne
tirent pas de cession depuis un monde pris). Générateur ciblé (émigration de 1 à 3 vers un monde neutre voisin vu,
0 à 3 VI et VP, puis 1 à 3 cessions de 1 ou 2 VI ou VP vers deux flottes en orbite ; 145 lots par profil) :
`robotron-emigration/1`, `robotron-bombe/1`, `cargaison-populations/1` et `/2` ne changent qu’en refusant
(`vi_connus_insuffisants`, `vp_connus_insuffisants`), jamais en acceptant ; chaque lot nouvellement refusé lève seul
(`conflit_de_ressource_transfert` : 29) ou porte une cession au-delà du stock publié, qui ne peut aboutir dans aucun
cas (92 ; refus motivé `vi_insuffisants` ou `possession_requise`), ou lève par l’instantané tiré lui-même (6,
`surpopulation_initiale_hors_limite`, sans ordre aussi) ; aucun lot dont toutes les cessions tiennent dans le stock.
`cargaison-populations/3` (déchargement ou émigration, 198 lots) : même constat (19 levées, 54 cessions au-delà du
stock, 3 instantanés invalides du générateur). Fuzz de la revue (`c4fuzz`, graines 1 et 2, 200 parties chacune) : 2 198 lots
acceptés, aucune levée d’un lot seul hors monde non observé (1, `emigration_vers_monde_robotise_hors_tranche`).

### Limites du lot C4

- Mines : aucune cargaison de populations (prise D09 d’une mine neutre par déchargement non ouverte).
- Robots émigrés et humains déchargés sur un même monde : hors tranche (R8, R9) ; « D x R » au lot R8.
- La garde compte toujours, pour la place d’un chargement de MP au poids 13, les non-convertis de l’ouverture
  déchargés au poids 5 (limite de C1).
- Un monde neutre non vu au tour reste refusé au dépôt, même s’il est vide.
- Flottes neutres armées : impossibles dans ce profil (`armed_neutrals_supported` faux) ; un monde neutre ne gagne
  donc aucun vaisseau avant le poids 11 (NBL-D129).
- Le générateur de mi-partie ne déplace pas les flottes chargées vers les mondes vides à dessein : les prises y
  viennent des orbites rencontrées ; la recette force ces cas.
- Restent C5 (convertis, fait ci-dessous, sur la chaîne du Missionnaire) et R8 (robots), à partir de `/3`.

## Lot C5

Convertis transportés sur la chaîne du Missionnaire. Décisions NBL-D130 à NBL-D135.

- **Profil** (NBL-D130) : `missionnaire-cargaison/1` (`MISSIONARY_CARGO_PROFILE`), sur `missionnaire-jihad/1` (M1
  à M7), prédicats `missionary_population_cargo_supported` (qui ouvre `population_cargo_supported` : C1 et C2
  repris) et `convert_cargo_supported`. Ni C3 (déclarations) ni C4 (prise d’un monde vide). Actions nouvelles :
  `charger_convertis` (« F_f C (x) C »), `charger_populations` (« F_f C (x) P ») au poids 13,
  `decharger_convertis` (« F_f D (x) C »), `decharger_populations` (« F_f D (x) P ») au poids 5. Champ nouveau
  `convert_cargo` (`ConvertCargo(fleet, faith, count)`), `None` ailleurs : omis de l’empreinte du lot gelé et du
  point de reprise quand il est `None`.
- **Chargement et déchargement** (NBL-D131) : son propre monde seulement ; « C x C » réservé au Missionnaire et à
  ses convertis (`convertis_reserves_au_missionnaire`, `aucun_converti_chargeable`) ; après les MP, dans la place
  partagée MP + N + C, un habitant reste ; les convertis déchargés sont des émigrés de sa Foi (limite plafond + 10,
  conflit de Foi de NBL-D54) ; un chargement et un déchargement au plus par flotte (`ordres_populations_multiples`).
- **Prorata** (NBL-D132) : « C x P » et « D x P » au rapport N / C, arrondi de NBL-D53 (demi-unité aux
  non-convertis) ; « C x P » ne prend jamais les convertis d’une autre Foi. M0, 10 habitants dont 4 convertis :
  « C 5 P » → 3 N et 2 C ; 4 N et 3 C à bord, « D 5 P » → 3 N et 2 C.
- **À bord** (NBL-D133) : ni conversion, ni points de convertis (D47), ni déconversion par les PC, ni surpopulation.
- **Combat** (NBL-D134) : perte de C2 répartie N / C au prorata (une flotte ne choisit pas, § VI.4.2) ; 2 points
  par martyr à la Foi (motif `martyrs`), sauf tué par la cible de son Jihad ; Empereur et Antiquaire −1 par
  population ; Missionnaire tireur −1 par population, +2 en Jihad (D59, D64) ; tir concentré : N et C partagés
  séparément au prorata des puissances (NBL-D60). FM 2 VC + 6 VT, 4 N et 2 C, touché par 5 VC de E : 2 N et 1 C
  perdus, E −3, M +2 ; par J : −8 ; J en Jihad contre M : +20.
- **Dépôt** : `_population_cargo_diagnostics(converts=True)` (`_convert_cargo_code`) : mêmes codes que la
  résolution, cargaison publiée bornant chaque déchargement (`cargaison_convertis_insuffisante`,
  `cargaison_populations_insuffisante`, `aucun_converti_a_decharger`) ; sondage et cession bornés par la place
  MP + N + C (C2). Aperçu : conditions `convertis_arrives_a_leur_foi`, `repartition_au_prorata_de_la_cargaison`,
  `convertis_de_sa_foi_au_poids_13`, `repartition_au_prorata_au_poids_13`.
- **Visibilité** (NBL-D112, NBL-D118) : le propriétaire voit ses convertis à bord (`OwnConvertFleet`, `[2,7N,3C]`,
  « + 3 convertis » dans la page) ; les autres voient `[?]`. Événements de chargement, de déchargement, de pertes
  N / C et `martyrs_en_cargaison` internes ; seul le motif `martyrs` (s’il n’est pas nul) est publié, à la Foi.
- **Reprise et pilote** : `_checkpoint` décode `ConvertCargo` et `OwnConvertFleet` strictement ; cargaison finale
  recoupée (ouverture − déchargés − perdus + chargés, `check_convert_cargo`) ; par flotte, pertes N / C égales à
  `_split_cargo_loss` sur la cargaison du poids 14, martyrs au plus égaux aux convertis perdus, motif `martyrs`
  égal à 2 × les martyrs de chaque Foi (NBL-D134) ; l’ouverture du tour suivant exige la
  cargaison du résultat (`cargaison_convertis_differente_du_resultat`) et le rapport publié conforme
  (`cargaison_convertis_publiee_differente_de_l_instantane`). `local_pilot` amorce `convert_cargo=()` et le reporte
  (`next_snapshot`).

### Mesures du lot C5

Invariant de NBL-D70 sur les vrais rapports publiés (`tests/test_missionnaire_cargaison.py`, `fuzz_game` :
`GameTurns` réel, dépôt, second dépôt sans les ordres refusés, `close`, `resolve`, `publish` ; deux tours avec
ordres puis un sans ; chaque lot accepté résolu seul puis suivi de trois tours sans ordre). Générateur : instantané
`jihad_state` de M7 sous C5, non-convertis et convertis de sa Foi à bord, trois mondes possédés sur quatre sans mine ;
lot de M7 (postures, sondages, PC, émigrations, Jihad, tirs) plus chargements N, C, P et déchargements, surtout sur
ses mondes, parfois ailleurs, quantités parfois au-delà ; tirs sur les flottes chargées d’autrui ; sondages et
cessions de ses flottes chargées.

Graines 1 à 10, 300 parties chacune (3 000 parties, 178 s) : 14 106 lots acceptés (dont 801 « C x C », 1 349
« C x P », 332 « D x C », 682 « D x P », 910 « C x N », 445 « D x N »), 8 754 tours résolus (3 053 sans ordre) ;
679 chargements et 585 déchargements de convertis, 1 409 et 893 de non-convertis effectifs ; 5 352 populations
perdues au combat dont 1 895 convertis, 1 436 martyrs. **Aucune levée d’un lot seul** hors information cachée
(3 : `surpopulation_et_mine_hors_tranche`, émigration vers un monde non observé) et 4 limites de M7 (codes de
M4 ; le même lot sans ses ordres de populations lève aussi : `surpopulation_et_mine_hors_tranche` 4, émigrations
seules) ; jamais un code de C1, C2 ou C5, jamais `combat_flotte_detruite_hors_tranche`. Contrôles à 0 : cargaison
N / C incohérente ou au-delà de la place, Foi à bord différente du propriétaire, partage N / C des pertes, points
`martyrs` et `populations_detruites`, cargaison publiée différente du résultat, fuite de cargaison ou de martyrs
dans le rapport d’un autre joueur, rejeu différent. Lots combinés : seules des levées de M7 (tirs croisés de
plusieurs joueurs `combat_flotte_detruite_hors_tranche` 39, `tirs_concentres_protections_hors_tranche` 57,
`surpopulation_et_mine_hors_tranche` 5).

Garde des tirs (NBL-D134) : 6 615 tirs directs ou conditionnels proposés au premier dépôt, 644 refusés (9,7 %) :
585 `tir_destruction_complete_hors_tranche`, 59 `tir_en_jihad_destruction_complete_hors_tranche`. Avant elle
(seule la garde du Jihad de M7), 57 tirs refusés sur 7 824 (0,7 %) et 2 617 levées d’un lot seul, toutes classées
à tort en information cachée (`combat_flotte_detruite_hors_tranche` 2 616, tir sur une flotte d’autrui de cargaison
`[?]` ; `surpopulation_et_mine_hors_tranche` 1), alors qu’elles étaient prévisibles au pire cas. Générateur
indépendant de la revue (graines 1 à 4, 200 parties de quatre tours avec ordres) : 2 619 levées d’un lot seul
avant, 3 après (émigrations seules, qui lèvent aussi en M7). Déchargements : 552 refus
`surpopulation_a_l_arrivee` au premier dépôt (296 avant).

Échantillon de la suite (`FuzzTests`) : graine 1, 40 parties (≈ 2 s).

**Matrice** : `*_supported` et `action_supported` des 98 profils existants (97 nommés et le profil par défaut),
174 cases chacun, identiques à `main` (1983a4e) ; seul `missionnaire-cargaison/1` s’ajoute, égal à
`missionnaire-jihad/1` plus les deux prédicats nouveaux, `population_cargo_supported` et les six actions de
populations.

**Fuzz différentiel** contre `main` (1983a4e), `tests/parite_fuzz.py 300 --traces` (empreinte du `repr` du résultat,
`, convert_cargo=None` retiré du côté de la branche) : profils par défaut, Pirates, chaîne du Robotron
(`robotron-destructions/1` à `robotron-bombe/1`), M1 à M7 et `cargaison-populations/1` à `/3` : 9 900 galaxies,
25 724 tours résolus, traces identiques octet pour octet. Recettes des lots (générateurs de `main`, ordres non
filtrés, chaque lot seul puis le lot combiné, trois tours) : M3 (`random_state`), M4, M5, M6, M7, C1, C2, C3, C4,
graines 1 et 2, 150 parties chacune : 20 105 résolutions et refus identiques (12 623 résolus).

### Limites du lot C5

- Monde d’autrui ou neutre : ni chargement ni déchargement (pas de déclarations « CP » / « DP » ni de prise d’un
  monde vide dans ce profil) ; mines hors tranche (NBL-D135).
- Robots : la classe Robotron n’est pas dans la chaîne du Missionnaire ; R8 reste sur `/3`.
- Le brouillon ne propose aucun des quatre ordres d’office (libellés et conditions seulement).
- Une flotte d’autrui reste `[?]` : ses pertes de convertis (martyrs d’un autre joueur) ne sont pas prévisibles.
  Sa destruction complète l’est au pire cas (taille publiée, DEF publié sinon 1, cargaison pleine) : tout tir
  direct ou conditionnel qui peut la vider est refusé au dépôt (`tir_destruction_complete_hors_tranche`, ou
  `tir_en_jihad_destruction_complete_hors_tranche` contre la cible du Jihad, NBL-D134), dans ce profil seulement.
- Un déchargement qui peut dépasser la limite du monde si aucun excédentaire ne meurt à l’ouverture est refusé
  au dépôt (`surpopulation_a_l_arrivee`, NBL-D135) ; une émigration seule garde la condition.
- Les convertis déchargés sur son monde qui porte une autre Foi entrent dans le conflit de Foi du même tour
  (NBL-D54) : l’aperçu le signale par condition, sans prévoir l’issue.
- Point de reprise : le partage N/C des pertes et les martyrs sont recalculés ; le `player` des événements
  `perte_n_combat` / `perte_c_combat` (donc `martyrs_en_cargaison`) est lié au propriétaire de la flotte (NBL-D188),
  chaque chargement ou déchargement à un ordre du lot gelé, à l’orbite de la flotte (NBL-D187, NBL-D189), et les
  chiffres du rapport publié (cargaison à bord, VC, populations et convertis des mondes vus) au résultat
  (NBL-D186). Restent : les martyrs ne sont bornés que par le haut (une suppression cohérente de l’événement et du
  motif passe) et le registre final des convertis n’est pas recalculé par la base (NBL-D190).

## Lot R8

Robots transportés, sur la chaîne du Robotron : profil `robotron-cargaison/1` sur `cargaison-populations/3`, décisions
NBL-D136 à NBL-D141, corrigées après revue par NBL-D142 à NBL-D144. Le détail (règles, exemples, mesures, limites) est dans
[robotron.md](robotron.md#r8--profil-robotron-cargaison1). Ce qui touche la cargaison commune :

- **Place** : MP, non-convertis et robots partagent la place ; la place d’un « C x N » compte les robots à bord
  (correctif de NBL-D141 : sans lui, une flotte pleine de robots levait
  `cargaison_populations_et_perte_de_vaisseaux_hors_tranche`).
- **Poids 13** : MP, puis non-convertis (C1, C3), puis robots (NBL-D137) ; **poids 5** : robots déchargés comptés
  comme des robots émigrés (NBL-D138), jamais mêlés aux humains déchargés ou émigrés vers le même monde
  (`emigration_robots_et_populations_hors_tranche`, NBL-D128, NBL-D140).
- **Une flotte, un ordre par sens** : « D x N » et « D x R » d’une même flotte au même tour sont refusés
  (`ordres_populations_multiples`).
- **Combat** : pertes N et R au prorata de la cargaison (`_split_cargo_loss`, comme N / C en C5) ; seuls les N
  détruits donnent ou coûtent des points (NBL-D116, NBL-D139).
- **Points** : les humains tués par des robots déchargés coûtent 1 point chacun à l’Empereur et à l’Antiquaire,
  comme les populations transportées qu’ils détruisent (NBL-D116, NBL-D142) ; autres classes hors tranche, comme C2.
- **Droits** : déchargeur déclaré (« DP », C3) et monde vacant (C4) valent pour les robots ; au dépôt, un
  « D x R » chez un déclarant rend le monde disputé pour l’auteur (tir sur les protections, VC vers VP ou VI
  refusés, NBL-D144) ; à la reprise, mêmes contrôles de droits que `_valid_result_population_rights` (orbite,
  possession, « DP », monde vacant), plus la robotisation pour « C x R » (NBL-D143).
- **Profils C1 à C5 inchangés** : matrice identique, traces de dépôt et de résolution identiques à `main` (mesures
  dans [robotron.md](robotron.md#mesures-du-lot-r8)).
