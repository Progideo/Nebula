# Combat et trajets

Tirs, fuite, embuscades, trajets, trous noirs. [Toutes les décisions](README.md).

## NBL-D07 — Défense des industries par les VC propres en paix (acceptée le 7 décembre 2026)

Les VC du propriétaire en orbite défendent ses industries, que leur flotte
soit en paix ou en guerre. Une flotte en paix ne bloque toujours pas la
production des autres joueurs. Cette convention concerne le calcul industriel
et ne rend pas une flotte en paix éligible à la capture ou à l’embuscade.

Dans le [cas R02 p. 22](../archives/blocage-industriel.md), les 10 VC ennemis dépassent
de trois la défense composée de 3 VI et 1 VP. Le monde dispose de 22 UP.
Deux VC propres en paix portent cette défense à neuf et le budget à 24 UP.
R02 § IV.7 indique le total des VC du propriétaire. R02 § VII.3.4 précise
l'effet offensif d'une mise en paix mais pas cet effet défensif. La décision
en fait une convention explicite du projet.

## NBL-D11 — Arrondi des tirs concentrés de flottes (acceptée le 7 décembre 2026)

> **Amendée dans `complet/1` par NBL-D383.**

Pour plusieurs tirs actifs visant la même flotte, additionner leurs
puissances exactes, puis appliquer une seule fois l'arrondi de puissance
et la défense de la cible. Les arrondis du tir individuel restent
inchangés. Deux tirs de puissance 0,5 contre des VC à défense 100
détruisent ensemble un VC, si la cible en possède au moins un.
Ce choix ne fixe pas de répartition des pertes entre tireurs, de points
associés ou de priorité entre VI et VP pour les tirs sur un monde.

R02 § VII.1.2 p. 36–38 expose le calcul par tir, et § VIII.1 p. 47
organise la simultanéité. Le regroupement avant arrondi est une
convention du projet.

## NBL-D12 — Pertes partielles VI et VP (acceptée le 7 décembre 2026)

> **Remplacée par NBL-D458** dans `complet/1`, le 26 décembre 2026.

Pour un tir direct sur les protections d'un monde, après avoir calculé
le nombre total de pertes, retirer les vaisseaux du type le plus nombreux
à chaque perte. À égalité, retirer un VP plutôt qu'un VI, sans tirage.
Avec 5 VI et 2 VP et quatre pertes, il reste 2 VI et 1 VP.

R02 § VII.1.1–2, p. 36–38, distingue la cible et calcule le total.
La [FAQ historique, R-J04](https://nebula.ludimail.net/FAQ.html) atteste
la priorité au type le plus nombreux et départage toujours dans le même
sens sans identifier le type prioritaire. Le choix de VP est une
convention de Nebula. Elle ne s'étend pas aux protections d'une autre
cible, aux embuscades ou aux tirs concentrés sur un même monde.

## NBL-D14 — Traversée d’un trou noir et pertes de flotte (acceptée le 7 décembre 2026)

Tirer la sortie uniformément parmi tous les mondes ordinaires réels de la
partie, monde de départ compris. Ne créer aucune liaison, notamment pas de
retour garanti depuis la sortie. Pour une flotte de N coques, tirer
uniformément un nombre entier de pertes de 0 à N inclus, puis choisir au
hasard les coques perdues sans remise et sans priorité entre VC et VT.

Conserver uniquement les MP qui tiennent dans les coques survivantes selon
le CAR en vigueur. Avec 2 VC, 3 VT, CAR 2 et 6 MP, perdre un VC et un VT
laisse 1 VC, 2 VT et 5 MP. S’il ne reste aucune coque, la même enveloppe
arrive au monde tiré et suit les règles usuelles de capture ou de
neutralisation.

R02 §§ III.3–4, p. 9, donne la téléportation aléatoire, les pertes de 0 à
100 % et la persistance des enveloppes. La
[FAQ, R-H01 et R-H02](https://nebula.ludimail.net/FAQ.html) confirme
l’absence de résultat fixe et de liaison. Le bassin uniforme, les deux
tirages de pertes et le sort précis de la cargaison constituent la
convention de Nebula. Voir [la tranche et ses oracles](../archives/traversee-trou-noir.md).

## NBL-D163 — Lot P8 : règles complètes du combat des profils récents, là où le profil refusait (acceptée le 14 décembre 2026)

Périmètre : tout profil doté des tirs de flotte (`duel_supported`, 97 des 100 profils nommés ; seuls
`construction-vc/1`, `sondage-vc/1` et `transferts-flottes/1` n’ont pas de tir). Prédicat :
`combat_fallback_supported`. Seule la résolution change, au poids 14, et seulement là où le profil levait. Classe (a) :
chaque règle est déjà raccordée dans un profil plus récent, et s’applique comme repli, sur le modèle de NBL-D105 et
NBL-D106 :

- **chaînes, cycles et tirs concentrés** (`combat-chaines/1`, puis D11 de `tirs-concentres/1`) au lieu de
  `combat_multilateral_hors_tranche` (profils antérieurs à `combat-chaines/1`, dont v1 et `trajet-ordinaire/1`) et de
  `tirs_concentres_hors_tranche` (`combat-chaines/1` à `sondage-cargaison/2`, dont `capture-ordinaire/1` et
  `pilote-ordinaire/3`) ;
- **flotte vidée par un tir ou en fuite** (`flottes-videes/1`, M10b) au lieu de `combat_flotte_detruite_hors_tranche` et
  `fuite_flotte_detruite_hors_tranche` : les vaisseaux sont détruits jusqu’au dernier, l’enveloppe reste en orbite et
  suit la capture du profil (D15 de NBL-D105 dans les profils de la capture, NBL-D107 avant) ; une fuite interceptée
  ne part pas (`flotte_vide`) ;
- **fuite d’un saut direct** (`fuite-directe/1`, M08d) au lieu de `fuite_combat_hors_tranche` dans les profils qui
  n’avaient pas la fuite (v1, `trajet-ordinaire/1`, `capture-ordinaire/1` et leurs prédécesseurs) : CDef effectif
  divisé par deux, cargaison comprise ;
- **protections mixtes** (D12 de `tirs-protections-mixtes/1`) au lieu de `repartition_protections_mixtes_hors_tranche`
  (`tirs-protections/1` à `pilote-ordinaire/5`, chaîne du Missionnaire et Robotron).

Dans v1 : 8 VC d’A tirent sur les 2 VC d’E (n = 4, CD 1) ; les 2 VC sont perdus, l’enveloppe reste sur N. 10 VC d’A
tirent sur 10 VC d’E qui partent vers E0 : CD 1/2, ⌈5 × 0,5⌉ = 3 pertes, 7 VC arrivent. 1 VC d’A et 1 VC de P sur
10 VC d’E : 0,5 + 0,5, un seul arrondi, une perte (deux si chaque tir était arrondi). Dans `mines-conventions/1`,
8 VC sur 5 VI et 2 VP (quatre pertes) laissent 2 VI et 1 VP, comme l’exemple de D12.

Le prédicat est le même pour toutes ces règles parce que chacune ne joue que là où le profil levait : quand le
profil ne refuse rien, chaînes, D11, destruction admise et défense de fuite donnent le même calcul (un tir par cible,
aucune cible vidée, aucune cible en fuite hors des sauts directs déjà admis). Le dépôt n’annonce plus
`protections_mixtes_destruction_totale_a_verifier`, qui signalait la levée.

R02 § VII.1.2 p. 37, § VII.1.6 p. 41 (« Si pendant sa fuite une flotte perd tous ses vaisseaux, […] son déplacement
n’a donc pas lieu »), § III.4 p. 9 (les flottes sont indestructibles), § VIII.1 p. 47 ; NBL-D11, NBL-D12.

Lecture écartée : refuser au dépôt tout tir qui peut vider sa cible au pire cas (classe (b), comme
`tir_destruction_complete_hors_tranche` de la garde du Robotron). Mesure : sur 1 000 galaxies des 15 profils lançables
(eux seuls, sans leurs prédécesseurs), cette garde simulée refuserait 2 653 des 4 855 lots avec tir, dont 390 lots
seulement levaient seuls la destruction (85 % de refus excessifs) ; la règle existe ailleurs. La garde simulée prend
ATT 1 et la DEF inconnue (DEF 1), qui sont l’ATT et la DEF réels de tous les joueurs de ces galaxies : refaite avec
l’ATT et la DEF réels, la mesure donne les mêmes nombres.
Voir [la parité dépôt-résolution](../archives/parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D164 — Lot P8 : tir d’une flotte vide ou sur une flotte vide, sans effet (acceptée le 14 décembre 2026)

Périmètre : celui de NBL-D163. Au poids 14, un ordre de tir (« F_f * F_g » ou « F_f ? F_g ») dont la flotte tireuse n’a
aucun vaisseau sur l’état d’avant les tirs est sans effet, motif `flotte_vide` ; sinon, si la cible n’en a aucun, il est
sans effet sur elle, motif `cible_vide`. Dans les deux cas, l’issue n’est pas appliquée et la cible ne subit rien :
aucun évènement de tir, aucune perte. Il remplace la levée `combat_flotte_vide_hors_tranche`. Classe (c) : aucun profil
ne tranchait ce cas.

Agression : le tir direct d’une flotte armée sur une cible vide (`cible_vide`) **est une agression**, comme tout tir : il
déclenche les tirs conditionnels du propriétaire visé, au même titre qu’un tir qui touche. C’est le seul effet
d’agression que le moteur porte (§ VII.1.3, `firing_orders`). La flotte tireuse vide (`flotte_vide`) ne tire pas : son
ordre n’est pas une agression et ne déclenche rien, comme le tir d’une flotte vide sur un monde (NBL-D148).

Un tir sur une enveloppe publiée qui reçoit des vaisseaux avant le poids 14 (construction au poids 3, transfert au
poids 11) s’applique comme avant. Le dépôt ajoute la condition non bloquante `cible_vide_au_rapport` quand la cible est
une flotte d’autrui publiée sans vaisseau : le tir ne lui fera rien, mais un tir direct comptera comme une agression.

Fréquence avant P8 dans les 15 profils lançables (1 000 galaxies) : 314 tours, premier code du combat dans chacun
d’eux ; 275 tirs sur une enveloppe publiée (le lot de l’auteur levait seul), 37 sur une flotte vidée par les
transferts de son propriétaire (information cachée), 2 d’une flotte tireuse vide.

R02 § VII.1.3 p. 39 : « Est considéré comme une agression tout tir » ; § VIII.1 p. 47 : chaque « acte de combat » est
noté avant de décider des tirs conditionnels, et les dégâts potentiels sont notés « sans tenir compte du nombre de
vaisseaux restant à la cible ». Le texte ne fait pas dépendre l’agression de l’état de la cible ; il la fait dépendre
du tir. § VII.1.1 p. 36 et § VII.1.2 p. 37 : ce sont les vaisseaux d’une flotte qui tirent (« nombre de vaisseaux de la
flotte 2 touchés ») ; une enveloppe n’a rien à perdre, une flotte sans vaisseau n’a rien pour tirer (§ VII.1.4 ne fait
exception que pour le largage de la bombe).

NBL-D55 : la règle ne joue que dans un tour qui levait `combat_flotte_vide_hors_tranche` avant P8 ; le tir
conditionnel qu’elle déclenche ne change donc aucun tour déjà résolu (différentiel `--seul-p8` contre `main`, et
`--avant-p8` identique à `main`).

Lectures écartées :

- **Refuser au dépôt le tir sur une enveloppe publiée** (classe (b), `EMPTY_TARGET` de la garde du Robotron) :
  l’enveloppe peut recevoir des VC aux poids 3 et 11 par son propriétaire, et le refus ne couvrirait ni la flotte
  vidée par les transferts d’autrui ni celle de l’auteur ;
- **Ne pas compter le tir sur une enveloppe comme une agression** (comme NBL-D148 pour la flotte tireuse vide) : la
  lecture contredit « tout tir » de § VII.1.3. Elle priverait le propriétaire visé de sa riposte : son tir
  conditionnel contre la flotte qui l’agresse ne partirait pas. Ce n’est pas l’issue d’un tiers qui change, mais
  celle de la riposte du propriétaire visé. NBL-D148 ne s’y oppose pas : il traite un tir qui ne part pas faute de
  vaisseau, alors qu’ici la flotte armée tire.
Voir [la parité dépôt-résolution](../archives/parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D165 — Lot P8 : fuite par un trajet et fuite sous plusieurs tirs (acceptée le 14 décembre 2026)

Périmètre : celui de NBL-D163. Toute flotte visée qui quitte son monde au poids 14, par un saut direct ou par un trajet
(« F_f MM … »), est en fuite sur son monde de départ : son CDef effectif est divisé par deux pour les tirs qu’elle y
reçoit. Sous plusieurs tirs, la somme D11 s’applique avec la défense de fuite ; quand le tireur est lui-même visé, la
fuite garde sa défense. Le reste du trajet suit les règles du profil sur l’état d’après les tirs (embuscade,
`interaction_en_trajet_hors_tranche`). Remplace `fuite_combat_hors_tranche` (trajet) et
`fuite_combat_non_isole_hors_tranche`. Classe (c) : `fuite-directe/1` (M08d) avait réservé ces cas.

Dans v7 : 10 VC d’A tirent sur 10 VC d’E qui partent par E0 vers A0 : 3 pertes, 7 VC arrivent à A0. 4 VC d’A et 4 VC de
P sur 10 VC d’E qui partent : n = 4, CD 1/2, 2 pertes (4 sans la fuite).

R02 § VII.1.6 pp. 40–41 : « Toute flotte qui était présente sur un monde et qui le quitte au tour suivant est
considérée comme étant en fuite. La flotte n’est en fuite que sur le monde d’où elle part. Pour le reste de son trajet
elle peut subir une embuscade. Quand une flotte est en fuite, elle voit son CDef divisé par deux. » La règle ne
distingue ni le saut du trajet, ni le nombre de tireurs.
Voir [la parité dépôt-résolution](../archives/parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D166 — Lot P8 : trajet par un monde dont les protections sont visées (acceptée le 14 décembre 2026)

Périmètre : celui de NBL-D163. Un trajet qui traverse un monde dont les protections sont visées au même poids 14 lit,
comme tout trajet, l’état d’après les tirs : protections détruites, le trajet passe ; protections restantes, il suit
la règle du profil (embuscade, ou `interaction_en_trajet_hors_tranche` sans embuscade ni « Z m »). Remplace
`traversee_monde_vise_hors_tranche`. Classe (c).

N, monde d’E à 1 VI : 4 VC d’A le détruisent ; une autre flotte d’A va de A0 à E0 par N et arrive. Le dépôt de P6
(NBL-D156), qui excepte le trajet par un monde où l’auteur tire sur les protections, l’accepte. Avec 9 VI, le tir en
laisse : le tour lève `interaction_en_trajet_hors_tranche`, comme sans le tir.

R02 § VIII.1 p. 47, poids 14 : « On applique les dégâts : phase 1 : on détruit les vaisseaux de protection, phase 2 :
on fait le reste des dégâts », puis « Résolution des déplacements (Reste-t-il des vaisseaux à la flotte ?
Embuscades) ». Le moteur examinait déjà les trajets après les tirs de flotte ; il en fait autant pour les protections.
Voir [la parité dépôt-résolution](../archives/parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D167 — Lot P8 : flotte vidée par une embuscade, immobilisée (acceptée le 14 décembre 2026)

Périmètre : les profils de l’embuscade d’orbite (`fleet_ambush_supported`), dans celui de NBL-D163. Une flotte qu’une
embuscade vide est immobilisée sur le monde de l’embuscade : elle y finit le poids 14 sans vaisseau ni cargaison, ses
sauts jusqu’à ce monde et l’embuscade sont publiés comme avant, et le reste du trajet n’est pas examiné. L’issue du
trajet n’est pas appliquée (`flotte_vide`, comme la fuite interceptée de `flottes-videes/1`). À la capture,
l’enveloppe suit les règles du profil (D15). Remplace `embuscade_flotte_detruite_hors_tranche`. Classe (c), sous le
texte de la règle.

Dans v7 : 20 VC d’E en guerre sur N ; 1 VC d’A va de A0 à E0 par N. Le CAtt doublé vide la flotte d’A, qui reste sur
N ; E, seul camp en guerre de N, prend l’enveloppe à la capture.

R02 § VII.1.5 p. 40 : « Si suite à une embuscade une flotte devient vide, elle est immobilisée et reste sur le monde où
elle a subi l’embuscade. Elle devient alors soit neutre ou est capturée selon la situation. » Une flotte qui porte un
trésor et subit une embuscade reste refusée (`contenant_de_tresor_non_statique`), comme avant.
Voir [la parité dépôt-résolution](../archives/parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D168 — Lot P8 : plusieurs tirs sur les protections d’un même monde (acceptée le 14 décembre 2026)

Périmètre : celui de NBL-D163. Plusieurs flottes, d’un ou de plusieurs joueurs, qui tirent au poids 14 sur les
protections d’un même monde additionnent leur puissance exacte et subissent un seul arrondi (D11) ; la perte totale se
répartit en VI et VP (D12, comme NBL-D163) ; puis elle est partagée entre les tireurs au prorata de leur puissance
exacte (NBL-D60, plus forts restes, à égalité dans l’ordre des flottes), VI et VP séparément, comme les tirs sur un
monde de NBL-D147. Chaque tireur publie son tir et sa part (points du Robotron, NBL-D69, et pénalités du Missionnaire
suivant le profil). Remplace `tirs_concentres_protections_hors_tranche` à la résolution. Classe (c), par extension de
NBL-D147 (classe (a) pour les populations et les industries dans `robotron-tirs/1`).

1 VC d’A et 1 VC de P (0,5 + 0,5) sur les 3 VI d’E : une perte (deux arrondies séparément), comptée à FA.

Le dépôt refuse toujours deux tirs du même auteur sur les mêmes protections
(`tirs_concentres_protections_hors_tranche`) : le relâcher changerait l’acceptation de lots déjà mesurés, et l’auteur
peut réunir ses flottes ; ce refus est désormais excessif (voir les limites de P8).
Voir [la parité dépôt-résolution](../archives/parite-depot-resolution.md#p8--limites-du-combat-réalisé).

## NBL-D198 — Lot H : attaque de robots d’une flotte vidée par les tirs, sans effet (acceptée le 17 décembre 2026)

- **Périmètre** : résolution du poids 14 (`resolution._resolve_robot_attacks`), tous les profils dotés de l’attaque de
  robots (`robotron_attack_supported` : `robotron-attaque/1` et ses successeurs, jusqu’à `robotron-tirs/1`, ainsi
  que `cargaison-populations/1` à `/3`).
- **Règle** : une attaque de robots (« F_f T x R ») dont la flotte n’a plus aucun vaisseau après les tirs du même
  poids, et qui ne lance donc aucun robot (les VC perdus sont pris d’abord sur ceux qui devaient se transformer,
  NBL-D85), est sans effet : une seule issue, non appliquée, au poids 14 et au nom du joueur de l’ordre, motif
  `flotte_vide` ; aucun évènement `attaque_robots`, aucun conflit sur le monde, aucun point. Elle remplace la levée
  `attaque_robots_flotte_videe_hors_tranche` de la résolution. L’attaque reste une agression notée avant les dégâts
  (§ VII.1.3 p. 39, § VIII.1 p. 47) : les tirs conditionnels qu’elle déclenche ne changent pas.
- **Classe** : information cachée entre joueurs (NBL-D70) devenue résolue ; la combinaison n’était atteignable que
  depuis le lot G (NBL-D191), qui accepte le tir qui vide sa cible.
- **Exemple** : J (Robotron), FJ à 4 VC sur E0, « FJ T 2 R » ; E, FE à 20 VC, « FE * FJ ». Chaque lot est accepté et se
  résout seul ; ensemble, FJ perd ses 4 VC, l’attaque porte `flotte_vide` et E0 n’est pas attaqué (mêmes mondes que le
  tir seul). Un tir partiel ne change rien : 1 VC perdu sur 4, « FJ T 4 R » lance encore 2 robots.
- **Sources R02** : § VI.5.1 pp. 31–32 (« il est donc possible que le nombre de robots largués sur le monde soit
  inférieur à celui indiqué ») ; § VIII.1 p. 47 (actes de combat notés avec leurs dégâts potentiels, puis
  « Résolution des déplacements (Reste-t-il des vaisseaux à la flotte ?) », puis « Résolution des conflits issus des
  attaques de robots »). Motif sur le modèle de NBL-D164 (`flotte_vide`) et NBL-D167.
- **Limite (inchangée, comportement de main)** : une attaque dont les VC à transformer sont tous détruits par les
  tirs du poids 14 mais dont la flotte garde des vaisseaux (VC non transformés ou VT) ne relève pas de la règle :
  l’issue reste publiée appliquée, sans motif, avec un évènement `attaque_robots` de montant 0 (aucun robot lancé,
  aucun conflit sur le monde). Exemple : FJ à 2 VC et 4 VT, « FJ T 4 R » ; FE à 3 VC tire
  sur FJ et détruit ses 2 VC : 0 robot, issue appliquée.
- **Hors règle (inchangé)** : une flotte vidée de ses VT par le feu après avoir transformé tous ses VC lance ses
  robots et lève toujours `attaque_robots_flotte_videe_hors_tranche` (non mesuré dans le lot) ; la sœur de
  `_check_orders` (attaque qui vide sa propre flotte) reste refusée au dépôt et levée à la résolution.
- **Lien** : `tests/regles/test_tours_combines.py` (`EmptiedAttackTests`), `tests/tours_combines_mesure.py`.

## NBL-D199 — Lot H : tir sur les protections et tir sur le monde au même tour, protections d’abord (acceptée le 17 décembre 2026)

- **Périmètre** : résolution du poids 14 des profils dotés du tir sur un monde (`world_fire_supported` :
  `robotron-tirs/1`, `missionnaire-tirs/1`).
- **Règle** : quand un monde subit au même tour un tir sur ses protections (« F_f * M ») et un tir sur ses populations
  ou ses industries (« F_f * P », « F_f * I »), les tirs sur les protections sont appliqués d’abord (NBL-D163,
  NBL-D168 s’il y en a plusieurs) ; le tir sur le monde est calculé ensuite, comme NBL-D146 et NBL-D147, sur les VP
  ou VI restants : ses pertes prennent d’abord les VP (resp. VI) qui restent, puis les populations (resp. les
  industries). Chaque tireur garde ses destructions (points de NBL-D69 et NBL-D150). Remplace la levée
  `tir_monde_et_protections_hors_tranche` de la résolution (NBL-D151). Le dépôt refuse toujours les deux tirs dans
  un même lot (`knowledge.validate`) : aucune acceptation ne change.
- **Classe** : information cachée entre joueurs (NBL-D70, NBL-D151) devenue résolue ; NBL-D195 la rendait aussi
  atteignable sur un monde industriel.
- **Exemple** : J0 (J, 5 habitants, 3 VP). P, 4 VC, tire sur les protections : 2 VP. E, 3 VC, tire sur les populations :
  2 pertes, le dernier VP puis 1 habitant. Seul, le tir de E aurait détruit 2 VP et aucun habitant. Avec 1 VP, P le
  détruit et les 2 pertes de E tuent 2 habitants.
- **Sources R02** : § VIII.1 p. 47 (« On applique les dégâts : phase 1 : on détruit les vaisseaux de protection ;
  phase 2 : on fait le reste des dégâts ») ; § VII.1.1 p. 36 (« Les VP seront détruits avant les populations »,
  « Les VI seront détruits avant les industries »). Voisines : NBL-D146 (calcul « après les tirs sur protections »),
  NBL-D147, NBL-D166 (même lecture de la phase 1 pour les trajets), NBL-D168.
- **Lecture écartée** : deux tirs lus sur le même état d’avant les tirs, les VP comptés une fois au plus par les deux
  (somme plafonnée, part de chaque tireur au prorata) : elle gaspille la perte du tir sur le monde sur des VP déjà
  détruits, ce que la phase 1 de § VIII.1 exclut, et demande un partage que la règle ne donne pas.
- **Lien** : `tests/regles/test_tours_combines.py` (`WorldAndProtectionFireTests`), `tests/regles/test_robotron_tirs.py`
  (`OutsideSliceTests.test_protection_fire_on_the_same_world`).

## NBL-D206 — Lot K : trajet par un monde où arrive, ou que traverse aussi, la flotte d’un autre joueur (acceptée le 18 décembre 2026)

- **Périmètre** : résolution du poids 14 (`_route_turn.transit_outside_slice`, paramètre facultatif `crossings`,
  appelé par `resolution.resolve_turn`) dans les profils de la garde NBL-D70 (`robotron_combat_supported` :
  `robotron-combat/1` et successeurs, `cargaison-populations/1` à `/3`), sans embuscade. Le dépôt (`knowledge`,
  NBL-D156 ; `deposit_guard`, NBL-D70) n’est pas touché.
- **Règle** : sur un monde traversé par un trajet (« F_f MM m n … o », ni le départ ni l’arrivée), le mouvement d’une
  flotte d’un autre joueur — arrivée d’un saut (« F_f M_m »), d’un trajet ou d’une sortie de trou noir, ou traversée
  par un autre trajet — n’est pas une interaction : chaque trajet se résout comme s’il était seul (sauts
  `saut_trajet` publiés, flotte sur le dernier monde), et le rapport du joueur qui traverse décrit le monde traversé
  dans son état de fin de tour, comme tout monde traversé (`report_mentions`). Restent des interactions, et lèvent
  toujours : une flotte d’un autre camp présente sur le monde traversé avant les déplacements (même en paix, même si
  elle part), des VI ou VP d’un autre camp sur ce monde après les tirs.
- **Classe** : `interaction_en_trajet_hors_tranche` des tours combinés (information cachée entre joueurs, NBL-D70).
  Classement de `parties 21 60` (82 levées, `main`) par cause au monde traversé : arrivée d’un saut d’un autre joueur
  42, arrivée d’un trajet 14, traversée par un autre trajet 4, arrivées des deux sortes 1 — soit **61 (74 %)**,
  résolues par cette règle ; protections d’un autre joueur apparues au même tour sur le monde traversé (VI ou VP
  construits par son propriétaire, absents de l’instantané) 20, et 1 cas qui les cumule avec des arrivées — **21**,
  non traités. Sur quatre graines (21 à 24, 15 parties par mode, `main`) : 66 arrivées sur 84 (79 %), 18 protections.
  Aucune flotte tierce en mouvement (qui part du monde traversé) ni protection restante après un tir n’a été mesurée.
- **Exemple** : M0 à J, J0 – M0 – N, E0 – M0. FJ (3 VC de J) suit J0 → M0 → N ; FE (2 VC d’E) saute d’E0 à M0. Chaque
  lot est accepté et se résout seul ; ensemble, le tour levait. Désormais FJ arrive à N (sauts M0, N), FE à M0, et le
  résultat de FJ est celui de son lot seul ; l’ordre de saisie ne change rien. Si FE suit E0 → M0 → J0, même chose.
  Avec une flotte de M sur M0 au départ, ou 1 VI de M sur M0, le tour lève toujours.
- **Sources R02** : § VII.1.5 p. 40 (« Il y a embuscade lorsqu’un joueur traverse un monde où se trouvent des
  vaisseaux en guerre appartenant à un autre joueur et n’ayant pas eu d’ordre exclusif au même tour » ; les vaisseaux
  « ne doivent pas s’être déplacés s’ils sont sur une flotte. En bref ils ne doivent avoir rien fait ») ; § VIII
  p. 45 (poids 14 : tirs, attaques, bombes et « mouvements » simultanés et exclusifs ; le compte rendu décrit « tous
  les mondes et flottes que vous possédez ou que vous avez croisé ce tour-ci ») ; § VIII.1 p. 47 (« Résolution des
  déplacements (Reste-t-il des vaisseaux à la flotte ? Embuscades) », après les dégâts). Une flotte qui arrive, part ou
  traverse a reçu un ordre exclusif : elle ne fait pas d’embuscade, et R02 ne lui prête aucun autre effet sur une
  flotte qui passe. Voisines : NBL-D156 (refus au dépôt des trajets par un monde occupé ou protégé connu), NBL-D165
  (fuite : seul le monde de départ), NBL-D166 (le trajet lit l’état d’après les tirs), NBL-D167 (flotte vidée par
  l’embuscade immobilisée), NBL-D173 (alliés : « flottes tierces en mouvement » inchangées).
- **Lectures écartées** : (a) la flotte qui arrive sur le monde traversé y fait une embuscade, ou le traversant la
  « croise » et lui fait subir un combat : contraire à § VII.1.5 (ordre exclusif) ; (b) chronologie des sauts (la
  flotte qui arrive la première au monde voit l’autre) : R02 traite les mouvements du poids 14 simultanément, sans
  rang ; (c) publier au joueur qui arrive la flotte qui traverse son monde (« {F_73 … du M_54 vers M_247} » de
  l’exemple p. 40) : ce serait un format publié nouveau ; le moteur ne publie déjà pas les flottes de passage, comme
  pour une flotte en paix des profils à embuscade (limite). Pour la sous-classe des protections construites au même
  tour, l’embuscade des VI et VP (§ VII.1.5) n’existe dans aucun profil sans embuscade : la levée demeure.
- **Politique de version (NBL-D55)** : correction sur place, sans nouveau profil. La règle ne joue que là où le tour
  levait (un monde traversé n’avait alors, outre l’auteur, que des mouvements d’autres joueurs) ; un tour résolu avant
  K ne passe par aucun monde visé par le mouvement d’un autre joueur, et rien n’y change. `crossings` est facultatif
  (faux par défaut : comportement de `main`), hors des profils de la garde rien ne change (`trajet-ordinaire/1`,
  profils à embuscade, Missionnaire : limite). Évènements existants : format publié identique.
- **Point de reprise** : NBL-D207.
- **Lien** : `tests/regles/test_trajets_croises.py` (`CrossedRouteTests`).

## NBL-D208 — Lot L : trajets croisés dans les profils lançables (acceptée le 18 décembre 2026)

- **Périmètre** : résolution du poids 14 dans les profils de `crossed_routes_supported` : ceux de K (garde NBL-D70),
  la chaîne lançable sans embuscade (`trajet-ordinaire/1`, `fin-pilote-sans-tresors/1`, `capture-ordinaire/1`,
  `pilote-ordinaire/3`, `mines-conventions/1`, `pilote-ordinaire/4`, et `robotron-destructions/1`, qui reprend
  `trajet-ordinaire/1` ; `transit_outside_slice`, paramètre `crossings` de K) et tous les profils à embuscade (`fleet_ambush_supported` : v6, v7, `pilote-ordinaire/5` à `/7`,
  `mines-population-locale/1`, `neutralisation-mines/1`, `rapport-chargements-mp/1`, piratage, trésors, alliances… ;
  `plan_fleet_ambushes`, paramètre facultatif `crossings`). Le dépôt n’est pas touché.
- **Classement de départ** (`parite_fuzz.py 300`, `main`) : 167 levées `interaction_en_trajet_hors_tranche` « dues
  aux ordres » dans les 12 profils mesurés, 110 dans la variante `--pirates` (4 profils). L’écart avec les 35 du
  classement de K vient de l’outil : K n’instrumentait que `transit_outside_slice`, appelé seulement par les 6 profils
  sans embuscade (4 + 7 + 8 + 8 + 3 + 5 = 35, dont 34 arrivées d’un saut et 1 protection) ; les 132 autres levées
  viennent des 6 profils à embuscade, où le même code est levé par `plan_fleet_ambushes`. Classement de ces 167 par
  cause au monde traversé (outil hors dépôt `/tmp/devL/outils/classer_fuzz.py`, par tour) : arrivées ou traversées
  d’un autre joueur (avec ou sans départ) 85 ; départ seul d’une flotte d’un autre camp qui se trouvait sur le monde
  traversé (profils à embuscade) 65 ; flotte d’un autre camp immobile sur le monde traversé, avec un mouvement 15 ;
  protections 2. Variante `--pirates` (110) : 57, 38, 13 et 2.
- **Règle** : comme NBL-D206, le mouvement d’une flotte d’un autre joueur vers un monde traversé, ou à travers lui,
  n’est pas une interaction : chaque trajet se résout comme s’il était seul (sauts `saut_trajet`, flotte sur le dernier
  monde). Dans les profils à embuscade s’y ajoute le **départ** d’une flotte d’un autre camp qui se trouvait sur le
  monde traversé : elle a reçu un ordre exclusif, ne fait pas d’embuscade (R02 § VII.1.5 p. 40 : les vaisseaux qui
  embusquent « ne doivent pas s’être déplacés s’ils sont sur une flotte ») et R02 ne lui prête aucun autre effet. La
  règle ne joue que là où le tour levait (première levée du monde croisé, dans l’ordre d’examen de la base) ; elle est
  refusée, et le tour lève toujours `interaction_en_trajet_hors_tranche`, si le trajet croisé a, sur un de ses mondes
  traversés, une flotte d’un autre camp qui y reste (même en paix, alliée ou ayant un ordre exclusif), une annulation
  d’embuscade (`Z m`), ou des protections d’un autre camp ; s’il subit une embuscade ; si un des mouvements qui le
  croisent en subit une ; ou si l’examen des autres trajets lève ensuite un autre code (il lève alors
  `interaction_en_trajet_hors_tranche`, comme avant).
- **Spécificités** : **embuscades** — la base continue d’embusquer seule (une flotte immobile en guerre sans ordre
  exclusif) ; une embuscade sur le trajet croisé ou sur un mouvement qui le croise fait lever (recalcul au point de
  reprise non fait) ; un trajet vidé par une embuscade avant le monde croisé reste immobilisé sans examen de la suite
  (NBL-D167), inchangé. **Trous noirs** — la sortie tirée d’un trou noir (`plan_black_hole_passage`, avant l’examen)
  compte comme une arrivée sur le monde de sortie ; le saut par le trou noir lui-même n’est jamais un monde traversé.
  **Alliances** (`alliances/1`, NBL-D173) — une alliance ne rend pas immobile une flotte inoffensive pour L : toute
  flotte d’un autre camp qui reste sur le monde croisé fait lever ; aucune règle d’alliance n’est lue par L.
  **Missionnaire** — chaîne exclue (`missionnaire-possession/1` et successeurs) : la Jihad (`destruction_en_jihad` au
  poids 14), la conversion et les martyrs lisent les flottes présentes ; profils non lançables, aucun tour mesuré ;
  ils lèvent comme avant. Exclus aussi : les Explorateurs (découvertes d’un monde atteint par deux joueurs au même
  tour) et les maillons non lançables sans embuscade (`blocage-industriel/1`, `fuite-directe/1`,
  `flottes-videes/1`, `pilote-ordinaire/2`…).
- **Matrice** (`tests/regles/test_trajets_lancables.py`, `test_matrix`) : changent les 12 profils de `parite_fuzz.py`, les 4
  de `--pirates`, `robotron-destructions/1` et tous les profils à embuscade ; déjà couverts par K et inchangés : `robotron-combat/1` et
  successeurs, `cargaison-populations/1` à `/3` ; inchangés : chaîne du Missionnaire, Explorateurs, maillons non
  lançables sans embuscade.
- **Politique de version (NBL-D55)** : correction sur place, sans nouveau profil ; `crossings` est facultatif (faux par
  défaut : comportement antérieur pour un double ou un appelant qui ne le passe pas). Un tour résolu avant L n’a
  rencontré aucun monde croisé examiné (sinon il levait) : rien n’y change (mesure). Format publié identique (aucun
  évènement ni motif nouveau).
- **Lectures écartées** : (a) la flotte qui part du monde traversé y fait l’embuscade avant de partir, ou « croise »
  le traversant : contraire à § VII.1.5 ; (b) résoudre aussi une flotte d’un autre camp qui reste en paix ou avec un
  ordre exclusif (≈ 40 des levées restantes) : le point de reprise devrait recalculer la posture et l’exclusivité de
  chaque flotte du monde traversé depuis les cadres, que rien ne contrôle aujourd’hui ; laissé en limite.
- **Point de reprise** : NBL-D209.
- **Lien** : `tests/regles/test_trajets_lancables.py`, `tests/regles/test_ambush_turn.py`, `tests/regles/test_route_turn.py`,
  `tests/regles/test_black_hole_traversal.py`.

## NBL-D210 — Lot L : protections construites au même tour sur un monde traversé, lecture de R02 (acceptée le 18 décembre 2026)

- **Question** : dans les profils de la garde NBL-D70, 21 levées sur 82 (`parties 21 60`) viennent de VI ou VP d’un
  autre joueur construits au même tour sur le monde traversé, absents de l’instantané et du rapport.
- **Lecture** : R02 § VIII.1 (p. 46 et 47) ordonne l’évaluation par poids : les constructions de VC, VT, **VI, VP**
  sont au poids 3, les combats et déplacements au poids 14. Les protections construites au même tour sont donc
  présentes quand le trajet traverse le monde. Selon § VII.1.5 p. 40, les protections d’un monde embusquent comme des
  vaisseaux (exemple : « Les VI du monde 463 ont fait une embuscade (**) à la flotte 73 »), sauf annulation (`Z m`,
  « VI, VP, VC et VT reçoivent l’ordre de laisser passer ») ou alliance.
- **Décision** : R02 ne permet pas de trancher simplement. Résoudre le cas demanderait l’embuscade des protections,
  qui n’existe dans aucun profil (même les profils à embuscade lèvent sur des protections publiées d’un autre camp,
  `plan_fleet_ambushes`), et un dépôt qui ne peut pas la prévoir (information cachée). Les traiter comme absentes
  contredirait le poids 3. La levée est maintenue ; limite documentée.

## NBL-D211 — Lot M : flotte en paix ou alliée restée sur un monde d’un trajet croisé (acceptée le 18 décembre 2026)

- **Question** : après L, `parite_fuzz.py 300` levait encore 46 `interaction_en_trajet_hors_tranche` dues aux ordres
  (34 avec `--pirates`). Classement (outil hors dépôt `/tmp/devM/outils/classer_m.py`, et
  `/tmp/devL/outils/classer_restes.py`) : flotte d’un autre camp immobile sur le monde croisé sans être prise en
  embuscade 23 (17 en `--pirates`), trajet croisé pris en embuscade par une flotte immobile 20 (15), mouvement croisant
  pris en embuscade 1 (0), protections 2 (2).
- **Lecture de R02** (vérifiée dans `Regles_Nebula.pdf`) : § VII.1.5 pp. 39-40 : « Il y a embuscade lorsqu’un joueur
  traverse un monde où se trouvent des vaisseaux en guerre appartenant à un autre joueur et n’ayant pas eu d’ordre
  exclusif au même tour » ; la règle ne prête aucun autre effet à la traversée. § VII.3.4 p. 43 : « Une flotte en paix
  ne fait pas d’embuscade. » § VII.3.1 p. 42 : « Vos vaisseaux ne lui feront plus d’embuscade. Il pourra donc se
  déplacer librement chez vous. » § VIII p. 45 : déplacements simultanés au poids 14. Un trajet traverse donc sans
  interaction une flotte en paix ou d’un joueur qui a déclaré le traversant allié.
- **Règle** (`_ambush_turn.plan_fleet_ambushes`, contrôle final des trajets croisés de L, prédicat `_tolerated`) :
  dans les profils à embuscade de `crossed_routes_supported`, une flotte d’un autre camp qui reste sur un monde
  traversé d’un trajet croisé ne fait plus lever si elle est en paix (posture de l’état au poids 14) ou si son
  propriétaire a déclaré allié le joueur du trajet (alliances de NBL-D173). Le trajet se résout comme seul.
- **Périmètre** : profils à embuscade seulement ; les profils sans embuscade (`transit_outside_slice`) ne comptaient
  aucune levée de ce type (leurs restes sont des protections) et ne changent pas. Missionnaire et Explorateurs restent
  exclus (`crossed_routes_supported` inchangé).
- **Point de reprise** (`checkpoint._valid_crossed_routes`) : la flotte restée n’est admise que si elle est en paix au
  cadre qui précède « 14 », ou si `(propriétaire, joueur du trajet)` figure dans les alliances publiées du résultat
  (contrôlées par `_valid_result_alliances`). Toute autre flotte restée, non vidée, sans ordre de mouvement, fait
  refuser (sauf l’auteure d’une embuscade, NBL-D213).
- **Politique de version (NBL-D55)** : correction sur place ; la règle ne joue que là où le tour levait. Aucun
  paramètre nouveau ; format publié, rejeu et restauration inchangés.
- **Lien** : `tests/regles/test_flottes_presentes.py`, `tests/regles/test_trajets_lancables.py`.

## NBL-D212 — Lot M : flotte en guerre avec un ordre exclusif restée sur le monde croisé (acceptée le 18 décembre 2026)

- **Lecture** : selon § VII.1.5 p. 40, elle ne fait pas d’embuscade (« ils ne doivent pas avoir tiré ou avoir reçu
  d’ordre de tir conditionnel ») ; le trajet devrait la traverser sans interaction.
- **Décision** : levée maintenue. L’exclusivité du moteur porte sur les ordres restés après les refus du poids 1
  (`_check_orders`). Une issue non appliquée qui prouve que l’ordre est resté au lot, comme `condition_non_remplie`
  (tir conditionnel non déclenché), prouve l’exclusivité ; seul le refus au poids 1 reste indiscernable d’un ordre
  absent pour l’embuscade, car il retire l’ordre du lot. Le point de reprise (`_valid_crossed_routes`) reproduit la
  condition du moteur : une auteure d’embuscade dont un ordre exclusif du lot gelé n’a pas l’issue
  `budget_du_poids_1_insuffisant` (`HIDDEN_BUDGET_REFUSAL`, recalculée par `_valid_result_budget`) est refusée
  (revue du lot M, lot N). Restes : 3 sans pirates, 1 en `--pirates`.
- **Lien** : `tests/regles/test_trajets_lancables.py` (`flotte_immobile_en_guerre_ordre_exclusif`),
  `tests/regles/test_flottes_presentes.py` (`test_author_with_exclusive_order_left_in_batch_is_refused`).

## NBL-D213 — Lot M : embuscade ordinaire sur un trajet croisé, point de reprise, outil et mesures (acceptée le 18 décembre 2026)

- **Règle** : dans les profils à embuscade de `crossed_routes_supported`, un trajet croisé peut subir une embuscade
  ordinaire : le calcul existant s’applique tel quel, car les mouvements qui le croisent ne font que passer (NBL-D208)
  et n’entrent ni parmi les tireurs (ils se déplacent) ni dans le calcul (`resolve_ambush_attack` de l’auteure et de
  la victime seules). L’auteure est la seule flotte immobile d’un autre camp, en guerre, sans ordre exclusif, non
  alliée, des mondes traversés ; une flotte vidée est immobilisée au monde de l’embuscade (NBL-D167). Lèvent
  toujours : un mouvement croisant qui subit lui-même une embuscade, une seconde flotte en guerre (embuscade multiple,
  ou flotte avec un ordre exclusif, NBL-D212), une annulation `Z m`, des protections.
- **Point de reprise** (`_valid_crossed_routes`) : pour un trajet croisé publié avec une `embuscade` : une seule
  embuscade, sur un monde traversé ; exactement une flotte d’un autre camp restée en guerre, non alliée, non vidée, sur
  les mondes traversés, au monde de l’embuscade, d’un joueur (pas neutre), sans ordre exclusif appliqué ; trajectoire
  exacte (sauts jusqu’au monde, `embuscade`, pertes `perte_{vc,vt,mp}_embuscade` dans l’ordre du moteur, d’auteur
  cette flotte, montants entiers positifs, puis les sauts restants, ou aucun si la flotte est vidée : issue
  `flotte_vide` non appliquée et flotte sur le monde de l’embuscade) ; aucun mouvement croisant pris en embuscade. Les
  montants de l’embuscade ne sont pas recalculés ici, comme pour toute embuscade (niveau de contrôle existant) ; le
  calcul nouveau de M, l’absence d’interaction avec le croisement, l’est.
- **Contrefaçons refusées** (`point_de_reprise_incoherent`, `tests/regles/test_flottes_presentes.py`) : flotte en paix
  passée en guerre (NBL-D211) ; auteure changée, embuscade retirée ou déplacée, perte négative, perte de MP avant celle
  de VC, auteure passée en paix, seconde flotte en guerre au monde de l’embuscade, trajet arrêté au monde de
  l’embuscade sans être vidé (NBL-D213) ; avec L : flotte en guerre plantée sur le monde traversé sans embuscade.
  Une flotte en paix plantée de même est admise (elle n’interagit pas).
- **Dépôt** : inchangé (NBL-D70 non touché) ; M ne lève rien de nouveau.
- **Outil** : `tests/parite_fuzz.py` : `M_CODES`, `before_m`, `m_rule_played` ; `--comparer … --seul-m` ;
  `--reprise-m` (cycle réel puis point de reprise de chaque tour où joue M, `l_cases(…, played=m_rule_played)`) ;
  `--base=<graine>` change la graine de base (20261213 par défaut) des galaxies, de `--traces`, des compteurs et des
  reprises.
- **Mesures** : voir [M — flottes présentes sur un monde croisé](../archives/parite-depot-resolution.md#m--flottes-présentes-sur-un-monde-croisé).

## NBL-D214 — Lot O : mouvement croisant pris lui-même en embuscade (acceptée le 18 décembre 2026)

- **Question** : après M et N, `parite_fuzz.py 300` levait encore 6 `interaction_en_trajet_hors_tranche` dues aux
  ordres (5 avec `--pirates`, 1 dans les profils à embuscade nommés). Classement sur deux bases
  (`--base=20261213` et `--base=7`, plus `--base=99` pour le classement seul ; outil hors dépôt
  `/tmp/devO/outils/classer_o.py`, par appel de `plan_fleet_ambushes`) : flotte en guerre avec un ordre exclusif
  (NBL-D212) 3 / 1 / 5 / 7 / 6 / 1 (bases 20261213, 20261213 `--pirates`, 7, 7 `--pirates`, 99, 99 `--pirates`) ;
  protections (NBL-D210) ou levée hors croisement 1 / 2 / 6 / 3 / 0 / 4 ; mouvement croisant pris en embuscade (le
  trajet croisé l’étant aussi) 1 / 2 / 1 / 2 / 0 / 1 (dont 1 + 1 avec aussi une flotte à ordre exclusif) ; deux flottes
  en guerre au même monde traversé (embuscade multiple) 0 / 0 / 0 / 1 / 0 / 1 ; sans embuscade 1 / 0 / 3 / 0 / 0 / 0.
- **Lecture de R02** (`Regles_Nebula.pdf`, § VII.1.5 pp. 39-40) : « Il y a embuscade lorsqu’un joueur traverse un monde
  où se trouvent des vaisseaux en guerre appartenant à un autre joueur et n’ayant pas eu d’ordre exclusif » ; « Les
  vaisseaux effectuant une embuscade ont le droit à un tir gratuit sur chaque flotte prise en embuscade […] surtout si
  plusieurs flottes sont prises en embuscade en même temps, puisque chacune se prendra les dégâts. » § VIII p. 45 :
  déplacements simultanés au poids 14. Chaque flotte traversante subit donc sa propre embuscade, calculée sur elle
  seule ; le croisement de deux mouvements n’est pas une interaction (NBL-D208).
- **Règle** (`_ambush_turn.plan_fleet_ambushes`, `_crossing_clear`, `_clear`) : dans les profils à embuscade de
  `crossed_routes_supported`, un mouvement qui croise un trajet croisé peut subir une embuscade ordinaire ; le calcul
  existant (`_plan`, `resolve_ambush_attack` de l’auteure et de la victime seules) s’applique tel quel, sans le trajet
  croisé. Condition, la même que NBL-D213 sur le trajet du mouvement : aucune annulation `Z m` sur ses mondes
  traversés, et aucune flotte immobile d’un autre camp autre que tolérée (en paix, alliée, ou son auteure). Une
  flotte vidée est immobilisée au monde de l’embuscade (NBL-D167). Sinon le tour lève toujours.
- **Point de reprise** (`checkpoint._valid_crossed_routes`, `ambush_author`) : un mouvement croisant publié avec une
  `embuscade` doit être un trajet (`ROUTE`) ; son trajet est contrôlé comme celui de NBL-D213 (une seule embuscade,
  sur un monde traversé, une seule flotte d’un autre camp restée en guerre, non alliée, non vidée, d’un joueur, sans
  ordre exclusif resté au lot hors `HIDDEN_BUDGET_REFUSAL` (NBL-D212, lot N), au monde de l’embuscade ; aucune `Z m`
  sur ses mondes traversés ; trajectoire exacte : sauts, `embuscade`, pertes dans l’ordre du moteur, d’auteur cette
  flotte, montants entiers positifs, puis les sauts restants ou `flotte_vide`). Les montants de l’embuscade ne sont pas
  recalculés (niveau existant). L’annulation `Z m` est désormais contrôlée sur tous les mondes traversés du trajet
  croisé, comme dans le moteur (avant : jusqu’au monde où une embuscade le vide).
- **Contrefaçons refusées** (`point_de_reprise_incoherent`, `tests/regles/test_embuscades_multiples.py`) : sur le mouvement
  croisant pris en embuscade : auteure changée, embuscade retirée, embuscade déplacée, perte négative, auteure passée
  en paix, seconde flotte en guerre au monde de l’embuscade, flotte vidée qui poursuit son trajet.
- **Politique de version (NBL-D55)** : correction sur place ; la règle ne joue que là où le tour levait (elle retire
  une condition de levée). Aucun paramètre nouveau ; format publié, rejeu et restauration inchangés. Dépôt inchangé
  (NBL-D70 non touché).
- **Lien** : `tests/regles/test_embuscades_multiples.py`.

## NBL-D215 — Lot O : embuscade par plusieurs flottes d’un trajet croisé (acceptée le 18 décembre 2026)

- **Question** : plusieurs flottes en guerre (au même monde, ou sur plusieurs mondes traversés) peuvent embusquer le
  même trajet croisé (R02 § VII.1.5 p. 40 : « Si beaucoup de vaisseaux font une embuscade »).
- **Décision** : levée maintenue. Le calcul d’embuscade existant, hors croisement, ne traite pas plusieurs auteures :
  il lève `embuscade_multiple_ou_neutre_hors_tranche` (`_plan` : plus d’une tireuse au monde, ou seconde embuscade du
  même trajet). Il n’y a donc pas de calcul à appliquer tel quel ; en créer un (ordre des tirs, cumul, flotte vidée
  entre deux mondes) dépasse ce lot et ne serait pas recalculable par le point de reprise actuel. 2 cas mesurés sur
  six séries (`--pirates`, bases 7 et 99), tous à deux flottes sur un même monde.

## NBL-D242 — Lot Q, bloc D (Q20) : flotte en guerre avec un ordre exclusif restée sur un monde croisé (acceptée le 19 décembre 2026)

- **Question** : NBL-D212 maintenait la levée d’un trajet croisé quand une flotte d’un autre camp, en guerre, restait
  sur un monde traversé avec un ordre exclusif (tir, tir conditionnel), parce que l’exclusivité d’un ordre refusé au
  poids 1 n’était pas lisible au point de reprise.
- **Lecture de R02** : § VII.1.5 p. 40 : les vaisseaux qui embusquent « ne doivent pas avoir eu d’ordre exclusif au
  même tour […] ne doivent pas avoir tiré ou avoir reçu d’ordre de tir conditionnel » ; la règle ne prête aucun autre
  effet à la traversée. Une telle flotte laisse donc passer le trajet.
- **Décision** : dans les profils à embuscade (`plan_fleet_ambushes`, paramètre facultatif `extended`, `_clear`), une
  flotte immobile dont un ordre exclusif est resté au lot après le poids 1 est tolérée sur un monde d’un trajet
  croisé, comme une flotte en paix (NBL-D211). L’exclusivité est celle du moteur : un ordre refusé au poids 1
  (`budget_du_poids_1_insuffisant`, publié comme issue et recalculé par `_valid_result_budget`, NBL-D160) est retiré
  du lot ; la flotte embusque alors comme une flotte sans ordre. Le refus est donc déjà publié de façon lisible :
  aucune donnée nouvelle.
- **Point de reprise** : `_valid_result_routes` rejoue `plan_fleet_ambushes` avec les ordres exclusifs du lot gelé
  moins ceux dont l’issue porte `budget_du_poids_1_insuffisant` (NBL-D249).
- **Contrefaçons refusées** : embuscade ajoutée par la flotte à ordre exclusif ; refus du poids 1 publié à tort pour
  son ordre (elle aurait alors embusqué).
- **Lien** : `tests/regles/test_lot_q_trajets.py` (`ExclusiveOrderTests`), `tests/regles/test_flottes_presentes.py`,
  `tests/regles/test_trajets_lancables.py`.

## NBL-D243 — Lot Q, bloc D (Q21) : embuscade par plusieurs flottes (acceptée le 19 décembre 2026)

- **Règle** : celle de NBL-D223. Sur un monde traversé, toutes les auteures (flottes d’un ou plusieurs joueurs, et
  protections, NBL-D244) tirent ensemble sur la flotte traversante comme un tir concentré : puissances exactes
  additionnées, CAtt doublé, un seul arrondi, une seule défense (`duel.resolve_concentrated_ambush`) ; avec une seule
  auteure, le calcul est exactement `resolve_ambush_attack`. Sur plusieurs mondes traversés, les embuscades se
  suivent dans l’ordre du trajet, chacune sur la flotte laissée par la précédente ; une flotte vidée s’arrête au monde
  de l’embuscade (NBL-D167, profils de `combat_fallback_supported`), sinon `embuscade_flotte_detruite_hors_tranche`.
- **Publication** : types d’évènements existants. Pour chaque embuscade : `embuscade` au monde, puis les pertes VC, VT
  et MP, chacune partagée entre les auteures au prorata de leur puissance exacte (`split_grouped_loss`, NBL-D60),
  un évènement `perte_*_embuscade` par auteure dont la part n’est pas nulle, dans l’ordre des identifiants ; l’auteure
  d’une perte est une flotte ou, pour des protections, le monde (NBL-D244). Un trajet peut publier plusieurs
  `embuscade`. L’embuscade d’une seule flotte sur un seul monde garde exactement son format.
- **Points** : aucun profil ne compte les vaisseaux détruits par une embuscade de flotte (inchangé) ; la part de
  NBL-D60 ne sert qu’à la publication. Exception : les protections d’un Robotron (NBL-D244).
- **Restent levés** : flotte neutre parmi les auteures (`embuscade_multiple_ou_neutre_hors_tranche` : le joueur
  neutre n’a pas de niveau d’ATT), trajet qui revisite son départ ou son arrivée
  (`embuscade_revisite_extremite_hors_tranche`), flotte vidée sans `combat_fallback_supported`.
- **Limite (rédaction corrigée après la revue du lot Q)** : la levée de l’embuscade neutre n’est pas une règle de
  R02 mais une limite de la tranche. R02 § VII.2 p. 41 dit au contraire que le joueur neutre « ne se défend jamais.
  Cependant, il fera des embuscades avec ses vaisseaux » : une flotte neutre embusque. La levée est maintenue (aucun
  niveau d’ATT du joueur neutre n’est fixé par R02 ni tranché ici) ; l’embuscade neutre reste à faire dans un futur
  profil, avec l’arbitrage de ce niveau.
- **Code** : `_ambush_turn._plan` (avec `extended`), `_strike`, `AmbushLeg`, `Ambush.legs`, `route_trail` (évènements
  du trajet, partagés par la résolution et le point de reprise).
- **Contrefaçons refusées** (`tests/regles/test_lot_q_trajets.py`, `ConcentratedAmbushTests`) : toute la perte imputée à une
  seule auteure, part réduite ou augmentée d’une unité, auteure passée en paix, embuscade retirée, auteures de deux
  mondes échangées.

## NBL-D244 — Lot Q, bloc D (Q22) : protections d’un monde traversé (acceptée le 19 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D359.**

- **Règle** : celle de NBL-D223. Les VI et VP d’un monde traversé, d’un autre joueur que la flotte traversante,
  embusquent comme des vaisseaux en guerre (R02 § VII.1.5 p. 40 : « Les VI du monde 463 ont fait une embuscade » ;
  § III.5.1 p. 10 : « Il n’existe aucune différence (mise à part leur dénomination) entre les VI, VP et VC ») : force
  d’un VC par protection, au niveau ATT de leur propriétaire, sans cargaison ; avec les flottes du monde, un seul tir
  concentré (NBL-D243). Sauf `Z m` de leur propriétaire, alliance déclarée par lui envers le joueur traversant, ou
  ordre exclusif des protections (aucun ordre de tir des VI ou VP n’existe dans les profils : cas vide). Les
  protections comptées sont celles d’après les tirs du poids 14, donc celles construites au poids 3 du même tour
  (NBL-D210).
- **Profils** : à embuscade (`plan_fleet_ambushes`, `extended`) ; et, nouveau, les profils sans embuscade de flotte de
  `crossed_routes_supported` (garde NBL-D70 `robotron-combat/1` et successeurs, `cargaison-populations/1` à `/3` ;
  chaîne `trajet-ordinaire/1` à `pilote-ordinaire/4`, `robotron-destructions/1`) : `transit_outside_slice`
  (paramètre facultatif `exclusive`) ne compte plus ces protections et `_ambush_turn.plan_shield_ambushes` les fait
  embusquer. Une protection d’un Robotron (profils de `robotron_destructions_supported`) lui rapporte 2 points par VC
  ou VT détruit (R02 § VI.5 p. 31, comme NBL-D67 et NBL-D69 ; trace interne `destruction_du_robotron`, d’unité le
  monde).
- **Restent levés** : protections d’un monde neutre (`interaction_en_trajet_hors_tranche`) ; hors de
  `crossed_routes_supported` (Missionnaire, Explorateurs, maillons non lançables) ; trajet qui revisite le monde
  protégé à son départ ou à son arrivée.
- **Limite (rédaction corrigée après la revue du lot Q)** : la première rédaction justifiait la levée sur un monde
  neutre par « le joueur neutre ne se défend jamais » (§ VII.2 p. 41). C’est une lecture partielle : la même phrase
  poursuit « Cependant, il fera des embuscades avec ses vaisseaux », et les VI et VP sont des vaisseaux (§ III.5.1
  p. 10). La levée n’est donc pas une règle mais une limite de la tranche (le joueur neutre n’a pas de niveau d’ATT
  tranché) ; elle est maintenue, et l’embuscade neutre (flottes et protections) reste à faire dans un futur profil
  (même limite que NBL-D243).
- **Portée dans les profils sans embuscade de flotte** : dans les profils de `crossed_routes_supported` qui n’ont pas
  `fleet_ambush_supported` (garde NBL-D70, `cargaison-populations/1` à `/3`, chaîne `trajet-ordinaire/1` à
  `pilote-ordinaire/4`, `robotron-destructions/1`), la règle n’est appliquée qu’aux protections
  (`plan_shield_ambushes`) : une flotte en guerre d’un autre camp sur un monde traversé n’y embusque pas, le trajet
  lève comme avant (`transit_outside_slice`, flotte en paix tolérée, NBL-D211).
- **Dépôt** : inchangé. Les protections publiées d’un autre camp restent refusées au dépôt (NBL-D156) ; ce refus
  devient excessif dans les profils de la règle (limite, bloc E).
- **Point de reprise** : `_valid_result_routes` rejoue `plan_fleet_ambushes` ou `plan_shield_ambushes` sur les
  protections recalculées depuis l’instantané et le lot gelé (Q13, NBL-D231).
- **Contrefaçons refusées** : embuscade des protections retirée, perte imputée à une flotte au lieu du monde, VI et VP
  effacés des cadres, perte des protections retirée d’une embuscade concertée.

## NBL-D245 — Lot Q, bloc D (Q24) : annulation d’embuscade `Z m` sur un monde d’un trajet croisé (acceptée le 19 décembre 2026)

- **Question** : `_clear` (lots M et O) faisait lever tout trajet croisé dont un monde traversé portait une `Z m`
  (NBL-D208, NBL-D213, NBL-D214).
- **Lecture de R02** : § VII.1.5 p. 40 et § VII.3.5 p. 43 : « tous les vaisseaux s’y trouvant, VI, VP, VC et VT
  reçoivent l’ordre de laisser passer tout le monde ». Le croisement n’est pas une interaction (NBL-D208).
- **Décision** : avec `extended`, un monde annulé d’un trajet croisé se traite comme hors croisement : `_plan` y
  applique la règle existante de `Z m` (possession au poids 14, sinon
  `annulation_embuscade_possession_changee_hors_tranche` ; une flotte d’un tiers en guerre, sans ordre exclusif ni
  alliance, lève `annulation_embuscade_forces_tierces_hors_tranche`, inchangé), et les flottes du déclarant y sont
  tolérées par `_clear`.
- **Contrefaçon refusée** : embuscade ajoutée sur le monde annulé.

## NBL-D246 — Lot Q, bloc D (Q25) : flotte d’un autre camp présente sur un monde traversé, profils sans embuscade (acceptée le 19 décembre 2026)

- **Question** : dans les profils sans embuscade de flotte de `crossed_routes_supported`, une flotte d’un autre camp
  présente sur le monde traversé avant les déplacements faisait lever, même en paix, vide ou sur le départ (Limites
  de K).
- **Lecture de R02** : seule une flotte en guerre, immobile, sans ordre exclusif embusque (§ VII.1.5 p. 40 ; § VII.3.4
  p. 43 : « Une flotte en paix ne fait pas d’embuscade ») ; R02 ne prête aucun autre effet à la traversée ; une
  flotte sans vaisseau ne tire pas.
- **Décision** : `transit_outside_slice` (paramètre facultatif `exclusive`, passé seulement dans ces profils) ne compte
  plus une flotte sans vaisseau après les tirs, en paix (posture du poids 14), qui part (mouvement), ou dont un ordre
  exclusif est resté au lot. Une flotte en guerre, immobile, sans ordre exclusif lève toujours : elle ferait
  l’embuscade que ces profils n’ont pas (introduire l’embuscade de flotte dans ces profils est hors du bloc).
- **Point de reprise** : `_valid_result_routes` rejoue `transit_outside_slice` avec les mêmes paramètres ;
  `_valid_crossed_routes` ne refuse plus, sur un trajet croisé, que la flotte qui aurait fait lever.
- **Contrefaçons refusées** : flotte en paix ou partie passée en guerre et restée aux cadres.
- **Dépôt** : inchangé ; le refus au dépôt d’un trajet par un monde où une flotte d’un autre camp est publiée
  (NBL-D156) devient excessif pour une flotte en paix ou vide (limite, bloc E).

## NBL-D248 — Lot Q, bloc D (Q23) : tir sur des protections absentes (acceptée le 19 décembre 2026)

- **Question** : un tir sur les protections d’un monde qui n’en a plus aucune au poids 14 (retirées par transfert ou
  conversion, ou prises par un autre tir) levait `protections_absentes_hors_tranche` (combinaison observée en
  mi-partie, revue du lot K).
- **Décision** : comme NBL-D164, le tir est sans effet : issue non appliquée, motif existant `cible_vide`, aucun
  `tir_protections` ni perte ; l’agression demeure (tirs conditionnels déclenchés, § VII.1.3). Dans un groupe de tirs
  concentrés sur un monde vide, chaque tir est `cible_vide`. Tous profils dotés du tir sur protections
  (`plan_protection_shots`, paramètre facultatif `idle`). Un tir sans effet ne rend pas le monde « visé » pour
  `traversee_monde_vise_hors_tranche`.
- **Point de reprise** (`checkpoint._valid_protection_fire_idle`, nouveau) : monde du tireur au cadre qui précède
  « 14 » (et à l’instantané) ; ses VI et VP à ce cadre égaux à ceux que donnent l’instantané et le lot gelé
  (`_protections_before_fourteen`) ; `cible_vide` si et seulement si ils sont nuls ; issue unique, non appliquée,
  au joueur et au poids de l’ordre, sans `tir_protections` ni perte de ce tireur.
- **Contrefaçons refusées** : VI ajoutés aux cadres d’un monde vide ; issue `cible_vide` passée appliquée ;
  `cible_vide` publié pour un tir réel.

## NBL-D298 — Lot S1-c : division par zéro du partage d'une cargaison au combat (acceptée le 19 décembre 2026)

- **Constat (générateur)** : dans `complet/1`, la résolution calculait pour chaque flotte touchée les deux partages
  (N / C et N / R) ; pour une flotte qui ne porte que des robots, le partage N / C divisait par zéro
  (`ZeroDivisionError`, plantage du moteur au lieu d'un résultat).
- **Décision** : dans `complet/1`, chaque flotte ne calcule que le partage qu'elle suit (`cargo_split` : N / R si elle
  porte des robots, N / C sinon) ; ailleurs, inchangé.

## NBL-D347 — Le neutre combat, au niveau 1 (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.1.1 p. 36 (tirs sur les mondes et les flottes) ; § VII.1.5 p. 40 (embuscade) ; § VII.2 p. 41.
- **Décision** (`complet/1`) : on peut tirer sur les VI, VP, populations, industries et flottes du neutre, sans l'avoir d'abord
  attaqué par un autre moyen. Ses VI, VP et VC embusquent un trajet. R02 ne donne pas ses niveaux : ATT et DEF 1 (choix du
  projet, le niveau de départ des joueurs). Il ne marque aucun point ; ceux du tireur suivent le barème ordinaire de sa classe.
- **Ordre des effets** : un monde vidé par un tir du poids 14 est neutre quand ses protections embusquent ensuite.
- **Dépôt** : une flotte en guerre peut partir vers un monde inconnu et traverser un monde occupé. Ces refus prudents, sans
  source, retiraient des coups que R02 permet.
- **Tests** : `tests/regles/test_regles_neutre_mines_robots.py`.

## NBL-D352 — « Z m » vaut pour tous les vaisseaux du monde et pour tout le tour (acceptée le 24 décembre 2026)

> **Remplacée par NBL-D437** dans `complet/1`, le 26 décembre 2026.

- **Source** : R02 § VII.1.5 p. 40 et § VII.3.5 p. 43 (« tous les vaisseaux s'y trouvant (VI, VP, VC et VT) reçoivent l'ordre
  de laisser passer tout le monde » ; la désactivation dure le tour).
- **Décision** (`complet/1`) : l'ordre reste acquis si le monde change ensuite de propriétaire, et il retient aussi les flottes
  des autres joueurs et du neutre. Ces deux cas levaient, et le repli annulait alors le trajet d'un tiers.
- **Tests** : `tests/regles/test_regles_neutre_mines_robots.py`.

## NBL-D354 — Populations tuées à bord : ni pénalité ni martyr (acceptée le 24 décembre 2026)

> **Étendue par NBL-D441** dans `complet/1`, le 26 décembre 2026.

- **Sources** : FAQ N02 (pas de points de martyrs) et N03 (le tireur ne perd rien, « sauf Robotron bien sûr » : « Il ne pouvait
  pas savoir »).
- **Décision** (`complet/1`) : aucune classe ne perd de point pour une population tuée à bord d'une flotte, aucun martyr n'est
  compté. Le Robotron garde ses 2 points, le Missionnaire ceux de son Jihad : la FAQ n'écarte que la perte (choix du projet).
- **Remplace** pour ce profil les points de NBL-D116 et NBL-D134. **Tests** : `tests/regles/test_regles_faq_marchand.py`, `tests/regles/test_partie_complete_bareme.py`.

## NBL-D356 — Embuscade : Jihad et cargaison vivante (acceptée le 24 décembre 2026)

- **Sources** : R02 § VI.4.1 (bonus de 4 en attaque contre la cible du Jihad) ; § VII.1.2 p. 37 (MP et populations transportées
  dans la défense) ; § VII.1.5 p. 40.
- **Décision** (`complet/1`) : une embuscade se calcule comme un tir. Le bonus du Jihad vaut pour les VC, VI et VP du Missionnaire ;
  les populations et robots à bord défendent, et ce qui ne tient plus est perdu après les MP, au prorata (NBL-D115, NBL-D342).
  Points : NBL-D354. Ce cas rendait un trajet sans effet.
- **Tests** : `tests/regles/test_regles_faq_marchand.py`.

## NBL-D359 — Tirs des VI et des VP sur une flotte (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.1.1 p. 36, § VII.1.3 p. 39 ; annexe p. 51 (`VI M_m * F_f`, `VP M_m * F_f` et leurs formes `?`).
- **Décision** (`complet/1`) : les VI ou les VP d'un monde tirent comme une flotte de VC du propriétaire, de même effectif et
  avec ses coefficients ; les tirs contre une même flotte sont concentrés (NBL-D11). L'effectif et la possession du monde sont
  lus au début du poids 14, avant tout tir. Chaque groupe (VI, VP) reçoit un seul ordre exclusif. Un groupe qui a reçu un ordre
  de tir, même conditionnel ou sans effet, n'embusque pas ce tour ; l'ordre d'un joueur qui a perdu le monde avant les tirs
  n'engage pas les protections du nouveau propriétaire. Un groupe vide ne tire pas (`flotte_vide`) et n'agresse
  personne.
- **Remplace** pour ce profil la limite de NBL-D178 et de NBL-D244. **Tests** : `tests/regles/test_regles_tactique_espionnage.py`.

## NBL-D360 — Tirs conditionnels d'une flotte sur un monde (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.1.3 p. 39, § VII.3.1 p. 42 ; annexe (`F_f ? M`, `F_f ? P`, `F_f ? I`).
- **Décision** (`complet/1`) : le tir part si le propriétaire du monde agresse directement, ce tour, l'auteur ou un joueur que
  l'auteur a déclaré allié : tir direct, attaque de robots ou bombe. Il a alors les effets du tir direct correspondant, sans
  compter comme une agression : un tir conditionnel n'en déclenche pas un autre (A7). Sinon, `condition_non_remplie`.
- **Tests** : `tests/regles/test_regles_tactique_espionnage.py`.

## NBL-D361 — Tirs des VP sur leur propre population (acceptée le 24 décembre 2026)

- **Sources** : R02 § III.5.1 p. 10, § VI.4.2 p. 30, § VII.1.1 p. 36 ; annexe p. 51 (`VP M_m * N`, `VP M_m * C`).
- **Décision** (`complet/1`) : les VP visent les non-convertis ou les convertis de leur monde. Aucune protection ne s'interpose,
  la défense est celle du propriétaire et le tir passe après ceux des flottes ennemies. L'auteur marque le barème des populations
  détruites, à la lettre : +2 par population pour un Robotron, et pour un Missionnaire en Jihad sur un monde qu'il possède
  mais que sa cible a corrompu (§ VI.4.1 p. 29, « populations situés sur un monde ayant été corrompu »). Avant leur conflit de fin
  de tour, les convertis de plusieurs Foi se partagent les pertes au prorata (NBL-D334). Les convertis d'une autre Foi sont des martyrs, et tirer sur eux agresse le Missionnaire concerné. `VP M_m ? C` part si cette Foi agresse l'auteur ou
  un allié. Un monde vidé devient neutre. L'ordre est refusé sur un monde robotisé.
- **Écart voulu** : `VP M_m ? N` n'est pas proposé, car les non-convertis n'appartiennent à aucun autre joueur et le tir ne
  partirait jamais.
- **Remplace** pour ce profil la limite de NBL-D61. **Tests** : `tests/regles/test_regles_tactique_espionnage.py`.

## NBL-D362 — `Z` général (acceptée le 24 décembre 2026)

> **Amendée par NBL-D437** dans `complet/1`, le 26 décembre 2026.

- **Sources** : R02 § VII.1.5 p. 40 ; annexe p. 49 (`Z`, `Z M_m`).
- **Décision** (`complet/1`) : `Z` vaut `Z M_m` sur tous les mondes de l'auteur au poids 1. De plus, ses flottes n'embusquent nulle
  part ce tour. C'est un ordre général, sans monde.
- **Tests** : `tests/regles/test_regles_tactique_espionnage.py`.

## NBL-D365 — Traces des flottes observées (acceptée le 24 décembre 2026)

- **Source** : R02 p. 53 (origine et destination des flottes au compte rendu).
- **Décision** (`complet/1`) : le rapport cite, pour les mondes qu'il décrit, les flottes des autres joueurs qui en sont parties,
  l'ont traversé ou y sont arrivées, avec la provenance et la destination immédiates. L'origine d'une flotte sortie d'un trou noir
  reste inconnue. Une trace ne crée pas de rencontre.
- **Tests** : `tests/regles/test_regles_tactique_espionnage.py`.

## NBL-D366 — Trajet qui repasse à son départ ou à son arrivée (acceptée le 24 décembre 2026)

> **Amendée par NBL-D436** dans `complet/1`, le 26 décembre 2026.

- **Source** : R02 § VII.1.5 p. 40 : un monde est traversé si la flotte y passe « et qu'il n'est ni au départ ni à l'arrivée du
  déplacement ». § VII.1.5 : seule une flotte sans ordre exclusif embusque.
- **Décision** (`complet/1`) : aucune embuscade sur le monde de départ ni sur celui d'arrivée, même si le trajet y repasse. Les
  flottes qui se croisent sont en mouvement et ne s'embusquent pas ; plus aucun trajet croisé n'est refusé.
- **Remplace** pour ce profil `embuscade_revisite_extremite_hors_tranche` et `interaction_en_trajet_hors_tranche`.
- **Tests** : `tests/regles/test_regles_trous_noirs_cargaisons.py`.

## NBL-D367 — Trou noir sur un trajet, et cargaison vivante (acceptée le 24 décembre 2026)

- **Sources** : R02 § III.3 p. 9 ; § V.3 p. 23 ; FAQ H01 et H02 ; NBL-D14, NBL-D115, NBL-D342.
- **Décision** (`complet/1`) : un trajet s'arrête au premier trou noir, connu ou non. Les embuscades des mondes traversés avant lui
  se calculent d'abord ; la flotte qui y survit perd de 0 à 100 % de ses vaisseaux et sort sur un monde tiré au hasard. La suite
  du trajet est perdue, car la sortie n'a pas de lien avec le trou noir. Un trou noir connu peut terminer un trajet au dépôt et
  dans le formulaire. Ce qui ne tient plus à bord est perdu : les MP d'abord, puis les populations et les robots au prorata. Ces
  morts ne donnent ni points ni martyrs, faute d'auteur.
- **Remplace** pour ce profil `traversee_trou_noir_hors_tranche` et le refus de NBL-D306.
- **Tests** : `tests/regles/test_regles_trous_noirs_cargaisons.py`.

## NBL-D383 — Tirs de plusieurs flottes sur une même cible (acceptée le 24 décembre 2026)

- **Sources des décisions D383 à D395** : notre moteur comparé à l'original sur sept parties archivées (2000 à 2003) et une partie de
  2022. Le propriétaire a choisi le 24 décembre de corriger les écarts prouvés, sauf la répartition des pertes entre VI et VP : NBL-D12 et la
  FAQ R-J04 restent. La conversion du Missionnaire ne change pas non plus : sa règle a changé en 2002 et la nôtre est la nouvelle. Ces
  décisions ne valent que dans `complet/1` ; les autres profils gardent leurs règles.
- **Décision** : chaque tir est arrondi au supérieur, puis les pertes s'ajoutent, sans dépasser la cible (28 cas sur 28). Vaut pour les tirs
  sur une flotte, un monde et ses protections. En embuscade aussi, où les VI et les VP d'un monde font chacun un tir : la règle y rapproche
  les résultats de l'original, sans preuve aussi directe.
- **Amende** NBL-D11, NBL-D168 et NBL-D243. Le partage des points entre tireurs reste celui de NBL-D60.
- **Tests** des décisions D383 à D395 : `tests/regles/test_regles_moteur_original.py`.

## NBL-D416 — Embuscade d'une flotte et d'un monde de même numéro (acceptée le 25 décembre 2026)

- **Origine** : revue globale du 25 décembre 2026 ; correction demandée par le propriétaire le même jour.
- **Défaut** : dans `complet/1`, une flotte en guerre posée sur un monde du même numéro tirait en embuscade avec les VI et les VP de
  ce monde à la place de ses propres vaisseaux, et les parts des pertes s'écrasaient. Essai : 40 VC et 1 VI contre 200 VC
  détruisaient 2 VC au lieu de 41. Les points des VI allaient au propriétaire de la flotte.
- **Règle** : une auteure d'embuscade est une flotte ou les protections d'un monde (R02 § VII.1.5 p. 40), jamais un simple numéro.
  Le calcul, les parts (NBL-D60) et les points (NBL-D283) suivent ce genre. À numéro égal, la part de la flotte est publiée avant
  celle du monde.
- **Limite** : l'évènement publié `perte_*_embuscade` ne porte toujours que le numéro de l'auteure. Le compte rendu d'un tour dit
  donc encore « arme inconnue » dans ce cas (NBL-D409), et l'oracle des mesures ne sait pas départager. Typer les numéros des
  évènements reste à faire.
- **Parties en cours** : la reprise ne recalcule aucun tour (NBL-D340) ; un tour déjà joué garde son résultat.
- **Tests** : `tests/regles/test_partie_complete_bareme.py` (`test_ambush_by_fleet_and_world_of_same_number`).

## NBL-D437 — « Z » ne retient que les vaisseaux de son auteur (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : embuscades.
- **Décision** (`complet/1`) : « Z m » retient les seules flottes de son auteur sur ce monde, qui peut être tout monde connu. « Z » sans monde retient toutes les siennes. Les autres joueurs et les protections embusquent toujours.
- **Remplace** : NBL-D352, et la portée de « Z » de NBL-D362.
- **Tests** : `tests/regles/test_regles_neutre_mines_robots.py`, `tests/regles/test_regles_tactique_espionnage.py`.

## NBL-D438 — Des tirs sur une même cible se suivent (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : combats.
- **Décision** (`complet/1`) : les flottes tirent dans l'ordre de leurs numéros. Chacune détruit ce qu'elle aurait détruit seule, tant qu'il en reste, et en reçoit seule les points.
- **Remplace** : dans `complet/1`, le partage de NBL-D60.
- **Tests** : `tests/regles/test_regles_code_source.py` (`FireTests`).

## NBL-D439 — Le tir conditionnel répond sur le même monde (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : combats.
- **Décision** (`complet/1`) : une agression ne déclenche que les tirs conditionnels placés sur le monde où elle a lieu.
- **Tests** : `tests/regles/test_regles_code_source.py` (`FireTests`).

## NBL-D440 — Tirer sur son propre monde (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : combats.
- **Décision** (`complet/1`) : l'ordre est permis. Les VP ou les VI du monde sont touchés d'abord. Pour un tir sur les populations ou les industries, la technologie de défense du propriétaire ne protège rien ; pour un tir sur les seuls VI ou VP, elle compte, comme dans l'original.
- **Tests** : `tests/regles/test_regles_code_source.py` (`FireTests`).

## NBL-D458 — VI et VP perdent moitié moitié (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : combats.
- **Décision** (`complet/1`) : la moitié des pertes va aux VI, l'autre aux VP, l'unité impaire aux VP. Ce qu'un type ne peut pas perdre passe à l'autre.
- **Remplace** : NBL-D12 et la réponse R-J04 de la FAQ.
- **Tests** : `tests/regles/test_regles_code_source.py` (`FireTests`).

## NBL-D463 — Une flotte offerte n'embusque pas (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : embuscades.
- **Décision** (`complet/1`) : le tour où elle est offerte, elle n'embusque personne.
- **Remplace** : NBL-D355 sur ce point.
- **Tests** : `tests/regles/test_regles_faq_marchand.py`.
