# Mondes, production et recherche

Population, industries, mines, recherche, espionnage, noms. [Toutes les décisions](README.md).

## NBL-D08 — Main-d’œuvre des nouveaux habitants (acceptée le 7 décembre 2026)

> **Amendée dans `complet/1` par NBL-D387.**

Un habitant né pendant la mise au point peut produire immédiatement et
est disponible pour l'extraction de MP de ce tour. Par exemple, si un
monde sans autre dépense de main-d’œuvre passe de 7 à 8 habitants et
que sa capacité minière est de 10, il extrait 8 MP. Cette décision ne
dit pas comment compter le travail d'un habitant ayant émigré au cours
du même tour dans les cas litigieux.

R02 §§ III.1.6 et VIII.1, p. 8 et 47, exclut les habitants déjà occupés et
place la croissance avant l'extraction. Le texte ne précise pas
explicitement la disponibilité immédiate des nouveaux habitants.

## NBL-D09 — Compteur d’une mine capturée (acceptée le 7 décembre 2026)

> **Amendée dans `complet/1` par NBL-D386.**

Compter le tour de capture comme premier tour de possession du nouveau
propriétaire. À la mise au point de ce tour, le nouveau compteur vaut 1
indépendamment de la durée de possession du précédent propriétaire.
Cela ne rétablit ni croissance ni extraction au tour de capture, et
ne modifie pas le traitement des cadeaux.

R02 §§ III.1.5–6, VII.4 et VIII.1, p. 7–8 et 44–47, distingue la prise et
la mise au point. Le point de départ du compteur lors d'une capture est
une convention du projet.

## NBL-D13 — Population locale disponible pour la mine (acceptée le 7 décembre 2026)

> **Amendée dans `complet/1` par NBL-D387.**

Calculer l'extraction à partir de la population présente sur le monde après
l'émigration et les naissances. Les arrivants peuvent travailler à la mine
de destination dès ce tour, comme les nouveau-nés selon NBL-D08. Les
départs ont déjà réduit la population d'origine et ne sont pas décomptés
une seconde fois. Les habitants occupés à d'autres tâches restent exclus.
Sans naissance ni autre tâche, deux mines initialement peuplées de cinq
habitants, avec une capacité suffisante, extraient 4 et 6 MP si l'une envoie
un habitant à l'autre.

R02 §§ III.1.6 et VIII.1, p. 8 et 46–47, place l'émigration avant la mise
au point et, à la mise au point, la croissance avant l'extraction puis
le calcul des industries actives. L'utilisation de la population nette,
arrivants compris, est la convention de Nebula pour ce décompte. Les MP
extraites sont créditées seulement à la mise au point et ne financent pas
les ordres de ce tour. Le traitement du tour de capture reste celui de
NBL-D09. Voir [l'oracle D13](../archives/extraction-mines.md).

Depuis [NBL-D89](#nbl-d89--main-dœuvre-dune-mine-selon-d13-dans-les-profils-du-blocage-acceptée-le-13-décembre-2026)
(lot P4), la mise au point des profils du blocage industriel qui n'avaient pas
D13 calcule aussi l'extraction et les industries actives selon D13, sans
publier l'activité ni en limiter le budget suivant.

## NBL-D17 — Capacité minière pendant la récupération (acceptée le 7 décembre 2026)

> **Amendée dans `complet/1` par NBL-D395.**

Pendant le tour du pillage et les trois suivants, la capacité minière
effective est nulle. La mine n'extrait pas de MP et vaut 0 point de capacité
à l'Empereur, même si sa capacité nominale affichée vaut 3. Dès récupération,
le score retient à nouveau la capacité effective, pas le nombre de MP
effectivement extraites. Un nouveau pillage relance les quatre tours.

Le compteur de possession et les paliers de sept tours ne sont pas
suspendus. Une capacité de 3 passe à 4 dès le septième tour de possession,
même pendant le blocage. Cela ne rétablit ni l'extraction ni les points de
capacité avant récupération. La limite reste de 10. La capture conserve le
délai propre au monde et applique le compteur du nouveau propriétaire selon
D09, sans extraction au tour de capture.

R02 § III.1.6, p. 8, définit le palier. § V.2, p. 23, distingue en pratique
le blocage et la capacité nominale du rapport. § VI.1, p. 27, rattache
les points de l'Empereur à la capacité sans expliciter ce blocage. D17 fixe
leur interaction. Voir [la recette](../archives/phases-du-monde.md#pillage-ordinaire-raccordé-au-poids-16).

## NBL-D51 — Blocage d’une mine dans `missionnaire-conversion/1` (acceptée le 12 décembre 2026)

Dans `missionnaire-conversion/1`, des VC en guerre d’un autre joueur sur une
mine industrielle possédée bloquent sa production comme sur un monde
ordinaire (IV.7, NBL-D07) : relevé au poids 1, budget des UP du tour réduit
d’autant, au lieu du refus `blocage_industriel_minier_hors_tranche`. À la mise
au point, la croissance et l’extraction suivent D08, D09 et D13 sans tenir
compte du blocage, qui n’arrête que les industries ; les industries actives
sont l’activité retenue par D13, moins les UP que le relevé bloque, comme pour
`min(industries, population, MP)` sur un monde ordinaire. Cette activité est
publiée au propriétaire, compte dans le motif « industries actives » de
l’Empereur et, comme toute activité D13, limite le budget du tour suivant
avec le relevé de ce tour. À l’étape de capture, une mine qui change de
propriétaire reprend son relevé comme un monde ordinaire (D50). L’aperçu
ignore les postures adverses, comme ailleurs. Les autres profils,
`mines-conventions/1` compris, refusaient ce cas ; NBL-D55 y étend ce relevé.

E0, mine d’E de capacité 2, a 10 habitants dont 9 convertis de Miria,
4 industries et 20 MP ; E y garde 2 VC en guerre. Au tour 4, les 9 convertis
valent 2,25 : E0 passe à Miria au compteur 1. Au tour 5, sans ordre, les 2 VC
d’E bloquent 2 des 4 UP de Miria : sa recherche de 2 UP passe, celle de 3 UP
est refusée (`budget_de_production_insuffisant`). À la mise au point, E0 croît
à 11 habitants et extrait 2 MP (22 MP) ; D13 laisse 4 industries, dont 2
bloquées : 2 industries actives. Si E0, mine d’E avec 1 VP, 4 industries et
20 MP, accueille 8 VC de Miria en guerre, 8 − 1 = 7 UP dépassent la défense :
E compte 0 industrie active, comme sur un monde ordinaire ; la première
lecture de D51, qui ignorait le blocage à la mise au point, lui en donnait 4,
soit 4 points d’Empereur pour des industries qui ne produisent pas.

R02 § IV.7, pp. 21–22, compte les VC adverses en guerre contre les industries
d’un monde possédé sans distinguer les mines et dit qu’une industrie bloquée
« ne peut pas produire » ; p. 18, les industries actives sont celles qui
« peuvent effectivement produire » ; § VIII.1, pp. 46–47, place la production
aux poids 6 et 7, l’extraction puis le calcul des industries actives à la mise
au point. Le blocage retiré après l’activité D13 reprend le calcul du monde
ordinaire. Conséquence de D13 : une mise en paix de l’assiégeant au poids 1
suivant lève le relevé de ce tour, mais pas la limite de l’activité publiée
au tour précédent, alors qu’un monde ordinaire retrouve tout son budget.
Révision acceptée le 13 décembre 2026. Recommandation retenue selon la
consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m3--profil-missionnaire-conversion1).

## NBL-D55 — Blocage d’une mine et relevé repris à la capture dans les profils ordinaires (acceptée le 13 décembre 2026)

Périmètre : tout profil pour lequel `blockade_supported` est vrai, c’est-à-dire
`blocage-industriel/1` et chaque profil qui en reprend le blocage industriel
(IV.7). `mine_blockade_supported` et `blockade_retake_supported` valent ce
prédicat. Deux règles du lot M3 s’y appliquent désormais hors du profil
Missionnaire :

1. Des VC en guerre d’un autre joueur sur une mine industrielle possédée
   bloquent sa production comme sur un monde ordinaire (NBL-D07, NBL-D51) :
   relevé au poids 1 et budget des UP du tour réduit d’autant, au lieu du
   refus `blocage_industriel_minier_hors_tranche`. Croissance et extraction
   ignorent le blocage. Les industries actives de la mise au point sont
   l’activité du profil moins les UP que le relevé bloque : l’activité D13
   là où D13 s’applique, sinon `min(industries, population, MP)` après
   l’extraction. Sans D13, cette activité ne limite pas le budget du tour
   suivant, que le relevé du poids 1 fixe de nouveau ; l’instantané suivant
   n’admet sous le maximum que cette valeur, le maximum moins le blocage de
   son orbite.
2. Aux étapes de capture et de piratage automatique, un monde qui change de
   propriétaire (capture ordinaire ou neutralisation) ou dont une flotte
   change (enveloppe vide, flotte prise par le Pirate) reprend son relevé face
   au propriétaire et à l’orbite de cette étape, pour la seule activité de la
   mise au point (NBL-D50), au lieu du refus
   `blocage_industriel_variable_hors_tranche`. Le budget du tour reste celui
   du poids 1.

Tout autre changement du relevé en cours de tour (arrivée, départ, tir,
construction, sondage ou émigration) reste refusé. Un tour qui se résolvait
déjà donne exactement le même résultat. Seuls des tours autrefois refusés,
sans résultat officiel, sont désormais résolus.

A0, mine d’A de capacité 1 au compteur 1, a 30 industries, 100 habitants,
25 MP, 3 VI et 1 VP ; A y a 2 VC en paix et B 10 VC en guerre. Les 10 VC
dépassent d’une unité la défense de 9 (3 VI × 2, 1 VP, 2 VC selon D07) :
A dispose de 24 UP et 25 UP sont refusées (`budget_de_production_insuffisant`),
comme sur le monde ordinaire de R02 p. 22. Sans ordre, A0 passe au compteur 2
et extrait 1 MP (26 MP) : min(30, 26, 100) − 1 = 25 industries actives, au
lieu d’un tour refusé. Sans les 2 VC d’A, 3 UP sont bloquées : 23 industries
actives. Au tour suivant, dans `blocage-industriel/1`, le budget vaut
min(30, 100, 26) − 1 = 25 UP. E0, monde d’E sans protection, a 10 habitants,
10 industries et 20 MP ; P y a 8 VC en guerre. Au poids 1, 8 des 10 UP d’E
sont bloquées : E ne peut engager que 2 UP. À l’étape de capture, P prend
E0 et ses VC le défendent : 10 industries actives, au lieu du refus
`blocage_industriel_variable_hors_tranche`. Si E0 est une mine de capacité 2
avec 4 industries, P la prend au compteur 1 (D09) avec ses 20 MP : 4 industries
actives. Si E0 a 1 VP et qu’E y garde 6 VC en paix face à 12 VC en guerre du
Pirate P, 5 des 10 UP d’E sont bloquées au poids 1 ; le VP empêche la capture,
mais le piratage prend les 6 VC d’E (12 ≥ 3 × 1) : face à 18 VC, E0 compte
0 industrie active, au lieu du refus.

R02 § IV.7, pp. 21–22, compte les VC adverses en guerre contre les industries
de tout monde possédé, sans distinguer les mines. Il précise qu’une industrie
bloquée « ne peut pas produire ». § VIII.1, pp. 46–47, place la production aux
poids 6 et 7, la capture après le poids 15, les piratages après la capture et
les pillages du poids 16 (p. 47), l’extraction puis l’activité à la mise au
point. § VI.2.2, p. 28, rend le piratage automatique : « il n’y a aucun ordre à
donner ». Le fuzz de
[la parité dépôt-résolution](../archives/parite-depot-resolution.md) montre que ces deux
refus formaient 53 % des refus sans ordre des neuf profils du blocage mesurés
(1 918 sur 3 615), et 100 % de ceux de `rapport-chargements-mp/1`. Avec un
Pirate, le piratage seul laissait encore 45 à 62 refus sans ordre
`blocage_industriel_variable_hors_tranche` pour 1 000 galaxies dans
`piratage-automatique/1`, `neutralisation-mines/1`,
`rapport-chargements-mp/1` et `tresors-statiques/3` ; la reprise au piratage
les retire tous.

NBL-D55 retire ces deux refus ; elle ne garantit pas qu’un tour sans ordre ne
puisse plus échouer du seul fait d’un siège. Dans les profils sans D13
(`blocage-industriel/1`, `pilote-ordinaire/3` à `/5`, `mines-conventions/1`,
`annulation-embuscade/1`, `embuscade-orbite/1`, `flottes-videes/1`,
`nommage-mondes/1`, `sondage-cargaison/2` et les profils `tirs-*`), le siège
d’une mine dont la population limite l’extraction mène à un refus sans ordre
au tour suivant. A0, mine d’A de capacité 1 au compteur 1, a 10 industries,
5 habitants (plafond 5), 3 MP et 1 VI ; B y a 10 VC en guerre. Avant NBL-D55,
le tour 4 est refusé (`blocage_industriel_minier_hors_tranche`). Depuis, il se
résout : le siège ramène l’activité à 0 et A0 extrait 1 MP (4 MP). Le tour 5,
sans ordre, est refusé (`industrie_et_main_d_oeuvre_miniere_hors_tranche`) :
sans D13, la main-d’œuvre minière ne départage plus les industries actives.
Aucun tour résolu ne change, mais le refus passe du tour du siège au tour
suivant. Le lot P4 (D13 dans les profils qui ne l’ont pas) le lève :
voir [NBL-D89](#nbl-d89--main-dœuvre-dune-mine-selon-d13-dans-les-profils-du-blocage-acceptée-le-13-décembre-2026),
qui remplace aussi la règle de l’instantané ci-dessus (toute activité jusqu’au
maximum est admise).

Limite reprise de NBL-D51 : là où D13 s’applique, l’activité publiée d’une
mine assiégée limite le budget du tour suivant. Si l’assiégeant passe en paix
au poids 1 suivant, le relevé de ce tour est levé, mais la mine reste limitée
par l’`active` publié au tour précédent, alors qu’un monde ordinaire retrouve
tout son budget. Cette limite vaut désormais pour `pilote-ordinaire/6` (v6),
`pilote-ordinaire/7` (v7), `rapport-chargements-mp/1` et tous les profils du
blocage dotés de D13, et non plus pour le seul `missionnaire-conversion/1`.

Politique de version, confirmée par le propriétaire du projet le 13 décembre 2026
(correction sur place des refus du moteur).
Le projet crée en principe une nouvelle version de profil pour toute
évolution de règle, afin qu’une partie garde les règles de son ouverture.
NBL-D55 modifie les profils sur place, sans nouvelle version : aucun tour
déjà résolu ne change, seuls des tours qui échouaient sans résultat officiel
se résolvent, et aucun format publié ne change. Le fuzz différentiel contre
`origin/main`, exécuté dans des processus séparés, l’a vérifié (aucun tour
résolu ni aucun autre refus ne change) ; le rejeu et la reprise entre
versions aussi : chaque résolution du moteur antérieur, encodée par le codec
des points de reprise, est décodée et recalculée à l’identique. Une nouvelle
version par profil aurait laissé les parties en cours sur ces refus sans rien
protéger. Le propriétaire du projet doit encore confirmer cette dérogation au
versionnement par partie. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [la parité dépôt-résolution](../archives/parite-depot-resolution.md#p1--nbl-d55-réalisé).

## NBL-D89 — Main-d’œuvre d’une mine selon D13 dans les profils du blocage (acceptée le 13 décembre 2026)

Périmètre : tout profil pour lequel `blockade_supported` est vrai et qui n’a
pas D13 (`local_mining_workforce_supported` faux) : `blocage-industriel/1`,
`pilote-ordinaire/3` à `/5`, `mines-conventions/1`, `tirs-concentres/1`,
`tirs-protections/1`, `tirs-protections-mixtes/1`, `sondage-cargaison/2`,
`flottes-videes/1`, `embuscade-orbite/1`, `annulation-embuscade/1`,
`nommage-mondes/1` et les profils Robotron `robotron-combat/1`,
`robotron-robots/1`, `robotron-construction/1` et `robotron-attaque/1`. Les
profils dotés de D13 (v6, v7, `rapport-chargements-mp/1`, Missionnaire M3 à
M7, etc.) ne changent pas. `mine_workforce_settlement_supported` vaut
`local_mining_workforce_supported` ou `blockade_supported`.

À la mise au point, l’extraction et les industries actives d’une mine possédée
suivent NBL-D13 : la main-d’œuvre est la population après l’émigration (départs
déduits au poids 5, arrivants compris) et les naissances du tour, moins les
ouvriers des autres tâches ; les industries actives valent
`min(industries, MP, population − ouvriers − MP extraites)`, moins le blocage
relevé (NBL-D55). Dans les profils Robotron, les robots construits au tour ne
travaillent pas (NBL-D79). Cela remplace les refus
`industrie_et_main_d_oeuvre_miniere_hors_tranche`, `emigration_et_mine_hors_tranche`
et `croissance_et_main_d_oeuvre_miniere_hors_tranche`. D09 (tour de prise) ne
change pas ; la prise ordinaire d’une mine reste refusée là où D09 manque (P5).

Le reste du profil ne change pas : le rapport ne publie pas l’activité
(`IndustryMineDetails`), l’aperçu ne la lit pas, et le budget d’ouverture reste
`min(industries, population, MP)` moins le blocage du poids 1, que l’activité
publiée ne limite pas (comme dans NBL-D55). L’instantané admet toute activité
entière d’une mine jusqu’à son maximum, au lieu du seul maximum moins le blocage
de son orbite.

A0, mine d’A de capacité 1 au compteur 1, a 10 industries, 5 habitants
(plafond 5), 3 MP et 1 VI ; B y a 10 VC en guerre. Au tour 4, l’activité tombe à
0 et A0 extrait 1 MP (4 MP), comme avant. Au tour 5 sans ordre, autrefois refusé,
5 habitants dont 1 à l’extraction laissent 4 industries possibles, toutes
bloquées : activité 0, 5 MP, comme dans `mines-population-locale/1`. Dans
`mines-conventions/1`, A0 (capacité 5, 1 industrie, 6 habitants au plafond,
5 MP) envoie 1 émigrant vers N : 5 habitants, 1 UP d’émigration, 4 MP extraites,
9 MP et 0 industrie active, au lieu de `emigration_et_mine_hors_tranche` ; au
tour suivant, A peut encore engager 1 UP sur A0. Dans `blocage-industriel/1`,
sans D08, une mine de 7 habitants (plafond 8, capacité 10, sans industrie)
compte sa naissance et extrait 8 MP, comme `mines-conventions/1`, au lieu de
`croissance_et_main_d_oeuvre_miniere_hors_tranche`.

Un tour déjà résolu donne exactement le même résultat : les trois refus
levaient dès que migrants, naissances ou extraction auraient changé l’extraction
ou l’activité, et l’ancien calcul encadre celui de D13. Seuls des tours
autrefois refusés, sans résultat officiel, se résolvent. Le fuzz différentiel
contre `origin/main`, dans des processus séparés, le vérifie sur 25 600
galaxies (aucun tour résolu ni autre refus changé), et 13 366 résolutions
d’`origin/main` sont décodées par le codec des points de reprise et recalculées
à l’identique. Dans les 17 profils concernés mesurés, aucun refus de
main-d’œuvre minière ne reste et aucun refus sans ordre après un tour résolu
(164 sur 1 000 ou 600 galaxies par profil avant P4) ; les 211 refus de ces codes
dus à des lots acceptés au dépôt sont levés. Voir
[la parité dépôt-résolution](../archives/parite-depot-resolution.md#p4--nbl-d89-réalisé).

La garde du dépôt de Robotron (NBL-D70, NBL-D81, NBL-D88) refuse encore
(`main_d_oeuvre_miniere_hors_tranche`) des lots que la base résout désormais,
et la réserve d’une mine robotisée industrielle (NBL-D76) reste exigée : ces
refus deviennent seulement prudents.

Lectures alternatives : (a) D13 entier, avec l’activité publiée au rapport et
limitant le budget suivant : le rapport des tours déjà résolus changerait de
format (`ActiveIndustryMineDetails`), d’où de nouvelles versions de profil, et
l’aperçu de ces versions devrait lire une activité que les rapports antérieurs
ne publient pas ; (b) de nouvelles versions `…/2` avec le présent calcul :
elles laisseraient les parties en cours sur ces refus sans rien protéger.
Limite retenue : dans ces profils, une mine dont tous les habitants ont extrait
garde au tour suivant `min(industries, population, MP)` UP, alors qu’un profil
doté de D13 la limite à l’activité publiée. Cet écart à R02 (§ VIII.1 p. 47 : « on
détermine le nombre d’industries actives le tour suivant ») est retenu, selon la consigne
du propriétaire du projet du 12 décembre 2026 : sans lui, ces tours restaient refusés et
la partie bloquée ; le corriger exige un nouveau format publié, donc de nouvelles versions
de profil. Dans les profils Robotron, les arrivants humains travaillent dès le tour (D13)
et les robots construits non (NBL-D79) ; les deux ne coexistent jamais sur un monde
(NBL-D77). Dans ces profils, une partie des anciens refus devient
`mine_robotisee_main_d_oeuvre_hors_tranche` (réserve de NBL-D76), qui reste un refus.

R02 § III.1.6, p. 8 (les habitants occupés ne travaillent pas à la mine),
§ VIII.1, pp. 46–47 (émigration avant la mise au point ; croissance, extraction
puis industries actives) ; NBL-D08, NBL-D13, NBL-D55, NBL-D79. Politique de
version de NBL-D55 (correction sur place des refus du moteur), validée par le
propriétaire du projet le 13 décembre 2026.

## NBL-D106 — D09, blocage IV.7 et main-d’œuvre minière dans les profils anciens, là où la base refuse (acceptée le 13 décembre 2026)

Lot P5 de la [parité dépôt-résolution](../archives/parite-depot-resolution.md#p5--nbl-d106-réalisé). Trois règles déjà
retenues et appliquées dans les profils suivants s’appliquent, sur place, aux profils anciens qui refusaient
le tour à leur place. Trois prédicats nouveaux les portent ; aucun prédicat existant ne change de valeur.

1. **Prise d’une mine (NBL-D09, `mine_capture_fallback_supported`, tout profil doté de mines).** Là où D09
   manque (`mines-ordinaires/1` à `combat-chaines/1`, `capture-ordinaire/1`, `fuite-directe/1`,
   `blocage-industriel/1`, `pilote-ordinaire/3`, `tirs-concentres/1`, `tirs-protections/1`,
   `sondage-cargaison/2`), une mine prise à l’étape de capture ou par émigration suit `mines-conventions/1` :
   compteur du preneur à 1, capacité acquise et stock conservés, ni croissance ni extraction au tour de la
   prise. Une mine disputée est neutralisée (NBL-D105). Cela remplace
   `capture_ordinaire_de_mine_hors_tranche` et `compteur_capture_miniere_hors_tranche`.
2. **Blocage industriel (R02 § IV.7, `blockade_fallback_supported`).** `capture-ordinaire/1` et
   `fuite-directe/1`, seuls profils de la capture sans blocage, relèvent le blocage avec les règles de
   `blocage-industriel/1` (`_blockade_rules`) : relevé et budget au poids 1, D07, mine bloquée (NBL-D55),
   relevé repris après chaque phase (NBL-D103) pour l’activité de la mise au point. Cela remplace
   `blocage_production_hors_tranche`.
3. **Main-d’œuvre d’une mine (NBL-D13 à la mise au point, `mine_workforce_fallback_supported`, tout profil
   doté de mines).** Les profils sans D13 ni blocage (`mines-ordinaires/1` à `combat-chaines/1`,
   `capture-ordinaire/1`, `fuite-directe/1`) comptent l’extraction et les industries actives selon NBL-D89,
   au lieu de `industrie_et_main_d_oeuvre_miniere_hors_tranche`, `emigration_et_mine_hors_tranche` et
   `croissance_et_main_d_oeuvre_miniere_hors_tranche`. Comme dans NBL-D89, le rapport ne publie pas l’activité,
   elle ne limite pas le budget suivant, et l’instantané admet toute activité entière jusqu’à son maximum.

Exemples. Dans `capture-ordinaire/1`, `pilote-ordinaire/3` et `blocage-industriel/1`, N, mine d’E (capacité 2,
compteur 6), 10 habitants, 7 MP, sans protection, et FA, 4 VC d’A en guerre : A prend N au compteur 1, avec
7 MP, sa capacité 2 et ses 10 habitants, sans croissance ni extraction ; au troisième tour suivant sans ordre,
le compteur vaut 4 (au lieu de `capture_ordinaire_de_mine_hors_tranche`). Si FE, 2 VC d’E, y est aussi en
guerre, N devient neutre avec 7 MP et sa capacité. Si N est neutre et vide et qu’A y émigre 2 habitants, A la
prend au compteur 1 avec 2 habitants et 5 MP (au lieu de `compteur_capture_miniere_hors_tranche`). Dans
`capture-ordinaire/1` et `fuite-directe/1`, N, monde d’E de 10 habitants, 10 industries, 20 MP et 2 VI, porte
8 VC d’A en guerre : la défense vaut 4, 4 UP sont bloquées, E dispose de 6 UP (7 sont refusées,
`budget_de_production_insuffisant`) et N compte 6 industries actives, comme dans `blocage-industriel/1` (au
lieu de `blocage_production_hors_tranche`). A0, mine d’A (capacité 3, compteur 4) de 10 industries,
5 habitants au plafond et 10 MP : 3 habitants extraient, 13 MP, et min(10, 13, 5 − 3) = 2 industries actives
(au lieu de `industrie_et_main_d_oeuvre_miniere_hors_tranche`) ; au tour suivant, A peut encore engager
min(10, 5, 13) = 5 UP.

R02 § VII.4 p. 44 : « Tout monde capturé ne produit pas de MP au tour où il est capturé » ; § III.1.6 p. 8 :
« Un monde qui change de propriétaire ne produit pas de MP » et « on regarde le nombre total de populations
auquel on ôte le nombre de populations qui ont effectué une tâche (production, émigration,...) » ; § IV.7
pp. 21–22 : « toute flotte ennemie (non alliée) peut empêcher vos industries de produire » ; § VIII.1
pp. 46–47 (émigration, capture, puis croissance, extraction et activité à la mise au point). NBL-D09, NBL-D13,
NBL-D55, NBL-D89, NBL-D103 et NBL-D105 en tranchent le détail ; le moteur les applique déjà ailleurs.

Un tour déjà résolu donne exactement le même résultat : la prise d’une mine sans D09 et le blocage hors des
profils du blocage faisaient toujours refuser le tour (sans VC adverse en guerre sur un monde industriel à
aucun des trois contrôles de l’ancienne garde, le relevé du blocage reste vide et l’activité vaut
`min(industries, MP, population)`) ; les refus de main-d’œuvre levaient dès que l’ancien calcul différait de
D13, qui l’encadre sinon (NBL-D89). Seuls des tours refusés, sans résultat officiel, se résolvent. Aucun format
publié ne change (`MiningWorldDetails` publiait déjà le compteur, l’événement `blocage_industriel` existe).

Lectures écartées :

- **Étendre les prédicats existants** (`mining_conventions_supported`, `blockade_supported`,
  `mine_workforce_settlement_supported`) : ils portent aussi D08, le blocage du dépôt et d’autres chaînes de
  profils ; la matrice des profils changerait au-delà des refus levés ;
- **Nouvelles versions de profil** : les parties en cours resteraient sur ces refus sans rien protéger ;
- **Refus au dépôt** : ces refus naissent surtout sans ordre (orbite tirée, arrivée d’autres joueurs, siège,
  croissance), qu’aucun diagnostic ne prévient ;
- **Limiter la main-d’œuvre à `capture-ordinaire/1`** (lecture littérale du plan) : `fuite-directe/1` et les
  profils antérieurs à la capture dotés de mines gardaient les mêmes refus sans ordre (environ 30 % des
  galaxies mesurées), que la même preuve lève.

Politique de version de NBL-D55 (correction sur place des refus du moteur), validée par le propriétaire du
projet le 13 décembre 2026 : aucun profil n’est créé ni renommé. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026. Limites : voir NBL-D89 (activité sans effet sur le budget) ; la
garde du dépôt du Robotron ne change pas (ses profils portent déjà ces règles).

## NBL-D333 — Lot S2, bloc 1 : tout monde possédé se nomme, mines comprises (décision du propriétaire, 23 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- **Remplace** NBL-D323.
- **Sources** : R02 § III.1.1 (« Seul le propriétaire d'un monde peut le nommer » ; « Chaque ordre de ce type annule et
  remplace le précédent »), sans exclusion des mines ; § VIII.1 p. 47 (poids 16) ; I26, PC32 pour le seul nom.
- **Décision** (`complet/1` seulement) : le propriétaire d'un monde le nomme quel que soit son état : mine, avance de
  MEVA en attente, monde pillé, robotisé ou à convertis. Une mine s'ouvre sur un monde nommé. Le code
  `nom_et_avance_miniere_hors_tranche` est retiré.
- **Le nom suit le monde** dans tous ses changements : pillage et fin d'historique, prise, neutralisation, ouverture d'une
  mine, bombe. Seul un nouveau nom donné par le propriétaire le change. Un monde bombé garde la règle existante : le
  rapport publie `M#` sans son nom, que le monde garde dans l'instantané.
- **Moteur** : classes `NamedMiningWorld` et `PlunderedNamedMiningWorld`. `retyped_world` change une seule qualité (mine
  possédée, nom, pillage) et garde les autres ; il remplace les conversions écrites à la main. `_apply_world_names` reçoit
  le paramètre facultatif `mines`.
- **Rapport** : nom et données de la mine publiés ensemble (`NamedWorldIntel`, `PlunderedNamedWorldIntel`), avec la
  visibilité existante. Le brouillon propose le nom d'une mine.
- **Reprise** (`checkpoint`) : `_apply_world_names` est rejouée sur le cadre qui précède « 16 »
  (issues, évènements, noms) ; dans chaque cadre, le nom et la classe de chaque monde doivent suivre. Le tour n'est pas
  recalculé.
- **Générateur** : noms tirés par défaut, mines favorisées ; `--sans-noms` rend les tirages antérieurs. Oracle
  `oracle_noms`, contrefaçons `nom:*`.
- **Limite** : le format texte d'un monde minier nommé relève de PC32 (lot S3).
- **Tests** : `tests/regles/test_noms_des_mondes.py`.

## NBL-D346 — Les VC du neutre bloquent un monde industriel (acceptée le 24 décembre 2026)

- **Sources** : R02 § IV.7 p. 22 (blocage par les VC ennemis) ; § VII.2 p. 41 (le neutre est en guerre avec tous).
- **Défaut** : une flotte neutre armée sur un monde industriel possédé arrêtait la partie, même sans aucun ordre.
- **Décision** : ses VC comptent comme ceux d'un ennemi, quelle que soit la posture publiée ; les VI, VP et VC propres couvrent.
  Tous les profils : seule une levée disparaît.
- **Tests** : `tests/regles/test_industry_blockade.py`, `tests/regles/test_neutre_mines_robots.py`.

## NBL-D348 — Une mine suit les règles des autres mondes (acceptée le 24 décembre 2026)

- **Sources** : R02 § III.1.6 p. 8 ; § V.3 pp. 23-24 ; § VI.5.1 pp. 31-32 ; § VII.1.1 p. 36. Aucune n'excepte les mondes miniers.
- **Décision** (`complet/1`) : tirs, attaque et émigration de robots, chargement et déchargement de populations y sont admis. Le
  compteur suit le propriétaire : supprimé si le monde devient neutre, reparti à 1 s'il est pris (NBL-D09).
- **Mine robotisée** : la réserve de NBL-D76 (industries plus dix robots) disparaît ; NBL-D13 partage les robots comme des
  habitants. Les refus de NBL-D299, D307 et D317 et la lecture du registre minier par le dépôt (NBL-D318) sont retirés. Le
  rapport publie au propriétaire l'activité de sa mine robotisée, comme pour une mine humaine, et le dépôt la lit.
- **Remplace** pour ce profil les parties « mine hors tranche » de NBL-D83, D93, D113, D127, D151 et D236.
- **Tests** : `tests/regles/test_neutre_mines_robots.py`, `tests/regles/test_fraudes_et_cas_rares.py`.

## NBL-D349 — Une mine peut être surpeuplée (acceptée le 24 décembre 2026)

- **Source** : R02 § IV.6 p. 21 (dix habitants au-dessus du plafond, chacun meurt une fois sur deux au tour suivant).
- **Décision** (`complet/1`) : la même tolérance de dix vaut pour une mine. C'était le premier cas d'ordre sans effet.
- **Tests** : `tests/regles/test_neutre_mines_robots.py`, `tests/regles/test_fraudes_et_cas_rares.py`.

## NBL-D351 — Un monde vidé par son propriétaire devient neutre (acceptée le 24 décembre 2026)

> **Amendée dans `complet/1` par NBL-D392.**

- **Source** : R02 § VII.4 p. 44 (un monde sans population est neutre).
- **Décision** (`complet/1`) : émigrer toute sa population, ou transformer tous ses robots, est permis. Le monde devient neutre
  aussitôt ; les ordres suivants de l'ancien propriétaire sur lui restent sans effet, avec un motif de possession. Des
  vaisseaux versés aux VI ou VP d'un monde neutre le restent aussi (`possession_requise`). L'aperçu prévient que le monde
  deviendra neutre.
- **Remplace** pour ce profil NBL-D80 et NBL-D91.
- **Tests** : `tests/regles/test_neutre_mines_robots.py`.

## NBL-D363 — Statistiques du rapport (acceptée le 24 décembre 2026)

- **Source** : R02 § IV.4 pp. 18-20.
- **Décision** (`complet/1`) : chaque rapport publie les statistiques exactes de son joueur en fin de tour. Vaisseaux : VC, VT, VI
  et VP. Populations : humains seulement, les robots ont leur ligne. Convertis : ceux de ses mondes, ou tous ceux de sa Foi pour
  un Missionnaire. Cargaison : MP et populations à bord. Industries actives : celles que ses MP et ses populations font tourner.
- **Tests** : `tests/regles/test_tactique_et_espionnage.py`.

## NBL-D364 — Espionnage (acceptée le 24 décembre 2026)

- **Sources** : R02 § IV.4 pp. 18-20 ; annexe p. 49 (`M_m C x E y`).
- **Décision** (`complet/1`) : l'ordre se paie au poids 3 sur un monde possédé. Les espions d'une même catégorie s'additionnent,
  quel que soit le monde. La marge passe de 50 à 30, 20, 10, 5, 2 puis 0 %. Chaque valeur d'un autre joueur est tirée
  uniformément dans cette marge par le plan de tirages versionné ; celle de l'auteur est exacte. Le classement et la moyenne se
  calculent sur ces estimations. Seuls les joueurs rencontrés sont nommés ; le premier et le dernier restent anonymes s'ils sont
  inconnus. Le relevé décrit la fin du tour et ne vaut que pour ce tour.
- **Tests** : `tests/regles/test_tactique_et_espionnage.py`.

## NBL-D369 — Ordres d'un monde vidé à l'ouverture du tour (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.4 p. 44 (« Un monde sans population est toujours neutre ») ; § VIII.1 p. 46.
- **Décision** (`complet/1`) : si la surpopulation vide un monde avant le poids 1, ses ordres (`Z M_m`, sondages, constructions,
  recherche, espions, émigrations, tirs) sont sans effet avec le motif `possession_requise`, au lieu d'un cas non prévu.
- **Tests** : `tests/regles/test_trous_noirs_et_cargaisons.py`.

## NBL-D384 — Construire sur la flotte d'un autre joueur (acceptée le 24 décembre 2026)

- **Sources** : R02 § IV.1 p. 13, sans restriction ; 616 ordres exécutés par l'original, aucun refus.
- **Décision** : un monde construit des VC ou des VT sur toute flotte en orbite, celle d'un autre joueur ou du neutre comprise. De même les
  VC issus de robots. Les vaisseaux appartiennent au propriétaire de la flotte. Le formulaire propose d'abord ses propres flottes.

## NBL-D385 — Un monde neutre ne croît pas (acceptée le 24 décembre 2026)

- **Source** : environ 5 650 cas contre 15 ; R02 n'en dit rien.
- **Décision** : la population d'un monde neutre reste stable, même mis en valeur.

## NBL-D386 — Compteur d'une mine prise, et monde offert (acceptée le 24 décembre 2026)

- **Décision** : le compteur de possession d'une mine prise repart de 0. Un monde offert extrait ses MP au tour du cadeau ; son compteur
  repart de 0 comme avant.
- **Amende** NBL-D09 et NBL-D50 (compteur à 1).

## NBL-D387 — Extraction avant les naissances, industries actives (acceptée le 24 décembre 2026)

- **Décision** : les habitants nés pendant le tour n'extraient pas (24 cas contre 2). En fin de tour, les industries actives d'une mine
  valent le plus petit nombre entre industries, population et MP, comme sur un autre monde (environ 97 % des cas). Le blocage s'en retire toujours.
- **Amende** NBL-D08, NBL-D13 et NBL-D89.

## NBL-D446 — Un déchargement s'arrête dix au-dessus du plafond (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : déchargements.
- **Décision** (`complet/1`) : ce qui ne tient pas reste à bord.
- **Tests** : `tests/regles/test_regles_code_source.py` (`CargoTests`).

## NBL-D447 — Un chargement peut vider le monde (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : chargements.
- **Décision** (`complet/1`) : il n'est plus obligatoire de laisser un habitant ou un robot. Le monde vide devient neutre.
- **Remplace** : l'habitant gardé par NBL-D109.
- **Tests** : `tests/regles/test_regles_code_source.py` (`CargoTests`).

## NBL-D461 — L'émigration n'a pas de limite d'arrivée (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : émigration, ouverture.
- **Décision** (`complet/1`) : toute la population envoyée arrive, même loin au-dessus du plafond. Au tour suivant, chaque habitant en trop meurt une fois sur deux, et les convertis perdent leur part, arrondie vers le bas.
- **Remplace** : la marge de dix habitants de l'émigration.
- **Tests** : `tests/regles/test_regles_code_source.py` (`ProductionTests`).

## NBL-D507 — Industries sur un monde pris au poids 5 (acceptée le 28 décembre 2026)

- **Origine** : un expert du jeu : des VI d'un monde neutre se changent en industries dès que des émigrants l'ont pris. Vérifié avec le programme d'origine 4.22. Le propriétaire a accepté de le suivre.
- **Règle** : `VI M_m C x I` et `M_m C x I` se jugent aux poids 6 et 7, selon le propriétaire de ce moment. Un monde neutre pris au poids 5, ou repris après une surpopulation, sert aussitôt : ses VI pour l'un, ses industries actives pour l'autre. L'ordre est ramené à ce que le monde peut payer.
- **Envoi** : l'ordre est proposé sur tout monde neutre d'après son dernier rapport, et accepté, avec un avertissement, si le lot du joueur peut prendre le monde. Le tir des VI et des VP d'un tel monde aussi. Si la prise échoue, l'ordre est sans effet (`possession_requise`).
- **Remplace** : les refus `capture_et_industrie_hors_tranche` du moteur et `industrie_monde_non_possede` de la garde du dépôt.
- **Tests** : `tests/regles/test_monde_neutre_pris.py`.

## NBL-D508 — Industries actives des mondes neutres (acceptée le 28 décembre 2026)

- **Origine** : même expert, même vérification.
- **Règle** : la mise au point compte les industries actives d'un monde neutre comme celles d'un monde possédé. Les VC en guerre d'un joueur les bloquent ; les VI, les VP et les VC neutres les défendent. Qui prend le monde au poids 5 du tour suivant dispose de ces industries actives.
- **Rapport** : tout monde vu ce tour montre ses industries actives et leur total (« 4 / 8 »), quel que soit son propriétaire, comme le compte rendu d'origine.
- **Parties commencées** : un ancien rapport n'a pas ce nombre ; il se relit à l'identique et montre le total seul.
- **Tests** : `tests/regles/test_monde_neutre_pris.py`.
