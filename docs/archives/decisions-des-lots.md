# Décisions propres aux anciens lots

Variantes de règles intermédiaires, gardes et mesures de chantier. Elles expliquent l’histoire du moteur ; les règles en vigueur sont dans [les décisions par thème](../decisions/README.md).

## NBL-D61 — Martyrs et tir sélectif des VP hors tranche (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D361.**

Aucun profil ne raccorde un ordre qui tue une population en combat : ni tir sur
les populations (« F_f * P »), ni tir sur les industries (« F_f * I »), ni tir
des VP sur les convertis ou les non-convertis (« VP M_m * C », « VP M_m * N »),
ni bombe, ni attaque de robots. Le pillage (D16) fait disparaître un tiers de la
population, mais seulement dans la chaîne des pillages, de la piraterie, des
cadeaux et des trésors, qui n’a pas de convertis. Dans `missionnaire-penalites/1`
comme dans M5, toutes ces actions sont refusées au dépôt et à la résolution
(`ordre_hors_tranche`, ou l’ordre n’existe pas) ; un tir de la base ne détruit
que des vaisseaux, et la surpopulation d’ouverture n’est pas un meurtre. Aucun
converti ne peut donc être tué par un joueur : les 2 points par martyr, la
pénalité du Missionnaire pour une population ou une industrie détruite et le tir
sélectif des VP restent hors tranche, sans résultat partiel. Les raccorder
suppose d’abord le tir sur les populations (« Les VP seront détruits avant les
populations »), puis la répartition des morts entre convertis et non-convertis :
au prorata, comme la surpopulation (`opening_losses`) et le pillage de § VI.2.1,
pour un tir de flotte ; au choix du tireur pour les VP.

E0 porte 10 habitants dont 4 convertis de Miria. « FE * FM », « FP ? FE » et
« FM * M » y laissent 10 habitants et 4 convertis au poids 14. Avec 14 habitants
pour 10 places et 7 convertis, la surpopulation tue 4 convertis : événement
`mortalite_convertis`, aucun point de martyr. « F_f L BOMBE », « F_f T x R » et
« M_m P » sont refusés au dépôt et à la résolution.

R02 § VI.4, p. 29 : « 2 points par martyr. Un martyr est une population convertie
tuée par un autre joueur » ; § VI.4.2, p. 30, et § VII.1.1, p. 36 : les VP
« peuvent tirer sélectivement sur les convertis ou les non-convertis » ;
§ VIII.1, p. 47 : « Résolution des conflits issus des attaques de robots et des
tirs sur les populations ». Greffer les convertis sur la chaîne du pillage
reprendrait marchands, trous noirs, embuscades et trésors : ce n’est pas la plus
petite tranche. Recommandation retenue selon la consigne du propriétaire du
projet du 12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m6--profil-missionnaire-penalites1).

## NBL-D66 — Martyrs, populations, industries et bombe du Jihad hors tranche (acceptée le 13 décembre 2026)

Dans `missionnaire-jihad/1` comme dans M6 (NBL-D61), aucun ordre ne tue de
population ni ne détruit d’industrie, et la bombe (« F_f L BOMBE ») n’est pas
raccordée : elle est refusée au dépôt et à la résolution (`ordre_hors_tranche`).
Restent donc hors tranche, sans résultat partiel : les 2 points par population ou
industrie de la cible (ou d’un monde corrompu) détruite, la levée de la pénalité
de 100 points de la bombe pour le Missionnaire en Jihad (§ VII.1.4) et
l’exception des martyrs « sauf si le tueur est la cible du Jihad », sans objet
tant qu’aucun converti ne peut être tué par un joueur. Le jour où ces ordres
seront raccordés, le registre du Jihad fournira la cible et la corruption au
poids 14 ; `jihad_awards` comptera les populations et industries comme les
vaisseaux.

Miria en Jihad contre E, sur E0 : « FM L BOMBE » et un tir sur les populations
n’existent pas ; ses tirs ne changent ni la population ni les industries d’E0.

R02 § VI.4, p. 29 : « 2 points par martyr * » et « * Sauf si la personne tuant
le converti est celle à qui le missionnaire a déclaré le Jihad » ; « Larguer la
bombe sur un des mondes de cet ennemi ne lui fait plus perdre de points » ;
§ VII.1.4, p. 39 : « tout joueur non robotron utilisant la bombe se verra
pénalisé de 100 points. La seule exception à cette règle est le missionnaire en
Jihad ». Recommandation retenue selon la consigne du propriétaire du projet du
12 décembre 2026.
Voir [le Missionnaire](missionnaire.md#m7--profil-missionnaire-jihad1).

## NBL-D71 — Embuscades hors de `robotron-combat/1` (acceptée le 13 décembre 2026)

La base `mines-conventions/1` n’admet aucune embuscade : un trajet qui traverse
un monde occupé par un autre joueur, ou protégé par un autre joueur, est refusé
(`interaction_en_trajet_hors_tranche`). `robotron-combat/1` reste sur cette
base : une flotte du Robotron n’embusque pas et n’est pas embusquée. Le dépôt
refuse le trajet qui traverse un monde observé occupé ou protégé (NBL-D70) ; un
monde non observé reste une limite de la base. Les destructions en embuscade
(R02 § VII.1.5 pp. 39–40, CAtt doublé) compteront pour le Robotron selon
NBL-D67 quand un lot chaîné sur `embuscade-orbite/1` les admettra.

Léo (FM, 4 VC, en paix) fait « FM MM N E0 » alors que FX (3 VC en guerre de
Pierre) est en orbite de N : refusé au dépôt. Sur une base à embuscades, FX
tirerait gratuitement avec un CAtt doublé (3 × 100 / 100 = 3 touches) et FM
arriverait à E0 avec 1 VC, sans point pour personne (FX n’est pas un Robotron) ;
si FX était au Robotron, il gagnerait 6 points.

R02 § VII.1.5 décrit l’embuscade ; la chaîne qui la raccorde
(`embuscade-orbite/1`, `annulation-embuscade/1`) ajoute aussi le nommage, les
protections mixtes, la main-d’œuvre minière et les flottes vidées, hors du
périmètre de R2. Lecture alternative écartée : chaîner R2 sur
`embuscade-orbite/1`, qui changerait la base de tout le lot. Recommandation
retenue selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r2--profil-robotron-combat1).

## NBL-D81 — Garde du dépôt étendue aux ordres de robots (acceptée le 13 décembre 2026)

Dans `robotron-construction/1`, l'invariant de NBL-D70 vaut aussi pour les ordres de robots : un lot
accepté au dépôt ne fait jamais lever seul la résolution, ni à son tour ni aux tours suivants sans
ordre, hors information cachée (ordres des autres joueurs, monde non observé) et levées de la base
sans aucun ordre. Les règles de NBL-D77 à NBL-D80 sont vérifiées exactement par l'aperçu (mondes et
robots propres, publiés sans perte d'ouverture, NBL-D76). La garde (`combat_guard`) les compte
ensuite partout où un ordre de la base compte :

- VC transformés : apport à la flotte au poids 3, pour le tir (`tir_destruction_complete_hors_tranche`),
  les flottes vidées, le blocage et la capture ; VI et VP transformés : protections du monde ;
  « T x R I » : industries construites (blocage, main-d'œuvre minière) ;
- population changée (construits moins transformés) : tout ordre de robots sur un monde exposé au
  blocage IV.7 (flotte étrangère publiée) est refusé (`blocage_industriel_variable_hors_tranche`),
  comme une construction ; « C x R » entre dans le budget bloqué (`budget_sous_blocage_hors_tranche`)
  et dans le stock de MP au poids 13 (`quantite_chargement_mp_hors_tranche`) ; la capture
  incrémentale compte la population du monde robotisé après le lot (jamais prise, enveloppes D15) ;
- mine propre : main-d'œuvre du tour sur les robots de l'ouverture moins les transformés (les
  construits ne travaillent pas), réserve de NBL-D76 sur les robots après le lot, construits compris
  (`main_d_oeuvre_miniere_hors_tranche`).

Mesures (code final, chaque lot accepté rejoué seul sur les vrais rapports publiés puis trois tours
sans ordre) : voir [le Robotron](robotron.md#r4--profil-robotron-construction1) ; 0 levée d'un lot
seul hors information cachée sur plus de 20 000 lots de trois générateurs. Hors de ces tirages, rien
n'est promis.

Léo (M, Robotron) a FM (1 VC) en orbite de M0 (30 robots) avec FE (4 VC de Pierre) : « FM * FE » est
accepté (1 touche au plus) ; avec « M0 T 20 R FM », FM tire avec 11 VC et peut vider FE : le dépôt
refuse le lot (`tir_destruction_complete_hors_tranche`), que la base lèverait
(`combat_flotte_detruite_hors_tranche`). Lecture alternative : garde inchangée, les VC transformés
ignorés ; le tour entier serait bloqué à la résolution.

R02 ne connaît pas ces limites (NBL-D70) ; la garde ne change aucune règle et lit les mêmes entrées
que pour R2 et R3 (rapport publié, fiche, lot de l'auteur). Recommandation retenue selon la consigne
du propriétaire du projet du 13 décembre 2026 (invariant exigé pour ce profil).
Voir [le Robotron](robotron.md#r4--profil-robotron-construction1).

## NBL-D88 — Garde du dépôt étendue à l'attaque de robots (acceptée le 13 décembre 2026)

Dans `robotron-attaque/1`, l'invariant de NBL-D70 et NBL-D81 vaut pour l'attaque de robots : un lot
accepté ne fait jamais lever seul la résolution, à son tour ni aux tours suivants sans ordre, hors
information cachée (ordres des autres joueurs, monde non observé) et levées de la base sans ordre.
L'issue dépend de la population au poids 14, que le joueur ne connaît pas exactement (pertes
d'ouverture, émigrations) : la garde ne refuse que ce qui peut lever pour une population quelconque,
au pire de ce qu'il connaît.

- **VC du poids 14 au plus bas** : VC publiés de la flotte, plus constructions de VC, robots
  transformés en VC et VC reçus d'une flotte propre, moins sondages, retraits et touches possibles
  des tirs connus : x/2 au-delà, `vc_d_attaque_insuffisants` ; flotte vidée au pire,
  `attaque_robots_flotte_videe_hors_tranche` ; MP à bord ou chargées au poids 13,
  `attaque_robots_cargaison_hors_tranche` ;
- **Blocage IV.7** : sur un monde industriel exposé (flotte étrangère publiée avec des VC), la prise
  ou la population changée modifierait le relevé du blocage : refus
  (`blocage_industriel_variable_hors_tranche`) ;
- **Enveloppes** : une flotte étrangère sans vaisseau publiée, ou une flotte propre vidée au pire, en
  orbite du monde attaqué : refus (`capture_en_orbite_hors_tranche`), D15 n'étant pas tranché pour un
  monde qui change de camp au poids 14 ;
- **Autres ordres** : mines, classe, parité et flotte sont refusés par l'aperçu (NBL-D83, NBL-D85).

E0 (Pierre, 30 humains, 2 industries) a FE (Pierre, 2 VC) en orbite : « FM T 10 R » de Léo est refusé
(blocage) ; sans industrie, il est accepté et ses trois issues (prise, humains restants, monde vidé)
se résolvent. Lecture alternative : garde inchangée ; le tour entier lèverait à la résolution.

R02 ne connaît pas ces limites (NBL-D70). Mesures : voir [le Robotron](robotron.md#r5--profil-robotron-attaque1).
Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre 2026 (invariant
exigé pour ce profil).

## NBL-D95 — Garde du dépôt étendue à l'émigration de robots (acceptée le 13 décembre 2026)

Dans `robotron-emigration/1`, l'invariant de NBL-D70, NBL-D81 et NBL-D88 vaut pour l'émigration de
robots : un lot accepté ne fait jamais lever seul la résolution, à son tour ni aux tours suivants sans
ordre, hors information cachée (ordres des autres joueurs, monde non observé) et levées de la base sans
ordre. L'aperçu refuse ce qui est hors tranche d'après le rapport publié (NBL-D93) ; la garde ajoute :

- **Budget et MP** : les robots émigrés sont une dépense du poids 3, comptée avec les constructions
  (blocage, MP chargées, surpopulation) ;
- **Population changée** : départs et renforts changent la population de la source et d'un monde
  robotisé propre ; ils sont pris en compte pour le blocage IV.7 (`emigration_et_blocage_hors_tranche`
  sur un monde exposé, au départ comme à l'arrivée) et pour la capture ordinaire des tours suivants ;
- **Monde neutre d'arrivée** : selon sa population au poids 5, qu'il ne connaît pas exactement (pertes
  d'ouverture, croissance), le joueur prend le monde ou non ; une flotte étrangère publiée sur l'orbite
  (blocage IV.7 d'un monde qui change de camp, enveloppe D15), ou une flotte propre vidée au pire par le
  lot, rendraient une des issues non qualifiée : refus (`capture_en_orbite_hors_tranche`).

N4 neutre (9 humains) porte FE, flotte de Pierre : « R0 E 3 R N4 » est refusé ; sans FE, il est
accepté et ses trois issues (prise, humains restants, monde vidé) se résolvent. Lecture alternative :
garde inchangée ; le tour entier lèverait à la résolution, ou la prise sous une flotte étrangère serait
tranchée sans règle.

R02 ne connaît pas ces limites (NBL-D70). Mesures : voir [le Robotron](robotron.md#r6--profil-robotron-emigration1).
Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre 2026 (invariant
exigé pour ce profil).

## NBL-D101 — Bombe hors tranche (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D483.**

Dans `robotron-bombe/1`, sont hors tranche, refusés au dépôt d'après le rapport publié et levés à la
résolution :

- **une mine** (`bombe_mine_hors_tranche`) : compteurs de possession (D08), de pillage (D09) et capacité
  minière d'une mine rasée ne sont pas tranchés ;
- **une bombe et une attaque de robots sur un même monde au même tour**
  (`bombe_et_attaque_robots_hors_tranche`) : le texte ne dit pas lequel des deux actes du poids 14 voit
  l'autre ;
- **des bombes de plusieurs joueurs sur un même monde au même tour**
  (`bombes_concurrentes_hors_tranche`) : quel joueur détruit quoi (points) n'est pas tranché ; ce cas
  ne se voit qu'à la résolution (information cachée).

Une construction peut aussi lever par information cachée : des tirs adverses au poids 14 qui laissent à
la flotte exactement 25 VC et aucun VT la vident au poids 15 (`bombe_flotte_videe_hors_tranche`) ; la
garde ne compte que les retraits du lot de l'auteur (NBL-D102).

Les bombes d'un même joueur sur un même monde, elles, se résolvent (NBL-D99).

Léo bombe N, que Karl attaque avec des robots au même tour : le tour lève. Lecture alternative
(l'attaque d'abord, puis la bombe, qui tue les robots arrivés) : Karl gagnerait les points des humains
tués par ses robots, Léo ceux des robots détruits (aucun), et le monde serait rasé ; lecture inverse :
les robots arrivent sur un monde vide et le prennent. Une mine bombée : lecture alternative (capacité
minière conservée, comme les trésors) ou remise à 0 ; aucune n'est attestée.

R02 § VII.1.4 p. 39 ne traite ni des mines ni de plusieurs bombes ; § VIII p. 45 : « 14 Combats
(simultanément) : - tirs - attaque de robots - largage de bombe (ces ordres sont exclusifs) ». Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](robotron.md#r7--profil-robotron-bombe1).

## NBL-D102 — Garde du dépôt étendue à la bombe (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D350.**

Dans `robotron-bombe/1`, l'invariant de NBL-D70, NBL-D81, NBL-D88 et NBL-D95 vaut pour la bombe : un
lot accepté ne fait jamais lever seul la résolution, à son tour ni aux tours suivants sans ordre, hors
information cachée (ordres des autres joueurs, monde non observé) et levées de la base sans ordre.
L'aperçu refuse ce qui est hors tranche d'après le rapport publié (NBL-D101) ; la garde ajoute :

- **Largage, blocage** : sur un monde industriel exposé au blocage IV.7 (flotte en guerre d'un autre
  camp avec des VC, publiée ou propre), le relevé changerait au poids 14
  (`blocage_industriel_variable_hors_tranche`) ;
- **Largage, capture** : sur le monde vidé, une enveloppe vide (flotte étrangère publiée sans vaisseau,
  ou flotte propre vide à la capture, porteuse comprise) et une flotte armée (étrangère non vide, ou
  propre en guerre non vide) font lever la capture de la base
  (`enveloppe_monde_sans_population_hors_tranche`), ce tour et les suivants : refus
  (`capture_en_orbite_hors_tranche`) ;
- **Construction** : VC du poids 15 au plus bas (publiés, plus constructions, robots transformés et VC
  reçus, moins sondages, retraits et VC lancés en robots) : moins de 25 (`vc_de_bombe_insuffisants`),
  flotte vidée, cargaison ; et blocage IV.7 du monde de la flotte, au départ et à l'arrivée (les VC
  d'une flotte en guerre changent entre le poids 1 et la capture) ;
- **Enveloppe déjà vide** : une flotte propre vide au rapport, avec un ordre de déplacement ou de trajet,
  reste sur son orbite (`flotte_vide` au poids 14, sans levée) ; la garde la compte sur place, pour le
  largage comme pour la capture ordinaire (NBL-D70), l'attaque de robots (NBL-D88) et l'émigration de
  robots (NBL-D95), au lieu de la tenir pour partie ;
- **Transfert vers les protections d'un monde neutre** (antérieur à R7, rendu fréquent par les mondes
  bombés) : « F_f T x VC VP » ou « VC VI » en orbite d'un monde neutre vu au tour, ou d'un monde d'autrui
  que l'ouverture peut vider (surpopulation au pire, plafond nul), sans émigrant du lot qui le prenne au
  poids 5, lève `protection_de_monde_neutre_hors_tranche` au poids 11 ; refus au dépôt, sous le même
  code, comme l'aperçu de M4 et la garde des mondes propres. Le refus vaut aussi dans R2 à R6 :
  correction sur place d'un défaut de la garde, sans changement de résolution ; seuls des lots qui font
  lever le tour (au pire cas de l'ouverture, comme pour un monde propre) sont refusés.

FM, vide et porteuse, et GM, en guerre avec 2 VC, sont en orbite de N : « FM L BOMBE » est refusé ;
sans GM, ou GM en paix, il est accepté. Si FM a 3 VC et GM est vide avec un ordre de départ, le largage est
aussi refusé : GM reste sur N. FE, 5 VC, en orbite de N neutre : « FE T 2 VC VP » est refusé ; avec une
émigration de 3 habitants d'E0 vers N dans le même lot, il est accepté. Lecture alternative : garde
inchangée ; le tour entier lèverait à la résolution.

R02 ne connaît pas ces limites (NBL-D70). Mesures : voir [le Robotron](robotron.md#r7--profil-robotron-bombe1).
Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre 2026 (invariant
exigé pour ce profil).

## NBL-D113 — Hors tranche de C1 et garde du dépôt (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D348, NBL-D368.**

Hors tranche, refusés au dépôt quand le rapport publié suffit à les prévoir, avec les mêmes codes à la résolution
(fonction partagée `population_cargo_refusals`) :

- `cargaison_de_populations_hors_tranche` : une flotte chargée à l’ouverture sonde (poids 2) ou cède des
  vaisseaux (poids 11) ; une flotte chargée à l’ouverture ou qui charge au poids 13 tire (poids 14 ; la riposte la
  viserait), lance des robots ou construit la bombe ; une flotte porteuse de bombe charge. La perte de vaisseaux
  d’une flotte chargée suppose de partager la perte entre MP et populations (§ VII.1.2 p. 37 : la cargaison entre
  dans la défense) : lot C2 ;
- `chargements_populations_concurrents_hors_tranche` : deux flottes d’un même joueur chargent sur un même monde
  (partage du stock, § VIII.1 p. 47, « résolution des conflits de chargement ») : lot C3 ;
- monde d’autrui ou neutre (`cargaison_populations_monde_d_autrui_hors_tranche`, dépôt seul ; la résolution
  donne un refus motivé), mine (`cargaison_populations_et_mine_hors_tranche`), déchargement sur un monde robotisé
  (`dechargement_sur_monde_robotise_hors_tranche`, § V.3 p. 24 : conflit robots–humains, lots R8 et R9).

Restent des levées que seul l’ordre d’un autre joueur provoque, information cachée (la cargaison d’autrui n’est
pas publiée, NBL-D112) : `tir_sur_cargaison_populations_hors_tranche` (un tir direct vise une flotte chargée au
poids 14, ou un tir conditionnel la vise et part) et `cargaison_populations_et_perte_de_vaisseaux_hors_tranche`
(toute autre perte de vaisseau ou de propriétaire d’une flotte chargée). La mesure de NBL-D70 classe le premier
cas `information_cachee` : le lot du tireur, sans ces tirs, passe.

Un tir conditionnel ne part que si le propriétaire de sa cible commet une agression, tir direct ou attaque de
robots (§ VII.1.3 p. 39) ; le moteur tranche ce déclenchement au poids 14 et ne lève qu’ensuite. Les flottes
chargées de son propriétaire ne tirent pas : il tient donc entièrement le cas conditionnel (sans agression de sa
part, aucun tir conditionnel ne part).

Face à un tir direct adverse, le propriétaire n’a qu’un moyen d’éviter la levée : décharger toute la cargaison
au poids 5, sur son propre monde et sous le plafond + 10 (§ IV.6 p. 21). Fuir ne sert à rien : « FK T FE » avec
« FE MM M0 » lève, la cible étant visée au poids 14 avant le mouvement. En transit, ou si la limite d’arrivée
empêche de tout décharger, il n’a aucun moyen. **Ce profil ne doit donc pas être ouvert en partie réelle avant
le lot C2** (combat d’une flotte chargée), à traiter avant R8 et C3. Piste pour C2 : résolution partielle, la
cible défendant avec sa cargaison totale (§ VII.1.2 p. 37) et la levée n’intervenant que si la place restante
après le combat devient inférieure à la cargaison.

Exemple : FE (3 VC, 2 VT, 2 N) sur E0, FK de K (2 VC) sur E0. « FK T FE » : levée
`tir_sur_cargaison_populations_hors_tranche`, le lot de K étant accepté. « FK ? FE » seul : condition non remplie,
le tour se résout ; avec « GE T FK » de E (flotte non chargée), le tir conditionnel part et lève. « FE T FK » :
refus au dépôt de E.

Lectures écartées : appliquer le combat sans la cargaison de populations (résultat faux : la défense de la
cible dépend de sa cargaison) ; refuser au dépôt tout tir sur une flotte étrangère (le combat de R2 à R7
deviendrait injouable) ; jeter les populations excédentaires après une perte (partage non tranché).
Recommandations retenues selon la consigne du propriétaire du projet (arbitrages pris et consignés sans attendre).

Le lot C2 remplace la partie combat, sondage et cession de cette décision (NBL-D114 à NBL-D117) : les deux levées
par information cachée n’existent plus, ni donc la raison de ne pas ouvrir le profil en partie réelle.

## NBL-D114 — Lot C2 : profil `cargaison-populations/1` complété sur place (acceptée le 13 décembre 2026)

Le lot C2 (combat, sondage et cession d’une flotte chargée de populations, [plan](cargaison-populations.md))
modifie `cargaison-populations/1` sur place, sans nouveau profil. Les prédicats `*_supported` et
`action_supported` de tous les profils, celui-ci compris, ne changent pas.

Justification au regard du versionnement par partie (AGENTS.md) et de NBL-D55 :

- le profil, ajouté par le lot C1 (#211), n’a jamais été ouvert en partie réelle : il n’est proposé par aucun
  lanceur (`examples/`), et NBL-D113 interdisait de l’ouvrir avant C2 ;
- aucun tour déjà résolu ne change : avant C2, tout tir sur une flotte chargée, toute perte de vaisseau d’une
  flotte chargée et tout sondage ou cession d’une telle flotte levaient (`tir_sur_cargaison_populations_hors_tranche`,
  `cargaison_populations_et_perte_de_vaisseaux_hors_tranche`, `cargaison_de_populations_hors_tranche`) ; un tour
  résolu ne contenait donc aucun de ces cas, et la défense d’une cible sans populations, les MP perdues et les
  points sont calculés comme avant. Seuls des tours autrefois refusés, sans résultat officiel, sont désormais
  résolus, comme pour NBL-D55 ;
- format inchangé : aucun champ nouveau dans l’instantané, le résultat, l’empreinte du lot gelé ou le point de
  reprise ; deux événements internes s’ajoutent (`perte_n_combat`, `populations_detruites_en_cargaison`).

Un lot déposé et gelé sous C1 dont un ordre a été refusé au dépôt (tir d’une flotte chargée, sondage) n’existe
que dans une partie de recette ; il reste valable : la résolution de C2 accepte tout ce que C1 acceptait.

Lecture écartée : un profil `cargaison-populations/2` ; il garderait un profil C1 que rien ne doit ouvrir (un tir
adverse direct y arrête la résolution) et doublerait la chaîne que R8 et C3 reprendront.

## NBL-D119 — Lot C3 : nouveau profil `cargaison-populations/2` (acceptée le 13 décembre 2026)

Le lot C3 (déclarations « CP : j », « DP : j », « NCP : j », « NDP : j », monde d’autrui, chargements
concurrents, [plan](cargaison-populations.md)) ajoute le profil `cargaison-populations/2`, sur la base de
`cargaison-populations/1` (C1 et C2), avec les prédicats `robotron_population_rights_supported` (maillon de la
chaîne du Robotron) et `population_rights_supported` (la mécanique). Quatre actions au poids 1 :
`declarer_chargeur_population` (« CP : j »), `retirer_chargeur_population` (« NCP : j »),
`declarer_dechargeur_population` (« DP : j »), `retirer_dechargeur_population` (« NDP : j ») : sujet l’auteur,
cible le joueur j, sans quantité (les valeurs de la primitive `declarations-r02/1`). Deux registres
`population_loading_grants` et `population_unloading_grants` (paires (déclarant, bénéficiaire) triées) dans
l’instantané et le résultat ; `None` dans tous les autres profils, champ omis de l’empreinte du lot gelé et du
point de reprise.

Pourquoi un nouveau profil, et non une modification sur place comme NBL-D114 : le format change (deux champs
dans l’instantané, le résultat, l’empreinte du lot gelé et le point de reprise). Modifier `/1` sur place
rendrait indécodables (décodage strict) ses points de reprise et changerait l’empreinte de ses lots gelés, même
de recette ; et `/1` est désormais ouvrable (C2 a levé l’interdiction de NBL-D113). Le plan prévoit un nouveau
profil par lot ; NBL-D114 n’en était l’exception que parce que le format ne changeait pas. `/1` reste identique :
un chargement sur le monde d’autrui y est un refus motivé, deux flottes d’un joueur sur un monde y lèvent
`chargements_populations_concurrents_hors_tranche` (refusé au dépôt). Les lots R8 et C4 partiront de `/2`.

Lecture écartée : modifier `/1` en tolérant l’absence des registres (décodage non strict, deux sens pour un même
profil).

## NBL-D124 — Hors tranche de C3 et garde du dépôt (acceptée le 13 décembre 2026)

Au dépôt (`_population_cargo_diagnostics`, codes de la résolution) : un monde neutre
(`cargaison_populations_monde_neutre_hors_tranche`, lot C4), une mine (`cargaison_populations_et_mine_hors_tranche`),
un monde robotisé (`aucun_non_converti_sur_monde_robotise`, `dechargement_sur_monde_robotise_hors_tranche`), un
monde non vu au tour (`cargaison_populations_monde_d_autrui_hors_tranche`). La garde de NBL-D70 compte le
déchargement chez autrui dans les arrivées du monde (population publiée au plus haut, plafond sans agrandissement
d’autrui) : `surpopulation_a_l_arrivee` au pire cas. Plus de refus `chargements_populations_concurrents_hors_tranche`
dans ce profil.

Restent des levées que seuls les ordres d’autres joueurs provoquent (information cachée) : leurs arrivées sur le
même monde (émigrations, déchargements, `surpopulation_a_l_arrivee`), et celles de la base. Convertis (C5), robots
(R8), monde sans population (C4), droit de MP « C : j » et pillage restent hors de la chaîne.

## NBL-D125 — Lot C4 : nouveau profil `cargaison-populations/3` (acceptée le 13 décembre 2026)

Le lot C4 (déchargement sur un monde sans population, [plan](cargaison-populations.md)) ajoute le profil
`cargaison-populations/3`, sur la base de `cargaison-populations/2` (C1 à C3), avec les prédicats
`robotron_population_capture_supported` (maillon de la chaîne du Robotron) et `population_capture_supported` (la
mécanique). Aucune action nouvelle : « F_f D (x) N » (`decharger_non_convertis`) change seulement de portée. Aucun
champ nouveau : instantané, résultat, empreinte du lot gelé et point de reprise ont exactement les champs de `/2`.

Pourquoi un nouveau profil, alors que le format ne change pas (critère de NBL-D114) : un tour résolu sous `/2`
changerait. Dans `/2`, un déchargement sur son propre monde de plafond nul est accepté au dépôt avec la condition
`possession_au_poids_5_a_verifier` ; si l’ouverture vide ce monde (§ IV.6 p. 21), il est neutre et vide au poids 5,
et `/2` résout le déchargement en refus motivé `possession_au_poids_5_requise` (la cargaison reste à bord). Sous
C4, le même lot prend le monde. Ce cas n’était pas un refus « hors tranche » levé à la résolution, mais un résultat
officiel : la modification sur place est exclue (contrairement à NBL-D114, où chaque cas nouveau levait). `/2` reste
identique : monde neutre refusé au dépôt (`cargaison_populations_monde_neutre_hors_tranche`), refus motivé à la
résolution. Exemple (test `test_own_world_emptied_at_the_opening_is_taken_back`) : E0 de E, 5 habitants, plafond 0,
FE y porte 3 non-convertis ; tirage où les 5 meurent à l’ouverture : `/2` refuse le déchargement, E0 reste neutre ;
`/3` rend E0 à E avec 3 habitants.

Les lots R8 et C5 partiront de `/3`.

Lecture écartée : modifier `/2` sur place (change un résultat officiel possible, dépôt accepté à l’appui).

## NBL-D129 — Garde d’un monde pris au poids 5 : stocks, arrivées et reprise (acceptée le 14 décembre 2026)

Revue du lot C4. Trois corrections du dépôt et du point de reprise ; aucune règle ni aucun résultat officiel ne
change (moteur intact).

- **VI et VP d’un monde pris** (`validate`, cessions du poids 11 depuis un monde) : un monde neutre vu au tour, que
  le lot de l’auteur peut prendre au poids 5 (`potential_captures` : émigration gagnante, ou déchargement sur un
  monde vide dans un cas d’ouverture), est borné par ses VI et VP publiés, comme un monde propre :
  `vi_connus_insuffisants` ou `vp_connus_insuffisants` si la somme demandée les dépasse ; sinon la condition
  `possession_et_vaisseaux_a_verifier` demeure. Auparavant, seule la condition était posée et deux cessions de 1 VI
  depuis un monde pris qui n’en a qu’un levaient `conflit_de_ressource_transfert` au poids 11. Jamais excessif : un
  monde neutre ne gagne aucun vaisseau avant le poids 11 (aucune construction ni apport d’autrui sur un monde
  neutre ; flottes neutres armées impossibles dans ces profils), le combat ne peut qu’en ôter ; une somme au-delà du
  stock publié lève donc si le monde est pris et que chaque ordre tient seul, et n’aboutit sinon à aucun transfert
  complet (refus motivés `vi_insuffisants`, `possession_requise`) : même convention que pour un monde propre.
  Le trou existait aussi sur `main` pour une prise par émigration (`robotron-emigration/1`, `robotron-bombe/1`,
  `cargaison-populations/1` et `/2`) : la garde y refuse désormais ces lots, qui levaient seuls (mesure du
  différentiel dans `docs/cargaison-populations.md`). La conversion VP → VI (`possession_et_vp_a_verifier`) n’est
  pas touchée.
- **Surpopulation à l’arrivée sur un monde neutre** (`_combat_guard`, profil `/3`) : les non-convertis déchargés
  n’arrivent que sur un monde vide au poids 5 ; si des habitants survivent à l’ouverture, le déchargement est un
  refus motivé (NBL-D127). Arrivées au plus haut : population publiée + émigrations si le monde reste peuplé dans
  tous les cas d’ouverture ; sinon `max(population publiée, déchargements) + émigrations`. Exemple : N neutre,
  3 habitants, plafond 0, « FE D 9 N » : accepté (survivants : refus motivé ; morts : 9 ≤ 10) ; avec 2 émigrés de
  E0 en plus : refusé `surpopulation_a_l_arrivee` (11 > 10 si l’ouverture vide le monde).
- **Point de reprise** : le droit de déchargement se lit sur la phase qui précède le poids 5, propriétaire compris
  (le monde est pris au poids 5, après le déchargement). Contrefaçon couverte par les tests : N rendu peuplé
  (3 habitants) à la phase 4 en gardant la prise de E : refusée.

Limites : un point de reprise qui retire l’événement de déchargement et rend la cargaison, ou qui porte le
déchargement sur un monde propre de l’auteur autre que celui de l’orbite, n’est pas recoupé par
`_valid_result_population_rights` (contrôle des droits, pas de la cargaison ni de l’orbite ; limite de C1 à C3).

## NBL-D135 — Hors tranche de C5 (acceptée le 14 décembre 2026)

> **Amendée dans `complet/1` par NBL-D396.**

Restent hors du profil, refusés au dépôt **et** à la résolution :

- **Monde d’autrui ou neutre** : chargement et déchargement (N, C, P) ; au dépôt
  `cargaison_populations_monde_d_autrui_hors_tranche` (comme C1), à la résolution refus motivé
  `possession_au_poids_5_requise` ou `possession_au_poids_13_requise` (le monde peut avoir changé de propriétaire).
- **Déclarations « CP » et « DP »** (C3) et **prise d’un monde vide par déchargement** (C4) : actions
  `ordre_hors_tranche` ; champs `population_loading_grants` et `population_unloading_grants` absents.
- **Mines** : `cargaison_populations_et_mine_hors_tranche` (NBL-D127), au dépôt et à la résolution.
- **Robots et Bombe** (R8, R7) : la classe Robotron n’est pas admise dans la chaîne du Missionnaire.
- **Brouillon** : il nomme les quatre ordres et leurs conditions, mais n’en propose aucun d’office (comme C1).
- **Surpopulation à l’arrivée** : un déchargement est exact (cargaison publiée) et aucune mort de l’ouverture
  n’est garantie (une chance sur deux par excédentaire) ; si le monde peut dépasser sa limite quand tous les
  excédentaires survivent, le dépôt refuse avec le code de la résolution (`surpopulation_a_l_arrivee`, ou
  `surpopulation_et_mine_hors_tranche`) au lieu de la condition `place_a_verifier_au_poids_5`. Une arrivée sans
  déchargement garde la condition, comme dans les autres profils.
- **Aperçu** : « C x N » ou « C x P » sur son monde où restent les convertis d’une autre Foi porte la condition
  `monde_entierement_converti_a_verifier` : avec la conversion du poids 15, le monde peut finir entièrement converti
  et passer à cette Foi à l’étape de capture (R02 § VII.4 p. 44, NBL-D48).

Lecture écartée : ouvrir les déclarations dans ce lot (la Foi des convertis déchargés chez un autre joueur et la
prise d’un monde neutre par une Foi demandent un lot à part, sur `missionnaire-cargaison/1`).

## NBL-D140 — Hors tranche du lot R8 et garde du dépôt (acceptée le 14 décembre 2026)

Restent hors du profil, refusés à la résolution et, quand l’auteur peut le prévoir, au dépôt :

- **Humains et robots vers un même monde au poids 5** (non-convertis déchargés ou émigrés, robots déchargés ou
  émigrés) : `emigration_robots_et_populations_hors_tranche` (NBL-D128), refusé au dépôt pour l’auteur ;
  information cachée pour les ordres d’autres joueurs.
- **Robots de deux joueurs vers un même monde** : `emigrations_robots_concurrentes_hors_tranche` (R6) ; information
  cachée (cargaison d’autrui non publiée).
- **Mines** : `cargaison_populations_et_mine_hors_tranche` (NBL-D127), au dépôt et à la résolution.
- **« D x N » sur un monde robotisé** : `dechargement_sur_monde_robotise_hors_tranche` reste (humains contre robots
  de la cargaison : lot R9 avec le tir sur les populations).
- **Dépôt** : monde d’arrivée non vu au tour, `dechargement_robots_monde_non_observe_hors_tranche` (issue inconnue,
  comme NBL-D93) ; sur son propre monde humain, si 4 × R est dans la fourchette de population au poids 5 (plancher
  de l’ouverture à population publiée, moins ses émigrations), `monde_vide_apres_dechargement_de_robots_hors_tranche` :
  le joueur ne vide pas son propre monde par mégarde. Ce refus est **prudent** : la résolution n’a pas
  d’équivalent (le monde vidé devient neutre, `monde_vide_apres_dechargement_de_robots`, sans levée) ; il protège le
  joueur d’une issue que le dépôt ne sait pas exclure, et un lot qui le contourne (population au poids 5 hors de la
  fourchette) se résout normalement. Robots déchargés au-delà de la cargaison publiée :
  `cargaison_robots_insuffisante` ; sans robot : `aucun_robot_a_decharger`. Conditions publiées :
  `robots_traites_comme_une_attaque`, `prise_par_dechargement_a_verifier`,
  `autorisation_dechargement_populations_a_verifier`, `population_au_poids_5_a_verifier`.

## NBL-D141 — Reprise et invariant NBL-D70 du lot R8 (acceptée le 14 décembre 2026)

- **Point de reprise** : décodage strict (`RobotCargo`, `OwnRobotFleet`), puis recalcul
  (`_valid_result_robot_cargo`) : robots finaux = ouverture − déchargés (poids 5) + chargés (poids 13) − perdus
  (poids 14), jamais négatifs, dans la place finale ; chaque perte de cargaison a un montant d’au moins 1 et son
  `player` est le propriétaire de la flotte ; (perte N, perte R) = `_split_cargo_loss` sur la cargaison du poids 14 ;
  motif `populations_detruites` recalculé (Robotron : 2 × humains tués par robots, bombe et tirs sur cargaison ;
  autres classes : −(bombe + cargaison + robots déchargés, NBL-D142), absent si nul). Un monde visé par « D x R »
  compte dans les mondes attaqués du contrôle de l’ensemble robotisé. Droits et populations tuées : NBL-D143.
- **Invariant NBL-D70** : un lot accepté (`GameTurns.submit`, `knowledge.validate`) ne fait jamais lever seul la
  résolution, ni ce tour ni les trois suivants sans ordre, hors information cachée et levées de la base présentes
  dans `cargaison-populations/3` sur le même instantané (mesures dans [robotron.md](robotron.md#mesures-du-lot-r8)).
- **Correctif** trouvé par le fuzz : la place d’un « C x N » compte les robots à bord (`_load_populations`,
  `robots=`) ; sans cela, une flotte pleine de robots qui chargeait des non-convertis levait
  `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` au poids 13.

## NBL-D143 — Reprise : droits de « C x R » et « D x R » et populations tuées (acceptée le 14 décembre 2026)

`_valid_result_robot_cargo` relisait les évènements de robots sans contrôler les droits : un `chargement_robots`
inventé sur le monde humain d’autrui, un `dechargement_robots` inventé sans « DP » et un `populations_tuees` inventé
avec son motif étaient acceptés (revue du lot R8). Le point de reprise (`_valid_robot_rights_and_kills`) contrôle
désormais, comme `_valid_result_population_rights` pour C3 et C4 :

- **« D x R »** (poids 5) : la flotte appartient à l’auteur et est en orbite du monde avant le poids 5 ; le monde, lu
  avant les arrivées (phase qui précède le poids 5), est à l’auteur, à un déclarant « DP : auteur » du résultat, ou
  neutre sans population après les départs.
- **« C x R »** (poids 13) : la flotte appartient à l’auteur et est en orbite ; le monde est à l’auteur au poids 13
  et robotisé (ensemble de l’ouverture, plus les prises et robotisations du poids 5, moins les mondes vidés) ; sa
  population baisse exactement des robots chargés et garde au moins un robot.
- **Populations tuées au poids 5**, recalculées du conflit : pour chaque monde où arrivent des robots (déchargés et
  émigrés, d’un seul joueur), min(population avant le poids 5 − départs du monde, 4 × robots arrivés) sur un monde
  humain, aucune sur un monde robotisé (robots contre robots) ; un seul évènement par monde, au nom de l’arrivant,
  avec le propriétaire du monde en cible. Au poids 14, les populations tuées par les attaques de robots sont bornées
  par la population du poids 13 et par 4 par robot lancé dans le lot gelé. Aucune autre phase.
- **Points** : NBL-D141, avec le −1 de NBL-D142.

Tests de contrefaçon : `test_checkpoint_checks_the_rights_and_the_kills` (chargement sur le monde humain d’autrui,
déchargement sans « DP », populations tuées inventées avec leur motif, tués au-delà du conflit) et
`test_checkpoint_recomputes_the_emperor_penalty`.

## NBL-D144 — Garde du dépôt : monde qu’un « D x R » peut prendre ou vider (acceptée le 14 décembre 2026)

Défaut bloquant de NBL-D70 trouvé par la revue du lot R8 : un « D x R » chez un déclarant peut prendre le monde ou,
à égalité, le vider dès le poids 5, alors que le dépôt validait les autres ordres de l’auteur comme si le monde
appartenait encore au déclarant. Exemples : P0 (P, 10 robots, « DP : M ») ; FM (M) décharge 10 ou 11 robots, GM (M)
tire sur les protections de P0 : `protections_non_admissibles_au_poids_14` (son monde ou un monde neutre) ; à
égalité, FM transfère 1 VC vers les VP ou les VI de P0 : `protection_de_monde_neutre_hors_tranche`.

- **Pire cas, refus prudent** : les ordres cachés du propriétaire ne peuvent que réduire sa population ou ses robots
  avant le poids 5. La prise est donc certaine quand 4 R dépasse la population visible (monde humain) ou R les robots
  visibles (monde robotisé) ; sinon l’issue reste ouverte (prise, monde neutre ou monde conservé). Par simplicité, tout
  « D x R » sur le monde d’un autre joueur (vu au tour) rend le monde « disputé » pour le lot de l’auteur, même quand
  la prise est certaine : la revue de contrôle mesure environ deux tiers de refus de VC→VP/VI évitables, sans
  risque pour NBL-D70. Un resserrement (refus seulement quand l’issue est ouverte) reste possible plus tard.
  *Réalisé pour les transferts vers les VP et les VI par le lot Q, bloc E (NBL-D259).*
- **Refus** `ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche`, au dépôt, de tout ordre de l’auteur
  dont la résolution lève selon le propriétaire après le poids 5, depuis une flotte en orbite du monde disputé :
  tir sur les protections (« F_f * M ») et transferts de VC vers les VP ou les VI du monde (« F_f T x VC VP »,
  « F_f T x VC VI »). L’ordre seul, ou le « D x R » seul, reste accepté.
- **Conditions** (aperçu) : le « D x R » chez autrui porte `monde_d_autrui_pris_ou_vide_au_poids_5` ; les ordres
  de l’auteur sur ce monde dont l’issue (appliqué ou refus motivé) suit le propriétaire du moment, sans levée
  possible, portent `possession_apres_dechargement_de_robots_a_verifier` : « D x MP », « C x MP », « C x N »,
  « C x R », attaque de robots, bombe.
- **Recherche systématique** (`/tmp/r8dev/famille.py`) : chaque action du profil, avec toutes les flottes et tous les
  mondes de l’auteur en sujet et tous les mondes, flottes et joueurs en cible (quantités 1, 2, 4 ou aucune), ajoutée
  à un « D x R » qui perd, vide ou prend le monde : monde robotisé d’autrui (9, 10, 11 robots contre 10), monde humain
  d’autrui (1, 2, 3 robots contre 8 humains), son propre monde humain (le monde devient robotisé), monde neutre vide
  (il devient le sien), auteur Robotron ou Empereur, avec flottes porteuses de bombe, de MP et de non-convertis en
  orbite. Avant : 64 combinaisons acceptées qui lèvent, toutes de la famille ci-dessus ; après : 0. Les autres
  combinaisons qui lèvent étaient déjà refusées au dépôt (monde non possédé, humains et robots vers un même monde,
  monde neutre).
- Son propre monde (renfort ou robotisation) et un monde neutre vide (prise certaine pour un lot seul) ne sont pas
  disputés : rien ne change.

Lecture écartée : refuser le « D x R » lui-même chez autrui (ferme la règle de NBL-D138 pour un cas rare) ; borner
le pire cas par la population publiée (4 × R contre le plancher de l’ouverture) : le propriétaire peut l’abaisser
par des ordres cachés, et le refus ne touche que des combinaisons rares.

## NBL-D151 — Hors tranche du lot R9 (acceptée le 14 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D199, NBL-D348.**

- **Mines** (monde minier ou à capacité minière) : `tir_monde_mine_hors_tranche`, au dépôt et à la résolution
  (compteurs miniers d’un monde vidé non tranchés, comme NBL-D101).
- **Tir sur les protections et tir sur les populations ou les industries d’un même monde** (même auteur ou non) :
  `tir_monde_et_protections_hors_tranche` ; le partage des VP et VI entre deux tirs lus sur le même état n’est pas
  tranché. Refusé au dépôt pour l’auteur ; entre joueurs, information cachée.
- **Convertis et martyrs** : la règle tire sur les populations « sans distinction de convertis » ; aucun profil de la
  chaîne du Robotron n’a de convertis ; si un profil futur en avait, la résolution lève
  `martyrs_tir_populations_hors_tranche`. À reprendre par la chaîne du Missionnaire (martyrs de M6, partage N / C
  de NBL-D132).
- **Tir sélectif** sur les seuls VP ou VI, Jihad du tir sur un monde, Pirate : hors de la chaîne.
- **Classes hors profil** : NBL-D150.

## NBL-D152 — Garde du dépôt et invariant NBL-D70 du lot R9 (acceptée le 14 décembre 2026)

- La garde (`_combat_guard.combat_guard`) compte le tir sur un monde parmi les ordres qui touchent le monde d’orbite.
  Au pire cas, un tir sur les populations détruit tous les VP, un tir sur les industries tous les VI, avant la
  capture ; un tir sur les populations peut aussi vider un monde d’autrui, qui devient neutre. Les cas de capture
  ajoutent ces hypothèses : `capture_en_orbite_hors_tranche` (prise d’un monde industriel qui change de camp,
  prudence héritée de R2) est refusé au dépôt quand l’un d’eux le permet.
- Un tir qui vide une flotte n’existe pas (le monde ne riposte pas) ; une flotte vide est refusée au dépôt
  (`flotte_vide_pour_tir`) et sans effet à la résolution.
- **Refus prudent, systématique** : `capture_en_orbite_hors_tranche` refuse le tir seul dès qu’une hypothèse de pire
  cas permet la prise d’un monde industriel par une flotte de l’auteur en guerre, même quand la chaîne ne lève jamais.
  Exemple : J0 (VP 2, 5 industries), FM de M en guerre en orbite ; « FM * P » est refusé alors que la résolution passe.
  La revue mesure environ 4 % des tirs plausibles seuls refusés, et environ 75 % des tirs sur un monde humain
  industriel dont seul le bouclier visé existe, avec une flotte de l’auteur en guerre. C’est la prudence héritée de R2
  (`F_f * M` est refusé à l’identique dans le même état) : sans risque pour NBL-D70, resserrable plus tard.
- Mesures : `docs/robotron.md`, section R9.

## NBL-D153 — Reprise : tirs sur un monde recalculés (acceptée le 14 décembre 2026)

Le point de reprise (`_checkpoint._valid_result_world_fire`) recalcule le plan des tirs au poids 14 sur l’état
reconstruit avant les tirs (flottes, mondes, joueurs du résultat, ensemble robotisé de l’instantané corrigé des
évènements du poids 5) et exige les mêmes évènements (`tir_populations`, `tir_industries`, `perte_vp_combat`,
`perte_vi_combat` des mondes visés, `populations_tuees_par_tir`, `robots_detruits_par_tir`,
`industries_detruites_par_tir`, `monde_vide_apres_tir`), les mêmes issues (appliqué ou motif), et, au Robotron,
`industries_detruites` égal à 2 × (industries détruites par tir + par bombe), rien aux autres classes. Les
populations tuées entrent dans le contrôle des droits de R8 (`populations_detruites`, joueur lié au propriétaire).
Hors du profil, aucun ordre ni évènement de tir sur un monde n’est admis. Un monde vidé par le feu peut quitter
l’ensemble robotisé.

## NBL-D155 — Garde du dépôt : protections mixtes créées par le lot de l’auteur (acceptée le 14 décembre 2026)

Défaut de NBL-D70 relevé par la revue du lot R9, présent depuis `robotron-combat/1` dans les onze profils de la
garde (`robotron-combat/1`, `robotron-robots/1`, `robotron-construction/1`, `robotron-attaque/1`,
`robotron-emigration/1`, `robotron-bombe/1`, `cargaison-populations/1` à `/3`, `robotron-cargaison/1`,
`robotron-tirs/1`) : la garde `repartition_protections_mixtes_hors_tranche` ne lisait que les VI et VP publiés.
« FM * M » et « FM T 2 VC VI » vers J0 (1 VP publié) étaient acceptés : au poids 14, J0 a 2 VI et 1 VP, le tir ne les
détruit pas tous et la résolution levait. Même chose avec deux « T 1 VC VI », des VP versés à un monde qui n’a que
des VI, ou les VC d’une autre flotte de l’auteur.

- **Correction au dépôt** : la garde compte, pour le monde visé, les VI et VP que le lot de l’auteur y verse ou y
  retire avant le poids 14 (`world_gain`, `world_loss`, déjà calculés pour la capture), puis applique la même
  règle au pire cas : tireur sans ses VC versés, DEF publié sinon 12. Code inchangé.
- **Prudence** : un lot que la résolution aurait passé avec le DEF réel peut être refusé (exemple : « FM T 1 VC VI »,
  2 VC et 3 VT contre 1 VI et 1 VP, DEF de J non publié). Fuzz ciblé (graines 1 à 3) : 1 203 lots acceptés sur
  `main`, dont 471 levaient ; sur la branche 686 acceptés, 0 levée ; 46 refus nouveaux de lots qui ne levaient pas.
- **Profils antérieurs** (`tirs-protections/1` à `pilote-ordinaire/5`, chaîne du Missionnaire) : pas de garde ni
  d’invariant NBL-D70 ; l’aperçu y annonce `protections_mixtes_destruction_totale_a_verifier` et la résolution
  lève (écart mesuré de la parité, [parite-depot-resolution.md](parite-depot-resolution.md)). Non modifiés.
  `tirs-protections-mixtes/1` et ses descendants répartissent les pertes (NBL-D12) : pas de levée.
- Les trois levées `repartition_protections_mixtes_hors_tranche` classées « base » par `fam_r9.py` (revue de R9)
  sont de cette famille (« T 1 VC VI » répété avec « * M ») et sont désormais refusées au dépôt.

Lecture écartée : répartir à la résolution selon NBL-D12 dans ces profils ; la règle est tranchée, mais ce serait
changer la capacité du profil (matrice) et accepter des lots que la garde refuse aujourd’hui.

## NBL-D159 — Lot P6 : ordres déjà refusés exclus, politique de version et mesure (acceptée le 14 décembre 2026)

Les trois contrôles de NBL-D156 à NBL-D158 ne lisent que les ordres du lot que rien d’autre ne refuse : un ordre
déjà en erreur (budget, population, liaison…) ne fait pas refuser les autres. Sans cette règle, le fuzz retirait,
avec un ordre invalide, un ordre valide qui ne levait pas (deux tours résolus changés sur 3 600 galaxies).

Politique de version de NBL-D55, correction sur place : seul le dépôt change. La résolution, les rapports, les
résultats et le codec des points de reprise ne changent pas ; aucun format publié ne change ; un lot gelé se résout
comme avant, et ni la restauration ni le rejeu ne rejouent le dépôt (un lot déjà accepté reste accepté). Un tour
résolvable ne change donc pas ; seuls des lots qui levaient sont désormais refusés au dépôt. Le fuzz différentiel
contre `origin/main` l’a vérifié (voir [la parité dépôt-résolution](parite-depot-resolution.md#p6--diagnostics-de-dépôt-réalisé)) :
aucun tour résolu ne change, et chaque refus qui change s’explique par un lot nouvellement refusé qui levait seul
(`deposit_changes`). Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.

## NBL-D161 — Lot P7 : correction sur place, profils couverts (acceptée le 14 décembre 2026)

Politique de version de NBL-D55 : la règle de NBL-D160 s’applique sur place, sans nouveau profil, dans tous les
profils de `hidden_budget_supported`, lançables ou non. Un tour change seulement si les dépenses d’un monde dépassent
le budget du poids 1 sans dépasser le budget d’ouverture. Avant NBL-D160, un tel tour levait toujours
`budget_de_production_insuffisant` au dernier contrôle du lot, juste après le poids 1 et avant le poids 2 : il
n’avait aucun résultat officiel. Le tour se résout désormais, ou s’arrête plus loin sur un autre refus. Tout autre tour suit exactement le
même chemin : quand le budget suffit, `budget_refusals` ne rend rien et le lot n’est pas touché.

Le format publié ne change pas. Le motif est une issue (`Outcome`) du champ `outcomes` du résultat, que le codec
des points de reprise encode déjà. Le rapport du joueur publie l’ordre comme non appliqué (`OwnOutcome` :
identifiant, poids, appliqué), comme tout refus motivé, sans le motif. Aucun profil n’est créé ni renommé.
Le rejeu d’un tour déjà résolu donne le même résultat, et sa restauration aussi : ce tour n’a aucun refus de ce
motif, et le recalcul de NBL-D162 n’en trouve aucun.

Mesures du fuzz différentiel contre `main` (`dae5ed6`), dans des processus séparés :

- aucun tour résolu ne change ;
- seuls changent des tours qui levaient `budget_de_production_insuffisant` (`--comparer … --seul-p7`) ;
- sous `before_p7`, le candidat redonne les traces de `main` octet pour octet.

Voir [la parité dépôt-résolution](parite-depot-resolution.md#p7--budget-du-poids-1-réalisé).

Effet sur deux contrôles du dépôt de P6, qui restent inchangés. Ils supposaient qu’une dépense acceptée s’exécute ou
fait lever le tour (NBL-D157). Un ordre que NBL-D160 refuse ne dépense rien et n’émigre pas. Deux refus du dépôt
peuvent donc devenir excessifs ; la surpopulation certaine peut aussi devenir insuffisante (voir la fin) :

- la borne de stock d’un chargement (NBL-D157) retire les UP du lot. Sur un monde en surpopulation d’ouverture, sans
  flotte d’un autre camp en orbite, ces UP peuvent ne pas être dépensées. Avec une telle flotte en orbite, aucune
  borne de stock n’est posée ;
- la surpopulation certaine (NBL-D158) compte les émigrants du lot. Une émigration depuis un monde sous blocage ou
  en surpopulation peut être refusée.

Le fuzz mesure ces refus excessifs sur 1 000 galaxies des 13 profils concernés. Sur 1 579 lots refusés par P6, 5 se
résolvent désormais quand on les rejoue seuls avec le dépôt d’avant P6. Les 5 sont des refus pour surpopulation
certaine sur une mine (NBL-D158). Le fuzz ne tire aucun cas pour la borne de stock.

Insuffisance de NBL-D158 (revue indépendante) : le contrôle déduit les propres départs de l’auteur, que NBL-D160 peut
refuser. Exemple : mine N d’E (10 habitants, plafond 12, budget de 10) sous blocage par 8 VC d’A en guerre ;
« C 5 DEP » sur N, « N E 3 → E0 », « E0 E 4 → N » : le dépôt compte 10 − 3 + 4 = 11 ≤ 12 et accepte ; l’émigration
depuis N est refusée au poids 5, N monte à 14 et le tour lève `surpopulation_et_mine_hors_tranche` au lieu de
`budget_de_production_insuffisant` sur `main`. Le blocage dépend de la posture cachée d’A : information cachée, hors
de NBL-D70, et aucun tour qui se résolvait ne change. Sur 100 profils × 1 000 galaxies, 34 tours lèvent ainsi à cause
d’un refus de NBL-D160 (dont 4 dans les profils lançables).

Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.

## NBL-D162 — Lot P7 : le point de reprise recalcule les refus du budget (acceptée le 14 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

La restauration (`_checkpoint._valid_result_budget`) ne relit pas les issues `budget_du_poids_1_insuffisant` :
elle les recalcule depuis l’instantané et le lot gelé. Le budget de chaque monde est refait sur l’état du poids 1
du résultat (cadre « 1 », sinon « initialisation », sinon l’instantané) :

- relevé du blocage (`BlockadeWindow`) dans les profils qui le portent, sinon `min(industries, population, MP)`,
  limité par l’activité D13 ;
- budget d’ouverture refait sur l’instantané ;
- coûts des ordres refaits par `production_claims`, la fonction de la résolution, sur les plafonds et les classes
  du résultat.
- Limite : le recalcul fait confiance au cadre « 1 » stocké dans le résultat (même modèle que les validateurs des
  cadres 5, 13 et 14) ; un cadre falsifié de façon cohérente avec les issues passe encore.

`budget_refusals`, partagée avec la résolution, doit rendre exactement les ordres qui portent ce motif. Chacun a une
seule issue, non appliquée, au poids et au nom du joueur de l’ordre. Hors de `hidden_budget_supported`, aucune issue
ne porte ce motif ; un recalcul qui lèverait (dépenses au-delà du budget d’ouverture) rejette le point.

Un point de reprise produit avant NBL-D160 n’a aucun refus de ce motif. Son recalcul n’en trouve aucun, puisque le
tour s’est résolu avec des dépenses dans le budget du poids 1 : il se restaure comme avant. Recommandation retenue
selon la consigne du propriétaire du projet du 12 décembre 2026.

## NBL-D169 — Lot P8 : correction sur place, point de reprise et garde du dépôt (acceptée le 14 décembre 2026)

Politique de version de NBL-D55 : NBL-D163 à NBL-D168 s’appliquent sur place, sans nouveau profil, dans les 97 profils
dotés du tir, lançables ou non. Les trois conditions de NBL-D55 sont tenues :

1. **Aucun tour déjà résolvable ne change** : chaque règle ne joue que dans une situation où le profil levait
   `UnsupportedScenario` au poids 14 (codes de `P8_CODES`) ; ailleurs, le calcul et l’ordre des évènements sont les
   mêmes. Le précédent de NBL-D114 (profil jamais ouvert en partie réelle) n’est pas invoqué : aucune règle ne change
   un tour qui se résolvait.
2. **Format publié identique** : les motifs `flotte_vide` et `cible_vide` sont des issues du champ `outcomes`, que le
   codec encode déjà ; le rapport publie l’ordre comme non appliqué, sans motif (`OwnOutcome`). Les évènements nouveaux
   d’un tour qui levait sont de types existants (`tir_concentre`, `perte_*_combat`, `saut_trajet`, `embuscade`).
3. **Rejeu et restauration identiques** : un tour résolu avant P8 n’a aucun tir sans effet ni trajet arrêté par une
   embuscade ; le recalcul du point de reprise n’en trouve aucun.

Point de reprise (`_checkpoint._valid_result_combat_fallback`) : ce qui est nouveau est recalculé. Sur les flottes de la
phase qui précède le cadre « 14 », chaque ordre de tir dont la flotte tireuse est vide doit porter `flotte_vide`,
sinon chaque ordre dont la cible est vide `cible_vide`, et aucun autre ordre de tir ne porte ces motifs (une issue,
non appliquée, au poids et au nom du joueur de l’ordre). Un tir sans effet ne publie ni `tir_flotte` ni perte de son
fait ; une cible vide ne subit aucune perte de combat et reste vide au cadre « 14 ». Les trajets arrêtés ne sont pas
lus dans les motifs : ils sont déduits des évènements. Un trajet est arrêté quand sa flotte subit une `embuscade` et
que ses vaisseaux du cadre d’avant « 14 », moins ses `perte_vc_*` et `perte_vt_*` de combat et d’embuscade, tombent à
zéro ; il doit alors porter une seule issue, non appliquée, `flotte_vide`, ne publier aucun saut après l’embuscade et
finir vide au cadre « 14 » sur le monde de l’embuscade. Hors de `combat_fallback_supported`, aucun de ces cas n’est
admis. Même limite que NBL-D162 : le recalcul fait confiance aux cadres stockés.

Garde du dépôt du Robotron (NBL-D70) et du Jihad (NBL-D63) : inchangées. Elles refusent toujours, au pire cas, le tir
qui peut vider sa cible (`tir_destruction_complete_hors_tranche`), le tir sur une enveloppe publiée
(`combat_flotte_vide_hors_tranche`) et la répartition mixte incertaine (`repartition_protections_mixtes_hors_tranche`,
NBL-D155). La base ne lève plus dans ces cas : ces refus deviennent excessifs, sans risque pour l’invariant de
NBL-D70, puisque P8 n’ajoute aucune levée. Leur relâchement est laissé à un lot de la garde.

Dépôt : aucun refus nouveau. La condition `protections_mixtes_destruction_totale_a_verifier` disparaît, la condition
`cible_vide_au_rapport` apparaît (NBL-D164) ; l’acceptation d’un lot ne change pas.

Mesures (fuzz différentiel contre `main`, `214d23c`, processus séparés) : aucun tour résolu ne change ; seuls changent
des tours qui levaient un code de `P8_CODES` (`--comparer … --seul-p8`) ; sous `before_p8`, le candidat redonne les
traces de `main` octet pour octet. Rejoués avec les tests de `main`, les 78 253 appels que `main` résout et que le
candidat rejoue donnent le même résultat à tirage égal (78 233 ; les 20 autres sont des appels du fuzz du Jihad joués
sous une autre graine : le `rng` partagé du test se décale après une galaxie que `main` arrêtait, et la graine des
tirages est celle de la galaxie, pas d’un tour résolu qui changerait) ; les 478 levées qui changent sont toutes des
codes de `P8_CODES`.
Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [la parité dépôt-résolution](parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D177 — Lot « Alliances » : garde du dépôt et invariant NBL-D70 (acceptée le 14 décembre 2026)

Aucun refus nouveau n’est ajouté au dépôt. Une alliance retire des embuscades, du blocage, une prise de monde et des
prises du piratage. Elle ajoute seulement des tirs conditionnels, que les règles complètes du combat (P8) résolvent.
Sur le blocage, l’embuscade et la capture, son effet est celui de la paix des flottes du déclarant, posture que le
dépôt ignore déjà (information cachée). Mesure (`tests/alliances_fuzz.py`) : chaque lot accepté est rejoué seul,
puis suivi de trois tours sans ordre, sur l’état tiré par `parite_fuzz` avec un registre aléatoire et des
déclarations aléatoires. Chaque levée est comparée au même lot, sans déclaration, sous `rapport-chargements-mp/1`, et
à la même base avec les flottes des autres joueurs en paix. Sur 300 galaxies d’Empereurs et 300 avec Pirate, aucune
levée n’est imputable aux alliances. Les levées héritées sont surtout `surpopulation_et_mine_hors_tranche`. Exemple :
une émigration acceptée vers une mine pleine que le blocage d’un ennemi en guerre empêchait de partir, et qui part
quand l’ennemi est en paix ou allié. `tests/parite_fuzz.py` tire le registre et les déclarations uniquement dans
`alliances/1` : les traces des profils existants sont identiques à `main`, octet pour octet (Empereurs et Pirates,
300 galaxies). `_stable_repr` retire `alliance_grants=None`.
Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.

## NBL-D178 — Lot « Alliances » : hors tranche (acceptée le 14 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D359.**

Restent hors tranche :

- la publication du registre dans le compte rendu (rubrique « alliés, ennemis », § VIII p. 45) ;
- les alliances dans les familles Missionnaire (conversion, Jihad), Robotron et trésors, qui ont leurs propres chaînes ;
- l’effet sur les tirs conditionnels des protections (« VI M_m ? F_f »), que le moteur ne raccorde pas ;
- des scores liés aux alliances : les règles n’en prévoient pas.

Aucun de ces points ne peut être atteint dans `alliances/1`, ce qui rend inutile tout refus au dépôt.

## NBL-D183 — Lot « Martyrs » : hors tranche (acceptée le 14 décembre 2026)

- **Plusieurs Foi sur le monde visé au poids 14** (conflit de Foi en attente après des émigrations du poids 5) : le
  partage entre Foi n’est pas tranché ; la résolution lève `martyrs_plusieurs_fois_hors_tranche`. Cas prévisible par
  l’auteur : « F_f * P » et une émigration de convertis (« E x C », « E x P ») du même lot vers le monde visé, refusés
  au dépôt (`tir_populations_et_emigration_convertis_hors_tranche`) ; entre joueurs, information cachée.
- Mines, tir sur les protections et sur le monde ensemble, tir sélectif des VP, bombe : comme NBL-D151 et NBL-D66.
- Le point I2 reste ouvert (NBL-D181).

## NBL-D184 — Lot « Martyrs » : point de reprise (acceptée le 14 décembre 2026)

Les convertis au poids 14 ne sont pas dans les cadres de phase : la résolution les écrit dans `convertis_avant_tir`
(monde, Foi, convertis). Le point de reprise contrôle chaque entrée (une par monde visé et appliqué, Foi de
Missionnaire, 1 à la population du cadre qui précède le poids 14 ; convertis de l’ouverture exacts si aucun
évènement antérieur — émigration, cargaison, déconversion, surpopulation — ne touche le monde), puis recalcule le
plan, le partage N / C, les parts des tireurs, les martyrs (motif `martyrs` avec ceux de la cargaison), le motif
`populations_detruites` de l’Empereur et de l’Antiquaire, les traces `destruction_en_jihad` des tirs du
Missionnaire contre sa cible et `destructions_en_jihad` ; `destructions_en_combat` d’un Missionnaire sans Jihad est
borné par ses destructions de ces tirs (ses vaisseaux détruits en combat ne sont pas recalculés par la base). En
Jihad, les industries d’un tiers (même sur un monde corrompu par la cible) entrent dans cette borne, et une trace
`destruction_en_jihad` de plus que les destructions du plan qui peuvent la porter est refusée (sauf si une flotte
porte l’identifiant du monde visé : la trace peut alors venir d’un tir de flotte).

Une entrée `convertis_avant_tir` est exigée pour chaque monde visé par un tir sur les populations appliqué qui
portait des convertis à l’ouverture, sauf si les départs tracés avant le poids 14 (`emigration_convertis`,
`chargement_convertis`, `deconversion`, `mortalite_convertis`) ou une `emigration_perdue` (vers un trou noir, sans
nombre de convertis) ont pu les épuiser ; ses convertis sont bornés par ceux de l’ouverture plus les arrivées du tour
(`emigration_convertis`, `dechargement_convertis`), quelle que soit leur Foi.

Reste non contrôlé : le registre final des convertis (`result.converts`) n’est pas recalculé par la base, pas plus
que dans les lots qui précèdent (conversion, émigration, cargaison) ; un registre final contrefait (par exemple
+5 convertis sur un monde, avec ou sans tir) est accepté à la reprise.

## NBL-D185 — Lot « Martyrs » : invariant NBL-D70 et différentiel (acceptée le 14 décembre 2026)

Mesure (`run_fuzz` de `tests/test_missionnaire_tirs.py`, `/tmp/mardev/run_fuzz.py`, graines 1 à 8, 400 parties
chacune) : états de C5 avec des convertis sur des mondes d’autrui où se tiennent des flottes, lots tirés pour chaque
joueur et déposés par `GameTurns.submit` sur le vrai rapport publié (second dépôt sans les ordres refusés), `close`,
`resolve`, `publish`, deux tours avec ordres puis un sans ; chaque lot accepté est rejoué seul puis suivi de trois
tours sans ordre ; levée « seul » réduite par ddmin ; chaque tour publié avec un tir est capturé et restauré
(point de reprise recalculé). Résultats en [missionnaire.md](missionnaire.md#mesures-du-lot--martyrs--nbl-d185) :
0 levée imputable au lot. Différentiel : `tests/parite_fuzz.py 150 --traces` et traces des modules des chaînes du
Missionnaire et du Robotron identiques à `main` (e0ed28c).

## NBL-D186 — Reprise croisée : chiffres du rapport publié recoupés avec le résultat (acceptée le 14 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

Le point de reprise stockait des rapports publiés que rien ne reliait au résultat : on pouvait y gonfler les VC d’une
flotte, la cargaison à bord ou la population d’un monde vu. La restauration (`_checkpoint._valid_report_figures`)
exige désormais, pour chaque rapport du tour, que :

- l’identité (partie, tour) soit celle du résultat ;
- chaque flotte propre existe à la fin du tour, au joueur, une seule fois, avec la même orbite, les mêmes VC, VT et
  MP, et autant de non-convertis, de convertis et de robots à bord que les registres `population_cargo`,
  `convert_cargo` et `robot_cargo` (0 si absent) ;
- chaque flotte d’autrui vue existe à la fin du tour, à un autre joueur (ou neutre), avec le même propriétaire, la
  même orbite et les mêmes VC et VT (vue détaillée) ou le même total VC + VT (vue en total) ;
- chaque monde vu ce tour avec des détails porte le propriétaire, la population, la limite, les industries, les MP,
  la capacité minière, les VP et les VI du monde final, et, s’il publie des convertis, ceux du registre
  `result.converts` (nombre et Foi).

Pourquoi pas une reprojection complète (`project_report`, qui est déterministe à partir du résultat et du rapport
précédent) : la recette durable (`tests/test_durable.py`, `tests/test_static_treasures_turn.py`) et
[reprise-durable.md](reprise-durable.md) exigent qu’une réouverture ou une publication répétée ne reprojette aucun
rapport (« Aucune reprojection ») ; le point de reprise sert les rapports écrits, figés même si la projection évolue
(NBL-D55). Changer cette exigence demande un arbitrage ; ce lot ne contourne pas ces tests. Le recoupement porte donc
sur les chiffres, pas sur la sélection (quels mondes et flottes sont vus), les souvenirs datés d’un tour antérieur, les
scores publiés, les noms ni les issues d’ordres (les issues MP et l’inventaire des trésors restent contrôlés comme
avant).

Format inchangé ; les 1 502 points de reprise capturés en exécutant 140 modules de test de `main` (6bbd4f6, 102
profils distincts, 1 901 tours, 1 945 rapports publiés) se restaurent tous à l’identique avec ce code.

## NBL-D187 — Reprise croisée : chargements et déchargements rattachés au lot gelé (acceptée le 14 décembre 2026)

Chaque évènement `dechargement_populations`, `dechargement_convertis`, `dechargement_robots` (poids 5),
`chargement_populations`, `chargement_convertis` ou `chargement_robots` (poids 13) doit venir d’un ordre du lot gelé
de même flotte et de même auteur, de nature compatible (« D x P » et « C x P » couvrent N et C), à la phase de
l’ordre ; l’auteur est le propriétaire de la flotte à l’ouverture ; la quantité est positive et, par flotte, auteur
et phase, la somme des évènements ne dépasse pas celle des quantités demandées quand toutes sont explicites
(`_checkpoint._valid_cargo_events_ordered`). Un déchargement inventé sur son propre monde (C1, R8) est refusé. Reste :
un ordre refusé par le moteur peut encore « porter » un évènement contrefait de même quantité.

## NBL-D188 — Reprise croisée : pertes de cargaison imputées au propriétaire de la flotte (acceptée le 14 décembre 2026)

`perte_n_combat`, `perte_c_combat` et `perte_r_combat` portent une flotte de l’ouverture, une quantité positive et
pour `player` son propriétaire, à l’ouverture ou à la fin du tour (flotte passée à d’autres mains), jamais un tiers
(`_checkpoint._valid_cargo_loss_players`). Les martyrs en cargaison suivent, puisque leur `player` est déjà lié à
celui de la perte de convertis (NBL-D134). Ferme le trou hérité de C2.

## NBL-D189 — Reprise croisée : orbite et robotisation des chargements et déchargements (acceptée le 14 décembre 2026)

Le monde d’un déchargement est le monde d’orbite de la flotte à l’ouverture ; celui d’un chargement, son monde
d’orbite dans le cadre du poids 13. Avec le registre des robots, aucun humain n’est déchargé sur un monde robotisé à
l’ouverture (le poids 5 lit l’ouverture) ni chargé sur un monde robotisé à l’ouverture et encore à la fin. Le
registre de fin seul ne suffit pas : une attaque de robots du poids 14 (R5) robotise un monde après un chargement
légitime du poids 13 ; la revue l’a montré par un faux refus de reprise (Robotron J charge 2 humains de J0 au
poids 13 puis l’attaque avec ses robots au poids 14), corrigé avant fusion. Reste non contrôlé : un monde robotisé
au poids 5 (« D x R », « E x R ») sur lequel des humains seraient chargés au poids 13.
Le contrôle est fait dans `_valid_cargo_events_ordered`, pour toutes les natures de cargaison, en plus des droits de
`_valid_result_population_rights` (C3, inchangé).

## NBL-D190 — Reprise croisée : ce qui reste ouvert (acceptée le 14 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- Registre final des convertis (`result.converts`) : toujours non recalculé par la base (NBL-D184). Le recoupement de
  NBL-D186 lie seulement le rapport publié à ce registre : une contrefaçon cohérente du registre et des rapports passe.
- Rapport publié : sélection, souvenirs, scores, noms et issues non recoupés (voir NBL-D186) ; une reprojection
  complète demande de lever l’exigence « Aucune reprojection » de la recette durable.
- Un monde robotisé à l’ouverture qui perd ses robots au poids 5 puis reçoit des humains déchargés reste refusé par
  NBL-D189 comme par le moteur (qui lit l’ouverture) ; aucun cas légitime connu n’est touché.

## NBL-D191 — Lot G : garde du combat relâchée (destruction complète, cible vide, répartition mixte) (acceptée le 17 décembre 2026)

- **Périmètre** : garde du dépôt du Robotron (`_combat_guard.combat_guard`, `robotron-combat/1` et tous ses
  successeurs, cargaison des populations comprise) et garde du Jihad (`turns._jihad_overkill`, `missionnaire-jihad/1`,
  et sa variante C5 de `missionnaire-cargaison/1` et `missionnaire-tirs/1`, NBL-D134).
- **Règle** : là où la base applique les règles complètes du combat (`combat_fallback_supported`, P8), le dépôt ne
  refuse plus `tir_destruction_complete_hors_tranche`, `tir_en_jihad_destruction_complete_hors_tranche`,
  `combat_flotte_vide_hors_tranche` ni `repartition_protections_mixtes_hors_tranche`. Hors de ces profils (aucun
  aujourd’hui parmi ceux de la garde), les gardes restent telles quelles.
- **Classe** : refus prudent devenu excessif (classe (c) du classement des codes) ; aucune levée ajoutée.
- **Pourquoi la résolution sait traiter le cas** : depuis NBL-D163 (lot P8), une flotte vidée par un tir est retirée
  comme dans `flottes-videes/1`, la répartition D12 des protections mixtes s’applique, et depuis NBL-D164 un tir sur
  une enveloppe est sans effet (`cible_vide`). Les règles propres aux profils lisent les pertes : points du Robotron
  (NBL-D67, NBL-D69), points et pénalités du Jihad (NBL-D63 à NBL-D66), martyrs et cargaison (NBL-D134, NBL-D179 à
  NBL-D185), perte des robots à bord (`perte_r_combat`, R8) ; aucune ne suppose que la cible de l’auteur survit.
  Limite (revue du lot) : l’attaque de robots d’un autre joueur suppose encore que sa flotte attaquante survit aux
  tirs. Si un tir désormais accepté vide une flotte qui lance une attaque de robots (« F x R » au poids 14), le tour
  combiné lève `attaque_robots_flotte_videe_hors_tranche` (lot minimal : 20 VC de E tirent sur les 4 VC de J, qui
  attaque avec 2 robots ; chaque lot seul se résout, ainsi que les 3 tours suivants sans ordre). Cette levée dépend
  des ordres de l’autre joueur, donc de l’information cachée admise par NBL-D70 ; elle était inatteignable sur `main`,
  où le tir était refusé. Un tir partiel ne la déclenche pas (les VC perdus sont pris d’abord sur ceux qui devaient
  devenir des robots). À régler dans la base par un lot suivant : une attaque dont la flotte est vidée ne lance aucun
  robot, avec un motif d’issue, au lieu de lever. *Réglée par le lot H* (NBL-D198) : l’attaque est sans effet, motif
  `flotte_vide`.
- **Mesures** : voir NBL-D197 et `docs/parite-depot-resolution.md`, section « G — gardes relâchées ». Contournés un
  par un, ces refus n’ont jamais fait lever un lot seul ni les 3 tours suivants sans ordre (0 levée sur plus de
  4 000 lots refusés au départ de `main`), y compris sur une cible vidée portant robots, populations ou convertis.
- **Lien** : `tests/test_gardes_relachees.py`, `tests/test_robotron_combat.py` (`GuardTests`),
  `tests/test_missionnaire_jihad.py` (`JihadOverkillTests`), `tests/test_missionnaire_cargaison.py`.

## NBL-D192 — Lot G : deux tirs du même auteur sur les mêmes protections (acceptée le 17 décembre 2026)

- **Périmètre** : `knowledge.validate`, profils de la garde (`robotron_combat_supported`) et de la chaîne du Jihad
  (`missionary_jihad_supported`), dotés de `combat_fallback_supported`.
- **Règle** : le refus `tirs_concentres_protections_hors_tranche` n’est plus rendu dans ces profils. Les autres
  profils (sans l’invariant NBL-D70, dont les profils lançables v1, v6, v7, `rapport-chargements-mp/1`) le gardent :
  ce lot ne change aucun dépôt hors de la garde. *Étendu à tous les profils de `combat_fallback_supported` par le
  lot Q, bloc E (NBL-D254).*
- **Classe** : refus sûr devenu excessif (limite de P8).
- **Pourquoi** : NBL-D168 additionne les tirs sur les protections d’un même monde (D11, D12, puis prorata de
  NBL-D60), sans levée.
- **Lien** : `ConcentratedProtectionFireTests`, `EqualityWithM6Tests` (le dépôt de M7 n’en diffère plus de M6 que
  par ce code).

## NBL-D193 — Lot G : budget sous blocage, refus resserré aux lots dépendants (acceptée le 17 décembre 2026)

- **Périmètre** : `budget_sous_blocage_hors_tranche` de la garde du Robotron, profils dotés de
  `hidden_budget_supported` (P7).
- **Règle** : une dépense qui dépasse le budget du poids 1 au pire cas du blocage n’est plus refusée, sauf si le lot
  contient un ordre qui peut dépendre de ce qu’elle produit : émigration (y compris de robots) ou recherche parmi ces
  dépenses, ou tout autre ordre sur ce monde, sur une flotte de son orbite ou sur une flotte que la dépense renforce
  (`_combat_guard._budget_dependents`).
- **Classe** : refus prudent resserré.
- **Pourquoi** : depuis NBL-D160, la base exécute par poids ce que le budget couvre et refuse le reste d’un motif
  (`budget_du_poids_1_insuffisant`), sans lever. Mais un ordre qui consomme la production refusée lève : le fuzz du
  lot l’a montré (`vi_de_conversion_insuffisants` après « construire 19 VI » puis « convertir 1 industrie » sous
  blocage ; `monde_vide_apres_transformation_hors_tranche` après des robots construits puis transformés). Ces lots
  restent refusés.
- **Lien** : `BlockadeBudgetTests`, `GuardTests.test_orders_on_a_blockaded_orbit`.
- *Resserré encore par le lot Q, bloc E (NBL-D261) : les autres flottes de l’orbite ne dépendent plus de la dépense.*

## NBL-D194 — Lot G : départ d’une flotte vidée par son propre lot (acceptée le 17 décembre 2026)

- **Périmètre** : `deplacement_flotte_videe_hors_tranche`, profils de la capture complète (`capture_fallback_supported`).
- **Règle** : le départ (saut ou trajet) d’une flotte que les sondages ou transferts du lot vident n’est plus refusé.
  La garde la compte sur son orbite (capture), comme une flotte déjà vide.
- **Pourquoi** : la base laisse une flotte vide sur son orbite (`flotte_vide`, sans levée) ; depuis P3 (NBL-D105),
  l’enveloppe ainsi créée suit D15.
- **Lien** : `GuardTests.test_fleet_emptied_by_its_own_lot_does_not_leave`.

## NBL-D195 — Lot G : changement de camp d’un monde industriel (acceptée le 17 décembre 2026)

- **Périmètre** : contrôle de capture de la garde (`capture_en_orbite_hors_tranche`), profils de la capture complète.
- **Règle** : sous les règles complètes de capture, seule une levée de la capture (`CaptureOutsideSlice`) est
  refusée ; la prise ou la neutralisation d’un monde industriel ne l’est plus. Le refus couvrait aussi, par ce
  contrôle, la mise en guerre (« SET_WAR ») sur une mine industrielle, le tir sur les populations ou les industries
  d’un monde (NBL-D152) et l’arrivée d’une flotte en guerre sur un monde industriel d’autrui.
- **Pourquoi** : depuis P1 et P2 (NBL-D55, NBL-D103), la base relève le blocage IV.7 après chaque phase et relève
  une mine assiégée comme un monde ordinaire ; depuis P4 et P5 (NBL-D89, NBL-D106), la main-d’œuvre d’une mine suit
  D13. Le contrôle incrémental (sous l’hypothèse où la base lève déjà sans le lot, pas de refus) est inchangé.
- **Lien** : `GuardTests.test_taking_a_neutral_industrial_world`,
  `GuardTests.test_war_fleet_entering_an_enemy_industrial_world`.

## NBL-D196 — Lot G : main-d’œuvre minière resserrée aux mines robotisées (acceptée le 17 décembre 2026)

- **Périmètre** : `main_d_oeuvre_miniere_hors_tranche` de la garde du Robotron.
- **Règle** : le contrôle ne vaut plus que pour une mine propre robotisée, ou qu’un ordre de robots du lot touche
  (construction, transformation, émigration de robots vers elle). Une mine humaine propre, une mine neutre
  industrielle ou la mine d’un autre joueur recevant des émigrants humains ne sont plus refusées.
- **Pourquoi** : la base applique D13 à toute mine humaine (NBL-D89, NBL-D106). Une mine robotisée garde l’invariant
  de NBL-D76, que la base vérifie (`mine_robotisee_main_d_oeuvre_hors_tranche`) : la mesure trouve des levées réelles
  quand on contourne ce sous-cas ; il reste refusé.
- **Lien** : `MineWorkforceTests`, `GuardTests.test_own_mine_workforce`.

## NBL-D197 — Lot G : correction sur place, mesures et limites (acceptée le 17 décembre 2026)

- **Politique de version (NBL-D55, comme P6)** : seul le dépôt change, sur place. Aucun fichier de la résolution
  n’est touché ; aucun tour résolu, aucun format publié, aucun rejeu ne change. Un lot désormais accepté était
  refusé : il n’existe dans aucune partie jouée.
- **Outil de mesure** : `tests/gardes_mesure.py`. Pour chaque lot tiré en milieu de partie (générateurs de
  `robotron_mi_partie.py` et des fuzz du Missionnaire), le dépôt réel est rejoué jusqu’à ne garder que des refus de
  garde ; chaque code est alors contourné seul, et le sous-lot est résolu seul puis 3 tours sans ordre : « refus
  excessif » s’il passe, « levée » sinon (information cachée séparée).
- **Mesures** : sur `main` (`26f50a1`), graine 11 (60 parties par profil du Robotron, 240 galaxies par profil du Missionnaire),
  les sept codes supprimés refusaient 4 329 lots (comptés par code), dont 4 313 excessifs, sans aucune levée réelle une
  fois contournés (5 levées dues à un monde non observé, par d’autres ordres du lot ; 11 lots non isolables) ; sur la
  branche, aucun n’est plus rendu. Restent, resserrés, `budget_sous_blocage_hors_tranche` (43 lots avant, 30 après,
  dont 26 encore excessifs) et `main_d_oeuvre_miniere_hors_tranche` (153 avant, 139 après, 20 levées réelles quand on
  le contourne : mines robotisées). Lots acceptés : 13 380 sur `main`, 14 264 sur la
  branche, 0 levée réelle dans les deux cas. Simulation massive : 3 300 parties de mi-partie (`robotron_mi_partie.py`,
  graines 21 et 22, onze profils), 55 227 lots acceptés, 0 levée seule ; 2 760 galaxies de `gardes_mesure.py` (graine
  12), 28 551 lots acceptés, 0 levée réelle ; fuzz différentiel contre `main` (4 400 galaxies de `parite_fuzz.py`,
  dont 800 à Pirate) : traces identiques. Le fuzz court de NBL-D70 (`UnbiasedFuzzTests`, `FuzzTests` de R4) a trouvé
  deux levées pendant le lot, d’où le resserrement de NBL-D193.
- **Limites** : voir la section « G — gardes relâchées » de `docs/parite-depot-resolution.md`.

## NBL-D200 — Lot H : correction sur place, point de reprise et mesures des tours combinés (acceptée le 17 décembre 2026)

- **Politique de version (NBL-D55, comme P8 et NBL-D169)** : NBL-D198 et NBL-D199 s’appliquent sur place, sans
  nouveau profil. (1) Chaque règle ne joue que dans un tour qui levait `attaque_robots_flotte_videe_hors_tranche` ou
  `tir_monde_et_protections_hors_tranche` : ailleurs, calcul et ordre des évènements sont inchangés. (2) Format publié
  identique : `flotte_vide` est un motif d’issue existant ; les évènements d’un tour nouvellement résolu sont de types
  existants (`tir_protections`, `tir_populations`, `perte_vp_combat`, …). (3) Rejeu et restauration identiques : un
  tour résolu avant H n’a ni attaque `flotte_vide` ni tir sur un monde dont les protections sont visées. Le dépôt
  n’est pas touché ; aucun prédicat de profil nouveau, aucun paramètre nouveau (les doubles de `BlockadeWindow`,
  `plan_piracy` et `_apply_piracy` ne sont pas concernés).
- **Point de reprise** (`_checkpoint._valid_result_world_fire`) : les pertes de VP et de VI publiées au poids 14 par
  les flottes qui tirent sur les protections sont retirées des mondes du cadre d’avant « 14 » avant de refaire le plan
  des tirs sur un monde ; elles sortent du décompte des pertes du plan. Un tour où le tir sur le monde serait publié
  comme lu avant les protections est refusé. L’issue de chaque attaque de robots est recalculée
  (`_checkpoint._valid_result_robot_attacks`, profils `robotron_attack_supported`, sur le modèle de
  `_valid_result_combat_fallback`, NBL-D169) : depuis les VC et VT de la flotte au cadre d’avant « 14 », moins ses
  pertes `perte_vc_combat` / `perte_vt_combat` (et d’embuscade s’il y en a) du poids 14, robots lancés
  = 2 × max(0, x // 2 − VC perdus), comme `_resolve_robot_attacks`. Sans robot et flotte vidée : une seule issue, non
  appliquée, `flotte_vide`, au poids et au joueur de l’ordre, sans `attaque_robots` de la flotte ; sinon une seule
  issue appliquée sans motif et un seul `attaque_robots` du montant recalculé (0 dans la limite de NBL-D198). Un motif
  retiré, posé à tort ou remplacé, une issue supprimée ou un montant faux sont refusés
  (`point_de_reprise_incoherent`). Les contrôles de R5 et R8 (robots lancés bornés par les ordres, ensemble
  robotisé) restent en place. Même limite que NBL-D162 : le recalcul fait confiance aux cadres stockés et aux pertes
  publiées du poids 14.
- **Outil de mesure** : `tests/tours_combines_mesure.py` (scènes d’orbite disputée des profils `robotron-combat/1`,
  `robotron-attaque/1`, `robotron-cargaison/1`, `robotron-tirs/1`, `cargaison-populations/1` à `/3`, paires et
  triplets de lots acceptés de joueurs différents, chacun résolu seul sans levée ; parties de mi-partie des onze
  modes de la garde). Chaque tour où joue une règle de H passe par un cycle réel et le point de reprise.
- **Mesures** : voir `docs/parite-depot-resolution.md`, section « H — tours combinés ».
- **Lien** : `tests/test_tours_combines.py`, [H — tours combinés](parite-depot-resolution.md#h--tours-combinés).

## NBL-D202 — Lot I : point de reprise, durcissement de `flotte_vide` et mesures (acceptée le 17 décembre 2026)

- **Point de reprise** (`_checkpoint._valid_concurrent_robot_attacks`, appelé par `_valid_result_robot_attacks`) :
  les robots lancés de chaque ordre `ROBOT_ATTACK` sont déjà recalculés (NBL-D200) ; ils sont additionnés par monde
  et par joueur. Pour chaque monde où au moins deux joueurs lancent des robots (au moins un robot) :
  `robot_clash_disturbed` est recalculé sur les évènements publiés avant le premier `attaque_robots` du poids 14 et
  doit être faux (sinon le tour aurait levé) ; le monde est alors robotisé si et seulement s'il l'est dans
  l'instantané (`Snapshot.robots`), avec le propriétaire et la population du cadre qui précède « 14 ». Le point de
  reprise rejoue `_concurrent_robot_attacks` sur ce monde : ses évènements — pertes `robots_detruits` du conflit
  (`robot_attack_clash`), puis `capture_robots` du vainqueur ou `monde_vide_apres_attaque` (monde robotisé), ou
  l'assaut des survivants contre les populations (`populations_tuees`, `robots_detruits`, `capture_robots`,
  `monde_vide_apres_attaque` de `_robot_assault`, monde humain ou vide) — doivent figurer, dans l'ordre, en un seul
  bloc contigu d'évènements publiés ; le propriétaire et la population du monde au cadre « 14 » doivent être ceux du
  rejeu (vainqueur et survivants), et le monde doit figurer dans `robots` du résultat si et seulement s'il est
  robotisé après le rejeu. Une perte gonflée ou retirée, un vainqueur changé, une prise retirée ou réattribuée, des
  survivants modifiés, un monde retiré de `robots`, un `monde_vide_apres_attaque` ou des `populations_tuees` retirés
  sont refusés (`point_de_reprise_incoherent`). Non recalculé ici : les points du Robotron (contrôlés avec le score)
  et, pour l'attaque d'un seul joueur, la prise et les survivants (contrôles de R5 et R8 : robots bornés, ensemble
  robotisé ; lacune antérieure, hors de ce lot).
- **Durcissement (revue de contrôle du lot H)** : l’issue d’une attaque de robots porte `flotte_vide` si et
  seulement si la flotte est vide (ou absente) au cadre « 14 ». Une contrefaçon qui pose `flotte_vide`, retire
  `attaque_robots` et gonfle `perte_vc_combat` alors que le cadre « 14 » montre encore des VC est refusée. Aucun tour
  résolu légitime n’est touché : une flotte non vidée n’a jamais `flotte_vide`, une flotte vidée ne lance aucun
  robot (sinon le moteur lève `attaque_robots_flotte_videe_hors_tranche`).
- **Limites** : un monde visé par des attaques concurrentes et touché avant le conflit (robots changés aux poids
  précédents — robotisation, déchargement, émigration, capture — ou tir sur ses populations au poids 14) reste hors
  tranche (`attaques_robots_concurrentes_hors_tranche`, condition de NBL-D201) ; la condition est large : un
  évènement de robots sans effet sur la force (par exemple un ordre `construire_robots` du monde) suffit. Classes
  non traitées : `emigrations_robots_concurrentes_hors_tranche` et `emigration_robots_et_populations_hors_tranche`
  (NBL-D93, 3 à 7 cas : plusieurs chemins du poids 5, robots émigrés et déchargés, connaissance du dépôt), et
  `interaction_en_trajet_hors_tranche` (trajets croisés).
- **Mesures** (après la condition des mondes perturbés) : graine 7, 1 500 scènes,
  `attaques_robots_concurrentes_hors_tranche` 24 → 2 (les 2 restants, `tirs:7:32:E+J+M` et `tirs:7:32:J+M`, ont un
  tir sur les populations du monde visé), 22 tours nouvellement résolus, 7 522 identiques, 0 écart interdit
  (`--comparer` contre `main`) ; graine 11, 800 scènes (revue de contrôle) : 18 → 0, 4 094 identiques, 0 écart
  interdit ; reprises `--reprise-tous` : 1 961 (graine 7, 400 scènes) et 1 612 (graine 11, 300 scènes) exactes,
  aucun refus ; `parite_fuzz.py` (avec et sans `--pirates`) identique octet pour octet ; `parties 21 10`
  identique. Avant la condition, la mesure à 7 × 3 000 scènes donnait 43 → 0. Détail : `docs/parite-depot-resolution.md`, section « I — concurrences ».
- **Lien** : `tests/test_attaques_concurrentes.py` (`ConcurrentAttackCheckpointTests`,
  `ConcurrentAttackOutcomeForgeryTests`, `DisturbedWorldTests`, `EmptiedFleetFrameTests`),
  [I — concurrences](parite-depot-resolution.md#i--concurrences).

## NBL-D205 — Lot J : point de reprise du poids 5 et de l’attaque de robots seule, mesures (acceptée le 17 décembre 2026)

- **Point de reprise, poids 5** (`_checkpoint._valid_robot_emigration_clashes`, appelé par
  `_valid_robot_rights_and_kills`) : les robots arrivés (`emigration_robots`, `dechargement_robots`) sont
  additionnés par monde et par joueur. Pour chaque monde où arrivent les robots d’au moins deux joueurs, ou des robots
  et des populations (`emigration`, `dechargement_populations`) : le monde doit être neutre et sans robots au cadre
  qui précède « 5 » et dans l’instantané, sans convertis arrivés ni joueur qui envoie à la fois robots et populations
  (sinon le tour aurait levé) ; la capture par émigration publiée (`capture_emigration`) doit être celle du plus fort
  émigrant seul en tête (ou absente) ; `_resolve_robot_emigrations` est rejoué sur ce monde depuis le cadre d’avant
  « 5 » et les populations arrivées : ses évènements (pertes du conflit, puis l’arrivée des survivants) forment, dans
  l’ordre, un seul bloc contigu, et le propriétaire et la population du monde au cadre « 5 » sont ceux du rejeu ; les
  populations tuées attendues (et leur part déchargée, NBL-D142) sont celles du vainqueur. Ailleurs (un seul
  expéditeur sans populations), contrôle inchangé (un seul expéditeur par monde, tués recalculés).
- **Attaque de robots seule (lacune relevée par la revue du lot I)** : `_valid_concurrent_robot_attacks` rejoue aussi
  l’attaque d’un seul joueur (`_robot_assault`) sur un monde que `robot_clash_disturbed` ne déclare pas touché :
  bloc contigu des évènements, propriétaire et population au cadre « 14 », appartenance à `robots`. Une prise retirée
  ou réattribuée, des survivants modifiés, un monde retiré de `robots`, un `monde_vide_apres_attaque` ou des
  `populations_tuees` retirés sont refusés (`point_de_reprise_incoherent`). Sur un monde touché avant l’attaque
  (robots changés aux poids précédents, tir sur ses populations), la robotisation au moment de l’attaque n’est pas lue
  de l’instantané : l’attaque seule y reste contrôlée par R5 et R8 seulement (aucune reprise légitime refusée).
- **Contrefaçons refusées** (poids 5) : perte du conflit gonflée ou retirée, prise retirée ou réattribuée,
  survivants modifiés, propriétaire du monde changé, populations tuées retirées, capture par émigration réattribuée.
- **Mesures** : mesurées après les dernières modifications du code, processus séparés contre `main` (`3db230a`). Graine 8,
  7 × 4 000 scènes (20 012 tours combinés) : `emigrations_robots_concurrentes_hors_tranche` 4 → 0,
  `emigration_robots_et_populations_hors_tranche` 3 → 0 ; 7 tours nouvellement résolus, 20 005 identiques, 0 écart
  interdit (`--comparer`). Graine 13, 7 × 3 000 scènes (15 051 tours) : 6 → 0 et 1 → 0, 7 nouvellement résolus,
  15 044 identiques, 0 écart interdit (reste 1 `attaques_robots_concurrentes_hors_tranche`, inchangé). Reprises
  `--reprise-tous`, aucun `REPRISE_*` : 1 961 (graine 7, 400 scènes), 2 029 (graine 8, 400), 2 090 (graine 11, 400),
  2 972 (graine 8, 4 000 scènes `cargaison`, dont les 7 tours nouvellement résolus) ; graine 13, 3 000 scènes
  `cargaison` : 20 reprises exactes des tours où joue une règle de H, I ou J. `parite_fuzz.py 300 --traces`, avec et
  sans `--pirates` : fichiers identiques octet pour octet ; `parties 21 10` : compteurs identiques. Suite complète :
  1 743 tests verts.
- **Lien** : `tests/test_emigrations_concurrentes.py` (`CheckpointTests`, `SingleAttackForgeryTests`),
  `tests/tours_combines_mesure.py` (`CODES_J`), [J — émigrations concurrentes](parite-depot-resolution.md#j--émigrations-concurrentes).

## NBL-D207 — Lot K : point de reprise des trajets croisés, dépôt et mesures (acceptée le 18 décembre 2026)

- **Point de reprise** (`_checkpoint._valid_crossed_routes`, profils `robotron_combat_supported`) : pour chaque
  trajet du lot gelé dont un monde traversé est visé par le mouvement d’un autre joueur (arrivée d’un saut, monde d’un
  autre trajet, sortie publiée d’un trou noir), et pour chacun de ces mouvements (hors sauts vers un trou noir) :
  (1) si la flotte du trajet garde des vaisseaux, aucun monde traversé n’a de flotte d’un autre joueur au cadre qui
  précède « 14 » (sinon le tour aurait levé) ; (2) vaisseaux du cadre qui précède « 14 » moins les pertes
  `perte_vc_combat` / `perte_vt_combat` du poids 14 : à zéro, une seule issue non appliquée `flotte_vide`, aucun saut
  ni déplacement, flotte restée sur place ; sinon une seule issue appliquée sans motif, des sauts `saut_trajet`
  exactement égaux aux mondes du trajet, dans l’ordre (un seul `deplacement` vers la cible pour un saut), et la flotte
  sur le dernier monde au cadre « 14 ». Ailleurs rien n’est contrôlé de plus qu’avant K.
- **Contrefaçons refusées** (`point_de_reprise_incoherent`) : saut retiré, saut déplacé vers un autre monde, trajet
  arrêté au monde traversé, arrivée de l’autre joueur déplacée, déplacement de l’autre joueur retiré (flotte restée au
  départ), trajet arrivé ailleurs, flotte tierce ajoutée aux cadres sur le monde traversé (tour qui aurait levé).
  Non recalculé : les protections du monde traversé (cadres et pertes de protections du poids 14 publiés) ; la
  sous-classe des protections levant toujours, une contrefaçon qui les ajouterait n’est contrôlée que par les
  contrôles existants.
- **Dépôt** : inchangé. Le refus `TRANSIT_CODE` de `knowledge` (NBL-D156) et celui de `_combat_guard` (NBL-D70) ne
  portent que sur des flottes publiées présentes sur le monde traversé et des protections publiées, qui lèvent
  toujours : aucun n’est rendu excessif par K. Les lots seuls qui lèvent (`lot_seul_leve`) sont les mêmes que sur
  `main` (mesure ci-dessous), en mode `parties … --traces` (la partie avance comme avant K, référence et candidat
  jouent les mêmes tours ; sans `--traces`, les parties divergent après un tour nouvellement résolu et les compteurs
  ne se comparent pas).
- **Outil** : `tests/tours_combines_mesure.py` : `CODES_K`, `k_rule_played` ; `parties … --traces` (empreinte de
  chaque tour combiné mesuré, la partie avançant comme avant K pour que référence et candidat se comparent tour par
  tour) ; `parties … --reprise` (cycle réel ouvert sur les rapports publiés du tour précédent, puis point de reprise,
  pour chaque tour où joue K).
- **Mesures** : voir [K — trajets croisés](parite-depot-resolution.md#k--trajets-croisés).
- **Lien** : `tests/test_trajets_croises.py` (`CrossedRouteCheckpointTests`), `tests/test_tours_combines.py`
  (`test_compare`).

## NBL-D209 — Lot L : point de reprise des trajets croisés lançables, auteur des tirs, outil et mesures (acceptée le 18 décembre 2026)

- **Point de reprise** (`_checkpoint._valid_crossed_routes`, profils de `crossed_routes_supported`) : la règle de
  NBL-D207 s’applique aux nouveaux profils. Dans les profils à embuscade, s’y ajoutent : un départ (flotte d’un autre
  camp sur un monde traversé au cadre qui précède « 14 », non vidée par les tirs, avec un ordre de mouvement) compte
  comme mouvement croisé ; seuls les mouvements de flottes non vidées par les tirs comptent (comme `eligible`) ; un
  trajet vidé par une embuscade n’est examiné que jusqu’au monde de l’embuscade ; un trajet croisé n’a, sur ses mondes
  traversés, aucune flotte d’un autre camp qui reste (non vidée, sans ordre de mouvement), ni annulation `Z m` du lot
  gelé ; les sauts publiés du trajet et de ses mouvements croisés ne comportent ni `embuscade` ni perte d’embuscade.
- **Durcissement (revue de K)** : pour chaque flotte contrôlée, une perte `perte_vc_combat` / `perte_vt_combat` exige
  au moins un `tir_flotte` publié sur elle, et l’auteur de chaque `tir_flotte` sur elle avait, au lot gelé, un ordre de
  tir (`COMBAT_ACTIONS`) sur elle et aucun ordre de mouvement.
- **Contrefaçons refusées** (`point_de_reprise_incoherent`) : celles de NBL-D207 ; dans un profil à embuscade
  (`rapport-chargements-mp/1`) : saut retiré, embuscade ajoutée au trajet croisé, trajet arrêté au monde traversé,
  flotte d’un autre camp ajoutée sur le monde traversé ; auteur d’une perte de combat ayant un ordre de mouvement, ou
  sans ordre de tir ; perte publiée sans tir.
- **Dépôt** : inchangé. Le refus `TRANSIT_CODE` (NBL-D156) porte sur des protections publiées et, sans embuscade, sur
  des flottes publiées présentes sur le monde traversé : ces cas lèvent toujours avec L (protections ; flotte présente
  avant les déplacements). Aucun n’est rendu excessif ; rien n’est relâché.
- **Outil** : `tests/parite_fuzz.py` : `L_CODES`, `before_l`, `l_rule_played`, `l_cases` ; `--comparer … --seul-l`
  (seul un refus `interaction_en_trajet_hors_tranche` de la référence peut changer) ; `--reprise-l` (cycle réel puis
  point de reprise de chaque tour où joue L, ouverture adaptée aux noms gelés et à l’amorce des trésors).
- **Mesures** : voir [L — trajets des profils lançables](parite-depot-resolution.md#l--trajets-des-profils-lançables).

## NBL-D216 — Lot O : outil et mesures (acceptée le 18 décembre 2026)

- **Outil** : `tests/parite_fuzz.py` : `before_o` (rétablit la levée d’un mouvement croisant pris en embuscade),
  `O_CODES`, `o_rule_played` ; `--comparer … --seul-o` ; `--reprise-o` (cycle réel puis point de reprise de chaque tour
  où joue O).
- **Mesures** : voir [O — embuscades multiples](parite-depot-resolution.md#o--embuscades-multiples).

## NBL-D224 — Lot Q, bloc A : outils et mesures (acceptée le 19 décembre 2026)

- **Outils** (hors dépôt, `/tmp/q/tools/`) : `q2.py` (règle de NBL-D218 rejouée contre l’ancienne sur les galaxies
  d’`alliances/1` de `parite_fuzz`, puis reprise), `diff_r1.py` (différentiel de `robotron-destructions/1`),
  `sc_q.py` (classement et reprise des tours combinés de `tours_combines_mesure.py scenes` qui changent contre `main`).
- **Mesures** : voir [Lot Q — bloc A](parite-depot-resolution.md#lot-q--bloc-a).
- **Reporté** : aucun point du bloc A n’exige un nouveau format publié.

## NBL-D225 — Lot Q, bloc B (Q7) : embuscade de tout trajet recalculée à la reprise (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- **Trou** : `_checkpoint._valid_crossed_routes` ne contrôlait l’embuscade que sur un trajet croisé par le mouvement
  d’un autre joueur (« Ailleurs, rien n’est contrôlé ici »). Une contrefaçon qui retirait l’`embuscade` et ses pertes
  d’un trajet ordinaire, les cadres suivants rendant ses vaisseaux à la flotte, était acceptée (`neutralisation-mines/1`,
  graine 23 : F5 perd 11 VC ; `pilote-ordinaire/6`, graine 0 : F1 vidée et immobilisée, NBL-D167).
- **Décision** : nouveau contrôle `_checkpoint._valid_result_routes`, tous profils, tout tour où le lot gelé a un
  trajet. Il refait l’état de la résolution juste avant les déplacements du poids 14 (flottes du cadre qui précède
  « 14 » moins leurs pertes de combat publiées ; mondes du même cadre moins les VI et VP perdus au poids 14, neutres si
  un tir sur les populations les vide), puis appelle la fonction de la résolution : `plan_fleet_ambushes` dans les
  profils à embuscade (mêmes paramètres : ordres exclusifs restés au lot, `Z m`, repli P8, alliances, croisements),
  `transit_outside_slice` ailleurs. Le plan ne doit pas lever ; chaque trajet d’une flotte non vide publie exactement
  ses sauts, son `embuscade` et ses pertes, son issue (appliquée, ou `flotte_vide` si l’embuscade la vide) et finit,
  au cadre « 14 », sur le monde et avec les VC, VT et MP du plan ; aucun autre évènement d’embuscade n’est admis, et
  aucun hors des profils à embuscade. Le trajet d’une flotte vidée par les tirs ne publie aucun saut.
- **Contrefaçons refusées** (`point_de_reprise_incoherent`, `tests/test_lot_q_reprise.py`,
  `AmbushCheckpointTests`) : embuscade retirée d’un trajet qui continue ; embuscade retirée d’un trajet vidé.
- **Niveau de confiance** : les pertes de combat du poids 14 et les VI et VP perdus restent lus des évènements publiés
  (le combat n’est pas recalculé, NBL-D226).
- **Politique de version (NBL-D55)** : aucun changement de résolution, de format publié ni de dépôt ; un point de
  reprise légitime se reprend exactement (mesures de NBL-D233).

## NBL-D226 — Lot Q, bloc B (Q8) : montants des embuscades recalculés ; combat non recalculé (acceptée le 19 décembre 2026)

- **Trou** : les montants d’une embuscade (`perte_{vc,vt,mp}_embuscade`) n’étaient jamais recalculés (NBL-D213 :
  « comme pour toute embuscade ») ; une perte changée d’une unité, cadres accordés, était acceptée.
- **Décision** : les montants viennent du plan de NBL-D225 (`resolve_ambush_attack` de l’auteure et de la victime,
  ATT, DEF et CAR des fiches du résultat, cargaison de MP d’après les tirs) ; l’auteure est celle du plan.
- **Contrefaçons refusées** (`AmbushCheckpointTests.test_q8_amounts_are_recalculated`) : perte de VC −1 et +1.
- **Limite (combat)** : le combat du poids 14 (tirs de flotte, chaînes, tirs concentrés, fuites, cargaison) n’est pas
  recalculé. Il faudrait refaire les agressions des tirs sur les protections et sur les mondes, la cargaison au
  poids 14 (populations, convertis, robots) et les règles de repli P8, pour tous les profils : effort L, laissé à un
  lot dédié. Les montants du combat restent lus des évènements (contrôles existants : partage N / C / R, motifs `cible_vide`
  et `tireur_vide`, NBL-D162 à NBL-D167, NBL-D209).

## NBL-D227 — Lot Q, bloc B (Q9) : motif `populations_detruites` recalculé hors cargaison de robots (acceptée le 19 décembre 2026)

- **Trou** : le motif n’était recalculé qu’avec le registre `robot_cargo` (`robotron-cargaison/1`, `robotron-tirs/1`).
  Dans `robotron-attaque/1`, `robotron-emigration/1`, `robotron-bombe/1` et `cargaison-populations/1` à `/3`, un motif
  du Robotron changé de ±2 était accepté.
- **Décision** : `_checkpoint._valid_destroyed_populations`, mêmes règles que la résolution : au Robotron, publié à
  chaque tour, 2 points par population humaine tuée par ses robots (poids 5 et 14), sa bombe, ses tirs sur une
  cargaison ou sur un monde ; à l’Empereur et à l’Antiquaire, −1 par population détruite par sa bombe, ses tirs ou ses
  robots du poids 5 (NBL-D219), publié seulement s’il n’est pas nul ; aucun autre joueur. Dans les profils de
  l’émigration de robots, les populations tuées au poids 5 sont recalculées par `_valid_robot_rights_and_kills` (celui
  de R8, désormais aussi sans registre de cargaison) ; celles du poids 14, par le rejeu de l’attaque (NBL-D228).
- **Contrefaçons refusées** (`SingleRobotAttackTests.test_score_outside_robot_cargo_is_recalculated`) : motif −2, +2.

## NBL-D228 — Lot Q, bloc B (Q9) : attaque de robots d’un seul joueur, doublon et monde touché (acceptée le 19 décembre 2026)

- **Trous** : (b) le rejeu (`_valid_concurrent_robot_attacks`) exigeait un bloc contigu, pas l’absence de doublon :
  une copie d’un évènement du bloc placée juste avant lui était acceptée ; (c) sur un monde touché avant l’attaque
  (`robot_clash_disturbed` : robots changés au poids 5, tir sur ses populations au poids 14), l’attaque seule n’était
  contrôlée que par R5 et R8 : survivants, propriétaire ou capture contrefaits étaient acceptés.
- **Décision** : (b) pour tout monde rejoué, les évènements du conflit publiés au poids 14 sur ce monde
  (`renfort_robots`, `robots_detruits`, `populations_tuees`, `capture_robots`, `monde_vide_apres_attaque`) sont
  exactement le bloc rejoué ; de même au poids 5 pour les arrivées de robots rejouées du lot J (évènements qui suivent
  les captures par émigration). (c) l’attaque seule d’un monde touché est rejouée (`_robot_assault`) sur l’état du
  moment (`_world_at_attack`) : cadre qui précède « 14 », moins les populations ou robots tués par les tirs du poids
  14, neutre si un tir le vide ; robotisation de l’ouverture, des prises et vidages du poids 5 et des tirs. Les attaques
  concurrentes sur un monde touché lèvent toujours à la résolution (NBL-D201) et restent refusées.
- **Contrefaçons refusées** (`SingleRobotAttackTests`) : doublon de `populations_tuees`, `robots_detruits` ou
  `capture_robots` juste avant le bloc (avec ou sans motif accordé) ; sur un monde touché par un tir (`robotron-tirs/1`) :
  survivants, propriétaire, capture retirée, populations tuées réduites.

## NBL-D229 — Lot Q, bloc B (Q10) : place de `capture_emigration` au poids 5 (acceptée le 19 décembre 2026)

- **Trou** : au rejeu du lot J (`_valid_robot_emigration_clashes`), la liste des captures du monde était comparée, pas
  leur place : une `capture_emigration` déplacée après le conflit des robots, ou avant le déchargement qui la cause,
  était acceptée.
- **Décision** : `_checkpoint._valid_emigration_captures_ordered`, tous profils : comme la résolution, les
  `capture_emigration` du poids 5 sont publiées ensemble, dans l’ordre des mondes, après toutes les arrivées et avant
  les conflits des robots arrivés et l’arrivée des robots construits, qui suivent seuls.
- **Contrefaçons refusées** (`EmigrationCapturePositionTests`) : capture déplacée après le bloc rejoué ; avant le
  déchargement.

## NBL-D230 — Lot Q, bloc B (Q11) : registre final des convertis recalculé (acceptée le 19 décembre 2026)

- **Trou** : `result.converts` n’était pas recalculé (NBL-D184, NBL-D190) ; un registre contrefait (+5 convertis, un
  monde ajouté ou retiré) était accepté.
- **Décision** : `_checkpoint._valid_result_converts`, profils à convertis. Les convertis de chaque monde, Foi par
  Foi, partent de l’instantané et suivent les évènements publiés dans l’ordre de la résolution (surpopulation,
  émigration, déchargement et chargement de convertis, déconversion, tirs sur les populations) ; l’étape
  « Conversion » est rejouée par `_apply_conversion`, la fonction de la résolution, sur les mondes et flottes du cadre
  « 14 » et les tirages publiés (eux-mêmes contrôlés par le plan) : ses évènements doivent être ceux du rejeu. À la mise
  au point, un monde entièrement converti avant la croissance le reste. Le registre final doit être ce recalcul.
- **Limite** : une émigration vers un trou noir (`emigration_perdue`) ne publie pas les convertis partis ; pour ce
  monde, le registre est seulement encadré (au plus le recalcul, au moins le recalcul moins le nombre émigré), et
  l’étape « Conversion » n’est pas rejouée (ses évènements sont lus). La déconversion (tirages du poids 9) et la
  mortalité par surpopulation sont lues de leurs évènements, non rejouées.
- **Contrefaçons refusées** (`ConvertsRegisterTests`) : +5, −1, monde ajouté, monde retiré, conversion gonflée avec
  registre accordé.

## NBL-D231 — Lot Q, bloc B (Q13) : protections des mondes traversés recalculées (acceptée le 19 décembre 2026)

- **Trou** : les VI et VP d’un monde traversé étaient lus des cadres publiés, et aucun contrôle ne les reliait à la
  traversée hors trajet croisé : un résultat qui traverse un monde protégé d’un autre joueur (la résolution lève
  `interaction_en_trajet_hors_tranche`) était accepté, cadres accordés ou non à l’instantané.
- **Décision** : dans `_valid_result_routes` (NBL-D225), les VI et VP de chaque monde traversé au cadre qui précède
  « 14 » doivent être ceux que donnent l’instantané et le lot gelé (`_protections_before_fourteen`) : sondages du
  poids 2 (−1), constructions du poids 3 (+x), robots transformés en VI ou VP (+x/2), VI transformés en industries
  (− coût de la classe), transferts du poids 11 (lus sur les évènements, chacun rattaché à un ordre appliqué de même
  sujet, joueur et montant). Les tirs du poids 14 sur les protections sont ensuite déduits (évènements publiés) et
  `plan_fleet_ambushes` ou `transit_outside_slice` décide, comme la résolution.
- **Contrefaçons refusées** (`TraversedProtectionsTests`, `pilote-ordinaire/6`, graine 11, trajet d’A par W3, monde de
  P) : instantané avec 2 VI de P sur W3, cadres accordés (la résolution lève) ; même instantané, cadres sans les VI ;
  cadres avec 2 VI que l’instantané n’a pas.
- **Limite** : seuls les mondes traversés sont recalculés ; les pertes du poids 14 sur les protections restent lues
  des évènements (tirs sur les protections non recalculés, comme le combat).

## NBL-D232 — Lot Q, bloc B (Q12) : martyrs en cargaison, borne basse et tir isolé exact (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- **Trou** : les martyrs d’une flotte étaient seulement bornés par le haut (`martyred <= lost_c`) : retirer
  `martyrs_en_cargaison` et le motif `martyrs` était accepté.
- **Décision** : `_checkpoint._valid_cargo_martyrs`, comme `cargo_casualties` de la résolution (NBL-D134) : un tireur
  fait des martyrs sauf s’il est le propriétaire de la flotte ou la cible de son Jihad. Une perte de convertis d’un tir
  isolé porte la flotte tireuse, dont l’auteur est celui de `populations_detruites_en_cargaison` : sans perte d’un tir
  concentré sur la flotte, les martyrs de chaque auteur sont exactement ses convertis tués (aucun pour un tireur qui
  n’en fait pas). Avec un tir concentré, les martyrs d’un auteur sont au plus sa part publiée, au moins ceux de ses tirs
  isolés, et leur somme au moins les convertis perdus moins les parts des tireurs qui ne font pas de martyrs.
- **Limite** : le partage N / C d’un tir concentré entre les tireurs (au prorata des puissances, NBL-D60) n’est pas
  refait : borne basse et borne haute seulement.
- **Contrefaçons refusées** (`CargoMartyrsTests`) : martyrs et motif retirés ; martyr imputé au propriétaire.

## NBL-D233 — Lot Q, bloc B : outils et mesures (acceptée le 19 décembre 2026)

- **Outils** : `tests/parite_fuzz.py` : `--reprise-embuscades` (chaque tour avec ordres qui publie une embuscade) et
  `--reprise-tous` (chaque tour avec ordres qui se résout), cycle réel puis point de reprise, comme `--reprise-l` ;
  `tests/tours_combines_mesure.py parties … --reprise-tous` (chaque tour combiné résolu) ;
  `tests/robotron_mi_partie.py … --reprise` (toute la partie reprise après chaque tour publié) ;
  `tests/reprise_lot_q_mesure.py` (parties de la chaîne du Missionnaire : conversion, émigration, déconversion, Jihad) ;
  `fuzz_game(…, restore=True)` de `test_missionnaire_cargaison` et `fuzz_game(…, restore_all=True)` de
  `test_missionnaire_tirs`. Paramètres nouveaux tous optionnels ; aucun double de test touché.
- **Mesures** : voir [Lot Q — bloc B](parite-depot-resolution.md#lot-q--bloc-b).

## NBL-D240 — Lot Q, bloc C : point de reprise des points Q14 à Q19 (acceptée le 19 décembre 2026)

- **Poids 5** (`_checkpoint._valid_robot_emigration_clashes`, réécrit) : mondes rejoués = robots de plusieurs joueurs,
  robots et populations, humains arrivés sur un monde robotisé, sur tout monde. La capture par émigration n’est
  contrôlée que sur un monde neutre et sans robots ; le rejeu appelle `_humans_on_robots` puis
  `_resolve_robot_emigrations` (avec `neutral`, `meetings` et les robots construits, `_built_robots`) depuis le cadre
  qui précède « 5 » ; propriétaire et population au cadre « 5 », évènements filtrés exactement égaux aux blocs
  rejoués, chacun contigu et unique ; les populations tuées et leur part déchargée sont rendues au contrôle des points.
  `_derobotized_at_five` retire de la robotisation d’avant « 14 » les mondes vidés de leurs robots au poids 5. Un monde
  dont la robotisation change au poids 5 et que rien ne vise au poids 14 garde cette appartenance dans `robots`.
- **Poids 14** : `_world_at_attack` lit un monde bombé comme rasé ; `_valid_concurrent_robot_attacks` rejoue
  `_robot_attack_conflict` sur l’état du moment pour tout monde (sans condition), et exige le bloc du conflit après le
  dernier évènement de bombe ; `_valid_result_robot_attacks` admet `flotte_vide` avec robots lancés seulement si
  les vaisseaux restants sont les VC transformés (Q18) ; `_valid_result_robot_transforms` exige `robots_insuffisants_au_poids_6` sur un
  monde qui n’est plus robotisé ; `_valid_result_bombs` (nouveau) : sur un monde bombé par plusieurs joueurs, un seul
  `monde_bombe` (joueur de la première flotte, population d’avant « 14 » moins les tirs), et des évènements
  `*_par_bombe` exactement ceux de `bomb_shares`.
- **Contrefaçons refusées** (`point_de_reprise_incoherent`, `tests/test_lot_q_robots.py`) : Q14 : population sans
  les pertes du conflit, lecture séquentielle, perte retirée ou changée, monde vidé et retiré de `robots`, prise
  retirée ou réattribuée, propriétaire changé, populations tuées retirées ou réduites ; Q16 : tués et robots détruits
  changés, monde laissé dans `robots` après la victoire des humains, propriétaire changé ; Q17 : conflit lu sur les
  robots de l’ouverture, perte du propriétaire changée ; Q19 : conflit publié avant la bombe, monde laissé rasé et
  neutre, destructions toutes au premier largueur, partage inégal.
- **Niveau de confiance** : le combat du poids 14 reste lu (NBL-D226) ; les tirs sur les populations d’un monde visé
  sont lus de leurs évènements, comme en NBL-D228.

## NBL-D241 — Lot Q, bloc C : outils et mesures (acceptée le 19 décembre 2026)

- **Outils** (hors dépôt, `/tmp/q/ctools/`) : `run.sh` (mesures de résolution d’un côté), `fire_fuzz.py` (fuzz R9 de
  `test_robotron_tirs.run_fire_fuzz`), `fire_diff.py` (enregistre les tours du fuzz R9 sur la référence, les rejoue sur
  le candidat, et les reprend), `pa_trace.py` et `mi_trace.py` (première divergence d’une partie et levée de la
  référence qui la cause), `reprise.sh`. Aucun outil du dépôt modifié ; aucun double de test touché.
- **Mesures** : voir [Lot Q — bloc C](parite-depot-resolution.md#lot-q--bloc-c).

## NBL-D249 — Lot Q, bloc D : point de reprise commun, politique de version, outils et mesures (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- **Point de reprise** : `_valid_result_routes` (NBL-D225) appelle les fonctions de la résolution avec les mêmes
  paramètres (`extended`, `exclusive`, `plan_shield_ambushes`) et compare la trajectoire de `route_trail` ; il exige
  en outre qu’une flotte armée d’un monde traversé, au cadre qui précède « 14 », vienne de l’instantané ou d’un ordre
  du lot gelé qui la nomme (une flotte plantée dans les cadres pouvait sinon devenir une auteure muette d’une
  embuscade concertée, ou une flotte tolérée). `_valid_crossed_routes` délègue désormais à `_valid_result_routes` les
  flottes restées, les `Z m` et les embuscades des trajets croisés (contrôles de NBL-D211 à NBL-D214 retirés, car
  refaits par la fonction de la résolution) et garde les issues, les sauts des mouvements non pris en embuscade et
  l’auteur des tirs (NBL-D209).
- **Politique de version (NBL-D55)** : correction sur place. Chaque règle ne joue que là où le profil levait
  (`interaction_en_trajet_hors_tranche`, `embuscade_multiple_ou_neutre_hors_tranche`,
  `protections_absentes_hors_tranche`, `contenant_de_tresor_non_statique`) ; un tour résolu avant le bloc ne change
  pas (différentiel). NBL-D114 n’est pas utilisée. Paramètres nouveaux tous facultatifs (`extended`, `exclusive`,
  `idle`), transmis seulement dans leurs profils ; aucun double de `BlockadeWindow`, `plan_piracy` ou `_apply_piracy`
  n’est touché. Format publié : types d’évènements et motifs existants ; nouveautés de contenu documentées en
  NBL-D243 (plusieurs pertes d’embuscade par genre, auteure monde, plusieurs embuscades par trajet), NBL-D244
  (embuscades dans des profils sans embuscade de flotte) et NBL-D248 (`cible_vide` sur un tir de protections).
  Dépôt inchangé (NBL-D70 : aucun lot accepté ne lève de plus, la résolution ne fait que lever moins).
- **Outils** : `tests/parite_fuzz.py` : `before_d` (retiré aussi par `before_p8` et la chaîne du lot P), `D_CODES`,
  `d_rule_played`, `--seul-d`, `--reprise-d` ;
  `tests/tours_combines_mesure.py` : `CODES_D`, et `parties … --traces` fait avancer la partie sous `before_d` (seuls
  les tours mesurés suivent le bloc), pour que référence et candidat jouent les mêmes parties ; hors dépôt (`/tmp/q/tools/`) : `classer_d.py` (classement des
  levées de trajet par cause), `compter_levees.py` (levées par motif d’un outil), `find_d.py` (cas du bloc D dans les
  galaxies de `parite_fuzz`).
- **Mesures** : voir [Lot Q — bloc D](parite-depot-resolution.md#lot-q--bloc-d).

## NBL-D250 — Lot Q, bloc E : dépôt, politique de relâchement et mesures (acceptée le 19 décembre 2026)

- **Périmètre** : points Q27 à Q39 de l’inventaire (refus excessifs et fuites du dépôt) et le relâchement de NBL-D156
  rendu possible par le bloc D (NBL-D242 à NBL-D249), qui rejoint Q37. Seul le dépôt change (`knowledge.validate`,
  donc l’aperçu ; `GameTurns.submit` ; garde `_combat_guard.combat_guard`) ; aucun fichier de la résolution ni du
  point de reprise n’est touché.
- **Règle de relâchement (NBL-D70)** : un refus n’est relâché que pour un sous-cas isolé où la résolution ne lève
  jamais seule, au tour du lot comme aux trois tours suivants sans ordre ; l’information cachée (ordres d’autrui,
  mondes non observés, posture et alliances des flottes d’autrui) reste l’exception connue. Chaque relâchement est
  mesuré par `tests/gardes_mesure.py` : lots nouvellement acceptés (lignes « (nouveau) code », dépôt d’avant rétabli
  par `parite_fuzz.before_e`) et leurs levées, qui restent à 0 hors information cachée. Pour une fuite (Q33, Q34,
  Q36, Q39), le dépôt refuse ce que la résolution lèverait.
- **Décisions** : Q37 et NBL-D156 relâchés en partie, deux fuites de NBL-D156 fermées (NBL-D251) ; fuites Q33 et Q34 fermées hors garde (NBL-D252,
  NBL-D253) ; Q29 relâché (NBL-D254) ; Q35 : écart accepté (NBL-D255) ; Q38 (NBL-D256) ; Q36 (NBL-D257) ; Q30
  (NBL-D258) ; Q28 (NBL-D259) ; Q27 relâché pour les conflits de chargement de la garde seulement (NBL-D260) ; Q31
  (NBL-D261) ; Q39 : fuite déjà fermée depuis P8, constat et test (NBL-D253).
- **Q32 (main-d’œuvre d’une mine robotisée) : laissé en l’état.** La garde (NBL-D196) protège l’invariant de
  l’instantané NBL-D76 (`mine_robotisee_main_d_oeuvre_hors_tranche`). Contournée, elle lève réellement (mesure
  `tout 11 60` : 96 refus, 76 excessifs, 18 levées réelles ; candidat : 105, 84, 18) ; les levées et les refus
  excessifs passent par les mêmes formes de lot (industries ou robots construits, transformés ou émigrés sur la
  mine), et l’invariant porte sur la capacité minière des tours suivants (jusqu’à 10) : aucun sous-cas sûr n’a été
  isolé par la mesure dans le bloc. Un refus excessif vaut mieux qu’une levée ; à reprendre avec une mesure dédiée.
- **Politique de version (NBL-D55)** : correction sur place du dépôt, comme P6 et le lot G. Un lot désormais accepté
  était refusé : il n’existe dans aucune partie jouée ; un lot désormais refusé
  levait à la résolution (Q33, Q34, monde propre protégé, émigration bloquable). La résolution des tours acceptés est
  identique (différentiel). Format publié inchangé :
  codes de refus existants (`interaction_en_trajet_hors_tranche`, `up_au_dela_du_plafond`,
  `niveau_ali_hors_tranche`, `dep_insuffisant`) ; `PlayerTurn` gagne deux champs facultatifs internes
  (`fiche_role`, `fiche_car`, NBL-D257). Paramètres nouveaux tous facultatifs (`preview(own_role=, own_car=)`,
  `render_draft(fiche_role=, fiche_car=)`) ; les doubles de `BlockadeWindow`, `plan_piracy` et `_apply_piracy` ne
  sont pas touchés.
- **Outils** : `tests/parite_fuzz.py` : `before_e` (dépôt d’avant le bloc, par fonctions auxiliaires remplacées) ;
  `tests/gardes_mesure.py` : familles `parite` et `parite-pirates` (galaxies de `parite_fuzz`, dépôt par le vrai
  `GameTurns.submit`, codes de P6 contournables), `dxr` (galaxies de `test_robotron_cargaison.robot_state`, « D x R »
  chez autrui), option `--avant-e`, lignes « (nouveau) code ». Hors dépôt : `/tmp/q/e_tools/fuzz_diff.py` (galaxies
  de `parite_fuzz` jouées avec et sans `before_e`, taux de refus par ordre).
- **Mesures** : voir [Lot Q — bloc E](parite-depot-resolution.md#lot-q--bloc-e).

## NBL-D251 — Lot Q, bloc E (Q37, NBL-D156) : trajet par un monde protégé ou occupé, relâché là où la résolution résout (acceptée le 19 décembre 2026)

- **Question** : depuis le bloc D, les VI et VP d’un autre joueur non neutre embusquent la flotte qui traverse leur
  monde (NBL-D244), une flotte vidée s’arrête (NBL-D167), et une flotte vide, en paix, partante ou à ordre exclusif
  ne fait plus lever dans les profils sans embuscade de flotte (NBL-D246). Le dépôt refusait encore ces trajets
  (NBL-D156), et la traversée concertée (Q37 : « Z m » ou protections retirées au même tour).
- **Relâché (protections)**, `knowledge.shield_transit_tolerated`, au dépôt (`_author_parity`) et dans la garde :
  profil de `crossed_routes_supported` et de `combat_fallback_supported` ; monde observé au tour, à un autre joueur
  (jamais neutre), que l’ouverture ne peut pas vider (`lowest_population` positive : il reste à son propriétaire au
  poids 14 sans ordre d’autrui) ; trajet qui ne revisite ni son départ ni son arrivée ; flotte sans population, robot,
  converti ni bombe publiés et sans autre ordre propre que le trajet et sa posture (seuls des apports de vaisseaux
  peuvent la viser) ; aucun autre ordre du lot sur ce monde (sujet, cible, arrivée, flotte propre en orbite). Q37 est
  couvert dans ce sous-cas : « Z m » (NBL-D245), retrait des protections ou embuscade, la résolution résout.
- **Relâché (flotte publiée vide)** : dans les profils de `crossed_routes_supported` sans embuscade de flotte, une
  flotte d’un autre camp publiée sans vaisseau, qu’aucun ordre du lot ne vise, ne fait plus refuser
  (`knowledge.transit_fleet_armed`) ; un ordre d’autrui qui la renforce est une information cachée.
- **Reste refusé** : monde neutre protégé (lève toujours) ; monde que l’ouverture peut vider ; profils hors des
  trajets croisés (chaîne du Missionnaire, Explorateurs, maillons non lançables) ; trajet qui revisite une extrémité
  (`embuscade_revisite_extremite_hors_tranche` : le premier candidat, sans cette condition, a fait lever un lot sur
  93) ; flotte qui transporte des populations ou une bombe (`cargaison_populations_et_perte_de_vaisseaux_hors_tranche`,
  `bombe_flotte_videe_hors_tranche` si l’embuscade la vide) ; autre ordre sur le monde ou sur la flotte ; flotte
  d’un autre camp publiée armée, en paix ou alliée comprise : posture et alliances d’autrui ne sont pas publiées, le
  dépôt ne peut pas distinguer une flotte en paix (tolérée) d’une flotte en guerre immobile (lève, NBL-D246).
- **Fuite fermée** : un monde propre protégé que l’ouverture peut vider redevient neutre ; ses protections font alors
  lever la traversée. Le dépôt hors garde ne le refusait pas (la garde le faisait déjà) ; il le refuse désormais
  (`knowledge.own_shield_may_turn_neutral`, même code).
- **Fuite fermée (exception de NBL-D156)** : un monde neutre protégé où l’auteur émigre n’était pas compté, l’auteur
  devant le prendre au poids 5. Dans un profil à posture de guerre, une flotte d’un autre camp publiée avec des
  vaisseaux sur le monde de départ peut le bloquer au poids 1 (posture non publiée) : l’émigration est refusée d’un
  motif, le monde reste neutre et le trajet lève. Trouvé par le différentiel du fuzz (galaxie 221 de
  `parite_fuzz.py --base=99`, `mines-conventions/1`), où seule une flotte vide relâchée masquait la fuite. L’exception
  exige désormais une émigration que le blocage ne peut pas refuser (`knowledge.emigration_may_be_blocked`) ; le
  déchargement de populations, sans budget, garde l’exception.
- **Lien** : `ShieldTransitTests`, `EmptyForeignFleetTests` (`tests/test_lot_q_depot.py`).

## NBL-D255 — Lot Q, bloc E (Q35) : crédit de recherche non publié, écart accepté (acceptée le 19 décembre 2026)

- **Question** : un refus `up_au_dela_du_plafond` ou `dep_insuffisant`, suivi d’une acceptation, encadre pour le
  joueur son propre crédit de recherche, que le rapport ne publie pas.
- **Options** : accepter l’écart ; ou publier le crédit.
- **Décision** : accepter l’écart. Le crédit est une donnée propre du joueur, qu’il peut recalculer de ses propres
  ordres ; aucun autre joueur n’apprend rien. R02 § IV.3 p. 15 publie d’ailleurs le crédit (« DEPlacement : 4
  (+4/10) ») : sa publication est la cible, mais c’est un nouveau format publié, reporté avec R4 (profil 7 classes).
  Les refus fondés sur la fiche ajoutés par NBL-D252 et NBL-D253 étendent l’écart aux autres technologies, au même
  titre.

## NBL-D256 — Lot Q, bloc E (Q38) : MEVA du poids 12 déduite avant un trajet (acceptée le 19 décembre 2026)

- **Question** : le contrôle de trajet de NBL-D156 ne déduisait pas les VC qu’une MEVA du poids 12 retire à la flotte
  avant son déplacement du poids 14 (`explorateur-meva/1`) : refus excessif d’un ordre sans effet (la flotte vidée
  reste en orbite).
- **Décision** : là où les VC de la flotte au poids 12 sont exacts (profils sans posture de guerre,
  `certain_builds`), les MEVA de la flotte (`knowledge.meva_before_route`) sont déduites quand leur total tient dans
  ces VC au plus bas (R02 § VI.6.2 p. 33-34 : « On peut réaliser toutes les MEVA possibles en un seul tour » ; la
  résolution n’exécute une MEVA que si les VC suffisent). Sinon, rien n’est déduit, comme avant.
- **Lien** : `MevaRouteTests`.

## NBL-D259 — Lot Q, bloc E (Q28) : monde pris à coup sûr par un « D x R » (acceptée le 19 décembre 2026)

- **Question** : NBL-D144 refusait les transferts de VC vers les VP ou les VI d’un monde disputé par un « D x R »,
  même quand la prise est certaine (« un resserrement reste possible plus tard »).
- **Décision** : `knowledge.robot_landing_certain` : la prise est certaine quand R dépasse les robots publiés (monde
  robotisé) ou 4 R la population publiée (monde humain), R au plus bas : quantité explicite bornée par les robots
  portés, flotte sans autre ordre que le « D x R » et les transferts admis, aucun autre ordre du lot qui vise ce monde
  (émigration, déchargement, autre flotte). Le monde est alors à l’auteur au poids 11 : « F_f T x VC VP » et
  « F_f T x VC VI » (`ROBOT_LANDING_SAFE_IF_TAKEN`) ne sont plus refusés. Le tir sur ses protections reste refusé
  (son propre monde : `protections_non_admissibles_au_poids_14`).
- **Lien** : `test_robotron_cargaison` adapté ; mesure `dxr`.
- **Corrigée par NBL-D265** (revue du lot Q) : l’hypothèse « les ordres cachés du propriétaire ne peuvent que
  réduire » est fausse depuis le bloc C (NBL-D234) : une arrivée d’un autre joueur au poids 5 (émigration de robots
  ou de populations, déchargement), ou des robots construits au poids 3 par le propriétaire (NBL-D266), rejoint le
  conflit. La prise n’est plus tenue pour certaine que si aucune arrivée de ce type n’est possible d’après le rapport
  publié ; le relâchement ne vaut plus que pour de rares lots (`dxr 4242 3000` : 242 → 1 lot nouvellement accepté
  par rapport au dépôt d’avant le bloc E).

## NBL-D260 — Lot Q, bloc E (Q27) : bornes de P6 ; conflits de chargement de MP de la garde (acceptée le 19 décembre 2026)

- **Mesure des bornes de P6 hors garde** (`parite 11 400`, dépôt réel, contournement) : `quantite_chargement_mp_hors_tranche`
  (NBL-D157) 184 refus, 0 excessif ; `surpopulation_a_l_arrivee` (NBL-D158) 62 refus, 0 excessif. Aucun sous-cas
  excessif : rien n’est relâché dans `knowledge.validate`.
- **Garde** : `quantite_chargement_mp_hors_tranche` 1 472 refus, 89 excessifs, 1 297 levées réelles : laissé.
  `conflit_chargement_mp_hors_tranche` (plusieurs chargements sur un même monde, sans partage) : relâché dans le
  sous-cas `_combat_guard.loads_share_stock` : quantités toutes explicites et positives, chacune dans la place au
  plus bas de sa flotte, et total dans le stock au plus bas (MP publiées moins toutes les dépenses du lot sur ce
  monde). `plan_mp` ne lève que si le total dépasse le stock. Un chargement sans quantité reste refusé.
- **Reste** : les autres bornes de P6 (VC et VT reçus au poids 11 ignorés, CAR investie non comptée, émigrants que P7
  peut retenir) ; leurs refus excessifs sont rares au regard des levées réelles.
- **Lien** : `SharedMpLoadTests`.

## NBL-D261 — Lot Q, bloc E (Q31) : budget sous blocage, dépendance resserrée (acceptée le 19 décembre 2026)

- **Question** : NBL-D193 tenait pour dépendant d’une dépense refusée au poids 1 tout ordre d’une flotte de l’orbite.
- **Décision** : `_combat_guard._budget_dependents` ne retient plus que les ordres dont le sujet ou la cible est le
  monde (conversion des VI, transferts et sondages de ses VI et VP, robots, arrivées), les ordres sur une flotte
  qu’une dépense renforce ou qui y reçoit des vaisseaux, et, comme avant, toute émigration ou recherche parmi les
  dépenses. Les ordres des autres flottes de l’orbite (posture, tir, déplacement, chargement) ne lisent ni les VI, VP,
  robots ou industries construits, ni les vaisseaux d’une flotte renforcée ; une dépense refusée ne laisse que plus de
  MP au monde. `_combat_guard.budget_dependents_narrowed` (rendu faux par `before_e`) garde l’ancien critère pour la
  mesure.
- **Lien** : `BlockadeBudgetDependentsTests`.

## NBL-D265 — Lot Q, correction de la revue (Q28) : prise « certaine » d’un « D x R » et arrivées d’autrui (acceptée le 19 décembre 2026)

- **Défaut (revue du lot Q, majeur)** : NBL-D259 tenait la prise d’un monde par un « D x R » pour certaine dès que
  R dépassait les robots publiés (monde robotisé) ou 4 R la population publiée (monde humain), en supposant que
  « les ordres cachés du propriétaire ne peuvent que réduire ». Depuis le bloc C (NBL-D234), une arrivée de poids 5
  d’un autre joueur rejoint le conflit. Reproductions : monde robotisé de P, « D x R » et « F_f T 1 VC VP » de M,
  émigration de robots de P depuis E0 vers P0 ; monde humain de E, E y émigre 4 populations depuis un voisin. Chaque
  lot est accepté seul ; ensemble, ils lèvent `protection_de_monde_neutre_hors_tranche`.
- **Décision** : `knowledge.robot_landing_certain` (paramètre facultatif `foreign_fleets`, transmis par
  `validate`, l’aperçu et `robot_landing_diagnostics`) ne tient la prise pour certaine que si, en plus des
  conditions de NBL-D259 :
  - aucune flotte d’un autre joueur n’est publiée en orbite du monde (déchargement de populations ou de robots au
    poids 5 ; les déplacements sont au poids 14 et les cessions après le poids 13) ;
  - chaque voisin du monde (toutes les émigrations, « E x N », « E x C », « E x P », « E x R », vont d’un monde à un
    monde relié, liens symétriques) est vu au tour, neutre ou à l’auteur : un voisin d’autrui ou non vu au tour peut
    émigrer ;
  - sur un monde robotisé, R dépasse les robots publiés plus le budget publié du monde, `min(industries, population,
    MP)`, borne des robots que son propriétaire peut construire au poids 3 et qui défendent le monde (NBL-D266).
  Sans `foreign_fleets`, aucune prise n’est certaine. Sinon, le refus de NBL-D144 s’applique comme avant. Le code de
  refus ne change pas.
- **Classe** : fuite fermée (information cachée d’autrui, NBL-D70) ; le dépôt seul change (NBL-D55), seulement plus
  strict.
- **Mesure** (`tests/gardes_mesure.py`, HEAD `5d4b8d2` puis candidat ; la ligne « (nouveau) » compte les lots
  acceptés que le dépôt d’avant le bloc E refusait) :
  - `dxr 4242 3000` : refus `ordre_sur_monde_dispute…` 527 → 774 lots ; nouvellement acceptés par rapport à
    avant le bloc E 242 → 1, 0 levée ; levées des lots acceptés 1 → 1 (inchangée, antérieure) ;
  - `dxr 11 3000` : 508 → 802 ; 268 → 2, 0 levée ; levées des lots acceptés 3 → 3 ;
  - `tout 11 60` : sortie identique (le code n’y joue presque pas : 1 refus avant et après).
  Aucun lot nouvellement accepté par rapport à `5d4b8d2` (le changement ne fait que refuser).
- **Limite** : les voisins non vus au tour sont nombreux ; le relâchement de Q28 devient rare. Un voisin vu neutre
  ne peut pas émigrer au poids 5 (aucune capture avant ce poids). Une flotte d’autrui vide publiée compte aussi.
- **Lien** : `tests/test_lot_q_depot.py`, `RobotLandingArrivalsTests` ; `test_robotron_cargaison` adapté.

## NBL-D267 — Lot Q, correction de la revue : ordre global des étapes au point de reprise (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- **Défaut (revue du lot Q, mineur)** : `_valid_emigration_captures_ordered` et `_valid_result_routes` ne
  contrôlaient l’ordre qu’à l’intérieur de listes filtrées ; une `capture_emigration` déplacée après un évènement du
  poids 14 ou de la mise au point (`pilote-ordinaire/6`, base 31337, graine 6, tour 4), ou des robots du poids 5
  déplacés après le poids 14, étaient acceptés.
- **Invariant vérifié** : la résolution publie ses évènements au fil des étapes : initialisation, poids 1 à 15,
  conversion, capture, poids 16, piratage, poids 17, mise au point (`_PHASE_RANK`). Sonde sur chaque résultat de
  `resolve_turn` des mesures de reprise (parite_fuzz ×4, tours combinés scènes et parties, onze modes de
  `robotron_mi_partie`) : 0 recul sur 371 362 résultats ; mise au point et évènements narratifs suivent
  aussi l’ordre.
- **Décision** : `_checkpoint._valid_event_phases_ordered` : la phase de chaque évènement publié est connue et de rang
  au moins égal à celle du précédent. Contrôle global, en plus des contrôles d’ordre dans une étape.
- **Mesure** (0 faux refus) : `parite_fuzz.py 300 --reprise-tous`, bases 4242 / 31337 : 6 900 / 6 924 ; `--pirates`
  2 333 / 2 315 ; `tours_combines_mesure.py scenes 4242 1500 --reprise-tous` : 7 471 ; `parties 21 60 --reprise-tous` :
  13 237 ; `robotron_mi_partie.py 11 40 -1 5 <mode> --reprise`, onze modes : 493, 501, 503, 477, 516, 493, 497, 503,
  509, 482, 505 ; aucun `REPRISE_*`.
- **Limite** : un déplacement à l’intérieur d’une même étape n’est contrôlé que là où un contrôle d’étape existe
  (captures par émigration, blocs rejoués du poids 5 et du poids 14, trajets).
- **Lien** : `tests/test_lot_q_reprise.py`, `EventPhaseOrderTests`.

## NBL-D277 — Lot S1-a, bloc 2 : profil et admission (acceptée le 19 décembre 2026)

- **Décision** : `complet/1` (NBL-D268). `_check_snapshot` admet les sept classes sans code nouveau : chaque classe y
  est admise par le prédicat de sa chaîne, tous vrais. `local_pilot.provision_pilot` est découpé, sans changement de
  comportement, en `pilot_snapshot` (instantané du premier tour, registres amorcés prédicat par prédicat) et
  `pilot_reports` (rubrique des noms, indicateur E) ; dans `complet/1` seulement, sans inventaire fourni, celui des
  trésors part vide (`()`, aucun trésor placé), au lieu d’un instantané invalide. Le registre d’exploration est un
  `MevaMinesLedger`. `terminal_turn_supported` est vrai (NBL-D276).
- **Lien** : `test_partie_complete.AdmissionTests`.

## NBL-D279 — Lot S1-a, bloc 3 : point de reprise des registres réunis (acceptée le 19 décembre 2026)

- **Constat (générateur, `--reprise`)** : 98 % des reprises refusées (`point_de_reprise_incoherent`) par deux contrôles
  écrits pour une seule chaîne : `_valid_result_mp_loads` attendait un seul cadre « 12 » (le poids 12 publie deux
  cadres quand trésors et MEVA coexistent) et des mondes inchangés au poids 13 hors MP (les chargements de
  populations, de convertis et de robots y changent aussi la population) ; `_replayed_conversion` rejouait la
  conversion sur les flottes du cadre « 14 », avant la construction des bombes du poids 15.
- **Décision** (dans `complet/1` seulement) : le chargement de MP part du dernier cadre « 12 » et compare les mondes
  hors population (recalculée par les contrôles des cargaisons) ; la conversion rejouée retire 25 VC à chaque flotte
  qui construit une bombe au poids 15 (évènement `construction_bombe`).
- **Mesure** (fin de S1-a, NBL-D281) : 3 690 reprises identiques sur 3 695 ; restent 5 faux refus (0,14 %), tous dus
  au barème : `_valid_result_world_fire` (via `_valid_missionary_world_fire`) et `_valid_result_robot_cargo`
  recalculent chacun le motif `populations_detruites` depuis les seules sources de leur chaîne (tirs, ou bombes et
  cargaisons), alors que le moteur les cumule (Empereur qui tire et bombarde dans le même tour ; Missionnaire qui tire
  sur les populations). Le contrôle unique suivra le barème unique (bloc 6, S1-b) ; le bloc 8 (S1-c) le reprend.

## NBL-D281 — Lot S1-a, blocs 3, 4 et 10 : audit, classement des levées et générateur (acceptée le 19 décembre 2026)

- **Audit** : appels aux prédicats de classe et négations relus ; liste de ce qui est rendu cumulatif et de ce qui
  reste dans `docs/partie-complete.md` § 5.8.
- **Classement** : les 139 codes `UnsupportedScenario` du moteur (136 de `main`, dont ceux des exceptions
  `*OutsideSlice` relevées, et les 3 de NBL-D280) sont rangés dans `complet/1` en structurel, interaction S2,
  interaction S3 ou information cachée (§ 5.8) ; `test_partie_complete.CodeTableTests` vérifie que chaque code levé par
  le moteur y figure.
- **Générateur** : `tests/partie_complete_mesure.py` (§ 5.7), petit format ; mesures et comptes par code au § 5.8.
- **Contrôles** : `tests/partie_complete_matrice.py` (matrice identique à `main`) et différentiels octet pour octet
  (§ 5.8).

## NBL-D284 — Lot S1-b : contrôle unique des destructions au point de reprise (acceptée le 19 décembre 2026)

- **Constat (S1-a, NBL-D279)** : 5 faux refus de reprise sur 3 695, dus à des recalculs partiels du motif
  `populations_detruites` (`_valid_result_robot_cargo`, `_valid_missionary_world_fire`) qui ignoraient l'autre source
  du même tour (tir sur des populations et bombe, par exemple).
- **Décision** (dans `complet/1` seulement) : `_checkpoint._valid_complete_destructions` remplace les contrôles de
  motifs de `_valid_result_world_fire` (`industries_detruites`), `_valid_missionary_world_fire`,
  `_valid_result_robot_cargo` (`populations_detruites` et refus des robots déchargés d'une autre classe) et
  `_valid_destroyed_populations`, qui restent inchangés ailleurs. Il recoupe les traces du barème, moyen par moyen, avec
  les évènements publiés (auteur et victime lus sur l'état qui précède le poids 14) : exactement pour les tirs sur
  protections et sur un monde, les robots, les bombes, les cargaisons et les embuscades ; pour les tirs de flotte,
  exactement pour un tir isolé et par victime et par monde pour un tir concentré, chaque part portée par un tireur
  publié de cette victime. Il recalcule la décision de Jihad de chaque trace, puis tous les motifs du barème, comparés
  à ceux de chaque joueur. Hors de `complet/1`, une trace du barème est refusée.
- **Mesure** : 0 faux refus (§ 5.8 de `docs/partie-complete.md`).
- **Lien** : `SceneTests.test_checkpoint_refuses_counterfeits`, `SceneTests.test_fire_and_bomb_in_one_turn`.

## NBL-D285 — Lot S1-b : oracle de points du générateur (acceptée le 19 décembre 2026)

- **Décision** : `tests/partie_complete_mesure.py` recalcule, après chaque tour résolu, les motifs du barème de chaque
  joueur (`oracle_points`) depuis les seuls évènements publiés, l'état qui précède le poids 14 et le registre du
  Jihad, sans le module du moteur ni ses traces (parts d'un tir concentré refaites au prorata de la puissance exacte
  des tireurs publiés), et compte les écarts par classe (`ORACLE_POINTS`, `--- ORACLE_ECART`). Les traces `bareme:`
  comptent parmi les motifs internes dont la fuite est cherchée dans les rapports publiés.

## NBL-D287 — Lot S1-c, bloc 7 : MEVA d'une flotte chargée refusée au dépôt (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D376.**

- **Constat (générateur, fin de S1-b)** : 869 des 939 levées SEUL du générateur viennent d'une MEVA de l'Explorateur
  sur une flotte chargée : au poids 12, la flotte perd les VC sacrifiés et sa cargaison ne tient plus. Avec des MP, la
  résolution lève `cargaison_et_meva_hors_tranche` ; avec des non-convertis, des convertis ou des robots, la garde
  interne `_follow_population_cargo` lève `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` au cadre
  suivant. Le contrôle du dépôt ne comptait que les MP d'une seule MEVA (`vc_meva_au_dela_des_vc_connus`, simple
  condition), et pas la place.
- **Choix entre les deux voies** : (a) résoudre dans `complet/1` (excédent perdu, MP d'abord, comme NBL-D115 et la
  recommandation de PC25) ; (b) refuser au dépôt. R02 § VI.6.2 pp. 33–35 ne dit rien d'une flotte chargée qui
  sacrifie des VC ; NBL-D115 ne règle que la défense au combat (§ VII.1.2 p. 37). La voie (a) est donc un arbitrage
  de règle (PC25, lot S3), et une perte de populations y demanderait aussi le partage d'une cargaison mixte (PC13,
  lot S2) et un contrôle de reprise. **Décision : refus au dépôt** (voie b), comme le refus des sondages et des
  cessions d'une flotte chargée (NBL-D117), jusqu'à l'arbitrage de PC25 en S3.
- **Règle** (`_complete_guard.meva_cargo_diagnostics`, `complet/1` seulement) : place au plus bas au poids 12 = VC et
  VT publiés, moins les sondages, les VC et VT cédés ou transformés au poids 11 et tous les VC des MEVA de la flotte,
  VT à la CAR de la fiche (avant recherche) ; apports du lot ignorés. Cargaison au plus haut = MP et populations
  publiées (déchargements des poids 5, 8 et 9 ignorés, ils peuvent être refusés ; aucun chargement avant le poids 13).
  Si la cargaison dépasse la place, toutes les MEVA de la flotte sont refusées, code
  `cargaison_et_meva_hors_tranche` (le refus du dépôt annonce celui de la résolution). Sans la CAR (aperçu sans
  fiche) : refus si la cargaison ne tient pas même à CAR égale à la cargaison, sinon condition
  `place_apres_meva_a_verifier` si elle ne tient pas à CAR 1.
- **Lien** : `test_partie_complete_garde.MevaCargoTests`, `DepositTests.test_meva_of_loaded_fleet_refused_and_raises_without_guard`.

## NBL-D288 — Lot S1-c, bloc 7 : humains déchargés sur un monde robotisé (acceptée le 19 décembre 2026)

- **Constat** : « D x N », « D x C » et « D x P » d'une flotte en orbite d'un monde robotisé levaient au poids 5
  (`dechargement_sur_monde_robotise_hors_tranche`, I29, lot S2, PC22) ; l'aperçu de `complet/1` passe par la règle
  des convertis (`_convert_cargo_code`), qui ne le refusait pas.
- **Décision** : refus au dépôt, même code, si le monde d'orbite publié au tour est robotisé. Refus exact : aucune
  règle ne robotise ni ne libère un monde avant les déchargements humains du poids 5.

## NBL-D289 — Lot S1-c, bloc 7 : flotte en guerre du Missionnaire sur un monde robotisé (acceptée le 19 décembre 2026 ; **remplacée par NBL-D335** le 23 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D335.**

- **Constat** : chaque VC en guerre d'un Missionnaire convertit 0,25 population (§ VI.4.2 p. 30) ; sur un monde
  robotisé, la résolution lève à la mise au point `convertis_sur_monde_robotise_hors_tranche` (robots et Foi, PC10 et
  PC11, lot S2), parfois un tour plus tard (arrondi tiré au sort).
- **Décision** (classe Missionnaire de la fiche) : refus des ordres qui créent la situation (posture, déplacement,
  apport de VC : construction, transfert, VI versés à la flotte) quand la flotte finit le tour en guerre, avec des
  VC au plus haut, sur un monde publié robotisé. Une flotte déjà en guerre sur ce monde sans le lot relève de la base
  sans ordre. Un monde robotisé au cours du tour par autrui reste une information cachée.

## NBL-D290 — Lot S1-c, bloc 7 : bombe sur un monde où vivent des convertis (acceptée le 19 décembre 2026 ; **remplacée par NBL-D336** le 23 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D336.**

- **Constat** : la bombe tue toute la population sans toucher au registre des convertis ; la résolution lève à la
  mise au point `convertis_au_dela_de_la_population` (I6, bombes et convertis, martyrs : lot S2).
- **Décision** : refus au dépôt, même code, d'un largage sur un monde publié avec des convertis ou vers lequel le lot
  émigre ou décharge des convertis au poids 5. Des convertis d'autrui arrivés au poids 5 restent une information
  cachée.

## NBL-D291 — Lot S1-c, bloc 7 : livraison du Marchand sur un marché dont la possession peut changer (acceptée le 19 décembre 2026)

> **Retirée par NBL-D357.**

- **Constat** : `trade_points` lève `propriete_du_marche_hors_tranche` si un monde où le Marchand a livré des MP, avec
  des industries, est neutre ou change de propriétaire au cours du tour.
- **Décision** (classe Marchand) : refus de « F_f D x MP » sur un monde avec des industries (publiées ou construites
  par le lot) neutre dans un cas d'ouverture (publié neutre, ou plafond qui peut le vider) ou dont le lot peut changer
  le propriétaire (bombe, tir sur les populations, attaque ou déchargement de robots depuis son orbite). Une prise par
  autrui reste une information cachée.

## NBL-D292 — Lot S1-c, bloc 7 : cessions du poids 11 d'une flotte chargée de MP, à la CAR de la fiche (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D376.**

- **Constat** : `plan_vessel_transfers` compte la place à CAR 1 pour une flotte sans transformation marchande, à la CAR
  de l'auteur (VT transformés compris) pour une flotte qui en fait une ; l'aperçu, sans la CAR, posait une simple
  condition (`cargaison_conversion_vt_a_verifier`) et comptait les constructions du lot, qui peuvent être refusées.
- **Décision** (`complet/1`, CAR de la fiche connue) : même calcul que la résolution, au pire cas (sondages retirés,
  constructions et apports ignorés, MP déchargées comptées seulement sur un monde propre dans tous les cas
  d'ouverture) ; refus `cargaison_transfert_hors_tranche` des cessions de la flotte.

## NBL-D293 — Lot S1-c, bloc 7 : cadeau d'une flotte qui porte ou charge des populations (acceptée le 19 décembre 2026)

> **Retirée par NBL-D341** : la cargaison suit la flotte, il n'y a plus rien à refuser.

- **Constat** : le cadeau d'une flotte chargée de non-convertis, de convertis ou de robots change le propriétaire de
  la cargaison ; la résolution lève au cadre du poids 17 (I18, PC24, lot S3).
- **Décision** : refus de « F_f G j », code `cargaison_cadeau_hors_tranche`, d'une flotte publiée avec une cargaison de
  populations ou qui en charge au poids 13. Le cadeau d'une flotte chargée de MP seules reste résolu (D19).

## NBL-D294 — Lot S1-c, bloc 7 : MEVA CM sur un monde surpeuplé (acceptée le 19 décembre 2026)

- **Constat** : l'avance d'une MEVA CM peut ouvrir une mine dès les tours suivants sans ordre ; un monde minier
  au-dessus de son plafond lève à l'ouverture (`surpopulation_et_mine_hors_tranche`, invariant de l'instantané, PC19).
- **Décision** : refus d'une MEVA CM, même code, sur un monde non minier dont la population au plus haut (publiée,
  plus les arrivées du lot, moins ses départs) dépasse le plafond publié.
- **Limite** : une arrivée sur un monde dont l'avance minière vient d'une MEVA d'un tour précédent (registre
  `exploration.mining`, non publié, NBL-D278) reste classée « avance minière non publiée » par le générateur ; la
  publication du compteur relève de S3 (PC25, PC32).

## NBL-D295 — Lot S1-c, bloc 7 : chargement de MP après une MEVA de la même flotte (acceptée le 19 décembre 2026)

- **Décision** : dans `complet/1`, la garde des quantités de MP (`combat_guard`, NBL-D157) retire de la place au plus bas
  les VC des MEVA du lot, sacrifiés au poids 12, avant le chargement du poids 13.

## NBL-D296 — Lot S1-c, bloc 7 : garde des sept classes, aperçu, outil et relâchements (acceptée le 19 décembre 2026)

- **Placement** : `combat_guard` s'applique déjà à toutes les classes de `complet/1` (NBL-D269). Les refus propres aux
  ordres du Marchand, du Pirate, de l'Explorateur et du Missionnaire et aux cargaisons réunies (NBL-D287 à NBL-D294)
  sont dans `nebula._complete_guard`, appelé par `knowledge.validate` dans `complet/1` seulement : l'aperçu
  (`knowledge.preview`) et le brouillon les publient comme le dépôt, à la classe et à la CAR de la fiche quand elles
  sont passées (NBL-D257). Aucun paramètre nouveau ; les doubles de `BlockadeWindow`, `plan_piracy` et `_apply_piracy`
  ne sont pas touchés. Messages du brouillon ajoutés pour les codes repris.
- **Outil** : `tests/gardes_mesure.py complet <graine> <parties>` : parties 7 classes du générateur, codes de la garde
  de `complet/1` contournables (`COMPLETE_CODES`, dans cette famille seulement), lot seul puis 3 tours sans ordre,
  classement du générateur.
- **Relâchements (NBL-D250)** : voir § 5.8.7 de `docs/partie-complete.md` (mesure par code).

## NBL-D297 — Lot S1-c, bloc 8 : point de reprise des registres réunis (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- **Vérification** : `_restore_turn` appelle tous les `_valid_*` sans condition ; chacun se règle sur les prédicats du
  profil, tous vrais dans `complet/1` : ils s'appliquent donc ensemble.
- **Contrefaçons croisées** (`partie_complete_mesure.py --contrefacons`) : sur chaque tour réel, une contrefaçon par
  registre (convertis, robots ajoutés ou retirés, monde bombé, cargaisons N, C, R, compteur E, croissance et avance
  minière de l'Explorateur, propriétaire final d'une flotte, motif de score) est résolue, publiée puis reprise. Trois
  familles passaient : propriétaire final d'une flotte, motifs lus sur l'état final (`flottes_possedees`,
  `mondes_possedes`…), registre de l'Explorateur.
- **Décision** (`_valid_complete_registers`, `complet/1` seulement) : une flotte de l'ouverture ne change de propriétaire
  que par un évènement publié (piratage, cadeau, capture ou neutralisation d'une flotte vide) ; motifs d'état recalculés
  (Empereur, Pirate, Missionnaire, Robotron) et total = score précédent + motifs ; compteurs E (ouverture + mises en
  valeur + observations recalculées par `settle_explorers`), croissance (VC P lus sur le plafond du cadre du poids 12),
  mémoire des Explorateurs, potentiels et leurs motifs ; avance minière recalculée (`_valid_meva_mining` : NBL-D37,
  D41, D42, D44, exemple M_55).
- **Limite (NBL-D226)** : le combat du poids 14 n'est toujours pas recalculé (lot dédié, § 7).

## NBL-D299 — Lot S1-c, bloc 7 : MEVA CM sur un monde robotisé à industries (acceptée le 19 décembre 2026)

- **Constat (générateur, 3 × 100 parties)** : la dernière levée SEUL réelle venait d'une MEVA de recherche minière
  (« F MEVA 15 CM ») sur un monde robotisé à industries ; l'avance donne une capacité minière et l'invariant NBL-D76
  (industries + 10 robots, `check_robots`) lève au tour même (`mine_robotisee_main_d_oeuvre_hors_tranche`).
- **Décision** : dans `complet/1`, refus au dépôt au pire cas (même code) si les robots publiés, moins les robots qui
  partent par le lot (émigrations, transformations), ne couvrent pas les industries publiées et construites par le
  lot plus 10 ; quel que soit le propriétaire du monde, l'invariant étant global. Les autres profils sont inchangés.

## NBL-D300 — Lot S1-c, bloc 7 : chargements de MP partagés dans `complet/1` (relâchement NBL-D250) (acceptée le 19 décembre 2026)

- **Constat (`gardes_mesure.py complet`)** : `conflit_chargement_mp_hors_tranche` refusait au dépôt 12 lots, dont 11
  sans levée une fois contourné. Dans `complet/1`, le poids 13 partage le stock d'un monde entre les chargements
  (`allocate`, Q27, `mp_contention_supported`) : `plan_mp` ne lève jamais le conflit ; seule une quantité explicite
  au-delà de la place de la flotte lève (`quantite_chargement_mp_hors_tranche`).
- **Décision** : dans `complet/1`, la garde ne contrôle plus, pour chaque chargement de MP (seul ou à plusieurs sur un
  monde), que la quantité explicite contre la place au plus bas de la flotte (VC après sondages, pertes et MEVA, VT à
  la CAR de la fiche, moins cargaisons) ; ni le stock du monde ni le nombre de chargements ne comptent plus. Les autres
  profils gardent NBL-D260 à l'identique. Aucun autre relâchement : les autres refus excessifs mesurés reposent sur
  une information cachée (monde non observé, ordres d'autrui) ou un pire cas que l'échantillon ne réfute pas.

## NBL-D301 — Lot S1-c, bloc 7 : flotte chargée de populations exposée au piratage (acceptée le 19 décembre 2026)

> **Retirée par NBL-D341** : la cargaison suit la flotte, il n'y a plus rien à refuser.

- **Constat (`gardes_mesure.py complet`, graine 2)** : un lot accepté réduit à « F_f P » (mise en paix d'une flotte en
  guerre qui porte 3 populations, sur une orbite où une flotte pirate de 5 VC est en guerre) levait seul au piratage
  (`cargaison_populations_et_perte_de_vaisseaux_hors_tranche`) : sans les 3 VC en guerre, le Pirate atteint le triple
  des défenseurs et prend toute l'orbite. Après une première correction, deux lots réduits à « E : j » (rupture d'une
  alliance protectrice) levaient de même.
- **Décision** : dans `complet/1`, refus au dépôt au pire cas (`cargaison_et_piratage_hors_tranche`) quand une flotte
  propre porte ou charge des populations sur une orbite où une flotte d'un autre joueur est publiée et que le lot rend
  la prise possible : toute flotte d'autrui est supposée pirate et en guerre, de VC au plus son total publié ; forces
  propres au plus bas (flottes qui restent, en guerre après le lot, moins sondages, MEVA et cessions hors de ces
  flottes ; protections et arrivées propres non comptées). Ordres refusés : mise en paix, départ d'une flotte en guerre,
  sondages, MEVA et cessions de vaisseaux, arrivée de la flotte chargée, chargement de populations, « E : j » envers un
  joueur présent. Les arrivées et renforts du Pirate (ordres d'autrui) restent une information cachée ; le piratage
  d'une cargaison d'autrui par un Pirate (cargaison non publiée, `[?]`) aussi (PC24, lot S3). Le générateur range
  désormais la rupture d'alliance d'un Pirate avec ses ordres de piratage cachés (`piracy_secret`).
- **Coût** : environ 74 % de ces refus sont excessifs dans l'échantillon (pire cas sur la classe et la posture
  d'autrui) ; un relâchement par la classe publiée relève de S1-d ou S3.

## NBL-D304 — Lot S1-d : point de reprise de la finale, contrefaçons du classement et des bonus (acceptée le 19 décembre 2026)

- **Constat** (`partie_complete_mesure.py --contrefacons --jusqu-a-la-finale`, familles nouvelles de
  `final_forgeries`, le total restant cohérent avec les motifs) : avant ce lot, la reprise acceptait un bonus final
  inventé (au dernier tour comme avant), un motif de trésor, de musée ou de bonus augmenté ou retiré, un motif d'état
  retiré (`flottes_possedees`, `industries`, `mondes_possedes`, `mondes_robotises`…), un motif inconnu ou doublé, un
  compteur de possession ou un premier propriétaire changé dans le registre du Jihad, et des points de mises en valeur
  augmentés. Le classement lui-même n'est pas conservé (NBL-D302) : l'échange de deux totaux et le décalage de tous
  les totaux étaient déjà refusés (total = score d'ouverture + motifs, NBL-D297).
- **Décision** (`_checkpoint._valid_complete_final_scores` et `_valid_complete_registers`, `complet/1` seulement) :
  vocabulaire fermé des motifs, un motif au plus par nom, motifs de classe réservés à leur classe (`pillages` vaut pour
  toutes : −40 au pilleur qui n'est pas Pirate) ; points des trésors, des musées, des familles et bonus finaux
  recalculés sur l'inventaire et l'état final, les bonus au dernier tour seulement ; motifs d'état exigés à chaque
  tour, même à zéro ; registre du Jihad refait par `settle_counters` sur le registre d'ouverture, l'état final et les
  captures publiées ; points des mises en valeur repartagés (`_meva_points`) depuis les évènements `sacrifice_meva` et
  `mise_en_valeur` et les tirages du résultat.
- **Limites** (formule corrigée par la revue de S1) : à ce lot, `livraisons_mp` et `pillages` n'étaient recalculés par
  aucun contrôle : ni leur chaîne (les profils du Marchand et du Pirate ne recalculent pas ces motifs à la reprise) ni
  `complet/1` ne les bornaient au-delà de leur classe, et un motif inventé ou gonflé changeait le classement final.
  NBL-D309 les recalcule. `martyrs` est recalculé depuis les évènements (`martyrs_tir_populations`, refaits par le plan
  des tirs sur un monde ; `martyrs_en_cargaison`, bornés par les convertis perdus de la flotte). Le combat du poids 14
  n'était pas recalculé (NBL-D226) : voir NBL-D310 à NBL-D312 pour ce qui l'est depuis et ce qui reste.
- **Tests** : `test_partie_complete_finale.FinaleContrefaconsTests` (au dernier tour et à l'avant-dernier, témoin réel
  repris).

## NBL-D305 — Lot S1-d : générateur jusqu'à la finale, format moyen et trésors (acceptée le 19 décembre 2026)

- **Outil** (`tests/partie_complete_mesure.py`) : `--jusqu-a-la-finale` fixe le dernier tour au dernier tour joué, pose
  des trésors, joue la partie, puis vérifie : rien de lisible entre la résolution et la publication du dernier tour ;
  archive de chaque joueur égale au classement recalculé depuis le cumul des seuls scores publiés (place, total,
  ex æquo) ; reprise de la partie finie identique ; ouverture et instantané suivants refusés ; oracle des trésors
  (`oracle_treasures` : barèmes de R02 réécrits, sans `treasure_inventory` ni `treasure_scores`) en plus de l'oracle
  de points des destructions. `--moyen` : 12 à 16 joueurs, 150 à 300 mondes (grille 20 × 18). `--tresors=mondes` ou
  `--tresors=flottes` : inventaire tiré d'un aléa séparé (20 à 60 trésors ordinaires, tomes, diamants, mangeurs ;
  parfois un musée et une famille chez un Antiquaire, des tomes ou une catégorie complète chez un joueur).
- **Trésors des nouvelles classes (PC31, lot S3)** : la prise d'un monde à trésor par émigration, conversion ou
  robots, et toute variation des coques d'une flotte porteuse hors des cas de la chaîne des trésors, lèvent
  `contenant_de_tresor_non_statique` : interaction déjà classée S3, seulement comptée. Le générateur pose donc les
  trésors sur des mondes par défaut ; un lot seul qui lève par un trésor que le rapport du joueur ne publie pas est
  rangé `tresor_non_publie` (inventaire propre seulement, T09d), sinon `SEUL`.
- **Sans trésors** (mesures de S1-a à S1-c et 300 parties de fin de lot) : tirage inchangé, inventaire vide.

## NBL-D306 — Revue de S1, B1 : cargaison vivante et trou noir connu (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D367.**

- **Sources** : R02 § III.3 p. 9 (trous noirs) ; D14 (sortie et pertes de coques tirées au sort) ; § V.3 p. 23
  (encombrement des populations) ; NBL-D70, NBL-D115, NBL-D280 ; PC30 (lot S3).
- **Défaut** (revue indépendante, bloquant) : un lot accepté qui envoie par un saut direct une flotte chargée de
  non-convertis, de convertis ou de robots dans un trou noir que le joueur connaît levait seul
  `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` dès que la traversée détruisait une coque
  (`plan_black_hole_passage`). Aucune règle de `_complete_guard` ne le voyait, et le générateur rangeait la levée parmi
  les « mondes non observés » (un `BlackHoleIntel` n'a jamais de `details`). Cas de la revue : pc-2010029 tour 11,
  pc-2010022 tour 10.
- **Décision** (`_complete_guard.black_hole_cargo_diagnostics`, `complet/1` seulement) : refus au dépôt, code
  `cargaison_populations_et_trou_noir_hors_tranche`, du saut direct (`MOVE`) vers un trou noir connu de la vue
  (`BlackHoleIntel`, quel que soit le tour de l'identification), et du trajet (`ROUTE`) qui en traverse un (déjà refusé
  par `trajet_non_autorise`), quand la flotte porte une cargaison vivante au rapport ou que le lot lui en fait charger
  au poids 13. Pire cas : toutes les coques perdues ; un déchargement du poids 5 peut être refusé et ne lève pas le
  refus. Les ordres cités sont le déplacement et les chargements.
- **MP** : déjà couvertes. La traversée perd l'excédent de MP sans levée (`mp = min(cargo_mp, place)`, D14) ; une
  flotte porteuse d'une bombe traverse aussi sans levée (40 tirages rejoués). Aucun refus n'est ajouté pour elles.
- **Générateur** : `robotron_mi_partie.entering_unobserved` reçoit un paramètre optionnel `known_black_holes` (défaut
  inchangé : les mesures existantes ne changent pas) ; `partie_complete_mesure.classify_alone` l'active. Un saut vers
  un trou noir connu dont seule la sortie (tirée parmi tous les mondes ordinaires) explique la levée est rangé
  `sortie_de_trou_noir`, jamais pour le code de cargaison vivante.
- **Limites** : un trou noir que la vue ne connaît pas reste une information cachée ; la règle complète (perte de
  l'excédent de populations, NBL-D115) reste au lot S3 (PC30).
- **Tests** : `test_partie_complete_revue.BlackHoleCargoTests` (règle, chargements, MP, dépôt réel refusé, levée sans
  la garde, classement du générateur).

## NBL-D307 — Revue de S1, M1 : arrivées sur un monde dont l'avance minière attend au registre (acceptée le 19 décembre 2026)

- **Sources** : R02 § VI.6.2 pp. 33–35 (MEVA CM) ; § IV.6 p. 21 (surpopulation) ; NBL-D37, NBL-D53, NBL-D278,
  NBL-D294 ; PC19 (lot S2).
- **Défaut** (majeur) : un Explorateur dont une MEVA CM passée a avancé le compteur d'un monde sans capacité minière
  pouvait y faire arriver des populations au-dessus du plafond (tolérance de dix d'un monde ordinaire) ; la mine
  s'ouvrait à un tour suivant sans ordre et le lot levait seul `surpopulation_et_mine_hors_tranche`. Le générateur
  l'excusait (« avance minière non publiée »). Cas de la revue : graine 203, tour 10, émigration du monde 30 vers le
  monde 28.
- **Décision** : le registre des avances est celui du joueur lui-même (ses MEVA sur ses mondes). Le dépôt
  (`GameTurns.submit`) le lit sur l'instantané, comme la CAR de la fiche (NBL-D157), et passe à `knowledge.validate` le
  paramètre optionnel `own_pending_mines`. Dans `complet/1` seulement
  (`_complete_guard.pending_mine_crowding_diagnostics`), ces mondes ont pour limite d'arrivée leur plafond publié,
  sans tolérance, comme une mine : refus `surpopulation_et_mine_hors_tranche` des émigrations et des déchargements
  d'humains du lot si la population publiée, plus les arrivées du lot, moins ses départs, dépasse le plafond. Sans
  arrivée du lot, rien n'est refusé. L'excuse `avance_miniere_non_publiee` est retirée du générateur.
- **Limites** : l'aperçu du brouillon ne reçoit pas encore le registre (la page ne le lit pas) : il peut accepter un
  lot que le dépôt refuse, le dépôt restant seul juge (NBL-D263) ; la publication du compteur minier dans le rapport
  (PC32, lot S3) le donnera à la vue. Les arrivées d'autrui restent une information cachée.
- **Tests** : `test_partie_complete_revue.PendingMineTests`.

## NBL-D308 — Revue de S1, M2 : lots des tours d'amorce mesurés seuls (acceptée le 19 décembre 2026)

- **Défaut** (majeur) : le générateur ne résolvait seuls que les lots des tours de fuzz ; les lots des joueurs
  scriptés de l'amorce n'étaient jamais mesurés contre l'invariant NBL-D70.
- **Décision** (`partie_complete_mesure.py --amorces-seules`, activée dans les mesures de fin de lot) : chaque lot
  d'amorce accepté est résolu seul puis suivi de trois tours sans ordre, et classé par `classify_alone` dans
  `AMORCES_SEULES` : `bot|levee_reelle|…` s'il n'a aucune excuse, sinon `bot|<excuse>|…`. Le classement des tours
  combinés (`COMBINES_CLASSES`) ne compte plus `levee_reelle` que si un lot seul lève sans excuse ; sinon il porte
  l'excuse du lot. Sans l'option, la partie jouée est la même.
- **Classement précisé par la mesure de fin** (générateur seulement) : (1) un tour combiné qui lève alors que la
  partie lève déjà sans aucun ordre est classé `base_sans_ordre` ; (2) un lot qui lève pour deux causes indépendantes
  (les ordres vers un monde non observé lèvent seuls le code mesuré, le reste lève un autre code) n'est excusé que si
  le reste l'est aussi ; (3) `hidden_mission` : attaque de robots sur un monde où le rapport publie la flotte d'un
  autre joueur, qui est dans l'état réel celle d'un Missionnaire en guerre avec des VC. Ni la classe ni la posture
  d'autrui ne sont publiées ; le monde pris au poids 14 est converti au poids 15 sans ordre d'autrui et lève
  `convertis_sur_monde_robotise_hors_tranche` (PC10, PC11, lot S2) : information cachée, miroir de la limite de
  NBL-D289. Lecture alternative non retenue, signalée au propriétaire : refuser au pire cas toute attaque de robots
  sur un monde où une flotte d'autrui est publiée.
- **Tests** : `test_partie_complete_revue.GeneratorReviewTests`.

## NBL-D309 — Revue de S1, B2 a à d : piratage, pillages, livraisons et Jihad rejoués à la reprise (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- **Sources** : R02 § VI.2 pp. 27–28 (pillage, piratage), § VI.7 p. 35 (livraisons), § VI.4.1 pp. 29–30 (Jihad) ; D16,
  D18, NBL-D62, NBL-D176, NBL-D297, NBL-D304.
- **Défaut** (bloquant) : dans `complet/1`, la reprise acceptait un `piratage_flotte` inventé (propriétaire final
  changé, +5 de `flottes_possedees`), des motifs `pillages` ou `livraisons_mp` inventés ou gonflés (classement final
  changé), et une cible du Jihad changée dans le registre du résultat pour sanctifier des destructions. La chaîne
  principale ne rejoue pas non plus le piratage à la reprise : rien n'était à reprendre d'elle.
- **Décision** (`_checkpoint._valid_complete_replays`, `complet/1` seulement) :
  - *Piratage* : `plan_piracy` est rejoué sur le cadre qui précède « piratage », avec les fiches et les alliances du
    résultat ; les évènements `piratage_flotte` (ordre compris) et le propriétaire de chaque flotte au cadre
    « piratage » sont ceux du plan.
  - *Pillages* : les `pillage_monde` sont exactement les ordres de pillage appliqués du lot gelé, un par monde ; la
    perte est le tiers de la population du cadre précédent (D16), le rang du pillage du monde avance d'un ; le motif
    `pillages` vaut le barème du Pirate à ce rang (80, 50, 40, 30, 20) ou −40 hors Pirate, publié seulement non nul.
  - *Livraisons* : `trade_points` est rejoué sur les évènements, les cadres (marchés du cadre « 8 », stocks du cadre
    précédent) et les tirages du résultat ; le motif `livraisons_mp` vaut ce calcul, publié seulement non nul.
  - *Jihad* : les Jihad du résultat sont ceux de l'ouverture après les « J:j » du lot gelé, tous appliqués
    (`_jihad_turn.declare`).
- **Limites** : les déchargements de MP eux-mêmes (`dechargement_mp`) et les cadres sont lus du résultat, comme dans
  les chaînes existantes (NBL-D162).
- **Tests** : `test_partie_complete_revue.CheckpointReviewTests` (`test_piratage_reel_et_efface`,
  `test_pillage_et_livraison_reels`, `test_tir_isole_montant_et_trace`, `test_bombe_du_missionnaire_en_jihad`).

## NBL-D310 — Revue de S1, B2 e, f : largages et mondes bombés recalculés à la reprise (acceptée le 19 décembre 2026)

- **Sources** : R02 § VII.1.4 p. 39 ; NBL-D97 à NBL-D99, NBL-D239, NBL-D274.
- **Défaut** : un `largage_bombe` pouvait être effacé ou réattribué (pénalité de 100 points effacée, ou 200 points au
  Robotron), et le propriétaire du `monde_bombe` remplacé par la cible d'un Jihad.
- **Décision** (`_checkpoint._valid_complete_bombs`, `complet/1` seulement) : les largages sont exactement les
  `DROP_BOMB` du lot gelé, à leur auteur, sur le monde d'orbite de la flotte au cadre « 14 » (comparés en
  multi-ensemble, un largage par flotte : le moteur les publie dans son ordre, pas dans celui du lot gelé ; un premier
  contrôle par liste ordonnée refusait à tort deux bombes d'un joueur sur un même monde, faux refus trouvé à la mesure
  et couvert par `test_deux_bombes_d_un_joueur_dans_tout_ordre_de_lot`). Chaque monde bombé porte
  un seul `monde_bombe`, au nom du premier largueur, dont la cible est le propriétaire du monde au moment du largage
  et le montant sa population d'alors : état du cadre qui précède « 14 », après les tirs du même poids (populations ou
  robots tués, industries détruites, VP et VI perdus, monde vidé donc neutre). Les totaux détruits par nature (humains
  ou robots, industries, protections, MP) sont ceux de ce monde.
- **Tests** : `test_partie_complete_revue.CheckpointReviewTests.test_bombe_du_missionnaire_en_jihad` et
  `test_bombe_de_l_empereur`.

## NBL-D311 — Revue de S1, B2 g, h : tirs de flotte recalculés pour les tirs publiés (acceptée le 19 décembre 2026)

- **Sources** : R02 § VII.1.2 p. 37, § VII.1.6 ; D11, NBL-D60, NBL-D63, NBL-D68, NBL-D115, NBL-D116, NBL-D134,
  NBL-D165, NBL-D226, NBL-D284.
- **Défaut** : la part d'un tir concentré pouvait passer d'un tireur à un autre (seul le total par victime était
  contrôlé), et la perte d'un tir de flotte pouvait être changée avec sa trace.
- **Décision** (`_checkpoint._valid_complete_fleet_fire`, `complet/1` seulement) : pour chaque cible d'un `tir_flotte`
  publié, rattaché à un ordre de tir du lot gelé, la perte est recalculée par les fonctions du moteur
  (`resolve_exchange`, `resolve_concentrated`) sur les flottes du cadre qui précède « 14 », les fiches du résultat, le
  +4 du Jihad, la cargaison de la cible et sa fuite. Sont exactement ceux du calcul : VC, VT, MP et populations
  perdus, `tir_concentre`, VC et VT de la cible au cadre « 14 » (si elle ne se déplace pas), les traces du barème par
  (auteur, victime, monde), où un tir concentré se partage par `split_grouped_loss`, et les populations
  transportées détruites par tireur.
- **Limite restante (NBL-D226, précisée)** : le *déclenchement* des tirs n'est pas refait. La liste des tirs partis
  est lue des `tir_flotte` publiés : un tir conditionnel dont le déclenchement serait inventé ou effacé avec toutes
  ses conséquences cohérentes (pertes, traces, cadres) n'est pas détecté. Les embuscades et les tirs sur les
  protections gardent les contrôles de leurs chaînes (plans rejoués par `_valid_result_routes`,
  `_valid_crossed_routes` ; pertes de VI et VP des tirs sur protections lues des évènements).
- **Tests** : `test_partie_complete_revue.CheckpointReviewTests.test_tir_concentre_parts_deplacees` et
  `test_tir_isole_montant_et_trace`.

## NBL-D312 — Revue de S1, B2 i : population et industries finales bornées par la mise au point (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- **Sources** : R02 § III.1.5 pp. 7–8 (croissance), § VI.6.2 (MEVA P), § VIII.1 p. 47 (mise au point) ; NBL-D226.
- **Défaut** : la population ou les industries finales d'un monde pouvaient être changées avec le motif de
  l'Empereur ajusté (`populations`, `industries`).
- **Décision** (`_checkpoint._valid_complete_final_frame`, `complet/1` seulement) :
  - du cadre précédent au cadre final, chaque monde garde propriétaire, industries, plafond, VI et VP ;
  - la population finale est celle du cadre précédent plus la `croissance` publiée ; une croissance est recalculée
    (10 %, ou 10 % + 2,5 % par VC de MEVA P, arrondi par le tirage du résultat, plafond) et refusée sur un monde
    robotisé, pillé ce tour ou à son plafond ; si le tirage de croissance du monde figure au résultat, la croissance
    vaut exactement ce calcul ;
  - un monde que rien ne touche dans le tour (ni sujet, ni cible, ni étape d'un ordre du lot gelé, ni orbite
    d'ouverture d'une flotte qu'un ordre nomme, ni sortie d'un trou noir) garde ses industries d'ouverture dans tous
    les cadres et, jusqu'à la mise au point, sa population d'ouverture moins la mortalité de surpopulation publiée.
- **Limites restantes, précises** : (1) une croissance retirée d'un monde dont l'arrondi ne demande aucun tirage
  (le monde serait donné pour capturé) n'est pas détectée ; (2) sur un monde touché par un ordre, population et
  industries des cadres intermédiaires restent lues du résultat, hors des étapes déjà recalculées (budget du poids 1,
  tirs sur un monde, bombes, robots, cargaisons) ; (3) `industries_actives` et `capacite_miniere` de l'Empereur sont
  recalculés sur l'état final, dont l'activité (blocage) et la mine ne sont pas refaites ; (4) la mortalité de
  surpopulation est lue de son évènement. Ce sont des prolongements de NBL-D226 (résolution non rejouée en entier à
  la reprise) ; le rejeu complet du tour reste un lot distinct.
- **Trace `bareme:` hors de `complet/1` (revue, m1)** : `_valid_complete_destructions` refuse, dans tout profil hors
  de `complet/1`, un évènement dont le type commence par `bareme:`. Ce contrôle n'est pas gardé par le profil, à
  dessein : le moteur n'écrit ces traces que dans `_complete_destruction_scores`, appelé seulement quand
  `complete_supported` est vrai (`bareme is not None`), et aucun autre module ne construit de type d'évènement par
  ce préfixe (recherche de `bareme:` et de `trace_kind` dans `src/`). Aucun profil existant ne peut donc en produire :
  le contrôle est sans effet sur une reprise réelle et refuse seulement une trace injectée.
- **Tests** : `test_partie_complete_revue.CheckpointReviewTests.test_tir_isole_montant_et_trace` (population,
  industries, croissance) et `test_autres_profils_inchanges` (m1).

## NBL-D313 — Revue de S1, M2 : bombe d'une flotte sans VT qui sacrifie des VC en MEVA (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D350.**

- **Sources** : R02 § VII.1.4 p. 39 (construction de la bombe, 25 VC), § VI.6.2 (MEVA), § VIII.1 p. 47 (poids 12 et
  15) ; NBL-D40, NBL-D96, NBL-D258, NBL-D308.
- **Défaut** (levée réelle d'un lot seul, trouvée par la mesure des lots d'amorce de NBL-D308 : graine 201,
  partie 2010098, étape 3 de l'amorce, Explorateur) : « F C BOMBE » et « F E 1 VC P » sur une flotte de 26 VC sans VT, lot accepté ;
  la MEVA du poids 12 laisse 25 VC, la construction du poids 15 viderait la flotte et `_build_bombs` lève
  `bombe_flotte_videe_hors_tranche`. `combat_guard`, écrit pour `robotron-combat/1` où la MEVA n'existe pas, compte
  les VC au plus bas sans les MEVA.
- **Décision** (`_complete_guard.bomb_meva_diagnostics`, `complet/1` seulement) : refus au pire cas, sous le code
  existant `bombe_flotte_videe_hors_tranche`, de la construction et des MEVA de la flotte, quand la flotte peut
  n'avoir aucun VT (VT publiés moins transferts sortants du lot) et que ses VC au plus bas (publiés, apports certains,
  moins sondages, transferts sortants et attaque de robots, comme `combat_guard`) comptent plus de 25 sans les MEVA
  et 25 ou moins toutes MEVA appliquées. Chaque MEVA peut s'appliquer ou être refusée sans perte (NBL-D40) : toute
  valeur intermédiaire est tenue pour possible. À 25 VC ou moins sans les MEVA, `combat_guard` refuse déjà.
- **Refus excessif connu** : une MEVA unique qui laisse strictement moins de 25 VC (la construction échouerait sans
  lever) est refusée aussi, parce qu'un refus de la MEVA au poids 12 n'est pas exclu au dépôt.
- **Tests** : `test_partie_complete_revue.BombMevaTests`.

## NBL-D314 — Seconde revue de S1, B-1 : robots sur un monde où vivent des convertis (acceptée le 20 décembre 2026 ; **remplacée par NBL-D334** le 23 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D334.**

- **Sources** : R02 § VI.5.1 pp. 31–32 (attaque de robots : « 1 robot tue 4 populations »), § IV.2 p. 15 et § VII.4
  p. 44 (robots émigrés ou déchargés « traités comme une attaque de robots »), § VI.4.2 p. 30 (convertis) ; NBL-D70,
  NBL-D280, NBL-D289, NBL-D290, NBL-D308 ; PC10 et PC11 (robots et Foi, lot S2).
- **Défaut** (revue de contrôle, bloquant) : NBL-D289 ne refusait que le côté du Missionnaire (sa flotte en guerre sur
  un monde robotisé). Une attaque de robots sur un monde que le rapport du Robotron publie avec des convertis était
  acceptée au dépôt, puis le lot levait seul `convertis_sur_monde_robotise_hors_tranche` : les robots tuent les
  populations sans toucher au registre des convertis. Le générateur excusait la levée (`hidden_mission`) dès qu'une
  flotte en guerre d'un Missionnaire était en orbite, même quand la levée ne dépendait pas d'elle (flotte partie ou
  mise en paix : levée identique). Reproduction : `mission2.py 11` du réviseur (trois scènes, 8 tirages sur 8).
- **Décision** (`_complete_guard.robots_on_converts_diagnostics`, `complet/1` seulement, toutes classes) : refus au
  dépôt, code nouveau `robots_sur_monde_converti_hors_tranche`, de toute arrivée de robots du lot sur un monde que la
  vue publie au tour avec des convertis (`ConvertedWorldDetails` et variantes), ou vers lequel le lot amène lui-même
  des convertis au poids 5 (« E x C », « E x P », « D x C », « D x P ») :
  - attaque de robots « F_f T x R » (poids 14) depuis l'orbite du monde ;
  - déchargement de robots « F_f D x R » (poids 5) sur le monde d'orbite ;
  - émigration de robots « M_m E x R M_n » (poids 5) vers le monde.
  « Bombe puis robots » : la bombe sur un monde à convertis est déjà refusée (NBL-D290) et une bombe avec une attaque
  de robots sur le même monde l'est aussi (`bombe_et_attaque_robots_hors_tranche`) ; aucun ordre du lot ne retire donc
  les convertis publiés avant ses robots. Les humains convertis vers un monde robotisé restent refusés par NBL-D288 et
  `emigration_vers_monde_robotise_hors_tranche`. Le code est nouveau parce que le message du brouillon de
  `convertis_sur_monde_robotise_hors_tranche` décrit la flotte du Missionnaire.
- **Générateur** : `hidden_mission` ne retient plus un monde dont la vue publie des convertis, rend les flottes en
  cause, et `classify_alone` n'excuse le lot que si la levée disparaît (1) sans les attaques et (2) avec le même lot
  quand ces flottes de Missionnaires sont mises en paix dans l'état. Les trois scènes du réviseur sont classées
  « SEUL » sans la garde, et refusées au dépôt avec elle.
- **Limites** : des convertis arrivés au poids 5 par les ordres d'autrui, et la conversion du poids 15 par la flotte
  en guerre d'un Missionnaire dont le rapport ne publie ni la classe ni la posture (monde sans converti publié),
  restent une information cachée. La règle elle-même (robots et Foi) reste au lot S2.
- **Tests** : `test_partie_complete_revue.RobotsOnConvertsTests`.

## NBL-D315 — Seconde revue de S1, B-2 : déchargements, chargements de MP et pillages rejoués à la reprise (acceptée le 20 décembre 2026)

- **Sources** : R02 § V.3 pp. 23–24 et § VIII.1 pp. 46–47 (poids 8 et 13), § VI.7 p. 35 (livraisons du Marchand),
  § VI.2 pp. 27–28 (pillage) ; D16, NBL-D05, NBL-D162, NBL-D226, NBL-D300, NBL-D309.
- **Défaut** (revue de contrôle, bloquant) : NBL-D309 rejouait `trade_points` sur des `dechargement_mp` lus du
  résultat. Aucun contrôle, dans aucune chaîne, ne rattachait un `dechargement_mp` à un ordre : la reprise acceptait
  une livraison inventée (42 points sans ordre), déplacée vers un autre Marchand ou une autre flotte, effacée, ou aux
  montants échangés entre deux Marchands, y compris au dernier tour (classement final changé). Reproductions :
  `b2.py`, `b2c.py`, `b2d.py`, `classement2.py` du réviseur.
- **Même faiblesse ailleurs** (cherchée, trouvée, corrigée) : la quantité d'un chargement de MP n'était que bornée
  (`_valid_result_mp_loads` : place, stock, quantité de l'ordre) : un chargement réduit ou effacé avec son issue, son
  évènement et ses cadres était accepté, et un rechargement effacé rend des points de livraison. Un pillage se lisait
  des issues du résultat (`applied`) : le motif de refus d'un pillage pouvait être changé.
- **Décision** (`_checkpoint._valid_complete_cargo_flows`, appelé par `_valid_complete_replays`, `complet/1`
  seulement) :
  - *Déchargements* : `plan_mp` (fonction du moteur) est rejoué sur le cadre qui précède « 8 » avec les « D x MP » du
    lot gelé. Chaque `dechargement_mp` est exactement un ordre appliqué (flotte, joueur, monde d'orbite, quantité) et
    chaque ordre appliqué a son évènement (multi-ensembles égaux) ; l'issue de chaque ordre est celle du plan ; du
    cadre précédent au cadre « 8 », seules changent la cargaison de MP des flottes qui déchargent (baisse de la
    quantité) et le stock des mondes livrés.
  - *Chargements* : `plan_mp` est rejoué sur le dernier cadre « 12 », avec les fiches, les droits de chargement et
    les tirages de partage du résultat ; la place prise par les populations transportées est celle de l'ouverture
    moins les déchargements du poids 5 (identités déjà contrôlées des registres de cargaison). Quantité et motif de
    chaque issue `MpLoadOutcome` sont ceux du plan ; `_valid_result_mp_loads` en déduit déjà évènements et cadres.
  - *Pillages* : `_apply_world_plunder` est rejoué sur le cadre qui précède « 16 » (propriétaires de l'ouverture,
    droits de pillage et tirage de priorité du résultat) ; issues, évènements et pertes sont ceux du rejeu. *Précision
    de la troisième revue* : ce rejeu part d'un cadre du résultat ; le rang et le délai `Pi` de ce cadre n'étaient
    pas ancrés à l'instantané, et un pillage se falsifiait par ce cadre (NBL-D325).
  - *Traces du barème* (`_valid_complete_destructions`) : une destruction par les robots ou par la bombe porte une
    trace par évènement publié ; les traces sont comparées une à une, et non par leur somme. La contrefaçon « part
    partagée 7/7 avec le second » de `b2.py` scindait la trace d'un largueur en deux traces du même auteur (motifs
    inchangés) : refusée depuis. La part passée d'un largueur à l'autre était déjà refusée.
- **Limites** : les cadres qui précèdent chaque étape rejouée restent lus du résultat (NBL-D226) ; le rejeu complet du
  tour reste un lot distinct (proposé en tête du lot S2, NBL-D328). Sans ordre de chargement dans le lot gelé, le
  passage du cadre « 12 » au cadre « 13 » n'était pas contrôlé du tout (`if loads:`) : corrigé par NBL-D326. Les
  autres profils gardent NBL-D162 à l'identique.
- **Mesure des pillages** : les ordres tirés par le générateur ne contenaient aucun pillage valide (le Pirate y
  nommait une flotte, refus du dépôt) ; option nouvelle `--pillages` (pillage d'un monde possédé, toutes classes ;
  sans elle la partie jouée ne change pas). Graines 701 à 703 : 3 329 reprises, 0 faux refus, 29 328 ordres de
  pillage rejoués. La même mesure a montré trois défauts antérieurs, hors de cette décision (pillage d'un monde dont
  l'avance minière attend, pillage d'un monde à convertis, ouverture refusée
  `bombes_publiees_differentes_de_l_instantane`) : corrigés par NBL-D319 à NBL-D321, `docs/partie-complete.md`
  § 5.8.11. Le pillage est tiré par défaut depuis NBL-D322 (`--sans-pillages` rend les tirages antérieurs).
- **Tests** : `test_partie_complete_revue.CheckpointReviewTests` (`test_livraison_deplacee_gonflee_effacee`,
  `test_livraison_inventee`, `test_chargement_de_mp_reduit`, `test_issue_d_un_pillage_rejouee`,
  `test_trace_de_bombe_scindee`).

## NBL-D316 — Seconde revue de S1, B-3 : monde « touché » par l'effet d'un ordre seulement (acceptée le 20 décembre 2026)

- **Sources** : R02 § VIII.1 pp. 46–47 (ordre de résolution) ; NBL-D226, NBL-D312.
- **Défaut** (revue de contrôle, bloquant) : NBL-D312 tenait pour « touché » tout monde sujet, cible ou étape d'un
  ordre, et l'orbite d'ouverture de toute flotte qu'un ordre nomme. Une mise en paix (« F_f P ») ou un nom de monde
  suffisait : la reprise acceptait alors une industrie de plus sur ce monde, avec le motif `industries` ajusté.
  Reproduction : `b2e.py` du réviseur (8 contrefaçons acceptées).
- **Décision** (`_checkpoint._complete_touched_worlds`, `complet/1` seulement) : la liste est dressée par l'effet de
  chaque action dans la résolution (recherche de tous les sites qui changent `population` ou `industries` d'un
  monde) :
  - *population avant la mise au point*, monde sujet : « C x R » (robots construits, arrivés au poids 5),
    transformations de robots (VC, VI, VP, industries), pillage ; monde sujet et monde cible : émigrations « E x N »,
    « E x C », « E x P », « E x R » ; monde d'orbite de la flotte : déchargements de populations, de convertis et de
    robots (poids 5), chargements (poids 13), tir sur les populations, attaque de robots, bombe (poids 14) ;
  - *industries gagnées* : au plus la somme des « C x I » et des VI convertis du lot sur ce monde, plus un douzième
    des robots transformés en industries ;
  - *industries détruites* : tir sur les industries et bombe, sur le monde d'orbite de la flotte.
  Le monde d'orbite d'une flotte est celui de l'ouverture et de tout cadre du résultat (déplacement ou sortie de trou
  noir du poids 14). Ne touchent ni la population ni les industries : postures, noms, déclarations, Jihad, sondages,
  recherches, constructions de vaisseaux, plafond, transferts de vaisseaux et de protections, MP, PC, trésors,
  déplacements (capture, conversion et blocage changent le propriétaire, les convertis ou l'activité), tirs sur une
  flotte ou sur des protections, cadeaux, mises en valeur (plafond et avance ; la croissance attend la mise au point).
- **Contrôle** (`_valid_complete_final_frame`) : un monde dont aucun ordre ne peut changer la population garde,
  jusqu'à la mise au point, sa population d'ouverture moins la mortalité de surpopulation publiée ; dans tous les
  cadres, les industries de tout monde valent au plus celles de l'ouverture plus les industries que le lot y
  construit, et au moins celles de l'ouverture si aucun tir sur les industries ni aucune bombe ne part de son orbite.
  La borne haute vaut aussi pour un monde touché : une industrie de plus que celles du lot est refusée.
- **Limites** (NBL-D312, resserrées ; rédaction corrigée par la troisième revue) : **l'effet d'un ordre touchant
  reste falsifiable dans les cadres intermédiaires.** Sur un monde réellement touché, la population de tous les cadres
  qui précèdent la mise au point se lit du résultat : l'arrivée ou le départ d'une émigration, un déchargement ou un
  chargement de populations peuvent être gonflés ou réduits, hors des étapes déjà recalculées. Dans les bornes du
  lot, les industries aussi : une industrie construite par le lot peut être retirée avec son motif, une industrie
  refusée au poids 4 (budget) ajoutée. La perte d'un pillage l'était de même ; elle ne l'est plus (NBL-D327). Le
  reste est gardé comme limite (NBL-D328).
- **Tests** : `CheckpointReviewTests.test_monde_touche_par_un_ordre_anodin` et `test_mondes_touches_par_effet`.

## NBL-D317 — Seconde revue de S1, M-1 : robots détruits par le lot sur un monde dont la mine s'ouvre (acceptée le 20 décembre 2026)

- **Sources** : R02 § VI.6.2 pp. 33–35 (MEVA CM, exemple M_55), § VI.5.1 p. 32 ; NBL-D37, NBL-D42, NBL-D70, NBL-D76,
  NBL-D299, NBL-D307, NBL-D308.
- **Défaut** (revue de contrôle, majeur) : `meva_robot_mine_diagnostics` (NBL-D299) ne retirait des robots publiés
  que ceux qui partent (émigrations, transformations). Un Explorateur qui met en valeur (« F MEVA 1 CM ») le monde
  robotisé à industries d'un Robotron et tire sur ses robots (« F * P ») dans le même lot était accepté ; la mine
  s'ouvre quatre tours plus tard (avance 3, puis un tour par mise au point jusqu'à 7) et la partie lève sans ordre
  `mine_robotisee_main_d_oeuvre_hors_tranche`. L'horizon de trois tours du générateur ne voyait rien, puis classait
  l'arrêt `base_sans_ordre`. Reproduction : `deep39.py pc-4010039 401 40 -1 5 --amorces-seules`.
- **Décision, garde** (`complet/1` seulement) : robots au plus bas = robots publiés, moins ceux qui partent
  (émigrations, transformations, chargements « C x R »), moins ceux que des robots lancés ou déchargés par le lot sur
  le monde robotisé d'un autre joueur détruisent (autant qu'eux, § VI.5.1), et zéro si un tir sur les populations part
  de l'orbite (au pire cas, tous détruits) ; industries au plus haut = publiées, construites et obtenues de robots
  transformés. Refus (`mine_robotisee_main_d_oeuvre_hors_tranche`) des MEVA CM et, si le monde couvrait ses
  industries plus 10 sans eux, des ordres qui retirent les robots.
- **Bombe** : non comptée, à dessein. La bombe vide le monde, qui devient neutre ; l'avance du propriétaire disparaît
  (NBL-D42) et aucune mine ne s'ouvre : MEVA CM et bombe sur le même monde robotisé, huit tours sans ordre, quatre
  tirages, aucune levée (`test_bombe_sans_levee`). La refuser serait un refus sans objet.
- **Tours suivants** : `own_pending_mines` (NBL-D307) étend le contrôle au propriétaire du monde : sur son monde
  robotisé dont une avance attend, les ordres du lot qui retirent des robots ou ajoutent des industries sont refusés
  s'ils font passer le monde sous industries plus 10 (rien si le monde y était déjà : levée de la base sans ordre).
- **Générateur** : `chain` étend l'horizon sans ordre jusqu'au tour qui suit l'ouverture de toute mine dont l'avance
  attend (`pending_mines`, au plus six tours après la MEVA) ; un tour combiné ou un arrêt qui lève une ouverture de
  mine alors qu'une avance attend est classé `avance_miniere_en_cours`, jamais `base_sans_ordre` (compteurs
  `base_sans_ordre_leve:avance_miniere_en_cours`, `parties_arretees:avance_miniere_en_cours`). Excuse nouvelle
  `avance_miniere_d_autrui` : le lot lève une ouverture de mine et la levée disparaît quand les avances des mondes
  d'autres propriétaires sont retirées de l'état (registre du propriétaire, non publié : NBL-D278, PC32).
- **Limites** : l'avance d'un monde d'autrui n'est publiée à personne d'autre que son propriétaire ; un joueur qui
  détruit les robots d'un tel monde à un tour suivant (y compris l'Explorateur auteur de la MEVA, le registre ne
  gardant pas l'auteur) reste une information cachée jusqu'à la publication du compteur (PC32, lot S3). `C x R`
  (robots construits) reste compté comme un départ (NBL-D299, refus excessif connu).
- **Tests** : `test_partie_complete_revue.RobotMineDestructionTests`.

## NBL-D318 — Seconde revue de S1, mineur : le registre minier propre dans l'aperçu du brouillon (acceptée le 20 décembre 2026)

- **Constat** : NBL-D307 laissait une limite : l'aperçu du brouillon ne recevait pas `own_pending_mines` et pouvait
  accepter un lot que le dépôt refuse.
- **Décision** : `PlayerTurn` porte un champ optionnel `fiche_pending_mines` (vide par défaut et hors de
  `complet/1`), lu sur l'instantané par la même fonction que le dépôt (`turns._own_pending_mines`) ; la page du
  brouillon et la page de dépôt le passent à `render_draft` (paramètre optionnel), qui le donne à `preview` et à
  `validate`. Donnée propre du joueur, comme sa CAR (NBL-D257) ; rien n'est publié à autrui.
- **Tests** : `test_partie_complete_revue.DraftPendingMinesTests`.

## NBL-D322 — Pillages de S1 : pillage tiré par défaut et oracle des pillages (acceptée le 20 décembre 2026)

- **Constat** : jusqu'à l'option `--pillages` (NBL-D315), aucune mesure de `complet/1` ne contenait un pillage
  valide ; les trois défauts de NBL-D319 à NBL-D321 dataient du lot S1-a.
- **Décision** (`tests/partie_complete_mesure.py` seulement) : le pillage d'un monde possédé est tiré par défaut,
  pour toutes les classes ; `--sans-pillages` rend les tirages antérieurs (mesures des § 5.8.1 à 5.8.10, graines 201
  à 603) ; `--pillages` reste accepté, sans effet. `gardes_mesure.py complet`, qui tire les ordres du même
  générateur, mesure donc aussi les pillages ; ses autres familles ne changent pas.
- **Oracle** (`oracle_pillages`, compté dans `ORACLE_POINTS`) : points de chaque pillage recalculés depuis les seuls
  évènements publiés et les cadres du résultat, sans les fonctions du moteur (rang du pillage du monde, barème du
  Pirate, −40 aux autres classes, motif `pillages` publié seulement s'il n'est pas nul) ; perte (un tiers, D16 ;
  nulle sur un monde robotisé), population, rang et délai du monde après « 16 » ; convertis restants quand seule la
  conversion du poids 15 touche les convertis du monde au tour. *Rédaction corrigée par la troisième revue* : le
  rang n'était pas recalculé, il était lu du cadre du résultat qui précède « 16 » (rang de ce cadre plus un) ; un
  rang falsifié dans ce cadre passait l'oracle. Depuis NBL-D325, l'oracle prend le rang à l'instantané (premier rang
  sur un monde bombé au tour) ; la population d'avant le pillage reste celle du cadre qui précède « 16 ». Compteurs par famille : `pillage:ordinaire`,
  `:robotise`, `:convertis`, `:mine`, `:avance_miniere`, `:bombe`, `:tresor`.
- **Limites** : le nom des mondes (« M_m = nom ») n'est pas tiré par le générateur (NBL-D323 : tests seulement).
- **Tests** : `PlunderReviewTests` (oracle joué à chaque tour des scènes) ; `test_partie_complete.GeneratorSampleTests`
  joue désormais des pillages.

## NBL-D323 — Pillages de S1, cas voisin : nom d'un monde dont l'avance minière attend (acceptée le 20 décembre 2026 ; **remplacée par NBL-D333** le 23 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D333.**

- **Sources** : R02 § VIII.1 p. 47 (poids 16, « Pillages et nommages des mondes »), § VI.6.2 pp. 33–35 ; NBL-D70,
  NBL-D294, NBL-D307, NBL-D321 ; PC32.
- **Défaut** (cherché à côté du défaut 1, même site, même levée) : un monde nommé (`NamedWorld`, « monde ordinaire
  non minier ») n'a pas de mine dans les tranches. Nommer son monde dont une avance minière attend, ou mettre en
  valeur (MEVA CM) un monde nommé, était accepté, puis le lot levait seul `avance_miniere_meva_hors_tranche`. Le
  générateur ne tire pas de nom : jamais mesuré.
- **Décision** (`_complete_guard.named_mine_diagnostics`, `complet/1` seulement) : refus au dépôt, code nouveau
  `nom_et_avance_miniere_hors_tranche`, du nom d'un monde propre dont l'avance attend au registre du joueur
  (`own_pending_mines`, NBL-D307), de la MEVA CM d'une flotte en orbite d'un monde publié avec un nom, et, dans un
  même lot, du nom et de la MEVA CM du même monde. Aucune règle n'est inventée : le nom d'une mine relève des formats
  publiés (PC32, lot S3).
- **Limites** : un autre joueur qui nomme son monde au tour même d'une MEVA CM d'un Explorateur reste une
  information cachée.
- **Remplacée** : le propriétaire a décidé le 23 décembre 2026 qu'on peut nommer tout monde qu'on possède, mines
  comprises (NBL-D333). Le refus, son code et ses tests sont retirés.

## NBL-D325 — Troisième revue de S1, M1 : rang et délai `Pi` ancrés à l'instantané (acceptée le 20 décembre 2026)

- **Sources** : R02 § V.2 pp. 22–23, § VI.2 p. 27 (barème du Pirate par rang) ; D16, D17, NBL-D309, NBL-D315,
  NBL-D319, NBL-D321.
- **Défaut** (revue de contrôle, majeur) : le rejeu du pillage (NBL-D315) part du cadre du résultat qui précède
  « 16 », et le rang se lisait de ce même cadre. Rien n'ancrait ce cadre à l'instantané : effacer l'historique d'un
  monde pillé trois fois dans les cadres d'avant « 16 » donnait le premier rang (80 points au lieu de 30) ; ramener à
  1 le délai d'un monde en récupération faisait passer pour appliqué un pillage refusé en vrai. Au cadre final, le
  délai et l'historique se lisaient du résultat : historique effacé sans bombe, rang changé, délai non décrémenté,
  historique inventé sur un monde jamais pillé. Reproductions : `vc.py 11` (scènes R et R'), `vb.py 11 b1 b2 b5`.
- **Vérifié d'abord sur la résolution réelle** (lecture de `coloniser.resolve_turn`, puis sonde sur 1 173 tours réels
  de trois séries du générateur, § 5.8.12) : l'historique de pillage d'un monde ne change qu'à trois étapes. La bombe
  le retire au poids 14 (`_unplundered`, 22 cas). Le pillage l'avance au poids 16 (rang + 1, délai 4 ; 1 888 cas). La
  mise au point baisse de 1 le délai de tout monde pillé qui n'est pas pillé au tour, plancher 0 (5 507 cas). Les
  changements de type le gardent : mine prise à l'émigration du poids 5 ou prise ou neutralisée à l'étape de
  capture (`_start_mine_possession`, `_remove_mine_possession` : 159 cas), mine ouverte à la mise au point sur un
  monde pillé (NBL-D321, 45 cas), nom du poids 16 (`PlunderedNamedWorld`, lu dans le code : le générateur ne tire
  pas de nom), don d'un monde. Ni capture, ni
  conversion, ni neutralisation, ni tir, ni attaque de robots ne le touchent.
- **Décision** (`_checkpoint._complete_anchor_fault`, `complet/1` seulement) : dans tout cadre, l'historique d'un
  monde est celui de l'instantané, corrigé de ces trois seules étapes : absent à partir du cadre « 14 » sur un monde
  bombé ; rang suivant (1 sans historique) et délai 4 à partir du cadre « 16 » sur un monde qui porte un
  `pillage_monde` (évènement lui-même rejoué, NBL-D315) ; au cadre final, délai baissé de 1 (plancher 0) sur tout
  autre monde pillé. Il s'ensuit : rang et délai attendus, aucun historique inventé, aucun historique effacé hors de
  la bombe. La suite des cadres est fixée (`_COMPLETE_FRAMES` : elle ne dépend que du profil) ; un cadre ajouté,
  retiré ou renommé est refusé, ce dont dépendent les règles par cadre de cette décision et de NBL-D326.
- **Oracle** (`partie_complete_mesure.oracle_pillages`) : le rang d'un pillage est pris à l'instantané (premier rang
  sur un monde bombé au tour), et non plus au cadre du résultat qui précède « 16 » (rédaction de NBL-D322 corrigée).
- **Limites** : le propriétaire du monde au cadre qui précède « 16 », dont dépend le refus
  `pillage_monde_non_possede`, reste lu du résultat (NBL-D328).
- **Tests** : `AnchorReviewTests` (`test_rang_ancre_a_l_instantane`, `test_pillage_d_un_monde_en_recuperation`,
  `test_delai_decremente_a_la_mise_au_point`, `test_suite_des_cadres`).

## NBL-D326 — Troisième revue de S1, M3 : stock de MP des mondes et cargaison de MP des flottes suivis de cadre en cadre (acceptée le 20 décembre 2026)

- **Sources** : R02 § V.3 pp. 23–24 et § VIII.1 pp. 46–47 (poids 8, 9 et 13), § III.1.6 p. 8 (extraction) ; D10, D17,
  D19, NBL-D56, NBL-D162, NBL-D300, NBL-D315.
- **Défaut** (revue de contrôle, majeur) : `_valid_complete_cargo_flows` ne rejouait les chargements que si le lot
  gelé en portait (`if loads:`), et `_valid_result_mp_loads` rendait la main dès qu'aucun ordre de chargement
  n'existait. Avec un ordre, seule la flotte de l'ordre était comparée. Une cargaison de MP s'inventait donc sans
  évènement, sur une flotte sans ordre, à partir de tout cadre ou au seul cadre final, au-delà même de la place de la
  flotte ; le stock d'un monde se gonflait au cadre final. Reproductions : `vc.py 11` (scène L), `vb.py 11 c1`.
- **Vérifié d'abord sur la résolution réelle** (même lecture, même sonde) : la cargaison de MP d'une flotte ne monte
  qu'au poids 13 (`chargement_mp`, 2 106 cas) ; elle baisse au poids 2 (sondage, D10 : 303 cas), au poids 8
  (livraisons, 1 441), au poids 9 (PC, 101), au poids 14 (combat, embuscade, trou noir : 4), au piratage et au cadeau
  (excédent sur la capacité du nouveau propriétaire, D19). Le stock d'un monde ne monte qu'au poids 8 (1 403 cas) et
  à la mise au point (extraction, 1 089) ; il baisse aux poids 3 (constructions, recherches : 2 238), 4 (plafond :
  492), 5 (émigrations : 612), 6 (industries : 57), 13 (chargements : 1 821) et 14 (bombe : 85). Aucune flotte n'est
  créée ni retirée pendant un tour ; la mise au point ne change aucune flotte.
- **Décision** (`_checkpoint._complete_anchor_fault`, `complet/1` seulement), du cadre « initialisation », comparé à
  l'instantané, au cadre final, chaque cadre comparé au précédent :
  - *flottes* : chaque cadre porte les flottes de l'instantané ; la cargaison de MP monte au cadre « 13 » seulement,
    de la somme des `chargement_mp` de la flotte, et rien d'autre de la flotte ne change à ce cadre, **même sans ordre
    de chargement** ; elle baisse au cadre « 2 » de son `perte_mp_sondage`, au cadre « 9 » de ses `dechargement_pc`,
    aux cadres « piratage » et « 17 » de l'excédent sur la capacité du Pirate ou du destinataire
    (`cargaison − max(0, cargaison − (VC + VT × CAR))`, fiches du résultat) si elle est piratée ou donnée ; elle peut
    baisser aux cadres « 8 » (montant exact par NBL-D315) et « 14 » ; elle ne change dans aucun autre cadre. La mise au
    point ne change aucune flotte : la cargaison finale est celle du cadre « 17 » ;
  - *mondes* : le stock monte au cadre « 8 » seulement (montant exact par NBL-D315) et au cadre final, de la somme des
    `extraction_mp` du monde, qui doit alors être une mine, extraire au plus sa capacité finale, n'être pas pillée au
    tour et n'avoir pas eu un délai `Pi` supérieur à 1 (D17) ; il baisse au cadre « 13 » de la somme des
    `chargement_mp` pris sur lui ; au cadre « 14 » il tombe à zéro sur un monde bombé et ne change pas ailleurs ; il
    peut baisser aux cadres « 3 » à « 6 » ; il ne change dans aucun autre cadre ;
  - les `chargement_mp`, `perte_mp_sondage`, `dechargement_pc` et `extraction_mp` portent une quantité entière
    positive et la phase de leur étape.
- **Reste lu du résultat, précisément** : (1) le montant des baisses de stock des cadres « 3 » à « 6 » (coût des
  constructions, des recherches, du plafond, des émigrations et des industries : une baisse peut être gonflée, pas
  réduite au-dessous de zéro ni changée en hausse) ; (2) la baisse de cargaison du cadre « 14 » (combat non recalculé,
  NBL-D226) ; (3) les `perte_mp_sondage`, `dechargement_pc` et `extraction_mp` eux-mêmes : les cadres leur sont liés,
  mais l'évènement n'est pas recalculé depuis le lot gelé (une extraction peut être réduite, ou gonflée jusqu'à la
  capacité finale de la mine ; un `dechargement_pc` inventé retire des MP à une flotte).
- **Tests** : `AnchorReviewTests` (`test_chargement_de_mp_invente_sans_ordre`, trois lots, 14 contrefaçons chacun ;
  `test_cargaison_et_stock_avec_un_chargement_reel` ; `test_cargaison_d_une_flotte_piratee`).

## NBL-D327 — Troisième revue de S1, M2 : population d'un monde dont le seul ordre touchant est un pillage (acceptée le 20 décembre 2026)

- **Sources** : D16 (perte d'un tiers) ; NBL-D312, NBL-D315, NBL-D316, NBL-D320.
- **Défaut** (revue de contrôle, majeur) : NBL-D316 rangeait le pillage parmi les ordres qui « touchent » un monde.
  La population d'un monde pillé se lisait alors du résultat dans tous les cadres : décalée d'un montant constant
  avant et après le pillage, ou changée au seul cadre d'ouverture, elle était reprise. Reproduction : `vb.py 11 d4`.
- **Décision** (`_checkpoint._complete_touched_worlds` et `_valid_complete_final_frame`, `complet/1` seulement) : le
  pillage ne « touche » plus. Un monde qu'aucun autre ordre ne touche garde sa population d'ouverture, moins la
  mortalité de surpopulation publiée, jusqu'au cadre « capture » ; du cadre « 16 » à la mise au point, cette
  population moins la perte du `pillage_monde`, elle-même rejouée (NBL-D315 ; nulle sur un monde robotisé, NBL-D320).
  Le cadre final suit par la croissance (NBL-D312 : nulle sur un monde pillé au tour).
- **Sans faux refus** : la règle étend celle des mondes non touchés (NBL-D316), mesurée sans faux refus depuis le
  § 5.8.10, de la seule perte que le poids 16 retire (`new.population == old.population − perte`, déjà contrôlé).
- **Limite gardée** : un monde pillé *et* touché par un autre ordre du lot reste dans la limite de NBL-D328.
- **Tests** : `AnchorReviewTests.test_population_du_monde_pille` (10 contrefaçons) ;
  `CheckpointReviewTests.test_mondes_touches_par_effet` (liste corrigée).

## NBL-D328 — Troisième revue de S1 : le point de reprise n'est pas un rejeu complet du tour (acceptée le 20 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- **Sources** : NBL-D226, NBL-D309 à NBL-D312, NBL-D315, NBL-D316, NBL-D324 à NBL-D327.
- **Constat** : la reprise de `complet/1` ne rejoue pas le tour. Elle recalcule ou rejoue des étapes, chacune à partir
  d'un cadre du résultat, et borne le reste. Trois revues ont chacune trouvé des contrefaçons acceptées dans ce qui
  n'était pas encore recoupé ; chaque correction ferme une famille, aucune ne ferme la classe. Des rédactions
  antérieures le laissaient mal voir (« un pillage ne se lit plus des issues du résultat », « rangs recalculés »,
  « la reprise refuse un monde bombé qui garde son historique ») : corrigées.
- **Limite générale** : un résultat stocké peut différer de la résolution réelle sur tout ce que la liste ci-dessous
  nomme, et être repris. Reste lu du résultat :
  1. *monde touché par un ordre* (robots construits ou transformés, émigration, déchargement ou chargement de
     populations, tir sur les populations, attaque de robots, bombe) : sa population dans tous les cadres qui
     précèdent la mise au point, hors des étapes recalculées ; l'arrivée ou le départ d'une émigration y est
     falsifiable (`vb.py 11 d3` : 7 contrefaçons acceptées) ;
  2. *industries* de tout monde, entre l'ouverture et l'ouverture plus les industries du lot : une industrie
     construite retirée avec son motif, une industrie refusée au budget ajoutée (`vb.py 11 d1` : 3 acceptées) ;
  3. *MP* : montant des baisses de stock des cadres « 3 » à « 6 », baisse de cargaison du cadre « 14 »,
     `perte_mp_sondage`, `dechargement_pc` et `extraction_mp` (NBL-D326) ;
  4. *combat du poids 14* : non recalculé hors des tirs publiés (NBL-D226, NBL-D311) ;
  5. *mise au point* : croissance retirée sans tirage, mortalité de surpopulation lue de son évènement, activité
     (blocage) et mine (capacité, compteur) de l'état final non refaites (NBL-D312) ;
  6. *cadre de départ de chaque rejeu* (déchargements : cadre qui précède « 8 » ; chargements : dernier cadre « 12 » ;
     pillages : cadre qui précède « 16 » ; piratage : cadre qui précède « piratage ») pour tout ce que les points 1 à
     5 laissent libre, dont le propriétaire d'un monde au moment du pillage.
  Cette liste réunit ce que les revues ont établi ; elle n'est pas donnée pour complète. Seul un rejeu complet la
  ferme : c'est la vérification de NBL-D329, hors de la reprise.
- **Suite donnée au lot S2, bloc 0** : la proposition d'origine (rejeu complet par `resolve_turn` *à la reprise*) est
  **écartée**. `docs/reprise-durable.md` interdit tout calcul du moteur sur un tour déjà commité, et
  `FinaleDurableTests.test_cycle_planifie_du_dernier_tour` fixe cette interdiction. Le rejeu devient une vérification
  explicite, hors reprise (NBL-D329). La limite ci-dessus reste donc vraie à la réouverture : les contrôles par étape
  sont gardés, et la vérification détecte ce qu'ils laissent passer (NBL-D331).
- **Non retenu dans ce lot** : égalité exacte des industries et de la population d'un monde touché. Elle demande de
  refaire l'émigration, les déchargements et le budget, soit le rejeu lui-même ; une borne plus étroite posée à la
  main risquait un faux refus, contre l'exigence du lot.
- **Note du réviseur sur NBL-D321, à traiter au lot S3** (formats publiés, PC32) : affichage et points de capacité
  d'une mine pendant le blocage par pillage. État constaté dans le code, non modifié ici : pendant la récupération,
  l'extraction est bloquée tant que le délai dépasse 1 à l'entrée de la mise au point ; le motif `capacite_miniere`
  de l'Empereur ne compte que les mondes dont le délai final est nul (D17) ; le rapport affiche « Capacité minière
  acquise » tant que le délai publié est positif. Avec NBL-D321, une mine peut s'ouvrir ou franchir un palier sur un
  monde pillé pendant ce blocage : ce que le rapport montre alors au propriétaire et ce que l'Empereur marque sont à
  arrêter avec les formats de S3.
- **Tests** : `AnchorReviewTests.test_limite_connue_monde_touche_par_une_emigration` fixe les points 1 et 2 : deux
  contrefaçons acceptées à la reprise, toutes deux détectées par la vérification (NBL-D329).

## NBL-D331 — Lot S2, bloc 0 : ce que voient la reprise et la vérification (acceptée le 23 décembre 2026)

> **Modifiée par NBL-D340** : la réouverture ne refait plus les contrôles par étape. Tout résultat bien formé est repris ; seule
> la vérification trouve un écart aux règles.

- **Sources** : NBL-D186, NBL-D190, NBL-D328 à NBL-D330.
- **Falsifiable à la réouverture, détecté par la vérification** : tout écart du résultat stocké que les contrôles par
  étape laissent passer, soit la liste de NBL-D328 (population d'un monde touché, industries dans leurs bornes,
  montants de MP, combat du poids 14, mise au point) et l'ordre des mondes et des flottes d'un cadre.
- **Vu par ni l'une ni l'autre** :
  1. l'instantané du premier tour tant que ce tour est ouvert ; une fois gelé, l'empreinte du lot refuse qu'on le
     change seul ;
  2. une chaîne refaite : instantané, dépôt, échéance ou graine changés, puis gel, résultats, rapports et instantanés
     recalculés jusqu'au dernier tour ;
  3. un fichier amputé de ses derniers tours, ou de ses premiers si les rapports initiaux sont remplacés ;
  4. dans un rapport publié, ce que NBL-D186 ne recoupe pas : score, issues, noms, souvenirs. Ni la reprise ni la
     vérification ne reprojettent un rapport ;
  5. les dépôts du tour encore ouvert, les comptes, les horodatages et le motif d'un accord ;
  6. hors de `complet/1`, un instantané N+1 falsifié avant le gel du tour N+1 (NBL-D330).
  Les points 1, 2, 3 (derniers tours), 4 (score) et 6 sont exécutés par des tests ; le reste est déduit du code. Seule une preuve gardée hors du
  fichier (copie, empreinte conservée ailleurs) les fermerait ; aucune n'est proposée ici.
- **Générateur** : `--reprise` vérifie chaque tour repris, puis chaque partie finie, installée dans un fichier SQLite et
  rouverte. `--contrefacons` compte à part `refusee` (reprise), `verification_seule` et `ACCEPTEE` (ni l'une ni l'autre),
  avec deux familles nouvelles : `limite:` (NBL-D328) et `instantane:` (NBL-D330).
- **Tests** : `CompleteGameTests.test_limites_communes` ; `test_partie_complete_garde.CheckpointTests` ;
  `test_partie_complete.GeneratorSampleTests`. Mesures : `docs/partie-complete.md` § 5.9.

## NBL-D332 — Lot S2, bloc 0 : faux refus d'un monde entièrement converti sous un allié en guerre (acceptée le 23 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- **Sources** : R02 § VI.4.2 p. 30 et § VII.4 p. 44 ; NBL-D48 (un monde entièrement converti passe à sa Foi, quelles que
  soient les flottes en guerre) ; NBL-D175, NBL-D218 (on ne prend pas le monde d'un allié déclaré).
- **Défaut** (antérieur au lot, reproduit à 56d9a98) : `_valid_allied_captures` exigeait qu'un monde non protégé où seuls
  des alliés déclarés sont en guerre garde son propriétaire, même si la conversion le donne à sa Foi. La reprise refusait
  alors une partie réelle. Dans une partie durable, le résultat n'aurait pas pu être commité et le tour serait resté
  bloqué (déduit du code : `_payload` refuse un état non restaurable). Trouvé avec la graine 1001 : partie 52, tour 13 ; le propriétaire charge 12 habitants et laisse un seul
  converti.
- **Décision** (`complet/1`, seul profil à réunir convertis et alliances) : la règle ne s'applique pas à un monde que le
  registre final donne entièrement converti à une Foi, qui en est propriétaire au cadre « capture » par une
  `capture_conversion`. Ce registre est déjà recalculé (`_valid_result_converts`). Le moteur ne change pas.
- **Tests** : `ConvertedAlliedWorldTests` : monde entièrement converti repris, le même sans son évènement refusé ; monde
  partiellement converti gardé, sa prise inventée refusée.
