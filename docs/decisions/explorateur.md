# Explorateur

Découvertes, potentiel d’exploration et mises en valeur. [Toutes les décisions](README.md).

## NBL-D30 — Même compteur pour les premières observations simultanées (acceptée le 8 décembre 2026)

Sur un même monde lors d’un même tour, toutes les premières
observations valides utilisent le compteur tel qu’il était
avant cette série d’observations. Leurs points sont calculés
ensemble, sans tirage. Le compteur augmente ensuite d’une
unité par première observation. Si deux Explorateurs observent
un monde dont le compteur vaut zéro, chacun gagne 40 points
et les observations ajoutent deux unités au compteur.

R02 § VI.6 et VI.6.1 pp. 32–33 fixe le score et l’incrément
d’une observation. § VIII.1 p. 47 place les observations à
la mise au point après les MEVA. Ces passages ne donnent
aucune priorité entre observateurs du même tour. Voir
[le calcul et la recette](../archives/explorateur-decouvertes.md#t09u--compter-les-observations-simultanées).

## NBL-D31 — Quota partagé des mises en valeur (acceptée le 8 décembre 2026)

Les MEVA effectivement accomplies et les premières observations des
tours précédents alimentent le même compteur brut E. Au poids 12,
il reste au maximum `max(0, 8 − E)` places de MEVA. Seules les MEVA
effectives incrémentent ensuite E à ce poids, pas l’excédent sacrifié.
Les premières observations du tour n’interviennent qu’à la mise au
point suivant D30. Elles continuent d’incrémenter E, même si les
points d’observation sont nuls et même si E atteint ou dépasse 8.

R02 § VI.6.2, pp. 33–34, décrit l’incrément d’une observation
sans mise en valeur et donne un exemple avec deux MEVA minières
pour E = 3/8, où cinq places restent disponibles. § VIII.1 p. 47
place les MEVA au poids 12 et les observations à la mise au point.
À E = 7 (cinq MEVA effectives et deux premières observations),
deux Explorateurs offrant chacun un VC se disputent une place.
Ils marquent chacun 10 points et un seul effet s’applique.
Voir [le calcul et la recette](../archives/meva-partage.md#d31--quota-partagé-avant-les-observations).

## NBL-D32 — PE partagé à parts égales (acceptée le 12 décembre 2026)

Lorsque plusieurs Explorateurs marquent le potentiel d’exploration (PE)
d’un même monde de départ au même tour, chacun reçoit
`min(300, ⌊PE disponible / n⌋)` points, sans tirage. Le reste indivisible
demeure au monde pour le tour suivant. Avec un PE antérieur de 300 et
trois Explorateurs, 400 sont disponibles : chacun marque 133 points et
le monde garde 1 PE.

R02 § VI.6, p. 33, Remarque : « ils marquent chacun le même nombre de
points ». D32 écarte pour ce barème le partage D05 que A8 prévoyait
pour les fractions. D05 reste applicable aux autres scores partagés.
Voir [le calcul](../archives/scores-partages.md#d32-et-d34--parts-égales-et-départ-transféré).

## NBL-D33 — Tour zéro sans points de découverte (acceptée le 12 décembre 2026)

Le rapport du tour zéro amorce la mémoire de l’Explorateur. Les mondes
qu’il mentionne sont mémorisés comme localisés, et le départ et les
mondes où se trouvent ses vaisseaux comme observés. Cette amorce ne
rapporte aucun point et n’incrémente aucun compteur E. Le PE d’un
monde de départ vaut 0 au tour zéro et reçoit son premier crédit de
100 au tour 1. Un départ adverse jamais visité vaut donc 300 au tour 3.

R02 § VI.6 et VI.6.1, pp. 32–33, définit la localisation et
l’observation sans traiter le tour zéro, et dit que le PE « commence
à 0 et augmente de 100 tous les tours ».

## NBL-D34 — Le PE d’un départ transféré continue (acceptée le 12 décembre 2026)

Un monde de départ garde son PE quel que soit son propriétaire courant.
Seul son titulaire initial, celui de la création de la partie, ne peut
pas en marquer les points. Si le départ de A, avec un PE de 200, est
capturé par B, et si B et C ont un VC ou un VT en orbite au tour
suivant, ils se partagent 300 points, soit 150 chacun.

R02 § VI.6, p. 32, parle des points « par monde de départ observé
(excepté le sien bien sûr) », sans lien avec le propriétaire courant.
Voir [le calcul](../archives/scores-partages.md#d32-et-d34--parts-égales-et-départ-transféré).

## NBL-D35 — MEVA au-delà des places restantes (acceptée le 12 décembre 2026)

> **Remplacée par NBL-D451** dans `complet/1`, le 26 décembre 2026.

Lorsque les sacrifices de MEVA d’un monde dépassent les places restantes
(D31), qu’ils viennent d’un seul ou de plusieurs Explorateurs, tous
les VC engagés sont perdus. Les points (20 par place) et les effets
sont limités aux places, et les effets sont tirés parmi les VC engagés.
À E = 6, un Explorateur seul qui engage 3 VC CM les perd tous,
marque 40 points et produit 2 effets CM. À E ≥ 8, tous les VC
engagés sont perdus sans point ni effet.

R02 § VI.6.2, pp. 34–35, ne traite que le dépassement par plusieurs
Explorateurs. D35 prolonge ce cas particulier.
Voir [le calcul](../archives/meva-partage.md#d35--dépassement-seul-ou-sans-place).

## NBL-D36 — Toute mention du rapport vaut localisation (acceptée le 12 décembre 2026)

> **Amendée dans `complet/1` par NBL-D393.**

Un monde est localisé la première fois qu’il apparaît sur le rapport
de l’Explorateur, qu’il y soit décrit sur sa propre ligne ou seulement
signalé par son numéro comme voisin ou comme sortie privée. Un
Explorateur qui arrive sur un monde inconnu W ayant trois voisins
jamais mentionnés marque 4 × 20 = 80 points de localisation.

R02 § VI.6.1, p. 33 : un joueur localise un monde « quand il le voit
pour la première fois sur son compte rendu ». Un trou noir, connu
par son numéro, y est dit « localisable ». Les mentions sont celles
de [`report_mentions`](../archives/explorateur-decouvertes.md#t09z-a--partager-les-mentions-du-rapport).

## NBL-D37 — MEVA minière qui franchit un multiple de 7 (acceptée le 12 décembre 2026)

Quand une MEVA de capacité minière fait passer le compteur de
possession par un multiple de 7, la capacité minière augmente dès la
mise au point de ce tour. La prochaine augmentation a lieu au multiple
suivant. Un monde possédé depuis 5 tours, de capacité 2, reçoit 1 VC
en CM : son compteur passe de 5 à 8, la capacité passe à 3 à cette
mise au point et la prochaine augmentation aura lieu à 14.

R02 § VI.6.2, p. 34 : chaque VC « avancera de trois tours la prochaine
augmentation de la capacité minière ». Aucun exemple ne franchit un
multiple de 7. Mise en œuvre : [T09z-e](../archives/explorateur-decouvertes.md#t09z-e--effet-capacité-minière).

## NBL-D38 — Compteur minier d’un monde offert après MEVA (acceptée le 12 décembre 2026)

> **Amendée dans `complet/1` par NBL-D390.**

Lors du cadeau d’un monde, le nouveau propriétaire reçoit le compteur
de possession diminué des multiples de 7 qui ont déjà servi à augmenter
la capacité minière. Maxtor possède un monde depuis 3 tours et l’a mis
en valeur avec 2 VC en CM : son compteur vaut 9. S’il le donne, le
nouveau propriétaire part de 9 − 7 = 2. Le nombre de MEVA (E) ne change pas.

R02 § VI.6.2, p. 34 : « seule la différence de compteur n’ayant pas
encore servi à augmenter la capacité minière sera indiquée ». Mise en
œuvre prévue dans un lot ultérieur.

## NBL-D39 — Indicateur E au-delà de 8 (acceptée le 12 décembre 2026)

L’indicateur public des mises en valeur affiche la valeur brute du
compteur E, même au-delà de 8. Un monde à 5 MEVA et 5 premières
observations affiche E = 10/8. Les places restantes valent toujours
`max(0, 8 − E)` (D31).

R02 § VI.6.2, p. 33, montre l’indicateur sous la forme `E = 3/8` sans
traiter le dépassement que D31 permet par les observations.

## NBL-D40 — MEVA d’une flotte dans l’ordre de saisie (acceptée le 12 décembre 2026)

> **Remplacée par NBL-D451** dans `complet/1`, le 26 décembre 2026.

Quand une flotte n’a plus, au poids 12, assez de VC pour toutes ses
MEVA, elles s’exécutent dans l’ordre où le joueur les a saisies. Un
ordre qui demande plus que les VC restants est refusé sans perte, et
les ordres suivants sont encore examinés. FA a 3 VC, en transfère 2 au
poids 11 et demande `E 1 VC P` puis `E 2 VC P` : la première MEVA
passe (20 points), la seconde est refusée.

R02 § VI.6.2 et § VIII.1 ne traitent pas ce cas. L’ordre de saisie est
celui du lot gelé.

## NBL-D41 — MEVA minière sur un monde neutre (acceptée le 12 décembre 2026)

> **Amendée dans `complet/1` par NBL-D390.**

Une MEVA de capacité minière effectuée sur un monde neutre ne donne
aucune avance de compteur : l’avance est perdue. La MEVA compte
toujours dans E et rapporte ses points. E1 sacrifie 1 VC en CM sur le
monde neutre W de capacité 2 : il marque 20 points et E augmente de 1.
Si Maxtor prend W plus tard, son compteur démarre comme pour toute
prise (NBL-D09).

R02 § VI.6.2, p. 34, avance « la prochaine augmentation de la capacité
minière », qui suppose un propriétaire (§ III.1.6, p. 7 : un monde
neutre ne produit pas). Le texte ne traite pas le monde neutre.
Voir [T09z-e](../archives/explorateur-decouvertes.md#t09z-e--effet-capacité-minière).

## NBL-D42 — Prise d’un monde après une MEVA minière (acceptée le 12 décembre 2026)

> **Amendée dans `complet/1` par NBL-D390.**

Lors d’une prise, le compteur du nouveau propriétaire repart de 1
(NBL-D09) et l’avance acquise par les MEVA de capacité minière est
perdue. Miranda possède W depuis 3 tours et l’a mis en valeur avec
2 VC en CM : son compteur vaut 9. Si Maxtor prend W, son compteur vaut 1.

R02 § VI.6.2, p. 34, ne traite que le cadeau (NBL-D38). D42 applique à
la prise la règle de D09.
Voir [T09z-e](../archives/explorateur-decouvertes.md#t09z-e--effet-capacité-minière).

## NBL-D43 — Plusieurs multiples de 7 franchis au même tour (acceptée le 12 décembre 2026)

Quand le compteur de possession, avancé par des MEVA CM, franchit
plusieurs multiples de 7 au même tour, la capacité minière gagne un
point par multiple franchi, jusqu’à 10. Un monde possédé depuis 5
tours, de capacité 2, reçoit 4 VC CM : son compteur passe de 5 à 17
après la MEVA, puis 18 à la mise au point. Les multiples 7 et 14 sont
franchis et la capacité passe à 4 ; la prochaine augmentation aura
lieu à 21.

R02 § III.1.6, p. 7, donne +1 tous les 7 tours de possession et
§ VI.6.2, p. 34, fait avancer ce compteur de trois tours par VC.
Prolonge D37.

## NBL-D44 — MEVA CM sur un monde pris au même tour (acceptée le 12 décembre 2026)

> **Amendée dans `complet/1` par NBL-D390.**

Quand un monde est pris par émigration au poids 5 et reçoit un effet CM
au poids 12 du même tour, l’avance profite au preneur. Son compteur vaut
1 (D09) plus 3 par effet, sans extraction ce tour. Sur un monde de
capacité nulle, le compteur est l’avance seule, comme dans l’exemple
M_55 de R02. Les paliers franchis
s’appliquent dès cette mise au point (D37, D43). W, neutre et de
capacité 2, est pris par B ; A y sacrifie 2 VC CM : le compteur de B
vaut 1 + 6 = 7 et la capacité passe à 3. L’avance d’un ancien
propriétaire n’est jamais transmise au preneur (D42).

R02 § VIII.1, p. 47, place la prise par émigration (poids 5) avant la
MEVA (poids 12) : le monde a déjà un propriétaire quand il est mis en
valeur. Recommandation retenue selon la consigne du propriétaire du
projet du 12 décembre 2026.

## NBL-D272 — Lot S1, PC5 : Explorateur en guerre ; observation d’une flotte piratée (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : postures, captures et combat pour l’Explorateur comme pour toute classe ;
  −1 par population détruite (§ VI.6 p. 33). L’observation et le PE sont crédités au propriétaire de la flotte à la
  mise au point, donc après piratage et cadeaux (§ VI.6.1 p. 33 : « un de ses vaisseaux est présent … à la fin d’un
  tour » ; § VIII.1 p. 47).
- **Contrôle R02** : la liste des points de l’Explorateur porte bien « Il perd un point par population (convertie ou
  non convertie) détruite ». Aucune contradiction.
- **État** : postures et captures déjà admises dans `complet/1` (S1-a) ; points au bloc 6 (S1-b) ; flotte piratée au
  lot S3 (I12).

## NBL-D286 — Lot S1-b : Explorateur en guerre (acceptée le 19 décembre 2026)

- **Vérification** (PC5, NBL-D272) : dans `complet/1`, aucun contrôle ne réserve les postures, les tirs ni les
  captures à une classe : l'Explorateur se met en guerre, prend un monde neutre (capture ordinaire) et tire. Ses
  points de destruction relèvent du barème (−1 par population, NBL-D282), publiés avec ses motifs d'Explorateur.
  L'observation et le PE sont crédités sur l'état final (`settle_explorers` lit `result.final`), donc après le piratage
  et les cadeaux de la mise au point ; rien à coder. La flotte piratée d'un Explorateur reste au lot S3 (I12).
- **Lien** : `ExplorerAtWarTests.test_explorer_war_capture_and_points`.

## NBL-D390 — Capacité minière mise en valeur : gain acquis (acceptée le 24 décembre 2026)

- **Sources** : R02 § VI.6.2 p. 34 ; 20 cas sur 20.
- **Décision** : le gain d'une MEVA de capacité minière est acquis dès le poids 12, même si le monde est neutre, pris, offert ou perdu au même
  tour : un point par multiple de 7 que l'avance du tour fait franchir au compteur lu à l'ouverture (0 pour un monde neutre). Le compteur
  repart ensuite de 0. Le nouveau propriétaire garde l'avance si elle n'a fait franchir aucun multiple, sinon elle est perdue. Tant qu'un
  monde est neutre, les VC déjà comptés le restent. Sur un monde gardé par son propriétaire, rien ne change.
- **Incertain** : l'original s'écarte parfois de cette règle de l'avance gardée dans les parties de 2003.
- **Amende** NBL-D38, NBL-D41, NBL-D42 et NBL-D44.

## NBL-D393 — L'Explorateur marque les mondes décrits (acceptée le 24 décembre 2026)

- **Source** : 271 tours sur 271, dont 95 de 2003.
- **Décision** : 20 points par monde que le rapport décrit, ou par trou noir identifié. Un voisin cité seulement par son numéro ne compte
  pas ; il comptera quand il sera décrit. Dans une partie en cours, les mondes déjà comptés ne le sont pas une seconde fois.
- **Amende** NBL-D36.

## NBL-D451 — Une MEVA ne consomme que les places restantes (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : mise en valeur.
- **Décision** (`complet/1`) : les VC au-delà des huit places restent dans la flotte.
- **Remplace** : NBL-D35 et NBL-D40 dans `complet/1`.
- **Tests** : `tests/regles/test_regles_code_source.py` (`CargoTests`).

## NBL-D454 — Les VI et VP d'un départ l'observent (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : points.
- **Décision** (`complet/1`) : l'Explorateur qui possède le monde de départ d'un autre, avec au moins un VI ou un VP, prend sa part du potentiel d'exploration sans flotte.
- **Tests** : `tests/regles/test_regles_code_source.py` (`ScoreTests`).

## NBL-D460 — MEVA de capacité minière sur un monde sans mine (acceptée le 26 décembre 2026)

- **Origine** : NBL-D436. Unité lue : mise en valeur.
- **Décision** (`complet/1`) : le tour de la MEVA compte déjà comme un tour de possession.
- **Tests** : `tests/regles/test_partie_complete_revue.py`.
