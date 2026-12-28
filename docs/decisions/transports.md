# Chargements et transferts

MP, populations et vaisseaux à bord, marchés du Marchand. [Toutes les décisions](README.md).

## NBL-D10 — Surplus de cargaison après sondage (acceptée le 7 décembre 2026)

Au poids 2, après le sacrifice d'un VC pour sonder, perdre seulement la
quantité qui ne tient plus dans la flotte. Conserver la cargaison jusqu'à
sa nouvelle capacité, calculée avec le CAR en vigueur à cette phase.
Un nouveau VC construit ou un niveau de CAR atteint au poids 3 ne
récupère pas le surplus déjà perdu.

R02 §§ IV.3.5, V.1 et VIII.1, p. 18, 22 et 46, fixe la capacité et le
sacrifice du VC. Le sort du surplus est une convention du projet.

## NBL-D28 — Les chargements utilisent d’abord le stock non livré (acceptée le 7 décembre 2026)

> **Amendée dans `complet/1` par NBL-D399.**

Pour le score des marchands, les MP effectivement chargées au poids
13 sont d’abord imputées au stock qui restait sur le monde juste
avant les déchargements du poids 8. Seul le prélèvement qui dépasse
ce stock diminue les livraisons du tour éligibles au score. Le
prélèvement sur les livraisons est réparti entre tous les apports
effectifs du monde au prorata, en unités entières selon D05. Le
barème de 7 points et le plafond collectif s’appliquent ensuite aux
seules livraisons nettes des marchands sur un monde adverse.

Avec 10 MP en stock, des livraisons de 6 et 4 et un chargement de 6,
les deux marchands gardent tous leurs points (42 et 28, sans effet
du plafond). Avec 4 MP en stock, le même chargement ampute leurs
livraisons d’une MP chacun. Ils gagnent alors 35 et 21 points.

R02 § VI.7 p. 35 exclut du score les MP déchargées puis rechargées
le même tour. § VIII.1 pp. 46–47 place le décompte après les
chargements, sans attribuer ceux-ci à un stock ou à un livreur.
D28 fixe la priorité du stock et ne modifie ni la quantité ni le
droit de charger. Voir [la recette](../archives/marchand-livraisons.md#t09m--stock-non-livré-et-reprises-du-tour).

## NBL-D29 — Prorata des chargements de MP sans priorité au propriétaire (acceptée le 7 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D479.**

Au poids 13, lorsque le stock d’un monde ne couvre pas les
demandes autorisées, partager les MP disponibles au prorata
des quantités demandées. Le propriétaire ne passe pas avant
les autres joueurs autorisés. S’il reste 5 MP et que le
propriétaire en demande 6 et un autre joueur 4, ils obtiennent
respectivement 3 et 2 MP.

Les demandes sont d’abord agrégées par joueur, puis la part de
chacun est répartie entre ses flottes demandeuses. À chacune
de ces étapes, allouer des quantités entières par la méthode
des plus forts restes (D05) et ne tirer au sort que pour un
reste à égalité qui ne peut être servi intégralement. Le
décompte marchand D28 utilise les quantités attribuées.

R02 § V.3 p. 24 fixe les droits de chargement et la capacité.
§ VIII.1 p. 47 signale la résolution des conflits de chargement
sans donner leur mode de partage. D29 fixe ce mode sans changer
les droits, ni les demandes de chargement de populations ou de robots.
Voir [la recette](../archives/chargements-concurrents.md).

## NBL-D108 — Profil `cargaison-populations/1` et ordres « F_f C (x) N », « F_f D (x) N » (acceptée le 13 décembre 2026)

Lot C1 de la mécanique commune « cargaison de populations » ([plan](../archives/cargaison-populations.md)). Nouveau profil
`cargaison-populations/1`, prédicats `robotron_population_cargo_supported` (le maillon de la chaîne du Robotron)
et `population_cargo_supported` (la mécanique, qu’un maillon du Missionnaire pourra rejoindre sans toucher au
Robotron). Base : `robotron-bombe/1` (R7), dont le profil reprend tous les prédicats (`robotron_bomb_supported`
vaut aussi pour lui). Deux actions : `charger_non_convertis` (« F_f C (x) N », poids 13) et
`decharger_non_convertis` (« F_f D (x) N », poids 5), quantité facultative, au plus une de chaque par flotte.
`Snapshot.population_cargo` et `Resolution.population_cargo` (`PopulationCargo(fleet, count)`, triés, comptes
positifs) portent les non-convertis à bord ; ils valent `None` dans tous les autres profils, et l’empreinte du
lot gelé ainsi que le point de reprise omettent alors le champ.

R02 § V.3 pp. 23–24 : une flotte transporte une cargaison mixte (exemple `[2,7N,3C,2R]`) ; ordres
« F_f C (x) MP/P/N/C/R » et « F_f D (x) MP/P/N/C/R ». § IV.3.5 p. 18 : chaque VC porte 1, chaque VT autant que
le niveau CAR (exemple : 4 VC et 2 VT à CAR 3 portent 10). § IV.4 p. 18 : « Cargaison transportée » est une
statistique distincte des « Populations » des mondes.

Pourquoi R7 : c’est la seule chaîne dont la garde du dépôt (NBL-D70) couvre tous les ordres admis et le parent
direct du lot R8 (« C x R », « D x R »). Les non-convertis (N) sont la population de toutes les classes ; les
convertis (C, P) et les robots (R) attendent leurs lots (C5, R8).

Exemple : FE (3 VC, 2 VT, CAR 1) sur E0 (10 habitants) ; « FE C N » charge 5, E0 en garde 5 ; au tour suivant
« FE D 2 N » en décharge 2 : FE porte 3, E0 en a 7 au poids 5.

Lectures écartées : étendre `Fleet` d’un champ de cargaison (change le format de tous les profils et leur
rejeu) ; une base sans garde du dépôt (`pilote-ordinaire/7`), où un lot accepté pourrait lever ; un profil
commun Robotron–Missionnaire dès C1 (la chaîne M n’a pas la garde de R2 à R7).

## NBL-D109 — Chargement au poids 13, après les MP ; x est un plafond (acceptée le 13 décembre 2026)

> **Amendée par NBL-D447** dans `complet/1`, le 26 décembre 2026.

§ VIII.1 p. 47, poids 13 : « Chargement : Matières premières (MP), puis Populations (N, C, R) ». Les MP du poids
13 sont chargées d’abord, dans la place libre après les non-convertis déjà à bord ; les non-convertis prennent
ensuite la place restante. Quantité chargée = min(x, place restante, population du monde − 1) ; sans x, le plus
possible. Le monde garde au moins un habitant (un monde vidé par son propriétaire changerait de mains au poids 13,
cas non attesté). Un chargement nul est un refus motivé (`aucune_population_chargeable`), jamais une levée.

Seul le propriétaire du monde au poids 13 charge (§ V.3 p. 24 : « il faut être propriétaire du monde »). Sinon :
refus motivé `possession_au_poids_13_requise` (le monde a pu changer de mains dans le tour). Un monde robotisé
n’a pas de non-convertis : refus `aucun_non_converti_sur_monde_robotise` (« C x R » : lot R8).

Exemples : 3 VC et 2 VT à CAR 1, E0 avec 20 MP : « FE C 3 MP » et « FE C N » chargent 3 MP puis 2 N. 4 VC et 2 VT
à CAR 3 : « C 7 N » charge 7, « C 15 N » charge 10 ; sur un monde de 4 habitants, 3.

Lectures écartées : x exact, refus si la place manque (contraire à « le plus possible » des MP, NBL-D19 et lot
logistique) ; populations avant MP (contraire au § VIII.1) ; monde vidé jusqu’à zéro.

## NBL-D110 — Déchargement au poids 5, compté comme émigration (acceptée le 13 décembre 2026)

§ VIII.1 p. 46, poids 5 : « Les populations et robots déchargés par les flottes sont comptées comme des
populations émigrées ». Les non-convertis déchargés rejoignent les arrivées d’émigrants du monde, avec la même
limite (§ IV.6 p. 21 : au plus 10 au-delà de la limite ; au-delà, `surpopulation_a_l_arrivee`, refusé au dépôt
d’après le rapport publié) et les mêmes règles de population (catégorie des migrants de NBL-D13). Sans x, toute la
cargaison ; x supérieur à la cargaison : refus au dépôt et `cargaison_populations_insuffisante` à la résolution.
Le déchargement précède les déplacements : il se fait sur le monde d’orbite d’ouverture.

C1 ne décharge que sur son propre monde au poids 5 (§ V.3 p. 24 : propriétaire, déchargeur déclaré, ou monde
sans population ; les deux derniers cas sont les lots C3 et C4). Un monde perdu à l’ouverture : refus motivé
`possession_au_poids_5_requise`, la cargaison reste à bord.

Exemple : E0, 18 habitants, plafond 20 ; FE porte 12 : « FE D N » porte E0 à 30 ; avec 13 à bord, le dépôt refuse
(`surpopulation_a_l_arrivee`), « FE D 12 N » passe.

Lectures écartées : déchargement au poids 13 avec le chargement (contraire au § VIII.1) ; déchargement hors limite
d’émigration (contraire au « comptées comme des populations émigrées »).

## NBL-D111 — Les non-convertis transportés ne travaillent pas, ne croissent pas et ne comptent pas comme populations contrôlées (acceptée le 13 décembre 2026)

> **Amendée dans `complet/1` par NBL-D394.**

Les non-convertis à bord ne sont pas une population de monde : ils ne font fonctionner ni industrie ni mine, ne
croissent pas, ne meurent pas de surpopulation et n’entrent pas dans « populations contrôlées » de l’Empereur
(§ VI.1 p. 27, 1 point par 10 populations de ses mondes). § IV.4 p. 18 sépare « Cargaison transportée » et
« Populations ». Exemple : E0 de 20 habitants, 19 chargés : le score de l’Empereur baisse ; E0 croît comme un
monde de 1 habitant.

Lecture écartée : compter la cargaison dans les populations du joueur (aucune source ; ferait du transport un
moyen de garder des points en vidant ses mondes).

## NBL-D112 — Qui voit la cargaison de populations (acceptée le 13 décembre 2026)

Seul le propriétaire voit les non-convertis de ses flottes (`OwnPopulationFleet`, ligne de rapport
« … · 0 MP + 5 non-convertis en cargaison »), comme la notation p. 52 `F_8 "..." [4N]=3T` ; les autres joueurs ne
voient d’une flotte étrangère que son total (`[?]=3`), sans cargaison. Les événements de chargement et de
déchargement ne sont pas publiés aux autres joueurs. L’ouverture vérifie que les flottes propres publiées portent
exactement la cargaison de l’instantané (`population_cargo_report_matches`).

Lecture écartée : publier la cargaison aux flottes présentes sur le même monde (aucune source ; p. 52 montre `[?]`).

## NBL-D115 — Défense d’une flotte chargée et partage de la perte : MP d’abord (acceptée le 13 décembre 2026)

> **Amendée par NBL-D464** dans `complet/1`, le 26 décembre 2026.

R02 § VII.1.2 p. 37 : CD = (N_c × CDC + N_t × CDT) / (N_c + N_t) × (1 + C / C_m), où « C = Cargaison de la flotte 2
(nombre de MP et de pop transportes) » et C_m sa capacité ; « Si la flotte 2 comprend des VC et des VT, les VC sont
détruits en premier de façon à ce que la plus grande cargaison soit conservée ». L’exemple p. 38 (F_258 de GASKOR
`[12]=4+13T` à CAR 2 perd 15 vaisseaux et finit `[4]=2T`) montre que la cargaison que la place restante ne tient
plus est perdue. Dans `cargaison-populations/1` :

- la cargaison de la défense est MP + non-convertis à bord au poids 14 (après les chargements du poids 13) ;
- la place restante garde d’abord les populations : les MP perdent le surplus, puis les non-convertis si les MP ne
  suffisent pas. Populations perdues = max(0, non-convertis − place restante) ;
- la même règle vaut pour un tir isolé, un tir concentré (NBL-D11), une cible qui fuit (§ VII.1.6, défense divisée
  par deux après la cargaison) et un tir conditionnel déclenché ; une flotte chargée tire aussi (la riposte se
  résout).

Exemple (l’exemple de R02 avec des populations) : FE d’E, 4 VC + 13 VT à CAR 2 (place 30), 5 MP et 7 non-convertis ;
18 VC à ATT 4 (CAtt 67) tirent : n = ⌈12,06⌉ = 13 ; CD = (400 + 910) / 1700 × (1 + 12/30) ≈ 1,078 ; Nd = ⌈14,02⌉ =
15 (4 VC, 11 VT) ; restent 2 VT, place 4 : les 5 MP et 3 non-convertis sont perdus, 4 restent à bord. Avec 12 MP et
aucun non-converti, la défense est la même et 8 MP sont perdues. Avec 2 MP et 2 non-convertis : CD ≈ 0,874, 12
vaisseaux détruits, restent 5 VT, rien n’est perdu.

Lectures écartées :

- populations d’abord : aucune source ; tuerait des populations alors que des MP, inertes et produites chaque
  tour, peuvent être perdues à leur place, et ferait gagner ou perdre des points (NBL-D116) pour un choix que le
  joueur ne fait pas ;
- au prorata (MP et populations dans la proportion de la cargaison) : aucune source, un arrondi de plus à
  trancher ;
- choix du propriétaire : aucun ordre n’existe pour le dire ; « la flotte essaye de garder le plus de cargo
  possible » (p. 38) ne distingue pas les types, et garder les populations, que l’on ne charge qu’en vidant ses
  mondes et qui ne se reconstituent pas, est le choix qu’un joueur ferait ;
- lever si la place restante est inférieure à la cargaison (piste de C1) : la levée resterait une information
  cachée pour le tireur, sur un cas courant.

Destruction complète et capture : une flotte détruite n’a plus de place et perd toute sa cargaison, populations
comprises (mêmes formules). Dans ce profil, la base refuse au dépôt (`tir_destruction_complete_hors_tranche`, au
pire cas) et lève à la résolution (`combat_flotte_detruite_hors_tranche`) toute destruction complète, chargée ou
non : ce cas n’arrive que par les ordres de plusieurs joueurs, comme pour une flotte vide de cargaison. Une
flotte chargée n’est jamais capturée : § VII.4 p. 44 ne capture que « les flottes vides », qui n’ont pas de place
(piratage et cadeaux de flottes : classes ou ordres absents du profil).

## NBL-D116 — Populations transportées détruites : points du tireur (acceptée le 13 décembre 2026)

> **Points remplacés dans `complet/1` par NBL-D354.**

Les non-convertis perdus au combat (NBL-D115) sont des populations détruites par le tireur :

- Robotron : 2 points chacune (§ VI.5 p. 31, « 2 points par population détruite »), dans le motif
  `populations_detruites` (NBL-D84), publié à chaque tour ;
- Empereur et Antiquaire : −1 chacune (§ VI.1 p. 27, § VI.3 p. 28, « Il perd un point par population
  (convertie ou non convertie) détruite »), lecture active de NBL-D99, dans le même motif, ajouté aux humains
  tués par sa bombe, publié seulement s’il n’est pas nul ;
- tir concentré (NBL-D11) : partage des populations perdues au prorata de la puissance exacte de chaque tireur,
  plus forts restes puis ordre des flottes, comme les vaisseaux (NBL-D60, NBL-D68) ;
- trace interne non publiée `populations_detruites_en_cargaison` (flotte tireuse, auteur, flotte visée, nombre).

Exemple : dans l’exemple de NBL-D115, K (Robotron) gagne 6 points ; P (Empereur) tirant de même perd 3 points.
J (1 VC) et K (2 VC) tirent ensemble sur FE (3 VC + 2 VT à CAR 1, 5 non-convertis) : 4 vaisseaux détruits, place
1, 4 non-convertis perdus ; parts 4 × 50/150 et 4 × 100/150 : J 1 (2 points), K 3 (6 points).

Délimitation avec R9 : R9 garde les tirs sur les populations et les industries d’un monde (« F_f * P », « F_f * I »,
« VP M_m * N ») et la destruction de robots par le feu. C2 ne compte que les populations d’une cargaison, dont la
mort découle d’un tir de flotte déjà résolu, avec les motifs existants. Les martyrs du Missionnaire (§ VI.4,
convertis tués) et sa pénalité de combat attendent le transport de convertis (C5) : le Missionnaire n’est pas
admis dans ce profil.

Lectures écartées : aucun point (les populations meurent du tir ; R02 ne distingue pas où elles se trouvent) ;
lecture passive, la victime perdant les points (écartée par NBL-D99).

Le −1 ne vaut que pour l’Empereur et l’Antiquaire, seules autres classes admises par le profil ; pour toute autre
classe (Missionnaire et martyrs, § VI.4), le moteur lève `populations_detruites_en_cargaison_hors_tranche`,
à trancher avec C5. Le point de reprise exige que les pertes de chaque flotte égalent les populations
imputées à ses tireurs.

## NBL-D117 — Sondage et cession de vaisseaux d’une flotte chargée (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D376.**

Une flotte chargée de populations à l’ouverture sonde (poids 2) et cède des VC ou des VT (poids 11, vers une
flotte ou vers les protections d’un monde) si la place des vaisseaux restants tient toute sa cargaison :
MP + non-convertis de l’ouverture ≤ (VC − VC retirés) + (VT − VT retirés) × CAR de l’ouverture, en comptant tous les
retraits du lot pour cette flotte. Sinon, refus `cargaison_de_populations_hors_tranche` de tout le groupe, au
dépôt (CAR de la fiche, `population_cargo_deposit_refusals`) comme à la résolution (même fonction,
`population_cargo_refusals`). L’aperçu, qui ne connaît pas la CAR, refuse si la place manque même avec une CAR
qui ferait tenir toute la cargaison dans un VT (VC seuls), et pose sinon la condition
`place_de_cargaison_a_verifier`.

Bornes prudentes, identiques au dépôt et à la résolution : la cargaison de l’ouverture (un déchargement du poids 5
ou 8 peut échouer), la CAR de l’ouverture (la recherche du poids 3 ne la baisse jamais), sans les vaisseaux
construits ou reçus. La cargaison n’est donc jamais réduite par un ordre de son propriétaire : aucun partage à
trancher, aucune population tuée par son propre joueur.

Exemple : FE, 3 VC + 2 VT à CAR 1, 1 MP et 2 non-convertis (place 5) : sonder et céder un VC passe (place 3) ;
sonder et céder un VC et un VT est refusé (place 2 < 3). À CAR 2, 1 VC + 2 VT et 4 non-convertis : céder le VC
passe au dépôt (place 4) ; l’aperçu pose la condition.

Lecture écartée : appliquer le partage de NBL-D115 (le joueur tuerait ou jetterait sa propre cargaison par un
ordre de logistique ; aucune source).

Restent hors tranche (code `cargaison_de_populations_hors_tranche`) : l’attaque de robots et la construction de la
bombe par une flotte chargée ou qui charge, et le chargement d’une flotte porteuse de bombe.

## NBL-D118 — Ce que le combat publie d’une flotte chargée (acceptée le 13 décembre 2026)

NBL-D112 s’applique au combat. Le propriétaire voit la cargaison restante de sa flotte (`[3N]=1+2T`) ; le tireur et
les autres joueurs voient la flotte par son total (`[?]=3`), sans cargaison ni perte de cargaison. Les événements
`perte_n_combat` et `populations_detruites_en_cargaison`, comme `perte_mp_combat`, restent internes. Seule fuite
consentie : le motif de score `populations_detruites` du tireur, privé, compte les populations qu’il a détruites,
comme R02 compte ses points (§ VI.5 ; pour le Robotron, motif additionné aux populations tuées par ses robots et
sa bombe). Il renseigne le tireur sur le nombre de non-convertis perdus ; avec NBL-D115 (les MP partent d’abord), une perte
de non-convertis implique que la flotte visée finit sans MP et pleine de non-convertis, que le tireur peut
compter avec sa fiche détaillée (VC et VT). Fuite acceptée : conséquence directe des points de R02.

Lecture écartée : ne pas publier ces points (contraire aux points de la classe, publiés à chaque tour depuis R5).

## NBL-D120 — Déclarations de chargeur et de déchargeur de populations : poids 1, persistantes (acceptée le 13 décembre 2026)

R02 § VII.3.3 p. 42 : « vous pouvez autoriser un joueur à charger ou décharger des populations sur vos mondes.
Pour cela, il faut le déclarer chargeur et/ou déchargeur de population » ; « Ces ordres peuvent être
respectivement annulés par NCP : j, NDP : j ». § VII.3.2 (MP, « De façon similaire ») : « Cette déclaration peut
être annulée par la suite ». § VIII.1 p. 46 : déclarations au poids 1, « immédiatement actives ».

- Le droit est directionnel (déclarant → bénéficiaire), vaut sur **tous** les mondes que le déclarant possède au
  poids où il s’exerce (5 ou 13), y compris un monde acquis plus tard ; il **persiste** d’un tour à l’autre
  jusqu’au retrait. « CP » et « DP » sont indépendants : retirer l’un ne retire pas l’autre.
- Effet dès le poids 1 du tour de la déclaration ; un retrait du même tour s’applique aussi au poids 5 et 13.
- Résolution par la primitive `declarations-r02/1` (`resolve_declarations_among_players`, même cœur que
  `resolve_declarations_v1`) : déclarations opposées du même auteur, pour le même droit et la même cible,
  refusées au dépôt (`declarations_contradictoires`) et levées à la résolution, comme pour les MP et les
  pilleurs.
- Cible : la chaîne du Robotron n’a pas de rubrique des noms officiels. Au dépôt, j doit figurer parmi les
  rencontres publiées de l’auteur, comme « J:j » (NBL-D62) ; sinon `destinataire_non_autorise`, sans dire
  pourquoi. À la résolution, une cible qui n’est pas un autre participant reçoit le même refus motivé.

Exemple : E déclare « CP : J » au tour 4 ; J charge sur E0 aux tours 4, 5, 6… ; « NCP : J » au tour 7 retire le
droit dès le poids 1 du tour 7 ; « DP : J », déclaré au tour 4, reste en vigueur.

Lectures écartées : un droit d’un seul tour (contraire à « annulés par » NCP/NDP) ; un droit par monde (l’ordre
ne nomme aucun monde) ; exiger la rubrique des noms (absente de la base ; l’ajouter changerait les rapports de
toute la chaîne).

## NBL-D121 — Charger et décharger sur le monde d’autrui (acceptée le 13 décembre 2026)

> **Amendée dans `complet/1` par NBL-D396.**

R02 § V.3 pp. 23–24 : « Pour charger une cargaison, il faut être propriétaire du monde. Si le monde ne vous
appartient pas, il faut que le propriétaire du monde vous ait déclaré chargeur » ; « Si vous avez été déclaré
chargeur de populations, vous pourrez charger des populations non converties » ; pour décharger des populations,
« il faut soit être propriétaire du monde, soit avoir été déclaré déchargeur de populations par le propriétaire du
monde, soit être en présence d’un monde n’ayant aucune population ». § VIII.1 p. 46 : « Les populations et robots
déchargés par les flottes sont comptées comme des populations émigrées ».

- Le droit se lit sur le propriétaire du monde au poids de l’ordre (5 ou 13) et le registre après le poids 1.
  Sans droit : refus motivé `autorisation_chargement_populations_requise` ou
  `autorisation_dechargement_populations_requise` ; jamais de levée. Monde neutre : aucun droit
  (`possession_au_poids_13_requise`, `possession_au_poids_5_requise`) ; décharger sur un monde sans population
  le prendrait : lot C4.
- **Déchargement chez autrui = émigration de l’auteur vers ce monde** : les non-convertis rejoignent les arrivées
  du poids 5, avec la limite de NBL-D110 (plafond + 10, toutes arrivées comprises) ; le monde garde son
  propriétaire (seul un monde neutre change de mains par émigration) et sa population compte les arrivants. Ils
  cessent d’être une cargaison et deviennent des habitants du monde d’autrui (D111 : ils ne comptaient pour
  personne à bord).
- Chargement chez autrui : mêmes règles que NBL-D109 (poids 13, après les MP, x plafond), et **le monde garde au
  moins un habitant**, quel que soit le chargeur : un monde vidé par un chargeur deviendrait neutre (§ VII.4),
  cas non attesté et qui ferait du droit de charger un droit de prendre le monde.
- Mines et mondes robotisés : comme sur son propre monde (NBL-D113 : mine hors tranche ; pas de non-convertis sur
  un monde robotisé ; y décharger des humains reste hors tranche, R8 et R9). Les MP ne suivent pas : le droit
  « C : j » n’est pas dans la chaîne, charger des MP chez autrui reste un refus motivé (`possession_requise`).

Exemple : E0 (E, 10 habitants, plafond 20). FJ (J, 4 VC) avec « CP : J » de E charge 4 au poids 13, E0 en garde 6.
FJ porte 4 non-convertis avec « DP : J » : E0 passe à 14 au poids 5 et reste à E. E0 à 18 habitants : 12
déchargés passent (30), 13 lèvent `surpopulation_a_l_arrivee`, refusé au dépôt de J.

Lectures écartées : prise du monde par l’arrivant le plus nombreux (« Le déchargement ne peut donc pas servir
d’arme pour envahir quelqu’un », § V.3 p. 24) ; chargement jusqu’au dernier habitant chez autrui ; déchargement
hors limite d’arrivée (contraire à « comptées comme des populations émigrées »).

## NBL-D122 — Chargements concurrents de populations : prorata, comme les MP (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D480.**

§ VIII.1 p. 47 : poids 13, « Matières premières (MP) », « Populations (N, C, R) », puis « Résolution des conflits
lors du chargement (ex : plusieurs joueurs veulent charger tous les MP d’un même monde) », sans mode de partage.
NBL-D29 (MP) le fixe ; C3 l’applique aux non-convertis :

- demande de chaque flotte autorisée = min(x, place restante après les MP) ; sans x, sa place ;
- population chargeable du monde = population au poids 13 − 1 (NBL-D121) ;
- si les demandes tiennent, chacune est servie ; sinon, partage au prorata des demandes, d’abord entre joueurs
  (demandes agrégées), puis entre les flottes de chaque joueur, aux plus forts restes (NBL-D05) ; tirage seulement
  pour un reste à égalité (clé `prorata-plus-forts-restes/1/chargements_populations_joueurs` ou
  `…/chargements_populations_flottes/<joueur>`, poids 13, monde) ; ni priorité au propriétaire, ni ordre de dépôt ;
- une demande refusée (sans droit, monde robotisé) ne réduit pas la part des autres ; une part nulle est le refus
  motivé `aucune_population_chargeable`.

Exemples : E0, 10 habitants (9 chargeables). FE (E, 3 VC + 2 VT, place 5) et FJ (J, 8 VC, place 8, chargeur
déclaré) : demandes 13 ; 9 × 5/13 = 3,46 et 9 × 8/13 = 5,54 → 3 et 6, E0 garde 1, aucun tirage. Deux flottes de E
(5 VC chacune) : 10 demandés, 9 chargeables → 4,5 et 4,5, un tirage donne 5 et 4. FE, FF (E, 5 + 5) et FJ (J, 8) :
E 9 × 10/18 = 5, J 4, puis les 5 de E entre FE et FF. Avec un seul chargeur, le résultat est celui de C1
(min(x, place, population − 1)).

Lectures écartées : priorité au propriétaire (écartée pour les MP par NBL-D29) ; ordre de dépôt ou d’identifiant ;
refus du tour (le joueur ne connaît ni les demandes d’autrui ni le registre).

## NBL-D123 — Qui voit les déclarations de populations (acceptée le 13 décembre 2026)

Comme les droits de MP (T12a) et de pillage (T08b) : les registres sont privés, dans l’instantané, le résultat, le
point de reprise et le dossier de rejeu, jamais dans un rapport, la carte ou un dépôt public. Les changements de
droit sont des traces internes du poids 1. Le déclarant reçoit le résultat de sa déclaration (appliquée ou non) ;
le bénéficiaire ne l’apprend que par l’issue de ses propres ordres (le rapport ne publie que « appliqué ou non »,
sans motif) et par sa cargaison (NBL-D112) ; le propriétaire du monde voit sa population changer. Au dépôt et dans
le brouillon, un chargement ou un déchargement sur le monde d’autrui vu au tour est accepté avec la condition
`autorisation_chargement_populations_a_verifier` ou `autorisation_dechargement_populations_a_verifier` ; les
déclarations proposent comme destinataires les rencontres publiées.

Cette absence de publication ne crée pas d’information cachée au sens de NBL-D70 : aucun droit, présent ou absent,
ne fait lever un lot. Sans droit, l’ordre est un refus motivé ; avec droit, la garde a déjà jugé l’ordre au pire
cas (le déchargement compté dans les arrivées).

Lecture écartée : publier au bénéficiaire la liste de ceux qui l’ont déclaré (proposition web à reprendre avec la
refonte de l’interface ; aucun rapport historique attesté ne la montre).

## NBL-D126 — Décharger sur un monde sans population le prend, comme une émigration (acceptée le 13 décembre 2026)

R02 § V.3 p. 24 : pour décharger des populations, « il faut soit être propriétaire du monde, soit avoir été déclaré
déchargeur de populations par le propriétaire du monde, soit être en présence d’un monde n’ayant aucune population
(ni même un robot). Dans ce dernier cas, le monde sera capturé ». § VIII.1 p. 46, poids 5 : « On note le nombre de
N, C et R émigrés sur chaque monde et qui les émigre » ; « Les populations et robots déchargés par les flottes sont
comptées comme des populations émigrées » ; puis « Résolution des conflits issus de l’émigration […] L’éventuel
nouveau propriétaire du monde est déterminé. Un monde capturé par émigration est immédiatement disponible pour les
ordres qui suivent ». § IV.2 p. 15 et § VII.4 p. 44 : un monde neutre est pris par le seul émigrant, sinon par celui
qui a émigré le plus de populations ; égalité : il reste neutre ; il est pris « avec ses protections ». § VII.4 :
« Un monde sans population est toujours neutre ».

Dans `cargaison-populations/3` (`_unload_populations(capture=True)`) :

- **Condition** : le monde d’orbite d’ouverture est neutre et sans population au poids 5, **avant les arrivées de ce
  poids** (après la surpopulation d’ouverture ; un monde neutre n’a pas de départ). Émigrations et déchargements
  sont notés ensemble avant la résolution du conflit : une émigration du même tour ne ferme pas le monde au
  déchargement. Tout joueur peut y décharger, sans déclaration.
- **Effet** : le chemin de l’émigration, sans code nouveau. Les non-convertis rejoignent les arrivées
  (`incoming`, par joueur, déchargements et émigrations additionnés), avec la limite de NBL-D110 (plafond + 10,
  `surpopulation_a_l_arrivee`) ; la résolution de l’émigration attribue le monde au seul arrivant ou au plus
  nombreux (égalité : neutre, avec tous les arrivants), avec ses VI et VP, et trace `capture_emigration` (liste
  « captures » du rapport, premier preneur du Jihad, comme une émigration). Ensuite, tout se passe comme pour un
  monde pris par émigration : VI et VP utilisables au poids 11, MP et populations chargeables au poids 13 par le
  nouveau propriétaire, capture ordinaire possible par une flotte en guerre (« se le faire reprendre avant la fin
  de ce même tour », § IV.2), enveloppes selon D15 à l’étape de capture.
- **Monde possédé sans population** : il n’existe pas (l’instantané refuse `monde_possede_sans_population` ; un
  monde vidé à l’ouverture devient neutre) ; le cas de R02 est donc couvert par un monde propre ou d’autrui vidé
  par l’ouverture, neutre au poids 5, que le déchargement prend (NBL-D125).
- **Points** : aucun point propre à la prise ; les points suivent l’état final (populations contrôlées de
  l’Empereur, mondes du Robotron : un monde pris par des humains n’est pas robotisé, NBL-D74).

Exemples (`tests/regles/test_cargaison_capture.py`) : N neutre, 0 habitant, 3 VI, 2 VP ; FE (E) y porte 4 non-convertis :
« FE D N » donne N à E avec 4 habitants, 3 VI et 2 VP ; « FE D 2 N » le prend avec 2, 2 restent à bord. Avec K qui
émigre de K0 vers N au même tour : 3 émigrés → E (7 habitants) ; 4 → égalité, N neutre à 8 ; 5 → K (9). FE (E, 4)
et FK (K, 5) déchargent : K, 9 habitants. E décharge 2 et émigre 2 de E0, K émigre 3 : E (7). Monde bombé (plafond
0) : 10 déchargés le prennent, 11 lèvent `surpopulation_a_l_arrivee` (refusé au dépôt).

Lectures écartées : déchargement après la résolution des émigrations (un monde déjà rempli par un émigrant
fermerait le déchargement ; contraire à « comptées comme des populations émigrées », notées ensemble) ;
priorité du déchargeur ou du premier arrivant (aucune source ; § IV.2 tranche par le nombre) ; prise par le
déchargeur même à égalité (contraire à § VII.4) ; ne prendre que les protections (aucune source).

## NBL-D127 — Monde neutre peuplé, mine et garde du dépôt (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D348.**

- **Monde neutre peuplé** : refus motivé `dechargement_sur_monde_neutre_peuple`, la cargaison reste à bord.
  § V.3 p. 24 n’ouvre que trois cas (propriétaire, déchargeur déclaré, monde sans population) et conclut : « Le
  déchargement ne peut donc pas servir d’arme pour envahir quelqu’un ». Une émigration, elle, prend un monde neutre
  peuplé (§ IV.2) ; un déchargement non. Au dépôt, d’après le rapport : refusé avec le même code si le monde,
  neutre et vu au tour, reste peuplé dans tous les cas d’ouverture (population publiée et plafond tous deux non
  nuls, ou robots) ; accepté avec la condition `prise_par_dechargement_a_verifier` s’il peut être vide (population
  nulle, ou plafond nul : l’ouverture peut tout tuer). La résolution tranche alors : prise ou refus motivé, jamais
  de levée (exemple : N, 6 habitants, plafond 0 ; sur 40 tirages, les deux issues).
- **Mine** : hors tranche, comme toute cargaison de populations sur une mine (NBL-D113) : refus au dépôt et
  `cargaison_populations_et_mine_hors_tranche` à la résolution. La prise d’une mine par déchargement suivrait D09
  (compteur, `_start_mine_possession`) comme l’émigration ; lever le refus pour la seule mine neutre et vide, et non
  pour sa propre mine, serait incohérent : il reste à faire pour toute la cargaison.
- **Garde du dépôt (NBL-D70)** : un déchargement non nul de l’auteur sur un monde neutre vu, vide dans un cas
  d’ouverture, compte comme une émigration de l’auteur : contrôle de capture (population et possession au poids 5
  par cas d’ouverture, monde industriel qui change de camp, enveloppes), transfert vers les protections du monde
  (`protection_de_monde_neutre_hors_tranche` levé seulement si le monde, dans un cas où il est neutre, est peuplé),
  limite d’arrivée (déjà en C1), capture potentielle pour les chargements de MP (`possession_a_verifier_au_poids_13`),
  de populations (`prise_avant_chargement_a_verifier`, sinon `possession_au_poids_13_requise`) et les VP du monde.
  Monde neutre non vu au tour : refusé (`cargaison_populations_monde_d_autrui_hors_tranche`).

Restent des issues que seuls les ordres d’autres joueurs décident (information cachée) : émigrations et
déchargements concurrents (égalité, prise par un autre), et celles de la base.

Lectures écartées : refus au dépôt de tout monde neutre de plafond nul (interdirait un cas que R02 décrit) ;
prise d’un monde neutre peuplé par déchargement (contraire à « ne peut donc pas servir d’arme pour envahir »).

## NBL-D128 — Robots et visibilité du déchargement sur un monde vide (acceptée le 13 décembre 2026)

- **Robots** : des non-convertis déchargés et des robots émigrés (« E x R », R6) sur le même monde au même tour
  relèvent du conflit robots–humains de NBL-D93 (§ V.3 p. 24 : « il en va de même si des populations humaines sont
  déchargées sur un monde robotisé ») : `emigration_robots_et_populations_hors_tranche`, refusé au dépôt quand les
  deux ordres sont de l’auteur, levé à la résolution sinon (information cachée, comme une émigration humaine). Un
  déchargement refusé (monde peuplé) ne compte pas. Un monde robotisé neutre est peuplé (« ni même un robot ») :
  refus motivé. Les robots à bord (« D x R ») restent au lot R8.
- **Visibilité** : comme NBL-D112 et NBL-D118. Le déchargement reste une trace interne ; seule la prise
  (`capture_emigration`) entre dans la liste « captures » de tout joueur qui voit le monde (l’auteur comme un
  observateur), comme pour une émigration. Ces observateurs voient aussi son nouveau propriétaire et sa population,
  ni la flotte déchargeuse ni sa cargaison. Le brouillon propose « Décharger des populations » aux flottes chargées en orbite
  d’un monde neutre vu sans population (au plus bas), avec la règle de prise.
- **Reprise** : `_valid_result_population_rights` lit le droit de déchargement, comme le moteur, sur la phase qui
  précède le poids 5 (avant les arrivées) : monde neutre et vide, propriétaire ou déclarant. Le chargement du poids
  13 se lit au poids 13, comme en C3 (complété par NBL-D129).

Lecture écartée : laisser les robots et les humains se battre au poids 5 (conflit non tranché, lots R8 et R9).

## NBL-D280 — Lot S1-a, bloc 3 : cargaisons cumulatives (acceptée le 19 décembre 2026)

- **Constat (générateur, puis lecture)** : au poids 5 et au poids 13, `resolve_turn` choisissait une seule règle de
  cargaison (`if convert_enabled … elif cargo_enabled`) : dans `complet/1`, la règle du Missionnaire (C5) traitait
  « C x R » comme « C x P » et « D x R » comme « D x P », ignorait les droits « CP »/« DP » et la prise d’un monde
  vide (C3, C4) ; au combat, la perte d’une flotte portant des robots se partageait entre N et C seulement.
- **Décision** (dans `complet/1` seulement) : `_load_complete_cargo` et `_unload_complete_cargo` appliquent chacune
  des règles : « C x N » sur un monde sans convertis selon C1 à C3 (droits, partage), « C x C », « C x P » et « C x N »
  sur son propre monde où vivent des convertis selon C5, puis « C x R » selon R8 ; « D x C » et « D x P » selon C5,
  « D x N » selon C1 à C4, « D x R » selon R8. Même place commune : chaque règle retire les trois cargaisons à bord
  (paramètres optionnels `robots` et `robotized` de `_load_missionary_cargo`, défaut inchangé). Au combat, une flotte
  qui porte des robots suit le partage N / R de R8. Trois codes nouveaux, levés dans `complet/1` seulement :
  `cargaison_mixte_perte_hors_tranche` (convertis et robots à bord d’une flotte qui perd des populations, lot S2,
  PC13), `chargement_populations_convertis_chez_autrui_hors_tranche` (« C x N » avec droit « CP » sur un monde
  d’autrui où vivent des convertis, lot S3, PC29) et `convertis_sur_monde_robotise_hors_tranche` (convertis restés sur
  un monde robotisé à la fin du tour, lot S2, PC10 et PC11, au lieu d’un registre que le rapport ne sait pas publier).
- **Depuis** : NBL-D342 retire `cargaison_mixte_perte_hors_tranche`.
- **Lien** : `CumulativeBranchTests.test_robot_load_and_unload_follow_r8`,
  `test_population_load_on_robotized_world_refused`, `test_mixed_cargo_loss` (NBL-D342).

## NBL-D341 — Les populations à bord suivent la flotte piratée ou offerte (acceptée le 23 décembre 2026)

> **Amendée par NBL-D464** dans `complet/1`, le 26 décembre 2026.

- **Sources** : R02 § VI.2.2 p. 28 (« Le pirate capture alors toutes les flottes présentes sur le monde avec leur contenu ») ;
  § V.3 p. 23 (« Un missionnaire est le seul à pouvoir charger ses convertis ») ; NBL-D19, NBL-D115, PC13, PC24.
- **Défaut** (trouvé en revue) : une flotte chargée prise par un Pirate levait, même sans aucun ordre ; NBL-D339 ne pouvait
  donc pas terminer le tour.
- **Décision** (`complet/1` seulement) : non-convertis et robots passent au preneur avec les MP. Ce qui dépasse sa place (VC,
  VT et CAR du preneur) est perdu : les MP d'abord, puis non-convertis et robots au prorata, la demi-unité aux
  non-convertis. Cette perte ne compte pas comme une destruction : ni points, ni martyrs.
- **Convertis à bord** : ils redeviennent non convertis, avant ce partage. PC24 prévoyait qu'ils gardent leur Foi ; choix
  du projet, sans source, car une flotte ne porte que la Foi de son propriétaire (NBL-D131).
- **Dépôt** : les refus de NBL-D293 et NBL-D301 (cadeau et piratage d'une flotte chargée) sont retirés, faute d'objet.
- **Tests** : `tests/regles/test_cargaison_change_de_proprietaire.py`.

## NBL-D342 — Une flotte peut porter à la fois convertis et robots (acceptée le 23 décembre 2026)

- **Sources** : R02 § V.3 p. 23 (`[2,7N,3C,2R]`) ; PC13.
- **Défaut** (trouvé en revue) : un Missionnaire qui recevait une flotte chargée de robots pouvait y charger ses convertis.
  Le rapport ne publiait que les convertis, et le tour suivant ne s'ouvrait plus.
- **Décision** (`complet/1` seulement) : le rapport du propriétaire publie les trois cargaisons (`OwnMixedFleet`).
- **Perte au combat** : la levée `cargaison_mixte_perte_hors_tranche` de NBL-D280 disparaît, car elle rendait tout tir sans
  effet sur cette flotte. Les MP sont perdus d'abord, puis non-convertis, convertis et robots au prorata, aux plus forts
  restes ; à égalité, dans cet ordre (PC13, choix du projet). Points et martyrs suivent NBL-D116, D134 et D139.
- **Tests** : `tests/regles/test_cargaison_change_de_proprietaire.py`, `test_partie_complete.test_mixed_cargo_loss`.

## NBL-D357 — Points du Marchand : tout marché, et les PC (acceptée le 24 décembre 2026)

- **Source** : R02 § VI.7 p. 35 : 7 points par MP « sur un monde industrialisé ne lui appartenant pas », dans la limite du double
  des industries ; 1 point par PC, 15 s'il déconvertit une population.
- **Décision** (`complet/1`) : le marché peut être neutre, ou changer de propriétaire dans le tour ; seul compte son propriétaire au
  déchargement (poids 8). Les PC marquent sur tout monde (motif `dechargements_pc`). Le refus de NBL-D291 est retiré.
- **Tests** : `tests/regles/test_regles_faq_marchand.py`, `tests/partie/test_partie_complete_garde.py`.

## NBL-D368 — Cargaison vivante, robots lancés et bombe sur une même flotte (acceptée le 24 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D376.**

- **Sources** : R02 § V.3 p. 23 (« plusieurs types de cargaison sur la même flotte ; et ceci même si elles sont incompatibles ») ;
  § VI.5.1 ; § VII.1.4 p. 39.
- **Décision** (`complet/1`) : une flotte chargée lance des robots ou construit la bombe, et une flotte qui porte la bombe charge
  des populations. Les VC transformés libèrent leur place : l'excédent est perdu comme dans NBL-D367. La bombe n'occupe aucune
  place. Le rapport du propriétaire montre la bombe et la cargaison (`OwnLoadedBombFleet`).
- **Gardé alors, levé par NBL-D376** : le dépôt refusait une cession, un sondage ou une MEVA qui ne laisserait pas la place de la
  cargaison.
- **Remplace** pour ce profil une partie de NBL-D113. **Tests** : `tests/regles/test_regles_trous_noirs_cargaisons.py`.

## NBL-D376 — Cargaison excédentaire d'une flotte qui se sépare de vaisseaux (acceptée le 24 décembre 2026)

> **Amendée par NBL-D464** dans `complet/1`, le 26 décembre 2026.

- **Sources** : R02 § V.1 p. 22, § V.3 p. 23, § V.4 p. 25 (« tous les transferts sont simultanés »), § VI.6.2 p. 33 ; NBL-D10
  (sondage : excédent de MP perdu), NBL-D350, NBL-D367. R02 ne dit pas ce que devient la cargaison qui n'a plus de place.
- **Décision** (`complet/1`) : une flotte chargée sonde (poids 2), cède ou transforme des vaisseaux (poids 11) et fait une MEVA
  (poids 12) sans condition de place. La cargaison qui ne tient plus est perdue : les MP d'abord, puis non-convertis, convertis
  et robots au prorata. La place se mesure une fois tous les transferts faits, vaisseaux reçus compris, à la CAR du moment. Ces
  pertes ne donnent ni points ni martyrs, faute d'auteur.
- **Déchargement après un sondage** : un ordre qui demande plus que ce qui reste à bord décharge le reste.
- **Dépôt** : l'ordre est accepté et l'aperçu prévient (`cargaison_excedentaire_perdue`) quand l'excédent serait perdu.
- **Remplace** pour ce profil NBL-D117, NBL-D287, NBL-D292 et le refus gardé par NBL-D368.
- **Tests** : `CargoLossTests` de `tests/regles/test_regles_cadeau_converti_et_place.py` et de `tests/partie/test_partie_complete_garde.py`.

## NBL-D392 — Verser des protections à un monde neutre (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.4 p. 44 ; 24 ordres sur 26 exécutés par l'original.
- **Décision** : une flotte verse des VC en VI ou en VP à un monde neutre. Il reste neutre, et ses protections empêchent sa prise. Les
  flottes vides en orbite deviennent alors neutres (NBL-D15, inchangé), ce qui explique les 664 cas relevés autour des mondes neutres protégés.
- **Amende** NBL-D102 et NBL-D351 (ordre sans effet).

## NBL-D394 — Populations et convertis à bord (acceptée le 24 décembre 2026)

- **Sources** : 713 tours sur 715 pour l'Empereur, 765 sur 767 pour le Missionnaire.
- **Décision** : les populations à bord de ses flottes, converties ou non, comptent pour l'Empereur ; les convertis à bord des siennes comptent
  pour le Missionnaire. L'arrondi se fait sur le total.
- **Amende** NBL-D111 et NBL-D133, pour les points seulement.

## NBL-D396 — Le droit de charger et de décharger vaut aussi pour les convertis et les robots (acceptée le 24 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D480.**

> **Amendée par NBL-D448** dans `complet/1`, le 26 décembre 2026.

- **Source** : R02 § V.3 p. 24 (« Si un missionnaire a été déclaré chargeur de populations, il pourra charger non seulement ses convertis mais également des non-convertis ») ; environ 220 ordres exécutés par l'original. Les 44 déchargements sur un monde neutre visaient tous un monde sans population ni robot.
- **Chargement** (poids 13) : le joueur déclaré « CP : j » charge aussi, chez le déclarant, « C x C », « C x P » et « C x N » là où vivent des convertis. Un Missionnaire ne charge toujours que les convertis de sa Foi ; les autres classes ne chargent que des non-convertis. « C x R » chez autrui est réservé au Robotron (8 cas sur 9 ; le neuvième, un Missionnaire, n'a rien chargé).
- **Déchargement** (poids 5) : « D x C » et « D x P » suivent « D x N » (NBL-D121, NBL-D126) : chez un joueur qui a déclaré l'auteur déchargeur, ou sur un monde neutre sans population, pris comme par une émigration. Un monde neutre peuplé reste refusé.
- **Partage** : quand plusieurs joueurs demandent plus que le monde ne donne, la population chargeable (population moins un), puis les non-convertis, se partagent au prorata des demandes (NBL-D122). Les parts sont fixées avant tout chargement. L'ordre des joueurs ne compte pas. Les robots suivent la même règle.
- **Dépôt** : les formulaires proposent ces ordres sous condition d'autorisation. « D x N » sur un monde neutre vide et « C x N » ou « D x N » chez autrui, admis par le moteur, étaient refusés au dépôt dans `complet/1` : corrigé.
- **Amende** NBL-D121, NBL-D131, NBL-D135 et NBL-D137.

## NBL-D399 — Les rechargements d'un Marchand se retirent en entier de ses livraisons (acceptée le 24 décembre 2026)

- **Source** : points du Marchand dans les archives ; 11 tours en écart avec NBL-D28, 6 avec cette règle, dont un seul sur les MP. R02 § VI.7 p. 35 exclut les MP déchargées puis rechargées.
- **Décision** : pour chaque monde, les MP comptées sont les MP livrées moins celles que le même Marchand y recharge ce tour, sans priorité au stock ancien. Les chargements des autres joueurs ne comptent pas. Le barème et le plafond ne changent pas.
- **Amende** NBL-D28.

## NBL-D400 — Une flotte charge ou décharge non-convertis et convertis au même tour (acceptée le 24 décembre 2026)

- **Source** : 57 paires d'ordres exécutées par l'original et refusées chez nous.
- **Décision** : une flotte peut donner « C x N » et « C y C », ou « D x N » et « D y C ». Chaque ordre est servi dans la place qui reste, dans l'ordre du lot. « C x P » et « D x P », qui prennent déjà les deux, restent seuls, comme les robots.
- **Amende** NBL-D132.

## NBL-D448 — Tout chargeur déclaré peut prendre des robots (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : chargements.
- **Décision** (`complet/1`) : l'autorisation de charger des populations vaut pour les robots, quelle que soit la classe de celui qui charge.
- **Remplace** : NBL-D137 et NBL-D396 sur ce point.
- **Tests** : `tests/regles/test_regles_moteur_original.py` (`CargoRightTests`).

## NBL-D449 — Transférer vers toute flotte en orbite (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : transferts.
- **Décision** (`complet/1`) : des vaisseaux passent vers la flotte de n'importe qui, ou du neutre. Les transformations du Marchand aussi.
- **Tests** : `tests/regles/test_regles_code_source.py` (`CargoTests`).

## NBL-D464 — Cargaison perdue au prorata (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : combats, trous noirs.
- **Décision** (`complet/1`) : quand des vaisseaux disparaissent, la place perdue se partage entre les MP et les passagers, selon ce que la flotte porte.
- **Remplace** : les MP perdues d'abord : NBL-D115, NBL-D341, NBL-D350 et NBL-D376 sur ce point.
- **Tests** : `tests/regles/test_regles_trous_noirs_cargaisons.py`, `tests/regles/test_cargaison_change_de_proprietaire.py`.
