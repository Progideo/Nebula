# Robotron

Robots, attaques et bombe. [Toutes les décisions](README.md).

## NBL-D67 — Ce que le Robotron gagne par vaisseau détruit (acceptée le 13 décembre 2026)

Dans `robotron-destructions/1`, le Robotron reçoit 2 points par vaisseau qu’il
détruit lui-même au poids 14 : VC et VT d’une flotte visée par son tir isolé,
direct ou conditionnel déclenché. Les MP perdues avec une cargaison ne sont pas
des vaisseaux et ne rapportent rien. Un tir conditionnel non déclenché ne détruit
rien. Les vaisseaux que le Robotron perd, et ceux que d’autres joueurs détruisent
entre eux, ne lui rapportent rien. Un autre Robotron visé n’est pas une
exception. Les points sont comptés au tour de la destruction, pas à chaque tour.
La somme est publiée dans son seul rapport privé sous le motif
`vaisseaux_detruits` (« Vaisseaux détruits »), à chaque tour, même à zéro, comme
les mondes possédés du Missionnaire (NBL-D45) : aucun profil antérieur n’admet le
Robotron, il n’y a donc pas d’égalité de score à préserver comme pour NBL-D59.
La base n’a ni tir concentré ni tir sur protections : la part d’un Robotron dans
une perte commune et les VI ou VP détruits seront tranchés avec le lot qui
admettra ces tirs (R2).

Léo (R, Robotron, ATT 1, 40 points) a FR, 6 VC, en orbite de R0 avec FE, 5 VC de
Maxtor (E). « FR * FE » : 6 × 50 / 100 = 3 VC détruits, motif +6, score 46. Si
c’est « FE * FR » qui part, FR perd 3 VC et Léo reste à 40 : la lecture « tout
vaisseau détruit dans la galaxie » ou « y compris ses propres pertes » lui
donnerait 6 points. Sur FE de 1 VC et 4 VT chargés de 2 MP, le même tir détruit
1 VC, 3 VT et 1 MP : +8, et non +10 en comptant la cargaison.

R02 § VI.5, p. 31 : « Son objectif est de tuer le plus de populations
possible » ; « Points : […] 2 points par vaisseau détruit. » La phrase ne dit
pas « par lui », mais la classe vise ses propres destructions et le passage
parallèle du Missionnaire (§ VI.4 p. 29) parle de ce qu’« il détruit en
combat » ; compter les pertes de toute la galaxie ferait marquer le Robotron sans
agir, contre l’objectif énoncé. § VII.1.2, pp. 36–38, distingue les vaisseaux
détruits de la cargaison. Lecture alternative écartée : tout vaisseau détruit
au tour, quel qu’en soit l’auteur. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r1--profil-robotron-destructions1).

## NBL-D68 — Part du Robotron dans une perte commune (acceptée le 13 décembre 2026)

Dans `robotron-combat/1`, quand plusieurs flottes tirent sur la même flotte, la
perte commune de D11 (VC et VT) est répartie entre les flottes tireuses comme
pour le Missionnaire (NBL-D60, `split_grouped_loss`) : au prorata de la
puissance exacte VC × CAtt + VT × 30, parties entières puis plus forts restes,
égalités dans l’ordre des identifiants de flotte. Chaque Robotron gagne 2
points par vaisseau de ses parts (NBL-D67), qu’il ait tiré directement ou par un
tir conditionnel déclenché, quels que soient les autres tireurs (Empereur,
Antiquaire, autre Robotron). La répartition ne change ni la perte ni le score
des autres classes ; elle est sans tirage et ne dépend pas de l’ordre de saisie.
Une trace interne `destruction_du_robotron` par part non nulle, publiée à
personne, comme pour le tir isolé.

Léo (M, Robotron, 6 VC d’ATT 1, puissance 300) et Maxtor (E, Empereur, 6 VC,
300) tirent sur FP (20 VC de P) : 6 touches, 6 VC détruits, parts 3 et 3 : Léo
gagne 6 points. Lecture « toute la perte à chaque tireur » : 12 points pour la
même destruction, et 24 si Maxtor était aussi Robotron, alors que 6 vaisseaux
seulement ont disparu. Lecture de R1 (« aucune part ») : 0 point. Deux
Robotrons de 6 et 4 VC : 5 pertes, parts 3 et 2, soit 6 et 4 points.

R02 § VI.5, p. 31 : « 2 points par vaisseau détruit » ; NBL-D67 lit « détruit
par lui ». R02 ne prévoit pas de tir concentré (D11 est une convention du
projet) ; la même convention vaut déjà pour le prix des tirs du Missionnaire
(D60), et le total distribué égale ce qui est détruit. Lectures alternatives
écartées : toute la perte à chaque tireur (points sans destruction
correspondante), aucune part (un tir concentré ne rapporterait rien), partage
égal par tireur (indépendant de la force engagée). Recommandation retenue selon
la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r2--profil-robotron-combat1).

## NBL-D69 — VI et VP détruits par le Robotron (acceptée le 13 décembre 2026)

Dans `robotron-combat/1`, les VI et VP qu’une flotte du Robotron détruit par un
tir sur protections (« F_f * M », poids 14) sont des vaisseaux détruits : 2
points chacun, dans le motif `vaisseaux_detruits`, comme les VC et VT. Les tirs
sur protections de la base ne sont jamais concentrés
(`tirs_concentres_protections_hors_tranche`) : tout ce que le tir détruit
revient à son auteur. Les industries et les populations ne sont pas des
vaisseaux et ne sont pas détruites par ce tir (§ VII.1.1, « ne tirer QUE sur
les vaisseaux de protection ») ; leurs 2 points relèvent de R9.

Une flotte de 6 VC d’ATT 1 du Robotron tire sur P0 (1 VI, 1 VP, DEF 1) : 3
touches, les deux protections détruites, 4 points. Lecture « VC et VT
seulement » : 0 point, alors que les mêmes 2 vaisseaux tirés par une flotte
rapporteraient 4 points.

R02 § VII.1.1 p. 36 : une flotte peut tirer sur « les vaisseaux de protection
d’un monde » ; § III.1.5 et l’annexe nomment les VI et VP « vaisseaux de
protection d’industrie » et « de population » ; § III.5.1 leur donne les
caractéristiques d’un VC. La même lecture vaut pour la pénalité du
Missionnaire (NBL-D59). Lecture alternative écartée : seuls VC et VT, vaisseaux
de flotte. Recommandation retenue selon la consigne du propriétaire du projet
du 12 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r2--profil-robotron-combat1).

## NBL-D72 — Les robots ne croissent pas (acceptée le 13 décembre 2026)

Dans `robotron-robots/1`, la population d’un monde robotisé, entièrement faite
de robots, ne croît pas à la mise au point. Des robots n’apparaissent que par
construction (`M_m C x R`, lot R4), attaque (`F_f T x R`, lot R5) ou émigration
(`M_m E x R M_n`, lot R6). Un monde robotisé sous son plafond n’a donc ni
tirage de croissance ni événement `croissance`.

M_15 `[P=25R(167)]` de Léo compte 25 robots au tour suivant. Avec la lecture
alternative (10 % comme les humains, § III.1.5 p. 7), il en aurait 27, et 28
avec une chance sur deux ; dans le profil, M0 garde 10 robots quand E0, 10
humains, passe à 11.

R02 § III.1.5 p. 7 décrit la croissance de « la population d’un monde » avec des
exemples humains ; p. 8, la règle de croissance d’un monde mixte ou entièrement
converti ne parle que des non-convertis et des convertis. Aucune croissance de
robots n’est donnée, ni par l’exemple de compte rendu ni par la légende (p. 52,
qui a `{-7R}` pour des robots morts, rien pour des robots nés). § VI.5.1 p. 32
fait payer les robots (1 UP, ou 2 robots par VC) et propose l’attaque de robots
« pour augmenter le nombre de robots qu’il possède sur un monde s’il estime que
le nombre de robots est insuffisant », ce qui suppose que le nombre de robots ne
s’accroît pas de lui-même. La lecture alternative reste plausible, puisque les
robots sont l’un des trois types de population et que le texte ne les exclut
pas expressément de la croissance. Lecture alternative écartée : croissance de 10 % comme une
population humaine. Recommandation retenue selon la consigne du propriétaire du
projet du 12 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r3--profil-robotron-robots1).

## NBL-D73 — Les robots font fonctionner industries et mines (acceptée le 13 décembre 2026)

Dans `robotron-robots/1`, les robots d’un monde sont sa main-d’œuvre : chaque
robot occupe une industrie (budget de production `min(industries, robots, MP)`,
industries actives) ou extrait une MP, exactement comme une population humaine,
quel que soit le propriétaire du monde (NBL-D74). Le blocage IV.7 et la
main-d’œuvre minière de la base comptent les robots de même.

M0 de Léo (Robotron) : 10 robots, 5 industries, 20 MP. « M0 C 5 VC F_M » est
accepté et produit 5 VC ; M0 garde 5 industries actives. En mine de capacité 2,
M0 extrait 2 MP par tour. Lecture alternative : les robots ne travaillent pas ;
M0 n’aurait aucun budget (« I=0/5 »), aucune extraction, et l’ordre serait
refusé (`budget_connu_insuffisant`).

R02 § III.1.5 p. 8 : la ligne de compte rendu d’un monde robotisé est
`M_15 … [I=2]=3 [P=25R(167)]=1 MP=7(+1)` ; selon la légende (p. 52), `I=2`
sans barre signifie que toutes les industries peuvent produire (`I=1/5` sinon).
§ VI.5.1 p. 32 : « Un robotron peut également construire directement des robots
à partir de ses industries » (`M_m C x R`) ; robots et humains ne coexistant pas
(§ III.1.5 p. 8), un monde déjà robotisé ne pourrait jamais en construire si les
robots ne faisaient pas produire ses industries. § III.1.5 p. 7 ne lie la
production qu’au nombre de « populations ». Lecture alternative écartée : robots
sans emploi. Recommandation retenue selon la consigne du propriétaire du projet
du 12 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r3--profil-robotron-robots1).

## NBL-D74 — Vingt points par monde robotisé du Robotron, et autres propriétaires (acceptée le 13 décembre 2026)

Dans `robotron-robots/1`, le Robotron reçoit 20 points par monde robotisé qu’il
possède dans l’état final du tour (après la capture et la mise au point), sous
le motif `mondes_robotises` (« Mondes robotisés »), publié à chaque tour dans son
seul rapport privé, même à zéro, comme les mondes possédés du Missionnaire
(NBL-D45) et ses vaisseaux détruits (NBL-D67). Un monde robotisé peut appartenir
à un autre joueur : il est admis, ses robots travaillent (NBL-D73), il ne
rapporte rien à son propriétaire ni au Robotron qui l’aurait robotisé, et ses
robots ne comptent pas dans les populations de l’Empereur.

Léo (M, Robotron) possède M0 et J0 robotisés : +40 par tour. Maxtor (P,
Empereur) possède P0, 10 robots : aucun motif de robots et `populations` à 0 au
lieu de 1 (10 // 10). Lecture alternative : les 20 points au Robotron qui a
« créé » les robots, quel que soit le propriétaire ; Léo, qui aurait robotisé P0,
gagnerait 60 points.

R02 § VI.5 p. 31 : « 20 points par tour par monde robotisé possédé ». § VIII.1
p. 46 : « Les robots appartiennent au propriétaire du monde d’où il vient, pas
forcément au robotron qui les a créés » ; un monde robotisé d’un autre
propriétaire est donc prévu, et seuls les points de classe du Robotron citent ces
mondes. § IV.4 p. 18 : le total des populations ne compte pas les robots. Le moteur
ne garde aucun « créateur » de robots. Lectures alternatives écartées : points au
créateur ; refus d’un propriétaire non Robotron dans l’instantané (exclut une
situation que R02 prévoit) ; robots comptés dans les populations de l’Empereur
(contraire à § IV.4). Recommandation retenue selon la consigne du propriétaire du
projet du 12 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r3--profil-robotron-robots1).

## NBL-D75 — Qui voit les robots d’un monde (acceptée le 13 décembre 2026)

Dans `robotron-robots/1`, les robots suivent la règle de visibilité des
populations : tout joueur dont le rapport publie la population d’un monde
(propriétaire, flotte en orbite ou autre observation de la base) voit que cette
population est faite de robots (`P=25R`), et personne d’autre. Les détails
publiés portent `robots`, égal à la population (variantes `RobotWorldDetails`,
`RobotMiningWorldDetails`, `RobotIndustryWorldDetails`, `RobotIndustryMineDetails`).
Un monde seulement signalé ne montre ni population ni robots. La statistique
« Robots » (§ IV.4) n’est publiée dans aucun profil : aucun rapport n’a de
section de statistiques.

Pierre (E) a une flotte en orbite de M0 (10 robots de Léo) : son rapport montre
`P=10R`, comme celui de Léo ; Paul (J), qui n’a M0 que pour voisin, ne voit
rien. Lecture alternative : robots visibles du seul propriétaire ; Pierre verrait
une population de 10 sans savoir qu’il s’agit de robots, et son aperçu
accepterait une émigration que la résolution refuse.

R02 § III.1.5 p. 8 et légende p. 52 : les robots sont une notation de la
population sur la ligne du monde (`[P=25R(167)]`, `P=50R(26)`), comme les
convertis (`/12C:"Miria"`), publiés avec elle (NBL-D49 pour les convertis).
Lecture alternative écartée : robots réservés au propriétaire. Recommandation
retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r3--profil-robotron-robots1).

## NBL-D76 — Surpopulation, capture et émigration d’un monde robotisé, et garde du dépôt (acceptée le 13 décembre 2026)

Dans `robotron-robots/1` :

- **Surpopulation** : les robots peuvent dépasser le plafond sans limite (pas de
  plafond plus 10) et n’en meurent jamais : ni tirage, ni perte d’ouverture. Les
  humains restent soumis à § IV.6.
- **Capture** : un monde robotisé n’est ni pris ni neutralisé par la capture
  ordinaire, quelles que soient les flottes en guerre, comme un monde
  entièrement converti (NBL-D48) ; ses enveloppes vides suivent D15. Un monde
  robotisé neutre (lots R5 et R6) est refusé dans l’instantané
  (`monde_robotise_neutre_hors_tranche`).
- **Émigration** : « E x N » depuis un monde robotisé
  (`emigration_de_robots_hors_tranche`) et toute émigration vers un monde
  robotisé (`emigration_vers_monde_robotise_hors_tranche`) sont hors tranche :
  refusées au dépôt d’après les robots observés (frais ou anciens : aucun ordre
  du profil ne retire de robots) et levées à la résolution sinon. Aucun autre
  ordre existant ne touche aux robots : constructions, recherche, plafond,
  industries, transferts, tirs sur protections et MP restent admis.
- **Mine industrielle robotisée** : les robots ne croissent pas (NBL-D72) quand
  la capacité minière monte d’un par tour jusqu’à 10 (§ III.1.6 p. 8) ; faute de
  D13 (main-d’œuvre des industries et de l’extraction), la base finirait par
  lever un tour sans ordre (`industrie_et_main_d_oeuvre_miniere_hors_tranche`).
  Une mine robotisée qui porte des industries garde donc au moins industries
  plus 10 robots : invariant de l’instantané et du résultat
  (`mine_robotisee_main_d_oeuvre_hors_tranche`), que la garde fait respecter aux
  constructions d’industries (`main_d_oeuvre_miniere_hors_tranche`). Une mine
  robotisée sans industrie n’a pas de minimum.
- **Pillage** : aucun profil de la chaîne n’admet le pillage. Un lot qui l’y
  chaînera épargnera les robots (§ VI.2.1 p. 27).
- **Garde du dépôt** (NBL-D70 étendue) : l’ouverture ne fait rien perdre à un
  monde robotisé (population publiée gardée, même au-delà du plafond) pour le
  budget, le blocage, les protections et les trajets ; le contrôle incrémental de
  capture y garde le propriétaire et applique D15 aux enveloppes, toute enveloppe
  qui change de camp ou devient neutre étant signalée (un tel changement sous
  blocage lève `blocage_industriel_variable_hors_tranche`).

Pierre (E) a FE, 4 VC en guerre, en orbite de M0 sans protection : dans la
base, M0 (10 humains) passe à Pierre ; ici M0 reste à Léo. M0 `P=30R(20)` garde
30 robots, quand 30 humains pourraient en perdre jusqu’à 10. Sur M0 industriel
protégé d’un VI, où Léo a une enveloppe vide, la mise en guerre de FE rendrait
l’enveloppe neutre (deux camps) et ferait lever la résolution : le dépôt la
refuse (`capture_en_orbite_hors_tranche`). Une mine robotisée de capacité 2 avec 8
industries et 18 robots peut fonctionner ; « C x I » d’une industrie y est
refusé au dépôt (il faudrait 19 robots), alors que 18 humains, qui croissent,
l’admettent.

R02 § III.1.5 p. 7 (« exception faite des robots ») et légende p. 52
(`P=50R(26)`, « ce qui dépasse le seuil maximum, mais c’est possible pour des
robots ») ; § VII.4 p. 45 : « Un monde robotisé ne peut être capturé sans
détruire les robots qui le peuplent en tirant sur les populations ou bien en
réussissant une attaque de robots » ; § VII.4 p. 44 : un monde sans population
est neutre, « sans ajout de populations ou de robots » ; § IV.2 p. 14 et § VI.5.1 :
robots et populations mis en présence s’entre-tuent (lots R5 et R6). Lectures
alternatives écartées : robots soumis à la surpopulation ; capture ordinaire
d’un monde robotisé par des flottes en guerre ; conflit humains contre robots
résolu dès ce lot ; robots comptés seulement pour l’extraction courante (les
mines robotisées industrielles finiraient par lever sans ordre). Recommandation retenue selon la consigne du propriétaire du
projet du 12 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r3--profil-robotron-robots1).

## NBL-D77 — Qui construit et transforme des robots, et où (acceptée le 13 décembre 2026)

> **Amendée dans `complet/1` par NBL-D389.**

Dans `robotron-construction/1`, « M_m C x R » et « M_m T x R I | F_f | VI | VP » ne sont admis que
du Robotron, sur un monde robotisé qu'il possède. Sur un monde peuplé d'humains, même le sien,
l'ordre est refusé (`robots_monde_humain`) ; d'un autre joueur propriétaire d'un monde robotisé
(NBL-D74), il est refusé (`robots_reserves_au_robotron`), transformations comprises ; sur un monde
qu'il ne possède pas, `robots_monde_non_possede`. Ces refus sont des règles du jeu : l'aperçu les
annonce au dépôt et la résolution les lève (`InvalidTurn`) si un lot les contient. Les VC
transformés vont à une flotte de l'auteur en orbite du monde (`construction_source_ou_flotte_invalide`
sinon, comme « M_m C x VC F_f »). Aucun point n'est gagné ni perdu par ces ordres : les 20 points par
monde robotisé (NBL-D74) ne changent pas.

J (Robotron) possède J0, 10 humains et 5 industries : « J0 C 2 R » est refusé au dépôt. Lecture
alternative : les 2 robots construits, « comptés comme étant émigrés » au poids 5 (§ VIII.1),
combattraient les humains (1 robot tue 4 populations, § VI.5.1) : 8 humains morts, 2 robots morts,
J0 garde 2 humains ; avec « J0 C 3 R », les 10 humains et 2 robots mourraient (10 = 4 × 2,5), le
monde resterait avec 1 robot et deviendrait robotisé. P (Empereur) possède P0 robotisé : « P0 T 2 R
VI » est refusé ; lecture alternative (seuls les VC sont réservés au Robotron) : P0 gagnerait 1 VI.

R02 § III.1.5 pp. 7–8 : « seul un joueur robotron peut construire des robots sur un monde. Cela
implique nécessairement qu'il ait détruit toutes les populations humaines vivantes sur ce monde. En
effet des robots et des populations humaines ne peuvent coexister sur un même monde » ; § VI.5.1 p. 32 :
« Un robotron peut également construire directement des robots à partir de ses industries », « Enfin
le robotron est le seul à pouvoir à l'inverse construire des VC à partir de ses robots. Il peut
également construire des industries » ; la propriété spéciale du Robotron est « la robotisation »
(§ VI.5 p. 31). La phrase de § VIII.1 sur les robots construits « comptés comme étant émigrés » règle
leur place dans l'étape du poids 5 (lots R6 et R8, où d'autres robots ou populations peuvent arriver
au même tour), pas une robotisation par construction que § III.1.5 exclut ; le conflit entre robots et
humains, avec ses points (2 par population détruite), appartient à l'attaque de robots (lot R5). Le
texte de § VI.5.1 décrit les capacités du Robotron ; un autre propriétaire n'a ni la propriété spéciale
ni d'ordre de robots. Lectures alternatives écartées : conflit dès la construction sur un monde
humain ; transformations en industries, VI et VP ouvertes à tout propriétaire d'un monde robotisé.
Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r4--profil-robotron-construction1).

## NBL-D78 — Quantités de robots transformés (acceptée le 13 décembre 2026)

Dans `robotron-construction/1`, x désigne le nombre de robots transformés : il doit être pair pour
« T x R F_f », « T x R VI » et « T x R VP » (x/2 vaisseaux), multiple de 12 pour « T x R I » (x/12
industries). Sinon, l'ordre est refusé au dépôt et à la résolution (`robots_quantite_non_multiple`),
sans arrondi ni robot perdu. « C x R » accepte tout x positif (1 UP par robot).

M0 a 40 robots : « M0 T 13 R I » est refusé, et Léo peut redéposer « T 12 R I » (1 industrie, 28
robots restent). Lectures alternatives : arrondi inférieur avec perte du reste (1 industrie, 27
robots) ; arrondi inférieur sans perte (1 industrie, 28 robots, comme le refus suivi d'un ordre
corrigé, mais sans que le joueur le sache) ; « T 3 R VI » donnerait 1 VI pour 3 ou 2 robots.

R02 § VI.5.1 p. 32 : « les Robots du Monde m se Transforment en x/12 Industries », « en x/2 VC sur la
flotte f », « en x/2 VI », « en x/2 VP » ; aucun arrondi n'est donné. § IV.5 p. 20 : « Il n'est pas
possible de construire ½ industrie lors d'un tour et de la finir plus tard. » Le refus ne fait rien
perdre au joueur et l'avertit au dépôt ; un arrondi changerait silencieusement le nombre de robots
consommés. Lectures alternatives écartées : arrondi avec ou sans perte du reste. Recommandation
retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r4--profil-robotron-construction1).

## NBL-D79 — Budget, main-d'œuvre et poids des ordres de robots (acceptée le 13 décembre 2026)

Dans `robotron-construction/1` :

- **Construction** : 1 UP par robot (une MP et un robot au travail par UP, comme toute
  construction), pris sur le budget commun du poids 3, fixé à l'ouverture : min(industries, robots,
  MP). Les robots construits rejoignent le monde au poids 5 (« comptés comme étant émigrés »), sans
  plafond (NBL-D76), et ne travaillent qu'à partir du tour suivant : à la mise au point d'une mine,
  ils comptent comme des migrants, ni ouvriers ni extracteurs.
- **Transformations du poids 3** (VC, VI, VP) : elles puisent dans les robots de l'ouverture, ne
  coûtent ni UP ni MP, et ne réduisent pas le budget du tour, fixé à l'ouverture ; les robots
  construits au même poids ne peuvent pas être transformés au poids 3.
- **Transformation en industries** (poids 6, avec les constructions d'industries) : elle puise dans
  les robots présents après le poids 5, robots construits compris.

M0 a 10 robots, 10 industries et 30 MP, et FM y stationne : « M0 C 10 VC FM » et « M0 T 8 R VI » sont
acceptés : 10 VC, 4 VI, 2 robots restent ; au tour suivant, le budget vaut 2. Lecture alternative
(budget après transformations) : min(10, 2, 30) = 2, et la construction de 10 VC est refusée. Mine
robotisée de capacité 2, 8 industries, 18 robots : « C 1 I », « C 1 R », « C 2 VI » emploient 8
ouvriers ; avec 2 extracteurs, il ne reste que 8 robots pour 9 industries, la base lève
(`industrie_et_main_d_oeuvre_miniere_hors_tranche`) et la garde refuse au dépôt ; si le robot
construit travaillait dès ce tour, le lot passerait. Avec « C 3 R » et « T 12 R I » sur un monde de
10 robots, 1 industrie de plus et 1 robot restent (10 + 3 − 12) ; lecture alternative (poids 6 sur les seuls robots de
l'ouverture) : refusé.

R02 § VI.5.1 p. 32 : « le coût d'un robot est de 1 UP » ; § VIII.1 pp. 46–47 : « 3. Constructions de
VC, VT, VI, VP, Robots, Espions et Technologies / Transformation de robots en VC, VI et VP » ; « Les
robots qui ont été construits en 3. sont également comptés comme étant émigrés » (poids 5) ; « 6.
Constructions d'industries » ; « Pour un poids donné l'ordre n'a plus d'importance » : les ordres du
poids 3 ne dépendent pas les uns des autres, d'où un budget et des robots disponibles fixés avant ce
poids. Les émigrants qui arrivent sur une mine ne travaillent pas au tour de leur arrivée dans la base
(migrants de `mines-conventions/1`) ; les robots construits, « comptés comme émigrés », suivent la même
règle. Lectures alternatives écartées : budget réduit par les transformations du même poids ; robots
construits transformables au poids 3 ou au travail dès leur tour ; transformation en industries au
poids 3. Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r4--profil-robotron-construction1).

## NBL-D80 — Un monde robotisé n'est jamais vidé, et limites de R3 revues (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D351.**

Dans `robotron-construction/1`, les transformations doivent laisser au moins un robot sur le monde
après le poids 3 et après le poids 6 : sinon, l'ordre est refusé au dépôt et levé à la résolution
(`monde_vide_apres_transformation_hors_tranche`) ; au-delà des robots disponibles,
`robots_insuffisants`. Aucun ordre du profil ne robotise un monde humain (NBL-D77) ni ne vide un
monde robotisé : l'ensemble des mondes robotisés reste celui de l'instantané, et seuls leurs robots
changent.

Conséquences pour deux limites de R3 (NBL-D76) :

- le refus au dépôt d'une émigration vers un monde vu robotisé lors d'un tour précédent reste exact :
  un monde robotisé le reste ; il sera à revoir avec R5 ou R6, qui feront varier l'ensemble ;
- la réserve des mines robotisées industrielles (industries plus 10 robots) n'est pas relâchée : les
  tours suivants sans ordre ne construisent rien, et la capacité minière peut monter jusqu'à 10. La
  construction de robots permet en revanche de la tenir : sur une mine de capacité 2, 8 industries,
  18 robots, « C 1 I » seul est refusé (19 robots requis), « C 1 I » avec « C 1 R » est accepté
  (19 robots, 9 industries). Transformer des robots d'une telle mine sous la réserve est refusé
  (`main_d_oeuvre_miniere_hors_tranche` au dépôt, `mine_robotisee_main_d_oeuvre_hors_tranche` à
  la résolution).

M0 a 10 robots : « M0 T 10 R VI » est refusé, même avec « M0 C 2 R » (le monde serait vide entre le
poids 3 et le poids 5). Lecture alternative : M0 donne 5 VI et devient un monde sans population,
donc neutre (§ VII.4 p. 44), avec ses industries et ses 5 VI ; Léo perdrait le monde et ses 20 points
par tour.

R02 § VII.4 p. 44 : « Un monde sans population est toujours neutre et ne peut être capturé sans
ajout de populations ou de robots » ; la base ne représente pas un monde possédé sans population
(`monde_vide_apres_emigration`, `emigration_videant_le_monde_hors_tranche` au dépôt). Le texte ne
dit pas si un Robotron peut vider un monde en transformant ses robots ; le refus garde la possession
et ne fait rien perdre au joueur, qui peut garder un robot. Lecture alternative écartée : monde
vidé, rendu neutre avec ses industries et protections. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r4--profil-robotron-construction1).

## NBL-D82 — Échange entre robots et populations, à l'arrondi inférieur (acceptée le 13 décembre 2026)

> **Amendée dans `complet/1` par NBL-D397.**

Dans `robotron-attaque/1`, R robots lancés sur un monde de P populations humaines (ou d'un monde
neutre peuplé) s'échangent en une seule fois : les robots tuent min(P, 4R) populations, les
populations détruisent min(R, ⌊P/4⌋) robots. S'il reste des robots, ils occupent le monde (NBL-D83) ;
sinon il reste P − 4R populations, ou personne si P = 4R. Aucun tirage, aucun reste fractionnaire.

10 robots contre 39 populations : 39 populations tuées, ⌊39/4⌋ = 9 robots détruits, le monde est pris
avec 1 robot. Lecture alternative (échange proportionnel, 39/4 = 9,75 arrondi à 10, ou combat par
tranches où le dernier robot meurt sous les 3 dernières populations) : aucun robot ne survit, le
monde est vidé et neutre, sans capture. 10 robots contre 45 populations : 40 populations tuées, les
10 robots détruits, 5 populations restent, comme dans les deux lectures.

R02 § VI.5.1 p. 31 : « 1 robot tue 4 populations et réciproquement 4 populations tuent 1 robot » ;
p. 32 : « Si à la fin du combat des populations contre les robots il reste des robots, le robotron
capture le monde ». Le texte donne un taux, pas d'arrondi ; « 4 populations tuent 1 robot » ne dit pas
qu'un groupe de 3 en tue un. L'arrondi inférieur suit l'usage du projet (D53, NBL-D78 : pas de
fraction de vaisseau ni de robot) et rend le résultat calculable au dépôt. Lectures alternatives
écartées : arrondi au plus proche ou supérieur ; combat tour par tour avec tirage. Recommandation
retenue selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r5--profil-robotron-attaque1).

## NBL-D83 — Cibles de l'attaque et capture par les robots (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D348.**

Dans `robotron-attaque/1`, « F_f T x R » vise le monde d'orbite de la flotte au poids 14, après les
déplacements :

- **Monde humain d'autrui ou neutre peuplé** : échange de NBL-D82 ; s'il reste des robots, le
  Robotron prend le monde avec ses protections, industries et VI/VP, même sous des vaisseaux en guerre
  d'autres joueurs (évènement `capture_robots`, compté dans les captures du rapport) ; le monde
  devient robotisé et ne produit pas de MP au tour de la capture. Si les populations restent, le
  propriétaire est inchangé.
- **Monde robotisé d'un autre propriétaire** : conflit de robots de T07 (duel A4) : le plus grand nombre
  l'emporte et garde la différence ; à égalité, le monde est vidé et neutre.
- **Monde robotisé du Robotron** : les robots s'ajoutent (`renfort_robots`), sans conflit.
- **Monde neutre sans population** : les robots s'y posent tous et le prennent avec ses protections.
- **Monde humain du Robotron** : échange de NBL-D82 ; s'il reste des robots, le monde devient
  robotisé et reste au Robotron ; sinon, « il ne se passe rien » (§ VI.5.1 p. 32) : les humains
  survivants restent humains et croissent comme tels (30 humains contre 4 robots : 14 humains, puis
  16 après la croissance ; 32 points).
- **Monde vidé** (P = 4R ou égalité de robots) : neutre, sans population ni robot, protections
  conservées (`monde_vide_apres_attaque`).
- **Mine** : hors tranche (`attaque_robots_mine_hors_tranche`, au dépôt et à la résolution) : compteurs
  D08 et D09 et réserve de main-d'œuvre de NBL-D76 non tranchés pour un monde qui change de camp.

N7 est neutre, sans population, avec 2 VP : « FM T 2 R » de Léo lui donne N7 avec 2 robots et 2 VP. Lecture alternative : § VII.4 p. 44
interdit de capturer un monde sans population « sans ajout de populations ou de robots » ; si l'on
exigeait des populations à tuer, N7 resterait neutre et les 2 robots seraient perdus. Sur E0 (Pierre,
8 humains, FE de Pierre en guerre en orbite) : « FM T 4 R » prend E0 avec 2 robots ; lecture
alternative (la capture ordinaire, § VII.4, exige qu'aucun autre joueur n'ait de vaisseau en
guerre) : E0 resterait à Pierre avec 2 robots, ou neutre.

R02 § VI.5.1 p. 32 : « le robotron capture le monde s'il ne le possédait déjà », « augmenter le nombre
de robots qu'il possède sur un monde », exemple 60 contre 40 ; § VII.4 p. 44 : « Un robotron peut
capturer un monde avec ses protections s'il réussit à faire une attaque de robots […] Et cela même si
d'autres joueurs ont des vaisseaux en guerre », « Un monde sans population est toujours neutre et ne
peut être capturé sans ajout de populations ou de robots » (les robots lancés sont un tel ajout) ;
§ VII.4 p. 45 : « un monde entièrement robotisé n'est pas automatiquement capturé par le robotron qui a
robotisé ce monde » se lit pour un monde robotisé d'autrui (NBL-D74) : rien ne le prend hors d'une
attaque réussie. Lectures alternatives écartées : attaque d'un monde vide sans effet ; attaque de son
propre monde humain refusée (le Robotron n'aurait aucun moyen de robotiser ses mondes de départ,
NBL-D77) ; mines admises dès ce lot. Recommandation retenue selon la consigne du propriétaire du projet
du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r5--profil-robotron-attaque1).

## NBL-D84 — Deux points par population humaine tuée (acceptée le 13 décembre 2026)

Dans `robotron-attaque/1`, le Robotron gagne 2 points par population humaine tuée par ses robots au
tour, quel que soit le propriétaire du monde, le sien compris, sous le motif privé
`populations_detruites`, publié à chaque tour, même à zéro, et seulement pour le Robotron. Les robots
détruits (d'un autre propriétaire ou les siens) ne rapportent rien ; les 20 points par monde robotisé
(NBL-D74) se comptent après la mise au point, mondes pris au tour compris.

Léo lance 10 robots sur E0 (39 humains de Pierre) : +78 points, puis +20 par tour tant qu'il garde E0.
S'il lance 60 robots sur le monde robotisé (40 robots) d'Inès : 0 point au titre des populations ;
lecture alternative (un robot est une population pour le score, § III.1.5 : « trois types de
population ») : +80. Robotiser son propre monde de 12 humains avec 4 robots : +24 ; lecture
alternative : rien pour ses propres populations.

R02 § VI.5 p. 31 : « 2 points par population détruite » ; § IV.4 p. 18 : « les robots ne sont pas pris
en compte dans ce total » des populations ; l'objectif du Robotron est « de tuer le plus de
populations possible ». Le texte ne distingue pas le propriétaire des populations tuées. Lectures
alternatives écartées : robots détruits comptés comme populations ; populations propres exclues.
Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r5--profil-robotron-attaque1).

## NBL-D85 — La flotte qui attaque (acceptée le 13 décembre 2026)

Dans `robotron-attaque/1`, « F_f T x R » est un ordre exclusif du Robotron (`attaque_robots_reservee_au_robotron`
sinon), sur une flotte qu'il possède (`attaque_robots_flotte_invalide`) :

- x est pair (`robots_quantite_non_multiple`, comme NBL-D78) et x/2 ne dépasse pas les VC de la flotte
  au poids 14 (`vc_d_attaque_insuffisants`) ;
- les VC perdus sous le feu du poids 14 sont pris d'abord sur les x/2 qui devaient se transformer :
  la flotte lance 2 × max(0, x/2 − VC perdus) robots ;
- la flotte doit garder au moins un vaisseau (`attaque_robots_flotte_videe_hors_tranche`) et ne porter
  aucune MP (`attaque_robots_cargaison_hors_tranche`) : une enveloppe vide en orbite d'un monde qui
  change de camp, et sa cargaison, relèvent de D15 et D19, non tranchés ici ;
- l'attaque est une agression contre le propriétaire du monde, qui déclenche ses tirs conditionnels
  (« ? F_f ») au même poids ; elle ne l'est pas contre un monde neutre ni contre soi.

FM (6 VC, 1 VT) dépose « FM T 8 R » et Pierre lui fait perdre 2 VC : FM lance 4 robots et garde 2 VC
et 1 VT. Lecture alternative (pertes prises sur les VC qui ne se transforment pas) : 8 robots lancés,
plus aucun VC. « FM T 12 R » sur FM (6 VC, 0 VT) est refusé au dépôt ; lecture
alternative : FM devient une enveloppe vide en orbite d'un monde qui change de camp.

R02 § VI.5.1 p. 31 : « ses flottes qui transforment 1 VC en deux robots » ; p. 32 : « ce sont les
vaisseaux qui devaient se transformer en robots qui seront détruits en premier » ; § VII.1.3 p. 39 :
« Est considéré comme une agression tout tir ou une attaque de robots » ; § VIII.1 p. 47 : attaques de
robots au poids 14, conflits résolus après les déplacements. Lectures alternatives écartées : x
impair arrondi ; flotte vidée admise ; perte répartie. Recommandation retenue selon la consigne du
propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r5--profil-robotron-attaque1).

## NBL-D86 — Plusieurs attaquants, autres classes et Missionnaire (acceptée le 13 décembre 2026)

Dans `robotron-attaque/1` :

- plusieurs flottes du même Robotron sur un même monde additionnent leurs robots avant l'échange ;
- deux joueurs qui lancent des robots sur un même monde au même tour sont hors tranche
  (`attaques_robots_concurrentes_hors_tranche`, levée de la résolution) : le dépôt ne peut pas le
  prévoir (ordres d'autrui : information cachée de NBL-D70) ; *réglée par le lot I* (NBL-D201) : conflit A4
  entre les robots lancés, puis les survivants contre les populations ;
- populations des autres classes : la base de la chaîne n'admet ni Missionnaire ni convertis, ni
  population spécialisée (classes Empereur, Antiquaire et Robotron seulement) ; convertis et martyrs
  (NBL-D61, NBL-D66) restent hors tranche, et les populations de l'Empereur se comptent sur ses mondes
  humains après l'attaque.

Léo lance 6 robots depuis FM et 4 depuis FN sur E0 (39 humains) : 10 robots, E0 pris avec 1 robot.
Lecture alternative (une seule attaque par monde et par tour, la seconde refusée) : seuls les 6
robots de FM combattent, tuent 24 populations et meurent tous ; E0 reste à Pierre avec 15 humains.

R02 § VI.5.1 p. 32 : « On regarde le nombre de robots largués pour l'attaque » (un nombre par
attaquant) ; A4 traite plusieurs forces de robots mais pas plusieurs attaquants contre des humains.
Lectures alternatives écartées : une attaque par monde ; conflit à trois voies entre deux
Robotrons et les humains, à trancher avec un lot multi-Robotron. Recommandation retenue selon la
consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r5--profil-robotron-attaque1).

## NBL-D87 — Ensemble robotisé variable, limites de R3 et R4 revues, visibilité (acceptée le 13 décembre 2026)

Dans `robotron-attaque/1`, les mondes robotisés entrent dans l'ensemble (capture, robotisation de son
propre monde) ou en sortent (monde vidé) par les seules attaques du tour ; le point de reprise
l'accepte pour les mondes d'orbite des attaques du lot gelé et refuse tout autre changement. Un monde
robotisé n'est jamais neutre : l'égalité de robots le vide (NBL-D83), si bien que
`monde_robotise_neutre_hors_tranche` reste un refus de l'instantané.

Limites de R3 et R4 revues :

- le refus au dépôt d'une émigration vers un monde vu robotisé, même lors d'un tour précédent, est
  maintenu : un tel monde a pu être vidé depuis, mais l'accepter arrêterait le tour entier dans le cas
  le plus probable, où il est encore robotisé (revue de R5). Lecture alternative écartée : accepter
  sous condition et lever à la résolution si le monde est encore robotisé (information cachée) ; le
  refus est prudent et ne révèle rien que le joueur n'ait déjà vu ;
- un monde observé humain au tour courant peut être robotisé au poids 14 du même tour, après
  l'émigration du poids 5 : sans effet sur le dépôt ;
- les robots arrivés au poids 14 ne travaillent pas sur une mine (les mines sont hors tranche) et ne
  changent pas le budget du tour.

Visibilité : la capture, les robots et la population du monde sont publiés au tour suivant à qui voit
le monde à la fin du tour, selon NBL-D75 ; la capture figure dans les captures du rapport de ceux qui
la voient. Le motif `populations_detruites` est privé (rapport du Robotron). Les évènements d'attaque,
de populations tuées et de robots détruits ne sont pas publiés en tant que tels, comme les pertes au
combat.

Pierre voit au tour 3 E0 robotisé, à Inès (40 robots, NBL-D74) ; au tour 4, Léo y lance 40 robots
et le vide : au tour 5, « E 2 N » de Pierre vers E0, non revu, est accepté avec une condition et
capture E0 neutre. Lecture alternative (R3 inchangé) : refusé au dépôt d'après une observation périmée.

R02 § VII.4 p. 44 ; § IV.4 p. 18 ; NBL-D75 et NBL-D76. Recommandation retenue selon la consigne du
propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r5--profil-robotron-attaque1).

## NBL-D90 — Qui émigre des robots, et à quel coût (acceptée le 13 décembre 2026)

Dans `robotron-emigration/1`, « M_m E x R M_n » (`emigrer_robots`, poids 5) est admis pour le
propriétaire d'un monde robotisé, quelle que soit sa classe (un Empereur qui possède un monde robotisé,
NBL-D74, y compris), vers un monde voisin (`emigration_source_ou_liaison_invalide` sinon) :

- la source doit être robotisée (`emigration_robots_monde_humain` sinon : un monde humain n'a pas de
  robots, § III.1.5 p. 8) ;
- 1 UP par robot émigré, pris sur le budget commun du poids 3 fixé à l'ouverture, min(industries,
  robots, MP) (NBL-D79), avec les constructions du monde (`budget_connu_insuffisant` au dépôt) ;
- les robots appartiennent au propriétaire du monde de départ ;
- « E x N » depuis un monde robotisé, qui n'a pas de population non convertie, devient un ordre
  invalide (`emigration_non_convertis_monde_robotise`, au dépôt et à la résolution) ; le refus
  `emigration_de_robots_hors_tranche` de NBL-D76 est levé dans ce profil et reste inchangé ailleurs.

Pierre (Empereur) possède E1, robotisé (6 robots, 3 industries, 4 MP) : « E1 E 2 R N2 » est accepté,
coûte 2 UP et prend N2, neutre et vide, à Pierre avec 2 robots. Lecture alternative (ordre réservé au
Robotron, comme l'attaque, NBL-D85, et la construction, NBL-D77) : refusé, et les robots d'E1 ne
servent qu'à faire fonctionner ses industries. « E1 E 2 N N2 » est invalide ; lecture alternative
(« E x N » lu comme « E x P », le programme choisissant le type de population) : 2 robots émigrés.

R02 § IV.2 p. 14 : « Cette opération coûte 1 UP par population émigrée », « Il est possible d'émigrer
tous les types de populations, aussi bien des populations normales que des convertis ou des robots » ;
p. 15 : « M_m E x R M_n le Monde m Emigre x Robots sur le Monde n » ; § VIII.1 p. 46 : « Les robots
appartiennent au propriétaire du monde d'où il vient, pas forcément au robotron qui les a créés ». Le
texte réserve au Robotron la construction de robots et leur transformation en VC, jamais leur
émigration. Lectures alternatives écartées : émigration réservée au Robotron ; coût nul (les robots ne
sont pas des populations, § IV.4). Recommandation retenue selon la consigne du propriétaire du projet
du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r6--profil-robotron-emigration1).

## NBL-D91 — Le monde de départ n'est jamais vidé (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D351.**

Dans `robotron-emigration/1`, les robots émigrés partent au poids 5 des robots restés après les
transformations du poids 3, avant toute arrivée ; comme pour les transformations (NBL-D80), le monde de
départ doit en garder au moins un :

- au-delà des robots restés, `robots_insuffisants` ; exactement tous, `monde_vide_apres_emigration_de_robots_hors_tranche`
  (au dépôt et à la résolution) ;
- les robots construits au poids 3 rejoignent le monde au poids 5 après les départs (« comptés comme
  étant émigrés ») : ils ne peuvent ni partir ni compter pour la réserve d'un robot ;
- les robots arrivés sur un monde robotisé propre (NBL-D92) et les robots construits s'ajoutent avant
  le poids 6 : la transformation en industries (`T x R I`) peut y puiser, le monde gardant toujours au
  moins un robot.

R2 (4 robots, 4 industries, 4 MP) : « R2 E 3 R N2 » laisse 1 robot ; « R2 E 4 R N2 » est refusé ;
« R2 T 2 R VP », « R2 C 1 R » et « R2 E 2 R N2 » aussi : les 2 robots restés après le poids 3 partent
tous, et le robot construit n'arrive qu'ensuite. Lecture alternative (robots construits comptés avant
les départs) : ce dernier lot laisserait 1 robot. Autre lecture alternative (monde vidé admis, il
devient neutre et sans robot, comme après une égalité de NBL-D83) : R2 serait perdu par le propre ordre
de son propriétaire.

R02 § VIII.1 p. 46 : constructions au poids 3, émigration au poids 5, « Les robots qui ont été
construits en 3. sont également comptés comme étant émigrés » ; § VII.4 p. 44 : « Un monde sans
population est toujours neutre ». Lecture retenue : la plus prudente, qui ne fait jamais perdre un
monde par ses propres ordres (NBL-D80). Recommandation retenue selon la consigne du propriétaire du
projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r6--profil-robotron-emigration1).

## NBL-D92 — Arrivée sur un monde robotisé propre ou sur un monde neutre (acceptée le 13 décembre 2026)

Dans `robotron-emigration/1`, l'émigration de robots est « traitée comme une attaque de robots sur le
monde où ils arrivent », résolue au poids 5, après les émigrations de populations et avant l'arrivée
des robots construits :

- **Monde robotisé du même propriétaire** : renfort ; les robots s'ajoutent, sans plafond ni
  surpopulation (NBL-D76), et le monde ne change pas de camp (`renfort_robots`).
- **Monde neutre, peuplé** : échange de NBL-D82 avec ses populations au poids 5 (la croissance du
  tour vient après) : min(P, 4R) populations tuées, min(R, ⌊P/4⌋) robots détruits. S'il reste des robots, le
  propriétaire du monde de départ prend le monde avec ses protections, « même si d'autres joueurs ont
  des vaisseaux en guerre » (`capture_robots`, dans les captures du rapport) ; il est robotisé et n'est
  plus pris par la capture ordinaire (NBL-D76). Sinon il reste neutre, avec les populations qui
  restent, ou vide (`monde_vide_apres_emigration_de_robots`).
- **Monde neutre vide** : pris avec tous les robots, comme une attaque (NBL-D83).
- **Plafond et surpopulation** : aucun pour les robots (NBL-D76), ni au départ ni à l'arrivée ; un
  monde pris garde son plafond pour la suite.

Léo émigre 3 robots de R0 sur N4, neutre : avec 9 ou 10 humains, il tue tout, perd 2 robots et prend
N4 avec 1 robot et ses 2 VP ; avec 12 humains, N4 reste neutre et vide ; avec 13, il garde 1 humain.
Sous une flotte en guerre de Pierre, la résolution prend N4 de la même façon, mais la garde du dépôt
refuse l'ordre dès qu'une flotte étrangère est publiée sur l'orbite (NBL-D95). Lecture alternative (émigration ordinaire, § IV.2 : les
émigrants s'ajoutent aux populations) : N4 serait pris avec 12 ou 13 habitants mêlant robots et
humains, ce que § III.1.5 interdit. Autre lecture alternative (capture ordinaire, § VII.4, qui exige
qu'aucun autre joueur n'ait de vaisseau en guerre) : N4 resterait neutre sous la flotte de Pierre. « R0
E 4 R R2 » porte R2 de 3 à 7 robots, même au-delà de son plafond de 5 ; lecture alternative (marge de
dix habitants des émigrations humaines) : sans effet ici, refus au-delà du plafond plus 10.

R02 § IV.2 p. 14 ; § VII.4 p. 44 : « L'émigration de robots est traitée comme une attaque de robots.
Le monde ne peut être capturé que si les robots émigrés détruisent toute la population et qu'au moins
un robot survit. Et cela même si d'autres joueurs ont des vaisseaux en guerre sur ce monde » ;
§ VI.5.1 p. 32 (renfort) ; § III.1.5 p. 7 (les robots dépassent le plafond). Recommandation retenue
selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r6--profil-robotron-emigration1).

## NBL-D93 — Arrivées hors tranche (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D348, NBL-D350.**

Dans `robotron-emigration/1`, sont refusés au dépôt et levés à la résolution
(`UnsupportedScenario`) :

- **monde humain du même joueur** (`emigration_robots_monde_humain_hors_tranche`) : la robotisation
  de son propre monde se fait par l'attaque (NBL-D83) ; au poids 5, elle croiserait les émigrations
  humaines, le budget et la surpopulation du monde ;
- **monde d'un autre joueur, humain ou robotisé** (`emigration_robots_monde_d_autrui_hors_tranche`) :
  une prise au poids 5, avant les ordres du propriétaire (constructions d'industries, chargements,
  tirs conditionnels), et le duel de T07 contre ses robots relèvent d'un lot ultérieur ;
- **mines**, au départ ou à l'arrivée (`emigration_robots_mine_hors_tranche`) : réserve de NBL-D76 et
  compteurs D08 et D09, comme l'attaque (NBL-D83) ;
- **trou noir** (`emigration_trou_noir_hors_tranche`) ;
- **monde d'arrivée non observé au tour** (`emigration_robots_monde_non_observe_hors_tranche`, dépôt
  seulement) : il peut appartenir à un autre joueur, être une mine ou être robotisé ;
- **robots et populations vers un même monde** (`emigration_robots_et_populations_hors_tranche`), et
  **plusieurs joueurs** qui y émigrent des robots ou des populations au même tour
  (`emigrations_robots_concurrentes_hors_tranche`, à la résolution : ordres d'autrui, information
  cachée de NBL-D70) : § IV.2 désigne le nouveau propriétaire au plus grand nombre d'émigrants, sans
  dire comment robots et humains s'y comptent.

Léo, sur R0, voit E0 à Pierre (12 humains) : « R0 E 4 R E0 » est refusé ; lecture alternative (attaque
au poids 5) : 4 robots tuent 12 humains, perdent 3 robots et prennent E0 avec 1 robot avant que Pierre
n'y construise. Sur S0, robotisé d'Inès (5 robots) : refusé ; lecture alternative (duel de T07) :
« R0 E 6 R S0 » prendrait S0 avec 1 robot. Sur RH, son monde humain (8 humains) : refusé ; lecture
alternative : « R0 E 2 R RH » le robotise.

R02 § IV.2 p. 14 ; § VI.5.1 p. 32 ; § VII.4 p. 44. Les lectures alternatives (fidèles au texte) sont
renvoyées à un lot ultérieur pour garder ce lot petit. Recommandation retenue selon la consigne du
propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r6--profil-robotron-emigration1).

## NBL-D94 — Visibilité, travail et points des robots émigrés (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D219.**

Dans `robotron-emigration/1` :

- **Visibilité** : comme des populations émigrées, les robots renseignent leur propriétaire sur le
  monde d'arrivée au tour suivant, qu'il soit pris ou non ; la prise se voit comme une capture
  ordinaire (NBL-D75) ; les évènements d'émigration, de populations tuées et de robots détruits ne
  sont pas publiés en tant que tels (NBL-D87).
- **Travail** : les robots émigrés ne travaillent pas au tour de leur arrivée, comme les robots
  construits (NBL-D79, D13) : le budget du poids 3 est fixé à l'ouverture et les mines sont hors
  tranche (NBL-D93), si bien que la règle n'a aujourd'hui aucun effet. Un monde pris au poids 5 ne
  produit rien au tour : ses ordres, déposés avant la prise, sont refusés au dépôt (monde non possédé).
- **Points** : 2 points par population humaine tuée, au seul Robotron, sous le motif privé
  `populations_detruites` (NBL-D84), cumulé avec ses attaques ; un autre propriétaire ne gagne rien
  pour les humains que tuent ses robots ; les 20 points par monde robotisé (NBL-D74) comptent le monde
  pris dès la mise au point du tour.

Léo tue 9 humains de N4 par émigration et 12 par attaque au même tour : +42 points, puis +20 par tour
tant qu'il garde N4. Pierre émigre 2 robots d'E1 sur N5 (8 humains) : N5 est vidé et reste neutre, sans point
pour lui ; lecture alternative (2 points pour tout propriétaire de robots) : +16, contraire à § VI.5, qui donne ces points
à la seule classe Robotron. Lecture alternative du travail (les robots arrivés travaillent dès
l'arrivée, comme les humains de D13) : sans effet dans ce profil.

R02 § IV.2 p. 14 : les émigrés « vont rapporter ce qui s'y passe le tour suivant au joueur qui les a
envoyées » ; § VI.5 p. 31 ; § VIII.1 p. 46. Recommandation retenue selon la consigne du propriétaire
du projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r6--profil-robotron-emigration1).

## NBL-D96 — Construction de la bombe (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D350.**

Dans `robotron-bombe/1`, « F_f C BOMBE » (`construire_bombe`, poids 15, non exclusif) est admis pour
toute classe du profil (Empereur, Antiquaire, Robotron), sur une flotte de l'auteur, sans cible ni
quantité :

- au poids 15, après les combats, la flotte transforme 25 de ses VC en une bombe qu'elle transporte
  ensuite (`F#`) ; avec moins de 25 VC à ce poids (pertes au combat comprises), l'ordre est sans effet
  (`vc_insuffisants_au_poids_15`), sans levée ; au dépôt, la garde refuse une flotte dont les VC connus
  au poids 15 n'atteignent pas 25 (`vc_de_bombe_insuffisants`) ;
- une flotte transporte une bombe au plus : construire sur une flotte porteuse est invalide
  (`bombe_deja_transportee`), sauf si elle largue la sienne au même tour ; deux constructions sur une
  flotte au même tour aussi (`constructions_de_bombe_multiples`) ;
- une flotte que la construction viderait (25 VC, aucun VT : enveloppe vide de D15 sur son orbite) ou
  dont la cargaison de MP dépasserait la place restante (délestage de D19) est hors tranche
  (`bombe_flotte_videe_hors_tranche`, `bombe_cargaison_hors_tranche`), refusée au dépôt ;
- une bombe construite au poids 15 ne se largue qu'à un tour suivant (`bombe_absente`).

Pierre (Empereur) a FE, 30 VC en orbite de N : « FE C BOMBE » laisse 5 VC et une bombe ; au tour
suivant, « FE L BOMBE » rase N. Avec 25 VC exactement, l'ordre est refusé au dépôt ; lecture
alternative (le texte conseille « prévoyez au moins un vaisseau de plus que nécessaire », sans
interdire) : la flotte devient une flotte vide porteuse, que D15 attribuerait ou neutraliserait. Une
seconde lecture alternative du poids (la bombe existe dès le poids 15 et se largue au même tour) est
écartée : le largage est au poids 14, avant la construction.

R02 § VII.1.4 p. 39 : « Pour construire la bombe, il faut transformer 25 VC se trouvant sur une flotte en
bombe. La flotte transporte alors la bombe » ; « La construction de la bombe n'est pas exclusive elle. Si
vous voulez que votre flotte n'ait pas de problème, prévoyez au moins un vaisseau de plus que nécessaire.
En effet la construction de la bombe diminue de 25 VC le nombre de VC de la flotte » ; § VIII.1 p. 47 :
« 15. Constructions des bombes ». Le texte ne dit pas combien de bombes une flotte transporte ; la
notation `F#102` n'en compte pas. Recommandation retenue selon la consigne du propriétaire du projet du
13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r7--profil-robotron-bombe1).

## NBL-D97 — Largage de la bombe (acceptée le 13 décembre 2026)

Dans `robotron-bombe/1`, « F_f L BOMBE » (`larguer_bombe`, poids 14, exclusif) est admis pour toute
classe du profil, sur une flotte de l'auteur qui transporte une bombe à l'ouverture
(`bombe_absente` sinon) :

- la bombe tombe sur le monde d'orbite de la flotte, au poids 14 avec les autres actes de combat, après
  les tirs ; la flotte la largue même vide, même sous le feu au même tour ;
- le largage n'est pas une agression : il ne déclenche pas le tir conditionnel (§ VII.1.3 ne nomme que
  les tirs et l'attaque de robots) ;
- la bombe appartient à la flotte, non au joueur : le registre `BombLedger.fleets` suit l'identifiant de
  la flotte ; une flotte porteuse prise (enveloppe attribuée par D15) garde sa bombe, que son nouveau
  propriétaire peut larguer.

Léo a FM, vide, porteuse, en orbite de N ; Karl tire sur FM au même tour : N est rasé quand même. Lecture
alternative (la flotte vidée par les tirs ne largue plus) : contraire au texte. Si Karl a un tir
conditionnel sur FM, il ne tire pas ; lecture alternative (le largage est une agression) : Karl tire,
sans changer le largage.

R02 § VII.1.4 p. 39 : « L'ordre de largage de bombe est exclusif. Cet ordre peut être donné à une flotte
vide (sans vaisseaux). Autrement dit, il n'est pas possible d'empêcher une flotte de larguer sa bombe même
en tirant dessus » ; « Si une flotte transportant la bombe se fait capturer, le nouveau propriétaire peut
disposer de la bombe » ; § VII.1.3 p. 39 : « Est considéré comme une agression tout tir ou une attaque de
robots » ; § VIII.1 p. 47 : « 14. […] acte de combat (tir, tir conditionnel, attaque de robots, largage de
bombe) ». Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r7--profil-robotron-bombe1).

## NBL-D98 — Effets de la bombe sur le monde (acceptée le 13 décembre 2026)

Dans `robotron-bombe/1`, le monde bombé est « entièrement détruit » au poids 14 :

- toute sa population meurt, humains comme robots ; un monde robotisé sort de l'ensemble robotisé ;
- industries, VI, VP et MP tombent à 0, ainsi que la limite de population ;
- il devient neutre et porte pour toujours la marque des mondes bombés (`BombLedger.worlds`, `M#`) ;
- les flottes en orbite ne subissent rien ;
- le monde reste un monde ordinaire : une émigration le reprend au tour suivant, dans la limite du
  plafond plus 10 (D20), et la capture ordinaire s'y applique (monde sans population : toujours neutre).

E0 (Pierre, 10 habitants, 3 industries, 2 VI, 1 VP, 7 MP) est bombé par Léo : il est neutre, vide, sans
industrie ni protection ni MP, de plafond 0 ; au tour suivant, 4 habitants émigrés d'un monde voisin
de Pierre le lui rendent, avec un plafond de 0 (puis la surpopulation de D20). Lecture alternative des MP (« Seuls les éventuels trésors […] restent »
ne vise que les trésors ; les MP, stock du monde, restent) : E0 garde ses 7 MP, que le premier
émigrant récupère. La lecture retenue suit la phrase et l'exemple, où `MP=2(+3)` disparaît du compte
rendu bombé. Lecture alternative de la marque (monde inutilisable) : aucune émigration n'y entre ; le
texte ne l'interdit nulle part et ne fait que remettre la limite de population à 0.

R02 § VII.1.4 p. 39 : « Lorsque la bombe est larguée sur un monde, celui-ci est entièrement détruit. Toute
vie qui s'y trouvait est entièrement et instantanément tuée, les industries retombent à zéro, les VP et VI
disparaissent et la limite de population devient 0. Seuls les éventuels trésors qui étaient sur le monde
restent. Comme il n'y a plus de population, le monde devient forcément neutre. Les flottes qui se
trouvent sur un monde qui se fait bomber ne prennent pas de dégâts » ; exemple : « M_51 (8,541,26)
" Maxtor:5" [P=351(351)]=3 MP=2(+3) Pi=2 » devient « M#51 (8,541,26) P=0{-351}(0) » ; « Le monde 51 a donc
été rasé et porte la marque des mondes bombés (#) » ; notations p. 49 : « M#28 - Le monde 28 a été
détruit par la BOMBE "Au moins une fois." ». « Un monde bombé est considéré comme vierge de pillage » et
les trésors restent hors de la chaîne Robotron (pas de pillage ni de trésors dans le profil). Recommandation
retenue selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r7--profil-robotron-bombe1).

## NBL-D99 — Points de la bombe (acceptée le 13 décembre 2026)

Dans `robotron-bombe/1` :

- **Robotron** : 200 points par bombe larguée (motif privé `bombes_larguees`, publié à chaque tour,
  même à 0) ; en plus, ce que sa bombe détruit compte comme ses autres destructions : 2 points par
  population humaine tuée (`populations_detruites`, NBL-D84), 2 par industrie (nouveau motif
  `industries_detruites`, publié à chaque tour) et 2 par VI ou VP (`vaisseaux_detruits`, NBL-D69, avec
  la trace interne `destruction_du_robotron`) ; les robots détruits ne comptent pas (NBL-D84), ni les
  flottes en orbite, qui ne subissent rien ;
- **autres classes** (Empereur, Antiquaire) : 100 points de pénalité par bombe (`bombes_larguees`,
  négatif, publié seulement s'il n'est pas nul, comme NBL-D59), sans gain de destruction, et 1 point de
  moins par population humaine que leur bombe détruit (`populations_detruites`, négatif, publié seulement
  s'il n'est pas nul) : « Il perd un point par population (convertie ou non convertie) détruite » ; les
  robots détruits ne coûtent rien ;
- **plusieurs bombes du même joueur sur un monde au même tour** : chaque bombe compte (200 points ou
  −100), le monde n'est détruit qu'une fois, ses destructions comptées une fois ;
- l'exception du Missionnaire en Jihad (NBL-D66) reste hors tranche : le Missionnaire n'est pas admis
  dans le profil.

Léo (Robotron) bombe E0 (10 habitants, 3 industries, 2 VI, 1 VP) : +200 +20 +6 +6 = +232. Lecture
alternative (la bombe vaut ses seuls 200 points, la destruction n'étant pas un tir) : +200 ; le texte
compte « 2 points par population détruite » et « par industrie détruite » sans en exclure la bombe, et
la bombe est l'arme du Robotron, « Son objectif est de tuer le plus de populations possible ». Sur P0
robotisé (10 robots, 10 industries) : +200 +20, rien pour les robots. Pierre (Empereur) bombe N
(8 humains) : −100 −8 = −108 ; son propre monde E0 (10 humains) : −110.

Le motif des populations détruites par l'Empereur ou l'Antiquaire n'existait pas : aucun combat de la
base ne tue de population, et `destructions_en_combat` (NBL-D59) est la pénalité du seul Missionnaire,
qui compte aussi vaisseaux et industries. Le motif retenu est celui des populations tuées par le Robotron
(`populations_detruites`, « Populations détruites », NBL-D84), ici négatif. Lecture retenue, active
(« qu'il détruit », comme NBL-D59 pour le Missionnaire) : le joueur qui largue perd les points des
populations que sa bombe tue. Lecture alternative, passive (le joueur dont la population est détruite
perd les points, quel qu'en soit l'auteur) : Pierre perdrait 10 points quand Léo bombe E0 ; écartée, car
elle punirait la victime d'une perte qu'elle subit déjà, et le Missionnaire en Jihad, qui « ne perd
plus » de points en larguant la bombe (§ VI.4), suppose que larguer en fait perdre à l'auteur.

R02 § VI.5 p. 31 : « L'utilisation de la bombe lui fait gagner des points, contrairement aux autres
joueurs » ; « 2 points par population détruite • 2 points par industrie détruite • 2 points par vaisseau
détruit. • 200 points par bombe larguée » ; § VII.1.4 p. 39 : « tout joueur non robotron utilisant la
bombe se verra pénalisé de 100 points. La seule exception à cette règle est le missionnaire en Jihad » ;
§ VI.4 p. 29 : « Larguer la bombe sur un des mondes de cet ennemi ne lui fait plus perdre de points » ;
§ VI.1 p. 27 (Empereur) et § VI.3 p. 28 (Antiquaire) : « Il perd un point par population (convertie ou non
convertie) détruite ». Recommandation retenue selon la consigne du propriétaire du projet du 13 décembre
2026 ; points des autres classes amendés après revue (lecture contraire au texte corrigée).
Voir [le Robotron](../archives/robotron.md#r7--profil-robotron-bombe1).

## NBL-D100 — Qui voit la bombe (acceptée le 13 décembre 2026)

Dans `robotron-bombe/1` :

- une flotte porteuse est publiée comme telle (`F#`) à son propriétaire et à tout joueur qui la voit
  (`OwnBombFleet`, `BombDetailedFleet`, `BombTotalFleet`) ;
- un monde bombé vu au tour est publié avec sa marque (`BombedWorldIntel`, `M#`), à tout joueur qui le
  voit, comme ses détails (NBL-D75) ;
- l'ancien propriétaire, sans flotte sur place, l'apprend à sa prochaine observation, comme un monde
  pris (NBL-D87) : dès le tour, il cesse de voir le monde (publié avec ses derniers détails, d'un tour
  passé) et les flottes qui y sont, et son score baisse, sans marque ni cause ;
- largage, monde bombé, populations, robots, industries, protections et MP détruits sont des évènements
  internes, non publiés en tant que tels ; les motifs de points restent privés.

Léo largue FM sur E0, où Karl a une flotte : Léo et Karl voient E0 marqué, neutre et vide, au tour
suivant ; Pierre, ancien propriétaire, ne voit E0 qu'à sa prochaine observation. Lecture alternative
(le monde bombé est publié à tous, comme une explosion visible de loin) : tous les joueurs l'apprennent
au même tour ; le texte ne publie la marque que dans le compte rendu du monde.

R02 notations p. 49 : « F#102 - La flotte 102 transporte la BOMBE », « M#28 - Le monde 28 a été détruit
par la BOMBE "Au moins une fois." », « [...]=5*B - La flotte a largué la bombe à ce tour » ; § VII.1.4
p. 39 : exemple du compte rendu « M#51 » « au tour suivant ». La notation `* B` de la flotte qui largue
n'est pas publiée : les rapports ne portent pas les ordres des flottes vues. Recommandation retenue
selon la consigne du propriétaire du projet du 13 décembre 2026.
Voir [le Robotron](../archives/robotron.md#r7--profil-robotron-bombe1).

## NBL-D136 — Lot R8 : nouveau profil `robotron-cargaison/1` et robots à bord (acceptée le 14 décembre 2026)

Le lot R8 (robots transportés, [plan](../archives/robotron.md#r8--profil-robotron-cargaison1)) ajoute le profil
`robotron-cargaison/1` (`ROBOT_CARGO_PROFILE`), maillon de la chaîne du Robotron sur `cargaison-populations/3` (R2
à R7, C1 à C4), avec deux prédicats : `robotron_robot_cargo_supported` (le maillon, qui ouvre aussi la prise de C4,
`robotron_population_capture_supported`) et `robot_cargo_supported` (la mécanique). Deux actions nouvelles :
« F_f C (x) R » (`charger_robots`, poids 13) et « F_f D (x) R » (`decharger_robots`, poids 5). Un champ nouveau,
`robot_cargo` (`RobotCargo(fleet, count)`, trié par flotte, au moins 1), dans l’instantané et le résultat, `None`
dans tous les autres profils ; l’empreinte du lot gelé l’omet quand il est `None`, le point de reprise (`_RECORDS`)
ne l’écrit que dans ce profil : les points de reprise antérieurs restent identiques octet pour octet.

- **Place** (R02 § V.3 p. 23, cargaison mixte `[2,7N,3C,2R]`) : MP, non-convertis et robots partagent la place de
  la flotte (1 par VC, CAR par VT) ; une flotte chargée a un propriétaire et ne porte pas de bombe (NBL-D113).
  `check_robot_cargo` le vérifie à l’ouverture et à la fin du tour.
- **Un ordre par sens** : une flotte donne au plus un chargement et un déchargement de populations par tour, robots
  compris (`ordres_populations_multiples`, comme C1) ; « D x N » et « D x R » d’une même flotte ne se cumulent pas.
- **Rapport** : la flotte propre qui porte des robots est publiée à son seul propriétaire (`OwnRobotFleet`, avec
  `population` = non-convertis, `robots`) ; `carried_people` = N + C + R. Aucun évènement de cargaison de robots
  (`chargement_robots`, `dechargement_robots`, `perte_r_combat`) n’est publié ; les autres joueurs voient les
  effets sur les mondes (population, propriétaire, robotisation), comme pour une émigration de robots (NBL-D94).
- **Brouillon et aperçu** : « Charger des robots » proposé sur son monde robotisé (au moins 2 robots, place
  libre, pas de bombe) ; « Décharger des robots » aux flottes qui en portent, sur son monde ou un monde d’autrui
  (sous condition) ou un monde neutre vu sans population au plus bas (`vacant_world`). Libellés et conditions
  dans `draft_html` (les conditions manquantes de C3, `possession_ou_autorisation_au_poids_5` et
  `partage_au_prorata_des_demandes`, y sont ajoutées au passage).
- **Pilote local** : `provision_pilot` amorce `robot_cargo=()` dans ce profil, `next_snapshot` le reporte.

Aucun profil existant ne change : la matrice des `*_supported` et d’`action_supported` des 99 profils de `main`
est identique ; les deux colonnes nouvelles ne sont vraies que pour le nouveau profil (test
`test_matrix_of_existing_profiles_is_unchanged`, mesure `/tmp/r8dev/matrix.py`).

Lectures écartées : modifier `cargaison-populations/3` sur place (un refus `ordre_hors_tranche` officiel deviendrait
un ordre résolu) ; partir de `/1` (perd les déclarations « DP » et la prise d’un monde vide, que § V.3 donne aussi
aux robots).

## NBL-D137 — « F_f C (x) R » : qui charge des robots, où et combien (acceptée le 14 décembre 2026)

> **Amendée par NBL-D448** dans `complet/1`, le 26 décembre 2026.

> **Amendée dans `complet/1` par NBL-D396.**

- **Où** : sur son propre monde robotisé au poids 13, quelle que soit la classe (un Empereur qui possède un monde
  robotisé y charge, comme il y émigre des robots, NBL-D90). « Pour charger une cargaison, il faut être propriétaire
  du monde » ; la déclaration « CP : j » de C3 ne donne que des non-convertis : charger les robots d’autrui
  reviendrait à les lui prendre, ce que § V.3 ne prévoit pas. Refus motivés : `possession_au_poids_13_requise`
  (monde d’autrui ou neutre), `aucun_robot_sur_monde_humain` (son monde humain), `aucun_robot_chargeable` (un seul
  robot) ; mine : `cargaison_populations_et_mine_hors_tranche` (NBL-D127). Mêmes codes au dépôt.
- **Ordre du poids 13** (§ VIII.1 p. 47 : « Matières premières (MP) », puis « Populations (N, C, R) ») : MP,
  puis non-convertis, puis robots ; la place des non-convertis compte les robots déjà à bord.
- **Combien** : x est un plafond, comme « C x N » (NBL-D109) : min(x, place restante) ; le monde garde au moins
  un robot (un monde robotisé n’est jamais vidé, NBL-D80, NBL-D91). Plusieurs flottes du propriétaire sur le même
  monde chargent dans l’ordre du lot ; aucun autre joueur ne charge sur ce monde, donc aucun partage.

## NBL-D138 — « F_f D (x) R » : comptés comme des robots émigrés (acceptée le 14 décembre 2026)

§ VIII.1 p. 46, poids 5 : « Les populations et robots déchargés par les flottes sont comptées comme des
populations émigrées » ; § IV.2 p. 15 : des robots émigrés sont « traités comme une attaque de robots ».

- **Droit** (§ V.3 p. 24), lu au poids 5 avant toute arrivée : propriétaire du monde, déchargeur déclaré par le
  propriétaire (« DP : j », C3), ou monde neutre sans population « (ni même un robot) », qui est alors capturé.
  Monde neutre peuplé : `dechargement_sur_monde_neutre_peuple` ; monde d’autrui sans « DP » :
  `autorisation_dechargement_populations_requise` (refus motivés, codes de C3 et C4).
- **Effet**, par le chemin de l’émigration de robots (R6) et de l’attaque (R5, `_robot_assault`, code partagé) ;
  robots déchargés et robots émigrés du même joueur vers ce monde s’additionnent :
  - son monde robotisé : renfort (`renfort_robots`), sans plafond (NBL-D92) ;
  - monde neutre vide : prise avec ses protections (`capture_robots`), comme R6 ;
  - monde humain (le sien, ou celui d’un déclarant) : 1 robot tue 4 populations et 4 populations tuent un robot, à
    l’arrondi inférieur (NBL-D82) ; s’il reste des robots, le monde est robotisé et passe au déchargeur avec ses
    protections (`capture_robots` ; sur son propre monde, `robotisation_par_dechargement`) ; s’il reste des humains,
    ils restent humains (NBL-D83) ; si les deux camps s’annulent, le monde vidé devient neutre
    (`monde_vide_apres_dechargement_de_robots`). Le « DP » donné à un joueur qui porte des robots est donc une
    invitation à risque, que le déclarant choisit ;
  - monde robotisé d’autrui (avec « DP ») : robots contre robots, le plus nombreux garde la différence (T07, A4) ;
    égalité : monde vidé, neutre.
- **Pas de limite d’arrivée** pour les robots (NBL-D76 : jamais de surpopulation) ; la limite de § IV.6 ne vaut que
  pour les humains.
- **Points** : 2 points par population humaine tuée, au Robotron (NBL-D84, NBL-D94), et 20 par monde robotisé
  possédé ; l’Empereur et l’Antiquaire perdent 1 point par population humaine que tuent leurs robots déchargés
  (NBL-D142, qui remplace ici la première rédaction : « ni gain ni perte », calquée sur NBL-D94).

Lecture écartée : le déchargement « ne peut donc pas servir d’arme pour envahir quelqu’un » (§ V.3) interdirait tout
combat. Cette phrase suit le cas du monde sans population ; chez autrui, le déchargement exige le « DP » du
propriétaire, et § VIII.1 et § IV.2 font des robots déchargés une attaque de robots ; la phrase est donc lue comme :
pas de déchargement chez autrui sans son accord, ni sur un monde neutre peuplé.

## NBL-D139 — Combat d’une flotte chargée de robots : défense, partage et points (acceptée le 14 décembre 2026)

- **Défense** : les robots entrent dans la cargaison (« nombre de MP et de pop transportes », § VII.1.2 p. 37),
  avec les MP et les non-convertis (NBL-D115).
- **Pertes** : MP d’abord (NBL-D115) ; puis le surplus de populations au-delà de la place restante se répartit entre
  non-convertis et robots au rapport de la cargaison, au prorata de NBL-D53, demi-unité aux non-convertis
  (`split_cargo_loss`, comme N / C au lot C5, NBL-D134) ; évènements internes `perte_n_combat` et `perte_r_combat`,
  imputés au propriétaire de la flotte. Exemple : 4 N, 4 R, 2 MP, place 4 : 2 MP, 1 N, 1 R perdus.
- **Points** : seuls les non-convertis détruits comptent dans `populations_detruites_en_cargaison` (2 points au
  Robotron qui tire, −1 à l’Empereur et à l’Antiquaire, NBL-D116) ; un robot détruit ne rapporte et ne coûte rien
  à personne (« 2 points par vaisseau, population ou par industrie » : les robots n’en sont pas ; R02 ne donne aucun
  point pour un robot détruit, NBL-D82) ; le propriétaire de la flotte (Robotron ou non) ne perd rien pour ses robots.
- **Garde du dépôt (NBL-D70)** : `deposit_guard` compte les robots dans la cargaison au pire cas (pleine) ;
  `tir_destruction_complete_hors_tranche` refuse au dépôt un tir qui pourrait vider la flotte, comme en C2.

## NBL-D142 — Points des humains tués par des robots déchargés hors Robotron (acceptée le 14 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D219.**

Arbitrage du propriétaire du projet du 14 décembre 2026, après la revue du lot R8. Dans `robotron-cargaison/1`
seulement :

- **Empereur et Antiquaire** : −1 point par population humaine tuée par leurs robots déchargés (« D x R »), sous le
  motif privé `populations_detruites`, publié seulement s’il n’est pas nul, cumulé avec la bombe (NBL-D99) et les
  populations transportées détruites (NBL-D116). R02 § VI.1 p. 27 et § VI.3 p. 28 : « Il perd un point par population
  (convertie ou non convertie) détruite ». Le conflit est celui du monde de déchargement : robots déchargés et robots
  émigrés du même joueur vers ce monde y forment un seul conflit (NBL-D138), dont toutes les populations tuées
  comptent.
- **Robotron** : inchangé, 2 points par population humaine tuée (NBL-D84).
- **Robots seulement émigrés** (« E x R », sans déchargement vers ce monde) : NBL-D94 inchangé, aucun point hors
  Robotron. `robotron-emigration/1` (R6) et tous les profils existants ne changent pas ; l’écart entre robots
  émigrés et robots déchargés d’un Empereur dans ce profil est connu et reste à reprendre avec R6 si le
  propriétaire du projet le souhaite.
- **Autres classes** (Marchand, Pirate, Missionnaire, Explorateur) : choix de C2 (NBL-D116), hors tranche. Le
  moteur lève `populations_tuees_par_robots_decharges_hors_tranche` si l’une d’elles tue des humains par des robots
  déchargés. Le profil refuse déjà ces classes à l’instantané (`classe_hors_tranche` : seuls l’Empereur,
  l’Antiquaire et le Robotron y sont admis) ; aucun dépôt ne peut donc l’atteindre, et aucun refus de dépôt
  supplémentaire n’est utile. Un futur profil qui les admettrait devra trancher (Missionnaire : pénalité de
  combat, § VI.4).
- **Reprise** : le point de reprise recalcule ce −1 depuis les populations tuées au poids 5 sur les mondes de
  déchargement (NBL-D143).

Exemple : P (Empereur, 4 robots à bord de FP, « DP : P » d’E) décharge sur E0 (10 humains) : 10 humains tués, 2 robots
tombent, E0 passe à P avec 2 robots ; P perd 10 points (première rédaction de NBL-D138 : 0). Antiquaire, 1 robot
sur E0 : −4.

Lectures écartées : aucun point (première rédaction, alignée sur NBL-D94) ; changer aussi NBL-D94 dans R6 (un
profil livré changerait de résultat officiel).

## NBL-D145 — Lot R9 : nouveau profil `robotron-tirs/1`, « F_f * P » et « F_f * I » (acceptée le 14 décembre 2026)

R02 § VII.1.1 p. 36 donne à une flotte, outre les flottes et les protections, deux cibles sur son monde d’orbite :
« Les populations (sans distinction de convertis et de non-convertis) Les VP seront détruits avant les populations.
Une population est équivalente à un vaisseau au niveau des dommages » et « Les industries du monde. Les VI seront
détruits avant les industries. Une industrie est équivalente à un vaisseau au niveau des dommages » ; ordres
« F_f * P » et « F_f * I » (annexe p. 49), au poids 14 (§ VIII.1 p. 47).

- **Profil** `robotron-tirs/1` (`WORLD_FIRE_PROFILE`), base `robotron-cargaison/1` (R8) qu’il reprend en entier :
  `robotron_robot_cargo_supported` devient vrai aussi pour lui. Prédicats nouveaux : `robotron_world_fire_supported`
  (maillon de chaîne, seul profil) et `world_fire_supported` (mécanique). Actions `tir_populations` et
  `tir_industries`, poids 14, exclusives (une flotte ne fait qu’un tir), forme `F_f` sans cible ni quantité.
- **Matrice** : les 100 profils de `main` gardent leurs 184 cases ; les quatre colonnes nouvelles ne sont vraies que
  pour `robotron-tirs/1` (script `/tmp/r9dev/matrix.py`, comparé par `/tmp/r9dev/matrix_diff.py`).
- **Toutes les classes admises** (Robotron, Empereur, Antiquaire) tirent : la règle donne la cible à « une flotte »,
  sans réserve de classe ; seuls les points diffèrent (NBL-D150).
- **Populations** : les humains comme les robots (§ VII.4 p. 44 : « Un monde robotisé ne peut être capturé sans
  détruire les robots qui le peuplent en tirant sur les populations ou en les attaquant avec des robots »).

Lecture écartée : réserver le tir au Robotron (la règle ne le fait pas ; seule sa ligne de points le nomme) ;
reprendre `FIRE_PROTECTIONS` avec une cible (« F_f * M ») : une action par ordre historique, comme le catalogue.

## NBL-D146 — Calcul d’un tir sur un monde : VP ou VI d’abord, comme des VC du propriétaire (acceptée le 14 décembre 2026)

- La cible est une force de VC du propriétaire du monde au poids 14, sans cargaison : effectif VP + populations
  (« F_f * P ») ou VI + industries (« F_f * I »), DEF du propriétaire, comme le tir sur les protections
  (`_protection_turn`, III.5.1 « Les VI et les VP ont les caractéristiques des VC ») ; § VII.1.2 p. 37 pour les
  pertes (n = ⌈force⌉, pertes = ⌈n × CD⌉). Le monde ne riposte pas (§ VII.1.1 : seules les flottes tirent).
- Pertes prises d’abord sur les VP (resp. VI), puis sur les populations (resp. industries), plafonnées à l’effectif.
- Jihad : le code appelle `jihad_bonus` comme les autres tirs, mais le Jihad reste hors de cette chaîne (NBL-D151) ; l’appel est sans effet ici et ne vaut pas décision pour la chaîne du Missionnaire.
- Calcul sur l’état qui précède les tirs de flotte du poids 14 (après les tirs sur protections, que NBL-D151 tient
  sur d’autres mondes) ; l’attaque de robots (R5) est résolue après, sur le monde déjà touché, la bombe (R7) ensuite.

Exemple : FM (M, 10 VC, ATT 1) sur J0 (J, 10 habitants, 2 VP, DEF 1) : 5 pertes, 2 VP puis 3 humains.

## NBL-D147 — Plusieurs tireurs sur un même monde (acceptée le 14 décembre 2026)

Plusieurs flottes (d’un ou de plusieurs joueurs) qui tirent sur la même cible d’un même monde additionnent leur
puissance exacte et subissent un seul arrondi (D11, `resolve_concentrated`). Chaque part suit NBL-D60 et NBL-D68
(`split_grouped_loss` au prorata de `attack_power`), les VP (ou VI) et les populations (ou industries) partagés
séparément, comme les non-convertis et les convertis (NBL-D134). Un tir sur les populations et un tir sur les
industries d’un même monde sont deux cibles distinctes, calculées chacune sur l’état d’avant les tirs.

## NBL-D148 — Qui tire, sur quel monde, et refus motivés (acceptée le 14 décembre 2026)

- **Au dépôt** (`knowledge.validate`) : flotte propre en orbite d’un monde vu au tour et possédé par un autre joueur
  (`tir_monde_ou_orbite_non_autorise` sinon : monde neutre, son propre monde, monde non vu) ; flotte non vide
  (`flotte_vide_pour_tir`) ; monde non minier (`tir_monde_mine_hors_tranche`, NBL-D151) ; pas de tir de l’auteur sur
  les protections du même monde (`tir_monde_et_protections_hors_tranche`, NBL-D151).
- **À la résolution** : la possession se lit au poids 14. Un ordre dont la flotte est vide au poids 14
  (`flotte_vide`) ou dont le monde est devenu neutre ou celui de l’auteur avant le poids 14
  (`monde_non_admissible_au_poids_14` : capture, prise par déchargement de robots, émigration) est sans effet, motivé
  dans `outcomes`, et n’est pas une agression : jamais de levée.
- **Agression** (§ VII.1.3 p. 39) : un tir appliqué est une agression directe contre le propriétaire du monde
  (`Fire.DIRECT`), qui déclenche ses tirs conditionnels comme le tir sur les protections.
- **Monde disputé** (NBL-D144) : sur un monde qu’un « D x R » de l’auteur peut prendre ou vider au poids 5, le tir
  n’est pas refusé (il ne lève jamais) : condition `possession_apres_dechargement_de_robots_a_verifier`.
- Aperçu : conditions `flotte_en_orbite_et_monde_d_autrui_au_poids_14`, `vp_detruits_avant_les_populations`,
  `monde_vide_devient_neutre`, `points_des_populations_detruites` (« * P ») ; `vi_detruits_avant_les_industries`,
  `points_des_industries_detruites` (« * I »).

Lecture écartée : refuser au dépôt tout tir sur un monde que d’autres pourraient prendre avant le poids 14
(information cachée ; le refus motivé à la résolution suffit, sans levée).

## NBL-D149 — Monde vidé par le feu, robots et ensemble robotisé (acceptée le 14 décembre 2026)

- « Un monde sans population est toujours neutre » (§ VII.4 p. 44) : un tir sur les populations qui tue toute la
  population rend le monde neutre (`monde_vide_apres_tir`), avec ses industries, VI et VP restants (comme
  `monde_vide_apres_attaque` de R5).
- Sur un monde robotisé, le tir détruit des robots (`robots_detruits_par_tir`) ; vidé, le monde quitte l’ensemble
  robotisé (et le registre des robots). Sinon il reste robotisé, au même propriétaire.
- Un monde humain dont les VP sont détruits sans être vidé reste à son propriétaire au poids 14 ; la capture
  ordinaire du même tour (flottes en guerre, protections nulles) s’applique ensuite comme avant (ex. J0 pris par M
  quand ses VP sont détruits et qu’aucune autre flotte ne le protège).

## NBL-D150 — Points des tirs sur un monde (acceptée le 14 décembre 2026)

- **Robotron** (§ VI.5 p. 31 : « 2 points par population, industrie et vaisseau détruits ») : 2 par population
  humaine tuée (motif `populations_detruites`, comme NBL-D84 et NBL-D116), 2 par industrie détruite (motif
  `industries_detruites`, comme la bombe), 2 par VP ou VI détruit (vaisseaux, NBL-D69).
- **Empereur et Antiquaire** (§ VI.1 p. 27, § VI.3 p. 28) : −1 par population humaine tuée, comme NBL-D99, NBL-D116
  et NBL-D142 ; rien pour les industries, VI et VP.
- **Robots** : aucun point (§ IV.4 p. 18, NBL-D84) ni pour le tireur ni contre lui.
- Autres classes (Pirate −1, Missionnaire et martyrs) : absentes du profil (`classe_hors_tranche`) ; la résolution
  lève `populations_tuees_par_tir_hors_tranche` ou `industries_detruites_par_tir_hors_tranche` si un profil futur les
  y faisait entrer sans trancher.

## NBL-D154 — « T x R I » devenu impossible après un « D x R » d’autrui : refus motivé sans effet (acceptée le 14 décembre 2026)

Défaut de la base R8 trouvé par le fuzz du lot R9, présent sous `robotron-cargaison/1` et `robotron-tirs/1` : A
décharge des robots (« D x R », poids 5) sur le monde robotisé de S, qui a déclaré « DP : A » ; S transforme au même
tour plus de robots qu’il ne lui en reste après le conflit (« M_m T x R I », poids 6, lot validé sur la population
publiée). Chaque lot seul est accepté et résolu ; le lot combiné levait `ValueError: etat_de_capture_invalide`
(population négative à la capture) ou, à égalité exacte, `InvalidTurn: robots_monde_sans_population`. Information
cachée pour chacun (cargaison et ordres d’autrui), donc hors de NBL-D70, mais une partie réelle s’arrêtait.

- **Règle** : R02 § VIII.1 p. 46 place le conflit des robots déchargés avant le poids 6 (« Les populations et
  robots déchargés par les flottes sont comptées comme des populations émigrées », puis « Résolution des conflits
  issus de l’émigration », puis « 6. Constructions d’industries ») et § VI.5.1 p. 32 donne « les Robots du Monde m se
  Transforment en x/12 Industries ». La règle ne dit pas ce que devient une transformation qui n’a plus ses robots ;
  aucune phrase de R02 ne prévoit d’exécution partielle d’un ordre de construction ou de transformation.
- **Décision** : au poids 6, si la somme des « T x R I » d’un monde atteint ou dépasse sa population (robots
  restants après le conflit du poids 5, transformations du poids 3 déduites), aucun de ces ordres ne s’exécute :
  issue non appliquée, motif `robots_insuffisants_au_poids_6`, sans évènement ni industrie. Le seuil inclut
  l’égalité, comme le dépôt, qui ne vide jamais un monde par ses propres transformations
  (`monde_vide_apres_transformation_hors_tranche`). Même traitement quand le monde a été vidé (neutre) ou pris par A.
- **Versionnement (NBL-D55, précédent NBL-D114)** : la correction n’est **pas** limitée aux lots qui levaient. La
  revue indépendante mesure, sur 48 000 lots combinés, 6 016 levées corrigées et **218 tours qui se résolvaient sur
  `main` et changent de résultat** : un « D x R » d’autrui suivi, au même monde, d’une bombe ou d’une attaque de
  robots (de A ou de S). Sur `main`, ces tours passaient par une population nulle ou négative au poids 6 (le
  « T x R I » de S consommait des robots inexistants) ; l’un d’eux n’était même pas restaurable
  (`point_de_reprise_incoherent`). Leur résultat sur `main` est donc invalide, et un dossier de rejeu d’arbitrage
  (`nebula/rejeu-arbitrage/1`) produit sur `main` pour un tel tour est refusé (`resultat_de_rejeu_different`).
  La modification sur place reste admise comme pour NBL-D114 : `robotron-cargaison/1` (#216) et `robotron-tirs/1`
  (#217) n’ont jamais été ouverts en partie réelle (aucun lanceur de `examples/` ne les propose). Un monde qui garde
  plus de robots que la somme demandée transforme comme avant, **même s’il a changé de propriétaire au poids 5** (le
  « T x R I » de S s’applique alors aux robots de A : comportement existant, à reprendre dans un profil ultérieur).
  Format publié inchangé (motif d’issue existant dans `outcomes`) ; rejeu et reprise des tours joués sur la branche
  identiques (5 variantes vérifiées en revue).
- **Variantes de la famille** (recherche systématique `/tmp/r8sdev/famille_proprio.py`, chaque ordre ou paire
  d’ordres du propriétaire acceptés seuls, contre « D x R » de 1 robot au-delà de la prise) : seul « T x R I »
  levait sans motif. Les transformations du poids 3 précèdent le conflit ; « T x VI I » (poids 7), « D x MP »,
  transferts et chargements sont appliqués ou refusés avec un motif. Restent deux levées motivées d’information
  cachée : `emigrations_robots_concurrentes_hors_tranche` (S décharge aussi ses robots sur le monde, NBL-D140) et
  `protection_de_monde_neutre_hors_tranche` (VC de S vers les VP ou VI d’un monde vidé à égalité).

Lecture écartée : plafonner (transformer le plus grand multiple de 12 qui laisse un robot) ; R02 ne prévoit pas
d’exécution partielle d’une transformation et l’ordre en lot de plusieurs « T x R I » rendrait l’issue arbitraire.
Lecture écartée : `UnsupportedScenario` motivé ; il arrêterait encore la partie alors que la règle laisse
l’ordre sans objet, comme le tir de NBL-D148.

## NBL-D201 — Lot I : attaques de robots de plusieurs joueurs sur un même monde, conflit A4 d’abord (acceptée le 17 décembre 2026)

- **Périmètre** : résolution du poids 14 (`resolution._resolve_robot_attacks`, `_concurrent_robot_attacks`,
  `robot_attack_clash`), tous les profils dotés de l’attaque de robots (`robotron_attack_supported` :
  `robotron-attaque/1` et ses successeurs jusqu’à `robotron-tirs/1`, `cargaison-populations/1` à `/3`). Le contrôle
  du lot (`_check_orders`) ne lève plus `attaques_robots_concurrentes_hors_tranche` (NBL-D86) ; les autres refus de
  l’attaque (bombe et attaque sur un même monde, NBL-D101, mines, cargaison) sont inchangés. Le dépôt n’est pas
  touché : un lot ne contient que les ordres d’un joueur.
- **Règle** : sur un monde où au moins deux joueurs lancent des robots au même tour (robots lancés après les tirs du
  poids 14, NBL-D85 ; flottes d’un même joueur additionnées, NBL-D86), les forces de robots s’affrontent d’abord entre
  elles, simultanément, selon le conflit multilatéral A4 (`conversion.clash_robots`) : la plus nombreuse garde sa
  force moins la somme des autres ; à égalité en tête ou sans survivant, aucune. Sur un monde robotisé, les robots du
  propriétaire sont une force de plus (ajoutée à ses robots lancés s’il attaque aussi, comme le renfort de § VI.5.1) :
  le vainqueur garde la différence et prend le monde avec ses protections ; sans vainqueur, le monde devient neutre et
  vide (A4), évènement `monde_vide_apres_attaque` au nom de la plus forte des forces lancées. Sur un monde humain ou
  vide, les robots survivants du vainqueur attaquent ensuite les populations exactement comme une attaque seule
  (`_robot_assault` : 1 robot tue 4 populations, 4 populations tuent 1 robot, NBL-D82, points de NBL-D84) ; sans
  survivant, il ne se passe rien. Les pertes du conflit entre robots sont publiées en évènements
  `robots_detruits` (monde, joueur dont les robots sont détruits, adversaire = la plus forte des autres forces, à
  égalité le premier nom, nombre), dans l’ordre des joueurs ; aucun point pour des robots détruits (NBL-D84).
  L’ordre de saisie et l’ordre des identifiants ne changent rien.
- **Classe** : information cachée entre joueurs (NBL-D70, NBL-D86) devenue résolue ; première levée combinée des
  scènes après le lot H (43 sur 14 904 tours, graine 7) ; sur un monde perturbé avant le conflit (condition ci-dessous),
  elle reste levée.
- **Exemple** : E0 (Empereur E, 10 habitants). M lance 4 robots depuis FM, J en lance 2 depuis FJ. Conflit A4 : M
  garde 4 − 2 = 2 robots (pertes : 2 robots de J, 2 de M). Ses 2 robots tuent 8 habitants et meurent
  (10 // 4 = 2) : E0 garde 2 habitants. Sur P0 (robotisé de P, 10 robots), M 20 et J 4 : M garde 20 − 14 = 6 et prend
  P0 ; M 12 et J 4 : 24 − 26 < 0, P0 neutre et vide. Sur M0 (robotisé de M, 10 robots), M renforce de 4 et J lance
  8 : M garde 14 − 8 = 6.
- **Sources R02** : § VI.5.1 p. 32 (« celui qui a le plus de robots l’emporte, tout simplement », le vainqueur
  garde la différence ; renfort de ses propres robots ; « Si ce sont les populations qui restent, il ne se passe
  rien ») ; § VI.5.1 p. 31 (échange 1 contre 4) ; § VIII.1 p. 47 (« Résolution des conflits issus des attaques de
  robots », un conflit par monde après tous les actes du poids 14). A4 de la référence (`reference-jeu-2002.md`) :
  forces de robots concurrentes, soustraction des forces ennemies, égalité sans capture et monde neutre et vide —
  choix du projet déjà appliqué par T07. Voisines : NBL-D86 (additions d’un même joueur), NBL-D85, NBL-D138 (robots
  déchargés « traités comme une attaque de robots »).
- **Lectures écartées** : (a) attaques traitées l’une après l’autre dans un ordre fixe (identifiants ou joueurs) :
  le résultat dépendrait de l’ordre, et le second attaquant, même plus faible, pourrait prendre un monde robotisé
  par le premier ; (b) chaque force contre les populations, au prorata des robots lancés (NBL-D60), puis conflit des
  survivants : R02 dit que les robots s’affrontent au plus grand nombre, et le prorata des populations entre
  attaquants n’a pas d’appui ; (c) conflit à trois voies où les populations comptent comme une force A4 : les
  populations ne suivent pas la « froide logique binaire » des robots (§ VI.5.1). Recommandation retenue : la plus
  simple et la plus neutre (traitement simultané, A4 déjà en place, puis la règle d’une attaque seule).
- **Condition (revue du lot I)** : la règle ne joue que si le monde visé n'a subi, avant le conflit, aucun changement
  de robots ou de possession (`resolution.robot_clash_disturbed`, sur les évènements publiés avant le premier
  `attaque_robots` du poids 14) : aucun évènement d'un poids précédent dont il est le sujet ou la cible et dont le
  type contient « robot », commence par `capture` ou `monde_vide_apres`, ou vaut `populations_tuees` (robotisation,
  déchargement ou émigration de robots, capture de robots, NBL-D138) ; et aucun tir sur ses populations au poids 14
  (`tir_populations`, `robots_detruits_par_tir`, `populations_tuees_par_tir`, `monde_vide_apres_tir`, ni
  `robots_detruits_par_bombe`). Sinon la résolution lève encore `attaques_robots_concurrentes_hors_tranche`, comme
  avant I : la force du propriétaire et la robotisation du monde au moment du conflit ne seraient pas recalculables
  exactement à la reprise.
- **Politique de version (NBL-D55)** : correction sur place, sans nouveau profil ni paramètre. La règle ne joue que
  sur un monde où deux joueurs lancent des robots, tour qui levait avant I ; ailleurs, calcul et ordre des évènements
  sont inchangés (un seul joueur : même appel de `_robot_assault`). Types d’évènements existants
  (`robots_detruits`, `capture_robots`, `monde_vide_apres_attaque`, `populations_tuees`) : format publié identique.
- **Lien** : `tests/regles/test_attaques_concurrentes.py` (dont `DisturbedWorldTests`), `tests/regles/test_robotron_attaque.py`
  (`test_rule_refusals`).

## NBL-D203 — Lot J : robots de plusieurs joueurs arrivés sur un même monde neutre au poids 5, conflit A4 d’abord (acceptée le 17 décembre 2026)

- **Périmètre** : résolution du poids 5 (`resolution._resolve_robot_emigrations`, `robot_emigration_clash`,
  `_unload_robots`) et contrôle du lot (`_check_orders`), profils dotés de l’émigration de robots
  (`robotron-emigration/1` et successeurs, dont `robotron-cargaison/1` pour les robots déchargés de R8). Un lot ne
  contient que les ordres d’un joueur : le dépôt (`knowledge`, garde NBL-D70) n’est pas touché et refuse toujours, dans
  un même lot, robots et populations vers un même monde.
- **Règle** : sur un monde **neutre** (sans propriétaire ni robots au poids 5, avant les arrivées — le seul monde que
  deux joueurs puissent viser, puisque l’émigration de robots vers le monde d’autrui est hors tranche, NBL-D93), les
  robots arrivés de chaque joueur (émigrés « E x R » et déchargés « D x R », additionnés par joueur, NBL-D138)
  s’affrontent d’abord, simultanément, selon le conflit A4 déjà appliqué aux attaques concurrentes
  (`robot_attack_clash`, NBL-D201) : la plus nombreuse garde sa force moins la somme des autres ; à égalité en tête ou
  sans survivant, aucune, et il ne se passe rien d’autre. Les survivants du vainqueur sont ensuite traités exactement
  comme une émigration seule de ce joueur (NBL-D92 : 1 robot tue 4 populations, 4 populations tuent 1 robot ; s’il
  reste des robots, prise avec les protections, `capture_robots`). Pertes du conflit : évènements `robots_detruits` du
  poids 5 (monde, joueur, adversaire = la plus forte des autres forces, nombre), dans l’ordre des joueurs ; aucun point
  pour des robots détruits (NBL-D84). L’ordre de saisie ne change rien.
- **Classe** : information cachée entre joueurs (NBL-D70, NBL-D93, NBL-D140) devenue résolue :
  `emigrations_robots_concurrentes_hors_tranche` sur un monde neutre. Sur un monde possédé ou robotisé (par exemple le
  propriétaire qui renforce son monde robotisé et un déchargeur déclaré qui y décharge), la levée demeure.
- **Exemple** : N neutre et vide. M émigre 3 robots de M0, J décharge 1 robot de FJ : M garde 3 − 1 = 2 robots
  (pertes : 1 robot de J, 1 de M) et prend N avec 2 robots. M 2 et J 2 : égalité, N reste neutre et vide.
- **Sources R02** : § IV.2 p. 14 (« l’émigration de robots est traitée comme une attaque de robots sur le monde où ils
  arrivent ») ; § VII.4 p. 44 (même règle ; capture si tous les habitants sont tués et qu’un robot survit) ; § VIII.1
  p. 46 (« Pour chaque monde on regarde le nombre de populations/robots qui ont été émigrés et qui les a émigrés.
  L’éventuel nouveau propriétaire du monde est déterminé » ; robots déchargés « comptés comme des populations
  émigrées ») ; § VI.5.1 p. 32 (« celui qui a le plus de robots l’emporte », le vainqueur garde la différence). A4 de
  la référence 2002. Voisines : NBL-D29 et NBL-D60 (émigrations humaines concurrentes : le plus fort émigrant prend le
  monde, égalité neutre), NBL-D93, NBL-D125 et NBL-D138 (déchargements comptés comme des émigrations), NBL-D201
  (même conflit au poids 14).
- **Lectures écartées** : (a) arrivées traitées l’une après l’autre (ordre des joueurs ou des ordres) : le résultat
  dépendrait de l’ordre et le second arrivant attaquerait un monde déjà robotisé par le premier, cas hors tranche
  (NBL-D93) ; (b) chaque force contre les populations au prorata, puis conflit des survivants : sans appui, et
  écarté par NBL-D201 pour la même raison. La règle retenue est celle du poids 14, la plus simple et la plus neutre.
- **Politique de version (NBL-D55)** : correction sur place, sans nouveau profil. La règle ne joue que sur un monde où
  arrivent les robots de plusieurs joueurs, tour qui levait avant J ; ailleurs, le chemin d’un seul expéditeur est
  inchangé (mêmes évènements, même ordre). Paramètres nouveaux facultatifs (`forces`, `meetings`). Types
  d’évènements existants : format publié identique.
- **Point de reprise** : NBL-D205.
- **Lien** : `tests/regles/test_emigrations_concurrentes.py` (`ConcurrentRobotArrivalTests`),
  `tests/regles/test_robotron_cargaison.py` (`test_robots_of_two_players_on_one_world_stay_outside`).

## NBL-D204 — Lot J : robots et populations arrivés sur un même monde neutre, populations d’abord (acceptée le 17 décembre 2026)

- **Périmètre** : comme NBL-D203 (`resolution._robot_meetings`, `_resolve_robot_emigrations`, `_check_orders`).
- **Règle** : sur un monde **neutre** (avant les arrivées) où arrivent au poids 5 des robots (d’un ou de plusieurs
  joueurs) et des populations humaines (émigrées « E x N/P » ou déchargées « D x N »), aucun joueur n’envoyant à la
  fois robots et populations et aucun converti n’arrivant : les populations arrivent d’abord et la capture par
  émigration de § IV.2 s’applique (le plus fort émigrant, seul en tête, prend le monde ; à égalité il reste neutre,
  NBL-D29) ; puis les robots (après le conflit A4 de NBL-D203 s’ils viennent de plusieurs joueurs) attaquent **toute**
  la population du monde comme une attaque de robots (`_robot_assault` : 1 robot tue 4 populations, 4 populations
  tuent 1 robot ; s’il reste des robots, le vainqueur prend le monde avec ses protections, `capture_robots` ; s’il ne
  reste ni robot ni population, `monde_vide_apres_emigration_de_robots` ; sinon « il ne se passe rien », le monde
  reste au plus fort émigrant). Points : 2 par population tuée au Robotron (NBL-D84) ; si le vainqueur a déchargé des
  robots sur ce monde, −1 par population tuée à l’Empereur et à l’Antiquaire (NBL-D142).
- **Classe** : `emigration_robots_et_populations_hors_tranche` (et `emigrations_robots_concurrentes_hors_tranche` du
  contrôle du lot quand l’émigrant humain est un autre joueur) devenue résolue sur un monde neutre. Restent levés : un
  même joueur qui envoie robots et populations (refusé au dépôt), des convertis arrivés, un monde possédé ou robotisé.
- **Exemple** : N neutre et vide ; P décharge 4 non-convertis et prend N (`capture_emigration`) ; M émigre 3 robots :
  ils tuent les 4 habitants, 4 // 4 = 1 robot meurt, M prend N avec 2 robots. Avec 1 robot contre 4 habitants, tous
  meurent : N redevient neutre et vide. N peuplé de 8 neutres, E y émigre 1 habitant (E prend N, 9 habitants), M y
  émigre 2 robots : 8 tués, 2 robots détruits, E garde N avec 1 habitant.
- **Sources R02** : § VII.4 p. 44 (« Le monde ne peut être capturé que si les robots émigrés détruisent **toute la
  population** et qu’au moins un robot survit ») ; § IV.2 p. 14 (les populations « vont augmenter la population du
  monde où elles arrivent » ; capture d’un monde neutre par le plus fort émigrant) ; § VIII.1 p. 46 (un seul bilan
  par monde des populations et robots émigrés) ; § VI.5.1 p. 32 (« Si ce sont les populations qui restent, il ne se
  passe rien »).
- **Lectures écartées** : (a) robots d’abord, puis populations : les populations arriveraient sur un monde robotisé
  d’autrui (cas hors tranche, NBL-D93) ou sur un monde vidé ; R02 parle de « toute la population » face aux robots ;
  (b) affrontement simultané où les populations arrivées comptent comme une force A4 : écarté par NBL-D201 (les
  populations ne suivent pas la « froide logique binaire » des robots) ; (c) répartir les pertes humaines entre
  émigrants au prorata : sans appui, inutile puisque la population est unique une fois arrivée.
- **Politique de version (NBL-D55)** : correction sur place ; ne joue que sur un monde où le tour levait. Un seul
  joueur sans populations arrivées : chemin inchangé.
- **Point de reprise** : NBL-D205.
- **Lien** : `tests/regles/test_emigrations_concurrentes.py` (`RobotsAndPopulationsTests`), `tests/regles/test_cargaison_capture.py`
  (`test_mines_and_robots_stay_outside`), `tests/regles/test_robotron_emigration.py` (`test_concurrent_arrivals`).

## NBL-D219 — Lot Q (Q3) : robots émigrés d’un Empereur ou d’un Antiquaire, −1 par humain tué (acceptée le 19 décembre 2026)

- **Périmètre** : profils de l’émigration de robots (`robotron_emigration_supported` : `robotron-emigration/1`,
  `robotron-bombe/1`, `robotron-cargaison/1`, `robotron-tirs/1`), score de l’Empereur et de l’Antiquaire. Remplace la
  partie « robots seulement émigrés » de NBL-D94 et de NBL-D142.
- **Règle** : l’Empereur et l’Antiquaire perdent 1 point par population humaine tuée au poids 5 par leurs robots,
  qu’ils soient émigrés (« E x R ») ou déchargés (« D x R »), dans un seul conflit par monde (NBL-D138). Motif privé
  `populations_detruites`, publié seulement s’il n’est pas nul, cumulé avec la bombe (NBL-D99), la cargaison
  (NBL-D116) et les tirs (NBL-D150). Le Robotron garde 2 points par humain tué (NBL-D84). Les autres classes restent
  refusées à l’instantané de ces profils (R9 de l’inventaire).
- **Classe** : arbitrage de règle ; correction d’un écart connu dans des profils jamais ouverts en partie réelle.
- **Exemple chiffré** : P (Empereur) émigre 2 robots de P0 vers E0, neutre, 4 humains : 4 humains tués, P prend E0
  avec 1 robot et perd 4 points (avant : 0). M (Empereur) émigre 3 robots vers N (8 humains) : −8 ; un Antiquaire de
  même ; un Robotron : +16.
- **Sources R02** : § VI.1 p. 27 et § VI.3 p. 28 : « Il perd un point par population (convertie ou non convertie)
  détruite » ; § VIII.1 p. 46 : « Les populations et robots déchargés par les flottes sont comptées comme des
  populations émigrées » ; § IV.2 p. 14 : « l’émigration de robots est traitée comme une attaque de robots ». Robots
  émigrés et déchargés sont une seule et même arrivée : l’écart de NBL-D142 n’a pas d’appui dans le texte.
- **Lecture écartée** : garder NBL-D94 (aucun point hors Robotron pour des robots émigrés), qui rend le même massacre
  gratuit ou coûteux selon que les robots arrivent par émigration ou par déchargement.
- **Politique de version (NBL-D55, précédent NBL-D114 / NBL-D154)** : correction sur place ; aucun des quatre profils
  n’a été ouvert en partie réelle. Tours qui changent : ceux où des robots émigrés d’un Empereur ou d’un Antiquaire
  tuent des humains (score seulement : mondes, flottes, évènements et issues inchangés). Format publié identique
  (motif existant, désormais publié aussi dans `robotron-emigration/1`, comme dans les profils suivants).
- **Point de reprise** (`_valid_result_robot_cargo`, profils dotés de la cargaison de robots) : le −1 est recalculé
  depuis tous les `populations_tuees` du poids 5 de l’Empereur et de l’Antiquaire ; l’ancien score (sans ce −1) et un
  montant faux sont refusés. Dans `robotron-emigration/1` et `robotron-bombe/1`, le score n’est pas recalculé par le
  point de reprise (niveau existant).
- **Mesures** : voir [Lot Q — bloc A](../archives/parite-depot-resolution.md#lot-q--bloc-a).
- **Lien** : `tests/regles/test_lot_q.py` (`EmigratedRobotKillsTests`), `tests/regles/test_robotron_cargaison.py`,
  `tests/regles/test_robotron_emigration.py`, `tests/regles/test_robotron_bombe.py` (oracles des fuzz ajustés).

## NBL-D220 — Lot Q (Q4) : points du Robotron d’une perte commune dans `robotron-destructions/1` (acceptée le 19 décembre 2026)

- **Périmètre** : `robotron-destructions/1` (R1), score du Robotron (`vaisseaux_detruits`). Prolonge NBL-D68 et
  NBL-D69 à ce profil.
- **Règle** : depuis P8, la base de R1 résout les tirs concentrés (D11) et les tirs sur protections. Comme dans
  `robotron-combat/1`, la perte commune d’une flotte sous plusieurs tirs est répartie entre les tireurs au prorata de
  la puissance exacte (`split_grouped_loss`, NBL-D60), et chaque Robotron gagne 2 points par vaisseau de sa part ; les
  VI et VP qu’il détruit comptent comme vaisseaux. Trace interne `destruction_du_robotron` par part non nulle.
- **Classe** : arbitrage de règle (lacune de score) ; correction dans un profil jamais ouvert en partie réelle.
- **Exemple chiffré** : R et S, Robotrons, 6 VC d’ATT 1 chacun (puissance 300), tirent sur FE (20 VC) : 6 VC
  détruits, parts 3 et 3, +6 points chacun (avant : 0, la perte commune n’avait pas de tireur).
- **Sources R02** : § VI.5 p. 31 : « 2 points par vaisseau détruit » ; § VIII.1 p. 47 : les tirs d’un même poids sont
  simultanés et leurs dégâts appliqués ensemble. Une destruction collective est aussi une destruction du Robotron.
- **Lecture écartée** : ne compter que les tirs isolés (NBL-D67, rédigé quand la base n’avait pas de tir concentré) ;
  attribuer toute la perte à chaque tireur (NBL-D68 l’écarte déjà).
- **Politique de version** : correction sur place (`robotron-destructions/1` n’est proposé par aucun lanceur). Tours
  qui changent : ceux où un Robotron participe à un tir concentré qui détruit (ou détruit des VI ou VP) ; seuls le
  motif et le total du Robotron changent, puis le total des tours suivants. Format publié identique.
- **Point de reprise** : inchangé ; le motif `vaisseaux_detruits` n’est pas recalculé (niveau existant, R1 et R2).
- **Mesures** : générateur du fuzz à plusieurs tours de `test_robotron_destructions` (outil hors dépôt
  `/tmp/q/tools/diff_r1.py`, graine 20261213, 1 000 galaxies, 3 996 tours résolus des deux côtés) : 3 909 tours
  identiques, 25 changent de motif (tous avec un tir concentré auquel participe un Robotron, sur 36 tours à tir
  concentré), 62 tours suivants ne changent que par le total reporté ; aucun monde, flotte, évènement publié ou issue
  ne change, aucun refus ne change.
- **Lien** : `tests/regles/test_lot_q.py` (`RobotronSharedLossTests`), `tests/regles/test_robotron_destructions.py`.

## NBL-D221 — Lot Q (Q5) : « T x R I » de l’ancien propriétaire d’un monde pris au poids 5 (acceptée le 19 décembre 2026)

- **Périmètre** : poids 6 de `resolution.resolve` (profils dotés de la transformation de robots et du déchargement de
  robots d’autrui : `robotron-cargaison/1`, `robotron-tirs/1`). Clôt la limite laissée par NBL-D154.
- **Règle** : si, au poids 6, le monde d’un « M_m T x R I » n’appartient plus à l’auteur de l’ordre (pris au poids 5
  par les robots déchargés d’un autre joueur) et garde assez de robots, la transformation ne s’exécute pas : issue non
  appliquée, motif existant `possession_requise`, sans évènement ni industrie. Ordre des contrôles : d’abord
  `robots_insuffisants_au_poids_6` (NBL-D154, inchangé), puis la possession.
- **Classe** : correction d’un comportement erroné dans des profils jamais ouverts en partie réelle.
- **Exemple chiffré** : M0, monde robotisé de M (20 robots, 10 industries), « DP : J » ; J y décharge 33 robots et
  prend M0 avec 13 robots ; M avait déposé « M0 T 12 R I » : refusé, `possession_requise` ; J garde 13 robots et M0
  10 industries (avant : les 12 robots de J devenaient 1 industrie, J gardait 1 robot).
- **Sources R02** : § VIII.1 p. 46 : la résolution des conflits de l’émigration précède le poids 6 et « Un monde
  capturé par émigration est immédiatement disponible pour les ordres qui suivent » ; § VI.5.1 p. 32 : « les Robots du
  Monde m se Transforment » ; § VIII.1 : « Les robots appartiennent au propriétaire du monde ». Un ordre ne dispose
  pas des robots d’un autre joueur.
- **Lecture écartée** : exécuter l’ordre sur les robots du nouveau propriétaire (comportement de `main`).
- **Politique de version (NBL-D55, précédent NBL-D154)** : correction sur place ; seuls changent les tours où le cas se
  produit. Format publié identique (motif existant). Dépôt inchangé (information cachée : cargaison et ordres
  d’autrui).
- **Point de reprise** (`checkpoint._valid_result_robot_transforms`, nouveau, tous profils) : chaque « T x R I » dont
  l’issue est au poids 6 est recalculé depuis le cadre « 5 » (somme demandée contre la population, puis propriétaire) ;
  une issue appliquée, un motif faux ou un évènement du poids 6 ajouté ou retiré sont refusés. Le contrôle couvre
  aussi NBL-D154, jusque-là non recalculé.
- **Mesures** : voir [Lot Q — bloc A](../archives/parite-depot-resolution.md#lot-q--bloc-a).
- **Lien** : `tests/regles/test_lot_q.py` (`TransformOnTakenWorldTests`), `tests/regles/test_robotron_cargaison.py`
  (`WeightSixTests`).

## NBL-D222 — Lot Q (Q6) : attaque de robots dont tous les VC à transformer sont détruits (acceptée le 19 décembre 2026)

- **Périmètre** : poids 14 (`resolution._resolve_robot_attacks`), profils dotés de l’attaque de robots
  (`robotron_attack_supported` : `robotron-attaque/1` à `robotron-tirs/1`, `cargaison-populations/1` à `/3`). Clôt la
  limite de NBL-D198.
- **Règle** : une attaque de robots qui ne lance aucun robot parce que tous ses VC à transformer sont détruits par les
  tirs du même poids (NBL-D85), alors que la flotte garde des vaisseaux, est sans effet : une seule issue, non
  appliquée, au poids 14 et au nom du joueur, motif existant `vc_d_attaque_insuffisants` (« Pas assez de VC sur la
  flotte à la phase 14 : deux robots par VC ») ; aucun évènement `attaque_robots`, aucun conflit sur le monde. Une
  flotte vidée garde `flotte_vide` (NBL-D198) ; une attaque qui lance au moins 2 robots est inchangée.
- **Classe** : correction de publication (issue appliquée sans effet) dans des profils jamais ouverts en partie
  réelle.
- **Exemple chiffré** : FJ (2 VC, 4 VT), « FJ T 4 R » ; FE (3 VC) tire sur FJ et détruit ses 2 VC : 0 robot, issue
  non appliquée `vc_d_attaque_insuffisants` (avant : appliquée, `attaque_robots` de 0).
- **Sources R02** : § VI.5.1 p. 32 : « ce sont les vaisseaux qui devaient se transformer en robots qui seront
  détruits en premier » ; « il est donc possible que le nombre de robots largués sur le monde soit inférieur à celui
  indiqué » ; § VIII.1 p. 47. Un ordre qui ne largue rien n’a pas été exécuté ; le motif nomme la cause.
- **Lecture écartée** : garder l’issue appliquée à 0 robot (comportement de `main`), ou `flotte_vide` (la flotte n’est
  pas vide).
- **Politique de version (NBL-D55, précédent NBL-D114 / NBL-D154 / NBL-D198)** : correction sur place ; seuls
  changent l’issue et l’évènement de l’attaque concernée. Format publié identique : le motif existe déjà (code du
  dépôt et du moteur, libellé du brouillon). Le registre des forces de NBL-D201 ne compte plus une force nulle (elle
  ne changeait pas le conflit).
- **Point de reprise** (`_valid_result_robot_attacks`) : sans robot et flotte non vide, une seule issue non appliquée
  `vc_d_attaque_insuffisants`, sans `attaque_robots` ; l’ancienne publication (appliquée, 0 robot), `flotte_vide` et
  un motif retiré sont refusés.
- **Mesures** : voir [Lot Q — bloc A](../archives/parite-depot-resolution.md#lot-q--bloc-a).
- **Lien** : `tests/regles/test_tours_combines.py` (`test_transformed_vc_all_lost_fleet_left_is_refused_with_a_reason`).

## NBL-D223 — Lot Q : volet règle de Q16, Q19, Q21 et Q22 (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D436, NBL-D483.**

Règles tranchées pour les blocs moteur suivants ; aucun code dans le bloc A, les levées restent en place.

- **Q16, humains arrivés sur un monde devenu robotisé** (`emigration_vers_monde_robotise_hors_tranche`) : les
  populations émigrées (ou déchargées) qui arrivent sur un monde robotisé affrontent ses robots comme une attaque :
  1 robot tue 4 populations, 4 populations tuent 1 robot, arrondis inférieurs (NBL-D82). S’il reste des robots, le
  monde reste robotisé à son propriétaire ; s’il reste des humains, le monde reste à son propriétaire (§ IV.2 : « il ne
  sera pas capturé, il restera à son ancien propriétaire »), avec ces humains, et quitte l’ensemble robotisé ; s’il
  ne reste rien, il devient neutre et vide (NBL-D83). Points : humains tués comptés au propriétaire des robots
  (Robotron +2, Empereur et Antiquaire −1, NBL-D219) ; robots détruits sans point (NBL-D84). Sources : R02 § V.3
  p. 24 (déchargement, remarques) : « Il en va de même si des populations humaines sont déchargées sur un monde robotisé » ;
  § VIII.1 p. 46 ; § IV.2 p. 14 ; § VI.5.1 p. 31.
- **Q19, bombe et attaque de robots de deux joueurs sur un même monde, bombes concurrentes** : la bombe est un acte de
  combat appliqué avec les dégâts du poids 14 ; les conflits des attaques de robots viennent après (§ VIII.1 p. 47 :
  « Résolution des combats », puis « Résolution des conflits issus des attaques de robots »). Les robots lancés
  arrivent donc sur le monde rasé (sans population ni robots) et le prennent comme un monde vide (§ VII.4, robots
  survivants) ; la limite de population nulle s’applique ensuite (surpopulation à l’initialisation suivante). Deux
  bombes sur un même monde : chacune est larguée (points ou pénalité par bombe, § VI.5 et § VII.1.4) ; les
  destructions, comptées une fois, se partagent à parts égales entre les largueurs (parties entières puis restes dans
  l’ordre des flottes, comme `split_grouped_loss` à puissances égales).
- **Q21, embuscade par plusieurs flottes** : sur un même monde traversé, toutes les flottes qui embusquent (d’un ou
  plusieurs joueurs) tirent ensemble sur la flotte traversante comme un tir concentré (D11 : puissances additionnées,
  CAtt doublé, un seul arrondi), avec parts de NBL-D60 pour les points ; sur plusieurs mondes traversés, les embuscades
  se suivent dans l’ordre du trajet, chacune sur la flotte laissée par la précédente ; une flotte vidée s’arrête au
  monde de l’embuscade (NBL-D167). Sources : § VII.1.5 p. 40 (« Si beaucoup de vaisseaux font une embuscade, les dégâts
  risquent d’être énormes »), § VII.1.2 (tir concentré).
- **Q22, protections d’un monde traversé** : les VI et VP d’un monde embusquent les flottes qui le traversent, comme
  des vaisseaux en guerre (§ VII.1.5 p. 40 : « tous les vaisseaux s’y trouvant, VI, VP, VC et VT reçoivent l’ordre de
  laisser passer » ; exemple « Les VI du monde 463 ont fait une embuscade »), sauf `Z m` ou `Z` de leur propriétaire,
  alliance déclarée par celui-ci envers le joueur traversant, ou ordre exclusif des protections au même tour (tir ou
  tir conditionnel des VI ou VP). Les protections construites au poids 3 du même tour embusquent (NBL-D210). Le dépôt
  ne peut pas les prévoir quand elles ne sont pas publiées (information cachée, NBL-D70).
- **Politique de version** : sans effet tant que le code n’existe pas ; chaque bloc moteur appliquera sa règle sur
  place, mesurée contre `main`.

## NBL-D234 — Lot Q, bloc C (Q14) : robots de plusieurs joueurs arrivés sur un monde possédé ou robotisé, conflit A4 au poids 5 (acceptée le 19 décembre 2026)

- **Périmètre** : résolution du poids 5 (`resolution._resolve_robot_emigrations`, `_robot_meetings`, `_unload_robots`,
  `_check_orders`), profils de l’émigration de robots (`robotron-emigration/1` et successeurs : `robotron-bombe/1`,
  `cargaison-populations/1` à `/3`, `robotron-cargaison/1`, `robotron-tirs/1`). Le dépôt n’est pas touché (un lot ne
  contient que les ordres d’un joueur ; il refuse toujours robots et populations d’un même joueur vers un même monde).
- **Règle** : les règles du lot J (NBL-D203, NBL-D204) valent sur **tout** monde, pas seulement sur un monde neutre.
  Robots de plusieurs joueurs (émigrés « E x R » ou déchargés « D x R », additionnés par joueur) arrivés sur un monde
  possédé ou robotisé : ils s’affrontent selon le conflit A4 des attaques concurrentes (`_concurrent_robot_attacks`,
  NBL-D201), joué au poids 5. Sur un monde robotisé, ses robots (avec ceux construits au poids 3 du même tour, qui
  arrivent au poids 5, § VIII.1 p. 46) sont la force de son propriétaire, additionnée à ses robots arrivés : le
  vainqueur garde la différence et prend le monde avec ses protections ; sans vainqueur, le monde devient neutre et
  vide (`monde_vide_apres_dechargement_de_robots` ou `monde_vide_apres_emigration_de_robots`, selon que des robots y
  ont été déchargés). Sur un monde humain, les survivants du vainqueur attaquent ensuite **toute** sa population
  (`_robot_assault`, 1 robot tue 4 populations, 4 populations tuent 1 robot). Robots et populations d’autres joueurs
  arrivés sur un monde possédé : les populations arrivent d’abord et le monde reste à son propriétaire (§ IV.2 p. 14),
  puis les robots attaquent toute la population (NBL-D204). Points : NBL-D84, NBL-D142 et NBL-D219 inchangés (le
  vainqueur qui a déchargé des robots sur ce monde porte −1 par population tuée s’il est Empereur ou Antiquaire).
- **Classe** : information cachée entre joueurs (NBL-D70, NBL-D93) devenue résolue :
  `emigrations_robots_concurrentes_hors_tranche` et `emigration_robots_et_populations_hors_tranche` sur un monde
  possédé ou robotisé. Restent levés : un même joueur qui envoie robots et populations vers un même monde (refusé au
  dépôt), des convertis arrivés avec des robots (Q15, NBL-D235).
- **Exemples** (`tests/regles/test_lot_q_robots.py`, `Q14OwnedWorldTests`) : M0, robotisé de M (10 robots) ; M y décharge 2
  robots, P (déchargeur déclaré) 3 : M garde 12 − 3 = 9. M0 à 2 robots, M 2, P 9 : P garde 5 et prend M0 ; P 4 :
  égalité, M0 neutre et vide. E0 (Empereur, 10 habitants), J décharge 6 robots, K 2 : J garde 4, tue les 10 habitants,
  perd 2 robots, prend E0 avec 2 robots (20 points).
- **Sources R02** : § IV.2 p. 15 (« l’émigration de robots est traitée comme une attaque de robots sur le monde où ils
  arrivent ») ; § VI.5.1 p. 32 (attaque d’un monde robotisé d’autrui : « celui qui a le plus de robots l’emporte, tout
  simplement » ; le vainqueur garde la différence) ; § VII.4 p. 44 (capture si toute la population est tuée et qu’un
  robot survit) ; § VIII.1 p. 46 (un seul bilan par monde des populations et robots émigrés ; robots construits
  arrivés au poids 5). Voisines : NBL-D201 (même conflit au poids 14), NBL-D203, NBL-D204.
- **Lectures écartées** : (a) arrivées l’une après l’autre : dépend de l’ordre, écartée par NBL-D201 et NBL-D203 ;
  (b) robots du monde hors du conflit (seuls les arrivants s’affrontent, puis le vainqueur attaque le monde) : R02
  traite l’émigration comme une attaque, et l’attaque d’un monde robotisé oppose ses robots aux robots largués.
- **Politique de version (NBL-D55)** : correction sur place ; ne joue que sur un monde où le tour levait. Paramètres
  nouveaux facultatifs (`neutral`, `built` de `_resolve_robot_emigrations` ; `phase`, `emptied` de
  `_concurrent_robot_attacks`). Types d’évènements existants ; format publié identique. NBL-D114 non utilisée.

## NBL-D235 — Lot Q, bloc C (Q15) : convertis arrivés avec des robots, règle seulement (acceptée le 19 décembre 2026 ; codée par NBL-D334 le 23 décembre 2026)

- **Règle** : les convertis sont des populations (§ IV.2 p. 15 : « Il est possible d’émigrer tous les types de
  populations, aussi bien des populations normales que des convertis ou des robots ») ; arrivés au même tour que des
  robots d’autres joueurs, ils arrivent d’abord avec les autres populations (NBL-D204), puis les robots attaquent toute
  la population ; les pertes se partagent entre non-convertis et convertis au prorata, avec l’arrondi de NBL-D53
  (`split_cargo_loss`, demi-unité aux non-convertis), comme les pertes de populations des tirs (NBL-D179) ; un
  converti tué par des robots d’un autre joueur est un martyr (NBL-D180).
- **Non codé (limite assumée)** : aucun profil n’admet à la fois l’émigration de robots et les convertis (chaîne du
  Robotron sans Missionnaire, chaîne du Missionnaire sans robots ; `Q15ConvertsTests.test_no_profile_has_both_converts_and_robots`) :
  le cas est inatteignable. `_robot_meetings` lève toujours `emigration_robots_et_populations_hors_tranche` si des
  convertis arrivent (`test_converts_with_robots_still_raise`). Le code viendra avec un profil qui combine les deux
  classes (profil 7 classes).

## NBL-D236 — Lot Q, bloc C (Q16) : humains arrivés sur un monde robotisé (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D348.**

- **Règle** : celle de NBL-D223. Code : `resolution._humans_on_robots`, appelé au poids 5 après les arrivées
  d’humains (émigrés « E x N/P ») sur un monde robotisé, avant les robots arrivés (Q14) : les humains de tous les
  émigrants s’additionnent ; les robots du monde (avec ceux construits au poids 3, publiés
  `arrivee_robots_construits`) les affrontent : 1 robot tue 4 humains, 4 humains tuent 1 robot. Évènements existants
  `populations_tuees` puis `robots_detruits` du poids 5 (monde, propriétaire des robots, sans cible). Robots restants :
  le monde reste robotisé ; humains restants : il reste à son propriétaire, avec ces humains, quitte l’ensemble
  robotisé (contrôle de surpopulation à l’arrivée comme une émigration ordinaire) ; rien : neutre et vide. Points :
  +2 par humain tué au Robotron, −1 à l’Empereur et à l’Antiquaire (NBL-D219). Un « M T x R I » du poids 6 sur un monde
  qui n’est plus robotisé n’est pas appliqué (`robots_insuffisants_au_poids_6`).
- **Classe** : `emigration_vers_monde_robotise_hors_tranche`, première levée « lot seul » du Robotron (monde vu non
  robotisé, devenu robotisé), devenue résolue dans les profils de l’émigration de robots (R6 et suivants). Le dépôt
  refuse toujours une émigration vers un monde que le rapport montre robotisé (NBL-D76).
- **Limites** : (a) profils R3 à R5 (`robotron-robots/1`, `robotron-construction/1`, `robotron-attaque/1`) : la levée
  demeure ; leur point de reprise n’a pas de rejeu du poids 5 pour les robots (il faudrait l’ajouter avec un contrôle de
  l’ensemble robotisé de ces profils) ; (b) mine robotisée (main-d’œuvre et compteurs de NBL-D76, D08, D13 non
  tranchés) : la levée demeure ; (c) déchargement d’humains « D x N » sur un monde robotisé
  (`dechargement_sur_monde_robotise_hors_tranche`) : inchangé.
- **Exemples** (`Q16HumansOnRobotsTests`) : 8 humains de E contre 10 robots de M sur M0 : 8 tués, 2 robots détruits,
  M0 reste robotisé à M avec 8 robots, +16 pour M ; mêmes humains contre des robots d’un Empereur P : −6. 9 humains
  contre 2 robots : M0 reste à M avec 1 humain, hors des robotisés ; 8 contre 2 : neutre et vide.
- **Politique de version (NBL-D55)** : correction sur place ; ne joue que sur un tour qui levait. Paramètres
  facultatifs ; aucun type d’évènement nouveau. NBL-D114 non utilisée.

## NBL-D237 — Lot Q, bloc C (Q17) : attaques concurrentes sur un monde touché, sans condition (acceptée le 19 décembre 2026)

- **Décision** : la condition de NBL-D201 (`robot_clash_disturbed`) ne fait plus lever la résolution. Le conflit A4
  des attaques concurrentes (et l’attaque seule) se joue sur le monde **tel qu’il est au moment du conflit** :
  propriétaire, population et robotisation après le poids 5 (robots construits arrivés, émigrations, déchargements,
  captures) et après les tirs du poids 14 sur ses populations (« Résolution des conflits issus des attaques de robots »
  après tous les actes du poids 14, § VIII.1 p. 47). Code : `resolution._robot_attack_conflict` (partagé avec le point
  de reprise) ; `robot_clash_disturbed` reste comme diagnostic, la résolution ne l’appelle plus.
- **Justification** : la condition protégeait le point de reprise, qui lisait la force du propriétaire à l’instantané ;
  le point de reprise recalcule désormais l’état du moment (NBL-D240), la condition n’a plus d’objet. R02 ne donne
  aucune exception pour un monde modifié plus tôt dans le tour.
- **Exemple** (`Q17DisturbedWorldTests`) : M construit 4 robots sur M0 (10 + 4 au poids 5), J en lance 20, K 4 : J
  garde 20 − 18 = 2 et prend M0. Avant : `attaques_robots_concurrentes_hors_tranche`.
- **Politique de version (NBL-D55)** : ne joue que sur un tour qui levait ; ailleurs, même calcul et même ordre.

## NBL-D238 — Lot Q, bloc C (Q18) : flotte vidée de ses VT après la transformation de tous ses VC (acceptée le 19 décembre 2026)

- **Décision** : la flotte lance ses robots (les VC transformés le sont « simultanément » aux tirs, § VI.5.1 p. 31)
  et reste vide (`flotte_vide` de son issue, NBL-D202) ; `attaque_robots_flotte_videe_hors_tranche` n’est plus levée
  par `_resolve_robot_attacks`. Le point de reprise admet `flotte_vide` avec des robots lancés si la flotte a perdu
  tous ses VT et si ses vaisseaux restants avant les pertes de VT sont exactement les VC transformés.
- **Atteignabilité** : aucune. R02 § VI.5.1 p. 31 : « ce sont les vaisseaux qui devaient se transformer en robots qui
  seront détruits en premier » ; la résolution détruit les VC avant les VT (`duel._damage_for_strength`) : une flotte
  dont les VT sont détruits a d’abord perdu tous ses VC, donc ne lance aucun robot. Le cas n’est atteint qu’en appel
  direct (`Q18EmptiedFleetTests`), aucune mesure ne le rencontre.

## NBL-D239 — Lot Q, bloc C (Q19) : bombe puis robots ; bombes concurrentes (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D483.**

- **Règle** : celle de NBL-D223. Code : `_check_orders` ne lève plus `bombes_concurrentes_hors_tranche`, ni
  `bombe_et_attaque_robots_hors_tranche` pour la bombe d’un joueur et l’attaque d’un autre (NBL-D101 : un même joueur
  lève toujours, refusé au dépôt). Les conflits des attaques de robots d’un monde bombé au même tour sont différés
  (`_resolve_robot_attacks(…, deferred=…)`, facultatif) et joués après `_resolve_bombs`
  (`_resolve_deferred_attacks`) sur le monde rasé : les robots survivants le prennent (`capture_robots`, limite de
  population 0, surpopulation au tour suivant). Bombes de plusieurs joueurs : chaque bombe est larguée et compte
  (`bombes_larguees`) ; `monde_bombe` une fois, au nom du joueur de la première flotte (ordre des identifiants) ; les
  destructions (populations, robots, industries, protections, MP) se partagent à parts égales entre les flottes
  (`bomb_shares` : `split_grouped_loss` à puissances égales, parties entières puis restes dans l’ordre des flottes),
  additionnées par joueur ; un groupe d’évènements `*_par_bombe` par joueur, de sa part ; points (Robotron +2,
  Empereur et Antiquaire −1) sur sa part.
- **Exemples** (`Q19BombTests`) : M bombe E0 (10 habitants), K y lance 8 robots : `monde_bombe` puis `capture_robots`
  de K, E0 à K avec 8 robots, limite 0. E0 (10 habitants, 5 VP, 3 industries, 20 MP) bombé par FK (K) et FM (M) :
  5 / 5 habitants, 3 / 2 VP, 2 / 1 industries, 10 / 10 MP ; 200 points de bombe chacun.
- **Politique de version (NBL-D55)** : un seul joueur sur le monde : chemin inchangé. Types d’évènements existants
  (plusieurs groupes `*_par_bombe` sur un même monde) ; format publié identique. NBL-D114 non utilisée.

## NBL-D266 — Lot Q, correction de la revue : robots construits au même tour contre un seul « D x R » (acceptée le 19 décembre 2026)

- **Question** : des robots construits au poids 3 (« M_m C x R ») par le propriétaire d’un monde robotisé que prend
  un seul « D x R » ne combattaient pas, puis étaient remis au NOUVEAU propriétaire (`arrivee_robots_construits`
  après le conflit) ; NBL-D234 ne les comptait dans la force du propriétaire qu’à partir de deux attaquants. Exemple de
  la revue : P (Robotron) construit 5 robots sur P0 (10 robots), M y décharge 11 robots : P0 passait à M avec 6 robots.
- **Lecture de R02** (§ VIII.1 p. 46, étape 5) : « Les robots qui ont été construits en 3. sont également comptés
  comme étant émigrés » ; « Résolution des conflits issus de l’émigration : pour chaque monde on regarde le nombre de
  populations/robots qui ont été émigrés et qui les a émigrés. L’éventuel nouveau propriétaire du monde est
  déterminé. » Les robots construits sont donc des arrivées du propriétaire, comptées dans le conflit, quel que soit
  le nombre d’attaquants.
- **Décision** (recommandation de la revue, retenue) : `resolution._resolve_robot_emigrations` ajoute les robots
  construits au monde robotisé avant le conflit d’un seul joueur qui y décharge des robots
  (`arrivee_robots_construits` publiée avant `robots_detruits`), comme NBL-D234 le fait pour plusieurs. Exemple : P
  garde P0 avec 15 − 11 = 4 robots. Sans construction, rien ne change.
- **Profils touchés** : ceux du déchargement de robots, `robotron-cargaison/1` et `robotron-tirs/1`, aucun
  lançable (`examples/` et lanceur : v1, v6, v7, trésors et MP seulement). C’est NBL-D114 qui s’applique (profils
  jamais ouverts en partie réelle, modifiés sur place), pas NBL-D55 (le profil ne levait pas : il donnait une autre
  issue).
- **Point de reprise** : `_valid_robot_emigration_clashes` rejoue aussi un monde robotisé d’un autre propriétaire où
  un seul joueur décharge des robots (robots construits compris) : propriétaire, population et bloc d’évènements
  exacts. Contrefaçons refusées : robots construits remis après le conflit (ancienne issue), robots construits
  oubliés, monde laissé à l’attaquant, pertes changées, arrivée des robots construits retirée.
- **Dépôt** : NBL-D265 compte ces robots dans la force du propriétaire.
- **Mesure** : reprises exactes inchangées (voir NBL-D267) ; aucun écart dans `gardes_mesure tout 11 60`.
- **Lien** : `tests/regles/test_lot_q_robots.py`, `BuiltRobotsDefendTests`.

## NBL-D271 — Lot S1, PC4 : embuscades du Robotron et du Missionnaire (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : règle ordinaire de l’embuscade pour toutes les classes (NBL-D71 levée dans
  `complet/1`). Points : Robotron +2 par vaisseau détruit (NBL-D67, part de NBL-D243) ; Missionnaire −1 par vaisseau
  détruit (NBL-D59, part de NBL-D60), +2 contre la cible de son Jihad (NBL-D64). L’embuscade est un combat (§ VI.4
  p. 29 : « en combat »).
- **Contrôle R02** : § VII.1.5 pp. 39–40 (aucune classe exclue de l’embuscade) ; § VI.4 p. 29 ; § VI.5 p. 31.
  Aucune contradiction.
- **État** : à réaliser au bloc 5 (lot S1-b). Dans `complet/1`, `fleet_ambush_supported` est déjà vrai : les flottes
  de toutes les classes embusquent dès S1-a ; les points de l’embuscade suivent le barème du bloc 6.

## NBL-D334 — Lot S2, bloc 1 : robots contre une population qui compte des convertis (acceptée le 23 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- **Remplace** NBL-D314 ; code la règle de NBL-D235 (Q15).
- **Sources** : R02 § VI.5.1 pp. 31–32 (un robot tue quatre populations, quatre populations tuent un robot), § IV.2 p. 15
  (« tous les types de populations »), § VII.4 p. 44, § VI.4 p. 29 (2 points par martyr, « sauf s'ils sont tués par la
  cible de son Jihad »), § VIII.1 pp. 46–47 ; I1, I2, I5 ; PC10, PC12, PC14 ; NBL-D53, NBL-D82, NBL-D204, NBL-D236.
- **Décision** (`complet/1` seulement) : une attaque de robots, des robots émigrés ou déchargés et les robots d'un monde
  où arrivent des humains affrontent toute la population, convertis compris.
  - Convertis tués : part au prorata de la population avant les tués, demi-unité aux non-convertis (NBL-D53).
  - Plusieurs Foi présentes avant la conversion : partage aux plus forts restes ; à égalité, la Foi qui a le plus de
    convertis, puis l'ordre des joueurs. PC14 est un choix du projet, pas une règle attestée.
  - Chaque converti tué par un autre joueur est un martyr (+2 à sa Foi), sauf si ce joueur est la cible du Jihad de cette
    Foi. Les robots d'un Missionnaire qui tuent ses propres convertis ne font pas de martyrs.
  - Points du propriétaire des robots : barème unique (`destruction_scores`). Les robots d'un Missionnaire lui coûtent
    1 point par population, ou lui en rapportent 2 si elle est à la cible de son Jihad (PC12).
- **Moteur** : `faith_death_events` donne les évènements `convertis_tues_par_robots` (monde, auteur, Foi) et
  `martyrs_robots` (monde, Foi, auteur) ; `_apply_faith_deaths` les applique après chaque étape qui tue. Les convertis
  arrivés rejoignent le registre avant l'étape des robots. `_robot_meetings` les admet.
- **Reste levé** : un même joueur qui envoie robots et populations sur un monde (PC20). Le dépôt refuse aussi ses robots
  avec ses propres « D x C » ou « D x P » sur ce monde.
- **Reprise** (`checkpoint._FaithWalk`) : la population humaine est suivie depuis le cadre précédent, les morts et les
  martyrs attendus sont recalculés à la fin de chaque étape et comparés aux évènements, à leur place. Les convertis partis
  vers un trou noir sont recalculés du lot gelé : plus aucun monde n'est « incertain » dans ce profil. Le tour n'est pas
  recalculé.
- **Générateur** : l'excuse `hidden_mission` est retirée, sans objet. Oracle `oracle_foi`, option `--foi` (rencontres
  dirigées), contrefaçons `foi:*`.
- **Limite** : les humains arrivés sur un monde robotisé sont tués sans victime désignée (émigrants mêlés, NBL-D236,
  NBL-D282). Les robots d'un Missionnaire y perdent donc 1 point par population, même si elle vient de la cible du Jihad.
- **Tests** : `tests/regles/test_partie_complete_foi_robots.py`.

## NBL-D336 — Lot S2, bloc 1 : bombe sur un monde où vivent des convertis (acceptée le 23 décembre 2026)

- **Remplace** NBL-D290.
- **Sources** : R02 § VII.1.4 p. 39 (« Toute vie qui s'y trouvait est entièrement et instantanément tuée »), § VI.4 p. 29
  (martyrs, Jihad) ; I6, I7 ; PC6, PC10 ; NBL-D98, NBL-D99, NBL-D239, NBL-D274.
- **Décision** (`complet/1` seulement) : la bombe tue tous les convertis du monde. Entre plusieurs largueurs, les convertis
  se partagent à parts égales entre les flottes, comme les autres destructions (NBL-D239), puis entre Foi (NBL-D334).
  Chaque part tuée par un autre joueur que le Missionnaire fait des martyrs, sauf si ce joueur est la cible de son Jihad.
  Les points du largueur ne changent pas : barème unique et NBL-D274.
- **Ordre** : tirs, bombes, puis attaques de robots qui attendaient la bombe (NBL-D239). Les robots ne trouvent plus de
  converti.
- **Moteur et reprise** : mêmes fonctions que NBL-D334, évènements `convertis_tues_par_bombe` et `martyrs_bombe`.
- **Dépôt** : le refus `convertis_au_dela_de_la_population` est retiré de la garde. La levée de même nom reste dans le
  moteur comme contrôle de cohérence à la mise au point.
- **Tests** : `tests/regles/test_partie_complete_bombes.py`.

## NBL-D337 — Lot S2, bloc 1 : bombe sur une mine (acceptée le 23 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

> **Amendée dans `complet/1` par NBL-D388.**

- **Sources** : R02 § VII.1.4 p. 39 (population, industries, VI, VP et limite de population disparaissent, « le monde
  devient forcément neutre ») ; I26, PC18 pour la seule bombe ; NBL-D98, NBL-D101, NBL-D106.
- **Décision** (`complet/1` seulement) : la bombe se largue sur une mine comme sur un autre monde. Le monde devient neutre
  comme une mine neutralisée : son compteur de possession disparaît, ses MP sont détruits (NBL-D98). La capacité minière
  demeure, car R02 ne la cite pas parmi ce qui disparaît ; c'est un choix du projet (PC18). Le nom demeure (NBL-D333).
- **Suite** : un monde sans population ne se prend pas au poids 15, même sous une flotte en guerre. La mine bombée reste
  neutre tant qu'elle n'est pas repeuplée.
- **Reprise** (`checkpoint._valid_complete_capacity`) : la capacité de chaque monde ne change dans aucun cadre avant la
  mise au point ; elle y gagne la seule `augmentation_capacite_miniere` publiée.
- **Limite antérieure, mesurée** : le compteur de possession d'une mine (`possession_turns`), falsifié dans les cadres,
  passe la reprise ; seule la vérification par rejeu le voit (NBL-D331).
- **Dépôt et brouillon** : `bombe_mine_hors_tranche` ne s'applique plus à ce profil ; le brouillon propose l'ordre et
  rappelle les trois règles (mine, martyrs, Jihad).
- **Reste levé** : tirs sur le monde, robots et cargaisons de populations sur une mine (PC18) ; bombe et attaque de robots
  du même joueur sur un même monde (PC20).
- **Tests** : `tests/regles/test_partie_complete_bombes.py`.

## NBL-D350 — Robots chez autrui, flotte entière en robots ou en bombe (acceptée le 24 décembre 2026)

> **Amendée par NBL-D464** dans `complet/1`, le 26 décembre 2026.

- **Sources** : R02 § IV.2 p. 15 et § VII.4 p. 44 (robots émigrés « traités comme une attaque de robots ») ; § VI.5.1
  pp. 31-32 ; § VII.1.4 p. 39 (bombe portée par « une flotte vide (sans vaisseaux) »).
- **Décision** (`complet/1`) : des robots émigrent vers le monde d'un autre joueur, ou vers son propre monde humain, et y
  attaquent. Une flotte peut se transformer en entier en robots, ou garder sa seule bombe après l'avoir payée de 25 VC ;
  vide, elle suit l'étape de capture (NBL-D15).
- **MP à bord** : ce qui ne tient plus est perdu, comme au sondage (NBL-D10) ; choix du projet.
- **Remplace** pour ce profil la partie hors tranche de NBL-D93, D96 et D102, et NBL-D313.
- **Tests** : `tests/regles/test_regles_neutre_mines_robots.py`, `test_partie_complete_revue.BombMevaTests`.

## NBL-D353 — Un largage de bombe est une agression (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.1.3 p. 39 cite le tir et l'attaque de robots. FAQ I05 : « Seul le tir direct, une attaque de robots ou
  un largage de bombe […] est considéré comme une agression » ; J02 dit de même. La FAQ (2003) suit R02 (2002) et le précise.
- **Décision** (`complet/1`) : larguer une bombe sur le monde d'un joueur déclenche ses tirs conditionnels contre l'auteur, et ceux
  de qui l'a déclaré allié. La bombe tombe quand même (NBL-D97).
- **Remplace** pour ce profil l'interprétation A7. **Tests** : `tests/regles/test_regles_faq_marchand.py`.

## NBL-D388 — La bombe rase la capacité minière (acceptée le 24 décembre 2026)

- **Décision** : la capacité minière d'un monde bombé tombe à 0 (118 cas sur 118), avec l'avance due aux MEVA.
- **Amende** NBL-D337.

## NBL-D389 — Construire des robots sur son monde humain (acceptée le 24 décembre 2026)

- **Sources** : R02 § VI.5.1 pp. 31–32 et § VIII.1 p. 46 (« comptés comme étant émigrés ») ; 12 ordres de l'original.
- **Décision** : le Robotron construit des robots sur son monde humain. Ils attaquent sa population au poids 5, après les autres arrivées, comme
  des robots déchargés (NBL-D138, arrondis de NBL-D82). S'il en reste, le monde est robotisé et garde son propriétaire. L'aperçu prévient.
  Transformer des robots demande toujours un monde robotisé.
- **Amende** NBL-D77.

## NBL-D397 — Un reste de une à trois populations détruit aussi un robot (acceptée le 24 décembre 2026)

- **Source** : attaques isolées des archives, population non multiple de 4 : 34 attaques sur 34, 4 arrivées de robots sur 4 et 8 arrivées de populations sur 9 sont arrondies vers le haut. 15 habitants attaqués par 8 robots laissent 4 robots. R02 § VI.5.1 donne le taux sans l'arrondi.
- **Décision** : P populations détruisent min(R, ⌈P/4⌉) robots, à l'attaque, à l'émigration et au déchargement, et quand des populations arrivent sur un monde robotisé. Les robots tuent toujours min(P, 4R) populations. Si R = ⌈P/4⌉, le monde est vidé et devient neutre.
- **Exception** : des robots construits sur son propre monde humain (NBL-D389), sans autre arrivée de robots, gardent l'arrondi inférieur (2 cas sur 2 : 5 habitants et 3 robots laissent 2 robots ; 1 et 1 laissent 1).
- **Dépôt** : une prise par robots n'est tenue pour certaine que si 4 (R − 1) ≥ P.
- **Amende** NBL-D82.

## NBL-D401 — Des humains déchargés sur un monde robotisé combattent les robots (acceptée le 24 décembre 2026)

- **Source** : R02 § V.3 p. 24 (« Il en va de même si des populations humaines sont déchargées sur un monde robotisé ») ; 10 ordres exécutés par l'original.
- **Décision** : les humains déchargés rejoignent les émigrés vers ce monde et suivent NBL-D236, avec l'arrondi de NBL-D397. Il faut toujours posséder le monde ou être déclaré déchargeur.
- **Écart connu, laissé de côté** : 4 cas où le propriétaire transforme tous ses robots puis décharge des humains le même tour. L'original n'extrait rien ce tour-là, nous extrayons selon la capacité.
- **Résout** l'interaction I29 (PC22).

## NBL-D441 — Robots tués par une flotte, passagers perdus (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : un robot détruit par le tir d'une flotte compte comme un vaisseau. Ce qui meurt à bord d'une flotte ne rapporte et ne coûte rien, à aucune classe.
- **Remplace** : étend NBL-D354.
- **Tests** : `tests/regles/test_partie_complete_bareme.py`.

## NBL-D465 — Morts de l'attaque des robots (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : au poids 5, chaque Robotron ne compte que les habitants tués par ses propres robots.
- **Tests** : `tests/aides/partie_complete_mesure.py` (oracle des points).
