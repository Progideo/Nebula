# Partie complète : profil `complet/1` (7 classes, XL)

Source : [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
(NBL-D01). Les numéros de page sont les numéros imprimés. Ce document est un plan : il ne décrit aucun code
écrit et n’autorise ni implémentation, ni déploiement, ni ouverture de partie (AGENTS.md). Il part de `main` à
`289413f` (lot Q). Le lot Q a traité les blocs A à F de
l’inventaire d’avant le profil 7 classes (`inventaire-avant-7-classes.md`, fichiers du projet, hors dépôt) (points Q1 à
Q42, [NBL-D217 à NBL-D267](../decisions/README.md)). Ce plan ne les reprend pas. Il reprend leurs limites restantes et les
points reportés R1 à R11 de cet inventaire, que seul un profil réunissant les classes peut traiter.

La méthode suit celle du [Missionnaire](missionnaire.md) et du [Robotron](robotron.md) : un profil
`Profile(slice=...)` nouveau, des prédicats `*_supported` dans `src/nebula/coloniser.py`, et aucune règle changée
dans les profils existants. La consigne de lots est la suivante : peu de lots, chacun gros et regroupant
plusieurs fonctionnalités, une seule revue indépendante par lot, des simulations massives à la fin de chaque gros
bloc, un seul lot de développement à la fois. Chaque arbitrage porte une recommandation, à retenir sans nouvelle
question au propriétaire du projet, selon sa consigne.

> **Plan simplifié (23 décembre 2026).** Les lots S2 à S4 du § 5 sont remplacés par trois étapes, validées par le
> propriétaire : un moteur qui ne se bloque plus (NBL-D338 à NBL-D340), une partie accessible en ligne (connexion,
> courriels, hébergement, lancement), puis une partie fictive et une vraie partie de 7 à 9 joueurs. Les règles restantes
> de S2 et S3 s'écrivent ensuite, selon les cas rencontrés. Ne s'appliquent plus : l'identité à l'octet des anciens
> profils (§ 5.1, 5.3, 5.5), PC2 et les contrôles de falsification de la reprise. Les anciens profils ne sont plus modifiés.

## Sources

| Passage | Contenu attesté utile au profil |
| --- | --- |
| § I p. 5 | Sept classes ; « Les 7 classes de personnages ne gagnent pas leurs points de la même façon, ce qui peut permettre des alliances ». |
| § II pp. 5–6, § VIII p. 48 | Tour final : moyenne des choix, entre 10 et 30 sauf annonce ; secret jusqu’à la fin ; trois choix (classe, pseudonyme, tour final) ; « est déclaré vainqueur le joueur qui possède le plus de points à la fin du dernier tour ». |
| § III.1.2 p. 6, § III.2 p. 9, § III.3 p. 9 | Connexions de 1 à 8 ; un monde de départ par joueur, exemple `Md_127 [I=30]=1 [P=50(100)]=1 MP=30(+2)` ; trous noirs inconnus sauf de l’Explorateur. |
| § III.6 pp. 11–13 | Trésor le plus recherché de chaque classe (p. 12), trésors maudits, trésors spéciaux, bonus finaux (p. 13). |
| § IV.2 pp. 14–15 | Émigration de N, C, P, R ; « c’est le propriétaire des convertis qui capture le monde » ; émigrants vers un trou noir perdus. |
| § IV.4 pp. 18–20 | Espionnage : statistiques à ±10 %, classement ; exemple à 16 joueurs (« 16:453 », p. 19). |
| § IV.6 p. 21 | Dépassement de la limite de population de 10 au plus par émigration ou déchargement ; mortalité au prorata N / C. |
| § V.3 pp. 23–24 | Cargaison mixte `[2,7N,3C,2R]` ; déchargement d’humains sur un monde robotisé : « Il en va de même ». |
| § VI.1 à VI.7 pp. 27–36 | Points de chaque classe ; −1 par population détruite (convertie ou non) pour l’Empereur, le Pirate, l’Antiquaire, l’Explorateur (p. 33) et le Marchand ; règles du Missionnaire (p. 29) et du Robotron (p. 31). |
| § VI.2.1 pp. 27–28 | Pillage : prorata N / C ; robots épargnés ; monde devenu entièrement converti par le pillage non pris ; « PI » permet le pillage d’un monde converti. |
| § VII.1.1 p. 36 | VI et VP tirent sur une flotte ; VP sur les convertis ou les non-convertis. |
| § VII.1.4 p. 39 | Bombe : −100 points pour tout non-Robotron, « La seule exception à cette règle est le missionnaire en Jihad » ; trésors conservés. |
| § VII.1.5 pp. 39–40, § VII.2 p. 41 | Embuscade ; le joueur neutre « fera des embuscades avec ses vaisseaux ». |
| § VII.3 pp. 41–44 | Déclarations : alliés (p. 42), CP/DP (p. 42), paix et conversion chez un allié (p. 43), `Z` et `Z m` (p. 43), cadeaux (pp. 43–44). |
| § VII.4 pp. 44–45 | Conditions de capture, y compris robots et conversion. |
| § VIII pp. 45–47 | Poids, exclusivité des ordres d’une flotte, étapes automatiques, décompte des points de déconversion des marchands (p. 46). |
| Annexe pp. 48–53 | Liste exhaustive des ordres, dont `VI M_m * F_f`, `VP M_m * F_f`, `VP M_m * N`, `VP M_m * C` (p. 51), `Z` (p. 49), `M_m C x E y` (p. 49). |

Décisions de référence : [NBL-D01 à NBL-D267](../decisions/README.md) ; [référence de jeu 2002](../regles/reference-jeu-2002.md) (A1 à
A11) ; [couverture](couverture-classique.md) ; [conditions d’achèvement](plan-achevement.md) ;
[parité dépôt-résolution](parite-depot-resolution.md) (lot Q, blocs A à F).

## 1. Cartographie des chaînes de profils

### 1.1 Les quatre chaînes

Chaque profil active un ensemble de prédicats chaînés (`p == X or suivant(p)`). Un script de lecture (hors dépôt,
`/tmp/carto/m.py`, qui évalue les 119 prédicats `*_supported(profile)` et `action_supported` sur chaque profil)
donne la carte suivante. Les quatre têtes réunies couvrent les 119 prédicats et les 79 actions du moteur. Aucun
prédicat ni aucune action n’est hors de toutes les chaînes.

| Chaîne | Tête | Maillons (dans l’ordre) | Classes admises | Profils lançables | Prédicats vrais / 119 | Actions / 79 |
| --- | --- | --- | --- | --- | --- | --- |
| Principale | `alliances/1` | `construction-vc/1` … `trajet-ordinaire/1` → `logistique-mp/1` … `mines-conventions/1` → `flottes-videes/1` → `embuscade-orbite/1` → `annulation-embuscade/1` → `tirs-protections-mixtes/1` → `nommage-mondes/1` → `mines-population-locale/1` → trous noirs → `marchand-*` → `capture-enveloppes/1` → `sondage-protections/1` → pillage, piratage, noms, cadeaux, neutres, ALI → `tresors-*` → MP → `alliances/1` | Empereur, Antiquaire, Marchand (depuis `marchand-livraisons/1`), Pirate (depuis `piratage-automatique/1`) | v1 (`fin-pilote-sans-tresors/1`, 11 prédicats), v6 (`pilote-ordinaire/6`, 48), v7 (`pilote-ordinaire/7`, 51), `tresors-web/1` (80), `tresors-traversee-trou-noir/1`, `chargements-mp-concurrents/1`, `rapport-chargements-mp/1` (87) | 88 | 51 |
| Missionnaire | `missionnaire-tirs/1` | `missionnaire-possession/1`, `-convertis/1` (sur `trajet-ordinaire/1`), puis `-conversion/1` **rebasé** sur `mines-conventions/1`, `-emigration/1`, `-deconversion/1`, `-penalites/1`, `-jihad/1`, `missionnaire-cargaison/1` (C5), `missionnaire-tirs/1` | Empereur, Antiquaire, Missionnaire | aucun | 50 | 44 |
| Robotron | `robotron-tirs/1` | `robotron-destructions/1` (sur `trajet-ordinaire/1`), puis `robotron-combat/1` **rebasé** sur `mines-conventions/1` (garde NBL-D70), `-robots/1`, `-construction/1`, `-attaque/1`, `-emigration/1`, `-bombe/1`, `cargaison-populations/1` à `/3` (C1 à C4), `robotron-cargaison/1` (R8), `robotron-tirs/1` (R9) | Empereur, Antiquaire, Robotron | aucun | 54 | 51 |
| Explorateur | `explorateur-meva-mines/1` | `explorateur-decouvertes/1` (sur `trajet-ordinaire/1`), `-meva/1`, `-meva-mines/1` (mines ordinaires) | Empereur, Antiquaire, Explorateur | aucun | 17 | 14 |

`alliances/1` n’est pas proposé par `examples/recette_multirole.py`, mais il porte toute la chaîne principale.

### 1.2 Où les chaînes se rejoignent

- **Ancêtre commun des chaînes principale, Missionnaire et Robotron** : `mines-conventions/1` (M3 et R2 s’y
  rebasent). Au-dessus, rien n’est partagé : la chaîne principale continue par les embuscades, la chaîne du
  Missionnaire par la conversion, celle du Robotron par la garde et les robots.
- **Explorateur** : il ne rejoint les autres qu’à `trajet-ordinaire/1` et aux mines ordinaires. Sa chaîne n’a ni
  posture, ni capture, ni recherche, ni logistique de MP, ni industrie, ni radar (102 prédicats manquants).
- **Cargaison de populations** : la mécanique C1 et C2 (`population_cargo_supported`) est vraie dans les chaînes du
  Robotron et du Missionnaire. Les droits CP/DP (C3) et la prise d’un monde vide (C4) ne le sont que dans celle du
  Robotron ; les convertis à bord (C5) seulement dans celle du Missionnaire.
- **Tirs sur un monde** (`world_fire_supported`) : vrais dans les deux têtes, R9 et « Martyrs ». Les martyrs
  (`world_fire_martyrs_supported`) n’existent que dans la chaîne du Missionnaire.

### 1.3 Divergences et exclusions

| Divergence | Effet | Source |
| --- | --- | --- |
| Convertis et robots jamais réunis | Aucun profil n’a à la fois `converts` et l’émigration de robots ; un test le vérifie (`Q15ConvertsTests.test_no_profile_has_both_converts_and_robots`). `_robot_meetings` lève toujours si des convertis arrivent avec des robots. | NBL-D235 (Q15) |
| Admission des classes | `_check_snapshot` admet l’Empereur et l’Antiquaire partout, les autres classes chaîne par chaîne. Les points des tirs sur un monde, des robots déchargés et des cargaisons détruites lèvent pour toute autre classe (`populations_tuees_par_tir_hors_tranche`, `industries_detruites_par_tir_hors_tranche`, `populations_tuees_par_robots_decharges_hors_tranche`). | `coloniser.py` l. 2154, l. 5690–5712 ; NBL-D116, NBL-D142, NBL-D150 |
| Embuscades de flotte | Absentes des chaînes du Missionnaire et du Robotron (NBL-D71) : la flotte du Robotron n’embusque ni n’est embusquée. Seules les protections y embusquent (NBL-D244). | NBL-D71, NBL-D244 |
| Trajets croisés (lots K à O) | Absents de la chaîne du Missionnaire et de celle de l’Explorateur (`crossed_routes_supported`). | NBL-D208 ; inventaire R10 |
| Trous noirs | Ni émigration ni traversée dans les chaînes du Missionnaire, du Robotron et de l’Explorateur. Mesuré : une galaxie XL à 10 trous noirs, profil `robotron-tirs/1`, lève `traversee_trou_noir_hors_tranche` dès le tour 2 sur un lot accepté (trou noir non connu, information cachée). | § 4 ci-dessous |
| Régime du dépôt | La garde NBL-D70 (`combat_guard`, invariant « un lot accepté ne lève pas seul ») ne vaut que dans la chaîne du Robotron (`robotron_combat_supported`). La chaîne principale et celle du Missionnaire ont les refus du dépôt ordinaire (P6, bloc E). | NBL-D70, NBL-D250 |
| Main-d’œuvre minière D13 | Native dans la chaîne principale et celle du Missionnaire (`local_mining_workforce_supported`) ; reprise à la mise au point seulement dans celle du Robotron (NBL-D89). | NBL-D13, NBL-D89 |
| Fin de partie | `terminal_turn_supported` est faux dans les chaînes du Missionnaire, du Robotron et de l’Explorateur : le tour final lève `fin_de_partie`. | `coloniser.py` l. 1305, `_check_snapshot` |
| Alliances | Seulement dans `alliances/1` ; « les alliances dans les familles Missionnaire (conversion, Jihad), Robotron et trésors » sont hors tranche. | NBL-D178 ; inventaire R8 |
| Trésors | Seulement dans la chaîne principale ; la croix sacrée, la machine noire et l’arche perdue sont au catalogue (`treasure_scores`), sans profil où leur classe joue. | `docs/robotron.md` (Trésor recherché) |
| MEVA | Seulement dans la chaîne de l’Explorateur (`explorer_meva_supported`), sans combat ni cadeau. | inventaire R2, R3 |
| Registre d’exploration | Trois types exclusifs (`ExplorationLedger`, `MevaLedger`, `MevaMinesLedger`) selon le maillon. | `Snapshot.exploration` |

### 1.4 Conséquence pour `complet/1`

L’union est possible structurellement : les champs de l’instantané (`converts`, `jihad`, `robots`, `bombs`,
`population_cargo`, `convert_cargo`, `robot_cargo`, `treasures`, `exploration`, `alliance_grants`, droits)
coexistent déjà dans `Snapshot`, et `local_pilot.provision_pilot` les amorce prédicat par prédicat. Le travail
réel porte sur trois points :

1. les **branches de code** qui supposent qu’une seule chaîne est active (109 appels aux prédicats de classe hors
   de la définition des prédicats, et 69 négations `not *_supported`) ;
2. les **94 codes `UnsupportedScenario`** statiques du moteur, à classer : structurels (disparaissent),
   interactions à résoudre, ou information cachée gardée au dépôt ;
3. les **règles croisées** que R02 donne et qu’aucun profil n’a jamais réunies (§ 2).

## 2. Interactions entre classes jamais réunies

Colonne « État » : *ouvert* = lève ou n’existe dans aucun profil ; *écrit* = règle décidée, non codée ;
*codé ailleurs* = codé dans une chaîne, à étendre. La colonne « Arbitrage » renvoie aux recommandations PCn du § 5.

### 2.1 Robots, Foi et Jihad

| Id | Interaction | R02 | Décision existante | État | Arbitrage |
| --- | --- | --- | --- | --- | --- |
| I1 | Convertis arrivés au poids 5 avec des robots d’autres joueurs (Q15) | § IV.2 p. 15 (« tous les types de populations ») ; § VIII.1 p. 46 | NBL-D235 (règle écrite : populations d’abord, puis robots ; pertes N / C au prorata de NBL-D53 ; martyrs) | **codé (NBL-D334)** | PC10 |
| I2 | Attaque de robots, « E x R » ou « D x R » sur un monde peuplé de convertis | § VI.5.1 p. 31 ; § VI.4 p. 29 (martyr) | NBL-D82 à NBL-D84 (sans convertis), NBL-D235 (arrivées), NBL-D180 (martyrs d’un tir) | **codé (NBL-D334)** | PC10 |
| I3 | Conversion sur un monde robotisé ; VC en guerre d’un Missionnaire en orbite d’un tel monde | § III.1.5 pp. 7–8 ; § VI.4.2 p. 30 (« population n’ayant pas encore trouvé la Foi ») | aucune | **codé (NBL-D335)** | PC11 |
| I4 | Jihad contre un Robotron, ou contre le propriétaire de mondes robotisés : +4 en ATT, points des robots détruits | § VI.4 p. 29 ; § VI.4.1 pp. 29–30 | NBL-D63 / NBL-D217 (+4 contre la seule cible), NBL-D64, NBL-D181 ; NBL-D150 (aucun point pour un robot) | ouvert | PC12 |
| I5 | Missionnaire propriétaire de robots (cadeau, capture) qui tue des humains par « E x R » ou « D x R » ; Marchand, Pirate, Explorateur dans le même cas (inventaire R9) | § VI.4 p. 29 ; § VI.2, VI.6, VI.7 (−1 par population) | NBL-D219 (Empereur et Antiquaire : −1), NBL-D142 | **codé (NBL-D334)** | PC6, PC12 |
| I6 | Bombe sur un monde peuplé de convertis : martyrs, points du largueur | § VII.1.4 p. 39 ; § VI.4 p. 29 | NBL-D98, NBL-D99 (sans convertis) | **codé (NBL-D336)** | PC6, PC10 |
| I7 | Bombe du Missionnaire en Jihad (sans pénalité de 100 points) | § VI.4 p. 29 (« Larguer la bombe sur un des mondes de cet ennemi ne lui fait plus perdre de points ») ; § VII.1.4 p. 39 | NBL-D66 (hors tranche) | **codé (NBL-D274, NBL-D336)** | PC7 |
| I8 | Cargaison mixte N, C et R sur une même flotte ; partage d’une perte de combat | § V.3 p. 23 (`[2,7N,3C,2R]`) | NBL-D115, NBL-D134 (N / C), NBL-D139 (N / R), NBL-D342 | tranché | PC13 |
| I9 | Plusieurs Foi sur le monde visé par un tir sur les populations | § VII.1.1 p. 36 ; § VI.4.2 pp. 30–31 | NBL-D183 (`martyrs_plusieurs_fois_hors_tranche`) | ouvert | PC14 |
| I10 | Tir sélectif des VP sur les convertis ou les non-convertis | § III.5.1 p. 10 ; § VI.4.2 p. 30 ; § VII.1.1 p. 36 ; annexe p. 51 | NBL-D61 (hors tranche) | ouvert (ordre absent du moteur) | PC15 |

### 2.2 Explorateur, Pirate, Marchand

| Id | Interaction | R02 | Décision existante | État | Arbitrage |
| --- | --- | --- | --- | --- | --- |
| I11 | Explorateur en guerre : postures, captures, combat ; −1 par population détruite (inventaire R2) | § VI.6 p. 33 ; § VII.3.4 p. 43 | aucune (chaîne sans posture) | ouvert | PC5 |
| I12 | Explorateur et Pirate : flotte d’Explorateur piratée ; observation et PE de la flotte prise ; MEVA d’une flotte que le piratage prend au même tour | § VI.2.2 p. 28 ; § VI.6.1 p. 33 (« un de ses vaisseaux est présent … à la fin d’un tour ») ; § VIII.1 p. 47 (piratage avant la mise au point) | NBL-D18, NBL-D30, NBL-D32 | ouvert | PC5 |
| I13 | MEVA dans la chaîne principale : flotte chargée qui sacrifie des VC (`cargaison_et_meva_hors_tranche`), MEVA et chargement de trésor au même poids 12, MEVA CM sur un monde pillé en récupération | § VIII.1 p. 46 (poids 12 : « Chargement des trésors et explorations ») ; § VI.2.1 p. 27 ; § VI.6.2 pp. 33–34 | NBL-D17, NBL-D27, NBL-D37, NBL-D40, NBL-D256 (dépôt) | ouvert | PC25 |
| I14 | Cadeau d’un monde après une MEVA CM (inventaire R3) | § VI.6.2 p. 34 (« Lors du cadeau d’un monde, seule la différence de compteur … ») | NBL-D38 | écrit | PC25 |
| I15 | Deux Explorateurs sur un même monde et trajets croisés (inventaire R10) | § VI.6 pp. 33–35 | NBL-D30, NBL-D31, NBL-D32, NBL-D208 | codé ailleurs | PC26 |
| I16 | Points du Marchand pour les PC (+15 par PC qui déconvertit, +1 sinon ; inventaire R1) | § VI.7 p. 35 ; § VIII.1 p. 46 | NBL-D56, NBL-D57 (sans Marchand) | ouvert | PC27 |
| I17 | Pillage d’un monde peuplé de convertis (prorata), d’un monde robotisé (robots épargnés), exception du monde rendu entièrement converti, « PI » donné par le Missionnaire | § VI.2.1 pp. 27–28 ; § VI.4.2 p. 30 | NBL-D16, NBL-D17, NBL-D20 (sans convertis ni robots) | résolu dans `complet/1` (NBL-D319 à NBL-D321, § 5.8.11) ; formats publiés : PC32 | PC23 |
| I18 | Piratage ou cadeau d’une flotte chargée de populations, de convertis, de robots ou d’une bombe (`cargaison_piratage_hors_tranche`, `cargaison_cadeau_hors_tranche`) | § VI.2.2 p. 28 (« avec leur contenu ») ; § VII.3.6 pp. 43–44 | NBL-D19 (excédent de MP), NBL-D341 | tranché ; la bombe d’une flotte prise ou offerte la suit déjà | PC24 |
| I19 | Livraisons du Marchand sur un monde robotisé ou de Foi | § VI.7 p. 35 (« monde industrialisé ne lui appartenant pas ») | NBL-D28, NBL-D29 | ouvert (classes jamais réunies) | sans arbitrage : règle ordinaire |

### 2.3 Trésors, alliances, diplomatie

| Id | Interaction | R02 | Décision existante | État | Arbitrage |
| --- | --- | --- | --- | --- | --- |
| I20 | Trésors et Robotron : monde pris par robots, bombé (trésors conservés), flotte porteuse vidée par une attaque de robots ; machine noire | § III.6 p. 12 ; § VII.1.4 p. 39 ; § VI.5.1 p. 31 | NBL-D27, NBL-D247 ; `tresors-capture-monde/1` (capture ordinaire) | ouvert | PC31 |
| I21 | Trésors et Missionnaire, Explorateur : capture par conversion ou par émigration d’un monde à trésors ; croix sacrée, arche perdue | § III.6 p. 12 ; § VII.4 p. 44 | `tresors-capture-monde/1` (capture ordinaire seulement) | ouvert | PC31 |
| I22 | Alliances dans les familles Missionnaire, Robotron et trésors (inventaire R8) : conversion chez un allié, attaque de robots sur un allié, Jihad envers un allié | § VII.3.1 p. 42 ; § VII.3.4 p. 43 (« si la conversion du monde est totale, le missionnaire capturera le monde bien qu’appartenant à un de ses alliés ») | NBL-D170 à NBL-D178, NBL-D218 | ouvert | PC28 |
| I23 | Alliances et tirs conditionnels des protections (« VI M_m ? F_f ») | § VII.1.3 p. 39 ; § VII.3.1 p. 42 ; annexe p. 51 | NBL-D178 (non raccordé : ordre absent) | ouvert | PC15, PC28 |
| I24 | CP/DP et convertis : « D x C » chez un déchargeur déclaré, « D x C » sur un monde neutre vide (prise par la Foi) | § IV.2 p. 15 ; § V.3 p. 24 ; § VII.3.3 p. 42 | NBL-D135 (lecture écartée, « un lot à part ») | résolu par NBL-D396 | PC29 |
| I25 | Publication du registre des alliances, du passage d’une flotte au joueur croisé (inventaire R5) | § VIII p. 45 (« alliés, ennemis ») ; § VII.1.5 p. 40 (`{F_73 …}`) | NBL-D178, NBL-D206 | ouvert (nouveau format) | PC32 |

### 2.4 Mines, surpopulation, trous noirs

| Id | Interaction | R02 | Décision existante | État | Arbitrage |
| --- | --- | --- | --- | --- | --- |
| I26 | Bombe, tir sur le monde, attaque de robots, émigration de robots, cargaison de populations sur une **mine** | § VII.1.4 p. 39 ; § VI.5.1 ; § V.3 | NBL-D101, NBL-D151, NBL-D83, NBL-D93, NBL-D127 (tous hors tranche) ; NBL-D236 (mine robotisée exclue) | **bombe codée (NBL-D337) ; reste ouvert** | PC18 |
| I27 | Arrivées au-delà de la limite plus 10 (`surpopulation_a_l_arrivee`), surpopulation d’une mine (`surpopulation_et_mine_hors_tranche`) | § IV.6 p. 21 | [limite de population](limite-population.md) (refus du lot entier) | ouvert ; levée résiduelle la plus fréquente du fuzz R9 (19 cas) | PC19 |
| I28 | Émigration de robots ou de convertis vers un trou noir ; traversée d’un trou noir par une flotte chargée de robots, de convertis ou d’une bombe | § IV.2 p. 15 ; § III.3 p. 9 | NBL-D14 ; Q11 (limite de la reprise) | ouvert | PC30 |
| I29 | « D x N » ou « D x C » sur un monde robotisé (`dechargement_sur_monde_robotise_hors_tranche`) | § V.3 p. 24 | NBL-D236 (règle pour l’émigration) | résolu par NBL-D401 | PC22 |

### 2.5 Socle de combat absent

| Id | Interaction | R02 | Décision existante | État | Arbitrage |
| --- | --- | --- | --- | --- | --- |
| I30 | Tirs des VI et des VP sur une flotte, directs ou conditionnels | § VII.1.1 p. 36 ; annexe p. 51 | NBL-D178 ; NBL-D244 (« aucun ordre de tir des VI ou VP n’existe ») | ouvert (ordre absent) | PC15 |
| I31 | `Z` global (toutes les embuscades du déclarant) | § VII.3.5 p. 43 ; annexe p. 49 | NBL-D245 (`Z m` seulement) | ouvert | PC16 |
| I32 | Embuscade du joueur neutre (flottes armées et protections) | § VII.2 p. 41 | lot Q, bloc D (limite) | ouvert | PC17 |
| I33 | Embuscades et trajets croisés des flottes du Robotron et du Missionnaire | § VII.1.5 pp. 39–40 | NBL-D71 (écarté en R2), NBL-D67 (points prévus) | ouvert | PC4 |
| I34 | Levées de trajet restantes : revisite d’une extrémité, `Z m` avec forces tierces, flotte chargée vidée en embuscade, bombe sur une flotte vidée | § VII.1.5 ; § VII.1.4 | lot Q, bloc D (limites) ; NBL-D258 | ouvert | PC21 |
| I35 | Robots et populations d’un même joueur vers un même monde ; bombe et robots d’un même joueur sur un monde | § VIII.1 pp. 46–47 | NBL-D204, NBL-D239 (deux joueurs) | ouvert (refus au dépôt, levée) | PC20 |

### 2.6 Points croisés, espionnage, fin de partie

| Id | Interaction | R02 | Décision existante | État | Arbitrage |
| --- | --- | --- | --- | --- | --- |
| I36 | Barème unique des destructions pour les sept classes, quel que soit le moyen (tir de flotte, de protections, sur un monde, embuscade, robots, bombe, cargaison détruite) | § VI.1 à VI.7 pp. 27–36 | NBL-D59, D60, D64, D67, D68, D84, D99, D116, D134, D142, D150, D180, D181, D219, D220 (par chaîne) | codé ailleurs, partiel | PC6 |
| I37 | Espionnage (`M_m C x E y`) | § IV.4 pp. 18–20 ; annexe p. 49 | aucune ; [couverture](couverture-classique.md) (« espionnage de statistiques » restant) | ouvert (ordre absent) | PC33 |
| I38 | Tour final et finale avec sept classes ; bonus finaux | § VIII p. 48 ; § III.6 p. 13 ; § VI.3 p. 28 (1 000 points par musée) ; § VI.3.1 p. 29 (familles) | NBL-D06, NBL-D22 à NBL-D25, A11 | codé ailleurs (chaîne principale) | PC9 |
| I39 | Affichage du compteur minier, du crédit de recherche, de l’activité D13 (inventaire R4, R6 ; Q35) | § III.1.6 ; annexe pp. 51–52 (`"GASKOR:2:5"`) | NBL-D51, NBL-D255 | ouvert (nouveau format) | PC32 |
| I40 | Classes répétées : plusieurs Missionnaires (conflit de Foi), plusieurs Robotrons, plusieurs Explorateurs | § VI.4.2 pp. 30–31 ; § VI.6 pp. 33–35 | A3, A4, NBL-D32, NBL-D86, NBL-D201 | codé ailleurs | PC8 |

## 3. Paramètres d’une partie complète

### 3.1 Joueurs et classes

- **R02** ne fixe pas le nombre de joueurs. Le classement d’espionnage (p. 19) va jusqu’au joueur 16, et les
  joueurs sont numérotés au-delà de 9 (« 12:"LE BARBARE TABATABA" »). Il y a autant de mondes de départ que de
  joueurs (§ III.2 p. 9).
- **Code** : `galaxy.GalaxySpec.players` est libre (borné par le nombre de mondes). `MIN_HOME_JUMPS = 6` (choix de
  profil, référence § 2). L’inscription (`enrollment`) recueille trois choix parmi les sept classes
  (`CLASSIC_ROLES`), et l’arbitre retient l’un d’eux (`ChosenEntry.selected`). Rien n’impose que chaque classe
  soit présente, ni qu’une classe ne le soit qu’une fois.
- **Proposition** (PC8, PC34) : de 7 à 24 joueurs ; 16 par défaut en XL ; classes libres et répétables.

### 3.2 Galaxie XL

| Élément | R02 | Code actuel | Écart pour XL |
| --- | --- | --- | --- |
| Taille | Mondes numérotés au moins jusqu’à 666 (pp. 6, 31) ; galaxie torique | `generate_galaxy` : grille torique `width × height`, croissance aléatoire, densité des liaisons locales, trous noirs ; 1 200 mondes générés en 0,09 s | aucun : la génération tient la taille |
| Connexions | 1 à 8 (p. 6) | voisinage de Moore, donc 8 au plus ; contrôlé | aucun |
| Départs | un par joueur, riches (`[I=30]=1 [P=50(100)]=1 MP=30(+2)`, p. 9) | `StartSettings.home` commun à tous | aucun pour les départs |
| Autres mondes | « la majorité des mondes ne possèdent pas d’industries. Certains ne produisent aucune matière première » (p. 9) | `StartSettings.other` : **une seule dotation pour tous les mondes non de départ** | **manque** : générateur de dotations variées (population, plafond, MP, capacité minière, industries rares, VI et VP neutres) |
| Flottes neutres | § VII.2 p. 41 | profil `flottes-neutres-armees/1` ; aucune placée à la préparation | **manque** : placement à la préparation |
| Trésors | § III.6 | `treasure_setup` (plan de placement), lanceur `tresors` | à vérifier avec sept classes et 600 mondes |
| Trous noirs | § III.3 | `GalaxySpec.black_holes` | aucun |

Proposition XL (PC34) : 600 mondes sur une grille 30 × 30, densité 20, 10 trous noirs, 16 joueurs, 6 sauts entre
départs. La génération réussit avec ces paramètres (mesuré, graine 7).

### 3.3 Tour zéro avec les sept classes

Déjà en place (`start_setup.freeze_start`, `local_pilot.provision_pilot`) : trois choix par compte, tour final
moyen (NBL-D06), cinq flottes par joueur, rapport privé par joueur, trous noirs voisins connus de l’Explorateur
(`identify_explorer_black_holes`), registre d’exploration amorcé (NBL-D33), registre du Jihad amorcé (NBL-D65),
registres vides (robots, bombes, cargaisons, droits, alliances). Le Robotron part d’un monde de départ humain : il le
robotise par une attaque de robots sur son propre monde, ou en y construisant des robots (NBL-D83, NBL-D389).

À faire : un instantané où tous ces registres coexistent (S1) ; le type du registre d’exploration
(`MevaMinesLedger`) ; la vérification des rapports du tour zéro par classe (S4).

### 3.4 Fiches

Le brouillon lit la classe et la CAR de la fiche (NBL-D257). La fiche d’une partie complète doit porter, selon la
classe : Jihad (cible, tour de déclaration, délai de cinq tours), mondes corrompus (NBL-D65), registre d’exploration
et PE, convertis possédés, mondes robotisés, bombes à bord, cargaisons, trésors et familles, droits déclarés
(PI, C/N, CP/DP), alliances (registre non publié aujourd’hui, R5). Chaque rubrique existe dans sa chaîne ; aucune
fiche ne les a toutes réunies.

### 3.5 Finale et scores finaux

R02 : vainqueur au plus grand score à la fin du dernier tour (p. 48), tour final secret (p. 5). Bonus de fin de
partie : trésors (p. 13), musées (1 000 points, p. 28), familles (p. 29). Aucune autre classe n’a de bonus final.
Code : `terminal_turn_supported` vrai seulement dans les pilotes et la chaîne des trésors (donc dans `alliances/1`).
Égalité : ex æquo (A11). À faire (PC9) : tour terminal pour toutes les classes, finale publiée avec les sept
barèmes, archive. *Fait par le lot S1-d (§ 5.8.8, NBL-D302 à NBL-D304).*

### 3.6 Lanceur et web

| Étape | Existant | Manque pour la partie complète |
| --- | --- | --- |
| Inscription | `/inscription` : trois choix, sept classes, tour final borné (`EnrollmentConfig`) | rien de bloquant |
| Choix de la classe | `/preparation` : l’arbitre retient un choix par compte et affecte les départs | aide à l’équilibre des classes (indicative) ; affichage des couronnes C1 à C4 sur 600 mondes |
| Carte de préparation | `GalaxySpec` depuis le formulaire ; une dotation commune pour les mondes non de départ | générateur de dotations, flottes neutres, trésors ; retouche d’une carte de 600 mondes |
| Profil de règles | absent du dossier de préparation ; choisi par l’opérateur (`--profil` de `recette_multirole.py`) | profil `complet/1` figé dans le dossier gelé ; lanceur `complet` |
| Lancement | opération d’opérateur hors HTTP (`provision_pilot`, lot 14b) ; aucun point d’accès web, à dessein | inchangé (à garder) ; lanceur fictif XL pour la recette |
| Brouillon et aperçu | toutes les actions du moteur proposées (NBL-D262) ; refus possible au poids 1 (NBL-D263) | nouveaux ordres (tirs des VI et VP, `Z`, espionnage) ; formulaires sans maquette (consigne : refonte de fin de projet) |
| Carte du rapport | SVG du rapport (`_report_html`) | non mesurée sur 600 mondes : à mesurer en S4 |
| Persistance | `DurableGame` : point de reprise complet relu à chaque requête | **goulot** (§ 4) |

## 4. Performance en XL

### 4.1 Méthode

Script hors dépôt (`/tmp/perf/xl.py`), qui reprend le joueur scripté de `tests/robotron_mi_partie.py` (mode
« bot » : expansion, constructions, chargements, raids en paix, robots, bombes, cargaisons, tirs sur les mondes).
Profil `robotron-tirs/1`, le plus riche des profils où des robots jouent. Classes : Robotron, Empereur, Antiquaire
(les seules admises). Dotation de départ `Resources(50, 100, 30, 30, 0, 1, 1)`, flottes de 8 VC et 2 VT, mondes
non possédés tirés comme `make_start`, robotisation de départ de `robotize`. Chaque lot passe par le dépôt réel
(`GameTurns.submit`, garde comprise), puis le cycle clôture, résolution, publication, et le rejeu de
`resolve_turn`. Machine : 4 cœurs, Python 3.13 ; un seul processus.

### 4.2 Résultats

Moteur et dépôt (sans point de reprise) :

| Galaxie | Tours | Ordres acceptés par tour | `resolve_turn` | Dépôt des lots (total du tour) | Clôture, résolution, publication et rejeu | Temps total |
| --- | --- | --- | --- | --- | --- | --- |
| 30 × 30, 600 mondes, 16 joueurs | 30 | 49 à 112 | 0,01 à 0,02 s | 0,01 à 0,02 s | 0,03 s | 2,2 s |
| 40 × 40, 1 200 mondes, 24 joueurs | 12 | 75 à 161 | 0,02 à 0,03 s | 0,02 à 0,03 s | 0,05 à 0,06 s | 1,7 s |

Point de reprise (`_checkpoint.capture` puis `restore` de toute la partie après chaque tour), 600 mondes,
16 joueurs :

| Tour | Capture et restauration |
| --- | --- |
| 1 | 0,37 s |
| 10 | 2,83 s |
| 20 | 5,74 s |
| 30 | 9,13 s |

Au tour 15 (même galaxie) : charge utile 28,1 Mo ; capture 0,70 s ; restauration 3,42 s. Persistance réelle
(`DurableGame` installé sur cette charge) : réouverture 3,24 s, **lecture d’un rapport 3,28 s, dépôt d’un lot vide
7,13 s**, fichier SQLite de 56 Mo.

Profil de la restauration (cProfile, tour 15) : 11,5 s sous profileur, dont 10,5 s dans `_checkpoint._decode`
(3,47 millions d’appels récursifs). `typing.get_args` et `typing.get_origin` en prennent 5 s, `isinstance` 1,8 s
(19 millions d’appels) ; `json.loads` 0,65 s ; la revalidation des tours (`_restore_turn`) 0,31 s.

Galaxie à trous noirs : avec 10 trous noirs, la partie s’arrête au tour 2 (`traversee_trou_noir_hors_tranche`),
voir § 1.3.

### 4.3 Goulots

1. **Persistance** (bloquant). `DurableGame._read` restaure toute la partie à chaque lecture (rapport, tour du
   joueur, reçu, archive). `_apply` restaure, capture, puis restaure de nouveau à chaque écriture. Le coût croît
   linéairement avec le nombre de tours : environ 0,23 s de restauration par tour d’historique à 600 mondes et
   16 joueurs. Au tour 30, on peut prévoir environ 7 s par lecture et 15 s par dépôt. Avec 16 joueurs, plusieurs
   dépôts chacun et une dizaine de pages lues, cela fait de l’ordre d’une heure de calcul par tour (estimation, non
   mesurée).
2. **Décodeur générique** : l’introspection de types (`typing`) refaite à chaque valeur domine la restauration.
3. **Taille de la charge** : environ 1,9 Mo par tour (rapports publiés et instantanés complets répétés).
4. **Moteur et dépôt** : pas de goulot mesuré (moins de 0,1 s par tour), mais la mesure est sobre (80 flottes
   constantes, 64 mondes possédés au tour 30, peu de combats).
5. **Non mesuré** : la carte SVG du rapport sur 600 mondes, l’aperçu (`weight_one_exposure`) avec beaucoup de
   flottes, les sept classes ensemble (registres d’exploration, de trésors et de convertis en plus).

### 4.4 Limites de la mesure

Trois classes seulement ; joueurs scriptés sobres ; un seul profil ; pas de web ni de SQLite pendant les tours
(seulement à la fin) ; pas de répétition statistique (une graine par taille). Ces chiffres fixent un ordre de
grandeur et un goulot, pas une capacité.

## 5. Plan de lots

### 5.1 Stratégie de profil commune

- **Nouveau profil** `COMPLETE_PROFILE = Profile(slice="complet/1")` et un prédicat `complete_supported`, ajouté
  en tête des quatre chaînes : `alliances_supported`, `missionary_world_fire_supported`,
  `robotron_world_fire_supported`, `explorer_meva_mines_supported` deviennent `profile == X or
  complete_supported(profile)`. Tous les prédicats descendants deviennent vrais dans `complet/1`, et dans lui
  seul.
- **Interactions** : chaque levée résolue dans `complet/1` est gardée par `complete_supported` au site de la
  levée. Ailleurs, la levée reste, à l’octet près. C’est ce qui garantit que les profils lançables (v1, v6, v7,
  trésors, MP) et les chaînes existantes ne changent pas (NBL-D55, versionnement par partie).
- **Évolution entre lots** : `complet/1` n’est proposé par aucun lanceur avant la fin de S4. Il évolue sur place
  de S1 à S4, comme les maillons non lançables corrigés sur place (NBL-D114, NBL-D154, NBL-D249). À la première
  ouverture d’une partie réelle, il est figé. Toute règle ultérieure passe par `complet/2` (PC1).
- **Contrôle à chaque lot** : matrice des 119 prédicats et des 79 actions identique pour tous les profils
  existants (script de matrice versé dans `tests/`) ; différentiels octet pour octet des outils existants.

### 5.2 Vue d’ensemble

| Lot | Contenu en une ligne | Arbitrages | Effort |
| --- | --- | --- | --- |
| **S1** | Socle `complet/1` : union des quatre chaînes, admission des sept classes, garde NBL-D70 partout, embuscades et guerre pour toutes les classes, barème croisé unique, finale, point de reprise des registres réunis, générateur de partie 7 classes | PC1 à PC9 | L (2 à 3 semaines) |
| **S2** | Combat et populations : robots et Foi, Jihad et Robotron, bombes (Jihad, convertis, mines), cargaison mixte N / C / R, plusieurs Foi, tirs des VI et VP, `Z`, embuscade du neutre, mines, surpopulation à l’arrivée, levées de trajet restantes | PC10 à PC22 | L (3 semaines) |
| **S3** | Économie, exploration et diplomatie : pillage et piratage avec convertis, robots et cargaisons, cadeaux chargés, MEVA dans la chaîne principale, Explorateurs multiples, PC du Marchand, alliances partout, CP/DP des convertis, trous noirs, trésors des nouvelles classes, formats publiés, espionnage | PC23 à PC33 | L (2 à 3 semaines) |
| **S4** | Partie XL : persistance incrémentale, génération XL et dotations, tour zéro et fiches 7 classes, lanceur, web sur 600 mondes, recette intégrale fictive jusqu’à la finale | PC34 à PC37 | L (2 semaines) |

Un seul lot de développement à la fois, dans cet ordre. Une revue indépendante à la fin de chaque lot. Des
simulations massives à la fin de chaque bloc moteur.

### 5.3 Lot S1 — Socle `complet/1`

**Blocs**

1. *Arbitrages* PC1 à PC9, consignés en décisions (numérotées à la suite de NBL-D267).
2. *Profil et admission* : `complet/1`, `complete_supported` en tête des quatre chaînes ; `_check_snapshot` admet
   les sept classes ; `provision_pilot` amorce tous les registres (exploration `MevaMinesLedger`) ;
   `terminal_turn_supported` vrai.
3. *Audit des branches exclusives* : les 109 appels aux prédicats de classe et les 69 négations sont relus ;
   chaque branche qui suppose une seule chaîne est rendue cumulative dans `complet/1` (exemple : main-d’œuvre D13
   native au lieu de la reprise NBL-D89 ; règles complètes du combat et de la capture natives, replis sans objet).
4. *Classement des 94 codes `UnsupportedScenario`* dans `complet/1` : structurel (disparaît), interaction (lot S2
   ou S3), information cachée (garde). Le tableau est versé dans ce document.
5. *Guerre pour toutes les classes* : embuscades et trajets croisés des flottes du Robotron et du Missionnaire
   (lève NBL-D71) ; postures, captures, recherche et logistique de l’Explorateur.
6. *Barème croisé unique* (PC6, PC7) : un seul module de points des destructions, par auteur, classe et moyen ;
   suppression des levées « autres classes » (`populations_tuees_par_tir_hors_tranche`,
   `industries_detruites_par_tir_hors_tranche`, `populations_tuees_par_robots_decharges_hors_tranche`) dans
   `complet/1`.
7. *Garde du dépôt* NBL-D70 sur tout `complet/1`, relâchements du bloc E (NBL-D250) compris.
8. *Point de reprise* : codec et contrôles de tous les registres réunis ; `_valid_*` existants appelés ensemble.
9. *Finale* (PC9) : tour terminal, bonus finaux, classement.
10. *Générateur de partie 7 classes* (§ 5.7), petit et moyen format.

**Arbitrages**

| Id | Question | Recommandation | Source |
| --- | --- | --- | --- |
| PC1 | Base et versionnement | `complet/1` en tête commune des quatre chaînes ; non lançable et corrigé sur place jusqu’à la fin de S4 ; figé à la première ouverture réelle, puis `complet/2` pour toute règle nouvelle. | NBL-D55, NBL-D114, NBL-D249 |
| PC2 | Régime du dépôt | Garde NBL-D70 et politique de relâchement NBL-D250 sur tout le profil : un lot accepté ne lève jamais seul (lot, puis trois tours sans ordre). | NBL-D70, NBL-D250 |
| PC3 | Règles natives ou replis | Dans `complet/1`, les règles complètes s’appliquent d’emblée : capture (NBL-D105, D52, D58), combat (NBL-D163 à D168), D13, D09, embuscades et trajets croisés (lots K à O, lot Q bloc D). | NBL-D105, D163 |
| PC4 | Embuscades du Robotron et du Missionnaire | Règle ordinaire de l’embuscade pour toutes les classes. Points : Robotron +2 par vaisseau détruit (NBL-D67, part de NBL-D243) ; Missionnaire −1 par vaisseau détruit (NBL-D59, part de NBL-D60), +2 contre la cible de son Jihad (NBL-D64). L’embuscade est un combat (§ VI.4 p. 29 : « en combat »). | § VII.1.5 pp. 39–40 ; NBL-D71 levée |
| PC5 | Explorateur en guerre ; observation d’une flotte piratée | Postures, captures et combat comme toute classe ; −1 par population détruite. L’observation et le PE sont crédités au propriétaire de la flotte à la mise au point, donc après piratage et cadeaux. | § VI.6 p. 33 ; § VI.6.1 p. 33 ; § VIII.1 p. 47 |
| PC6 | Barème croisé des destructions | Pour tout moyen (tir de flotte ou de protections, tir sur un monde, embuscade, robots lancés, émigrés ou déchargés, bombe, cargaison détruite) : Empereur, Pirate, Antiquaire, Explorateur, Marchand −1 par population humaine (N ou C) détruite ; Missionnaire −1 par vaisseau, population ou industrie détruit, +2 si la victime est la cible de son Jihad ou sur un monde corrompu par elle (NBL-D64, D181) ; Robotron +2 par population humaine, industrie, vaisseau (VC, VT, VI, VP) détruit. Un robot détruit ne rapporte ni ne coûte rien. Les populations disparues par pillage, surpopulation, trou noir ou excédent de cargaison ne sont pas des destructions. | § VI.1 à VI.7 ; § VI.2.1 p. 27 (« Les robots ne comptent pas comme des populations ») ; NBL-D84, D150 |
| PC7 | Bombe du Missionnaire en Jihad (NBL-D66) | Pas de pénalité de 100 points sur un monde possédé par la cible de son Jihad au moment du largage ; +2 par population et industrie de la cible détruites. Sur tout autre monde, −100 et −1 par population (NBL-D99). *Corrigée par NBL-D274 : −1 aussi par industrie, VI et VP détruits.* | § VI.4 p. 29 ; § VII.1.4 p. 39 |
| PC8 | Classes répétées, nombre de joueurs | Chaque classe de 0 à n fois ; de 7 à 24 joueurs ; l’arbitre retient l’un des trois choix (§ VIII p. 48). | § VIII p. 48 ; A3, A4 |
| PC9 | Finale | Tour terminal pour toutes les classes ; bonus finaux des trésors (p. 13), des musées et des familles ; aucun autre bonus ; ex æquo à égalité ; rapport final publié après le dernier tour. | § VIII p. 48 ; § III.6 p. 13 ; A11 |

**Stratégie de profil** : création de `complet/1` (§ 5.1). Les seuls changements hors `complet/1` sont l’ajout de
`complete_supported` en tête des quatre chaînes et des gardes `complete_supported` aux sites de levée.

**Risques**

- Branche exclusive oubliée : une règle d’une chaîne écrase celle d’une autre sans lever (exemple : D13 natif ou
  repris). Parade : audit exhaustif des appels, tests croisés par paire de classes, générateur.
- Garde NBL-D70 trop stricte avec quatre classes de plus : refus excessifs (refus non mesurés sur Pirate, Marchand,
  trésors). Parade : `gardes_mesure.py complet`.
- Régression silencieuse d’un profil existant par le prédicat de tête. Parade : matrice et différentiels.

**Mesures de fin de lot**

| Outil | Mesure | Critère |
| --- | --- | --- |
| Script de matrice (nouveau, `tests/`) | 119 prédicats × 79 actions × tous les profils existants | identique à `main` |
| `parite_fuzz.py 300 --traces` (bases 20261213, 7, 99), `--pirates`, `--profils=alliances/1,embuscade-orbite/1,traversee-trou-noir/1` | différentiel contre `main`, processus séparés | octet pour octet |
| `tours_combines_mesure.py scenes 8 3000 --traces`, `parties 21 10 --traces` | différentiel | octet pour octet |
| `robotron_mi_partie.py 11 40 -1 5 <mode>` (onze modes), `reprise_lot_q_mesure.py 1 300` | différentiel et reprises | identiques ; 0 faux refus |
| `partie_complete_mesure.py` (nouveau), petit format : 300 parties de 7 à 10 joueurs, 5 à 10 tours d’amorce, 5 tours de fuzz | lots seuls (NBL-D70), tours combinés, rejeu, reprise, fuites | 0 levée « SEUL » ; levées combinées classées par code ; rejeu identique ; 0 faux refus de reprise ; 0 fuite |
| `gardes_mesure.py complet` (nouveau mode) | refus de garde excessifs et levées | tableau par code ; aucune levée d’un lot accepté |

### 5.4 Lot S2 — Combat et populations

**Blocs**

0. *Vérification par rejeu et ancrage de l'instantané suivant* : réalisé (§ 5.9, NBL-D329 à NBL-D332). Le rejeu *à la
   reprise*, proposé d'abord (NBL-D328), est écarté : `docs/reprise-durable.md` interdit de relancer le moteur sur un
   tour commité. Le rejeu est une opération explicite, hors reprise.
1. *Robots et Foi* : I1, I2, I3, I5 (PC10 à PC12), code de NBL-D235.
2. *Bombes* : convertis (I6), Jihad (I7, PC7 déjà tranché en S1), mines (I26).
3. *Cargaison mixte* N / C / R (I8, PC13) ; plusieurs Foi (I9, PC14).
4. *Socle de combat absent* : tirs des VI et VP, directs et conditionnels, VP sélectifs (I10, I23, I30, PC15) ;
   `Z` global (I31, PC16) ; embuscade du neutre (I32, PC17).
5. *Mines* (I26, PC18) ; *surpopulation à l’arrivée* (I27, PC19) ; *même joueur* (I35, PC20) ; *levées de trajet
   restantes* (I34, PC21) ; *déchargement d’humains sur un monde robotisé* (I29, PC22).
6. *Point de reprise* de chaque règle (contrefaçons refusées, comme le lot Q bloc B).
7. *Simulations massives* : scènes combinées 7 classes, parties moyennes.

**Arbitrages**

| Id | Question | Recommandation | Source |
| --- | --- | --- | --- |
| PC10 | Robots contre une population qui compte des convertis (attaque, émigration, déchargement, et Q15) | Les robots affrontent toute la population (N et C), 1 contre 4 (NBL-D82) ; pertes partagées N / C au prorata avec l’arrondi de NBL-D53 ; un converti tué par les robots d’un autre joueur est un martyr (+2 à sa Foi), sauf si ce joueur est la cible du Jihad de la Foi ; points du propriétaire des robots selon PC6 ; registre des convertis mis à jour, et un monde vidé devient neutre sans convertis (NBL-D182). | § VI.5.1 p. 31 ; § VI.4 p. 29 ; NBL-D235 |
| PC11 | Conversion et robots | Un robot n’est ni converti ni convertisseur ; aucune conversion sur un monde robotisé ; les VC en guerre d’un Missionnaire y sont sans effet de conversion. | § III.1.5 pp. 7–8 ; § VI.4.2 p. 30 |
| PC12 | Jihad contre un propriétaire de robots ; Missionnaire qui tue par ses robots | Le +4 en ATT vaut contre la cible (NBL-D217). Les robots détruits ne rapportent rien (PC6). Les humains tués par les robots d’un Missionnaire lui coûtent −1, ou lui rapportent +2 s’ils sont à la cible du Jihad. | § VI.4 p. 29 ; § VI.4.1 p. 30 |
| PC13 | Cargaison mixte N, C, R | Place commune (MP, N, C, R) ; perte de place : MP d’abord (NBL-D115), puis populations au prorata N / C / R, aux plus forts restes, à égalité N, puis C, puis R ; convertis tués : martyrs ; robots détruits : sans point (NBL-D139). | § V.3 p. 23 ; NBL-D115, D134, D139 |
| PC14 | Plusieurs Foi sur le monde visé (NBL-D183) | La perte des convertis se partage entre Foi au prorata de leurs convertis, aux plus forts restes, à égalité au plus grand nombre de convertis puis dans l’ordre des joueurs ; martyrs par Foi. | § VI.4.2 pp. 30–31 ; NBL-D53 |
| PC15 | Tirs des VI et VP | Ordres du monde au poids 14 : `VI M_m * F_f`, `VP M_m * F_f`, leurs formes conditionnelles `?`, et `VP M_m * N`, `VP M_m * C`. Les protections tirent comme des VC du propriétaire (coefficients du propriétaire) ; le tir est exclusif pour les protections qui tirent, qui n’embusquent pas ce tour (NBL-D244) ; un tir conditionnel part aussi si la cible agresse un allié (§ VII.3.1). Points selon PC6 ; un converti tué par les VP d’un autre joueur que sa Foi est un martyr. | § VII.1.1 p. 36 ; § VII.1.3 p. 39 ; annexe p. 51 ; NBL-D61 levée |
| PC16 | `Z` global | `Z` vaut `Z m` sur tous les mondes du déclarant, au poids 1 (NBL-D245). | § VII.3.5 p. 43 ; annexe p. 49 |
| PC17 | Embuscade du joueur neutre | Les flottes neutres armées et les protections neutres embusquent comme un joueur en guerre avec tous ; niveaux ATT et DEF du neutre fixés au niveau 1 (niveau de départ, § IV.3.2–3 pp. 16–17) ; le neutre ne tire jamais autrement (« ne se défend jamais »). Lecture écartée : aucune embuscade neutre (contraire au texte). | § VII.2 p. 41 |
| PC18 | Mines (bombe, tir sur le monde, robots, cargaisons) | Une mine se traite comme un monde ordinaire. À tout changement de propriétaire, compteur du preneur à 0, capacité et stock conservés (NBL-D386, D106) ; un monde vidé ou bombé devient neutre comme une mine neutralisée ; la bombe détruit les MP et la capacité minière (NBL-D388) ; les robots travaillent la mine (NBL-D73). | § VII.1.4 p. 39 ; NBL-D101, D151, D83, D93, D127 levées |
| PC19 | Arrivées au-delà de la limite plus 10 | Les arrivées sont réduites au prorata des apports de chaque arrivant (arrondi de NBL-D05) jusqu’à la limite plus 10 ; le reste demeure à l’origine (monde de départ ou flotte). Surpopulation d’une mine : mortalité d’ouverture comme ailleurs, puis D13. Lecture écartée : mort des excédentaires à l’arrivée (aucune source). | § IV.6 p. 21 |
| PC20 | Robots et populations, ou bombe et robots, d’un même joueur sur un même monde | Mêmes règles qu’entre deux joueurs : populations d’abord, puis robots (NBL-D204) ; robots d’abord, puis bombe (NBL-D483, qui remplace NBL-D239). Les humains d’un joueur tués par ses propres robots comptent selon PC6. | § VIII.1 pp. 46–47 |
| PC21 | Levées de trajet restantes | Revisite d’une extrémité : une seule embuscade par monde et par trajet, au premier passage. `Z m` avec forces tierces : seules les forces du déclarant sont retirées (NBL-D245). Flotte chargée vidée en embuscade : NBL-D115 comme au combat. Bombe d’une flotte vidée : construction refusée avec motif au poids 15, sans levée (comme NBL-D258). | § VII.1.5 ; lot Q bloc D (limites) |
| PC22 | « D x N » ou « D x C » sur un monde robotisé | Règle de NBL-D236 (humains contre robots, 4 contre 1). | § V.3 p. 24 |

**Stratégie de profil** : `complet/1` sur place. Les nouveaux ordres (tirs des VI et VP, `Z`) ne sont admis par
`action_supported` que dans `complet/1`.

**Risques**

- Combinatoire du poids 14 (tirs de flottes, de protections, sur les mondes, robots, bombes, embuscades) : ordre
  des passes et partage des pertes. Parade : réutiliser les plans de tirs existants (D11, D60, D243) plutôt que d’en
  écrire de nouveaux.
- Point de reprise : le combat du poids 14 n’est pas recalculé (NBL-D226) ; les nouveaux tirs l’alourdissent.
  Parade : contrôles par étape et contrefaçons ciblées ; recalcul complet du combat hors périmètre (effort L
  distinct).
- Tirs des VI et VP : ordre nouveau, aperçu et garde à étendre.

**Mesures de fin de lot**

| Outil | Mesure | Critère |
| --- | --- | --- |
| Différentiels de S1 | profils existants | octet pour octet |
| `tours_combines_mesure.py scenes <graine> 3000` avec une famille nouvelle `complet` (orbite disputée à quatre classes ou plus, Missionnaire, Robotron, Pirate, tirs des VI et VP, cargaisons mixtes, bombes, mines) | tours combinés, reprises | 0 levée parmi les codes traités par S2 ; reprises exactes |
| `partie_complete_mesure.py`, format moyen : 200 parties de 7 à 12 joueurs, 100 à 200 mondes, 20 tours | levées des lots seuls et combinées, par motif, avant et après | 0 « SEUL » ; tableau des levées combinées restantes, chacune classée information cachée |
| `gardes_mesure.py complet` | refus excessifs | tableau ; aucun refus nouveau non justifié |
| `robotron_mi_partie.py … --reprise`, `reprise_lot_q_mesure.py` | reprises | 0 faux refus |

### 5.5 Lot S3 — Économie, exploration et diplomatie

**Blocs**

1. *Pirate* : pillage avec convertis et robots (I17, PC23) ; piratage et cadeau de flottes chargées (I18, PC24).
2. *Explorateur* : MEVA dans la chaîne principale (I13, I14, PC25) ; plusieurs Explorateurs et trajets croisés
   (I15, PC26) ; flotte d’Explorateur piratée (I12, PC5 tranché en S1).
3. *Marchand* : PC (I16, PC27) ; livraisons sur un monde robotisé ou de Foi (I19, règle ordinaire).
4. *Diplomatie* : alliances dans toutes les familles (I22, I23, PC28) ; CP/DP des convertis (I24, PC29).
5. *Trous noirs* pour toutes les classes et cargaisons (I28, PC30) ; *trésors* des nouvelles classes (I20, I21,
   PC31).
6. *Formats publiés* (I25, I39, PC32) et *espionnage* (I37, PC33).
7. *Simulations massives* et mesure de visibilité (aucune fuite des nouveaux registres publiés).

**Arbitrages**

| Id | Question | Recommandation | Source |
| --- | --- | --- | --- |
| PC23 | Pillage d’un monde avec convertis ou robots | Perte d’un tiers au prorata N / C (attesté) ; robots épargnés (attesté) ; points du Pirate dus dans les deux cas ; MP bloquées (NBL-D17). Un monde devenu entièrement converti par le pillage n’est pas pris par la Foi à ce tour (attesté) ; il peut l’être aux tours suivants. « PI » donné par le Missionnaire qui prend le monde au même tour permet le pillage (attesté). Le pillage n’est pas une destruction (PC6). | § VI.2.1 pp. 27–28 ; § VI.4.2 p. 30 |
| PC24 | Piratage ou cadeau d’une flotte chargée | Tout le contenu suit la flotte : MP, N, C, R, bombe, trésors. Les convertis redeviennent non convertis (NBL-D341), et N et R passent au nouveau propriétaire. L’excédent de place (CAR du preneur) est perdu selon NBL-D19, MP d’abord, puis populations au prorata (PC13), sans destruction comptée. | § VI.2.2 p. 28 ; § VII.3.6 pp. 43–44 ; NBL-D19 |
| PC25 | MEVA dans la chaîne principale | MEVA et chargement de trésor au poids 12, sans dépendance. Une flotte chargée dont la MEVA réduit la place perd l’excédent selon NBL-D115 (au lieu de `cargaison_et_meva_hors_tranche`). Une MEVA CM sur un monde pillé avance le compteur, mais l’extraction reste bloquée jusqu’à la fin de la récupération (NBL-D17, D37). Cadeau après MEVA CM : NBL-D38 (code). Une MEVA P sur un monde robotisé relève la limite, sans autre effet. | § VI.6.2 pp. 33–35 ; § VIII.1 p. 46 |
| PC26 | Plusieurs Explorateurs, trajets croisés | NBL-D30, D31, D32 telles quelles ; trajets croisés (lots K à O) pour toutes les classes. | § VI.6 pp. 33–35 |
| PC27 | PC du Marchand | +15 par PC qui déconvertit, +1 par PC sans effet, pour le seul Marchand, sur tout monde ordinaire (NBL-D56) ; décompte au poids 9. | § VI.7 p. 35 ; § VIII.1 p. 46 |
| PC28 | Alliances dans toutes les familles | L’alliance agit sur l’embuscade (flottes et protections, NBL-D244), le blocage, la capture ordinaire (NBL-D218), les tirs conditionnels des flottes et des protections, et le piratage (NBL-D176). Elle n’agit ni sur la conversion (attesté), ni sur l’attaque ou l’émigration de robots, la bombe, le Jihad ou les tirs directs, qui sont des ordres explicites. Lecture écartée : alliance qui empêche la prise par robots (elle laisserait un monde sans population ni propriétaire cohérent). | § VII.3.1 p. 42 ; § VII.3.4 p. 43 ; § VII.4 p. 44 |
| PC29 | CP/DP et convertis | « D x C » et « D x P » chez un déchargeur déclaré : les convertis restent à leur Foi (NBL-D54). « D x C » sur un monde neutre sans population : prise par la Foi des convertis (§ IV.2 p. 15 ; NBL-D126). « C x C » reste réservé au Missionnaire, depuis son monde ou celui d’un joueur qui l’a déclaré chargeur (NBL-D131, NBL-D396). | § IV.2 p. 15 ; § V.3 p. 24 ; § VII.3.3 p. 42 |
| PC30 | Trous noirs | Robots ou convertis émigrés vers un trou noir : perdus, sans destruction comptée (Q11 : le registre des convertis est rejoué) ; traversée d’une flotte chargée ou porteuse d’une bombe : NBL-D14 pour les vaisseaux, NBL-D115 pour l’excédent. | § IV.2 p. 15 ; § III.3 p. 9 |
| PC31 | Trésors et nouvelles classes | Trésor le plus recherché de chaque classe (catalogue existant). Un monde pris par robots, par conversion ou par émigration garde ses trésors, qui passent au nouveau propriétaire comme à la capture ordinaire. Bombe : trésors conservés (attesté). Flotte porteuse vidée par une attaque de robots ou par une MEVA : NBL-D27. | § III.6 p. 12 ; § VII.1.4 p. 39 |
| PC32 | Formats publiés | `complet/1` publie : le compteur minier et son avance (`"GASKOR:2:5"`, R4), le crédit de recherche (Q35, NBL-D255), l’activité D13 (R6), la rubrique « alliés, ennemis » du joueur (ses propres déclarations, R5) et le passage d’une flotte au joueur croisé (R5). La reprojection complète du rapport à la reprise (R7) reste hors du profil (décision d’exploitation). | § III.1.6 ; § VIII p. 45 ; annexe pp. 51–52 |
| PC33 | Espionnage | Ordre `M_m C x E y` au poids 3, par catégorie (populations, capacité minière, cargaison, mondes, flottes, industries, industries actives, vaisseaux, trésors, robots, convertis) ; joueurs connus, plus le premier et le dernier anonymes, moyenne sur tous ; ±10 % tirés par le plan de tirages versionné, exacts pour soi ; valable un tour. Coût par UP selon l’annexe. | § IV.4 pp. 18–20 ; annexe p. 49 |

**Stratégie de profil** : `complet/1` sur place ; le format publié propre à `complet/1` (PC32, PC33) n’existe
dans aucun autre profil.

**Risques**

- Fuites de visibilité : nouveaux registres publiés (alliances, compteurs, espionnage). Parade : règles de
  [nebula-visibilite](../../.agents/skills/nebula-visibilite/SKILL.md), tests de projection à deux vues.
- Piratage et cadeaux avec cargaisons : propriété des convertis et des robots ; point de reprise du transfert.
- Espionnage : nouvelle mécanique avec tirages ; elle doit rester rejouable (graine) et ne rien révéler hors du
  ±10 %. Si l’espionnage déborde le lot, il est le seul bloc qui peut glisser en S4, sans changer de profil.

**Mesures de fin de lot**

| Outil | Mesure | Critère |
| --- | --- | --- |
| Différentiels de S1 | profils existants | octet pour octet |
| `alliances_fuzz.py` étendu à `complet/1` | levées imputables aux alliances | 0 |
| `partie_complete_mesure.py`, format moyen avec Pirate, Marchand, Explorateur, Antiquaire actifs : 200 parties, 20 tours | lots seuls, combinés, reprises, fuites | 0 « SEUL », 0 fuite, 0 faux refus |
| Tirages d’espionnage (nouveau test statistique) | écart à la valeur réelle | toujours dans ±10 % ; rejeu identique |

### 5.6 Lot S4 — Partie XL

**Blocs**

1. *Persistance incrémentale* (PC35) : un enregistrement par tour, validation du seul tour ajouté, application
   restaurée gardée en mémoire et contrôlée par empreinte ; décodeur sans introspection répétée ; nouvelle
   version du point de reprise, l’ancienne restant lisible.
2. *Génération XL* (PC34) : générateur de dotations versionné (graine), flottes neutres, trésors ; paramètres XL
   par défaut dans la préparation.
3. *Tour zéro et fiches* 7 classes (PC37, § 3.3, § 3.4).
4. *Lanceur* (PC36) : profil figé dans le dossier gelé ; lanceur `complet` dans `recette_multirole.py` ; lanceur
   fictif XL ; aucune ouverture réelle.
5. *Web XL* : carte du rapport et brouillon sur 600 mondes (mesure, puis correction si besoin) ; formulaires des
   nouveaux ordres (sans maquette, consigne du propriétaire).
6. *Recette intégrale fictive* : partie XL de 16 joueurs, sept classes, jusqu’au tour final, par le cycle durable
   (clôture, résolution, publication, notification fictive, reprise après panne), puis parcours navigateur
   (Chromium) des rôles joueur, arbitre et administrateur.

**Arbitrages**

| Id | Question | Recommandation | Source |
| --- | --- | --- | --- |
| PC34 | Paramètres XL | 16 joueurs (de 7 à 24), 600 mondes sur 30 × 30, densité 20, 10 trous noirs, 6 sauts ; départ `[I=30]=1 [P=50(100)]=1 MP=30(+2)` par défaut ; autres mondes tirés par un générateur versionné et retouchables ; tour final de 10 à 30. | § III.2 p. 9 ; § II p. 5 ; § VIII p. 48 ; référence § 2 |
| PC35 | Persistance | Point de reprise incrémental (un enregistrement par tour) ; revalidation complète seulement à la restauration d’une copie et à l’audit d’arbitre, pas à chaque requête. Objectif au tour 30 en XL : lecture d’un rapport sous 0,5 s, dépôt sous 2 s. | `durable.py` ; § 4 |
| PC36 | Lancement | Profil choisi et figé à la préparation ; lancement par opération d’opérateur hors HTTP (lot 14b, inchangé) ; `complet/1` ajouté aux lanceurs à la fin du lot seulement. | [préparation](preparation-web.md) |
| PC37 | Tour zéro | Registres amorcés vides, sauf l’exploration (NBL-D33) et le Jihad (NBL-D65) ; le Robotron part d’un départ humain (NBL-D77, D83). Aucune donnée d’une classe dans le rapport d’une autre. | § III.2 ; NBL-D33, D65 |

**Stratégie de profil** : `complet/1` sur place jusqu’à la fin du lot, puis figé. La persistance incrémentale
change le format de stockage, pas les règles : elle vaut pour tous les profils (nouvelle version du point de
reprise, avec lecture de l’ancienne).

**Risques**

- Persistance : changer le stockage de toutes les parties. Parade : double écriture et comparaison pendant la
  recette, reprise de chaque tour de chaque outil (`--reprise`) sous les deux versions.
- Interface XL : rendu de la carte et du brouillon sur 600 mondes non mesuré.
- Recette longue (30 tours, 16 joueurs, durable) : la faire tourner hors suite unitaire.

**Mesures de fin de lot**

| Outil | Mesure | Critère |
| --- | --- | --- |
| `partie_complete_mesure.py --xl --temps --jusqu-a-la-finale`, 5 parties, 16 joueurs, 600 mondes, 30 tours | levées, finale, temps par étape | aucune partie arrêtée ; finale publiée ; temps relevés |
| Même outil `--reprise` et en durable | reprise de chaque tour ; lecture et dépôt durables au tour 30 | 0 faux refus ; objectifs de PC35 atteints |
| Différentiel de stockage | ancienne et nouvelle version du point de reprise sur `parite_fuzz --reprise-tous`, `tours_combines_mesure parties --reprise-tous`, `robotron_mi_partie --reprise` | mêmes reprises exactes |
| Recette navigateur multirôle (`tests/browser`) sur la partie XL fictive | parcours joueur, arbitre, administrateur | pas d’erreur ; aucune donnée hors projection |

### 5.7 Générateur de partie 7 classes

Nouvel outil `tests/partie_complete_mesure.py`, hors de la découverte de `unittest`, sur le modèle de
`tests/robotron_mi_partie.py` (départ réel gelé, amorce par des joueurs scriptés, puis tours de fuzz tirés du seul
rapport publié). La suite unitaire n’en joue qu’un échantillon.

- **Départ** : `generate_galaxy` + `freeze_start` ; de 7 à 24 joueurs, chaque classe présente au moins une fois,
  classes répétées tirées ; formats petit (40 à 70 mondes : `MIN_HOME_JUMPS = 6`, NBL-D275), moyen (100 à 200), XL (600) ; dotations tirées ;
  trésors placés ; flottes neutres.
- **Joueurs scriptés par classe** : Empereur (expansion, industries), Pirate (pillages, piratage, PI), Antiquaire
  (trésors, musées), Missionnaire (conversion, E x C, cargaison de convertis, Jihad), Robotron (robotisation,
  attaques, bombes, cargaisons de robots), Explorateur (observations, MEVA, trous noirs), Marchand (livraisons, PC,
  transformations en VT) ; diplomatie tirée (alliances, CP/DP, C/N, Z).
- **Mesures** : invariant NBL-D70 (chaque lot seul, puis trois tours sans ordre), levées classées comme
  `robotron_mi_partie` (SEUL, monde non observé, information cachée), tours combinés retirés lot par lot, rejeu
  identique, reprise (`--reprise`), fuites de projection, oracle de points par classe (barème PC6 recalculé
  indépendamment), temps par étape (`--temps`).
- **Options** : `--traces` et `--comparer` pour les différentiels entre deux moteurs, `--xl`,
  `--jusqu-a-la-finale`, `--classes=...` (sous-ensemble pour isoler une paire de classes). *Réalisé en S1-d :
  `--jusqu-a-la-finale`, `--moyen` (12 à 16 joueurs, 150 à 300 mondes), `--tresors=mondes|flottes` ; `--xl` reste au
  lot S4.*

### 5.8 Lot S1-a réalisé : profil, admission, audit, classement des levées, générateur

Branche `claude/partie-complete-s1` (depuis `claude/partie-complete-plan` 1019145, `main` 289413f). Décisions
NBL-D268 à NBL-D281. Blocs réalisés : 1 (arbitrages), 2 (profil et admission), 3 (audit), 4 (classement), 10
(générateur, petit format). Les blocs 5 à 9 restent à faire (S1-b : guerre et barème ; S1-c : garde et reprise ;
S1-d : finale). *Mise à jour S1-b : blocs 5 et 6 réalisés (NBL-D282 à NBL-D286), voir § 5.8.6. Mise à jour S1-c :
blocs 7 et 8 réalisés (NBL-D287 à NBL-D301), voir § 5.8.7.*

**Arbitrages.** PC1 à PC9 retenus selon la recommandation du plan (NBL-D268 à NBL-D276), sauf PC7, corrigé
(NBL-D274) : la recommandation ne retirait au Missionnaire qu’un point par population hors Jihad, alors que § VI.4
p. 29 lui retire un point par vaisseau, population ou industrie détruit, et que la bombe détruit aussi industries, VI
et VP (§ VII.1.4 p. 39). PC8 (NBL-D275) relève aussi que le petit format du § 5.7 (20 à 40 mondes) est impossible :
`MIN_HOME_JUMPS = 6` exige au moins 40 mondes pour 7 joueurs, environ 60 pour 10.

**Profil et admission (NBL-D277).** `COMPLETE_PROFILE = Profile(slice="complet/1")` et `complete_supported` en tête
des quatre chaînes (`alliances_supported`, `missionary_world_fire_supported`, `robotron_world_fire_supported`,
`explorer_meva_mines_supported`) : les 119 prédicats de classe et les 79 actions sont vrais dans `complet/1`.
`_check_snapshot` admet les sept classes sans code nouveau. `provision_pilot` est découpé en `pilot_snapshot` et
`pilot_reports` sans changement de comportement ; dans `complet/1`, l’inventaire des trésors part vide quand aucun
n’est fourni. `terminal_turn_supported` est vrai (contenu de la finale : S1-d).

#### 5.8.1 Audit des branches exclusives

Rendu cumulatif dans `complet/1` :

- *Règles natives (PC3, NBL-D270)* : par la chaîne elle-même. D13 natif (`local_mining_workforce_supported`), donc
  ni la reprise NBL-D89 ni le repli NBL-D106 ; combat et capture complets (chaînes de combat, tir concentré,
  destruction de flottes, protections mixtes, capture de flotte vide, enveloppes neutres, mines neutres, suivi de
  blocus, trajets croisés). Les replis P3, P5 et P8 ne jouent plus que là où aucune règle native n’existe.
- *Projection du rapport (NBL-D278)* : indicateur E de l’Explorateur, monde bombé, mine robotisée du propriétaire.
- *Point de reprise (NBL-D279)* : chargement de MP avec deux cadres « 12 » et populations changées au poids 13 ;
  conversion rejouée avant la construction des bombes.
- *Cargaisons (NBL-D280)* : poids 5 et 13 cumulatifs (C1 à C4 pour « N », C5 pour la foi, R8 pour les robots, place
  commune) ; partage N / R au combat pour une flotte qui porte des robots ; trois codes nouveaux.

Reste exclusif ou à écrire (lot indiqué) :

- *Barème (S1-b, PC6 et PC7)* : chaque chaîne calcule et contrôle ses propres motifs ; `populations_detruites` est
  recalculé par `_valid_result_world_fire` et par `_valid_result_robot_cargo` depuis les seules sources de leur
  chaîne (5 faux refus de reprise mesurés) ; levées « autres classes » (`populations_tuees_par_tir`,
  `industries_detruites_par_tir`, `populations_tuees_par_robots_decharges`, `populations_detruites_en_cargaison`).
  *Réalisé en S1-b (NBL-D282, NBL-D284).*
- *Embuscades et trajets croisés du Robotron et du Missionnaire (S1-b, PC4)* : la règle ordinaire joue déjà
  (`fleet_ambush_supported` vrai), sans leurs points. *Points réalisés en S1-b (NBL-D283).*
- *Garde du dépôt (S1-c)* : `combat_guard` est appelé pour toutes les classes mais n’a été écrit que pour Robotron,
  Empereur et Antiquaire : MEVA d’une flotte chargée, cargaisons et quantités, transformations du Marchand, convertis.
- *Point de reprise (S1-c, bloc 8)* : les `_valid_*` des autres combinaisons (convertis et robots, trésors et MEVA,
  pillages et cargaisons) ne sont exercés que par le générateur.
- *Interactions S2 et S3* : rencontres de robots et de convertis (`_robot_meetings`), mines et surpopulation
  (`surpopulation_et_mine`), avance minière d’un monde nommé ou pillé (`avance_miniere_meva`), cargaisons et MEVA,
  cargaisons piratées ou données, formats de rapport complets (PC32) ; le brouillon ne propose la MEVA que là où E est
  publié.
- *Finale (S1-d)*.

#### 5.8.2 Classement des codes `UnsupportedScenario` dans `complet/1`

139 codes : les 136 du moteur de `main` (y compris ceux des exceptions `*OutsideSlice`) et les 3 de NBL-D280.
Catégories : **structurel** (disparaît dans S1 : prédicat de tête vrai, invariant ou règle native ; 74 codes),
**interaction S2** (25) ou **interaction S3** (12) (règle croisée à arbitrer, arbitrage cité), **information cachée**
(28 : levée que le joueur peut prévoir, que la garde S1-c doit refuser au dépôt, ou levée due à ce qu’il ignore).
`tests/partie_complete_mesure.py` lit ce tableau ; `test_partie_complete.CodeTableTests` vérifie que chaque code levé
par le moteur y figure.

| Code | Catégorie | Lot ou arbitrage | Motif |
| --- | --- | --- | --- |
| `alliances_de_capture_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `bombes_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `capture_de_flotte_vide` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `cargaison_convertis_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `cargaison_populations_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `cargaison_robots_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `cargaison_sondage_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `classe_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `compteur_mine_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `contenant_de_tresor_hors_tranche` | structurel | S1-a | invariant d'instantané : jamais produit par une résolution |
| `convertis_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `emigration_de_convertis_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `emigration_de_robots_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `extraction_et_compteurs_monde_minier_deja_possede` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `fin_de_partie` | structurel | S1-a | invariant d'instantané : jamais produit par une résolution |
| `flotte_neutre_armee_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `flotte_neutre_non_vide_ou_en_paix` | structurel | S1-a | invariant d'instantané : jamais produit par une résolution |
| `flotte_neutre_ou_en_guerre` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `flotte_sur_trou_noir_hors_tranche` | structurel | S1-a | invariant d'instantané : jamais produit par une résolution |
| `historique_de_pillage_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `jihad_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `martyrs_tir_populations_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `mecanismes_hors_tranche` | structurel | S1-a | invariant d'instantané : jamais produit par une résolution |
| `meva_capacite_miniere_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `monde_robotise_neutre_hors_tranche` | structurel | S1-a | invariant d'instantané : jamais produit par une résolution |
| `monde_special` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `niveau_ali_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `niveau_rad_ou_ali_hors_tranche` | structurel | S1-a | invariant d'instantané : jamais produit par une résolution |
| `ordre_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `pillage_du_pirate_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `profil_ou_variante_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `registre_exploration_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `robots_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `surpopulation_initiale` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `surpopulation_initiale_hors_limite` | structurel | S1-a | invariant d'instantané : jamais produit par une résolution |
| `technologie_de_combat_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `tir_du_missionnaire_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `type_de_monde_hors_tranche` | structurel | S1-a | prédicat de tête vrai : admission, registres et ordres admis |
| `blocage_industriel_variable_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `blocage_production_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `capture_de_flotte_vide_sur_monde_protege` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `capture_ordinaire_de_mine_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `chargements_populations_concurrents_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `combat_flotte_vide_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `combat_multilateral_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `compteur_capture_miniere_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `concentration_hors_domaine_convergent` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `conflit_chargement_mp_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `croissance_et_main_d_oeuvre_miniere_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `embuscade_flotte_detruite_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `emigration_et_blocage_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `emigration_et_mine_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `enveloppe_monde_sans_population_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `enveloppe_plusieurs_camps_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `enveloppe_protection_neutre_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `enveloppe_tierce_sur_monde_protege_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `fuite_combat_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `fuite_combat_non_isole_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `industrie_active_miniere_initiale_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `industrie_et_main_d_oeuvre_miniere_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `neutralisation_miniere_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `pillages_concurrents_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `posture_enveloppe_capturee_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `protections_absentes_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `rechargement_mp_commercial_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `repartition_protections_mixtes_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `tir_sur_flotte_ou_depuis_flotte_vide` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `tirs_concentres_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `tirs_concentres_protections_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `traversee_monde_vise_hors_tranche` | structurel | S1-a (PC3) | règle native : D13, blocage suivi, capture et combat complets, partages |
| `industries_detruites_par_tir_hors_tranche` | structurel | S1-b (PC6) | barème croisé unique : levée « autres classes » supprimée |
| `populations_detruites_en_cargaison_hors_tranche` | structurel | S1-b (PC6) | barème croisé unique : levée « autres classes » supprimée |
| `populations_tuees_par_robots_decharges_hors_tranche` | structurel | S1-b (PC6) | barème croisé unique : levée « autres classes » supprimée |
| `populations_tuees_par_tir_hors_tranche` | structurel | S1-b (PC6) | barème croisé unique : levée « autres classes » supprimée |
| `conflit_de_foi_sans_population_hors_tranche` | interaction S2 | PC10, PC11 (I1 à I3) | robots et Foi |
| `convertis_au_dela_de_la_population` | interaction S2 | PC10, PC11 (I1 à I3) | robots et Foi |
| `emigration_robots_et_populations_hors_tranche` | interaction S2 | PC10, PC11 (I1 à I3) | robots et Foi |
| `martyrs_plusieurs_fois_hors_tranche` | interaction S2 | PC14 (I9) | plusieurs Foi |
| `embuscade_multiple_ou_neutre_hors_tranche` | interaction S2 | PC17 (I32) | embuscade et blocage du neutre |
| `attaque_robots_mine_hors_tranche` | interaction S2 | PC18 (I26) | mines |
| `bombe_mine_hors_tranche` | interaction S2 | PC18 (I26) | mines |
| `cargaison_populations_et_mine_hors_tranche` | interaction S2 | PC18 (I26) | mines |
| `emigration_robots_mine_hors_tranche` | interaction S2 | PC18 (I26) | mines |
| `emigration_vers_monde_robotise_hors_tranche` | interaction S2 | PC18 (I26) | mines |
| `mine_robotisee_main_d_oeuvre_hors_tranche` | interaction S2 | PC18 (I26) | mines |
| `tir_monde_mine_hors_tranche` | interaction S2 | PC18 (I26) | mines |
| `surpopulation_a_l_arrivee` | interaction S2 | PC19 (I27) | surpopulation à l'arrivée |
| `surpopulation_et_mine_hors_tranche` | interaction S2 | PC19 (I27) | surpopulation à l'arrivée |
| `bombe_et_attaque_robots_hors_tranche` | interaction S2 | PC20 (I35) | même joueur |
| `emigration_robots_monde_humain_hors_tranche` | interaction S2 | PC20 (I35) | même joueur |
| `emigrations_robots_concurrentes_hors_tranche` | interaction S2 | PC20 (I35) | même joueur |
| `annulation_embuscade_forces_tierces_hors_tranche` | interaction S2 | PC21 (I34) | levées de trajet restantes |
| `annulation_embuscade_possession_changee_hors_tranche` | interaction S2 | PC21 (I34) | levées de trajet restantes |
| `bombe_flotte_videe_hors_tranche` | interaction S2 | PC21 (I34) | levées de trajet restantes |
| `embuscade_revisite_extremite_hors_tranche` | interaction S2 | PC21 (I34) | levées de trajet restantes |
| `dechargement_sur_monde_robotise_hors_tranche` | interaction S2 | PC22 (I29) | humains sur un monde robotisé |
| `capture_par_conversion_hors_tranche` | interaction S3 | PC23 (I17) | pillage et conversion |
| `cargaison_cadeau_hors_tranche` | interaction S3 | PC24 (I18) | piratage et cadeau d'une flotte chargée |
| `cargaison_piratage_hors_tranche` | interaction S3 | PC24 (I18) | piratage et cadeau d'une flotte chargée |
| `avance_miniere_meva_hors_tranche` | interaction S3 | PC25 (I13, I14) | MEVA dans la chaîne principale |
| `cargaison_et_meva_hors_tranche` | interaction S3 | PC25 (I13, I14) | MEVA dans la chaîne principale |
| `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` | interaction S3 | PC25 (I13, I14) | MEVA dans la chaîne principale |
| `nommage_monde_hors_tranche` | interaction S3 | PC25 (I13, I14) | MEVA dans la chaîne principale |
| `emigration_trou_noir_hors_tranche` | interaction S3 | PC30 (I28) | trous noirs |
| `collection_de_tresors_hors_tranche` | interaction S3 | PC31 (I20, I21) | trésors des nouvelles classes |
| `contenant_de_tresor_non_statique` | interaction S3 | PC31 (I20, I21) | trésors des nouvelles classes |
| `famille_de_tresors_hors_tranche` | interaction S3 | PC31 (I20, I21) | trésors des nouvelles classes |
| `attaque_robots_cargaison_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `attaque_robots_flotte_videe_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `bombe_cargaison_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `capacite_logistique_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `capture_et_industrie_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `cargaison_pc_insuffisante` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `cargaison_populations_et_bombe_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `cargaison_transfert_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `conflit_de_ressource_transfert` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `conflit_de_ressource_transfert_flotte` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `deplacement_hors_saut_direct` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `emigration_convertis_insuffisants` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `emigration_non_convertis_insuffisants` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `emigration_populations_insuffisantes` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `emigration_robots_monde_d_autrui_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `interaction_en_trajet_hors_tranche` | information cachée | S1-c (garde) | dépend d'un monde non observé ou des ordres d'autrui |
| `monde_vide_apres_emigration` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `monde_vide_apres_emigration_de_robots_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `monde_vide_apres_transformation_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `ordres_mp_multiples_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `propriete_du_marche_hors_tranche` | information cachée | S1-c (garde) | dépend d'un monde non observé ou des ordres d'autrui |
| `protection_de_monde_neutre_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `protections_non_admissibles_au_poids_14` | information cachée | S1-c (garde) | dépend d'un monde non observé ou des ordres d'autrui |
| `quantite_chargement_mp_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `quantite_dechargement_mp_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `tir_protections_flotte_vide_hors_tranche` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |
| `traversee_trou_noir_hors_tranche` | information cachée | S1-c (garde) | dépend d'un monde non observé ou des ordres d'autrui |
| `up_au_dela_du_plafond` | information cachée | S1-c (garde) | ordre propre prévisible : refus du dépôt |

#### 5.8.3 Mesure du générateur (fin de S1-a)

`PYTHONPATH=src:tests python3 tests/partie_complete_mesure.py <graine> 100 -1 5 --reprise` pour les graines 1, 2
et 3 : 300 parties de 7 à 10 joueurs (2 520 joueurs, chaque classe au moins une fois), 40 à 70 mondes, 5 à 10 tours
d’amorce par des joueurs scriptés, puis 5 tours de fuzz.

| Mesure | Valeur |
| --- | --- |
| Parties complètes / arrêtées | 289 / 11 (les 11 : ouverture du tour suivant refusée, `surpopulation_et_mine_hors_tranche`) |
| Lots de fuzz acceptés par la garde (ordres) | 10 893 (84 210) |
| Lots seuls qui lèvent (SEUL, NBL-D70) | 934 (8,6 % des lots acceptés) |
| Tours combinés résolus / levés | 3 695 / 1 447 (amorce 632 sur 2 239, fuzz 815 sur 1 456) |
| Rejeu identique | 3 684 sur 3 684 tours résolus |
| Reprises identiques | 3 690 sur 3 695 ; 5 `point_de_reprise_incoherent` (barème, § 5.8.1) |
| Fuites de projection | 0 |

Levées par code (lots seuls : SEUL ; lots seuls dues à un monde non observé ou à une information cachée ; tours
combinés levés, amorce et fuzz ; ouvertures refusées) :

| Code | Catégorie | SEUL | Non observé / caché | Tours combinés | Ouvertures |
| --- | --- | --- | --- | --- | --- |
| `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` | interaction S3 | 658 | 26 | 935 | 0 |
| `cargaison_et_meva_hors_tranche` | interaction S3 | 196 | 0 | 284 | 0 |
| `dechargement_sur_monde_robotise_hors_tranche` | interaction S2 | 32 | 0 | 69 | 0 |
| `surpopulation_et_mine_hors_tranche` | interaction S2 | 5 | 5 | 56 | 11 |
| `traversee_trou_noir_hors_tranche` | information cachée | 0 | 19 | 49 | 0 |
| `industries_detruites_par_tir_hors_tranche` | structurel | 9 | 0 | 13 | 0 |
| `convertis_sur_monde_robotise_hors_tranche` | interaction S2 | 11 | 0 | 7 | 0 |
| `convertis_au_dela_de_la_population` | interaction S2 | 12 | 0 | 4 | 0 |
| `quantite_chargement_mp_hors_tranche` | information cachée | 0 | 0 | 13 | 0 |
| `cargaison_transfert_hors_tranche` | information cachée | 3 | 0 | 5 | 0 |
| `embuscade_revisite_extremite_hors_tranche` | interaction S2 | 0 | 1 | 6 | 0 |
| `populations_tuees_par_tir_hors_tranche` | structurel | 4 | 0 | 2 | 0 |
| `propriete_du_marche_hors_tranche` | information cachée | 3 | 0 | 2 | 0 |
| `populations_detruites_en_cargaison_hors_tranche` | structurel | 1 | 2 | 2 | 0 |

Par catégorie, les 934 levées SEUL se répartissent en interaction S3 854, interaction S2 60, structurel 14,
information cachée 6. Les deux premières lignes sont un seul défaut : une MEVA de l’Explorateur sur une flotte
chargée (de populations : la garde interne `cargaison_populations_et_perte_de_vaisseaux`, « inatteignable » dans la
chaîne principale, lève après coup ; de MP : `cargaison_et_meva`). Toutes les levées SEUL échantillonnées sont des
Explorateurs, et la réduction (`ddmin`) laisse le seul ordre « E » (exemple : partie 10000, tour 7, J0). Le joueur
connaît sa cargaison : c’est la première chose que la garde S1-c doit refuser, avant l’arbitrage PC25 (S3).

#### 5.8.4 Non-régression des profils existants

- `tests/partie_complete_matrice.py --comparer /tmp/s1/base/src src` : 103 profils, 20 703 cellules (prédicats,
  actions, type de joueur au combat, règles de blocus), identiques à `main` 289413f ; seule clé nouvelle,
  `complete_supported`, fausse pour tous.
- Différentiels contre une copie de 289413f, chaque côté dans son processus : `parite_fuzz.py 300 --traces` (bases
  20261213 et 7, avec et sans `--pirates`), `tours_combines_mesure.py scenes 8 1500 --traces`,
  `robotron_mi_partie.py 11 40 -1 5 <mode>` (modes par défaut, `robots`, `bombe`, `robotron-tirs`) : identiques
  octet pour octet. `robotron_mi_partie` en mode `robots` doit être lancé avec `PYTHONHASHSEED` fixé : l’ordre
  d’insertion de son compteur `CODES` varie d’un processus à l’autre, sur `main` comme sur la branche.

#### 5.8.5 Priorités

- **S1-b (guerre et barème)** : un module unique des destructions (PC6, PC7 corrigé) et un contrôle unique de
  `populations_detruites` dans le point de reprise (5 faux refus) ; levées « autres classes » ; points des
  embuscades du Robotron et du Missionnaire (PC4) ; Explorateur en guerre (PC5). *Réalisé : § 5.8.6.*
- **S1-c (garde et reprise)** : refuser au dépôt la MEVA d’une flotte chargée (91 % des levées SEUL), puis
  `dechargement_sur_monde_robotise`, `convertis_sur_monde_robotise`, `convertis_au_dela_de_la_population`,
  `cargaison_transfert`, `propriete_du_marche` ; garde des sept classes et relâchements NBL-D250 (`gardes_mesure.py
  complet`) ; contrôles `_valid_*` réunis. *Réalisé : § 5.8.7.*
- **S2** : `surpopulation_et_mine` (11 parties arrêtées à l’ouverture), robots et convertis sur un même monde.

#### 5.8.6 Lot S1-b réalisé : guerre et barème croisé unique

Décisions NBL-D282 à NBL-D286. Blocs 5 (points des embuscades, Explorateur en guerre) et 6 (barème croisé unique).

- **Barème (NBL-D282)** : module `nebula.destruction_scores` (`Destruction` : auteur, moyen, nature, nombre, victime,
  monde ; `destruction_motives`, `holy_destruction`, traces `bareme:<moyen>:<nature>[:jihad]`), appelé dans
  `complet/1` seulement. Moyens : `tir`, `tir_protections`, `tir_monde`, `embuscade`, `robots`, `bombe`,
  `cargaison` ; natures : vaisseaux, populations humaines, industries. La résolution verse les destructions des tirs,
  embuscades et cargaisons au fil du poids 14 ; celles des robots et des bombes sont lues sur leurs évènements ; le
  barème remplit ensuite les comptes que la publication des motifs lit déjà (noms de motifs inchangés). Les levées
  `populations_tuees_par_tir_hors_tranche`, `industries_detruites_par_tir_hors_tranche`,
  `populations_tuees_par_robots_decharges_hors_tranche` et `populations_detruites_en_cargaison_hors_tranche` ne jouent
  plus dans `complet/1` (elles restent dans les autres profils et dans le tableau du § 5.8.2, ligne « S1-b »).
- **Embuscades (NBL-D283)** : chaque part de VC et VT détruite est une destruction de l'auteure (flotte ou
  protections) : Robotron +2, Missionnaire −1 (+2 contre la cible de son Jihad).
- **Bombe du Missionnaire (NBL-D274)** : −100 et −1 par population, industrie, VI et VP, ou, sur un monde de la cible
  de son Jihad, ni pénalité ni −1, mais +2 par destruction.
- **Point de reprise (NBL-D284)** : `_valid_complete_destructions` remplace dans `complet/1` les contrôles de motifs
  de `_valid_result_world_fire`, `_valid_missionary_world_fire`, `_valid_result_robot_cargo` et
  `_valid_destroyed_populations` : traces recoupées moyen par moyen avec les évènements publiés, Jihad recalculé,
  motifs recalculés et comparés.
- **Explorateur en guerre (NBL-D286)** : rien ne manquait (postures, captures, tirs déjà admis ; observation et PE lus
  sur l'état final, après piratage et cadeaux) ; −1 par population détruite par le barème ; test ajouté.
- **Oracle de points (NBL-D285)** : `oracle_points` dans `tests/partie_complete_mesure.py`.

**Mesure** (`PYTHONHASHSEED=0 PYTHONPATH=src:tests python3 tests/partie_complete_mesure.py <graine> 100 -1 5
--reprise`, graines 1, 2 et 3 ; « avant » : bbdf670, fin de S1-a, relancé à l'identique du § 5.8.3). Les parties
divergent dès la première destruction autrement comptée (tirages du générateur), d'où des totaux voisins mais non
identiques.

| Mesure | Avant (S1-a) | Après (S1-b) |
| --- | --- | --- |
| Parties complètes / arrêtées | 289 / 11 | 287 / 13 (12 `surpopulation_et_mine`, 1 `convertis_sur_monde_robotise`, interactions S2) |
| Lots de fuzz acceptés (ordres) | 10 893 (84 210) | 11 174 (86 941) |
| Lots seuls qui lèvent (SEUL) | 934 | 939 |
| dont codes « structurel » (S1-b) | 14 | 0 |
| Tours combinés résolus / levés | 3 695 / 1 447 | 3 728 / 1 446 |
| Rejeu identique | 3 684 sur 3 684 | 3 715 sur 3 715 |
| Reprises identiques | 3 690 sur 3 695 (5 faux refus) | 3 727 sur 3 727 (0 faux refus) |
| Oracle de points (joueur × tour) | — | 32 016 sans écart, 0 écart ; 382 avec un motif du barème non nul |
| Fuites de projection | 0 | 0 |

Levées SEUL par code (SEUL ; monde non observé ou information cachée ; tours combinés levés ; ouvertures refusées) :

| Code | Avant | Après |
| --- | --- | --- |
| `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` | 658 ; 26 ; 935 ; 0 | 662 ; 17 ; 943 ; 0 |
| `cargaison_et_meva_hors_tranche` | 196 ; 0 ; 284 ; 0 | 207 ; 0 ; 302 ; 0 |
| `dechargement_sur_monde_robotise_hors_tranche` | 32 ; 0 ; 69 ; 0 | 40 ; 0 ; 96 ; 0 |
| `surpopulation_et_mine_hors_tranche` | 5 ; 5 ; 56 ; 11 | 10 ; 6 ; 51 ; 12 |
| `traversee_trou_noir_hors_tranche` | 0 ; 19 ; 49 ; 0 | 0 ; 14 ; 37 ; 0 |
| `industries_detruites_par_tir_hors_tranche` | 9 ; 0 ; 13 ; 0 | 0 ; 0 ; 0 ; 0 |
| `convertis_sur_monde_robotise_hors_tranche` | 11 ; 0 ; 7 ; 0 | 7 ; 0 ; 3 ; 1 |
| `convertis_au_dela_de_la_population` | 12 ; 0 ; 4 ; 0 | 8 ; 0 ; 1 ; 0 |
| `quantite_chargement_mp_hors_tranche` | 0 ; 0 ; 13 ; 0 | 0 ; 0 ; 7 ; 0 |
| `cargaison_transfert_hors_tranche` | 3 ; 0 ; 5 ; 0 | 1 ; 0 ; 1 ; 0 |
| `embuscade_revisite_extremite_hors_tranche` | 0 ; 1 ; 6 ; 0 | 0 ; 1 ; 2 ; 0 |
| `populations_tuees_par_tir_hors_tranche` | 4 ; 0 ; 2 ; 0 | 0 ; 0 ; 0 ; 0 |
| `propriete_du_marche_hors_tranche` | 3 ; 0 ; 2 ; 0 | 3 ; 0 ; 2 ; 0 |
| `populations_detruites_en_cargaison_hors_tranche` | 1 ; 2 ; 2 ; 0 | 0 ; 0 ; 0 ; 0 |
| `mine_robotisee_main_d_oeuvre_hors_tranche` | 0 ; 0 ; 0 ; 0 | 1 ; 0 ; 1 ; 0 |

**Non-régression** : `tests/partie_complete_matrice.py --comparer /tmp/s1b/base/src src` IDENTIQUE (base bbdf670) ;
différentiels octet pour octet contre bbdf670, chaque côté dans son processus, `PYTHONHASHSEED=0` :
`parite_fuzz.py 300 --traces` (bases 20261213 et 7, avec et sans `--pirates`), `tours_combines_mesure.py scenes 8
1500 --traces`, `robotron_mi_partie.py 11 40 -1 5` en modes `bombe`, `robotron-tirs` et `cargaison`,
`reprise_lot_q_mesure.py 1 300` : identiques.

**Limites** : le générateur exerce peu de destructions (382 joueur-tours avec un motif du barème non nul sur 32 016) ;
les cas rares (embuscade d'un Missionnaire en Jihad, bombe du Missionnaire, robots d'une autre classe) sont couverts
par `tests/test_partie_complete_bareme.py`. Les humains tués en défense par des robots (Q16) n'ont pas de victime
nommée, donc pas de +2 de Jihad.

**Priorités pour S1-c** : refuser au dépôt la MEVA d'une flotte chargée (`cargaison_populations_et_perte_de_vaisseaux`
et `cargaison_et_meva` : 869 des 939 levées SEUL), puis `dechargement_sur_monde_robotise`, `convertis_sur_monde_robotise`,
`convertis_au_dela_de_la_population`, `propriete_du_marche`, `cargaison_transfert` ; garde des sept classes et
relâchements NBL-D250 (`gardes_mesure.py complet`) ; contrôles `_valid_*` réunis (bloc 8), dont le recalcul du combat
du poids 14 (NBL-D226) qui rendrait exactes les parts d'un tir concentré au point de reprise.

#### 5.8.7 Lot S1-c réalisé : garde du dépôt des sept classes et point de reprise des registres réunis

Décisions NBL-D287 à NBL-D301. Blocs 7 (garde du dépôt, NBL-D70, sur tout `complet/1`) et 8 (contrôles `_valid_*`
réunis). Tout changement est gardé par `complete_supported` ; aucun paramètre nouveau.

- **Garde (NBL-D287 à NBL-D296, NBL-D299 à NBL-D301)** : module `nebula._complete_guard`, appelé par
  `knowledge.validate` dans `complet/1` seulement, donc aussi par l'aperçu et le brouillon. Refus au pire cas, sur la vue
  publiée et la fiche (classe, CAR) : MEVA d'une flotte chargée (`cargaison_et_meva_hors_tranche`, MP et populations ;
  sans fiche, condition `place_apres_meva_a_verifier`) ; déchargement de populations sur un monde robotisé ; flotte du
  Missionnaire en guerre sur un monde robotisé ; bombe sur un monde où vivent des convertis ; livraison du Marchand sur
  un marché neutre ou dont la possession peut changer ; cessions du poids 11 d'une flotte chargée de MP à la CAR de la
  fiche ; cadeau d'une flotte chargée de populations ; MEVA CM sur un monde surpeuplé (`surpopulation_et_mine`) ou sur
  un monde robotisé à industries (`mine_robotisee_main_d_oeuvre`) ; flotte chargée de populations exposée au piratage
  (`cargaison_et_piratage_hors_tranche` : mise en paix, départ ou dépense de vaisseaux en guerre, arrivée, chargement,
  « E : j » sur une orbite où une flotte d'autrui publiée peut être un Pirate en guerre au triple des défenseurs). Dans
  `combat_guard`, la place du chargement de MP retire les VC des MEVA (NBL-D295).
- **Relâchement (NBL-D300, NBL-D250)** : chargements de MP partagés au poids 13 dans `complet/1` (`allocate`) : seule
  la quantité explicite contre la place au plus bas est contrôlée (`conflit_chargement_mp_hors_tranche` ne joue plus :
  11 refus excessifs sur 12 dans l'échantillon de 15 parties avant le relâchement). Aucun autre : les autres refus
  excessifs reposent sur une information cachée ou un pire cas que l'échantillon ne réfute pas (des levées réelles
  subsistent dans chaque code relâchable, voir le tableau).
- **Moteur (NBL-D298)** : division par zéro du partage d'une cargaison de robots au combat (plantage), corrigée dans
  `complet/1`.
- **Point de reprise (NBL-D297, bloc 8)** : tous les `_valid_*` s'appliquent déjà ensemble dans `complet/1` ;
  `_valid_complete_registers` ferme les trois familles que les contrefaçons croisées laissaient passer (propriétaire
  final d'une flotte, motifs d'état et total du score, registre de l'Explorateur avec avance minière recalculée). Le
  recalcul du combat du poids 14 (NBL-D226) reste hors du lot : limite documentée (§ 7).
- **Outils** : `tests/partie_complete_mesure.py` classe chaque levée d'un lot seul (lot seul puis 3 tours sans ordre)
  en `SEUL`, `monde_non_observe`, `information_cachee` (cargaison d'autrui, ordres de piratage d'un Pirate dont
  « E : j ») ou `avance_miniere_non_publiee` (excuse retirée par la revue de S1, NBL-D307, § 5.8.9) ; il compte les refus du dépôt par code (`REFUS`), donne un échantillon
  réduit par code (`--- SEUL`) et classe les tours combinés levés ; `--contrefacons` résout, publie et reprend une
  contrefaçon par registre sur chaque tour réel. `tests/gardes_mesure.py complet <graine> <parties>` : codes de la garde
  contournables un à un, refus excessifs et levées des lots acceptés.

**Mesure du générateur** (`PYTHONHASHSEED=0 PYTHONPATH=src:tests python3 tests/partie_complete_mesure.py <graine> 100
-1 5 --reprise`, graines 1, 2 et 3 ; « avant » : même générateur sur 6215e6e, fin de S1-b, graines 1 à 3). Les parties
divergent dès le premier lot refusé autrement.

| Mesure | Avant (6215e6e) | Après (S1-c) |
| --- | --- | --- |
| Parties complètes / arrêtées | 287 / 13 | 297 / 3 (`surpopulation_et_mine` à l'ouverture, S2) |
| Lots de fuzz acceptés (ordres) | 11 174 (86 941) | 11 391 (82 811) |
| Lots seuls qui lèvent, classés `SEUL` (levée réelle) | 926 | 0 |
| dont `cargaison_populations_et_perte_de_vaisseaux` / `cargaison_et_meva` | 656 / 207 | 0 / 0 |
| dont `dechargement_sur_monde_robotise` / `convertis_au_dela_de_la_population` / `convertis_sur_monde_robotise` | 40 / 8 / 7 | 0 / 0 / 0 |
| dont `propriete_du_marche` / `surpopulation_et_mine` / `cargaison_transfert` / `mine_robotisee_main_d_oeuvre` | 3 / 3 / 1 / 1 | 0 / 0 / 0 / 0 |
| Lots seuls qui lèvent, hors `SEUL` (monde non observé ; information cachée ; avance minière non publiée) | 38 ; 6 ; 7 | 36 ; 4 ; 3 |
| Tours combinés résolus / levés (bots ; fuzz) | 3 715 / 1 446 (625 ; 821) | 3 688 / 153 (106 ; 47) |
| Rejeu identique | 3 715 sur 3 715 | 3 688 sur 3 688 |
| Reprises identiques | 3 727 sur 3 727 (0 faux refus) | 3 691 sur 3 691 (0 faux refus) |
| Oracle de points | 0 écart | 0 écart |

Après, toutes graines : levées d'un lot seul rangées hors de `SEUL` : 36 « monde non observé » (19
`cargaison_populations_et_perte_de_vaisseaux`, 14 `traversee_trou_noir`, 2 `surpopulation_et_mine`, 1
`surpopulation_a_l_arrivee`, 1 `interaction_en_trajet`), 4 « information cachée » (piratage par un Pirate d'une flotte
d'autrui dont la cargaison n'est pas publiée, PC24, lot S3), 3 « avance minière non publiée » (MEVA CM dont l'avance
n'est connue qu'au tour suivant, `surpopulation_et_mine` au tour +2, PC25/PC32, lot S2). Tours combinés levés (153) :
`surpopulation_et_mine` 56, `cargaison_populations_et_perte_de_vaisseaux` 52 (interactions entre joueurs : tir, piratage,
cargaisons d'autrui), `traversee_trou_noir` 40, `embuscade_revisite_extremite` 2, `surpopulation_a_l_arrivee` 2,
`interaction_en_trajet` 1.

Refus du dépôt par les codes de S1-c (après, 3 × 100 parties, lots de fuzz) : `cargaison_et_meva` 1 526,
`cargaison_transfert` 993, `cargaison_et_piratage` 479, `surpopulation_et_mine` 354, `dechargement_sur_monde_robotise`
283, `cargaison_cadeau` 173, `propriete_du_marche` 103, `convertis_au_dela_de_la_population` 88,
`convertis_sur_monde_robotise` 32, `mine_robotisee_main_d_oeuvre` 1 ; `quantite_chargement_mp` 1 973 (au lieu de
`conflit_chargement_mp`, qui ne joue plus).

**Garde mesurée** (`PYTHONHASHSEED=0 PYTHONPATH=src:tests python3 tests/gardes_mesure.py complet <graine> 100`,
graines 1 à 3 ; 1 200 tours, 9 201 lots acceptés) : aucune levée réelle d'un lot accepté (53 levées « non observé ») ;
avant NBL-D301, une levée réelle (graine 2, « F_f P » d'une flotte chargée face à un Pirate), puis deux (« E : j »).
Par code contourné (lots refusés ; refus excessifs ; levées réelles ; levées non observées ; contournement
insuffisant) :

| Code | Refusés | Excessifs | Levées réelles | Non observé | Insuffisant |
| --- | --- | --- | --- | --- | --- |
| `arrivee_en_guerre_monde_non_observe_hors_tranche` | 493 | 379 | 0 | 5 | 109 |
| `attaque_robots_cargaison_hors_tranche` | 35 | 2 | 30 | 0 | 3 |
| `attaque_robots_flotte_videe_hors_tranche` | 13 | 2 | 10 | 0 | 1 |
| `attaque_robots_reservee_au_robotron` | 28 | 0 | 24 | 0 | 4 |
| `bombe_cargaison_hors_tranche` | 146 | 77 | 47 | 0 | 22 |
| `bombe_flotte_videe_hors_tranche` | 5 | 0 | 5 | 0 | 0 |
| `budget_sous_blocage_hors_tranche` | 1 | 0 | 0 | 0 | 1 |
| `cargaison_cadeau_hors_tranche` | 63 | 6 | 40 | 0 | 17 |
| `cargaison_et_meva_hors_tranche` | 822 | 115 | 478 | 1 | 228 |
| `cargaison_et_piratage_hors_tranche` | 167 | 123 | 7 | 6 | 31 |
| `cargaison_transfert_hors_tranche` | 638 | 23 | 411 | 0 | 204 |
| `convertis_au_dela_de_la_population` | 3 | 0 | 2 | 0 | 1 |
| `convertis_sur_monde_robotise_hors_tranche` | 15 | 3 | 9 | 0 | 3 |
| `dechargement_sur_monde_robotise_hors_tranche` | 15 | 0 | 9 | 0 | 6 |
| `dep_insuffisant` | 9 | 0 | 5 | 1 | 3 |
| `interaction_en_trajet_hors_tranche` | 141 | 82 | 19 | 14 | 26 |
| `mine_robotisee_main_d_oeuvre_hors_tranche` | 2 | 2 | 0 | 0 | 0 |
| `niveau_ali_hors_tranche` | 1 | 1 | 0 | 0 | 0 |
| `propriete_du_marche_hors_tranche` | 13 | 4 | 8 | 0 | 1 |
| `quantite_chargement_mp_hors_tranche` | 1305 | 127 | 865 | 1 | 312 |
| `quantite_dechargement_mp_hors_tranche` | 10 | 0 | 9 | 0 | 1 |
| `surpopulation_a_l_arrivee` | 63 | 4 | 48 | 0 | 11 |
| `surpopulation_et_mine_hors_tranche` | 115 | 39 | 43 | 11 | 22 |
| `up_au_dela_du_plafond` | 36 | 0 | 26 | 0 | 10 |
| `vc_d_attaque_insuffisants` | 31 | 1 | 25 | 0 | 5 |
| `vc_de_bombe_insuffisants` | 58 | 45 | 3 | 0 | 10 |

**Contrefaçons croisées** (`partie_complete_mesure.py 4 20 -1 5 --contrefacons --reprise`) : 20 parties, 247 tours réels, 2 228 contrefaçons de
17 familles (convertis, robots ajoutés ou retirés, monde bombé, cargaisons N, C et R, compteur, croissance et avance
minière de l'Explorateur, propriétaire final d'une flotte, motifs `flottes_possedees`, `mondes_possedes`, `populations`,
`localisations`, `vaisseaux_detruits`, `bombes_larguees`) : toutes refusées, à la publication ou à la reprise ; 247
reprises légitimes identiques, 0 écart de l'oracle.

**Non-régression** : `tests/partie_complete_matrice.py --comparer /tmp/s1c/base/src src` IDENTIQUE (base 6215e6e) ;
différentiels octet pour octet contre 6215e6e, chaque côté dans son processus, `PYTHONHASHSEED=0` :
`parite_fuzz.py 300 --traces` (bases 20261213 et 7, avec et sans `--pirates`), `tours_combines_mesure.py scenes 8
1500 --traces`, `robotron_mi_partie.py 11 40 -1 5` en modes `bombe`, `robotron-tirs`, `cargaison` et `attaque`,
`reprise_lot_q_mesure.py 1 300`, `gardes_mesure.py` familles `robotron`, `missionnaire`, `parite`, `parite-pirates`
et `dxr` : identiques.

**Limites** : refus excessifs du pire cas (piratage : classe et posture d'autrui inconnues, environ trois refus sur
quatre ; MEVA et cessions : dépenses comptées même si la résolution les refuse) ; information cachée (mondes non
observés, ordres et cargaisons d'autrui) ; avance minière non publiée ; combat du poids 14 non recalculé au point de
reprise (NBL-D226).

**Priorités pour S1-d** : finale (`terminal_turn_supported`, classement et publication de fin de partie) et simulations
massives (générateur à plusieurs centaines de parties par graine, galaxie de taille réelle, avec `--reprise` et
`--contrefacons`) ; puis S2 (`surpopulation_et_mine` : 56 tours combinés levés, ouvertures arrêtées ; avance minière
publiée) et S3 (piratage d'une cargaison de populations, PC24 ; relâcher `cargaison_et_piratage` par la classe
publiée).

#### 5.8.8 Fin du lot S1 : finale et simulations massives (lot S1-d)

Décisions NBL-D302 à NBL-D305. Blocs 9 (finale, PC9) et 10 (générateur, petit et moyen format), puis mesures de fin de
lot du § 5.3. Le moteur n'est pas modifié ; les seuls changements de `src/` sont des contrôles du point de reprise,
gardés par `complete_supported` ; aucun paramètre nouveau, aucun lanceur.

- **Finale (NBL-D302, NBL-D303)** : la chaîne principale portait déjà le tour terminal, les bonus finaux et l'archive
  privée (lots 14c, T09c.5, T09c.6) ; `complet/1` en hérite. Vérifié pour les sept classes : le dernier tour se résout
  comme un autre, les registres des nouvelles classes y sont mis au point (compteurs du Jihad, mondes robotisés,
  compteurs E, mémoire et PE de l'Explorateur), et seuls s'ajoutent les bonus de R02 : musées (1 000), familles (100 à
  2 350) pour l'Antiquaire, tomes (500 à 3 500) et catégories recherchées (500, ou 1 500 à l'Antiquaire) pour toutes
  les classes. Aucun autre bonus : ni PE restants, ni compteurs, ni mondes robotisés. Classement déduit des totaux du
  dernier tour publié, ex æquo sans départage ; chacun ne lit que sa place et son total, après la publication du
  dernier tour seulement ; la publication ne prépare aucun avis (étape séparée) ; après la fin, ni ouverture, ni dépôt,
  ni échange.
- **Point de reprise (NBL-D304)** : la reprise acceptait des bonus inventés, des motifs de trésor ou d'état augmentés
  ou retirés, un motif inconnu ou doublé, un registre du Jihad contrefait et des points de mises en valeur augmentés.
  `_valid_complete_final_scores` (vocabulaire fermé, motifs par classe, trésors et bonus recalculés, bonus au dernier
  tour seulement), motifs d'état exigés, registre du Jihad refait (`settle_counters`), points des MEVA repartagés
  (`_meva_points`). Le classement n'étant pas conservé, le contrefaire revient à contrefaire un total ou un motif.
- **Générateur (NBL-D305)** : `--jusqu-a-la-finale` (finale vérifiée par le cumul des scores publiés, oracle des
  trésors et des bonus, reprise de la partie finie, tour suivant refusé), `--moyen` (12 à 16 joueurs, 150 à 300 mondes),
  `--tresors=mondes|flottes`, contrefaçons de la finale (`final_forgeries`). Classement des levées d'un lot seul : les
  émigrations « E x P », « E x C » et de robots vers un monde non observé ce tour rejoignent « monde non observé »,
  comme « E x N » ; un trésor que le rapport ne publie pas donne `tresor_non_publie`.

**Mesures de fin de lot** (tableau du § 5.3 ; `PYTHONHASHSEED=0`, une graine par processus, branche au commit de ce lot ;
graines nouvelles) :

| Outil | Mesure | Critère | Résultat |
| --- | --- | --- | --- |
| `partie_complete_matrice.py --comparer /tmp/s1d/main/src src` | 103 profils, 20 703 cases | identique à `main` | IDENTIQUE ; seuls ajouts : `COMPLETE_PROFILE`, `complete_supported` (faux pour tous les profils existants) |
| `parite_fuzz.py 300 --traces`, bases 20261213, 7 et 99 ; `--pirates` ; `--profils=alliances/1,embuscade-orbite/1,traversee-trou-noir/1` | différentiel contre `main` 289413f | octet pour octet | 9 traces (3 bases × sans option, `--pirates`, `--profils`) identiques octet pour octet |
| `tours_combines_mesure.py scenes 8 3000 --traces` ; `parties 21 10 --traces` | différentiel | octet pour octet | identiques octet pour octet (traces et compteurs de la sortie d'erreur) |
| `robotron_mi_partie.py 11 40 -1 5 <mode>`, onze modes ; `reprise_lot_q_mesure.py 1 300` | différentiel | identiques ; 0 faux refus | 11 sorties identiques octet pour octet ; `reprise_lot_q_mesure` identique : 3 531 reprises, 0 faux refus |
| `partie_complete_mesure.py <graine> 100 -1 5 --reprise`, graines 101 à 103 (petit format, 300 parties, 2 553 joueurs) | lots seuls, tours combinés, rejeu, reprise, oracle, fuites | 0 levée « SEUL » ; rejeu identique ; 0 faux refus ; 0 écart ; 0 fuite | 297 parties complètes, 3 arrêtées (`surpopulation_et_mine` à l'ouverture, S2) ; 11 305 lots de fuzz (82 236 ordres) ; **0 « SEUL »** ; 3 720 rejeux identiques sur 3 720 ; 3 723 reprises identiques, **0 faux refus** ; oracle de points **0 écart** sur 31 714 scores (454 non nuls) ; **0 fuite** |
| `… <graine> 20 -1 5 --reprise --jusqu-a-la-finale`, graines 104 à 106 (60 parties, trésors sur des mondes) | finale | classement et bonus exacts ; reprise de la fin | 59 finales (1 partie arrêtée avant, `surpopulation_et_mine`) ; 506 classements sur 506 (77 ex æquo) ; oracle des trésors 0 écart sur 6 394 scores (bonus non nuls : 30 collections, 23 musées, 14 tomes, 5 familles) ; 59 reprises de la partie finie identiques ; 59 ouvertures après la fin refusées ; 747 reprises, 0 faux refus ; 1 « SEUL » (trésor, S3) |
| `… <graine> 20 -1 5 --reprise --moyen`, graines 111 et 112 (40 parties, 556 joueurs, 8 831 mondes) | format moyen | comme le petit format | 39 complètes, 1 arrêtée (`surpopulation_et_mine`) ; 2 403 lots (16 771 ordres) ; **0 « SEUL »** ; 512 rejeux identiques ; 513 reprises, 0 faux refus ; oracle 0 écart |
| `… 113 20 -1 5 --reprise --moyen --jusqu-a-la-finale` (20 parties, 275 joueurs) | finale au format moyen | comme ci-dessus | 20 finales ; 275 classements sur 275 (79 ex æquo) ; oracle des trésors 0 écart ; 254 reprises, 0 faux refus ; 0 « SEUL » |
| `… 108 10 -1 5 --reprise --contrefacons` | contrefaçons des registres (S1-c) | toutes refusées | 127 tours réels, 1 075 contrefaçons de 17 familles, toutes refusées ; 127 reprises légitimes |
| `… 107 8 -1 3 --reprise --contrefacons --jusqu-a-la-finale` | contrefaçons de la finale | toutes refusées | 8 finales exactes (69 classements) ; 82 tours réels, 1 399 contrefaçons de 70 familles, dont 624 des 54 familles de la finale sur les deux derniers tours (classement, bonus inventés, motifs augmentés ou retirés, motif inconnu ou doublé, Jihad, PE et mémoire de l'Explorateur) : **toutes refusées** ; 82 reprises légitimes |
| `gardes_mesure.py complet <graine> 100`, graines 101 à 103 | refus excessifs et levées | aucune levée d'un lot accepté | 1 200 tours, 9 225 lots acceptés (67 698 ordres) : **0 levée réelle**, 46 « non observé » ; tableau ci-dessous |

Temps : environ 9 min 30 pour 100 parties au petit format avec `--reprise`, 5 min 30 pour 20 parties au format moyen
(une partie moyenne : 14 joueurs, 221 mondes), 11 min pour 10 parties avec `--contrefacons`.

**Levées comptées** (interactions déjà classées, § 5.8.2 ; aucune n'est nouvelle) :

- *Petit format, 300 parties.* Lots seuls hors « SEUL » : 56 « monde non observé » (36
  `cargaison_populations_et_perte_de_vaisseaux`, 16 `traversee_trou_noir`, 2 `surpopulation_et_mine`, 2
  `embuscade_revisite_extremite`), 8 « information cachée » (7 piratages d'une cargaison non publiée, PC24, S3 ; 1
  `surpopulation_et_mine` au tour +3), 1 « avance minière non publiée » (PC25, PC32). Tours combinés : 161 levés sur
  3 723 (bots 103, fuzz 58) : `cargaison_populations_et_perte_de_vaisseaux` 62, `traversee_trou_noir` 52,
  `surpopulation_et_mine` 41, `embuscade_revisite_extremite` 4, `interaction_en_trajet` 2 (S1-c : 153 sur 3 688).
- *Format moyen, 40 parties.* Lots seuls : 5 « monde non observé » ; tours combinés : 21 levés sur 513
  (`surpopulation_et_mine` 17, `cargaison_populations_et_perte_de_vaisseaux` 3, `traversee_trou_noir` 1). Les joueurs se
  rencontrent moins en 5 à 10 tours d'amorce sur 150 à 300 mondes.
- *Trésors (PC31, S3).* Avec des trésors sur des mondes (80 parties jusqu'à la finale, petit et moyen format) : 422
  tours combinés levés sur 1 001, dont 375 `contenant_de_tresor_non_statique` (monde à trésor pris par émigration,
  conversion ou robots) ; lots seuls : 168 `tresor_non_publie`, 33 « monde non observé », 1 « avance minière », et 1
  « SEUL » : la bombe d'un Marchand sur son propre monde à trésor (I20). Avec des trésors sur des flottes
  (`… 114 10 -1 5 --reprise --jusqu-a-la-finale --tresors=flottes`) : les 126 tours combinés lèvent, et 267 lots seuls
  sur 339 (169 « SEUL » : sondage, cession ou construction de coques d'une flotte porteuse, dont 2 dont la première
  levée est une émigration vers un monde non observé) ; les 10 finales, vidées de leurs lots, restent exactes.

**Garde mesurée** (`gardes_mesure.py complet`, graines 101 à 103 ; lots refusés ; refus excessifs ; levées réelles ;
levées non observées ; contournement insuffisant) :

| Code | Refusés | Excessifs | Levées réelles | Non observé | Insuffisant |
| --- | --- | --- | --- | --- | --- |
| `arrivee_en_guerre_monde_non_observe_hors_tranche` | 488 | 380 | 0 | 11 | 97 |
| `attaque_robots_cargaison_hors_tranche` | 38 | 9 | 25 | 0 | 4 |
| `attaque_robots_flotte_videe_hors_tranche` | 10 | 0 | 8 | 0 | 2 |
| `attaque_robots_reservee_au_robotron` | 34 | 0 | 27 | 0 | 7 |
| `bombe_cargaison_hors_tranche` | 143 | 76 | 42 | 0 | 25 |
| `bombe_flotte_videe_hors_tranche` | 10 | 1 | 8 | 0 | 1 |
| `budget_sous_blocage_hors_tranche` | 6 | 5 | 0 | 0 | 1 |
| `cargaison_cadeau_hors_tranche` | 69 | 8 | 51 | 0 | 10 |
| `cargaison_et_meva_hors_tranche` | 863 | 113 | 512 | 0 | 238 |
| `cargaison_et_piratage_hors_tranche` | 141 | 95 | 2 | 1 | 43 |
| `cargaison_transfert_hors_tranche` | 565 | 23 | 358 | 0 | 184 |
| `convertis_au_dela_de_la_population` | 10 | 0 | 8 | 0 | 2 |
| `convertis_sur_monde_robotise_hors_tranche` | 9 | 3 | 5 | 0 | 1 |
| `dechargement_sur_monde_robotise_hors_tranche` | 19 | 0 | 13 | 0 | 6 |
| `dep_insuffisant` | 14 | 1 | 10 | 3 | 0 |
| `interaction_en_trajet_hors_tranche` | 117 | 71 | 9 | 9 | 28 |
| `mine_robotisee_main_d_oeuvre_hors_tranche` | 1 | 0 | 0 | 0 | 1 |
| `propriete_du_marche_hors_tranche` | 14 | 7 | 3 | 0 | 4 |
| `quantite_chargement_mp_hors_tranche` | 1 335 | 154 | 840 | 1 | 340 |
| `quantite_dechargement_mp_hors_tranche` | 11 | 0 | 8 | 0 | 3 |
| `surpopulation_a_l_arrivee` | 56 | 3 | 34 | 0 | 19 |
| `surpopulation_et_mine_hors_tranche` | 118 | 35 | 42 | 17 | 24 |
| `up_au_dela_du_plafond` | 28 | 0 | 25 | 0 | 3 |
| `vc_d_attaque_insuffisants` | 28 | 0 | 24 | 0 | 4 |
| `vc_de_bombe_insuffisants` | 59 | 52 | 2 | 0 | 5 |

**Défaut de classement révélé et corrigé** : deux lots acceptés levaient seuls `surpopulation_et_mine` et étaient
rangés « SEUL » (graine 104 du générateur, graine 103 de `gardes_mesure`) : un Missionnaire émigrait « E x P » vers une
mine que son rapport n'observait pas ce tour. Le dépôt n'y pose qu'une condition, comme pour « E x N », mais le
générateur ne rangeait sous « monde non observé » que « E x N » et les mouvements. Classement corrigé
(`emigrating_unobserved`), graines 104 et 103 rejouées : 0 « SEUL », 0 levée réelle ; aucun autre compteur ne change.
Aucun défaut du moteur ni de la garde n'a été révélé hors des trésors.

**Non-régression** : copie de `main` 289413f dans `/tmp/s1d/main` (`git archive`), chaque côté avec ses sources et ses
tests dans son processus, `PYTHONHASHSEED=0`, sorties comparées par `cmp` : voir le tableau (23 sorties et 23 sorties d'erreur identiques, 3,1 Mo ; matrice identique).

**Limites**

- Trésors dans `complet/1` : seuls les cas de la chaîne des trésors se résolvent (capture ordinaire, piratage, cadeau,
  trajet, trou noir, flotte vidée). Les prises par émigration, conversion ou robots, la bombe et les coques d'une
  flotte porteuse lèvent `contenant_de_tresor_non_statique`, y compris pour un lot seul : l'invariant NBL-D70 ne vaut
  donc aujourd'hui qu'en l'absence de trésors (PC31, S3). Aucune garde du dépôt n'est ajoutée : le trésor d'un monde
  d'autrui n'est pas publié.
- La finale est exacte, mais les parties jouées jusqu'à elle avec des trésors perdent près d'un tour combiné sur deux
  (lots retirés) : les scores finaux y sont peu contrastés (77 ex æquo sur 506 au petit format, 79 sur 275 au moyen).
- Classement : place et total propres seulement (`show_foreign_scores` faux) ; aucun palmarès public, aucune vue
  d'arbitre du classement, aucune archive des conversations ; les avis de fin restent ceux du rapport publié.
- Point de reprise : `livraisons_mp` et `pillages` n'étaient recalculés par aucun contrôle, et le combat du poids 14
  n'était pas recalculé (NBL-D226) : corrigé par la revue de S1 (§ 5.8.9, NBL-D309 à NBL-D312), limites restantes
  comprises.
- Refus excessifs du pire cas inchangés (S1-c) : piratage (95 sur 141), arrivée en guerre sur un monde non observé
  (380 sur 488), bombe (76 sur 143, 52 sur 59).
- Format XL (600 mondes, 16 à 24 joueurs) non mesuré : lot S4.

**Ce qui passe en S2** (par fréquence mesurée) : `surpopulation_et_mine` (PC19 : 41 tours combinés levés au petit format, 17 au moyen, et les 4
parties arrêtées des 340 parties sans trésors ; avance minière publiée, PC25, PC32) ;
`cargaison_populations_et_perte_de_vaisseaux` entre joueurs (62 tours combinés) ; `traversee_trou_noir` (52) ;
convertis sur un monde robotisé (PC10, PC11). **En S3** : trésors des nouvelles classes (PC31 : 375 tours combinés
sur 1 001 dès que des trésors sont posés) ; piratage d'une cargaison de populations (PC24) ; relâchement de
`cargaison_et_piratage` par la classe publiée. **En S4** : format XL et persistance.

#### 5.8.9 Corrections de la revue de S1

Décisions NBL-D306 à NBL-D313 ; note ajoutée à NBL-D274 ; limites de NBL-D304 récrites. Revue indépendante du lot S1
(branche à 2ae050a) : deux défauts bloquants (B1, B2), deux majeurs (M1, M2), deux mineurs (m1, m2). Tout changement de
`src/` est gardé par `complete_supported` ; les paramètres nouveaux sont optionnels (`own_pending_mines` de
`knowledge.validate` et `preview`, `known_black_holes` de `robotron_mi_partie.entering_unobserved`, `--amorces-seules`
du générateur). `complet/1` reste non lançable.

| Défaut | Correction | Limite restante |
| --- | --- | --- |
| **B1** cargaison vivante envoyée dans un trou noir connu : lot accepté, levée seule | NBL-D306 : refus au dépôt, au pire cas, du saut ou du trajet (`cargaison_populations_et_trou_noir_hors_tranche`), flotte qui porte ou charge des non-convertis, des convertis ou des robots. Les MP étaient déjà couvertes (excédent perdu sans levée ; 40 tirages sans levée, de même pour une flotte porteuse de bombe). Le générateur ne range plus un trou noir connu parmi les mondes non observés (`sortie_de_trou_noir`, jamais pour une levée de cargaison vivante) | trou noir que la vue ne connaît pas : information cachée |
| **M1** émigration vers son propre monde plein, excusée « avance minière non publiée » | NBL-D307 : le dépôt lit le registre minier du joueur sur l'instantané (`own_pending_mines`) et refuse au pire cas les arrivées qui dépassent le plafond publié ; excuse retirée du générateur | monde d'autrui ou neutre non observé : information cachée |
| **M2** lots d'amorce jamais mesurés seuls | NBL-D308 : `--amorces-seules` (`AMORCES_SEULES`, `bot\|levee_reelle\|…`). La mesure a trouvé une levée réelle : bombe d'une flotte sans VT qui sacrifie des VC en MEVA, refusée depuis (NBL-D313) | aucune |
| **B2 a à d** piratage inventé, `pillages` et `livraisons_mp` inventés ou gonflés, cible du Jihad changée | NBL-D309 : `plan_piracy`, barème des pillages, `trade_points` et déclarations de Jihad rejoués à la reprise | déchargements de MP et cadres lus du résultat (NBL-D162) |
| **B2 e, f** largage effacé ou réattribué, propriétaire du monde bombé remplacé | NBL-D310 : largages, `monde_bombe` et totaux détruits recalculés depuis le lot gelé et le cadre qui précède « 14 » | aucune connue |
| **B2 g, h** part d'un tir concentré déplacée, montants d'un tir changés avec leur trace | NBL-D311 : pertes des tirs de flotte recalculées par les fonctions du moteur, traces du barème par (auteur, victime, monde), parts par `split_grouped_loss` | le *déclenchement* d'un tir conditionnel n'est pas refait (NBL-D226) |
| **B2 i** population et industries finales changées avec le motif ajusté | NBL-D312 : cadre final borné par la mise au point (croissance recalculée, mondes non touchés invariants) | quatre limites précises listées dans NBL-D312 (croissance retirée sans tirage, cadres intermédiaires d'un monde touché, activité et mine de l'état final, mortalité de surpopulation lue) ; rejeu complet du tour : lot distinct |
| **m1** trace `bareme:` refusée hors de `complet/1` sans garde | laissé, documenté (NBL-D312) : aucun profil existant ne peut en produire | aucune |
| **m2** NBL-D274 | note d'arbitrage ajoutée (R02 § VII.1.4 p. 39 contre § VI.4 p. 29), lecture alternative décrite, à trancher par le propriétaire | tranché : NBL-D274 confirmée par le propriétaire le 23 décembre 2026 |

**Faux refus trouvé et corrigé pendant la mesure** : le premier contrôle des largages comparait les `largage_bombe` au
lot gelé en liste ordonnée ; deux bombes d'un même joueur sur un même monde étaient refusées à la reprise (graine 201 :
34 reprises refusées, 12 et 15 aux graines 202 et 203). Comparaison en multi-ensemble (NBL-D310), test
`test_deux_bombes_d_un_joueur_dans_tout_ordre_de_lot`, mesures rejouées en entier.

**Classement du générateur** (tests seulement, la partie jouée ne change pas) : un tour combiné qui lève alors que la
partie lève déjà sans aucun ordre est classé `base_sans_ordre` ; un lot qui lève pour deux causes indépendantes n'est
excusé que si chacune l'est ; une attaque de robots sous la flotte en guerre d'un Missionnaire, dont le rapport ne
publie ni la classe ni la posture, est une information cachée (`hidden_mission` : graine 202, partie 2020048 ; le monde
pris au poids 14 est converti au poids 15 sans ordre d'autrui et lève `convertis_sur_monde_robotise_hors_tranche`,
PC10 et PC11, lot S2). Lecture alternative, non retenue et signalée : refuser au pire cas toute attaque de robots sur
un monde où une flotte d'autrui est publiée, ce qui interdirait l'usage ordinaire de l'attaque.

**Mesures** (`PYTHONHASHSEED=0`, une graine par processus) :

| Outil | Critère | Résultat |
| --- | --- | --- |
| `partie_complete_mesure.py <graine> 300 -1 5 --reprise --amorces-seules`, graines 201, 202, 203 (900 parties, 7 675 joueurs) | 0 levée réelle d'un lot seul, amorce comprise ; 0 faux refus ; 0 écart ; rejeu identique | 900 parties complètes, 0 arrêtée dans l'horizon mesuré (trois tours sans ordre : annonce corrigée au § 5.8.10, une mine ouverte au quatrième tour n'y était pas vue) ; 34 384 lots de fuzz (248 605 ordres) et 49 534 lots d'amorce mesurés seuls : **0 « SEUL », 0 `bot\|levee_reelle`** ; 11 248 rejeux identiques sur 11 248 ; 11 248 reprises, **0 faux refus** ; oracle de points **0 écart** sur 95 802 scores |
| `partie_complete_mesure.py 205 30 -1 5 --jusqu-a-la-finale --reprise --amorces-seules` | finale exacte, 0 faux refus | 30 finales, 257 classements exacts, 30 reprises finales identiques, 363 reprises, 0 faux refus, 0 écart ; 6 « SEUL » de fuzz et 1 d'amorce, tous `contenant_de_tresor_non_statique` (bombe sur un support de trésor : limite connue du § 5.8.8, PC31, lot S3) |
| `partie_complete_mesure.py 301 6 -1 5 --reprise --contrefacons` | 0 contrefaçon acceptée | 77 reprises réelles ; 674 contrefaçons : 635 refusées à la reprise, 39 dès la publication, **0 acceptée** |
| outils du réviseur : `forge.py 303 6 --reprise --contrefacons`, `scenes.py`, `classement.py 207 3 --jusqu-a-la-finale` | contrefaçons a à g refusées | `forge.py` : 74 reprises réelles, 1 751 contrefaçons (1 739 refusées, 12 à la publication), 0 acceptée ; `scenes.py` : aucune acceptée ; `classement.py` : `pillages` inventé au dernier du classement refusé 3 fois sur 3, témoin réel repris |
| `gardes_mesure.py complet <graine> 12`, graines 5150, 60606, 7 | aucune levée d'un lot accepté | 144 tours, 1 140 lots acceptés (8 214 ordres) : **0 levée réelle**, 5 « non observé » ; 533 lots refusés, dont 140 refus excessifs |
| `trou.py` du réviseur (B1) | lot refusé au dépôt | avant correction : 2 lots acceptés puis levés (`trou.py 201 50`) ; après : aucun cas (la suite des parties change dès le premier refus) ; le refus est prouvé par `BlackHoleCargoTests` (dépôt réel, levée sans la garde) |

Les graines 201 et 203 ont été mesurées avant les deux derniers changements du classement du générateur
(`hidden_mission`, deux causes), qui ne changent ni `src/` ni la partie jouée ; la graine 202 et la finale l'ont été
après.

**Non-régression** : copie de 2ae050a (`git worktree`), chaque côté dans son processus, sorties et sorties d'erreur
comparées par `cmp` : `parite_fuzz.py 300 --traces` (bases 7 et 99, avec et sans `--pirates`),
`tours_combines_mesure.py scenes 8 1500 --traces`, `robotron_mi_partie.py 11 15 -1 5 <mode> --reprise` (quatre modes),
`gardes_mesure.py` (missionnaire, parite, parite-pirates, dxr, robotron), `reprise_lot_q_mesure.py 1 300` (3 531
reprises) : 15 sorties et 15 sorties d'erreur identiques octet pour octet (1,67 Mo). Matrice
(`partie_complete_matrice.py --comparer`) : IDENTIQUE à 2ae050a (104 profils, 21 008 cases) et à `main` hors
`COMPLETE_PROFILE`.

#### 5.8.10 Seconde correction de la revue de S1

Décisions NBL-D314 à NBL-D318. Revue de contrôle du lot S1 (branche à 48feb86) : trois défauts bloquants (B-1, B-2,
B-3), un majeur (M-1), un mineur. Tout changement de `src/` est gardé par `complete_supported` ; les paramètres
nouveaux sont optionnels (`pending` et `player` de `meva_robot_mine_diagnostics`, `fiche_pending_mines` de
`PlayerTurn`, de `render_draft` et des pages du brouillon). Aucun contrôle n'est contourné. `complet/1` reste non
lançable.

| Défaut | Correction | Limite restante |
| --- | --- | --- |
| **B-1** attaque de robots sur un monde aux convertis publiés : lot accepté, levée seule `convertis_sur_monde_robotise_hors_tranche`, excusée par `hidden_mission` | NBL-D314 : refus au dépôt (`robots_sur_monde_converti_hors_tranche`, code nouveau) de l'attaque « T x R », du déchargement « D x R » et de l'émigration « E x R » vers un monde que la vue publie avec des convertis, ou vers lequel le lot amène lui-même des convertis. « Bombe puis robots » : déjà refusé deux fois (bombe sur un monde à convertis, NBL-D290 ; bombe et attaque de robots sur un même monde). `hidden_mission` n'excuse plus que si la levée disparaît avec la flotte du Missionnaire mise en paix *et* si le monde n'a aucun converti publié | convertis amenés au poids 5 par un autre joueur, conversion du poids 15 par un Missionnaire non publié : information cachée ; règle « robots et Foi » : lot S2 |
| **B-2** livraison de MP inventée, déplacée, gonflée ou effacée acceptée à la reprise | NBL-D315 : `plan_mp` rejoué sur le cadre qui précède « 8 » ; chaque `dechargement_mp` est un « D x MP » appliqué du lot gelé (flotte, joueur, monde d'orbite, quantité) et inversement ; baisse de `cargo_mp` et hausse du stock contrôlées entre les deux cadres. **Même faiblesse trouvée et corrigée** : chargements de MP (quantité et motif de chaque issue rejoués par `plan_mp`, partage tiré compris) et pillages (`_apply_world_plunder` rejoué : issues, évènements, pertes) ; traces du barème des robots et de la bombe comparées une à une | cadres qui précèdent chaque étape lus du résultat (NBL-D226) : un rejeu ne vaut que ce que vaut son cadre de départ (rang et délai `Pi` d'un pillage ancrés depuis, NBL-D325, § 5.8.12) ; sans ordre de chargement, le passage du cadre « 12 » au cadre « 13 » n'était pas contrôlé (corrigé, NBL-D326) ; rejeu complet du tour : proposé en tête du lot S2 (NBL-D328) |
| **B-3** monde « touché » par un ordre anodin (`SET_PEACE`, nom de monde) : industries + 1 acceptées | NBL-D316 : liste dressée par l'effet de chaque action (population : robots construits ou transformés, pillage, émigrations, déchargements et chargements de populations, tir sur les populations, attaque de robots, bombe ; industries gagnées : au plus celles que le lot construit ; industries détruites : tir sur les industries et bombe). La borne haute des industries vaut pour tout monde, touché ou non | **l'effet d'un ordre touchant reste falsifiable dans les cadres intermédiaires** : sur un monde réellement touché, la population de tous les cadres qui précèdent la mise au point se lit du résultat (arrivée ou départ d'une émigration, déchargement ou chargement de populations gonflés ou réduits) et, dans les bornes du lot, les industries aussi (industrie construite retirée avec son motif, industrie refusée au budget ajoutée). La perte d'un pillage l'était aussi : corrigé au § 5.8.12 (NBL-D327). Le reste est gardé comme limite (NBL-D328) |
| **M-1** robots détruits par le lot (tir, attaque) non comptés devant une MEVA CM : levée au quatrième tour sans ordre | NBL-D317 : la garde retire au pire cas les robots que le lot détruit (tir sur les populations : tous ; robots lancés ou déchargés chez autrui : autant qu'eux) et ceux qu'il charge ; le propriétaire d'un monde dont l'avance attend (`own_pending_mines`) est tenu de même aux tours suivants. Générateur : horizon sans ordre étendu jusqu'à l'ouverture de la mine, classement `avance_miniere_en_cours` au lieu de `base_sans_ordre` | avance d'un monde d'autrui, publiée à son seul propriétaire : un autre joueur qui en détruit les robots à un tour suivant reste une information cachée (`avance_miniere_d_autrui`, PC32, lot S3) |
| **Mineur** aperçu du brouillon sans `own_pending_mines` | NBL-D318 : `PlayerTurn.fiche_pending_mines`, passé à `render_draft` par la page du brouillon et la page de dépôt | aucune |

**Bombe et MEVA CM : non comptée, à dessein** (écart signalé à la consigne « tir, bombe, attaque »). La bombe vide le
monde, qui devient neutre ; l'avance de son propriétaire disparaît (NBL-D42) et aucune mine ne s'ouvre. Mesuré : MEVA
CM et bombe sur le même monde robotisé, huit tours sans ordre, quatre tirages, aucune levée
(`RobotMineDestructionTests.test_bombe_sans_levee`). La refuser serait un refus sans objet.

**Annonce « 0 arrêtée » du § 5.8.9, corrigée.** Elle valait dans l'horizon de trois tours sans ordre du générateur
d'alors. La revue de contrôle a trouvé, graine 401, 1 partie arrêtée sur 60 (`pc-4010039` : MEVA CM d'un Explorateur
et tir sur les robots du même monde, mine ouverte au quatrième tour), classée à tort `base_sans_ordre`. Les graines
201 à 203 n'ont pas été rejouées avec l'horizon étendu ; les séries ci-dessous le sont.

**Mesures** (`PYTHONHASHSEED=0`, une graine par processus, code final) :

| Outil | Critère | Résultat |
| --- | --- | --- |
| `partie_complete_mesure.py <graine> 100 -1 5 --reprise --amorces-seules`, graines 501, 502, 503 (300 parties, 2 551 joueurs) | 0 levée réelle d'un lot seul ; 0 faux refus ; 0 écart ; rejeu identique | 300 parties complètes, **0 arrêtée** ; 11 366 lots de fuzz (82 948 ordres) et 16 564 lots d'amorce mesurés seuls : **0 « SEUL », 0 `bot\|levee_reelle`** ; 3 765 rejeux identiques sur 3 765 ; 3 765 reprises, **0 faux refus** ; oracle de points **0 écart** sur 31 971 scores (441 non nuls) ; refus nouveaux au dépôt : `robots_sur_monde_converti_hors_tranche` 115 lots, `mine_robotisee_main_d_oeuvre_hors_tranche` 5 |
| même commande, graines 601, 602, 603, 300 parties chacune, avec compteur de couverture des contrôles nouveaux (script hors dépôt qui enveloppe `_valid_complete_cargo_flows`) | 0 faux refus, en masse | 900 parties complètes (7 667 joueurs), **0 arrêtée** ; 34 305 lots de fuzz (250 426 ordres) et 49 213 lots d'amorce mesurés seuls : **0 « SEUL », 0 `bot\|levee_reelle`** ; 11 204 rejeux identiques sur 11 204 ; 11 204 reprises, **0 faux refus** ; oracle **0 écart** sur 95 444 scores (1 503 non nuls) ; couverture : 76 703 validations de tour par le contrôle nouveau (une reprise revalide tous les tours passés), toutes acceptées, dont 43 512 avec des « D x MP » (115 770 ordres, 73 133 livraisons appliquées) et 68 842 avec des chargements de MP (225 212 ordres) ; refus au dépôt : `robots_sur_monde_converti_hors_tranche` 448 lots, `mine_robotisee_main_d_oeuvre_hors_tranche` 9 ; 1 lot excusé `hidden_mission` (monde sans converti publié, levée disparue avec la flotte en paix) |
| `… <graine> 100 -1 5 --reprise --amorces-seules --pillages`, graines 701, 702, 703, même compteur (les ordres tirés par défaut ne contenaient aucun pillage valide : option alors nouvelle du générateur) | 0 faux refus sur des pillages réels | 3 329 reprises, **0 faux refus** ; 3 238 rejeux identiques ; oracle 0 écart ; 21 498 validations de tour toutes acceptées, dont 15 504 avec pillages (29 328 ordres, 29 196 pillages appliqués). **Hors reprise, trois défauts antérieurs à ce lot apparaissaient** (voir ci-dessous ; corrigés au § 5.8.11) : 209 parties complètes, 91 arrêtées |
| `partie_complete_mesure.py 505 30 -1 5 --jusqu-a-la-finale --reprise --amorces-seules` | finale exacte, 0 faux refus | 30 parties complètes, 0 arrêtée ; 30 finales, 257 classements exacts (32 ex æquo), 30 reprises finales identiques ; 374 reprises, **0 faux refus** ; oracles de points et de trésors 0 écart ; 0 « SEUL » de fuzz ; 4 `bot\|levee_reelle` d'amorce, tous `contenant_de_tresor_non_statique` (bombe sur un support de trésor : limite connue du § 5.8.8, PC31, lot S3) |
| `partie_complete_mesure.py 506 6 -1 5 --reprise --contrefacons` | 0 contrefaçon acceptée | 79 reprises réelles, 0 faux refus ; 719 contrefaçons : 679 refusées à la reprise, 40 dès la publication, **0 acceptée** |
| `gardes_mesure.py complet <graine> 12`, graines 5150, 60606, 7 | aucune levée d'un lot accepté | 144 tours, 1 140 lots acceptés (8 214 ordres) : **0 levée réelle**, 5 « non observé » ; 533 lots refusés, dont 140 refus excessifs (inchangé) |
| `mission2.py 11` du réviseur (B-1) | lot refusé | avant : dépôt accepté, levée 8 tirages sur 8 ; après : les attaques des scènes sont refusées au dépôt (`robots_sur_monde_converti_hors_tranche`) et classées « SEUL » sans la garde |
| `b2.py 24`, `b2c.py 24`, `b2d.py 24` du réviseur (B-2) | 0 contrefaçon acceptée, témoins repris | avant : 14, 3 et toutes les livraisons inventées acceptées ; après : 38, 81 contrefaçons et 60 positions d'une livraison inventée, **0 acceptée** ; résultats réels tous repris |
| `classement2.py 205 6 -1 5 --jusqu-a-la-finale` (B-2, dernier tour) | livraison inventée refusée | 6 témoins réels acceptés, 12 livraisons inventées refusées sur 12 |
| `b2e.py 24` (B-3) | 0 acceptée | avant : 8 acceptées ; après : 24 contrefaçons, 0 acceptée |
| `deep39.py pc-4010039 401 40 -1 5 --amorces-seules` (M-1) | plus d'arrêt | avant : 39 complètes, 1 arrêtée ; après : 40 complètes, **0 arrêtée**, 0 « SEUL », 0 `bot\|levee_reelle` |

**Défauts nouveaux, trouvés par `--pillages`, corrigés au § 5.8.11** (NBL-D319 à NBL-D321 ; présents à l'identique
sur 48feb86 et sur bbbc96c ; hors des cinq défauts de la revue de contrôle). Le générateur ne
tirait un pillage que pour le Pirate, sur une flotte : le dépôt le refusait toujours (`monde_a_piller_indisponible`),
et le pillage d'un monde possédé (« M_m P ») n'avait donc jamais été mesuré dans `complet/1`.

1. Pillage par un Explorateur de son monde dont une avance minière attend : lot accepté, levée seule
   `avance_miniere_meva_hors_tranche` (304 lots de fuzz « SEUL » et 306 lots d'amorce `levee_reelle` sur 300 parties).
2. Pillage par un Missionnaire d'un monde à convertis : lot accepté, levée seule
   `convertis_au_dela_de_la_population` (35 lots « SEUL »).
3. Ouverture du tour suivant refusée après un pillage, `bombes_publiees_differentes_de_l_instantane` (91 parties
   arrêtées sur 300) ; cause trouvée au § 5.8.11 (bombe d'un monde déjà pillé).

Reproduction, sur bbbc96c : `partie_complete_mesure.py 701 10 -1 5 --reprise --amorces-seules --pillages` (depuis
NBL-D322 le pillage est tiré par défaut et l'option est sans effet ; sur 48feb86 avec le
générateur de ce lot : 11 « SEUL », 9 `levee_reelle`, 4 parties arrêtées sur 10). Deux « SEUL »
`surpopulation_et_mine_hors_tranche` de la graine 701 (partie 7010032) sont des lots à deux causes : une émigration
vers un monde non observé au tour (excusée seule) et un pillage du défaut 1, qui rend le lot « SEUL ».

**Non-régression** : copie de 48feb86 (`git archive`), chaque côté dans son processus, sorties, sorties d'erreur et
codes de retour comparés par `cmp` : `parite_fuzz.py 300 --traces` (bases 7 et 99, avec et sans `--pirates`),
`tours_combines_mesure.py scenes 8 1500 --traces`, `robotron_mi_partie.py 11 15 -1 5 <mode> --reprise` (modes
`robots`, `bombe`, `robotron-tirs`), `gardes_mesure.py` (`missionnaire 7 6`, `parite 7 20`, `parite-pirates 7 20`,
`dxr 7 20`, `robotron 7 6`), `reprise_lot_q_mesure.py 1 300` (3 531 reprises) : 14 sorties et 14 sorties d'erreur
identiques octet pour octet (1,66 Mo). Matrice (`partie_complete_matrice.py --comparer`) : IDENTIQUE à 48feb86.

#### 5.8.11 Pillages de `complet/1` : trois défauts trouvés par `--pillages`

Décisions NBL-D319 à NBL-D323. Les trois défauts du § 5.8.10 dataient du lot S1-a : avant l'option `--pillages`,
aucune mesure de `complet/1` ne contenait un pillage valide. Tout changement de `src/` est gardé par
`complete_supported` ; les paramètres nouveaux sont facultatifs (`virgin` de `_resolve_bombs`, `converts` et
`robotized` de `_apply_world_plunder`, `plunder_exception` de `check_converts`). Aucun contrôle n'est contourné ni
relâché hors du cas attesté par R02. `complet/1` reste non lançable.

**Qui pille** (R02 § V.2 pp. 22–23) : « Il est possible à tout joueur de piller un ou plusieurs de ses mondes » ;
« Tout joueur d'une autre classe pillant un de ses mondes sera pénalisé de 40 points ». Le pillage n'est donc pas
réservé au Pirate : le refuser aux autres classes au dépôt serait contraire à la règle. Les défauts 1 et 2 sont
résolus par la règle elle-même (PC23, avancé du lot S3 pour sa part attestée), sans refus nouveau.

| Défaut | Cause | Décision | Reste |
| --- | --- | --- | --- |
| **3.** Ouverture du tour suivant refusée, `bombes_publiees_differentes_de_l_instantane` (91 parties arrêtées sur 300) | Bombe d'un monde déjà pillé. Le monde bombé gardait son historique de pillage (`PlunderedWorld`) : « Un monde bombé est considéré comme vierge de pillage » (R02 § VII.1.4 p. 39) était resté hors de la chaîne du Robotron, sans pillage. Le rapport publie l'historique `Pi` avant la marque `M#` : le monde bombé paraissait sans sa marque, et le contrôle de l'ouverture (NBL-D100, NBL-D102) refusait à bon droit | NBL-D319 : la bombe retire l'historique de pillage ; un monde bombé puis pillé de nouveau publie les deux marques (`PlunderedBombedWorldIntel`) ; la reprise refuse un monde bombé qui garde son historique **au cadre « 14 »** (ce contrôle ne regardait que ce cadre : l'historique rétabli dans un cadre suivant, cadre final compris, était accepté ; corrigé au § 5.8.12, NBL-D324). Le contrôle de l'ouverture n'est pas modifié | format texte `M#… Pi=…` (PC32, lot S3) |
| **2.** Missionnaire qui pille son monde à convertis : lot accepté, levée seule `convertis_au_dela_de_la_population` | Le pillage retirait un tiers de la population sans toucher au registre des convertis ; sous le seuil de la levée, le registre restait faux en silence. Même faiblesse : un monde robotisé pillé perdait un tiers de ses robots | NBL-D320 : part convertie de la perte au prorata N / C, arrondi de NBL-D53 (demi-unité aux non-convertis, sans tirage) ; robots épargnés (perte nulle, monde pillé quand même) ; points dus dans les deux cas ; monde rendu entièrement converti par le pillage laissé à son propriétaire ce tour (seul cas : 1 N et 1 C), pris par sa Foi à l'étape de capture du tour suivant ; reprise : convertis recalculés, perte nulle attendue sur un monde robotisé | arrondi et prise « aux tours suivants » : choix du projet, confirmés par le propriétaire le 23 décembre 2026 ; convertis sur un monde robotisé : lot S2 (PC10, PC11) |
| **1.** Explorateur qui pille son monde dont une avance minière attend : lot accepté, levée seule `avance_miniere_meva_hors_tranche` | La mise au point de la chaîne de l'Explorateur n'admettait que `World` et `MiningWorld` ; un monde pillé y était inconnu | NBL-D321 : D17 fixe déjà la règle (le pillage bloque l'extraction, pas le compteur ni ses paliers) ; le monde pillé garde son avance, la mine s'ouvre sur lui en gardant `Pi` | aucun pour le pillage |
| **Voisin.** Nom d'un monde dont une avance minière attend, ou MEVA CM d'un monde nommé : lot accepté, même levée | Même site : un monde nommé n'a pas de mine dans les tranches | NBL-D323 : refus au dépôt, code nouveau `nom_et_avance_miniere_hors_tranche` | remplacée par NBL-D333 (§ 5.9.2) : tout monde possédé se nomme, le refus est retiré |

**Cas voisins vérifiés** (`test_partie_complete_revue.PlunderReviewTests`, chaque tour repris sans refus, oracle des
pillages joué) :

| Cas | Résultat |
| --- | --- |
| monde robotisé pillé par son Robotron | pillé sans perte (`pillage_monde` de montant 0), −40, robots et registre intacts ; contrefaçon « tiers des robots retiré » refusée |
| monde pillé puis bombé | monde `World` neutre, vide, marque `M#` publiée, tours suivants ouverts ; contrefaçon « historique gardé depuis le cadre 14 » refusée (depuis un cadre suivant : § 5.8.12) |
| monde bombé, repeuplé, pillé | premier rang (80 points au Pirate), `M#` et `Pi=1/4` publiés ensemble |
| mine pillée | `PlunderedMiningWorld`, aucune extraction, 0 point de capacité à l'Empereur (D17) |
| monde dont la mine s'ouvre au tour du pillage | mine ouverte (capacité 1), rien d'extrait pendant les quatre tours bloqués, 1 MP au suivant |
| monde à convertis pillé par le Pirate | 80 points, convertis au prorata, publiés au rapport, aucune pénalité de destruction |
| monde du Pirate pris par conversion au tour, « PI » du Missionnaire | pillage appliqué après la capture (NOTE de R02 § VI.2.1 p. 28), 80 points, monde toujours entièrement converti |
| monde à trésor pillé | mesuré par la série `--jusqu-a-la-finale` ci-dessous (trésors posés sur des mondes, compteur `pillage:tresor`) : le pillage ne touche ni le trésor ni son support |

**Générateur** (NBL-D322) : le pillage d'un monde possédé est tiré par défaut ; `--sans-pillages` rend les tirages
antérieurs (toutes les mesures des § 5.8.1 à 5.8.10 se rejouent avec cette option). `oracle_pillages` recalcule
points, pertes et convertis de chaque pillage sans les fonctions du moteur ; le rang, lui, était lu du cadre du
résultat qui précède « 16 » (« rangs recalculés » était inexact : un rang falsifié dans ce cadre échappait à
l'oracle comme à la reprise) ; depuis NBL-D325 l'oracle le prend à l'instantané (§ 5.8.12). `gardes_mesure.py complet` tire les
mêmes ordres : il mesure aussi les pillages.

**Mesures** (`PYTHONHASHSEED=0`, une graine par processus, code final) :

| Outil | Critère | Résultat |
| --- | --- | --- |
| reproduction, `partie_complete_mesure.py 701 10 -1 5 --reprise --amorces-seules` (pillages tirés) | plus aucun des trois défauts | avant (bbbc96c, `--pillages`) : 11 « SEUL », 9 `bot\|levee_reelle`, 4 parties arrêtées sur 10 ; après : 10 parties complètes, **0 « SEUL », 0 `levee_reelle`, 0 arrêtée**, 0 faux refus |
| `partie_complete_mesure.py <graine> 100 -1 5 --reprise --amorces-seules`, graines 701, 702, 703 (300 parties, 2 544 joueurs) | 0 levée réelle d'un lot seul ; 0 partie arrêtée ; 0 faux refus ; 0 écart ; rejeu identique | 300 parties complètes, **0 arrêtée** (avant : 91) ; 11 405 lots de fuzz (86 410 ordres) et 16 776 lots d'amorce mesurés seuls : **0 « SEUL », 0 `bot\|levee_reelle`** (avant : 304 et 306) ; 114 lots excusés (monde non observé, trou noir, cargaison d'autrui) ; 3 770 rejeux identiques sur 3 770 ; 3 770 reprises, **0 faux refus** ; oracle de points **0 écart** sur 31 985 scores (469 non nuls) ; oracle des pillages **0 écart** sur 26 092 scores, pillages appliqués par famille : 4 789 ordinaires, 703 de mines, 532 de mondes robotisés, 378 de mondes à avance minière, 171 de mondes à convertis (147 registres recalculés, 0 écart), 3 de mondes bombés |
| même commande, graines 801, 802 (200 parties, 1 691 joueurs) | idem | 200 parties complètes, **0 arrêtée** ; 7 567 lots de fuzz (56 461 ordres) et 11 359 lots d'amorce : **0 « SEUL », 0 `bot\|levee_reelle`** ; 74 lots excusés ; 2 531 rejeux identiques ; 2 531 reprises, **0 faux refus** ; oracle de points 0 écart sur 21 397 scores ; oracle des pillages 0 écart sur 17 484 scores (3 177 ordinaires, 497 mines, 346 robotisés, 261 avances minières, 98 à convertis dont 88 registres recalculés, 4 bombés) |
| `partie_complete_mesure.py 805 30 -1 5 --jusqu-a-la-finale --reprise --amorces-seules` | finale exacte, 0 faux refus, pillages de mondes à trésor | 30 parties complètes, 0 arrêtée ; 30 finales, 254 classements exacts (18 ex æquo), 30 reprises finales identiques ; 370 reprises, **0 faux refus** ; oracles de points, de trésors et de pillages 0 écart ; **223 pillages de mondes à trésor**, 49 robotisés, 47 mines, 27 avances minières, 11 à convertis ; 4 « SEUL » de fuzz et 2 `bot\|levee_reelle` d'amorce, tous `contenant_de_tresor_non_statique` et tous réduits à une bombe seule (« F_f L BOMBE » sur un support de trésor : limite connue du § 5.8.8, PC31, lot S3) ; aucun ne contient de pillage |
| `partie_complete_mesure.py 806 6 -1 5 --reprise --contrefacons` | 0 contrefaçon acceptée | 83 reprises réelles, 0 faux refus ; 766 contrefaçons : 714 refusées à la reprise, 52 dès la publication, **0 acceptée** ; oracles 0 écart |
| `gardes_mesure.py complet <graine> 12`, graines 5150, 60606, 7 (pillages compris) | aucune levée d'un lot accepté | 144 tours, 1 137 lots acceptés (8 388 ordres) : **0 levée réelle**, 7 « non observé » ; 454 lots refusés, dont 118 refus excessifs (aucun code de pillage ; `nom_et_avance_miniere_hors_tranche` absent, le nom n'étant pas tiré) |
| `tres.py` (hors dépôt) : pillage de chaque monde possédé qui porte un trésor, graines 11 à 59 | lot accepté, aucune levée sur trois tours sans ordre | 247 pillages, 247 acceptés, 0 levée |
| `PlunderReviewTests` et `NamedMineTests` sur bbbc96c (`PYTHONPATH=<base>/src:tests`, 16 tests) | les défauts sont reproduits par les tests | 8 échecs (`avance_miniere_meva_hors_tranche`, `convertis_au_dela_de_la_population`, `bombes_publiees_differentes_de_l_instantane`, `monde_entierement_converti_non_capture`, convertis épargnés par le pillage du Pirate et par celui du pilleur déclaré, tiers des robots retiré, contrefaçon du monde bombé acceptée) et 5 erreurs de symboles nouveaux ; 3 tests passent déjà (monde à trésor, mine pillée, contrefaçons du registre) |

**Aucun arrêt restant** : sur les 536 parties de ces séries, aucune ne s'arrête.

**Non-régression** : copie de bbbc96c (`git archive`, `/tmp/s1fix3/base`), chaque côté dans son processus avec ses
propres `src` et `tests`, sorties, sorties d'erreur et codes de retour comparés par `cmp` : `parite_fuzz.py 300
--traces` (`--base=7` et `--base=99`, avec et sans `--pirates`), `tours_combines_mesure.py scenes 8 1500 --traces`,
`robotron_mi_partie.py 11 15 -1 5 <mode> --reprise` (modes `robots`, `bombe`, `robotron-tirs`), `gardes_mesure.py`
(`missionnaire 7 6`, `parite 7 20`, `parite-pirates 7 20`, `dxr 7 20`, `robotron 7 6`), `reprise_lot_q_mesure.py 1
300` (3 531 reprises) : 14 sorties et 14 sorties d'erreur identiques octet pour octet (1,66 Mo), 14 codes de retour
nuls des deux côtés. Matrice (`partie_complete_matrice.py --comparer`) : IDENTIQUE à bbbc96c. Seul
`partie_complete_mesure.py` change de tirage par défaut (`--sans-pillages` rend l'ancien) ; `gardes_mesure.py complet`
le suit.

#### 5.8.12 Troisième correction de la revue de S1 : point de reprise ancré à l'instantané

Décisions NBL-D324 à NBL-D328. Revue de contrôle du lot S1 (branche à 08f7c2a) : moteur, dépôt, mesures et profils
existants trouvés propres ; quatre contrefaçons de reprise encore acceptées dans `_checkpoint.py` (B1, M1, M2, M3).
Correction ciblée du point de reprise de `complet/1` : aucune règle du jeu ne change, le moteur et le dépôt ne sont
pas touchés. Tout changement de `src/` tient dans `_checkpoint.py` et est gardé par `complete_supported`
(`_valid_complete_replays` rend vrai d'entrée hors de `complet/1`). `complet/1` reste non lançable.

**Vérifié d'abord sur la résolution réelle.** Avant de poser une règle, chaque étape de `coloniser.resolve_turn` qui
change l'historique de pillage d'un monde, son stock de MP ou la cargaison de MP d'une flotte a été cherchée dans le
code, puis comptée par une sonde (hors dépôt) sur 1 173 tours réels (graines 951 et 952, 40 parties chacune ; graine
955, 12 parties jusqu'à la finale), cadre par cadre :

| Grandeur | Étapes qui la changent (cas comptés) | Étapes qui ne la changent pas |
| --- | --- | --- |
| historique de pillage d'un monde (rang, délai `Pi`) | bombe du poids 14 : retiré (22) ; pillage du poids 16 : rang + 1, délai 4 (1 888) ; mise au point : délai − 1, plancher 0, sauf monde pillé au tour (5 507) | toutes les autres ; les changements de type le gardent : mine prise à l'émigration du poids 5 (89), mine prise ou neutralisée à l'étape de capture (70), mine ouverte à la mise au point sur un monde pillé (45), nom du poids 16 et don d'un monde (lus dans le code) |
| stock de MP d'un monde | hausse : livraisons du poids 8 (1 403), extraction à la mise au point (1 089) ; baisse : poids 3 (2 238), 4 (492), 5 (612), 6 (57), chargements du poids 13 (1 821), bombe du poids 14 (85) | ouverture, poids 1, 2, 7, 9 à 12, capture, pillage, piratage, cadeaux |
| cargaison de MP d'une flotte | hausse : chargements du poids 13 seulement (2 106) ; baisse : sondage du poids 2 (303), livraisons du poids 8 (1 441), PC du poids 9 (101), poids 14 (embuscade, combat, trou noir : 4), piratage et cadeau (excédent sur la capacité du nouveau propriétaire, D19) | toutes les autres ; aucune flotte créée ni retirée ; la mise au point ne change aucune flotte |
| suite des cadres | toujours `initialisation, 1 … 11, 12, 12, 13, 14, capture, 16, piratage, 17, mise_au_point` (1 173 sur 1 173 : chaque cadre ne dépend que du profil) | |

| Défaut | Correction | Ce qui reste |
| --- | --- | --- |
| **B1** un monde bombé garde son historique de pillage quand on le rétablit après le cadre « 14 » (`_valid_complete_bombs` ne regardait que ce cadre) | NBL-D324 : un monde qui porte un `monde_bombe` n'a aucun historique dans les cadres à partir de « 14 », cadre final compris ; seule exception, un `pillage_monde` du tour, qui donne le rang 1 | rien |
| **M1** rang et délai `Pi` non ancrés à l'instantané : historique effacé avant « 16 » (80 points au lieu de 30), délai ramené à 1 (pillage refusé donné pour appliqué), historique effacé, inventé ou au délai changé au cadre final | NBL-D325 : dans tout cadre, l'historique est celui de l'instantané, corrigé des trois seules étapes qui le changent (bombe, pillage, mise au point) ; suite des cadres fixée ; oracle des pillages : rang pris à l'instantané | propriétaire du monde au cadre qui précède « 16 » (refus `pillage_monde_non_possede`) : lu du résultat |
| **M3** chargement de MP inventé sans évènement (`if loads:`) ; cargaison ou stock gonflés à tout cadre ou au seul cadre final | NBL-D326 : stock des mondes et cargaison des flottes suivis de cadre en cadre depuis l'instantané ; passage du cadre « 12 » au cadre « 13 » contrôlé même sans ordre de chargement ; hausses liées aux seuls `chargement_mp`, livraisons et `extraction_mp` ; baisses liées à leur étape ; cadre final : cargaison du cadre « 17 », stock du cadre « 17 » plus l'extraction | montant des baisses de stock des cadres « 3 » à « 6 » ; baisse de cargaison du cadre « 14 » ; `perte_mp_sondage`, `dechargement_pc` et `extraction_mp` liés aux cadres mais non recalculés (extraction bornée par la capacité finale et le blocage du pillage) |
| **M2** perte d'un pillage, effet d'une construction ou d'une émigration falsifiables dans les cadres d'un monde « touché » | NBL-D327, pillage : faisable sans faux refus, fait. Le pillage ne « touche » plus ; la population d'un monde qu'aucun autre ordre ne touche vaut celle de l'ouverture, puis celle-ci moins la perte rejouée à partir du cadre « 16 » | construction et émigration : **limite gardée** (NBL-D328) ; rédaction de la limite B-3 corrigée (§ 5.8.10, NBL-D316) |

**Limite générale : le point de reprise n'est pas un rejeu complet du tour** (NBL-D328). La reprise de `complet/1`
recalcule ou rejoue des étapes, chacune à partir d'un cadre du résultat, et borne le reste. Un résultat stocké peut
donc différer de la résolution réelle, et être repris, sur ce qui reste lu du résultat :

1. la population, dans tous les cadres qui précèdent la mise au point, d'un monde touché par un ordre autre qu'un
   pillage (robots construits ou transformés, émigration, déchargement ou chargement de populations, tir sur les
   populations, attaque de robots, bombe), hors des étapes recalculées : l'arrivée ou le départ d'une émigration y
   reste falsifiable ;
2. les industries de tout monde, entre celles de l'ouverture et celles de l'ouverture plus les industries du lot :
   une industrie construite peut être retirée avec son motif, une industrie refusée au budget ajoutée ;
3. le montant des baisses de stock de MP des cadres « 3 » à « 6 », la baisse de cargaison du cadre « 14 », les
   `perte_mp_sondage`, `dechargement_pc` et `extraction_mp` ;
4. le combat du poids 14, hors des tirs publiés (NBL-D226, NBL-D311) ;
5. à la mise au point : une croissance retirée sans tirage, la mortalité de surpopulation (lue de son évènement),
   l'activité (blocage) et la mine (capacité, compteur) de l'état final (NBL-D312) ;
6. le cadre de départ de chaque rejeu (déchargements, chargements, pillages, piratage) pour tout ce que les points 1
   à 5 laissent libre, dont le propriétaire d'un monde au moment du pillage.

Cette liste réunit ce que les trois revues ont établi ; elle n'est pas donnée pour complète. Seul un rejeu complet du
tour ferme la classe. Il avait été proposé à la reprise ; le lot S2 l'a écarté de la reprise et en a fait une
vérification lancée à la demande (§ 5.9, NBL-D329). Cette liste reste donc vraie à la réouverture.

**Note du réviseur sur NBL-D321, à traiter au lot S3** (formats publiés, PC32) : affichage et points de capacité
d'une mine pendant le blocage par pillage. État du code, non modifié : l'extraction est bloquée tant que le délai
`Pi` dépasse 1 à l'entrée de la mise au point ; `capacite_miniere` de l'Empereur ne compte que les mondes au délai
final nul (D17) ; le rapport affiche « Capacité minière acquise » tant que le délai publié est positif. Depuis
NBL-D321, une mine peut s'ouvrir ou franchir un palier sur un monde pillé pendant ce blocage : l'affichage et les
points de ce cas sont à arrêter avec les formats de S3.

**Outils du réviseur** (`/tmp/rev_s1c`, hors dépôt, `PYTHONHASHSEED=0 PYTHONPATH=src:tests`) :

| Outil | Avant (08f7c2a) | Après | Contrefaçons qui restent acceptées, et pourquoi |
| --- | --- | --- | --- |
| `vb.py 11` | 44 acceptées sur 126 | **10 sur 126** ; résultats réels tous repris | D1 (3) : « industries −1 » ou « −2 depuis le cadre 6, motif ajusté » (industrie construite retirée, dans les bornes du lot) ; D3 (7) : population de la cible ou de la source d'une émigration décalée depuis le cadre « 5 » ou « 14 ». Limite gardée (points 1 et 2 ci-dessus) : les fermer demande de refaire l'émigration et le budget, soit le rejeu complet |
| `vb.py 24` | 38 acceptées sur 110 | **4 sur 110** | D1 (1) et D3 (3), mêmes familles. La scène D1 à deux industries lève à la résolution réelle sur cette graine, avant comme après (trace d'erreur de l'outil, non du dépôt) |
| `vc.py 11` | 23 acceptées sur 27, et la contrefaçon de la scène « bombe » | **0 sur 27** ; contrefaçon de la scène « bombe » refusée | aucune |

**Mesures** (`PYTHONHASHSEED=0`, une graine par processus, séries lancées en parallèle ; pillages tirés par défaut) :

| Outil | Critère | Résultat |
| --- | --- | --- |
| `partie_complete_mesure.py <graine> 100 -1 5 --reprise --amorces-seules`, graines 951, 952, 953 (300 parties, 2 576 joueurs) | 0 faux refus ; 0 levée réelle d'un lot seul ; 0 écart d'oracle ; rejeu identique | 300 parties complètes, **0 arrêtée** ; 11 541 lots de fuzz (85 747 ordres) et 17 402 lots d'amorce mesurés seuls : **0 « SEUL », 0 `bot\|levee_reelle`** ; 44 lots de fuzz excusés (monde non observé, trou noir, cargaison d'autrui) ; 3 814 rejeux identiques sur 3 814 ; 3 814 reprises, **0 faux refus** ; oracle de points **0 écart** sur 32 775 scores (495 non nuls) ; oracle des pillages (rang pris à l'instantané) **0 écart** sur 26 609 scores : 4 870 pillages ordinaires, 735 de mines, 560 de mondes robotisés, 417 de mondes à avance minière, 158 de mondes à convertis (138 registres recalculés), 4 de mondes bombés |
| `partie_complete_mesure.py 955 30 -1 5 --jusqu-a-la-finale --reprise --amorces-seules` | finale exacte, 0 faux refus, 0 levée réelle hors trésors | 30 parties complètes, 0 arrêtée ; 30 finales, 262 classements exacts (20 ex æquo), 30 reprises finales identiques ; 353 reprises, **0 faux refus** ; 353 rejeux identiques ; oracles de points, de trésors et de pillages 0 écart (238 pillages de mondes à trésor) ; 4 « SEUL » de fuzz et 1 `bot\|levee_reelle` d'amorce, tous `contenant_de_tresor_non_statique` et tous réduits à une bombe seule (« F_f L BOMBE » sur un support de trésor : limite connue du § 5.8.8, PC31, lot S3) ; **0 hors trésors** |
| `partie_complete_mesure.py 956 6 -1 5 --reprise --contrefacons`, familles nouvelles comprises (`anchor_forgeries` : historique effacé, inventé, rang ou délai changés au cadre final, monde bombé qui garde son historique, cargaison de MP + 1 au cadre final ou depuis « 13 », stock de MP + 1 au cadre final ou depuis « 16 ») | 0 contrefaçon acceptée | 78 reprises réelles, 0 faux refus ; 78 rejeux identiques ; 1 357 contrefaçons : 1 327 refusées à la reprise, 30 dès la publication, **0 acceptée** ; dont 625 des familles nouvelles (78 par famille, et 1 monde bombé qui garde son historique), toutes refusées à la reprise ; oracles 0 écart |
| même outil, `957 2`, familles nouvelles, sur `src` de 08f7c2a puis sur ce lot | les familles nouvelles reproduisent les défauts | avant : 191 contrefaçons des familles nouvelles **acceptées** (25 tours : historique effacé, inventé, rang et délai 25 fois chacun ; stock 25 et 25 ; cargaison 21 et 20) ; après : 25 reprises réelles, 0 faux refus, **0 acceptée** |
| couverture des contrôles nouveaux (enveloppe hors dépôt autour de `_complete_anchor_fault`, même `src`, graines 951 et 952 ; une reprise revalide tous les tours passés) | toutes acceptées | 18 135 validations de tour, **0 défaut** : 15 211 avec un historique de pillage à l'ouverture, 14 110 avec pillages (28 680), 1 067 avec bombes (1 118 mondes bombés), 1 891 sans ordre de chargement, 14 113 avec chargements (40 304), 9 802 avec extractions (14 729), 3 338 avec pertes de sondage, 1 427 avec PC, 100 avec cadeaux de flotte (106), 45 avec piratages (46) |
| `AnchorReviewTests` sur 08f7c2a (`PYTHONPATH=/tmp/s1fix4/base/src:tests`, 12 tests) | les défauts sont reproduits par les tests | 9 tests en échec (contrefaçons acceptées ; 11 échecs avec les sous-tests) et 2 erreurs de symboles nouveaux ; seul passe le test de la limite gardée |

**Non-régression** : copie de 08f7c2a (`git archive`, `/tmp/s1fix4/base`), chaque côté dans son processus avec ses
propres `src` et `tests`, sorties, sorties d'erreur et codes de retour comparés par `cmp` : `parite_fuzz.py 300
--traces` (`--base=7` et `--base=99`, avec et sans `--pirates`), `robotron_mi_partie.py 11 15 -1 5 <mode> --reprise`
(modes `robots`, `bombe`, `robotron-tirs`), `reprise_lot_q_mesure.py 1 300` : 8 sorties et 8 sorties d'erreur
identiques octet pour octet (1,36 Mo), 8 codes de retour nuls des deux côtés. Matrice
(`partie_complete_matrice.py --comparer`) : IDENTIQUE à 08f7c2a. Dans `tests/`, seul `partie_complete_mesure.py`
change : rang de l'oracle des pillages pris à l'instantané, familles de contrefaçons nouvelles sous `--contrefacons`.

### 5.9 Lot S2

#### 5.9.1 Bloc 0 réalisé : vérification par rejeu et instantané suivant ancré

Décisions NBL-D329 à NBL-D332. Aucune règle du jeu ne change ; `complet/1` reste non lançable. Aucune route web, aucun
lanceur. Le contrat de [reprise durable](reprise-durable.md) ne change pas : une réouverture ou une lecture ne lance
jamais le moteur sur un tour commité.

| Livré | Où | Portée |
| --- | --- | --- |
| Vérification explicite d'une partie par rejeu, en lecture seule (NBL-D329) | `replay_verification.verify_game` | tous les profils |
| Instantané N+1 égal à la dérivation du résultat N, à l'ouverture et à la reprise (NBL-D330) | `GameTurns.open`, `publication.following_snapshot` | `complet/1` |
| Faux refus corrigé : monde entièrement converti sous un allié en guerre (NBL-D332) | `_checkpoint._valid_allied_captures` | `complet/1` |
| Générateur : `VERIFICATION` avec `--reprise` ; contrefaçons comptées par contrôle avec `--contrefacons` (NBL-D331) | `tests/partie_complete_mesure.py` | recette |

**Lancer la vérification** (Python interne, à la demande de l'exploitation) :

```python
with DurableGame.reopen(chemin, clock=horloge_utc) as partie:
    compte_rendu = verify_game(partie)  # .turns : un verdict par tour ; .divergent : numéros des tours divergents
```

**Qui voit quoi** (détail : NBL-D331)

| Écart dans le fichier, empreinte refaite | Réouverture de `complet/1` | Vérification |
| --- | --- | --- |
| instantané N+1 qui s'écarte du résultat N | refuse | sans objet : la partie ne s'ouvre pas |
| résultat bien formé qui s'écarte des règles (depuis NBL-D340) | **accepte** | **détecte** |
| instantané du tour 1 encore ouvert | accepte | ne voit pas |
| chaîne entièrement refaite depuis un tour changé | accepte | ne voit pas |
| derniers tours retirés | accepte | ne voit pas |
| score, issues, noms ou souvenirs d'un rapport publié | accepte | ne voit pas |

**Mesures** (23 décembre 2026, `PYTHONHASHSEED=0`)

| Mesure | Résultat |
| --- | --- |
| contrefaçons des réviseurs acceptées à la reprise (`vb.py 11` et `24`, `vc.py 11`, `ve.py 11`) | 687 contrefaçons ; 10, 4, 0 et 11 acceptées à la reprise ; **25 sur 25 détectées par la vérification** ; 48 résultats réels conformes |
| `partie_complete_mesure.py <graine> 100 -1 5 --reprise --amorces-seules`, graines 1001, 1002, 1003 | 300 parties, 3 814 tours : 3 814 reprises, **0 faux refus** ; 3 814 tours conformes, puis 3 814 en rouvrant chaque partie de SQLite, **0 divergence** ; 0 écart sur 32 643 scores de points et 26 445 scores de pillages ; **0 levée réelle** d'un lot seul |
| même outil, `1004 30 -1 5 --jusqu-a-la-finale --reprise --amorces-seules` | 30 finales, 380 tours repris et conformes ; 0 écart d'oracle ; 2 levées réelles, toutes deux `contenant_de_tresor_non_statique` (bombe seule, limite connue PC31) ; 0 hors trésors |
| même outil, `1005 6` et `1006 6 -1 5 --reprise --contrefacons` | 12 parties, 144 tours repris et conformes ; 3 427 contrefaçons : 70 refusées dès la publication, **3 241 à la reprise** (dont 864 d'instantané N+1, 144 sur 144 pour chacune des six familles), **116 détectées par la seule vérification** (115 populations d'émigration, 1 industrie retirée), **0 non détectée** |
| parties réelles supplémentaires rouvertes et vérifiées, graines 1101 à 1104 (400 parties, sans mesure des lots seuls) | 4 985 tours conformes, 0 faux refus |
| autres profils : vérification après chaque résolution et publication durables de la suite existante (hors tests de `complet/1`, et sans trois modules de démonstration que l'outil n'a pas chargés) | 535 tours vérifiés, 93 profils, 0 divergence |
| autres profils : six falsifications de l'instantané N+1 (76 ouvertures, 48 profils) | 442 acceptées à la reprise sur 447 : même faille, documentée et non corrigée (NBL-D330) |
| 600 mondes, 16 joueurs, 20 tours résolus | `verify_game` 11 à 12 s, dont 8 à 9 s de lecture du fichier et 0,6 s de rejeu ; ancrage 0,010 s par reprise complète, pour une reprise de 7 à 8 s |

Avant la correction de NBL-D332, la graine 1001 donnait un faux refus (partie 52, tours 13 à 15), reproduit à 56d9a98. La
première passe de `--contrefacons 1005` s'arrêtait sur le même contrôle.

**Non-régression** : copie de 56d9a98 (`git archive`), un processus par côté, sorties, sorties d'erreur et codes de retour comparés par
`cmp` : `parite_fuzz.py 300 --traces` (`--base=7` et `--base=99`, avec et sans `--pirates`), `parite_fuzz.py 150
--reprise-tous`, `robotron_mi_partie.py 11 15 -1 5 <mode> --reprise` (modes `robots`, `bombe`, `robotron-tirs`),
`reprise_lot_q_mesure.py 1 300` : 9 sorties (1,36 Mo), 9 sorties d'erreur et 9 codes de retour identiques. Matrice
(`partie_complete_matrice.py --comparer`) : IDENTIQUE.

**Limites**

- Le verdict vaut pour le moteur qui vérifie : un tour résolu avant une correction faite sur place sort divergent sans
  fraude.
- Un fichier que la reprise refuse n'a pas de compte rendu par tour.
- L'essentiel du coût est la lecture du point de reprise, déjà prévue au lot S4 (§ 4.3).
- Hors de `complet/1`, l'instantané N+1 reste falsifiable.
- La liste des points que ni la reprise ni la vérification ne voient n'est pas donnée pour complète.

#### 5.9.2 Bloc 1 : noms des mines, robots et Foi, bombes

**Décisions du propriétaire (23 décembre 2026)** : NBL-D274 et NBL-D320 confirmées ; NBL-D323 remplacée par NBL-D333 ;
NBL-D329 à NBL-D332 acceptées.

**Nom de tout monde possédé (NBL-D333).** Le nom et les données d'une mine sont publiés ensemble. Le nom suit le monde
(pillage, prise, neutralisation, ouverture d'une mine). Un monde bombé garde son nom, mais publie `M#` sans lui.

**Robots et Foi (NBL-D334, NBL-D335).** Les robots affrontent toute la population ; les convertis tués font des martyrs,
sauf ceux que tue la cible du Jihad. Aucune conversion sur un monde robotisé. Refus retirés du dépôt :
`robots_sur_monde_converti_hors_tranche` et `convertis_sur_monde_robotise_hors_tranche`. Un même joueur qui envoie robots et
humains sur un monde reste refusé (PC20).

**Bombes (NBL-D336, NBL-D337, NBL-D274).** La bombe tue tous les convertis et fait des martyrs. Une mine bombée devient
neutre, garde son nom et perd sa capacité minière (NBL-D388). Le Missionnaire ne perd pas ses 100 points sur un monde de la cible de son
Jihad. Restent hors tranche : tirs, robots et cargaisons de populations sur une mine.

### 5.10 Étape 1 du plan simplifié : un moteur qui ne se bloque plus

- **Ordre sans effet** (NBL-D339), **trésors attachés à leur support** (NBL-D338), **reprise allégée** (NBL-D340),
  **populations à bord d'une flotte piratée ou offerte** (NBL-D341).
- **Mesure** (`tests/parties_entieres_mesure.py`, 20 tours, dernier tour compris) : 300 parties avec
  trésors (270 petites, 30 moyennes), 6 000 tours, 363 553 ordres déposés : 300 terminées, 0 arrêtée ; 148 tours avec
  un ordre sans effet (2,5 %) ; rejeux identiques, oracles sans écart. Avec `--reprise` (30 parties, 600 tours) :
  600 reprises exactes, 600 tours conformes au rejeu.
- **Cas rencontrés, à écrire dans cet ordre** : `surpopulation_et_mine_hors_tranche` 51 ;
  `traversee_trou_noir_hors_tranche` 50 ; `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` 40 ;
  `embuscade_revisite_extremite_hors_tranche` 7 ; `interaction_en_trajet_hors_tranche` 3 ;
  `tir_protections_flotte_vide_hors_tranche` 1.
- **Graines** : 601 à 612 (mondes), 701 à 712 (flottes), dix parties chacune ; 801 à 806 (`--moyen`), 811 à 813 (flottes) et
  821 à 823 (mondes) avec `--reprise`, cinq parties chacune.

### 5.11 Revue face aux règles, lot 1 : neutre, mines, robots

- **Règles** : NBL-D346 à NBL-D351. I26, I27 (mines) et I32 (neutre) sont codés ; les tableaux des § 2 et 5.8 gardent les
  codes des autres profils.
- **Mesure** (`tests/parties_entieres_mesure.py`, graines 1 à 4, 25 parties chacune, les deux dernières avec trésors) : 100
  parties terminées, 0 arrêtée ; 119 tours sur 2 000 avec un ordre sans effet (6 %).
- **Cas restants** : `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` 52 ;
  `embuscade_revisite_extremite_hors_tranche` 37 ; `traversee_trou_noir_hors_tranche` 28 ;
  `interaction_en_trajet_hors_tranche` 9 ; `budget_de_production_insuffisant` 2.

### 5.12 Revue face aux règles, lot 2 : FAQ, Marchand, points ambigus

- **Règles** : NBL-D353 à NBL-D358. Le refus de NBL-D291 (`propriete_du_marche_hors_tranche`) ne joue plus dans `complet/1`.
- **Mesure** (`tests/parties_entieres_mesure.py`, graines 21 à 24, 85 parties dont 35 avec trésors) : 85 terminées, 0 arrêtée ;
  63 tours sur 1 700 avec un ordre sans effet (4 %) ; aucun écart des oracles.
- **Cas restants** : `embuscade_revisite_extremite_hors_tranche` 35 ; `traversee_trou_noir_hors_tranche` 15 ;
  `interaction_en_trajet_hors_tranche` 9 ; `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` 5.

### 5.13 Revue face aux règles, lot 3 : protections, embuscades, espionnage

- **Règles** : NBL-D359 à NBL-D365. I10, I23, I30 (tirs des VI et des VP, PC15), I37 (espionnage, PC33) et `Z` sont codés ; les
  tableaux du § 2 gardent l'état d'avant S2.
- **Mesure** (`tests/parties_entieres_mesure.py`, graines 33 à 35, 52 parties : 12 avec trésors sur les mondes et `--reprise`,
  20 avec trésors sur les flottes, 20 sans) : 52 terminées, 0 arrêtée ; 57 tours sur 1 040 avec un ordre sans effet (5 %) ;
  240 reprises exactes, 240 tours conformes au rejeu ; aucun écart des oracles.
- **Peu exercé par le hasard** : un tir conditionnel sur un monde n'y part presque jamais ; seuls les tests unitaires le couvrent.
- **Cas restants** : `embuscade_revisite_extremite_hors_tranche` 35 ; `traversee_trou_noir_hors_tranche` 19 ;
  `interaction_en_trajet_hors_tranche` 3 ; `cargaison_populations_et_perte_de_vaisseaux_hors_tranche` 2.
- **Matrice des profils** : aucune case changée hors de `complet/1`.

### 5.14 Revue face aux règles, lot 4 : trous noirs, trajets, cargaisons

- **Règles** : NBL-D366 à NBL-D369. Les quatre cas restants du § 5.13 sont codés.
- **Mesure** (`tests/parties_entieres_mesure.py`, graines 51 à 54, 72 parties : 20 avec trésors sur les mondes, 12 avec trésors sur
  les flottes et `--reprise`, 40 sans) : 72 terminées, 0 arrêtée ; aucun ordre rendu sans effet par un cas non prévu sur
  1 440 tours ; 240 reprises exactes, 240 tours conformes au rejeu ; aucun écart des oracles.
- **FAQ vérifiée, déjà conforme** : N07 (robots tués par des populations débarquées, aucune perte de points), N08 (convertis d'un
  Missionnaire tués par sa propre bombe, comptés comme des populations ordinaires, sans martyrs), I03 (le joueur voit le monde où
  l'embuscade a vidé sa flotte), C01 (une émigration vers un monde possédé renseigne sans le prendre).
- **Revue indépendante** : une flotte qui portait la bombe, des convertis et des robots se relisait sans sa bombe au point de
  reprise, et le tour suivant ne s'ouvrait plus ; corrigé par un champ distinctif. Corrigés aussi : « D x P » ne compte plus les
  robots au dépôt, un trou noir connu est signalé dans le formulaire d'itinéraire et l'aperçu.

### 5.15 Deux dernières limites de la revue

- **Règles** : NBL-D376 (cargaison excédentaire perdue au sondage, au transfert et à la MEVA) et NBL-D377 (cadeau d'un monde
  entièrement converti).
- **Mesure** : 92 parties (`tests/parties_entieres_mesure.py`, graines 201 à 204) et 103 parties forçant ces ordres : 195
  terminées, aucun cas non prévu sur 3 900 tours, 840 reprises exactes, 840 tours conformes au rejeu.

## 6. Risques principaux

1. **Persistance en XL** : environ 3 s par lecture et 7 s par dépôt au tour 15, en croissance linéaire. Sans S4,
   une partie XL n’est pas exploitable par le web.
2. **Combinatoire des interactions** : 40 interactions jamais réunies, 94 codes de levée ; avec 16 joueurs, les
   tours combinés (information cachée) lèvent plus souvent que dans les mesures à quatre joueurs. Une levée en
   partie réelle bloque le tour : l’objectif est 0 sur les simulations massives, et une procédure d’arbitre tracée
   ([nebula-exploitation](../../.agents/skills/nebula-exploitation/SKILL.md)) pour le résidu.
3. **Régression des profils existants** par l’ajout du prédicat de tête : parade par la matrice et les
   différentiels octet pour octet à chaque lot.
4. **Point de reprise** : le combat du poids 14 n’est pas recalculé (NBL-D226) ; S2 l’enrichit. Un lot dédié au
   recalcul complet reste à prévoir hors de ce plan.
5. **Arbitrages sans source** : PC13, PC14, PC17, PC19, PC21, PC28 et PC33 en partie sont des choix du projet,
   pas des règles attestées ; ils sont consignés comme tels.
6. **Revue unique par gros lot** : chaque lot touche le moteur, le dépôt, la reprise et l’interface. La revue doit
   disposer des mesures de fin de lot et des scripts de matrice.

## 7. Hors du profil `complet/1`

- **La Chose** : désactivée (NBL-D03, A11).
- **Reprojection complète du rapport à la reprise** (R7) : décision d’exploitation.
- **Refonte de l’interface** (ordres sur l’écran de la carte, maquettes) : consigne du propriétaire, après le
  profil.
- **Formats historiques** (NBT, NBA, AVD) : non promis.
- **Recalcul complet du combat au point de reprise** (Q8, NBL-D226) : lot dédié.

## Rejouer les mesures de ce plan

Scripts hors dépôt, non versés (consigne : seul ce document est commité) :

```sh
# Carte des prédicats et des actions par tête de chaîne
python3 -I /tmp/carto/m.py
# Performance : galaxie 30 × 30, 600 mondes, 16 joueurs, 30 tours, graine 7 (avec ou sans point de reprise)
python3 -I /tmp/perf/xl.py 30 30 600 16 30 7
python3 -I /tmp/perf/xl.py 30 30 600 16 15 7 --reprise    # capture, restauration et DurableGame au tour 15
python3 -I /tmp/perf/xl.py 40 40 1200 24 12 5
```

`/tmp/perf/xl.py` importe `tests/robotron_mi_partie.py`, remplace `ROLES` par 16 ou 24 joueurs (Robotron,
Empereur, Antiquaire), profil `robotron-tirs/1`, sans trou noir (avec trous noirs : levée au tour 2, § 1.3).
