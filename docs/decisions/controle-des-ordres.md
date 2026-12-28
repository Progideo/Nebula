# Contrôle des ordres avant envoi

Ce que le site refuse ou signale quand un joueur prépare ses ordres. [Toutes les décisions](README.md).

## NBL-D70 — Garde du dépôt de `robotron-combat/1` (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D339.**

Dans `robotron-combat/1`, un lot accepté au dépôt (`GameTurns.submit`) ne doit
jamais faire lever seul la résolution, ni à son tour ni aux tours suivants sans
ordre. Seules restent admises les levées dues à une information cachée au
dépôt (ordres des autres joueurs, monde non observé) et celles de la base sans
aucun ordre. Après l’aperçu, une garde (`combat_guard`) refuse, pour chaque
joueur du profil (Robotron, Empereur, Antiquaire), à partir de son rapport
publié, de sa fiche (niveaux, crédits dont `att_credit` et `dep_credit`, CAR,
rôle : données propres, que le dépôt tire de l’instantané) et de son lot, au
pire cas pour ce qu’il ignore :

- `tir_destruction_complete_hors_tranche` : ses tirs directs ou conditionnels
  sur une flotte qui pourraient la vider (formule de NBL-D63 sans le +4 :
  flottes du même auteur additionnées, constructions et transferts vers la
  flotte tireuse comptés comme des VC, recherche ATT du lot acquise, DEF publié
  de la cible sinon 1 — aucun DEF étranger n’est publié ici, les renseignements
  militaires (`ali_intelligence_supported`) n’étant pas actifs dans ce profil —,
  coefficient 70 des VT s’il est plus fort, cargaison
  pleine, sans fuite) ; `combat_flotte_vide_hors_tranche` pour une cible vide ;
- `repartition_protections_mixtes_hors_tranche` : un tir sur des protections
  mixtes qui pourrait ne pas les détruire toutes (DEF publié, sinon 12) ;
- `blocage_industriel_variable_hors_tranche`, `emigration_et_blocage_hors_tranche`,
  `budget_sous_blocage_hors_tranche` : un ordre qui changerait le relevé IV.7
  d’un monde industriel possédé où une flotte non possédée par son propriétaire
  est ou arrive (flotte étrangère supposée en guerre et en VC) : départ, arrivée,
  tir, transfert, sondage, construction, industrie, plafond, émigration, entrée
  en guerre sur un monde sans protections ; une dépense qui dépasserait le
  budget bloqué au pire cas (population ramenée au plafond) ;
- `blocage_industriel_minier_hors_tranche` (code de la base) : la mise en guerre
  d’une flotte qui a ou reçoit des VC sur une mine industrielle d’un autre
  joueur, protégée ou non ; les autres chemins vers le même état (VC versés à
  une flotte en guerre, arrivée en guerre) tombent sous le blocage ci-dessus ;
- `deplacement_flotte_videe_hors_tranche` : le départ (`MOVE`, `ROUTE`) d’une
  flotte que le lot vide (sondages du poids 2, transferts du poids 11) : la base
  la laisse sur son orbite comme enveloppe vide ; la garde la compte sur place ;
- `capture_en_orbite_hors_tranche` : un ordre qui pourrait rendre l’étape de
  capture non qualifiée (enveloppe vide attribuée à un autre camp ou disputée,
  mine neutralisée, monde industriel ou mine industrielle pris), l’auteur étant
  propriétaire d’un monde neutre où arrivent ses émigrants (poids 5) ; une
  flotte étrangère compte tous ses vaisseaux comme des VC, même si sa
  composition est publiée (`DetailedFleet` ne sert qu’au blocage). Hypothèses
  parcourues : attitude de chaque autre joueur présent (chaque partie d’entre
  eux en guerre, les autres en paix) ; population publiée, ou ramenée au
  plafond par les pertes d’ouverture (un monde vidé redevient neutre, et un
  monde propre perdu ne reçoit ni ne cède plus de protections) ; aux tours
  suivants sans ordre, population d’arrivée ramenée au plafond. Une flotte dont
  le trajet revient à son monde de départ (A → B → A) y compte à la capture.
  La prise d’un monde ordinaire neutre et industriel n’est refusée que si une
  flotte étrangère est publiée sur l’orbite. Le contrôle est incrémental (troisième
  revue) : sous une hypothèse où la même orbite sans le lot (flottes propres
  publiées, même ouverture, mêmes attitudes) lève déjà, le lot n’est pas
  refusé pour cette hypothèse ; ailleurs, il l’est s’il lève, ou si l’issue
  signalée (possession avant et après, enveloppes) diffère de celle sans le
  lot. Ce jumeau n’existe pas pour les tours suivants quand le lot change la
  population du monde (tirages différents) ;
- `interaction_en_trajet_hors_tranche` : un trajet par un monde observé ce tour
  où se trouve une flotte d’un autre joueur ou des protections étrangères, ou
  des protections d’un monde propre que l’ouverture peut vider et rendre
  neutre (plafond inférieur à la population, minimum nul) ;
- `arrivee_en_guerre_monde_non_observe_hors_tranche` : l’arrivée d’une flotte
  en guerre non vide dans un monde que l’auteur n’observe pas ce tour (une flotte
  en paix peut explorer) ;
- `main_d_oeuvre_miniere_hors_tranche` : une dépense, une industrie construite
  ou transformée, ou une émigration sur sa propre mine qui pourrait changer la
  main-d’œuvre de la mine ou des industries, à ce tour ou au suivant (D13 n’est
  pas dans la base) ; condition suffisante : industries (celles du lot
  comprises), extraction maximale, ouvriers et migrants tiennent dans la
  population, sans la croissance ; et une émigration vers la mine observée d’un
  autre joueur dont la population publiée ne couvre pas industries et extraction
  maximale (ses arrivants comptent comme migrants), ou vers une mine neutre et
  industrielle observée que ses émigrants prendraient et dont la population au
  pire (plafond), arrivants compris, ne couvre pas industries et extraction
  maximale (le tour suivant sans ordre lèverait
  `industrie_et_main_d_oeuvre_miniere_hors_tranche`) ;
- sous les codes mêmes de la base, que le dépôt annonce ainsi :
  `up_au_dela_du_plafond` (recherche au-delà du plafond d’une technologie,
  calculée par `allocate_research` sur le niveau et le crédit de la fiche),
  `niveau_ali_hors_tranche` (ALI au-delà de 1),
  `quantite_chargement_mp_hors_tranche` (chargement explicite au-delà des MP
  publiées moins les dépenses du lot sur le monde — constructions, recherche,
  plafond, émigration, industries au coût de la classe —, ou de la place au plus
  bas), `conflit_chargement_mp_hors_tranche` (plus d’un chargement du même
  joueur sur un monde), `quantite_dechargement_mp_hors_tranche` (déchargement
  explicite au-delà de la cargaison laissée par un sondage, D10),
  `surpopulation_et_mine_hors_tranche` et `surpopulation_a_l_arrivee`
  (émigration vers un monde observé, propre, neutre ou d’un autre joueur,
  au-delà du plafond d’une mine, ou du plafond plus 10 ; population publiée
  comptée entière, car au pire aucun excédentaire ne meurt à l’ouverture, moins
  les départs du lot et plus l’agrandissement du lot sur un monde propre),
  `budget_de_production_insuffisant` (dépenses d’un monde propre en
  surpopulation au-delà du budget garanti après les pertes d’ouverture
  maximales : industries, plafond et MP), `dep_insuffisant` (trajet plus long
  que le DEP atteint après la recherche DEP du lot, calculé par `_allocate` sur
  le niveau et le crédit de la fiche ; l’aperçu ne l’admet que sous condition),
  `protection_de_monde_neutre_hors_tranche` (VC versés aux VI ou VP d’un monde
  propre de plafond nul que l’ouverture peut vider et rendre neutre avant le
  poids 11), `tir_protections_ou_orbite_invalide` (tir sur les protections d’un
  monde d’autrui que l’ouverture peut vider et rendre neutre : l’aperçu, qui lit
  le propriétaire publié, l’admet).

Mesures sur les vrais rapports publiés, après la seconde revue (générateur
`fuzz_state`/`fuzz_orders` de `tests/regles/test_robotron_combat.py`, élargi : jusqu’à
quatre ordres par flotte et trois par monde, DEP 3 à 7 avec crédit et trajets
jusqu’à DEP + 2, mondes possédés en surpopulation, mines possédées protégées) :
graines 4 à 12, 400 parties chacune, 5 841 lots acceptés, résolus seuls puis
suivis de deux tours sans ordre, 0 levée hors monde non observé ; graines 1 à
10 du générateur indépendant du réviseur (`fuzz2.py`, 500 parties chacune,
trois tours sans ordre), 18 404 lots acceptés, 0 levée d’un lot seul hors monde
non observé. Hors de ces tirages, rien n’est promis.

Après la troisième revue (trajet aller-retour oublié à la capture, mondes de
plafond insuffisant qui redeviennent neutres à l’ouverture, prise d’un monde
neutre industriel refusée sans témoin, contrôle de capture non incrémental),
trois générateurs, code final : générateur de mi-partie du réviseur
(`tests/aides/robotron_mi_partie.py`, repris de `gen3.py` : vraie galaxie, 5 à 10
tours d’amorce scriptés, puis 5 tours d’ordres tirés du seul rapport publié),
graines 11 à 40, 250 parties chacune : 146 520 lots acceptés, résolus seuls puis
suivis de trois tours sans ordre, 0 levée d’un lot seul hors monde non observé
(2 149 levées par un monde non observé ou un trou noir, dont une reconnue par le
lot réduit) ; `fuzz2.py`, graines 1 à 10, 500 parties chacune : 18 975 lots
acceptés, 0 levée d’un lot seul hors monde non observé, et ses 20 arrêts d’un
tour sans ordre lèvent aussi dans la même partie, mêmes tirages, sans aucun lot ;
recette (`run_fuzz`), graines 4 à 20, 200 parties chacune : 5 266 lots acceptés,
0 levée d’un lot seul hors monde non observé, 4 119 tours sans ordre tous résolus.
En cours de lot, le générateur de mi-partie a trouvé deux familles de plus,
corrigées : émigrants qui prennent une mine neutre industrielle trop peu peuplée
(`industrie_et_main_d_oeuvre_miniere_hors_tranche` au tour suivant) et
protections d’un monde propre perdu à l’ouverture, que le lot ne peut plus
retirer (`enveloppe_protection_neutre_hors_tranche`) ; une première version du
contrôle incrémental, qui ne parcourait que deux attitudes communes à toutes les
flottes étrangères, laissait passer une capture disputée par un seul autre
joueur en guerre (`neutralisation_miniere_hors_tranche`) : chaque autre joueur
a désormais son attitude. La capture ne dépend des attitudes que par le camp
armé (aucun autre joueur en guerre, un joueur précis, ou au moins deux) : la
garde parcourt les parties d’au plus deux autres joueurs, en O(k²), et non les
2^k parties, qui coûtaient 11 s de dépôt à 18 joueurs étrangers sur une orbite
(revue finale : résultat identique à l’énumération complète sur 27 000 lots,
0,8 s à 100 joueurs). La suite n’en joue qu’un échantillon (graine 12,
8 parties, `MidGameFuzzTests`), pour tenir le module sous 15 s.

La revue finale (générateur `gen4.py` : six joueurs, arènes de capture de 3 à
6 joueurs, mondes neutres peuplés, industriels ou de plafond bas ; graines 11
à 16, 40 894 lots acceptés, rejoués seuls sur la réalisation réelle, un second
tirage et deux réalisations cachées perturbées, puis trois tours sans ordre) a
trouvé une dernière famille, d’un seul ordre : la conversion de VI en industrie
sur un monde propre que l’ouverture peut vider (population 1, plafond 0) lève
`industrie_monde_non_possede`, même si des émigrants du lot le reprennent au
poids 5 (`capture_et_industrie_hors_tranche`). La garde la refuse sous
`industrie_monde_non_possede` quand `min(population, plafond)` moins les départs
du lot est nul ; avec ce correctif, graines 21 à 23 (700 parties chacune),
12 631 lots acceptés, 0 levée d’un lot seul. Cette garde a été retirée :
l'ordre se juge désormais au poids 7 (NBL-D507). Les chiffres `fuzz2.py` ci-dessus
sont pris avec les arguments `<graine> 500 4 2`.

Coût pour le joueur sur ce générateur (graines 4 à 12, ordres soumis, refus de
la garde au premier ou au second dépôt — la garde ne tourne que sur un lot que
l’aperçu accepte) : tirs directs 49 %, conditionnels 48 %, déplacements 44 %,
tirs sur protections 32 %, sondages 30 %, transferts de VC 28 %, trajets 8 %.
Ces taux, plus forts que ceux du générateur précédent (une action par flotte :
33, 32, 25, 16, 10 et 9 %), viennent surtout des lots plus chargés : un seul
ordre qui touche un monde bloqué refuse tous ceux du lot qui le touchent.
Taux de la recette, graines 4 à 20, après la troisième revue : tirs directs
50 %, conditionnels 49 %, déplacements 44 %, tirs sur protections 31 %,
sondages 30 %, transferts de VC 29 %, trajets 8 %. Deux sources de refus
collatéral demeurent (M2 et M3 de la troisième revue) : sur un monde jugé à
risque (blocage, capture), tous les ordres du lot qui touchent ce monde sont
refusés, même ceux qui n’y changent rien ; un tir conditionnel est jugé comme
un tir direct, alors qu’il ne part que si la cible tire, ce qui dépend des
ordres d’autrui. Le contrôle incrémental ne soulage que la capture. Le
générateur de mi-partie, où l’aperçu refuse d’abord la plupart des lots tirés,
compte (tous dépôts, un ordre redéposé compté à chaque dépôt) 7 % de refus de la
garde pour les tirs directs et conditionnels, 4 % pour les déplacements, 8 %
pour les trajets et les émigrations, 17 % pour les chargements de MP. Un
Robotron d’ATT 10 ne tire que sur une flotte plus de 2,4 fois plus grande que
la sienne ; une flotte en guerre n’entre pas dans un monde voisin non observé
(contournement : la mettre en paix et la déplacer dans le même lot). Ce coût
est temporaire : chaque refus tombera avec le lot qui qualifiera la situation
dans la base.

La base peut aussi lever sans aucun ordre, par la seule croissance de la
population d’une mine (`industrie_et_main_d_oeuvre_miniere_hors_tranche`) ; la
recette écarte les départs qui lèvent sans ordre, ne mesure un tour avec ordres
que si la base le résout sans aucun lot, et n’admet une levée d’un tour sans
ordre que si la même partie, sans aucun lot, lève aussi. Dans `fuzz2.py`, les
13 arrêts d’un tour sans ordre (graines 1 à 10) sont tous de ce type : la même
partie sans aucun lot lève aussi ; après la troisième revue, 20 arrêts, tous de
ce type, vérifiés avec les mêmes tirages.

La garde ne lit dans l’instantané que la fiche de l’auteur (données propres) ;
elle ne lit ni l’état des mondes et des flottes, ni les rapports des autres
joueurs. Comme la garde du Jihad (NBL-D63) avec `att_credit`, elle révèle au
joueur une part de son propre crédit de recherche, non publié : un refus
`up_au_dela_du_plafond` ou `dep_insuffisant`, puis une acceptation avec plus
d’UP, lui en donnent un encadrement. Ce crédit lui appartient ; aucune donnée
d’un autre joueur ne passe par la garde. Ce que l’auteur ne peut pas prévoir
reste une limite de la base : ordres des autres joueurs (tirs concentrés de
plusieurs joueurs sur une flotte ou des protections, fuite de la cible,
transferts du poids 11, constructions de protections, protections retirées
avant un tir, trajets croisés) et état d’un monde non observé où entre une
flotte en paix ou des émigrants. Les autres profils ne changent pas.

Léo (M, Robotron, 6 VC d’ATT 1) est en orbite d’E0 avec FE (3 VC de Maxtor).
« FM * FE » : dans la base, le dépôt l’accepte et la résolution lève
`combat_flotte_detruite_hors_tranche` (3 touches, toute la flotte) ; le tour
entier est bloqué. Ici, le dépôt le refuse (`tir_destruction_complete_hors_tranche`)
et Léo peut redéposer ; sur FE de 7 VC (pire cas 6 pertes), le tir est accepté
et rapporte 6 points. Lecture alternative : garder la limite de la base à la
résolution (comme R1, M3 à M6), ou ne garder que les ordres du Robotron ; un
tir d’Empereur qui vide une flotte bloquerait alors aussi le tour du Robotron.

R02 ne connaît pas ces limites : elles viennent de la base `mines-conventions/1`
(NBL-D07 à D11). La garde ne change aucune règle ; elle déplace un refus
inévitable de la résolution, où il bloque le tour de tous, au dépôt, où l’auteur
peut corriger. Le pire cas reprend la lecture de NBL-D63. Recommandation retenue
selon la consigne du propriétaire du projet du 13 décembre 2026 (invariant exigé
pour ce profil).
Voir [le Robotron](../archives/robotron.md#r2--profil-robotron-combat1).

## NBL-D104 — Coût des industries de la classe du joueur au dépôt (acceptée le 13 décembre 2026)

Périmètre : `GameTurns.submit`, tous les profils où « M_m C x I » ou « VI M_m C x I » est
raccordé. Le dépôt passe à `knowledge.validate` la classe du joueur, lue dans sa fiche
de l’instantané (`own_role`). Quand le rapport publié ne joint pas de classe aux détails
du monde (rapport du tour zéro, ou classe Pirate et Explorateur, absentes de
`INDUSTRY_COST_ROLES`), le contrôle du coût des industries prend le coût exact de cette
classe (`industrial_plan`, le barème de la résolution) au lieu du plus bas de l’Empereur
et de l’Antiquaire. Les codes ne changent pas : `vi_de_conversion_insuffisants`,
`budget_connu_insuffisant`, `vi_connus_insuffisants`. L’aperçu, qui ne lit que le
rapport, garde la condition `cout_classe_non_publie` et le bas de la fourchette ; aucun
format publié ne change et la résolution n’est pas touchée. *Depuis le lot Q, bloc E (NBL-D257), l’aperçu du
brouillon lit aussi la classe et la CAR de la fiche.*

R02 § IV.5 p. 20 : une industrie coûte 4 UP ou 4 VI à l’Empereur, 5 UP et 5 VI au
Missionnaire, 5 UP et 6 VI aux autres classes. Un Robotron de `robotron-combat/1` dont
le monde de départ a 2 VI dépose au tour 1 « M_m C 2 VI » et « VI M_m C 1 I » : 4 VI au
poids 7, assez pour un Empereur, pas pour lui. Avant NBL-D104, le lot était accepté
(seule la condition `cout_classe_non_publie`), puis le tour gelé levait
`vi_de_conversion_insuffisants` ; il est désormais refusé au dépôt. Le même lot avec
4 VI au départ (6 au poids 7) est accepté et résolu (0 VI, 11 industries), comme celui
d’un Empereur à 2 VI. Avec un budget de 8 UP, « M_m C 2 I » coûte 10 UP au Robotron :
refusé au dépôt (`budget_connu_insuffisant`) au lieu de `budget_de_production_insuffisant`
à la résolution.

La classe est une donnée propre du joueur, déjà connue de lui ; elle ne révèle rien
d’autre (NBL-D70 lit la même fiche pour la garde du Robotron). Le contrôle est celui que
le dépôt applique depuis le tour 2 à toute classe publiée, sur les mêmes stocks
(VI publiés, constructions et transformations du poids 3, sondes du poids 2) : un lot
nouvellement refusé par `vi_de_conversion_insuffisants` ou `budget_connu_insuffisant` lève
à la résolution ; un lot refusé par `vi_connus_insuffisants` (VI vers une flotte après une
conversion) contient un ordre que la résolution refuserait (`vi_insuffisants`), comme dès
le tour 2 quand la classe est publiée (mesure de
[la parité dépôt-résolution](../archives/parite-depot-resolution.md#nbl-d104--coût-de-la-classe-au-dépôt)).

Lectures écartées :

- **Publier `own_role` dès le rapport du tour zéro** : nouveau format du rapport de
  départ, rapports déjà publiés différents de ceux d’une partie rejouée ;
- **Contrôle dans la seule garde du Robotron** (`deposit_guard`) : laisse l’Antiquaire, le
  Marchand, le Missionnaire et le Pirate lever au tour gelé, et double un contrôle que
  `validate` sait déjà faire ;
- **Le plus haut coût des classes** quand le rapport se tait : refuserait des lots
  valides d’un Empereur.

Politique de version de NBL-D55 (correction sur place des refus du moteur) : aucun
profil n’est créé ni renommé, aucun tour déjà résolu ne change (les ordres acceptés sont
conservés tels quels par les points de reprise, sans nouveau contrôle). Limites : le
brouillon web reste plus permissif que le dépôt au tour 1 (il annonce la condition
`cout_classe_non_publie`).

La même classe propre fixe deux autres contrôles du dépôt qui ne lisaient que le rapport.
Le plafond de recherche DEP prenait celui de l’Empereur (10 UP par niveau) quand la classe
n’était pas lue : au Marchand du tour 1 (8 UP) et au Pirate de tout tour (9 UP, sa classe
n’entre pas dans le barème des industries). Au DEP 5, 19 UP passaient le dépôt (plafond 20)
et levaient `up_au_dela_du_plafond` au tour gelé (plafond 18 du Pirate) ; la revue en a
mesuré 55 sur 14 303 lots. Ils sont désormais refusés au dépôt. Les transformations en VT
réservées au Marchand étaient refusées au tour 1 (`transformation_vt_non_autorisee`) alors
que la résolution les accepte : elles sont désormais admises.

## NBL-D156 — Lot P6 : trajet par un monde protégé ou occupé connu, refusé au dépôt (acceptée le 14 décembre 2026)

Lot P6 de la parité. Périmètre : tout profil où « F_f T M_a M_b … » est raccordé (`trajet-ordinaire/1` et ses
successeurs), au dépôt (`knowledge.validate`, donc aussi l’aperçu). La résolution n’est pas touchée.

Un trajet est refusé au dépôt, avec le code de la résolution `interaction_en_trajet_hors_tranche`, quand un monde
traversé (ni le départ, ni l’arrivée) est observé au tour par l’auteur et que :

- ce monde n’est pas à l’auteur et porte des VI ou des VP publiés, sauf si l’auteur tire sur ses protections depuis
  ce monde dans le même lot (exception sans portée pratique : un tel lot lève déjà `traversee_monde_vise_hors_tranche`,
  limite antérieure à P6), ou s’il s’agit d’un monde neutre où il émigre ou décharge des populations (il peut le
  prendre au poids 5) ;
- ou, dans un profil sans embuscade (`fleet_ambush_supported` faux), une flotte d’un autre camp, neutre compris, y
  est publiée.

Le contrôle porte sur l’état de la flotte au déplacement du poids 14, après les tirs. Le refus ne vaut que si la
flotte reste non vide au plus bas : VC et VT publiés moins ses sondages et transferts sortants (une MEVA du poids 12
qui vide la flotte n’est pas déduite : refus excessif connu, `explorateur-meva/1`, profil non lançable) ; constructions et apports propres ne comptent que dans les profils sans posture de guerre, où aucun
blocage ne peut retirer de budget. Une flotte vidée par son propre lot reste en orbite sans lever.

R02 § VIII.1 p. 47 place les déplacements au poids 14 ; `transit_outside_slice` et `plan_fleet_ambushes` lèvent
pour toute traversée d’un monde protégé d’autrui, et `transit_outside_slice` pour toute flotte d’un autre camp sur un
monde traversé. Les VI, VP et flottes publiés d’un monde observé sont ceux de l’ouverture du tour ; une flotte n’est
jamais retirée de l’état avant le poids 14 (une flotte détruite reste une enveloppe).

Restent une information cachée, sans refus : les trajets d’autres joueurs qui croisent celui de l’auteur (649 des
651 levées restantes de ce code sur 15 000 galaxies), un monde traversé que l’auteur n’observe pas ce tour, et, avec l’embuscade, une
flotte d’un autre camp, dont la posture et les ordres ne sont pas publiés.

Pire cas assumé, non mesuré par le fuzz : le refus suppose que le propriétaire du monde traversé n’en retire pas
toutes les protections avant le poids 14, qu’aucun tiers ne les détruit, et, dans les profils de l’annulation
d’embuscade (`annulation-embuscade/1`, `pilote-ordinaire/5` et successeurs, dont v6, v7 et `rapport-chargements-mp/1`),
que le propriétaire ne déclare pas « Z m » sur ce monde. Une traversée concertée avec ce propriétaire (« Z m » au
même tour) est donc refusée alors qu’elle se résoudrait : l’auteur passe par deux déplacements « F_f M_a ». Sans le
refus, le propriétaire qui ne déclare pas « Z m » fait échouer le tour gelé de tous les joueurs.

Lecture écartée : accepter le trajet avec une simple condition là où « Z m » existe. Le cas sans déclaration, le
plus fréquent, laisserait, pour 1 000 galaxies, 52, 49 et 58 levées d’un lot seul
(traversée d’un monde protégé d’autrui) dans v6, v7 et `rapport-chargements-mp/1`.

*Relâché en partie par le lot Q, bloc E* : traversée d’un monde protégé d’un autre joueur non neutre et flotte publiée
vide dans les profils des trajets croisés (NBL-D251), MEVA déduite avant le trajet (NBL-D256) ; monde propre protégé
que l’ouverture peut vider désormais refusé (NBL-D251).

## NBL-D157 — Lot P6 : chargement de MP borné par la place et le stock connus, CAR de la fiche (acceptée le 14 décembre 2026)

Périmètre : tout profil où « F_f C x MP » est raccordé, au dépôt. La résolution n’est pas touchée. `validate` reçoit
la CAR de la fiche du joueur (`own_car`), que `GameTurns.submit` lit comme la classe (NBL-D104) ; c’est une donnée
propre du joueur, que la garde du Robotron (NBL-D70) et le lot C2 (NBL-D117) lisent déjà.

« F_f C x MP » avec une quantité explicite est refusé (`quantite_chargement_mp_hors_tranche`) quand x dépasse, au
poids 13 :

- la place libre au plus haut : VC et VT après les constructions, sondages et transferts du lot (apports propres
  comptés, apports d’autres joueurs ignorés), CAR de la fiche, moins la cargaison au plus bas (troncature D10 d’un
  sondage, MP et PC déchargées au poids 8, sauf si l’ordre est sans quantité) et les populations transportées (sauf
  si la flotte en décharge) ;
- dans les profils sans partage des chargements (`mp_contention_supported` faux), le stock du monde au plus haut :
  MP publiées, plus les MP que ses propres flottes y déchargent au poids 8, moins les UP que le lot y dépense
  (constructions, recherche, plafond, émigration, robots ; industries au plus bas coût de la classe). Aucune borne de
  stock quand une flotte d’un autre camp est publiée en orbite : elle peut y décharger.

Le refus ne vaut que sur un monde de l’auteur, observé, que l’ouverture ne peut pas vider (`lowest_population`) ;
ailleurs, la résolution peut refuser le chargement avant la quantité (`possession_requise`,
`autorisation_chargement_mp_requise`), sans lever. Si le lot investit en CAR, la place des VT n’est pas bornée.
Sans `own_car` (aperçu du brouillon), seule une flotte sans VT est bornée par la place.

R02 § VIII.1 p. 47 (MP au poids 13) ; `plan_mp` lève dès qu’une quantité explicite dépasse
`min(stock, place)` sans partage, ou la place avec partage. Une dépense acceptée ne peut que s’exécuter ou faire
lever tout le tour (`budget_de_production_insuffisant`, P7) : elle consomme donc ses MP avant le poids 13 dans tout
tour résolu. Depuis [NBL-D161](../archives/decisions-des-lots.md#nbl-d161--lot-p7--correction-sur-place-profils-couverts-acceptée-le-14-décembre-2026),
une dépense peut aussi être refusée sans lever (NBL-D160). La borne reste sûre, mais peut refuser à l’excès sur un
monde en surpopulation d’ouverture.

Pire cas assumé : des VC ou des VT reçus d’un autre joueur au poids 11 sont ignorés ; un chargement qui comptait sur
eux est refusé.

## NBL-D158 — Lot P6 : surpopulation certaine à l’arrivée, refusée au dépôt (acceptée le 14 décembre 2026)

Périmètre : tout profil où « M_m E x M_n » est raccordé, au dépôt. La résolution n’est pas touchée.

Le dépôt des profils de la population (`population_supported`) refusait déjà le dépassement certain sur son propre
monde et sur un monde neutre. Il refuse désormais aussi, avec le code de la résolution, une émigration vers un monde
observé au tour (hors monde robotisé) quand la population au poids 5 au plus bas, plus les émigrants du lot vers ce
monde, dépasse la place :

- **sans les règles de la surpopulation** (`trajet-ordinaire/1`, v1 et les profils antérieurs à
  `plafond-population/1`) : toute arrivée au-delà du plafond lève (`surpopulation_a_l_arrivee`). Sur son propre
  monde ou un monde neutre, la population au poids 5 est la population publiée moins ses propres départs ;
- **sur le monde d’un autre joueur**, dans tous ces profils : population publiée, moins les pertes d’ouverture au
  pire (profils de la population), moins tout ce que le budget publié du propriétaire, `min(industries, population,
  MP)`, lui permet de faire partir ou d’ajouter au plafond (le plafond seulement là où « M_m C x P », relèvement du plafond de population, est raccordé).
  La place est le plafond, plus 10 hors mine dans les profils de la population. Code
  `surpopulation_et_mine_hors_tranche` sur une mine de ces profils, `surpopulation_a_l_arrivee` sinon.

Ce refus remplace alors la condition `place_a_verifier_au_poids_5`. Les arrivées d’autres joueurs ne font qu’ajouter
des habitants. Restent une information cachée : un monde non observé au tour (la plupart des levées restantes) et le
monde d’un autre joueur dont le budget publié couvre l’excédent. Les pertes d’ouverture d’un monde surpeuplé restent
tirées au sort : la condition existante n’est pas changée.

R02 § IV.2 p. 15 et § VIII.1 p. 46 (émigration au poids 5, plafond relevé au poids 4) ; la résolution lève
`surpopulation_a_l_arrivee` hors des profils de la population ou au-delà de 10 excédentaires, et
`surpopulation_et_mine_hors_tranche` sur une mine. La règle de l’excédent d’arrivée (classe (c)) n’est pas dans ce lot.

## NBL-D252 — Lot Q, bloc E (Q33) : plafond de recherche d’après la fiche, hors garde (acceptée le 19 décembre 2026)

- **Question** : hors garde, `knowledge.validate` ne refusait que le plafond DEP, d’après le niveau publié ; ATT,
  DEF, RAD, CAR et ALI n’avaient qu’une condition, et la base lève `up_au_dela_du_plafond` (`research_turn._allocate`)
  quand le total investi dépasse la tranche (fuite).
- **Décision** : `GameTurns.submit` appelle, dans tout profil de `research_supported` hors garde (la garde le fait
  déjà), `deposit_guard.fiche_research_refusals` : la règle de la base (`_allocate`) sur la fiche du joueur (niveau
  et crédit), pour toutes les technologies raccordées ; et `dep_insuffisant` pour un trajet plus long que le DEP
  atteint après la recherche du lot (le contrôle de `validate` n’utilisait que le niveau publié, sans le crédit).
  Mêmes codes que la base. La recherche est supposée exécutée en entier : une dépense refusée au poids 1 ne peut que
  rendre le refus excessif.
- **Aperçu** : inchangé (il ne lit pas la fiche) ; ces refus n’apparaissent qu’au dépôt.
- **Lien** : `ResearchFicheTests`.

## NBL-D253 — Lot Q, bloc E (Q34, Q39) : ALI au-delà du niveau 1 refusé partout ; protections mixtes hors garde (acceptée le 19 décembre 2026)

- **Q34, question** : sans `ali_intelligence_supported`, la base lève `niveau_ali_hors_tranche` dès que la recherche
  porte l’ALI au-delà du niveau 1 (`research_turn.advance_research`) ; seule la garde le refusait au dépôt.
- **Options** : refuser partout ; ou rendre l’ALI au-delà de 1 sans effet. R02 § IV.3.6 p. 18 donne un effet à chaque
  niveau (défense au niveau 2, attaque au niveau 3, contre-espionnage à partir du niveau 4) : un niveau « sans effet »
  inventerait une règle et changerait la résolution (NBL-D55).
- **Décision** : refuser partout, au dépôt, avec le code de la base (`fiche_research_refusals`, NBL-D252). Fuite
  mesurée fermée : 4 lots acceptés levaient (`parite 11 400`), 3 avec le Pirate ; 0 après.
- **Q39, constat** : depuis P8 (NBL-D163, NBL-D168), tous les profils dotés du tir sur les protections ont
  `combat_fallback_supported` : la base répartit les VI et VP versés par le lot selon D12, sans lever
  (`repartition_protections_mixtes_hors_tranche` ne peut plus être levée dans ces profils). La limite « protections
  mixtes créées par le lot » est sans objet ; aucun code ne change. Test : `LotMadeMixedProtectionsTests` (lot qui
  verse des VI et des VP puis tire, résolu sur quatre tours sans levée).

## NBL-D254 — Lot Q, bloc E (Q29) : tirs concentrés sur les protections dans les profils lançables (acceptée le 19 décembre 2026)

- **Question** : depuis NBL-D168, la base additionne plusieurs tirs sur les protections d’un même monde dans tous
  les profils de `combat_fallback_supported` ; le dépôt ne les acceptait que dans les profils de la garde (NBL-D192).
- **Décision** : `tirs_concentres_protections_hors_tranche` n’est plus refusé que hors de `combat_fallback_supported`
  (`knowledge.concentrated_protection_fire_refused` ; aucun profil doté du tir aujourd’hui). Profils lançables
  concernés : v1, v6, v7, `rapport-chargements-mp/1`, `missionnaire-penalites/1` et antérieurs.
- **Différentiel des profils lançables** : un lot nouvellement accepté contient deux tirs sur les mêmes protections ;
  il était refusé, donc absent de toute partie jouée ; sa résolution est celle de NBL-D168, déjà en place.
- **Lien** : `ConcentratedProtectionFireTests` ; `test_depot_ordres_admis.ConcentratedProtectionFireTests` adapté.

## NBL-D257 — Lot Q, bloc E (Q36) : le brouillon web lit la classe et la CAR de la fiche (acceptée le 19 décembre 2026)

- **Question** : l’aperçu du brouillon, qui ne lisait que le rapport, gardait au tour 1 la condition
  `cout_classe_non_publie` et le bas de la fourchette du coût des industries (NBL-D104), et la place des VT sans la
  CAR (NBL-D157) : il acceptait un lot que le dépôt refusait.
- **Décision** : `PlayerTurn` porte `fiche_role` et `fiche_car` (fiche du joueur, données propres, dans tout
  profil ; `own_role` reste limité aux profils qui l’offraient) ; `knowledge.preview(own_role=, own_car=)` les passe à
  `validate`, comme le dépôt ; le brouillon (`draft_html.render_draft`, `draft_web`, `ecrans/web.py`, `ecrans/deposit_web.py`)
  les transmet. Aucun affichage nouveau.
- **Reste** : l’aperçu ne lit toujours pas le crédit de recherche (NBL-D252, NBL-D255) : ces refus n’apparaissent
  qu’au dépôt.
- **Lien** : `DraftFicheTests`.

## NBL-D258 — Lot Q, bloc E (Q30) : bombe impossible au poids 15, sans refus (acceptée le 19 décembre 2026)

- **Question** : la garde refusait `vc_de_bombe_insuffisants` (VC au pire cas sous 25) alors que la base, quand les VC
  manquent au poids 15, refuse la construction d’un motif d’issue (`vc_insuffisants_au_poids_15`), sans lever.
- **Décision** : quand même au plus haut (VC publiés et tous les apports propres du lot : constructions, transformations,
  transferts entrants ; sans aucun retrait) la flotte n’atteint pas 25 VC (`deposit_guard.bomb_build_idle`), l’ordre
  est sans effet et n’est plus refusé. Entre les deux bornes (VC au plus haut ≥ 25, au plus bas < 25), le refus demeure :
  la construction peut réussir et vider la flotte (`bombe_flotte_videe_hors_tranche`) ou partir chargée.
- **Lien** : `BombBuildTests`.

## NBL-D262 — Lot Q, bloc F (Q40) : le brouillon propose tous les ordres du moteur (acceptée le 19 décembre 2026)

- **Constat (inventaire)** : sept actions du moteur n’étaient pas admises par le brouillon (`drafts.DRAFT_ACTIONS`) et
  ne se déposaient qu’en ordres structurés : `SUPPRESS_AMBUSH` (« Z m », M10d), `DECLARE_JIHAD` (« J:j », M7),
  `EMIGRATE_CONVERTS` et `EMIGRATE_POPULATIONS` (« E x C », « E x P », M4), `UNLOAD_PC` (« F_f D (x) PC », M5),
  `FIRE_POPULATIONS` et `FIRE_INDUSTRIES` (« F_f * P », « F_f * I », R9). Quatre autres (« C x C », « D x C »,
  « C x P », « D x P », C5) étaient admises au formulaire sans jamais être proposées par `drafts.choices`. Les
  libellés de « Z m » et « J:j » manquaient, et six conditions de l’aperçu n’avaient pas de texte : un aperçu
  contenant « Z m », « J:j », « E x C » ou « E x P » échouait (`KeyError`).
- **Décision** : `drafts.choices` propose ces onze ordres d’après le seul rapport publié, avec les mêmes prédicats de
  profil que le dépôt (`action_supported`) : « E x C » (convertis publiés) et « E x P » depuis son monde non robotisé
  vers un monde lié ; « Z m » sur son propre monde ; « F_f D (x) PC » pour une flotte qui porte des MP, sur tout
  monde ordinaire (NBL-D56) ; « F_f * P » et « F_f * I » d’une flotte non vide en orbite du monde d’un autre
  joueur, vu au tour et non minier, et pour le Missionnaire seulement là où ses tirs sont admis (M6) ; la cargaison
  du lot C5 sur son propre monde ordinaire et humain (« C x C » au seul Missionnaire, ses propres convertis) ;
  « J:j » au Missionnaire, vers un joueur rencontré (NBL-D62). Ce sont des propositions : le serveur confronte
  chaque saisie aux choix (`draft_web._order`), puis `knowledge.validate` juge le lot, comme au dépôt
  (`GameTurns.submit`). Aucun ordre ne contourne le dépôt ; ni la résolution ni le format publié ne changent.
- **Ordres généraux** : `drafts.GENERAL_ORDERS` (déclarations directionnelles et Jihad) sont les seuls ordres sans
  monde ni flotte. Ils sont regroupés sous « Ordres généraux ». Règle du propriétaire pour la refonte : tous les
  autres ordres se créeront sur l’écran de la carte.
- **Rappel avant envoi** : « F_f D (x) PC » compte comme un ordre de flotte (`send_checks`).
- **Lien** : `tests/ecrans/test_inventaire_des_ordres.py` (`InventoryTests`).

## NBL-D263 — Lot Q, bloc F (Q41) : refus possible au poids 1 signalé par le brouillon (acceptée le 19 décembre 2026)

- **Question** : depuis P7 (NBL-D160), un ordre de production peut être refusé quand le budget du poids 1 (blocage
  par une flotte dont la posture est cachée, pertes de la surpopulation d’ouverture) tombe sous le budget publié.
  L’aperçu ne le disait pas.
- **Décision** : `knowledge.weight_one_exposure` calcule, dans les profils de `hidden_budget_supported`, le budget au
  pire de chaque monde propre : population au plus bas après l’ouverture (`population_supported`), puis blocage
  (`hidden_blockade_supported`) par toutes les flottes d’un autre camp publiées en orbite, supposées en guerre et non
  alliées (registre non publié) ; une flotte vue en total compte tous ses vaisseaux comme VC ; défense
  2 × VI + VP + VC propres en orbite (NBL-D07). Si les dépenses du lot dépassent ce budget sans dépasser le budget
  publié, il rejoue la règle de NBL-D160 (par phase, puis dans l’ordre de saisie du brouillon) et désigne les ordres
  refusés dans ce pire cas. Mêmes coûts que `production_claims`, avec le coût le plus haut des industries quand la
  classe n’est pas publiée.
- **Affichage** : condition `refus_possible_au_poids_1` sur ces ordres, dans la liste du brouillon (sans attendre
  l’aperçu), dans l’aperçu (avec le budget au pire par monde) et dans le rappel avant envoi. Le pire cas n’est
  qu’une possibilité : avec une flotte en paix ou alliée, rien n’est refusé. Le dépôt ne change pas
  (l’auteur ignore la posture adverse, lecture écartée de NBL-D160).
- **Contrôle** : sous une flotte réellement en guerre, les ordres signalés sont exactement ceux que la résolution
  refuse (`budget_du_poids_1_insuffisant`) dans les galaxies des recettes de P7.
- **Lien** : `WeightOneTests`, `DepositDialogTests`, `tests/browser/recette_lot_q_interface.test.cjs`.

## NBL-D264 — Lot Q, bloc F (Q42) : formulaire d’alliances du brouillon (acceptée le 19 décembre 2026)

- **Décision** : dans `alliances/1`, « A : j » et « E : j » forment un seul formulaire « Alliances » parmi les ordres
  généraux : choix de la déclaration (`action`) et du joueur connu dans le rapport (`cible`), aide sur la durée, la
  non-réciprocité et les effets (NBL-D170 à NBL-D178). La modification d’une déclaration réutilise ce formulaire,
  présélectionné. Le serveur traite la déclaration choisie comme toute action du brouillon (`draft_web._order`,
  puis `validate` : `declarations_contradictoires`, noms connus).
- **Limite** : le registre des alliances n’est pas publié (R5) : le brouillon ne montre pas les alliances en cours.
- **Maquette** : aucune. Selon la consigne du propriétaire du projet, l’interface reste fonctionnelle et sobre, dans
  le style du brouillon, en attendant la refonte de fin de projet ; la déclaration d’alliance, ordre général, pourra
  rester hors de l’écran de la carte.
- **Lien** : `AllianceFormTests`.

## NBL-D269 — Lot S1, PC2 : régime du dépôt de `complet/1` (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : la garde NBL-D70 et la politique de relâchement NBL-D250 valent sur tout
  `complet/1` : un lot accepté ne lève jamais seul (le lot, puis trois tours sans ordre). Seules restent admises les
  levées dues à une information cachée au dépôt.
- **État au lot S1-a** : `robotron_combat_supported` étant vrai, `GameTurns.submit` appelle déjà `combat_guard` pour
  chaque joueur de `complet/1`, quelle que soit sa classe ; la garde n’a été écrite que pour Robotron, Empereur et
  Antiquaire. Son extension aux sept classes est le bloc 7 (lot S1-c). Le générateur mesure les levées des lots
  seuls qu’elle laisse passer (NBL-D281).

## NBL-D379 — Ordre confirmé et jamais répété pour rien (acceptée le 24 décembre 2026)

- **Décision** : après un ajout, l'écran nomme l'ordre et reste au même endroit. Un ordre sans quantité identique à un ordre préparé
  (trésor, posture, déclaration, cadeau) n'est pas ajouté une seconde fois : l'écran dit qu'il est déjà dans la liste. Les ordres avec
  quantité s'additionnent toujours. « Émigrer » (E x N) devient « Émigrer des non-convertis » et E x P « Émigrer des populations,
  converties ou non ».
- **Tests** : `tests/ecrans/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D411 — Ordres préparés mais pas envoyés (acceptée le 25 décembre 2026)

- **Origine** : le propriétaire a clos un tour sans avoir envoyé ses ordres ; le rapport ne le disait pas.
- **Avant la clôture** : la carte prévient dès qu'un ordre est au brouillon sans envoi, ou que le brouillon a changé depuis l'envoi.
- **Après** : le compte rendu dit qu'aucun ordre n'avait été envoyé et liste les ordres restés au brouillon. L'envoi reste volontaire : un
  brouillon ne part jamais seul.
- **Tests** : `tests/ecrans/test_board_web.py`.
