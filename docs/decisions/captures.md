# Captures, pillages, cadeaux et alliances

Qui prend un monde ou une flotte, et ce que valent les accords. [Toutes les décisions](README.md).

## NBL-D15 — Attribution et posture d’une enveloppe vide (acceptée le 7 décembre 2026)

Plusieurs camps en guerre laissent l’enveloppe vide neutre, sans
attributaire. Par exemple, le VI du propriétaire P et le VT en guerre de
A empêchent toute attribution, même si le monde protégé reste à P.
Un seul camp joueur peut prendre une enveloppe, y compris sur un monde
inhabité, dont la propriété reste neutre. Sans camp en guerre, l’enveloppe
est neutre.

Une enveloppe capturée est en guerre chez son nouveau propriétaire,
comme lorsqu’elle était précédemment neutre. Elle ne reprend pas la paix
de l’ancien propriétaire. Une enveloppe qui devient ou reste neutre est
en guerre. Si l’enveloppe reste au même propriétaire joueur, sa posture ne
change pas.

R02 §§ VII.2 et VII.4, p. 41 et 44, distingue le joueur neutre, les
vaisseaux en guerre et la propriété du monde. La
[FAQ R-L01 à R-L04](https://nebula.ludimail.net/FAQ.html) complète ces
exemples. D15 précise les résultats de l’enveloppe et sa posture sans
modifier la capture du monde. Voir [les oracles D15](../archives/enveloppes-vides.md).

## NBL-D16 — Arrondi du pillage ordinaire (acceptée le 7 décembre 2026)

Arrondir au plus proche le tiers de la population ordinaire qui disparaît
au poids 16. Avant un pillage, 31 habitants donnent une perte de 10 et
32 une perte de 11. Dans les deux cas il en reste 21. Le calcul est exact
en entiers et sans tirage. Il laisse au moins un habitant, comme dans R02.

R02 § VI.2.1, p. 27–28, prescrit le tiers et le plancher d'un habitant.
Son exemple porte sur un effectif divisible par trois. Cette convention
ne fixe aucun prorata entre convertis et non-convertis. Voir [le profil
et les cas exécutables](../archives/phases-du-monde.md#pillage-ordinaire-raccordé-au-poids-16).

## NBL-D18 — Seuil et posture du piratage (acceptée le 7 décembre 2026)

Le rapport de force de 3 contre 1 est inclusif. À défense comptée de
10 vaisseaux, 29 VC en guerre ne suffisent pas, 30 suffisent. Au moins un
VC en guerre reste nécessaire quand la défense comptée est nulle.
Toute flotte piratée passe en guerre chez le Pirate, même si elle était
en paix. Le changement n'ouvre pas une seconde phase de capture du monde.

R02 § VI.2.2, p. 28, fixe les forces prises en compte, mais ne tranche
pas explicitement ces deux points. § VIII.1, p. 47, distingue la capture
et le piratage. Voir [la recette D18](../archives/piratage-automatique.md).

## NBL-D19 — Excédent de cargaison lors d’un changement de propriétaire (acceptée le 7 décembre 2026)

Lors d’un cadeau ou d’un piratage réussi, la flotte garde au plus la
capacité permise par le CAR du nouveau propriétaire. L’excédent de
matières premières disparaît aussitôt et n’est pas déposé sur le
monde. Le changement de propriétaire est bien effectué. Par exemple,
un VT qui transporte 2 MP à CAR 2 n’en garde qu’une s’il passe à un
propriétaire de CAR 1. Une cargaison d’une seule MP n’est pas réduite.

R02 § IV.3.5, p. 18, et § V.3, p. 23, fixent la capacité du VT selon
le CAR de son propriétaire. R02 § VI.2.2, p. 28, et § VII.3.6, p. 44,
prévoient le transfert avec le contenu mais n’explicitent pas le sort
du surplus. D19 fixe cette interaction dans le [profil et sa recette](../archives/cargaison-changement-proprietaire.md).

## NBL-D20 — Priorité des pillages simultanés (acceptée le 7 décembre 2026)

Si plusieurs ordres sont admissibles au poids 16 pour un même monde,
un seul a effet. Le tirage donne à chacun la même chance de l'emporter.
Les ordres non prioritaires ne touchent ni la population, ni le compteur
du monde, ni les points. Un ordre non admissible ne participe jamais
au tirage. Avec zéro ou un candidat, aucun tirage n’est effectué.

R02 § V.2, p. 23, § VI.2.1, p. 28, et § VIII.1, p. 46–47, justifient
les préconditions et la phase, mais ne fixent pas de priorité.
[Le profil et sa recette](../archives/pillages-concurrents.md) distinguent cette
nouvelle convention du comportement historique attesté.

## NBL-D21 — Un cadeau de monde par tour (acceptée le 7 décembre 2026)

Un monde ordinaire ne peut être donné qu'une fois par tour. Les droits
de donner sont lus au début du poids 17, après capture, nommage, pillage
et piratage. Si A possède le monde et le donne à B, le don de B à C
ne prend pas effet ce tour, quel que soit l'ordre des lignes ou leurs
identifiants. B doit refaire sa demande au tour suivant et passer les
conditions ordinaires. Aucun ordre n'est reporté automatiquement.
Plusieurs offres du même monde par le même auteur restent rejetées
au dépôt.

R02 § VII.3.6, p. 43–44, et § VIII.1, p. 47, définissent le don et sa
phase, sans déterminer une chaîne de plusieurs dons du même monde.
[T10f](../archives/cadeaux-mondes.md) applique D21 sans déduire davantage de droits
de la cession.

## NBL-D105 — Règles complètes de capture là où la base refuse (acceptée le 13 décembre 2026)

Périmètre : tout profil de la capture ordinaire (`capture_fallback_supported`, qui vaut
`capture_supported` : 70 des 94 profils nommés). L'effet ne touche que les 45 profils qui ne portent pas
déjà toutes ces règles : `capture-ordinaire/1`, `fuite-directe/1`, `blocage-industriel/1`,
`pilote-ordinaire/3` à `/7` (dont v6 et v7), `mines-conventions/1`, `mines-population-locale/1`, les
profils `tirs-*`, `sondage-cargaison/2`, `flottes-videes/1`, `embuscade-orbite/1`, `annulation-embuscade/1`,
`nommage-mondes/1`, les trous noirs, les profils du Marchand avant `marchand-livraisons-reprises/1`,
`capture-enveloppes/1`, `sondage-protections/1`, les profils du pillage, des noms, des cadeaux et du
piratage, `neutralisation-mines/1`, Missionnaire M3 et M4, et les six profils Robotron R2 à R7. Ce sont
les prédécesseurs de `enveloppes-protections-neutres/1`, profil qui porte les trois règles, et les branches
Missionnaire et Robotron bâties sur `mines-conventions/1`. Les 25 autres (`enveloppes-protections-neutres/1`
et ses successeurs, M5 à M7, déjà complets selon NBL-D58) ne changent pas.

À l'étape de capture, un monde que la base refuse suit, et lui seul, les règles déjà retenues dans les
profils qui les portent, au lieu du refus :

1. **Enveloppes (NBL-D15, `capture-enveloppes/1`)** : un seul camp en guerre prend les enveloppes vides,
   même d'un tiers sur un monde protégé ou sur un monde inhabité, qui reste neutre ; plusieurs camps les
   laissent neutres ; une enveloppe prise passe en guerre chez son nouveau propriétaire. Cela remplace
   `enveloppe_tierce_sur_monde_protege_hors_tranche`, `enveloppe_plusieurs_camps_hors_tranche`,
   `enveloppe_monde_sans_population_hors_tranche` et `posture_enveloppe_capturee_hors_tranche` ;
2. **Protections du neutre (`enveloppes-protections-neutres/1`)** : les VI et VP d'un monde neutre comptent
   comme un camp en guerre pour les enveloppes, au lieu de `enveloppe_protection_neutre_hors_tranche` ;
3. **Mine disputée (`neutralisation-mines/1`, comme NBL-D52 pour M3)** : une mine possédée que plusieurs
   camps en guerre disputent devient neutre, garde son stock et sa capacité acquise, perd son compteur, sans
   croissance ni extraction au tour, au lieu de `neutralisation_miniere_hors_tranche`. Là où D09 manque
   (`capture-ordinaire/1`, `pilote-ordinaire/3`, `blocage-industriel/1`, etc.), la prise d'une mine reste
   refusée (`capture_ordinaire_de_mine_hors_tranche`, lot P5) avant ce cas.

Un monde que la base classe garde exactement son issue : le classement de la capture ne dépend pas de
ces règles, qui ne faisaient que refuser. La projection des rencontres reste celle du profil : D15 n'y est
pas étendue (`empty_fleet_capture_supported` inchangé), comme pour une enveloppe que la base attribuait
déjà sans refus.

Exemples, dans `pilote-ordinaire/6` (v6). N, monde d'E de 10 habitants et 2 VI, porte FV, enveloppe vide
d'A en paix : seul camp en guerre par ses VI, E prend FV, qui passe en guerre ; N reste à E avec ses 2 VI
(au lieu de `enveloppe_tierce_sur_monde_protege_hors_tranche`). Si N est sans protection et que FA (4 VC
d'A) et FE (2 VC d'E) y sont en guerre, N est neutralisé avec ses 10 habitants et FV, ici enveloppe vide d'un tiers P,
devient neutre et en guerre (au lieu de `enveloppe_plusieurs_camps_hors_tranche`). Si FA y est seule en
guerre et que FV est à E, en paix, A prend N et FV, en guerre (au lieu de
`posture_enveloppe_capturee_hors_tranche`). Si N est neutre et vide, A prend FV et N reste neutre (au lieu de
`enveloppe_monde_sans_population_hors_tranche`). Dans `pilote-ordinaire/7` (v7), si N est neutre, vide et
garde 1 VI, le VI et FA font deux camps : FV devient neutre (au lieu de
`enveloppe_protection_neutre_hors_tranche`). Si N est une mine d'E de capacité 2 au compteur 6, avec
10 habitants et 7 MP, que FA et FE disputent, N devient neutre avec 10 habitants, 7 MP et sa capacité 2,
sans compteur ni extraction (au lieu de `neutralisation_miniere_hors_tranche`). Chaque fois, l'issue est
celle de `enveloppes-protections-neutres/1`, et les trois tours suivants sans ordre se résolvent.

R02 § VII.4 p. 44 : « Pour capturer un monde, il faut être le seul joueur à avoir des vaisseaux (VC ou VT)
en guerre sur ce monde. Si cette condition est remplie, le monde est capturé ainsi que toutes les flottes
vides qui s'y trouvent » ; « On appelle vaisseau en guerre tout vaisseau (VC ou VT) se trouvant sur une flotte
en guerre ou tout vaisseau de protection du monde (VI ou VP) » ; « Un monde non protégé sur lequel débarquent
deux ennemis avec des vaisseaux en guerre reste ou devient neutre » ; « Un monde sans population est
toujours neutre et ne peut être capturé […] même si vous êtes le seul à posséder des vaisseaux en guerre sur
ce monde ». § VII.2 p. 41 : le joueur neutre « est en guerre avec tout le monde ». § III.1.6 p. 8 : « Un
monde neutre ne produit pas de MP. Un monde qui change de propriétaire ne produit pas de MP » ; § III.1.5
p. 7 : pas de croissance au tour d'un changement de propriétaire. Ces règles ne laissent aucune de ces
situations sans issue ; NBL-D15, `enveloppes-protections-neutres/1` et `neutralisation-mines/1` les ont
tranchées et le moteur les applique déjà.

Lectures écartées :

- **Étendre les prédicats des profils porteurs** (`empty_fleet_capture_supported`,
  `neutral_protected_envelopes_supported`, `neutral_mines_supported`) : D15 change aussi la projection des
  rencontres (une enveloppe vide n'y compte plus comme présence) ; les rapports déjà publiés des tours
  résolus différeraient de ceux d'une partie rejouée ;
- **Nouvelles versions de profil** : les parties en cours resteraient sur ces refus sans rien protéger ;
- **Refus au dépôt** : ces refus naissent sans ordre (ouverture tirée, tirs, départs ou piratage d'autres
  joueurs) ; aucun diagnostic ne peut les prévenir ;
- **D15 seule, sans les protections du neutre ni la mine** : laisse des refus sans ordre (v7 : 72 sur
  1 000 galaxies, tous de ces deux codes) ;
- **Mine disputée gardée par son propriétaire** : contraire au § VII.4 (« reste ou devient neutre »).

Un tour déjà résolu donne exactement le même résultat ; seuls des tours refusés, sans résultat officiel, se
résolvent. Le fuzz différentiel contre `origin/main`, en processus séparés, le vérifie sur 52 000 galaxies
(aucun tour résolu ni autre refus changé ; tous les refus de ces codes changent d'issue), et le rejeu entre
versions par le codec des points de reprise aussi (voir
[la parité dépôt-résolution](../archives/parite-depot-resolution.md#p3--nbl-d105-réalisé)). Aucun format publié ne
change. Politique de version de NBL-D55 (correction sur place des refus du moteur), validée par le
propriétaire du projet le 13 décembre 2026 : aucun profil n'est créé ni renommé.

Garde du dépôt du Robotron (NBL-D70, NBL-D88, NBL-D95, NBL-D102) : la base ne lève plus à la capture pour
une enveloppe ni pour une mine disputée. La garde ne signale plus ces issues : son contrôle de capture ne
retient que le changement de camp d'un monde industriel (et les refus de la base qui restent, comme une
flotte neutre armée) ; elle ne refuse plus l'attaque de robots ni le largage de la bombe au seul titre
d'une enveloppe en orbite, ni l'émigration de robots vers un monde neutre au titre d'une flotte étrangère
publiée ou d'une enveloppe propre. Elle lit le même prédicat que la base. L'invariant de NBL-D70 reste
vérifié par les générateurs de la garde (mesures dans la parité dépôt-résolution).

Limites : dans les profils sans D15 propre, une enveloppe prise ainsi compte comme présence de son
propriétaire dans la projection des rencontres, comme toute enveloppe que la base attribuait déjà ; le
moteur ne distingue pas la règle appliquée par refus dans le rapport (événements `capture_flotte_vide`,
`neutralisation_flotte_vide` et `neutralisation_monde_dispute`, déjà publiés de la même façon). Les
enveloppes qui restent en orbite font plus souvent atteindre `combat_flotte_vide_hors_tranche` (tir sur une
flotte vide, lot P8). Recommandation retenue selon la consigne du propriétaire du projet du 12 décembre 2026.
Voir [la parité dépôt-résolution](../archives/parite-depot-resolution.md#p3--nbl-d105-réalisé).

## NBL-D107 — Enveloppe sur un monde protégé, hors capture (acceptée le 13 décembre 2026)

Lot P5 de la parité. Périmètre : les profils où les enveloppes vides sont neutralisées sans étape de capture
(`construction_supported` sans `capture_supported` : `construction-vc/1` à `combat-chaines/1`, dont
`trajet-ordinaire/1`, `fin-pilote-sans-tresors/1`, `missionnaire-possession/1`, `missionnaire-convertis/1`,
`robotron-destructions/1` et les profils de l’Explorateur). Prédicat `empty_fleet_fallback_supported`.

Une enveloppe vide sur un monde protégé suit D15, au lieu du refus `capture_de_flotte_vide_sur_monde_protege` :
dans ces profils, toutes les flottes sont en paix ; les VI et VP du monde sont donc le seul camp en guerre. Sur
le monde protégé d’un joueur, l’enveloppe lui revient (elle reste à lui si elle l’était déjà) ; sur un monde
neutre protégé, elle devient neutre et en guerre (§ VII.2, protections du neutre comptées comme un camp,
NBL-D105). Une enveloppe prise par un joueur reste **en paix** : ces profils n’ont pas de posture de guerre
(l’instantané la refuse, le rapport ne la publie pas, aucun ordre de posture n’y est raccordé), et la
posture de guerre de D15 ne sert qu’à l’étape de capture, absente ici. Hors monde protégé, rien ne change :
l’enveloppe devient neutre.

Au dépôt, une condition non bloquante `enveloppe_prise_sur_monde_protege` signale un lot qui vide, par des
transferts de VC ou de VT ou un sondage, une flotte du joueur sur un monde protégé publié d’un autre joueur ou
du neutre. Le lot n’est pas refusé : la résolution le tranche désormais, et des protections détruites ou des
VC reçus dans la phase peuvent encore changer l’issue. Le refus au dépôt envisagé par le plan (classe (b))
serait excessif : mesuré sur 3 000 galaxies de `trajet-ordinaire/1`, `fin-pilote-sans-tresors/1` et
`transferts-flottes/1`, les 23 lots ainsi signalés et refusés avant P5 pour ce code se résolvent tous.

Exemples, dans `trajet-ordinaire/1`, `fin-pilote-sans-tresors/1` et `construction-vc/1`. N, monde d’E protégé
par 2 VI, porte FV, enveloppe d’A : E prend FV, en paix (événement `capture_flotte_vide`). Sur N, monde d’A
avec 1 VP, FV reste à A. Sur N neutre avec 1 VI, FV devient neutre et en guerre (`neutralisation_flotte_vide`).
Dans `trajet-ordinaire/1` et `fin-pilote-sans-tresors/1` seulement (`construction-vc/1` n’a pas de transfert de
VC), FA (2 VC d’A) et FB (1 VC d’A) sur N, monde d’E protégé : « FA T 2 VC FB » est accepté avec la condition ; FB
a 3 VC et E prend FA. Chaque fois, les trois tours suivants sans ordre se résolvent.

R02 § VII.4 p. 44 : « On appelle vaisseau en guerre tout vaisseau (VC ou VT) se trouvant sur une flotte en
guerre ou tout vaisseau de protection du monde (VI ou VP) » ; « le monde est capturé ainsi que toutes les
flottes vides qui s’y trouvent » ; « Les flottes, elles, sont capturées à chaque tour. Ainsi toute flotte vide
se retrouvant sur un monde où il n’y a pas un seul vaisseau en guerre deviendra neutre ; même si elle vous
appartenait le tour précédent ». § VII.2 p. 41 : le joueur neutre est en guerre avec tout le monde. NBL-D15.

Lectures écartées :

- **Refus au dépôt seul (b)** : ne couvre ni l’enveloppe neutre sur un monde qui devient protégé, ni les
  ordres d’autres joueurs, et serait excessif dès que la résolution tranche ;
- **Posture de guerre de D15** : l’instantané de ces profils refuse toute flotte de joueur en guerre ; il
  faudrait un nouveau format, sans effet de jeu puisque l’enveloppe ne capture rien ;
- **Enveloppe toujours neutre** : contraire au § VII.4, où les VI et VP sont des vaisseaux en guerre.

Un tour déjà résolu donne exactement le même résultat : la base refusait toute enveloppe sur un monde protégé.
Aucun format publié ne change ; la projection des rencontres reste celle du profil (D15 n’y est pas étendue,
comme dans NBL-D105). Politique de version de NBL-D55. Recommandation retenue
selon la consigne du propriétaire du projet du 12 décembre 2026.

## NBL-D170 — Lot « Alliances » : profil `alliances/1` sur `rapport-chargements-mp/1` (acceptée le 14 décembre 2026)

Nouveau profil optatif `alliances/1` et prédicat chaîné `alliances_supported`, placé en tête de la chaîne
(`mp_load_report_supported` l’inclut). Base : `rapport-chargements-mp/1`, dernier profil lançable de la capture
ordinaire. Il porte déjà l’embuscade, le blocage IV.7, la capture, les tirs conditionnels, le piratage et les noms
gelés, qui sont tous des effets ou des préalables de l’alliance. v7 n’a ni le piratage ni les noms gelés. Ordres
structurés `declarer_allie` et `declarer_ennemi` (codes « A : j » et « E : j », R02 § VII.3.1 p. 42 et annexe p. 48).
Les deux ordres appartiennent à `DIRECTIONAL_DECLARATIONS` : formulaire du brouillon, contrôle des noms au dépôt et
refus des contradictions (famille `a`). La matrice des `*_supported` et de `action_supported` des 100 profils
existants est identique à `main` (script de matrice du lot, hors dépôt, rejoué par la revue indépendante). Voir [les alliances](../archives/alliances.md).

## NBL-D171 — Lot « Alliances » : déclaration directionnelle, immédiate, durable et privée (acceptée le 14 décembre 2026)

« A : j » met (auteur, j) au registre et « E : j » l’en retire. Les deux agissent dès le poids 1 (§ VIII.1 p. 46,
« immédiatement actives ») et durent jusqu’à la déclaration contraire. Aucune réciprocité ni transitivité :
§ VII.3.1 ne décrit que les effets sur « vos vaisseaux ». La cible doit être connue de nom (§ VII.3 p. 41-42),
comme pour PI/NPI : la primitive `declarations-r02/1` est utilisée avec la rubrique gelée. Seul l’auteur reçoit
l’issue. Le registre reste privé : instantané, résultat, empreinte du lot gelé (omis quand `None`), codec de reprise
(omis quand `None`, sinon décodage strict) et `creation/first_turn.py`. Le point de reprise recalcule le registre à partir de
l’ouverture et des issues appliquées : une issue par ordre, au poids 1, au nom de l’auteur. Comme NBL-D162, il fait
confiance à la rubrique gelée pour les refus `destinataire_non_autorise`.
Lecture écartée : publier le registre dans le compte rendu (§ VIII p. 45 : le compte rendu donne « le nom de vos voisins, alliés, ennemis »). Le format
du rapport n’a pas de rubrique pour cela, et elle relève de la refonte de l’interface (voir NBL-D178).

## NBL-D172 — Lot « Alliances » : blocage IV.7 (acceptée le 14 décembre 2026)

Les VC d’un joueur qui a déclaré le propriétaire allié ne comptent pas dans le blocage d’un monde industriel
(§ IV.7 p. 22 : « un joueur vous ayant déclaré allié […] ne gêne donc pas la production » ; § VII.3.1 p. 42). Le
paramètre `alliances` de la primitive `industry_blockade` est raccordé à `BlockadeWindow`, au relevé du poids 1, aux
reprises et au recalcul du budget caché du point de reprise. Le registre lu est celui d’après les déclarations du
poids 1.

## NBL-D173 — Lot « Alliances » : embuscade (acceptée le 14 décembre 2026)

Les flottes d’un joueur qui a déclaré la victime alliée ne lui font pas d’embuscade (§ VII.3.1 p. 42, « Il pourra donc
se déplacer librement chez vous »). Elles ne comptent pas non plus parmi les forces tierces d’un monde « Z m ». Les
autres refus du trajet (`interaction_en_trajet_hors_tranche`, flottes tierces en mouvement) restent inchangés.

## NBL-D174 — Lot « Alliances » : tirs conditionnels (acceptée le 14 décembre 2026)

Le tir conditionnel d’un joueur part aussi quand le propriétaire de sa cible agresse un joueur que le tireur a déclaré
allié (§ VII.1.3 p. 39 et § VII.3.1 p. 42). `triggered_counterfires` reçoit les alliés du tireur. Les tirs directs
entre alliés ne sont pas refusés : aucune règle ne les interdit, et la paix (§ VII.3.4 p. 43) sert à éviter les
interférences.

## NBL-D175 — Lot « Alliances » : capture d’un monde (acceptée le 14 décembre 2026)

Quand le seul camp en guerre sur un monde non protégé a déclaré le propriétaire allié, le monde reste à ce
propriétaire (§ VII.3.1 p. 42, « Vous ne lui capturerez pas un monde lui appartenant, même si les conditions de
capture sont respectées »). Le motif est `aucun_adversaire_en_guerre`, déjà existant. Pour « seul joueur à avoir des
vaisseaux en guerre » (§ VII.4 p. 44), les alliés comptent comme tout autre camp : deux camps en guerre, même alliés
entre eux, neutralisent le monde. Le texte ne prévoit pas d’exception, et § VII.3.4 p. 43 donne la paix comme moyen de
laisser un autre joueur capturer. Les enveloppes vides suivent la règle du profil (D15) : la déclaration ne protège
que les mondes.

Cas du propriétaire avec ses propres vaisseaux en guerre (relevé en revue) : N appartient à B, sans protections ; B y
a 1 VC en guerre et A, qui a déclaré B allié, 5 VC en guerre. Deux camps en guerre : N devient neutre, que l’alliance
soit à sens unique ou réciproque ; si B met sa flotte en paix, il garde N. C’est la conséquence de la règle de base
(propriétaire et autre camp en guerre : monde neutre), retenue faute d’exception écrite. Lecture concurrente : § VII.4
dit qu’un monde non protégé « reste à son propriétaire tant qu’aucun ennemi ne débarque », ce qui pourrait exclure
l’allié déclarant. Point à revoir avec le profil de partie complète ; le profil `alliances/1` n’a jamais été ouvert en
partie réelle.

## NBL-D176 — Lot « Alliances » : piratage (acceptée le 14 décembre 2026)

Le Pirate ne prend pas les flottes d’un joueur qu’il a déclaré allié. En guerre, ces flottes comptent contre lui dans
le décompte du triple (§ VI.2.2 p. 28). `plan_piracy` reçoit le registre.

## NBL-D218 — Lot Q (Q2) : monde non protégé dont seuls le propriétaire et ses alliés déclarés sont en guerre (acceptée le 19 décembre 2026)

- **Périmètre** : capture ordinaire de `alliances/1` (`ordinary_capture.classify_ordinary_capture`, paramètre
  `alliances`), seul profil qui transmet le registre. Révise le second paragraphe de NBL-D175.
- **Règle** : un monde peuplé et non protégé dont tous les camps en guerre sont son propriétaire ou des joueurs qui
  ont déclaré le propriétaire allié reste à son propriétaire (motif `aucun_adversaire_en_guerre`), que le
  propriétaire y soit lui-même en guerre ou non, et quel que soit le nombre de ces alliés. Dès qu’un camp en guerre
  n’a pas déclaré le propriétaire allié, la règle de NBL-D175 s’applique sans changement : les alliés comptent comme
  tout autre camp (deux camps en guerre neutralisent le monde). Seule compte la déclaration du camp envers le
  propriétaire (« A : B »), non l’inverse. Enveloppes : règle du profil (D15), inchangée.
- **Classe** : arbitrage de règle ; correction d’un comportement d’un profil jamais ouvert en partie réelle.
- **Exemple chiffré** : N, monde de B sans protections ; B y a 1 VC en guerre, A 5 VC en guerre, A a déclaré B allié :
  N reste à B (NBL-D175 : neutre). Sans la déclaration, ou si c’est B qui a déclaré A allié : N neutre. A et C, tous
  deux alliés déclarés de B, seuls en guerre sur N : N reste à B (avant : neutre). A allié de B et C ennemi, en guerre
  avec B : N neutre (inchangé).
- **Sources R02** : § VII.4 p. 44 : « Un monde non protégé reste à son propriétaire tant qu’aucun ennemi ne débarque
  avec des vaisseaux en guerre » ; « Un monde non protégé sur lequel débarquent deux ennemis avec des vaisseaux en
  guerre reste ou devient neutre » ; § VII.3.1 p. 42 : « Par défaut, tous les autres joueurs sont considérés comme
  ennemis » ; l’allié « ne lui capturera pas un monde lui appartenant, même si les conditions de capture sont
  respectées ». Un camp qui a déclaré le propriétaire allié n’est donc pas un « ennemi » qui débarque.
- **Lecture écartée** : celle de NBL-D175 (propriétaire en guerre et allié déclarant : deux camps, monde neutre). Elle
  fait perdre son monde au propriétaire qui y met une flotte en guerre, alors qu’il le garde en paix, et contredit
  l’exception explicite de § VII.4.
- **Politique de version (NBL-D55, précédent NBL-D114 / NBL-D154)** : correction sur place ; `alliances/1` n’a jamais
  été ouvert en partie réelle (aucun lanceur d’`examples/` ne le propose). Tours qui changent : seuls ceux où un monde
  remplit la condition ci-dessus avec au moins un allié en guerre (mesures ci-dessous). Format publié identique (motif
  existant) ; dépôt inchangé (NBL-D177 : une alliance n’ajoute aucun refus, NBL-D70 non touché). Un dossier de rejeu
  produit sur `main` pour un tel tour est refusé (`resultat_de_rejeu_different`), comme pour NBL-D154.
- **Point de reprise** (`checkpoint`, appelé par `_valid_result_alliances`) : sur le cadre
  qui précède « capture », chaque monde de la condition garde son propriétaire au cadre « capture » et ne porte ni
  `capture_ordinaire` ni `neutralisation_monde_dispute`. Contrefaçon refusée : la neutralisation de NBL-D175 (cadre et
  évènement). Les autres captures restent non recalculées (niveau existant).
- **Mesures** : `parite_fuzz.py 300 --traces --profils=alliances/1` contre `main` : 292 galaxies identiques, 8
  changent (graines 9, 69, 140, 204, 221, 228, 253, 290), aucun refus changé, 1 162 tours résolus des deux côtés.
  Outil hors dépôt `/tmp/q/tools/q2.py` (règle rejouée contre l’ancienne sur chaque tour) : 20 tours où la règle joue
  (10 avec ordres, 10 sans ordre), tous des mondes de E qu’un allié déclaré et E tenaient en guerre ensemble, tous
  neutralisés sur `main`. Les tours suivants de ces 8 galaxies changent par voie de conséquence.
- **Lien** : `tests/regles/test_capture_monde_allie.py` (`AlliedCaptureTests`), `tests/regles/test_alliances.py`.

## NBL-D319 — Pillages de S1, défaut 3 : un monde bombé est « vierge de pillage » (acceptée le 20 décembre 2026)

- **Sources** : R02 § VII.1.4 p. 39 (« Un monde bombé est considéré comme vierge de pillage » ; exemple `M_51 …
  Pi=2` devenu `M#51 (8,541,26) P=0{-351}(0)`), notations p. 49 (`M#28`, `Pi=2/4`) ; NBL-D98, NBL-D100, NBL-D102,
  NBL-D278, NBL-D310.
- **Défaut** (trouvé par `--pillages`, 91 parties arrêtées sur 300, graines 701 à 703) : après la bombe d'un monde
  déjà pillé, l'ouverture du tour suivant était refusée, `bombes_publiees_differentes_de_l_instantane`.
- **Cause racine** : deux chaînes jamais réunies avant `complet/1`. (1) `_resolve_bombs` gardait au monde bombé sa
  classe `PlunderedWorld` (rang et délai `Pi`) : la règle « vierge de pillage » était restée hors de la chaîne du
  Robotron, qui n'a pas de pillage (`docs/robotron.md`, limites de R7). (2) `player_report` publie d'abord l'historique
  de pillage (`PlunderedWorldIntel`), ensuite seulement la marque `M#` (`BombedWorldIntel`) : le monde bombé était
  publié sans sa marque, et `bombs_report_matches` (NBL-D100, NBL-D102) refusait à bon droit l'instantané suivant. Le
  contrôle n'est pas en cause et n'est pas modifié.
- **Décision** (`complet/1` seulement) :
  - la bombe retire l'historique de pillage du monde (`_unplundered`, paramètre facultatif `virgin` de
    `_resolve_bombs`) : le monde redevient `World`, `MiningWorld` ou `NamedWorld` ; s'il est repeuplé, son prochain
    pillage est le premier (80 points au Pirate) et la marque `Pi` ne reparaît qu'alors ;
  - un monde bombé puis pillé de nouveau publie les deux marques : classe nouvelle `PlunderedBombedWorldIntel`
    (`M#` et `Pi`), connue du point de reprise ; comme pour tout monde bombé de `complet/1`, le nom est omis
    (NBL-D278, PC32) ;
  - reprise (`_valid_complete_bombs`) : un monde bombé qui garde un historique de pillage au cadre « 14 » est refusé.
    Ce contrôle ne regarde que ce cadre : l'historique rétabli à partir d'un cadre suivant était accepté ; les cadres
    suivants, cadre final compris, sont tenus depuis NBL-D324.
- **Limites** : le format texte `M#… Pi=…` relève des formats publiés (PC32, lot S3). Hors de `complet/1`, bombe et
  pillage ne se rencontrent dans aucun profil : rien ne change.
- **Tests** : `test_fraudes_et_cas_rares.PlunderReviewTests` (`test_monde_pille_puis_bombe`,
  `test_monde_bombe_puis_pille`, `test_reprise_refuse_un_monde_bombe_reste_pille`).

## NBL-D320 — Pillages de S1, défaut 2 : convertis au prorata, robots épargnés (PC23 avancé) (acceptée le 20 décembre 2026 ; confirmée par le propriétaire le 23 décembre 2026)

- **Sources** : R02 § V.2 pp. 22–23 (« Il est possible à tout joueur de piller un ou plusieurs de ses mondes » ;
  « Tout joueur d'une autre classe pillant un de ses mondes sera pénalisé de 40 points »), § VI.2.1 pp. 27–28 (« Les
  robots ne comptent pas comme des populations dans ce cas et ne disparaissent donc pas suite à un pillage » ; « Sur
  un monde possédant des convertis, la disparition des populations se fait au prorata du rapport entre les convertis
  et les non-convertis. Il est donc possible qu'un monde pillé devienne entièrement converti […]. A la fin du tour,
  ce monde, bien qu'entièrement converti, n'appartiendra pas au missionnaire propriétaire des convertis » ; NOTE sur
  « PI »), § VI.4.2 p. 30 ; D16, D17, NBL-D16, NBL-D20, NBL-D48, NBL-D53, NBL-D134, NBL-D230, NBL-D309, NBL-D315 ;
  PC6, PC23 (I17).
- **Qui pille** : tout joueur pille ses propres mondes (§ V.2) ; seuls les points diffèrent (barème du Pirate, −40
  aux autres classes). Refuser le pillage aux autres classes serait contraire à R02 : le dépôt ne refuse rien de plus.
- **Défaut** : dans `complet/1`, le pillage retirait un tiers de la population sans toucher au registre des
  convertis ni distinguer les robots. Un Missionnaire qui pillait son monde à convertis était accepté, puis le lot
  levait seul `convertis_au_dela_de_la_population` (35 lots « SEUL ») ; sous ce seuil, le registre restait faux sans
  levée (seuls des non-convertis disparaissaient) ; un monde robotisé pillé perdait un tiers de ses robots.
- **Décision** : la règle attestée est appliquée dans `complet/1` (paramètres facultatifs `converts` et `robotized`
  de `_apply_world_plunder` ; sans eux, les autres profils gardent leur pillage à l'identique) :
  - *robots* : un monde robotisé est pillé (rang, délai de 4 tours, mines bloquées, points) sans aucune perte ;
    l'évènement `pillage_monde` porte un montant nul ;
  - *convertis* : la part convertie de la perte vaut `perte × C / P` arrondie au plus proche, la demi-unité aux
    non-convertis : même fonction (`split_cargo_loss`) et même arrondi que NBL-D53, NBL-D134 et NBL-D179, sans
    tirage. Aucun évènement nouveau : le registre se déduit du montant publié ;
  - *monde rendu entièrement converti* : avec cet arrondi, le seul cas est un monde de 2 habitants dont 1 converti
    (le non-converti disparaît). Il reste à son propriétaire à la fin du tour ; `check_converts` (paramètre
    facultatif `plunder_exception`) admet un monde entièrement converti hors de sa Foi si, et seulement si, il a été
    pillé au tour même (délai `Pi` de 4). L'étape de capture du tour suivant le donne à sa Foi (NBL-D48) ;
  - *points* : inchangés (80, 50, 40, 30, 20 au Pirate ; −40 aux autres), dus aussi sur un monde à convertis ou
    robotisé. Le pillage n'est pas une destruction (PC6) : ni pénalité par population, ni martyr ;
  - *« PI » du Missionnaire* : la règle existante suffit (`WorldAtWeight16.may_plunder` : monde possédé à
    l'ouverture, pilleur déclaré par le nouveau propriétaire) ; le monde du Pirate pris par conversion au tour même
    est pillé s'il est déclaré pilleur.
- **Reprise** : `_valid_result_converts` applique le même partage aux `pillage_monde`, sur la population du cadre
  qui précède « 16 » (bornes d'un monde incertain comprises) ; `_valid_complete_replays` et le rejeu de
  `_apply_world_plunder` attendent une perte nulle sur un monde du registre final des robots (aucune règle ne
  robotise ni ne libère un monde après le poids 14) ; un monde final entièrement converti hors de sa Foi n'est admis
  que s'il porte un `pillage_monde` du tour. Contrefaçons refusées : convertis épargnés ou trop retirés, tiers des
  robots retiré.
- **Choix du projet, confirmés par le propriétaire le 23 décembre 2026** : l'arrondi au plus proche sans tirage (R02
  ne le fixe pas ; l'exemple de R02 n'a pas de convertis) et la prise par la Foi au tour suivant (R02 ne dit que « A la
  fin du tour »).
- **Limites** : convertis sur un monde robotisé : toujours `convertis_sur_monde_robotise_hors_tranche` (PC10, PC11,
  lot S2). Format texte d'un monde pillé à convertis ou robotisé : PC32.
- **Tests** : `PlunderReviewTests` (`test_regle_pure_du_prorata`, `test_missionnaire_pille_son_monde_a_convertis`,
  `test_pirate_pille_un_monde_a_convertis`, `test_monde_rendu_entierement_converti_par_le_pillage`,
  `test_pilleur_declare_par_le_missionnaire_qui_prend_le_monde`,
  `test_reprise_refuse_des_convertis_epargnes_par_le_pillage`, `test_robotron_pille_son_monde_robotise`,
  `test_autres_profils_inchanges`).

## NBL-D321 — Pillages de S1, défaut 1 : avance minière d'un monde pillé (acceptée le 20 décembre 2026)

- **Sources** : R02 § V.2 pp. 22–23 (« tant que le monde n'a pas récupéré du pillage, les mines ne pourront plus
  produire. Donc le monde aura une capacité minière de 0 pendant 4 tours »), § VI.6.2 pp. 33–35 (MEVA CM, exemple
  M_55) ; D17 (« le pillage bloque l'extraction, pas le palier d'ancienneté »), NBL-D37, NBL-D42, NBL-D44, NBL-D307.
- **Défaut** : un Explorateur qui pillait son monde dont une avance minière attend était accepté, puis le lot levait
  seul `avance_miniere_meva_hors_tranche` (304 lots de fuzz « SEUL » et 306 lots d'amorce sur 300 parties). La mise
  au point de la chaîne de l'Explorateur n'admettait que les classes `World` et `MiningWorld` : cette chaîne n'a pas
  de pillage, et un monde pillé (`PlunderedWorld`) y était inconnu.
- **Décision** (`complet/1` seulement) : la règle est déjà fixée par D17. Un monde pillé garde son avance : le
  compteur avance et franchit ses paliers pendant la récupération, seule l'extraction est bloquée (délai supérieur
  à 1, tour du pillage compris). Une mine qui s'ouvre sur un monde pillé garde son rang et son délai `Pi`
  (`PlunderedMiningWorld`). Hors de `complet/1`, la levée reste en place.
- **Limites** : un monde nommé : NBL-D323. Avance d'un monde d'autrui, non publiée : inchangé (PC32).
- **Tests** : `PlunderReviewTests.test_explorateur_pille_son_monde_dont_l_avance_attend`, `test_mine_pillee`.

## NBL-D324 — Troisième revue de S1, B1 : un monde bombé ne garde aucun historique de pillage après le cadre « 14 » (acceptée le 20 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D340.**

- **Sources** : R02 § VII.1.4 p. 39 (« Un monde bombé est considéré comme vierge de pillage ») ; NBL-D310, NBL-D319.
- **Défaut** (revue de contrôle, bloquant) : `_valid_complete_bombs` ne regardait que le cadre « 14 ». Un monde bombé
  dont l'historique (`PlunderedWorld`, rang et délai `Pi`) était rétabli à partir du cadre « capture », « 16 »,
  « 17 » ou au seul cadre final était repris : le monde repartait pillé au tour suivant. Reproduction : `vb.py 11 b3`
  du réviseur (12 contrefaçons acceptées sur 16).
- **Décision** (`checkpoint._complete_anchor_fault`, `complet/1` seulement) : un monde qui porte un `monde_bombe`
  n'a aucun historique de pillage dans les cadres à partir de « 14 », cadre final compris. Seule exception : un
  `pillage_monde` du tour sur ce monde, qui donne alors le rang 1 et le délai 4 à partir du cadre « 16 ». Cette
  exception est écrite par symétrie avec la règle générale de NBL-D325 ; elle ne se produit pas dans la résolution
  (le monde bombé n'a plus de propriétaire : le pillage du même tour est refusé, `pillage_monde_non_possede`).
- **Tests** : `test_fraudes_et_cas_rares.AnchorReviewTests` (`test_monde_bombe_sans_historique_apres_le_cadre_14`,
  25 contrefaçons ; `test_monde_bombe_et_pille_au_meme_tour`).

## NBL-D355 — Flotte offerte et VP du Missionnaire (acceptée le 24 décembre 2026)

> **Amendée par NBL-D463** dans `complet/1`, le 26 décembre 2026.

- **Flotte offerte** (`complet/1`) : elle embusque au tour du cadeau, avant de changer de mains et de passer en paix. R02 p. 45 :
  « une flotte offerte en cadeau peut au tour où elle est offerte faire une embuscade ».
- **VP du Missionnaire** (`complet/1`) : les VP de ses mondes convertissent comme ses VC. R02 § VI.4.2 p. 30 : « chaque VC en
  guerre (sauf les VI) » ; n'exclure que les VI n'a de sens que si les VP comptent (texte ambigu, choix du projet).
- **Tests** : `tests/regles/test_faq_et_marchand.py`.

## NBL-D377 — Cadeau d'un monde entièrement converti (acceptée le 24 décembre 2026)

- **Sources** : R02 § VII.3.6 pp. 43–44 (tout monde s'offre, avec ce qu'il porte) ; § VII.4 p. 44 (« Un monde où la population est
  entièrement convertie est automatiquement capturé par le missionnaire ») ; § VIII.1 p. 47 (capture au poids 15, cadeaux au
  poids 17) ; NBL-D48, NBL-D320.
- **Décision** (`complet/1`) : le cadeau s'applique. Le destinataire possède le monde jusqu'à la capture du tour suivant, qui le rend
  à sa Foi, comme un monde rendu entièrement converti par un pillage. Il le garde s'il en déconvertit une partie avant.
- **Contrôle** : le résultat d'un tour n'admet un monde entièrement converti hors de sa Foi que s'il vient d'être pillé ou offert ;
  l'instantané, qui ne dit pas lequel a été offert, admet tout monde possédé. Un monde neutre reste refusé.
- **Aperçu** : le Missionnaire est prévenu que le monde lui reviendra (`monde_converti_offert_repris_par_sa_foi`).
- **Tests** : `ConvertedGiftTests` de `tests/regles/test_cadeau_converti_et_place.py`.

## NBL-D391 — Une flotte offerte arrive toujours (acceptée le 24 décembre 2026)

> **Remplacée par NBL-D452** dans `complet/1`, le 26 décembre 2026.

- **Source** : 812 cadeaux sur 812.
- **Décision** : une flotte offerte à un joueur que son auteur peut nommer n'est ni prise à la capture ni piratée ce tour, même vide. Elle
  compte toujours dans les forces présentes face au Pirate. Un cadeau refusé ne protège pas la flotte.

## NBL-D395 — Une mine pillée compte pour l'Empereur (acceptée le 24 décembre 2026)

- **Source** : 409 tours sur 410.
- **Décision** : la capacité minière d'un monde pillé compte toujours dans les points. Le pillage bloque l'extraction comme avant.
- **Amende** NBL-D17.

## NBL-D398 — Une flotte prise dans le tour peut être offerte aussitôt (acceptée le 24 décembre 2026)

- **Source** : 33 cadeaux acceptés par l'original après une capture ou un piratage du même tour.
- **Décision** : l'exclusivité des ordres d'une flotte se juge par auteur. L'ordre de l'ancien propriétaire et le cadeau du nouveau ne se gênent pas. Le cadeau est jugé sur le propriétaire du début du poids 17 (NBL-D19) : sans prise, il est sans effet, et une flotte reçue en cadeau ne se redonne pas le même tour.
- **Dépôt** : une flotte d'autrui vue peut être offerte ; le formulaire le propose sur les mondes où l'auteur a une flotte et dit que le cadeau dépend de la prise.

## NBL-D452 — Une flotte offerte peut d'abord être prise (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : cadeaux.
- **Décision** (`complet/1`) : la capture et le piratage passent avant le cadeau.
- **Remplace** : NBL-D391.
- **Tests** : `tests/regles/test_regles_moteur_original.py`.

## NBL-D453 — Pilleur déclaré de toute classe (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : pillages.
- **Décision** (`complet/1`) : l'ancien propriétaire d'un monde peut le piller s'il est déclaré pilleur, même s'il n'est pas Pirate.
- **Tests** : `tests/regles/test_regles_code_source.py` (`ScoreTests`).

## NBL-D459 — Piller coûte la moitié du barème du Pirate (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : une autre classe perd 40, 25, 20, 15, puis 10 points selon le rang du pillage de ce monde, au lieu de 40 à chaque fois.
- **Tests** : `tests/regles/test_regles_code_source.py` (`ScoreTests`).

## NBL-D509 — CRUEL : piratage à vingt contre un (acceptée le 28 décembre 2026)

- **Origine** : un expert du jeu signale cette règle des parties CRUEL. Le programme d'origine l'a, comme option à part (`PiratageMultiClasse`). Le propriétaire l'a acceptée d'office en CRUEL.
- **Règle** : au poids 17, tout joueur dont les VC en guerre valent au moins vingt fois les forces adverses sur un monde prend toutes les flottes en orbite, même neutres, vides ou en paix, sauf celles de ses alliés. Les forces adverses sont les VC et les VT en guerre de tous les autres, plus les VI et les VP d'un monde qui n'est pas à lui.
- **Ne change pas** : le monde garde son propriétaire. Dans une partie standard, seul le Pirate pirate, à trois contre un (NBL-D18).
- **Tests** : `tests/regles/test_piracy_turn.py`.
