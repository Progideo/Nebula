# Missionnaire

Foi, conversions, martyrs et Jihad. [Toutes les décisions](README.md).

## NBL-D45 — Mondes du Missionnaire comptés à la mise au point (acceptée le 12 décembre 2026)

Les 5 points par tour et par monde possédé du Missionnaire se comptent
sur les propriétaires de l’état final du tour, après la capture, le
pillage et les cadeaux. Un monde pris au cours du tour rapporte dès ce
tour, un monde perdu au cours du tour ne rapporte rien. Miria possède
M0 et M1 et prend le monde neutre N par émigration : elle marque 15
points ce tour, puis 15 au tour suivant si rien ne change.

R02 § VI.4, p. 29, dit « 5 points par tour par monde possédé » sans
fixer l’instant du décompte. § VIII.1, p. 47, place la capture avant la
mise au point. Les scores déjà raccordés de l’Empereur et du Pirate se
lisent sur le même état final, et D09 compte déjà le tour de capture
comme premier tour de possession. Recommandation retenue selon la
consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m1--profil-missionnaire-possession1).

## NBL-D46 — L’émigration raccordée n’emmène que des non-convertis (acceptée le 12 décembre 2026)

L’ordre d’émigration du moteur (`emigrer_non_convertis`) correspond à
« M_m E x N M_n » de R02 § IV.2 (voir [l’émigration](../archives/emigration-trou-noir.md)) :
il n’emmène que des non-convertis. Tant que « E x C » et « E x P » ne sont
pas raccordés (lot M4), émigrer plus de populations que le monde n’a de
non-convertis est hors tranche : refus au dépôt
(`emigration_de_convertis_hors_tranche`, sur la somme des départs du
monde) et garde à la résolution. Les arrivées sont des non-convertis.
M_15, possédé par Maxtor, a 86 populations dont 12 converties à la Foi de
Miria : Maxtor peut émigrer jusqu’à 74 populations ; un ordre de 75, ou
deux ordres de 40, sont refusés. S’il émigre ses 74 non-convertis, les 12
convertis restent seuls et le monde passe à Miria à l’étape de capture.

Cette décision ne tranche pas la répartition de « E x P », que R02 laisse
au programme (« Le programme se fera un plaisir de choisir à votre
place »). Elle sera fixée avec le lot M4 ; l’analogue attesté le plus
proche est le chargement et le déchargement « C x P » / « D x P » de
§ V.3, qui conservent le rapport entre convertis et non-convertis
présents. Pour M_15, « E 43 P » donnerait alors environ 37 non-convertis
et 6 convertis. Recommandation retenue selon la consigne du propriétaire
du projet du 12 décembre 2026.

Mise à jour du 13 décembre 2026 : D46 reste la règle de
`missionnaire-convertis/1` et `missionnaire-conversion/1`. Dans
`missionnaire-emigration/1` (lot M4), « E x C » et « E x P » sont raccordés ;
« E x N » n’y emmène toujours que des non-convertis, mais un ordre qui en
demande trop n’est plus « hors tranche » : il est refusé au dépôt et gardé à la
résolution sous le code `emigration_non_convertis_insuffisants`, avec le même
pire cas de surpopulation. La répartition de « E x P » est fixée par
[NBL-D53](#nbl-d53--répartition-de--e-x-p--au-prorata-acceptée-le-13-décembre-2026)
(exactement 37 et 6 pour M_15), l’arrivée de convertis par
[NBL-D54](#nbl-d54--les-convertis-émigrés-restent-à-leur-foi-acceptée-le-13-décembre-2026).
Voir [le Missionnaire](../archives/missionnaire.md#m2--profil-missionnaire-convertis1).

## NBL-D47 — 1 point pour 10 convertis, au total de la galaxie (acceptée le 12 décembre 2026)

> **Amendée par NBL-D455** dans `complet/1`, le 26 décembre 2026.

Le motif « 1 point par tour pour 10 convertis possédés » porte sur le total
des convertis de la Foi du Missionnaire dans toute la galaxie, quel que
soit le propriétaire des mondes, arrondi à l’inférieur une seule fois.
Il se lit sur l’état final du tour, comme D45. Jason a 7 convertis sur son
monde M_1, 8 sur M_2 possédé par un Empereur et 5 sur M_3 possédé par un
autre Missionnaire : 20 convertis donnent 2 points, alors qu’un arrondi
par monde donnerait 0 + 0 + 0 = 0. Les 20 points supplémentaires d’un monde
entièrement converti restent réservés aux mondes qu’il possède, et se
comptent eux aussi à chaque tour, comme le résume la
[référence approuvée](../regles/reference-jeu-2002.md) (« Par tour, +5 par monde
possédé, +20 supplémentaires si entièrement converti ») : M0 entièrement
converti pendant 10 tours rapporte 200 points, et non une prime unique de 20.

R02 § VI.4, p. 29, compte « 10 convertis possédés » sans préciser le
monde ; les convertis d’un autre monde restent à la Foi du Missionnaire
(§ III.1.5 p. 8, notation `/12C:"Miria"` sur un monde de Maxtor).
Recommandation retenue selon la consigne du propriétaire du projet du
12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m2--profil-missionnaire-convertis1).

## NBL-D48 — La capture par conversion prime sur la capture ordinaire (acceptée le 12 décembre 2026)

À l’étape « Capture » (R02 § VIII.1, p. 47), un monde entièrement converti
après l’étape « Conversion » appartient au Missionnaire de cette Foi, avec ses
protections, quelles que soient les flottes en guerre présentes. La capture
ordinaire (§ VII.4) ne le prend ni ne le neutralise, qu’il vienne d’être
converti ou qu’il le soit déjà. Les enveloppes vides de ce monde suivent la
règle ordinaire, le monde étant compté au Missionnaire, dont les protections
deviennent des vaisseaux en guerre : leur attribution et leur posture suivent
NBL-D15 même dans un profil qui ne la reprend pas ailleurs (un seul camp en
guerre prend l’enveloppe, qui passe en guerre ; plusieurs camps la laissent
neutre). Un monde partiellement converti reste soumis à la capture ordinaire
et garde ses convertis.

E0, monde non protégé de l’Empereur E, compte 10 habitants. Miria y a
40 VC en guerre (10 conversions) et l’Empereur P 3 VC en guerre. La capture
ordinaire seule rendrait E0 neutre (deux camps en guerre) ; avec D48, E0 passe
à Miria. M0, monde de Miria entièrement converti, accueille seul P en
guerre : la capture ordinaire le donnerait à P ; avec D48, il reste à Miria.
Si M0 n’avait que 5 convertis sur 10, ils vaudraient 1,25 : 6 ou 7 convertis
après l’arrondi, M0 resterait partiellement converti et P le prendrait avec
eux (avec 9 convertis, 2,25 suffisent à convertir tout M0, qui reste à Miria).
Si E0 a 1 VP et 9 convertis de Miria, et qu’E vide sa flotte FE de 2 VC dans
les VP d’E0, E0 passe à Miria avec 3 VP et l’enveloppe FE, désormais en
guerre (`capture_flotte_vide`), au lieu d’un refus
`enveloppe_tierce_sur_monde_protege_hors_tranche` ; il en va de même d’une
enveloppe d’E restée du tour précédent.

R02 § VII.4, pp. 44–45, dit qu’un monde entièrement converti est
« automatiquement capturé » et qu’il « ne peut plus être capturé à moins de
déconvertir une partie de la population ou de robotiser le monde » ; § VI.4.2,
p. 30, le capture « avec ses protections » et § VII.3.4, p. 43, le fait même
chez un allié. Aucun passage ne règle l’ordre entre les deux captures au sein
de l’étape ; la lecture retenue est la seule qui respecte ces trois phrases.
§ VII.4 capture le monde « ainsi que toutes les flottes vides » ; D15 fixe
déjà le sort et la posture de ces enveloppes.
Recommandation retenue selon la consigne du propriétaire du projet du
12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m3--profil-missionnaire-conversion1).

## NBL-D49 — Ce que les convertis et la perte d’un monde font voir (acceptée le 12 décembre 2026)

Dans le rapport d’un tour, un Missionnaire voit, comme s’il y avait une
flotte, l’état final des mondes où se trouvent ses convertis en fin de tour et
de ceux où il en a perdu ce tour (Foi perdante d’un conflit, mortalité de
surpopulation, déconversion par PC depuis NBL-D57) : description du monde, convertis publiés, flottes en orbite et
captures. Cette vue ne crée aucune rencontre ni droit de messagerie. L’ancien
propriétaire d’un monde pris par conversion le voit aussi à la fin du tour,
même sans flotte sur place. Les autres règles de visibilité ne changent pas,
y compris pour une perte par capture ordinaire.

Maxtor possède M_15, où Miria a 12 convertis sans y avoir de flotte : Miria
reçoit la description de M_15 et ses flottes en orbite. Jason perd ses
40 convertis de N dans un conflit de Foi gagné par Miria : il reçoit l’état
final de N. Si M_15 devient entièrement converti, Maxtor voit M_15 passé à
Miria et la capture figure dans son rapport. Sans D49, Miria marquerait des
points pour des convertis qu’elle ne voit pas (motif `convertis` de D47) et
Maxtor perdrait un monde sans en être informé.

R02 § VI.4.3, p. 31, dit que les convertis « se font un plaisir d’informer le
missionnaire de tout ce qui s’y passe ». § IV.4, pp. 18–19, ne traite que des
statistiques d’espionnage, qui restent hors tranche. § VIII, p. 46, décrit le
compte rendu comme « la description de tous les mondes et flottes que vous
possédez ou que vous avez croisé ce tour-ci ». L’étendue exacte de
l’information est une convention du projet. Recommandation retenue selon la
consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m3--profil-missionnaire-conversion1).

## NBL-D50 — Mine prise par conversion et blocage repris à la capture (acceptée le 12 décembre 2026)

Dans `missionnaire-conversion/1`, bâti sur `mines-conventions/1`, une mine
prise par conversion suit D09 comme une mine prise par les forces : le
compteur du Missionnaire vaut 1, la capacité acquise et le stock restent au
monde, sans croissance, extraction ni palier au tour de la prise. Une mine
neutre entièrement convertie ouvre de même un compteur à 1. Un monde
entièrement converti n’est jamais neutralisé par la capture ordinaire
(D48), même s’il est minier et disputé. Le blocage industriel (IV.7) reste
relevé au poids 1 et fixe le budget des UP du tour ; à l’étape « Capture »,
un monde qui change de propriétaire, par conversion ou par capture
ordinaire, reprend son relevé face au nouveau propriétaire et à l’orbite de
cette étape, pour la seule activité de la mise au point. Une mine est
reprise de même (NBL-D51, révisée le 13 décembre 2026). Le tour suivant relève
de nouveau le blocage au poids 1.

E0, monde d’E sans protection, a 10 habitants, 10 industries et 20 MP.
Miria y a 40 VC en guerre : au poids 1, les 10 UP d’E sont bloquées. Les
10 conversions font passer E0 à Miria, dont les VC défendent désormais le
monde : 10 industries actives à la mise au point, au lieu d’un refus
`blocage_industriel_variable_hors_tranche` dans la base. Si P y a aussi
45 VC en guerre, E0 passe quand même à Miria (D48) et 45 − 40 = 5 industries
sont bloquées : 5 actives. Si E0 est une mine de capacité 2 au compteur 6,
Miria la prend au compteur 1 avec ses 20 MP, sans extraction ; au tour
suivant, compteur 2 et 22 MP.

R02 § VIII.1, pp. 46–47, place la production aux poids 6 et 7, la capture
après le poids 15 et l’activité à la mise au point ; § IV.7, pp. 21–22, ne
compte que les VC adverses en guerre ; § VI.4.2, p. 30, capture le monde
converti « avec ses protections ». Le point de départ du compteur (D09) et
la reprise du relevé sont des conventions du projet ; `blocage-industriel/1`
et ses successeurs refusaient tout changement du relevé : depuis
[NBL-D55](mondes.md#nbl-d55--blocage-dune-mine-et-relevé-repris-à-la-capture-dans-les-profils-ordinaires-acceptée-le-13-décembre-2026),
ils reprennent aussi le relevé à l’étape de capture. Recommandation
retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m3--profil-missionnaire-conversion1).

## NBL-D52 — Un monde de Foi suit les règles complètes de capture (acceptée le 13 décembre 2026)

Dans `missionnaire-conversion/1`, à l’étape « Capture », un monde où des
convertis sont présents après l’étape « Conversion », ou où un conflit de Foi
a eu lieu ce tour, suit les règles complètes déjà retenues ailleurs, au lieu
des refus de la base : ses enveloppes vides suivent NBL-D15 (un seul camp en
guerre les prend, en guerre ; plusieurs camps les laissent neutres), et une
mine disputée par plusieurs camps en guerre y est neutralisée comme dans
`neutralisation-mines/1` (stock et capacité acquise conservés, compteur
perdu, ni croissance ni extraction au tour). Les convertis restent au monde,
qui peut ensuite passer à leur Foi (D48, D50). Un monde sans converti ni
conflit garde les gardes de la base.

E0, mine d’E de capacité 2 avec 20 MP, a 10 habitants dont 9 convertis de
Miria ; E y a 12 VC en guerre, Jason 30 VC en guerre. Au tour 4, Miria
(potentiel 12) l’emporte sur Jason (8) et prend la mine au compteur 1. Au
tour 5, sans ordre, Jason l’emporte : ses 8 convertis rendent E0 partiellement
converti, et E et Jason en guerre le disputent à Miria. La base refusait
(`neutralisation_miniere_hors_tranche`) ; avec D52, E0 devient neutre avec
10 habitants, 20 MP et sa capacité 2. Au tour 6, Jason, seul en lice, convertit
tout E0 et le prend au compteur 1. De même, si E0 a 1 VP et l’enveloppe FE
d’E en paix, avec 9 convertis de Miria et 20 VC de Jason en guerre, FE devient
neutre au tour 4 quand Miria prend E0 (deux camps : ses VP et Jason) ; au
tour 5, Jason gagne le conflit, E0 reste à Miria et FE reste neutre, au lieu
du refus `enveloppe_plusieurs_camps_hors_tranche`.

R02 § VI.4.2, pp. 30–31, fait de la conversion et du conflit de Foi des étapes
automatiques ; § VII.4, p. 44, rend neutre un monde non protégé disputé
« ainsi que toutes les flottes vides » ; § III.1.6, p. 8, et § III.1.5, p. 7,
fondent la neutralisation des mines retenue par `neutralisation-mines/1`. Un
tour sans ordre ne doit pas sortir de la tranche du seul fait de ces étapes.
Appliquer D15 et la neutralisation à tout le profil aurait changé des cas
sans Missionnaire, que la recette garde égaux à la base ; les limiter aux
mondes pris par conversion au tour précédent demanderait une mémoire que
l’instantané n’a pas, et laisserait un monde partiellement converti amorcé
sous les refus. Le critère retenu se lit sur l’état du tour. Limite
connue : si la surpopulation d’ouverture tue les derniers convertis d’un
monde dont l’enveloppe a été neutralisée sous cette règle, ce monde reprend
les gardes de la base (voir le Missionnaire, limites M3). Recommandation
retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m3--profil-missionnaire-conversion1).

## NBL-D53 — Répartition de « E x P » au prorata (acceptée le 13 décembre 2026)

> **Remplacée par NBL-D445** dans `complet/1`, le 26 décembre 2026.

Dans `missionnaire-emigration/1`, l’ordre « M_m E x P M_n » emmène des
non-convertis et des convertis dans le rapport où ils sont présents au poids 5,
comme « C x P » et « D x P » de § V.3, sans tirage. Le calcul se fait monde de
départ par monde de départ, après l’ouverture (surpopulation comprise) : les
ordres « E x N » et « E x C » du même monde sont d’abord retirés de leur
catégorie ; il reste N’ non-convertis et C’ convertis. Les ordres « E x P » de ce
monde sont pris dans l’ordre de leurs identifiants, et la part convertie de leur
cumul est `P × C’ / (N’ + C’)` arrondie au plus proche, la demi-unité allant aux
non-convertis ; chaque ordre reçoit l’écart de ce cumul avec celui de l’ordre
précédent. Le total ne dépend que de la somme des ordres, jamais de l’ordre de
saisie, et aucune catégorie ne peut être dépassée. Convention du projet : entre
plusieurs « E x P » d’un même monde, ce cumul par identifiant d’ordre décide seul
quel ordre emporte un converti arrondi, et donc vers quelle destination il part ;
l’aperçu et la résolution appliquent la même fonction (`emigration_parts`).

M_15, monde de Maxtor, a 86 habitants dont 12 convertis de Miria : « E 43 P »
emmène 43 × 12 / 86 = 6 convertis et 37 non-convertis ; vers un monde neutre,
Maxtor (37) l’emporte sur la Foi de Miria (6, NBL-D54). Un monde de 4 habitants
dont 2 convertis : « E 1 P » emmène 1 non-converti (0,5 → 0), « E 3 P » 2
non-convertis et 1 converti (1,5 → 1) ; deux ordres « a » et « b » d’une
population chacun donnent un cumul de 0 puis de 1 converti, porté par « b ».
E0, 10 habitants dont 4 convertis, avec « E 2 C » et « E 4 P » : il reste 6 N et
2 C, et « E 4 P » emmène 3 N et 1 C.

R02 § IV.2, p. 15, laisse le choix au programme ; § V.3, p. 24, conserve le
rapport pour les ordres « P » de chargement et de déchargement. Un arrondi
déterministe, plutôt qu’un tirage, garde l’aperçu exact, ne crée aucune clé de
tirage nouvelle et laisse le rejeu indépendant de l’ordre de saisie ; la
demi-unité aux non-convertis évite qu’un « E x P » serve davantage une Foi
étrangère que le strict rapport. Le refus au dépôt de « E x N » et « E x C »
au-delà de leur catégorie, dans le pire cas de surpopulation (tous les
excédentaires tirés dans cette catégorie, puis morts), suffit : la part de
« E x P » ne dépasse jamais ce qui reste, puisque le budget du poids 3 borne
déjà toutes les émigrations par la population. Recommandation retenue selon la
consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m4--profil-missionnaire-emigration1).

## NBL-D54 — Les convertis émigrés restent à leur Foi (acceptée le 13 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D474.**

Dans `missionnaire-emigration/1`, seul le propriétaire du monde de départ
donne l’ordre « E x C » ou « E x P », mais les convertis émigrés restent à la
Foi du monde de départ. Au poids 5, ils comptent pour cette Foi et non pour le
donneur d’ordre : sur un monde neutre, la Foi capture avec la même règle de
majorité et d’égalité que les autres émigrants (§ IV.2, § VII.4). À l’arrivée,
ils rejoignent les convertis de leur Foi. S’ils arrivent sur un monde qui porte
une autre Foi, ou si deux Foi arrivent au même tour, les Foi présentes restent
côte à côte jusqu’à l’étape « Conversion » du même tour, où elles entrent dans
le conflit A3 déjà raccordé (`resolve_faith`) avec leurs convertis présents et
leurs VC en guerre ; les convertis des Foi perdantes redeviennent des
non-convertis (`convertis_perdus`). La visibilité reste celle de D49 : le
donneur d’ordre voit le monde d’arrivée comme pour toute émigration, et rien
de plus ; la Foi le voit par ses convertis, présents ou perdus.

Au dépôt, le donneur ne compte une cible neutre ou inconnue comme capture
potentielle que si ses propres émigrants (ses non-convertis, plus les convertis
de sa propre Foi s’il est Missionnaire) l’emportent strictement sur la part de
chaque autre Foi de son lot, calculée avec D53 sur les non-convertis et
convertis connus, dans tous les cas de surpopulation d’ouverture. En cas
d’égalité ou de Foi gagnante, la cible n’est pas une capture potentielle : un
transfert de VC vers les VI ou les VP de ce monde est refusé dès le dépôt
(`protection_de_monde_neutre_hors_tranche`, le code que lève la résolution sur un
monde encore neutre au poids 11), comme les transferts depuis ce monde et les
chargements de MP qui en dépendent. Les émigrants des autres joueurs restent,
comme dans la base, une condition vérifiée au poids 5. E0, monde de Maxtor, a
10 habitants dont 4 convertis de Miria et sa flotte FE est en orbite de N :
avec « E 4 P » (2 N et 2 C) ou « E 2 N » et « E 2 C », N reste neutre et
« FE transférer 1 VC vers VI » est refusé au dépôt ; avec « E 3 C » seul, N
passe à Miria et le même transfert, qui lui donnerait des protections, est
refusé ; avec « E 3 N » et « E 2 C », Maxtor l’emporte et le transfert est
recevable.

Maxtor émigre de E0 vers N, neutre et vide : avec « E 2 N » et « E 3 C » de
convertis de Miria, Miria prend N (3 contre 2) ; avec 3 et 3, N reste neutre ;
si K, propriétaire de K0, émigre 3 non-convertis de K0 vers N au même tour que
« E 3 C », il y a égalité entre K et la Foi de Miria, pas avec Maxtor. P0, monde de P, a
10 habitants dont 5 convertis de Jason ; Maxtor y émigre 3 convertis de Miria :
P0 a 13 habitants et reste à P. À l’étape « Conversion », Jason a 5 + 1,25 et
Miria 3 + 0,75 convertis potentiels ; avec 6 contre 3, Jason garde ses convertis
avec 5 chances sur 6 et les 3 convertis de Miria redeviennent des
non-convertis, sinon Miria garde 3 convertis et Jason perd ses 5. Si Maxtor
émigre 3 convertis de Miria et K, Missionnaire, 2 convertis de Jason vers N
neutre, Miria prend N au poids 5 (3 contre 2) et le conflit A3 de l’étape
« Conversion » décide des convertis qui y restent ; ses chances dépendent des
arrondis de conversion de chaque Foi (avec deux arrondis vers le bas, 3 contre 2,
Miria l’emporte 7 fois sur 10).

R02 § IV.2, p. 15 : « c’est le propriétaire des convertis émigrés qui capture
le monde s’il est neutre (i.e. pour résoudre l’émigration, on considère que
c’est le propriétaire des convertis qui a émigré) ». § VI.4.2, pp. 30–31, fait
du conflit de Foi la conséquence de « convertis de plusieurs missionnaires […]
sur un même monde », chaque Missionnaire convertissant « comme s’il était seul »
avant le tirage ; § VIII.1, p. 46, limite la « résolution des conflits issus de
l’émigration » au poids 5 à la détermination du propriétaire. Résoudre le
conflit dès le poids 5 aurait demandé un second tirage A3 au même tour et
privé les nouveaux venus de leur conversion. § IV.2 p. 14 fait rapporter les
émigrants « au joueur qui les a envoyés » : la base l’applique au donneur
d’ordre, et D49 informe la Foi. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m4--profil-missionnaire-emigration1).

## NBL-D56 — Qui décharge des PC, où et combien (acceptée le 13 décembre 2026)

Dans `missionnaire-deconversion/1`, l’ordre structuré `decharger_pc`
(correspondance historique « F_f D (x) PC ») est donné par le propriétaire de
la flotte, quelle que soit sa classe, sur le monde ordinaire de son orbite,
quel qu’en soit le propriétaire : le sien, celui d’un autre joueur, un monde
neutre ou inhabité. Il prend x MP de la cargaison au poids 9, après les
déchargements de MP du poids 8 ; sans x, toute la cargaison restante. Les PC
sont consommés : ils ne s’ajoutent jamais au stock du monde. Une flotte reçoit
au plus un ordre de PC par tour, comme pour les MP (`ordres_mp_multiples_hors_tranche`).
Au dépôt, x ne doit pas dépasser la cargaison connue, diminuée des MP déchargées
au poids 8 (toute la cargaison connue pour un déchargement de MP sans quantité)
et, si la flotte sonde au poids 2, réduite au pire cas de D10 (VC restants plus
VT, le CAR valant au moins 1) : sinon refus `cargaison_pc_insuffisante`, le code
que lève la résolution. Sans x, rien ne peut dépasser : s’il ne reste rien,
l’ordre échoue (`aucun_pc_a_decharger`) sans faire échouer le tour.

FE, flotte de Maxtor de 3 VC et 2 VT, porte 5 MP en orbite d’E0 : « FE D 3 PC »
laisse 2 MP à bord et E0 garde ses 20 MP au sol ; « FE D 3 MP » puis
« FE D 3 PC » est refusé au dépôt (5 − 3 = 2) ; « FE D MP » puis « FE D PC »
est recevable et le second ordre échoue sans effet. Si FE n’a que 2 VC, 0 VT et
2 MP et sonde un voisin, « FE D 2 PC » est refusé (une seule MP survit au
sondage), « FE D 1 PC » et « FE D PC » sont recevables.

R02 § V.3, p. 24 : « F_f D (x) PC : la Flotte f Décharge x MP sous forme de PC.
Si x n’est pas spécifié, tous les MP transportés sont déchargés » et « Il est
possible de décharger des MP sur n’importe quel monde » ; les restrictions de
propriétaire ou de déclaration ne visent que les populations et les robots.
§ VI.4.3, p. 31 : « il est possible à une flotte transportant des MP de
décharger ceux-ci sous forme de Produits de Consommation » et « Les MP sont
ensuite perdus. Ils sont consommés par la population ». § VIII.1, p. 46, place
le poids 9 après le poids 8. Le refus au dépôt du pire cas reprend la parité de
`logistique-mp/1` et de D10. Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m5--profil-missionnaire-deconversion1).

## NBL-D57 — Un tirage par PC, monde par monde (acceptée le 13 décembre 2026)

À la « Résolution des déchargements de PC », les PC déchargés sur un même monde
sont mis en commun et numérotés dans l’ordre des identifiants de flotte, puis
dans la flotte. Chaque PC fait un tirage de borne 2, succès sur 0, clé
`(partie, tour, "9", "deconversion", monde, rang)`, et un succès déconvertit un
converti, qui devient non-converti. Dès qu’il ne reste plus de converti, les PC
suivants sont perdus sans tirage, le résultat étant certain ; sur un monde sans
converti, aucun tirage n’est fait. Si plusieurs Foi sont présentes (convertis
arrivés au poids 5, NBL-D54), le converti perdu est tiré uniformément parmi les
convertis restants (clé `deconversion_foi`, même rang, borne égale à leur
nombre, Foi dans l’ordre de leurs identifiants) ; une Foi seule restante n’entre
dans aucun conflit, et les autres entrent dans le conflit A3 de l’étape
« Conversion » avec ce qui leur reste. Un PC est efficace s’il a déconverti ;
les autres sont inutilisés. Les points de § VI.7 (+15 par PC efficace, +1 par
PC inutilisé) ne reviennent qu’au Marchand, que la base n’admet pas
(`classe_hors_tranche`) : ils restent hors tranche, et aucune autre classe ne
marque de point pour des PC. L’attribution des PC efficaces aux flottes par
rang (événement interne `pc_efficaces`) est prête pour ce décompte.

E0, monde de Maxtor, a 10 habitants dont 4 convertis de Miria. « FE D 3 PC »
avec les tirages succès, échec, succès déconvertit 2 convertis : il en reste 2,
qui valent 0,5 conversion à l’étape « Conversion ». « FE D PC » sur 5 MP, avec
quatre succès, retire les 4 convertis au rang 3 ; le cinquième PC n’est pas tiré.
Avec 3 convertis, FE (3 PC) et FP (2 PC) : rangs 0 à 2 pour FE, 3 et 4 pour FP ;
succès, échec, succès, succès retirent le dernier converti au rang 3, FE a 2 PC
efficaces, FP 1, et son second PC est perdu sans tirage, quels que soient les
identifiants des ordres. Sur P0, 5 convertis de Jason et 3 de Miria arrivés au
poids 5 : deux succès tirent sur 8 puis sur 7 convertis ; un tirage de 6 retire
un converti de Miria (J J J J J M M M), puis 0 un de Jason : il reste J 4 et M 2.

R02 § VI.4.3, p. 31 : « Les MP déchargés de cette façon ont chacun une chance sur
deux de déconvertir un converti ». Un tirage par PC suit la lettre (« chacun »),
garde le journal lisible et rejouable PC par PC, et donne directement les PC
efficaces de § VI.7 ; un tirage binomial unique demanderait une borne en 2ⁿ et
une convention pour répartir le résultat entre flottes. La mise en commun par
monde et la numérotation par flotte rendent le résultat indépendant de l’ordre de
saisie. § VIII.1, p. 46 : « On note juste les déchargements. Rien ne se passe »,
puis « On détermine quels sont les PC qui déconvertissent ou non ». Le tirage
uniforme entre Foi est une convention du projet : R02 ne prévoit pas plusieurs
Foi hors de l’étape « Conversion ». Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m5--profil-missionnaire-deconversion1).

## NBL-D58 — Monde déconverti et règles complètes de capture (acceptée le 13 décembre 2026)

Dans `missionnaire-deconversion/1`, la déconversion ne change jamais le
propriétaire au poids 9. Un monde entièrement converti qui perd des convertis
le reste seulement si l’étape « Conversion » le convertit de nouveau en entier ;
sinon D48 ne le protège plus et il suit la capture ordinaire avec les convertis
qui lui restent. Comme un ordre peut maintenant retirer tous les convertis d’un
monde, le critère de D52 (convertis présents ou conflit de Foi au tour) ne
suffit plus : dans ce profil, les règles complètes de capture valent pour tous
les mondes — enveloppes selon D15, neutralisation d’une mine disputée comme dans
`neutralisation-mines/1`, et enveloppes sur un monde neutre protégé comme dans
`enveloppes-protections-neutres/1`. Pour tout lot que M4 résout, le résultat est
identique ; seuls des refus de la base à l’étape de capture disparaissent.

M0, monde de Miria entièrement converti (10 convertis), accueille FE de Maxtor
en guerre avec 8 MP : sans PC, M0 reste à Miria (D48). « FE D PC » avec huit
succès laisse 2 convertis, qui valent 0,5 conversion arrondie vers le bas :
Maxtor prend M0 avec ses 2 convertis de Miria, qui perd 20 points de monde
converti et 5 de monde possédé ; si M0 a 1 VP, il reste à Miria. Avec un seul
succès, 9 convertis valent 2,25 et M0 redevient entièrement converti. N, neutre,
porte 3 convertis de Miria, une enveloppe de K et des VC en guerre de P et de
Maxtor : P décharge 3 PC, tous efficaces, et l’enveloppe devient neutre (D15) ;
au tour suivant, sans ordre et sans converti, M4 lèverait
`enveloppe_plusieurs_camps_hors_tranche`, M5 se résout. Un monde neutre protégé
dont les convertis disparaissent n’est plus pris par sa Foi et garde ses
enveloppes neutres au lieu du refus `enveloppe_protection_neutre_hors_tranche`.

R02 § VII.4, p. 44 : un monde entièrement converti « ne peut plus être capturé à
moins de déconvertir une partie de la population » ; § VII.4, p. 44, rend
neutre un monde disputé « ainsi que toutes les flottes vides ». D52 écartait
l’extension à tout le profil pour garder M3 égal à sa base ; ici, la recette
compare M5 à M4 et ne change que des refus. Limiter l’extension aux mondes
déconvertis au tour ne suffirait pas : le tour suivant, sans ordre, n’en garde
aucune trace. Recommandation retenue selon la consigne du propriétaire du projet
du 12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m5--profil-missionnaire-deconversion1).

## NBL-D59 — Ce que le Missionnaire paie pour ses tirs (acceptée le 13 décembre 2026)

Dans `missionnaire-penalites/1`, le Missionnaire peut donner les tirs de la
base : tir direct, tir conditionnel et tir sur protections. Il perd 1 point
par vaisseau qu’il détruit au poids 14 : VC et VT d’une flotte visée par un
tir isolé, direct ou conditionnel déclenché, et VI ou VP d’un monde visé par un
tir sur protections. Les MP perdues avec une cargaison ne sont ni un vaisseau,
ni une population, ni une industrie : elles ne coûtent rien. Un tir conditionnel
non déclenché ne détruit rien. Les vaisseaux que le Missionnaire perd ne lui
coûtent rien, et aucune autre classe ne gagne ni ne perd de point pour un tir.
La somme est publiée dans son seul rapport privé sous le motif
`destructions_en_combat` (« Destructions en combat »), uniquement quand elle
n’est pas nulle, pour qu’un tour sans tir du Missionnaire garde exactement le
score de M5. Une autre Foi n’est pas une exception. Le Jihad (M7) n’existe pas
dans ce profil : l’exception « sauf s’il a déclaré le Jihad à cet adversaire »
ne s’applique jamais ; `destruction_penalties` reçoit déjà la table des cibles
de Jihad (toujours vide ici) et le joueur visé de chaque destruction.

Miria (M, ATT 1) a FM, 4 VC, en orbite d’E0, avec FE, 6 VC de Maxtor (DEF 1),
et 2 VP sur E0. « FM * FE » : 4 × 50 / 100 = 2 touches, 2 VC détruits, motif −2 ;
le score de Miria passe de 40 à 43 (5 pour M0, −2) au lieu de 45. « FM * M »
détruit les 2 VP : −2. « FM ? FE » ne coûte rien si Maxtor ne tire pas ; si
« FE * FM » part, FM perd 3 VC sans pénalité et sa riposte coûte 2 points. Sur
FE de 2 VC, 4 VT et 4 MP, le même tir détruit 2 VC, 1 VT et 1 MP : −3.

R02 § VI.4, p. 29 : « Il perd un point par vaisseau, population ou par industrie
qu’il détruit en combat sauf s’il a déclaré le Jihad à cet adversaire » ;
§ VII.1.1, p. 36, appelle les VI et VP « vaisseaux de protection » ; § VII.1.2,
pp. 36–38, distingue les vaisseaux détruits de la cargaison. Publier le motif
même à zéro ajouterait une ligne à chaque rapport sans information, et casserait
l’égalité avec M5 que la recette vérifie. Recommandation retenue selon la
consigne du propriétaire du projet du 12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m6--profil-missionnaire-penalites1).

## NBL-D60 — Part du Missionnaire dans un tir concentré (acceptée le 13 décembre 2026)

> **Remplacée par NBL-D438** dans `complet/1`, le 26 décembre 2026.

Quand plusieurs tirs visent la même flotte, D11 calcule une seule perte commune
sans l’attribuer aux tireurs. Dans `missionnaire-penalites/1`, cette perte (VC
et VT) est répartie entre les flottes tireuses au prorata de leur puissance
exacte, VC × CAtt + VT × 30, la grandeur que D11 additionne : chacune reçoit la
partie entière de sa part, puis les unités restantes vont aux plus grands
restes, à égalité dans l’ordre des identifiants de flotte. La somme des parts
vaut toujours la perte. Chaque Missionnaire perd 1 point par vaisseau de ses
parts ; la répartition ne change ni la perte ni le score des autres classes.
Elle est déterministe, sans tirage, et ne dépend pas de l’ordre de saisie.

FM (Miria, 4 VC, puissance 200) et FP (un Empereur, 3 VC, 150) tirent sur
FE (9 VC) : 3,5 → 4 touches, 4 VC détruits. Parts exactes 2,29 et 1,71 : 2 et 1,
le reste va à FP (0,71 > 0,29) ; Miria perd 2 points. FM (4 VC) et FJ (Jason, Missionnaire,
2 VC) : 3 vaisseaux détruits, 2 pour Miria, 1 pour Jason. FM et FJ à 1 VC chacun :
1 vaisseau détruit, restes égaux, FJ passe avant FM : Jason perd 1 point, Miria 0.

R02 § VI.4, p. 29, compte ce que le Missionnaire « détruit » ; R02 ne prévoit pas
de tir concentré (D11 est une convention du projet) et D11 réserve la
répartition entre tireurs. Le prorata des puissances suit la formule de
§ VII.1.2 ; refuser un tir concentré avec un Missionnaire ne pourrait se faire
qu’à la résolution, car les tirs des autres joueurs ne sont pas connus au dépôt,
et compter toute la perte à chaque Missionnaire ferait payer plus que ce qui est
détruit. Recommandation retenue selon la consigne du propriétaire du projet du
12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m6--profil-missionnaire-penalites1).

## NBL-D62 — L’ordre « J:j » et le délai de cinq tours (acceptée le 13 décembre 2026)

Dans `missionnaire-jihad/1`, le Missionnaire déclare le Jihad par l’ordre
structuré `declarer_jihad` (sujet : lui-même ; cible : le pseudonyme du joueur
visé), correspondance historique « J:j », au poids 1. La déclaration est
immédiatement active : elle vaut pour les tirs du poids 14 du même tour. Elle
remplace la précédente (un seul Jihad à la fois) et reste active, sans ordre,
jusqu’à la suivante ; aucun ordre ne lève un Jihad. Une nouvelle déclaration
n’est admise qu’à partir du tour T + 5, T étant le tour de la déclaration en
cours : le Jihad a alors été actif pendant cinq tours complets (T à T + 4).
Viser à nouveau la cible en cours est refusé, quel que soit le tour : l’ordre
serait sans effet. Un seul ordre « J:j » par Missionnaire et par tour.

La cible doit être un autre joueur que le Missionnaire a rencontré (rencontres
publiées dans son rapport du tour précédent) ; une autre Foi peut être visée.
R02 ne l’exige pas, mais le projet ne permet de nommer que les joueurs connus
(NBL-D02, [déclarations du poids 1](../archives/declarations-poids-un.md)) : un pseudonyme
inconnu, le sien ou un joueur jamais rencontré reçoivent le même refus,
`cible_de_jihad_non_autorisee`, sans divulgation. Les autres refus portent le
même code au dépôt et à la résolution, calculés par la même fonction sur le
registre d’ouverture : `jihad_reserve_au_missionnaire`,
`jihad_deja_declare_a_cette_cible`, `changement_de_jihad_trop_tot`,
`declarations_de_jihad_multiples` ; la résolution refuse une cible qui n’est
pas un autre joueur (`cible_de_jihad_invalide`) sans vérifier la rencontre, que
le dépôt garantit. Le Jihad en cours (cible, tour de déclaration) vit dans
l’instantané (`Snapshot.jihad`, `Resolution.jihad`), le point de reprise et le
dossier de rejeu.

Miria déclare « J:E » au tour 4 : actif dès le poids 1 du tour 4. « J:P » est
refusé aux tours 5 à 8 (`changement_de_jihad_trop_tot`) et admis au tour 9 ;
le registre devient alors (Miria, P, 9). « J:E » au tour 9 est refusé
(`jihad_deja_declare_a_cette_cible`).

R02 § VI.4.1, p. 29 : « L’ordre de déclaration de Jihad est le suivant : J:j » ;
« Le missionnaire peut changer son Jihad 5 tours après l’avoir déclaré. Il n’y a
pas de limite au nombre de Jihads pouvant être déclarés sachant que la
déclaration de Jihad envers un ennemi annule la précédente déclaration (un seul
Jihad à la fois) » ; § VIII.1, p. 46 : les déclarations « sont immédiatement
actives » ; annexe « Liste des ordres » : « J:j le Jihad est déclaré au joueur j
(réservé au missionnaire) ». Compter « 5 tours après » à partir du tour suivant
la déclaration (T + 6) ou permettre de renouveler la même cible n’apporterait
rien que le texte ne dise. Recommandation retenue selon la consigne du propriétaire du projet du
12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m7--profil-missionnaire-jihad1).

## NBL-D63 — Le +4 en ATT ne vaut que contre la cible du Jihad (acceptée le 13 décembre 2026)

Quand un Missionnaire en Jihad tire au poids 14 sur une unité de sa cible, son
niveau d’ATT est augmenté de 4, au-delà de son maximum de 10 : tir direct, tir
conditionnel déclenché, part d’un tir concentré (D11, et la répartition D60 lit
la même puissance) et tir sur protections. L’unité est celle de la cible quand
la flotte visée lui appartient, ou quand le monde dont on tire les VI et VP lui
appartient, propriétaires lus avant les tirs. Le CAtt des niveaux 13 et 14 suit
la règle du tableau, « augmenté d’un dixième » : arrondi de 50 × 1,1^(n − 1),
soit 157 et 173, comme les niveaux 1 à 12 (50 à 143). Les VT gardent leur CAtt
de 30. La cible n’a aucun bonus contre le Missionnaire. Les vaisseaux d’un
autre joueur et les protections d’un autre propriétaire, même sur un monde
corrompu, sont tirés sans bonus : le texte réserve le +4 au tir « contre son
ennemi », « lorsqu’il tire sur son Jihad », alors que la corruption n’étend
que les points (NBL-D64).

FM, 4 VC de Miria (ATT 1), tire sur FE, 6 VC d’E (DEF 1) : sans Jihad,
4 × 50 / 100 = 2 VC détruits ; en Jihad contre E, ATT 5 (CAtt 73),
4 × 73 / 100 = 2,92 → 3. À ATT 10 sur 20 VC : 4 × 118 = 4,72 → 5, en Jihad
4 × 173 = 6,92 → 7. Sur 6 VP d’E0 (monde d’E) : 2 sans Jihad, 3 en Jihad ; sur
6 VP de P0, monde de P qu’E a possédé 5 tours : 2. FM (ATT 5 en Jihad, 292) et
FP, 3 VC d’un Empereur (150), sur FE : 4,42 → 5 VC ; parts D60 3,30 et 1,70,
soit 3 et 2.

R02 § VI.4.1, p. 29 : « Lorsque le missionnaire déclare le Jihad, il dispose de
+4 en ATT contre son ennemi, quel que soit son niveau d’ATT. Ainsi un
missionnaire peut avoir une ATT de 10. Dans ce cas lorsqu’il tire sur son Jihad,
il a une ATT de 14 » ; § IV.3.2, p. 16 : tableau du CAtt et sa règle.

Le +4 peut vider une flotte de la cible que M6 laisserait en vie ; la base
refuse alors le tour à la résolution : `combat_flotte_detruite_hors_tranche`,
ou `fuite_flotte_detruite_hors_tranche` si la flotte visée fuit (R02 § VII.1.6).
Pour qu’un lot accepté ne lève jamais à la résolution, le profil M7 refuse au
dépôt, avec le code `tir_en_jihad_destruction_complete_hors_tranche`, le tir
direct ou conditionnel du Missionnaire sur une flotte de sa cible de Jihad
(registre d’ouverture, ou déclaration du même lot, qui le remplace au poids 1)
quand, au pire cas, ses pertes avec le +4 atteignent la taille publiée de cette
flotte (`TotalFleet`). Même formule que la résolution (puissance exacte, un seul
arrondi, D11 pour plusieurs flottes du Missionnaire sur la même cible) ; pire
cas pour la cible : son DEF publié au Missionnaire (renseignement ALI), sinon
DEF 1, le plus fort des coefficients VC et VT (70), cargaison pleine
(coefficient doublé) et pas de fuite (qui divise la défense par deux, donc
couvre la variante de fuite). Côté tireur : son ATT après la recherche ATT de son
lot, comptée comme acquise, et ses flottes publiées augmentées des
constructions et transferts de son lot vers elles, comptés comme des VC. La
garde ne lit que ce que le Missionnaire connaît déjà et ne révèle rien. Ainsi,
4 VC de Miria (ATT 1) en Jihad contre E depuis le tour 1 : « FM * FE » sur 3 VC
d’E (DEF 1) touche 3, soit 6 pertes au pire cas doublé : refusé au dépôt pour
une flotte FE de 6 VC ou moins, admis à partir de 7. Restent, comme dans M6
pour un tir sans bonus, les limites de la base que le dépôt d’un joueur ne peut pas voir : les ordres des
autres joueurs, transferts du poids 11 qui allègent la flotte visée ou
alimentent celle du Missionnaire, tirs concentrés de plusieurs joueurs (D11)
sur la même flotte ; la base refuse alors le tour à la résolution, comme M6.
Les autres profils ne changent pas.

Lecture alternative, que le propriétaire du projet peut arbitrer : « son
Jihad » de § VI.4.1 désignerait tout ce qui rapporte en Jihad (§ VI.4.1, mondes
corrompus), et le +4 vaudrait aussi pour les tirs contre des tiers sur un monde
corrompu par la cible. La lecture retenue reste littérale : le +4 ne vaut que
contre l’« ennemi ». Recommandation retenue selon la consigne du propriétaire du
projet du 12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m7--profil-missionnaire-jihad1).

## NBL-D64 — Points du Jihad et vaisseaux d’un monde corrompu (acceptée le 13 décembre 2026)

Un Missionnaire en Jihad gagne 2 points par vaisseau qu’il détruit au poids 14
(VC, VT, VI, VP, comptés comme en D59, parts de D60 comprises) quand ce vaisseau
appartient à sa cible, ou quand il se trouvait sur un monde corrompu par sa
cible (NBL-D65) : flotte en orbite de ce monde, ou protections de ce monde, quel
que soit leur propriétaire. Une destruction en Jihad ne coûte jamais le point de
D59 ; les autres destructions du Missionnaire le coûtent toujours. Les gains sont
publiés dans son seul rapport privé sous le motif `destructions_en_jihad`
(« Destructions en Jihad »), s’il n’est pas nul. La table des cibles du point
d’extension `destruction_penalties` de M6 est remplie, et les destructions en
Jihad lui sont retirées avant le décompte. La corruption est lue au poids 14 :
compteurs d’ouverture et propriétaire de ce moment, sur le monde du tir que
chaque destruction porte (monde visé, ou orbite de la flotte visée avant les
tirs), jamais déduit de l’identifiant de la cible.

Miria, en Jihad contre E : « FM * FE » détruit 3 VC, +6, aucune pénalité, score
40 + 5 + 6 = 51. « FM * FP » sur FP de P en orbite d’E0 (monde d’E) détruit
2 VC : +4. Le même tir en orbite de N, neutre et sans historique : −2 ; si E a
été le premier propriétaire de N ou l’a possédé 5 tours : +4 ; 4 tours : −2.

R02 § VI.4, p. 29 : « Contre l’adversaire à qui il a déclaré le Jihad : 2 points
par population ou vaisseau ennemi ou industrie détruit » ; « Il perd un point
[…] sauf s’il a déclaré le Jihad à cet adversaire » ; § VI.4.1 : « En Jihad le
missionnaire gagne des points en détruisant des vaisseaux appartenant à son
ennemi mais aussi en détruisant des vaisseaux et populations situés sur un monde
ayant été corrompu par son ennemi ». Les vaisseaux d’un tiers sur un monde
corrompu ne sont pas « à cet adversaire » : les compter +2 − 1 = +1 ferait payer
au Missionnaire une destruction que § VI.4.1 range dans le Jihad ; ne leur
donner que −1 effacerait la seconde moitié de la phrase. Recommandation retenue selon la consigne du propriétaire du projet du
12 décembre 2026.
Voir [le Missionnaire](../archives/missionnaire.md#m7--profil-missionnaire-jihad1).

## NBL-D65 — Compteurs de corruption et indication dans le compte rendu (acceptée le 13 décembre 2026)

Le registre du Jihad garde, par monde, son premier propriétaire et, par joueur,
le nombre de tours où il l’a possédé, non forcément consécutifs. Au lancement du
profil (`provision_pilot`, ou un instantané amorcé par un constructeur de
confiance), chaque monde possédé a son propriétaire actuel pour premier
propriétaire, sans tour compté, et un monde neutre n’a pas d’historique. Au
tour 1 de `provision_pilot`, c’est exact : les mondes possédés sont les mondes
de départ, qu’aucun autre joueur n’a possédés. Limite : l’amorçage d’un
instantané en cours de partie, lui, déclare le propriétaire actuel « premier
propriétaire » même si le monde a été pris à un autre ; les tours de
possession repartent de zéro, et un monde neutre y perd son historique
(premier capteur, tours de possession). Le passé est donc écrasé, pas
reconstitué. Ce lot n’amorce le registre qu’au lancement du profil. À la mise au point, chaque monde possédé dans l’état final
ajoute 1 au compteur de son propriétaire ; un monde sans premier propriétaire
reçoit le premier preneur des captures du tour (émigration, conversion, capture
ordinaire), sinon son propriétaire final. Un monde est corrompu par un joueur
s’il en est le premier propriétaire, le propriétaire actuel ou s’il l’a possédé
5 tours ou plus. Les compteurs suivent l’instantané, le point de reprise, le
rejeu et le pilote ; l’ouverture d’un tour refuse un registre différent du
résultat précédent.

Seul le Missionnaire en Jihad reçoit, dans son rapport, sa cible, le tour de sa
déclaration et le premier tour où il peut la changer, et la liste des mondes
qu’il voit ce tour (ceux qui reçoivent un détail dans son rapport) et que sa
cible a corrompus, lus après la mise au point. Le rapport web l’affiche juste
sous le nom du monde : « Monde corrompu par E · Jihad ». Les autres joueurs, la
cible comprise, ne reçoivent ni le Jihad, ni la corruption, ni les compteurs ;
leurs rapports sont identiques avec ou sans Jihad. Publier la corruption à tous
les joueurs, ou vis-à-vis de tous, révélerait l’historique de possession des
mondes à des joueurs qui n’en tirent aucun effet.

Miria, en Jihad contre E depuis le tour 2, a FM en orbite d’E0 (monde d’E) ; M0,
son monde, a été possédé 5 tours par E ; P0 a E pour premier propriétaire. Son
rapport porte « E, tour 2, changement au tour 7 » et les mondes E0 et M0 ; P0,
qu’elle ne voit pas, n’y figure pas. Un monde possédé par A, puis B, A, B, A, un
tour neutre, A et B, a les compteurs A : 4 et B : 3.

R02 § VI.4.1, p. 29 : « Un monde est corrompu si l’une des conditions suivantes
est respectée : L’ennemi a été le premier à capturer le monde ; L’ennemi est le
propriétaire actuel du monde ; L’ennemi a possédé 5 tours ou plus le monde (pas
forcément consécutivement). Un tel monde est indiqué clairement dans le CR du
joueur juste en-dessous du nom du monde » ; § VIII.1, p. 47, mise au point :
« On augmente les compteurs (possession, corruption de mondes) ».

Lecture retenue, « premier capteur = premier propriétaire » : les mondes de
départ, attribués à la création, sont comptés comme pris par leur premier
propriétaire, si bien qu’un monde de départ reste corrompu à vie par lui, même
après l’avoir perdu. Autre lecture possible, que le propriétaire du projet peut
arbitrer : « capturer » ne viserait que la prise d’un monde par capture
(émigration, conversion, capture ordinaire), et un monde de départ n’aurait pas
de premier capteur tant qu’il n’est pas pris. Cas limite : un monde neutre
capturé puis neutralisé dans le même tour (neutre dans l’état final) ne reçoit
pas de premier propriétaire à la mise au point ; le preneur suivant le
deviendra (`settle_counters`). Recommandation retenue selon la consigne du
propriétaire du projet du 12 décembre 2026.

Voir [le Missionnaire](../archives/missionnaire.md#m7--profil-missionnaire-jihad1).

## NBL-D130 — Lot C5 : nouveau profil `missionnaire-cargaison/1` (acceptée le 14 décembre 2026)

Le lot C5 (convertis transportés, [plan](../archives/cargaison-populations.md)) ajoute le profil `missionnaire-cargaison/1`
(`MISSIONARY_CARGO_PROFILE`), maillon de la chaîne du Missionnaire sur la base de `missionnaire-jihad/1` (M1 à M7),
avec deux prédicats : `missionary_population_cargo_supported` (le maillon, qui ouvre aussi
`population_cargo_supported`) et `convert_cargo_supported` (la mécanique). Quatre actions nouvelles :
« F_f C (x) C » (`charger_convertis`, poids 13), « F_f C (x) P » (`charger_populations`, poids 13),
« F_f D (x) C » (`decharger_convertis`, poids 5), « F_f D (x) P » (`decharger_populations`, poids 5), avec
« C x N » et « D x N » de C1. Un champ nouveau, `convert_cargo` (`ConvertCargo(fleet, faith, count)`, trié par
flotte, Foi du propriétaire, au moins 1), dans l’instantané et le résultat, `None` dans tous les autres profils ;
l’empreinte du lot gelé l’omet quand il est `None`, et le point de reprise (`_RECORDS`) ne l’écrit que dans ce
profil : les points de reprise antérieurs restent identiques octet pour octet.

Pourquoi la chaîne du Missionnaire et `missionnaire-jihad/1` : R02 § V.3 p. 24, « Un missionnaire est le seul à
pouvoir charger ses convertis » ; seuls les profils du Missionnaire ont des convertis (`converts`, M2), une Foi,
la conversion (M3), l’émigration des convertis (M4, D53, D54), les martyrs et pénalités (M6) et le Jihad (M7),
que § VI.4 lie aux populations détruites. `cargaison-populations/3` est sur la chaîne du Robotron, sans
Missionnaire ni convertis : y ajouter les convertis supposerait d’y raccorder M2 à M7.

Lots repris : C1 (« C x N », « D x N », place, garde d’une flotte chargée, NBL-D108 à NBL-D113) et C2 (combat
d’une flotte chargée, sondage et cession bornés par la place, NBL-D114 à NBL-D118), par `population_cargo_supported`.
Non repris : C3 (déclarations « CP » et « DP », monde d’autrui) et C4 (prise d’un monde vide par déchargement),
hors tranche ici (NBL-D135) : leurs règles de propriété croisent la Foi des convertis déchargés (§ V.3 : un
déchargeur déclaré sur le monde d’une autre Foi) et la prise par une Foi (D54), à trancher ensemble plus tard.

Aucun profil existant ne change : la matrice des `*_supported` et d’`action_supported` des 98 profils existants est
identique à `main` (mesure dans `docs/cargaison-populations.md`).

Lecture écartée : étendre `cargaison-populations/3` (chaîne du Robotron, sans Missionnaire) ou modifier
`missionnaire-jihad/1` sur place (changerait des résultats officiels : refus `ordre_hors_tranche` devenant
acceptés, motifs nouveaux).

## NBL-D131 — Qui charge et décharge des convertis, et leur Foi (acceptée le 14 décembre 2026)

> **Amendée dans `complet/1` par NBL-D396.**

R02 § V.3 pp. 23–24 : « Un missionnaire est le seul à pouvoir charger ses convertis » ; « Si un missionnaire a été
déclaré chargeur de populations, il pourra charger non seulement ses convertis mais également des non-convertis » ;
pour décharger, « il faut soit être propriétaire du monde, soit avoir été déclaré déchargeur […] soit être en
présence d’un monde n’ayant aucune population ». § VIII.1 p. 46 (poids 5) : « Les populations et robots déchargés
par les flottes sont comptées comme des populations émigrées » ; p. 47 (poids 13) : « Chargement des MP puis des
Populations (N, C, R) ».

Dans `missionnaire-cargaison/1` :

- **Chargement (poids 13)** : sur son propre monde seulement (refus motivé `possession_au_poids_13_requise`),
  après les MP, dans la place restante (MP, non-convertis et convertis partagent la place, § IV.3.5), x plafond
  (NBL-D109), un habitant reste sur le monde. « C x C » : réservé au Missionnaire (refus motivé
  `convertis_reserves_au_missionnaire`), qui ne charge que les convertis **de sa Foi** présents sur le monde
  (`aucun_converti_chargeable` sinon). Convertis d’une autre Foi : jamais chargés (« ses convertis »).
- **Foi à bord** : les convertis d’une flotte sont toujours de la Foi de son propriétaire (contrôle de l’instantané :
  `cargaison_convertis_invalide`) ; une flotte ne change pas de propriétaire avec une cargaison dans ce profil.
- **Déchargement (poids 5)** : sur son propre monde seulement (refus motivé `possession_au_poids_5_requise`). Les
  convertis déchargés sont des émigrés de sa Foi : ils rejoignent les arrivées (`incoming`, même limite plafond
  + 10, `surpopulation_a_l_arrivee`) et les arrivées de convertis (`arriving`), puis suivent NBL-D54 : avec les
  convertis de sa Foi, ou face à une autre Foi présente dans le conflit A3 de l’étape « Conversion ».
- **Un ordre par flotte et par phase** : un chargement (C x N, C x C, C x P) et un déchargement (D x N, D x C,
  D x P) au plus par flotte (`ordres_populations_multiples`, au dépôt comme à la résolution) ; un chargement et un
  déchargement de la même flotte restent admis. Un seul chargeur par monde (pas de déclaration) : la garde de
  concurrence de C1 vaut pour les trois chargements.

Exemple (tests `test_load_converts_of_ones_faith`, `test_unload_converts_joins_the_faith`) : M0 de M, 10 habitants
dont 4 convertis de M ; FM (3 VC + 2 VT, CAR 1) : « FM C 3 C » emporte 3 convertis, M0 garde 7 habitants dont 1
converti ; « FM C C » emporte les 4. FM porte 3 convertis en orbite de M0 (2 convertis de M) : « FM D C » donne
13 habitants et 5 convertis au poids 5 (6 après la conversion).

Lectures écartées : un Empereur chargeant des convertis d’un Missionnaire (contraire à « seul ») ; un Missionnaire
chargeant les convertis d’une autre Foi (« ses convertis ») ; des convertis déchargés comptés au donneur d’ordre
plutôt qu’à la Foi (identique ici, la Foi étant le propriétaire de la flotte).

## NBL-D132 — « C x P » et « D x P » : le rapport N / C au prorata de NBL-D53 (acceptée le 14 décembre 2026)

> **Amendée dans `complet/1` par NBL-D400.**

R02 § V.3 p. 24 : « C x P » et « D x P » chargent ou déchargent « en conservant le rapport avec lequel ils sont
présents ». Même règle que « E x P » (NBL-D53), sans tirage : la part convertie est `x × C / (N + C)` arrondie au
plus proche, la demi-unité aux non-convertis (`half_down`).

- **« C x P »** : N = non-convertis libres du monde (population moins tous les convertis présents, toutes Foi),
  C = convertis de la Foi du chargeur s’il est Missionnaire, 0 sinon : « C x P » ne prend jamais les convertis
  d’une autre Foi ; pour un non-Missionnaire, « C x P » vaut « C x N ». x est d’abord borné (place, N + C,
  population − 1), puis réparti.
- **« D x P »** : N et C = cargaison de la flotte à l’ouverture du poids 5 ; sans quantité, tout.

Exemples (tests `test_load_populations_keeps_the_ratio`, `test_unload_populations_keeps_the_ratio`) : M0, 10
habitants dont 4 convertis de M, « C 5 P » : 5 × 4 / 10 = 2 → 3 N et 2 C. M0 à 12 habitants dont 3 convertis,
place 7 : 7 × 3 / 12 = 1,75 → 5 N et 2 C. 1 N et 1 C chargeables, x = 1 : 0,5 → 1 N. FM porte 4 N et 3 C,
« D 5 P » : 5 × 3 / 7 = 2,14 → 3 N et 2 C déchargés.

Lectures écartées : tirage aléatoire (aperçu inexact, clé de tirage nouvelle) ; demi-unité aux convertis (une Foi
servie au-delà du strict rapport, contraire au choix de NBL-D53) ; « C x P » prenant les convertis d’autres Foi
(contraire à « seul à pouvoir charger ses convertis »).

## NBL-D133 — Les convertis à bord ne convertissent pas et ne comptent pas (acceptée le 14 décembre 2026)

> **Amendée dans `complet/1` par NBL-D394.**

Les convertis à bord ne sont sur aucun monde : ils ne comptent ni pour la conversion (étape « Conversion », M3), ni
pour « 1 point pour 10 convertis » (NBL-D47 : convertis des mondes), ni pour la surpopulation ; les PC (« F_f D x
PC », M5) ne les déconvertissent pas (§ V.4 : les PC agissent sur le monde). Ils comptent dans la place de la
flotte et dans la défense de sa cargaison (§ VII.1.2 p. 37, NBL-D115), avec les non-convertis et les MP.

Exemple (`test_converts_aboard_do_not_convert_nor_count`) : FM en orbite de E0 avec 10 convertis à bord et 2 sur
E0 : conversion, Foi et points identiques au même tour sans cargaison ; motif `convertis` à 0.

Lecture écartée : compter les convertis à bord pour la Foi (aucune source ; § VI.4 compte les convertis « de la
galaxie » par monde).

## NBL-D134 — Combat d’une flotte chargée de convertis : partage N / C, martyrs et points (acceptée le 14 décembre 2026)

> **Martyrs et points remplacés dans `complet/1` par NBL-D354.**

Sources : § VI.4.2 p. 30, les VP « peuvent tirer sélectivement sur les convertis ou les non-convertis, ce qu’une
flotte ne peut pas faire » ; § VI.4 p. 29, « 2 points par martyr * », « Un martyr est une population convertie tuée
par un autre joueur », « * Sauf si la personne tuant le converti est celle à qui le missionnaire a déclaré le
Jihad », « Il perd un point par vaisseau, population ou par industrie qu’il détruit en combat sauf s’il a déclaré
le Jihad », Jihad : « 2 points par population ou vaisseau » détruit, mondes corrompus compris ; § VI.1 et § VI.3 :
l’Empereur et l’Antiquaire perdent un point par population « (convertie ou non convertie) détruite ».

- **Partage** : le nombre de populations perdues reste celui de C2 (NBL-D115, place des vaisseaux restants,
  populations après les MP). Il se répartit entre non-convertis et convertis au rapport de la cargaison, au
  prorata de NBL-D53, demi-unité aux non-convertis (`split_cargo_loss`) : une flotte ne choisit pas.
- **Martyrs** : chaque converti tué par un autre joueur rapporte 2 points à sa Foi (le propriétaire de la flotte),
  motif `martyrs`, publié seulement s’il n’est pas nul ; aucun si le tireur est la cible du Jihad de cette Foi.
  Trace interne `martyrs_en_cargaison` (flotte, Foi, tireur, nombre), non publiée.
- **Tireur** : Empereur et Antiquaire −1 par population, convertie ou non, motif `populations_detruites` (NBL-D116,
  désormais publié s’il n’est pas nul dans ce profil aussi) ; Missionnaire : les populations détruites s’ajoutent
  à ses destructions (D59, D64) : −1 chacune (`destructions_en_combat`), ou +2 en Jihad contre la victime
  (`destructions_en_jihad`, monde corrompu compris), au lieu de `populations_detruites`.
- **Levée de NBL-D116** : dans ce profil, le Missionnaire tireur n’y lève plus
  `populations_detruites_en_cargaison_hors_tranche` (les profils de C2 à C4, sans Missionnaire, ne changent pas).
- **Tir concentré** : non-convertis et convertis perdus se partagent séparément entre les tireurs au prorata de
  leur puissance exacte (NBL-D60, `split_grouped_loss`), pour attribuer chaque martyr à son tueur.
- **Garde du dépôt (NBL-D70)** : la cargaison double au plus la défense de la flotte visée (§ VII.1.2 p. 37,
  défense × (1 + cargaison / place)) et la base refuse toujours une flotte vidée par un tir
  (`combat_flotte_detruite_hors_tranche`). Dans ce profil seulement, la garde du Jihad (NBL-D63) couvre tous les
  tirs directs et conditionnels de toutes les classes sur une flotte d’autrui : pire cas avec la taille publiée,
  le DEF publié du propriétaire visé (sinon 1), la cargaison pleine, l’ATT au plus haut du tour et les apports
  du lot à la flotte tireuse comptés comme des VC. Refus `tir_destruction_complete_hors_tranche` (code du lot R2),
  ou `tir_en_jihad_destruction_complete_hors_tranche` avec le +4 contre la cible du Jihad. Ce n’est pas une
  information cachée : la cargaison d’autrui n’est pas publiée (`[?]`), mais son pire cas l’est.
- **Reprise** : le point de reprise exige, flotte par flotte, (perte N, perte C) = `split_cargo_loss` sur la
  cargaison à l’ouverture du poids 14 (ouverture − déchargés + chargés), des martyrs au plus égaux aux convertis
  perdus et de la Foi de la flotte, et un motif `martyrs` égal à 2 × les martyrs de chaque joueur.

Exemple (tests `CombatTests`) : FM (M) 2 VC + 6 VT à CAR 1, 4 N et 2 C, en orbite de E0 (1 VP), touché par 5 VC
de E : il perd 2 VC et 3 VT, place 3, 3 populations perdues : 3 × 2 / 6 = 1 C et 2 N ; E −3, M +2 (martyr). Même
tir par J (Missionnaire) : −8 (5 vaisseaux et 3 populations) ; J en Jihad contre M : puissance +4, 6 vaisseaux et 4
populations (3 N, 1 C) : +20 ; M garde son martyr (+2), le Jihad étant celui de J. M en Jihad contre E : aucun
martyr. Tir concentré de E (4 VC) et P (3 VC) sur 5 N et 5 C : 2 N et 2 C perdus, 1 N et 1 C pour chacun ;
E −2, P −2, M +4.

Lectures écartées : pertes de convertis d’abord, ou de non-convertis d’abord (aucune source ; § VI.4.2 exclut la
sélection pour une flotte) ; tirage (clé nouvelle sans source) ; martyr compté au Missionnaire qui tire sur sa
propre flotte (impossible : un joueur ne tire pas sur lui-même) ; aucun point au Missionnaire tireur pour les
populations (contraire à « par vaisseau, population ou par industrie »).

## NBL-D179 — Lot « Martyrs » : profil `missionnaire-tirs/1` et partage N / C (acceptée le 14 décembre 2026)

Nouveau profil `missionnaire-tirs/1` sur `missionnaire-cargaison/1` (C5), prédicat chaîné
`missionary_world_fire_supported` (appelé par `missionary_population_cargo_supported`) et prédicat de mécanique
`world_fire_martyrs_supported` ; `world_fire_supported` devient vrai dans ce profil, qui raccorde « F_f * P » et
« F_f * I » du lot R9 avec le même plan (`regles/world_fire_turn.py`), les mêmes gardes et les mêmes refus motivés
(NBL-D145 à NBL-D152). R02 § VII.1.1 p. 36 tire « sans distinction de convertis et de non-convertis » et § VI.4.2
p. 30 réserve le tir sélectif aux VP : la perte de populations d’un monde qui porte des convertis d’une seule Foi au
poids 14 se partage au prorata N / C avec l’arrondi de NBL-D53 (`split_cargo_loss`, demi-unité aux non-convertis),
comme une cargaison (NBL-D134). Plusieurs tireurs : D11 pour la perte commune, puis non-convertis et convertis
partagés séparément au prorata de la puissance exacte (NBL-D60). Les paramètres nouveaux (`converted` de
`plan_world_fire`, `faiths` et `jihads` de `world_fire_events`, champ `converts_lost` à zéro par défaut) sont
optionnels et transmis dans ce seul profil. La matrice des 102 profils existants est identique à `main`.
Recommandation retenue selon la consigne du propriétaire du projet.

## NBL-D180 — Lot « Martyrs » : martyrs d’un monde (acceptée le 14 décembre 2026)

« 2 points par martyr. Un martyr est une population convertie tuée par un autre joueur », « Sauf si la personne
tuant le converti est celle à qui le missionnaire a déclaré le Jihad » (§ VI.4 p. 29). Chaque converti tué par un
tir sur les populations rapporte 2 points à sa Foi (motif `martyrs`, commun avec la cargaison), sauf s’il est tué
par sa propre Foi ou par la cible du Jihad de sa Foi (registre du tour, comme NBL-D134). Évènements internes
`convertis_tues_par_tir` (monde, tireur, Foi, nombre) et `martyrs_tir_populations` (monde, Foi, tireur, nombre).

## NBL-D181 — Lot « Martyrs » : points des tireurs (acceptée le 14 décembre 2026)

Missionnaire : ses populations (converties ou non) et industries détruites rejoignent ses vaisseaux détruits
(`destructions`, avec le monde du tir) : −1 chacune (NBL-D59, « par vaisseau, population ou par industrie qu’il
détruit en combat »), +2 sans pénalité contre la cible de son Jihad (NBL-D64). Sur un monde corrompu par la cible
mais possédé par un tiers, le +2 ne vaut que pour « vaisseaux et populations » (§ VI.4.1 p. 29) : les populations
du tiers rapportent +2, ses industries détruites par « F_f * I » suivent la règle ordinaire, −1 chacune
(`destructions_en_combat`). Exemple : M en Jihad contre J, P0 de P corrompu par J, « F_f * I » qui détruit
5 industries : −5 (et non +10). Les VP et VI détruits restent des vaisseaux (NBL-D69). Empereur et Antiquaire : −1 par population, convertis compris
(§ VI.1, § VI.3 : « convertie ou non convertie »), rien pour une industrie (NBL-D150). Le point I2 (+4 en ATT aussi
contre les tiers d’un monde corrompu) n’est pas nécessaire au lot et reste ouvert : NBL-D63 s’applique (le +4 ne
vaut que contre le propriétaire du monde visé s’il est la cible).

## NBL-D182 — Lot « Martyrs » : monde vidé et registre des convertis (acceptée le 14 décembre 2026)

Les convertis restants d’un monde touché sont réduits des convertis tués ; un monde vidé devient neutre
(NBL-D149) et quitte le registre des convertis. Un monde dont il ne reste que des convertis passe à leur Foi à
l’étape de capture du même tour (NBL-D48) ; les convertis restants entrent dans la conversion du même tour, qui suit
le poids 14 (§ VIII.1 p. 47).

## NBL-D217 — Lot Q (Q1) : le +4 en ATT du Jihad ne vaut pas contre un tiers d’un monde corrompu (acceptée le 19 décembre 2026)

- **Périmètre** : point I2 laissé ouvert par NBL-D181 et NBL-D183 ; profils du Jihad (`missionnaire-jihad/1` et
  successeurs). Aucun code changé.
- **Règle** : NBL-D63 est confirmée. Le +4 en ATT s’applique seulement au tir du Missionnaire sur une unité de sa cible
  de Jihad : une flotte de la cible, ou les VI et VP d’un monde dont la cible est propriétaire, propriétaires lus avant
  les tirs. Un tiers dont le monde est corrompu par la cible, ou dont la flotte est en orbite d’un monde corrompu, est
  tiré sans bonus. La corruption n’étend que les points (NBL-D64, NBL-D181).
- **Classe** : arbitrage de règle (lecture du texte).
- **Exemple chiffré** : M (ATT 10, Jihad contre E) tire avec 4 VC sur FP, 20 VC de P en orbite d’E0, monde d’E :
  4 × 118 / 100 = 4,72 → 5 VC détruits (et non 4 × 173 = 6,92 → 7) ; le monde étant corrompu, M gagne +10 et ne perd
  rien (NBL-D64).
- **Sources R02** : § VI.4.1 p. 29-30 : « il dispose de +4 en ATT contre son ennemi » ; « lorsqu’il tire sur son
  Jihad, il a une ATT de 14 » ; puis, dans un paragraphe distinct : « En Jihad le missionnaire gagne des points en
  détruisant des vaisseaux appartenant à son ennemi mais aussi en détruisant des vaisseaux et populations situés sur
  un monde ayant été corrompu par son ennemi ». Le texte attache l’ATT à l’ennemi et la corruption aux seuls points.
- **Lecture écartée** : +4 contre tout tiers d’un monde corrompu (le paragraphe de la corruption ne parle que de
  points ; un tiers sans lien avec la cible subirait le bonus du Jihad).
- **Politique de version** : aucune ; comportement de `main` inchangé.
- **Point de reprise** : inchangé (la puissance des tirs n’est pas recalculée, niveau existant).
- **Lien** : `tests/regles/test_capture_monde_allie.py`, `tests/regles/test_missionnaire_jihad.py`
  (`test_no_bonus_on_a_corrupted_world_of_another_owner`, `test_third_party_fleet_on_a_corrupted_world`).

## NBL-D335 — Lot S2, bloc 1 : aucune conversion sur un monde robotisé (acceptée le 23 décembre 2026)

- **Remplace** NBL-D289.
- **Sources** : R02 § III.1.5 pp. 7–8, § VI.4.2 p. 30 (la conversion porte sur une « population n'ayant pas encore trouvé la
  Foi ») ; I3 ; PC11.
- **Décision** (`complet/1` seulement) : un robot n'est ni converti ni convertisseur. Les VC en guerre d'un Missionnaire
  sur un monde robotisé au poids 15 sont sans effet, sans tirage. Les refus et la levée
  `convertis_sur_monde_robotise_hors_tranche` disparaissent. Un instantané qui réunit robots et convertis sur un même monde
  est invalide (`convertis_sur_monde_robotise`).
- **Reprise** : la conversion est rejouée avec les mondes robotisés du résultat.
- **Tests** : `tests/regles/test_foi_et_robots.py`.

## NBL-D445 — Part des convertis, arrondie vers le bas (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : émigration, chargements.
- **Décision** (`complet/1`) : quand un ordre vise les populations sans distinguer, la part des convertis est arrondie vers le bas, ordre après ordre.
- **Remplace** : NBL-D53 dans `complet/1`.
- **Tests** : `tests/regles/test_regles_code_source.py` (`ProductionTests`).

## NBL-D455 — Vingt points pour tout monde entièrement converti (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : le Missionnaire les reçoit pour chaque monde qu'il possède et dont toute la population est convertie, quelle que soit sa Foi.
- **Remplace** : NBL-D47 sur ce point.
- **Tests** : `tests/regles/test_regles_code_source.py` (`ScoreTests`).

## NBL-D456 — Convertis tués, bombe sur un monde corrompu (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : des convertis tués par le tir des VP d'un monde sur les convertis sont des populations de leur Missionnaire, non du monde. La bombe d'un Missionnaire sur un monde corrompu par la cible de son Jihad ne coûte rien.
- **Remplace** : NBL-D274 sur ce point.
- **Tests** : `tests/aides/partie_complete_mesure.py` (oracle des points).

## NBL-D457 — Industries détruites par le Missionnaire (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : elles ne lui rapportent et ne lui coûtent rien.
- **Tests** : `tests/regles/test_points_des_destructions.py`.

## NBL-D462 — Jihad : les vaisseaux d'une flotte (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : ils ne comptent pour le Jihad que si la flotte appartient à sa cible, quel que soit le monde.
- **Tests** : `tests/regles/test_points_des_destructions.py`.

## NBL-D473 — Conflit entre plusieurs Foi : les plus faibles d'abord écartées (acceptée le 26 décembre 2026)

- **Code d'origine** (`ResolConflitsConversion`) : une Foi qui n'a pas plus du tiers de la première, ou pas plus de la moitié de la moyenne, est écartée ; la moyenne se recalcule entre celles qui restent, et
  ainsi de suite. Le tirage se fait ensuite entre les dernières, selon la formule des règles.
- **Règle** (`complet/1`, `cruel/1`) : la même. Rien ne change entre deux Foi ; à trois ou plus, une Foi faible ne fausse plus la moyenne. Exemple : 10, 3 et 3 donnent la victoire à la première, sans tirage.
- **Tests** : `tests/regles/test_regles_code_source.py` (`FaithTests`).

## NBL-D474 — Des convertis de Foi différentes se départagent dès leur arrivée (acceptée le 26 décembre 2026)

- **Code d'origine** : le conflit de Foi est résolu une première fois à la fin des émigrations et des déchargements, puis à l'étape de conversion.
- **Règle** (`complet/1`) : la même. Les convertis d'une Foi perdante redeviennent des non-convertis avant les chargements et les combats. Remplace NBL-D54 sur ce point.
- **Avec des robots** : si les humains l'emportent, les Foi se départagent avant de compter les morts, et seule la gagnante a des martyrs. Si les robots l'emportent, il n'y a pas de tirage : chaque Foi a les siens
  (NBL-D334).
- **Pas repris** : un monde neutre dont les convertis arrivés égalent par hasard la population d'avant leur arrivée passe aussitôt à leur Foi dans l'original. C'est jugé comme un défaut du programme.
- **Tests** : `tests/regles/test_regles_code_source.py` (`FaithTests`).

## NBL-D511 — Le Missionnaire voit les mondes corrompus (acceptée le 28 décembre 2026)

- **Contexte** : NBL-D65 prévoit que le Missionnaire en Jihad voie les mondes corrompus par sa cible ; son compte rendu ne les donnait pas.
- **Décision** : son rapport porte sa cible, le tour de la déclaration, celui où il peut en changer, et les mondes décrits ce tour que la cible a
  corrompus. Le compte rendu les liste ; la fiche du monde le dit aussi. La simulation en tient compte.
- **Raison** : R02 § VI.4.1 p. 29, « indiqué clairement dans le CR du joueur juste en-dessous du nom du monde ».
- **Conséquence** : personne d'autre ne l'apprend. Les rapports déjà publiés ne changent pas ; le prochain tour joué porte l'indication.
- **Tests** : `tests/regles/test_missionnaire_jihad.py` (`PublicationTests`), `tests/partie/test_simulation_et_relecture.py`.
