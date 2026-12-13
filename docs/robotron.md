# Robotron

Source : [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
(NBL-D01). Les numéros de page sont ceux imprimés. Le conflit de robots est
déjà une primitive isolée ([T07](conversion-robots.md)), avec l’interprétation
[A4](reference-jeu-2002.md#7-écarts-et-décisions-dinterprétation) pour plus de
deux forces. Le plan suit la méthode du [Missionnaire](missionnaire.md) : chaque
lot crée un nouveau profil chaîné `Profile(slice=...)`, avec un prédicat
`*_supported` dans `src/nebula/coloniser.py`, sans changer les autres profils.

## Sources

| Passage | Contenu attesté |
| --- | --- |
| § VI.5 p. 31 | Classe, propriété spéciale (robotisation, attaque de robots), trésor (la machine noire). Points : 2 par population détruite, 2 par industrie détruite, 2 par vaisseau détruit, 200 par bombe larguée, 20 par tour par monde robotisé possédé. |
| § VI.5.1 pp. 31–32 | 1 robot tue 4 populations et 4 populations tuent 1 robot. Attaque de robots `F_f T x R` : la flotte transforme x/2 VC en x robots lancés sur le monde. S’il reste des robots, le Robotron capture le monde. Contre un monde robotisé d’un autre joueur, le plus grand nombre l’emporte et garde la différence (exemple 60 contre 40 : 20 robots). Une flotte qui attaque et subit des tirs perd d’abord les VC destinés aux robots. `M_m C x R` : 1 UP par robot. `M_m T x R I` (x/12 industries), `M_m T x R F_f` (x/2 VC), `M_m T x R VI` et `M_m T x R VP` (x/2 VI ou VP). Seul le Robotron transforme des robots en VC. |
| § III.1.5 pp. 7–8 | Trois types de population ; seul un Robotron construit des robots, sur un monde sans population humaine ; robots et humains ne coexistent pas. Notation `[P=25R(167)]`. Les robots peuvent dépasser la limite de population (p. 7 et légende p. 11 `P=50R(26)`, `{-7R}`). |
| § IV.2 pp. 14–15 | `M_m E x R M_n` : l’émigration de robots est traitée comme une attaque de robots ; capture seulement si toute la population est tuée et qu’au moins un robot survit. |
| § IV.4 pp. 18–19 | Statistique « Robots » ; les robots ne comptent pas dans le total des populations. |
| § IV.5 p. 20 | Robotron : 5 UP par industrie, 6 VI par industrie. |
| § IV.3.2–3 pp. 16–17 | ATT et DEF : maximum 10, coût 10 (« les autres personnages »). |
| § V.3 pp. 23–24 | Cargaison mixte (`[2,7N,3C,2R]`), `F_f C (x) R`, `F_f D (x) R` ; déchargement sur son monde, avec la permission du propriétaire ou sur un monde sans population ni robot (capture) ; robots et populations s’entre-tuent, conflit avec les robots du monde. |
| § VI.2.1 p. 28 | Le pillage épargne les robots : « Les robots ne comptent pas comme des populations dans ce cas et ne disparaissent donc pas suite à un pillage. » (lot R3) |
| § VII.1.3 p. 39 | Une attaque de robots est une agression qui déclenche le tir conditionnel. |
| § VII.1.4 p. 39 | Bombe : 25 VC d’une flotte (`F_f C BOMBE`, non exclusif), largage `F_f L BOMBE` (exclusif, même par une flotte vide). Monde rasé, neutre, limite de population 0, trésors conservés. 100 points de pénalité pour tout autre que le Robotron, sauf Missionnaire en Jihad. |
| § VII.4 pp. 44–45 | Capture d’un monde avec ses protections par une attaque réussie, « même si d’autres joueurs ont des vaisseaux en guerre » ; un monde robotisé n’est pas capturé automatiquement par le Robotron qui l’a robotisé ; il ne se prend qu’en détruisant ses robots par des tirs sur les populations ou par une attaque de robots. |
| § VIII.1 pp. 46–47 | Robots construits et transformés au poids 3 ; émigrés et déchargés au poids 5 (« Les robots appartiennent au propriétaire du monde d’où il vient » ; les robots construits au poids 3 « sont également comptés comme étant émigrés ») ; transformation en industries au poids 6 ; chargement au poids 13 ; attaques de robots au poids 14, avec la « Résolution des conflits issus des attaques de robots et des tirs sur les populations » après les déplacements ; bombe construite au poids 15. |
| Annexe pp. 48–53 | Codes historiques ci-dessus ; `[...]=5*R` (attaque de robots), `* B` (largage). |

## État actuel du code

- `research.standard_terms` et `industry.industrial_plan` connaissent déjà le
  Robotron (ATT, DEF 10 ; industries 5 UP et 6 VI). `treasure_scores` connaît
  ses trésors recherchés (machines, trésors noirs). `start_setup` accepte la
  classe à l’inscription.
- `conversion.clash_robots` (T07) calcule un conflit de robots, sans
  population, capture ni raccordement.
- Le catalogue porte `attaque_robots` (`F_f T x R`) et `larguer_bombe`
  (`F_f L BOMBE`), exclusifs, non raccordés (`ordre_hors_tranche` au dépôt et à
  la résolution) ; `duel.Fire.ROBOTS` est déjà une agression pour le tir
  conditionnel.
- Aucune population de robots n’existe dans l’état (`World` n’a que
  `population`), aucune cargaison de populations (`Fleet` ne porte que des MP),
  ni ordre de construction ou de transformation de robots, ni tir sur les
  populations ou les industries.
- Avant R1, aucun profil n’admettait la classe (`classe_hors_tranche`).

## Lots

| Lot | Profil | Périmètre | Sources | Points de règle à trancher |
| --- | --- | --- | --- | --- |
| **R1** (livré) | `robotron-destructions/1`, base `trajet-ordinaire/1` | Admission, maxima ATT/DEF 10, 2 points par VC ou VT que le Robotron détruit par un tir isolé | § VI.5 p. 31 ; § IV.3.2–3 | Quelles destructions comptent ([NBL-D67](decisions.md#nbl-d67--ce-que-le-robotron-gagne-par-vaisseau-détruit-acceptée-le-13-décembre-2026)) |
| R2 | `robotron-combat/1`, base `mines-conventions/1` | Flottes en guerre, capture ordinaire, tirs concentrés et tirs sur protections du Robotron : VI et VP comptent comme vaisseaux | § VI.5 ; § VII.1.1 p. 36 (« vaisseaux de protection ») ; D11 | Part du Robotron dans une perte commune (reprendre `split_grouped_loss` de D60 ?) ; embuscades d’une flotte du Robotron si la base les admet ; coût industriel publié (voir ci-dessous) |
| R3 | `robotron-robots/1` | Robots dans l’état du monde, amorcés par l’instantané (comme M2 pour les convertis) : invariants (jamais avec des humains), dépassement de la limite sans surpopulation, publication `P=25R`, exclusion des populations (score de l’Empereur, statistiques), 20 points par monde robotisé possédé ; robots épargnés par le pillage dans tout profil chaîné qui admet le pillage | § III.1.5 ; § IV.4 ; § IV.6 ; § VI.2.1 p. 28 ; § VI.5 ; § VII.4 | Croissance des robots (non attestée) ; robots comme main-d’œuvre des industries et des mines (non attesté) ; « monde robotisé possédé » quand le propriétaire n’est pas Robotron ; visibilité des robots chez les tiers |
| R4 | `robotron-construction/1` | `M_m C x R` (poids 3, 1 UP), transformations `T x R I/F_f/VI/VP` (poids 3 et 6), robots construits comptés comme émigrés au poids 5 | § VI.5.1 p. 32 ; § VIII.1 | Quantité impaire pour x/2 et non multiple de 12 (refus au dépôt ou arrondi) ; budget en UP et en robots au dépôt ; construction sur un monde peuplé d’humains |
| R5 | `robotron-attaque/1` | `F_f T x R` au poids 14 : 1 VC → 2 robots, échange 1 robot / 4 populations, conflit avec les robots du monde (T07, A4), VC destinés aux robots perdus en premier sous le feu, capture avec protections, agression pour le tir conditionnel, 2 points par population tuée | § VI.5.1 ; § VII.1.3 ; § VII.4 ; § VIII.1 | Arrondi de l’échange (10 robots contre 45 populations) ; convertis tués (martyrs du Missionnaire) ; plusieurs attaquants ; ordre entre attaque et conversion ; attaque d’un monde neutre vide (§ VII.4 p. 44 : « Un monde sans population est toujours neutre et ne peut être capturé sans ajout de populations ou de robots » : les robots lancés suffisent-ils, sans population à tuer ?) |
| R6 | `robotron-emigration/1` | `M_m E x R M_n` au poids 5, traité comme une attaque ; robots au propriétaire du monde de départ | § IV.2 ; § VII.4 ; § VIII.1 | Émigration de robots par un non-Robotron (monde capturé) ; points des populations tuées par des robots d’un non-Robotron |
| R7 | `robotron-bombe/1` | `F_f C BOMBE` (poids 15), `F_f L BOMBE` (poids 14, exclusif), monde rasé, +200 au Robotron, −100 aux autres (exception du Jihad, NBL-D66) | § VII.1.4 p. 39 ; § VI.5 | Populations, industries, VI et VP détruits par la bombe : comptent-ils aussi 2 points ? marque « monde bombé » et pillage |
| R8 | à définir | Chargement et déchargement de robots (`C x R`, `D x R`) | § V.3 ; § VIII.1 (poids 5 et 13) | Dépend d’une cargaison de populations pour toutes les classes (limite déjà notée en M4) |
| R9 | à définir | Tirs sur les populations et les industries, destruction de robots par le feu, 2 points par population et industrie | § VI.5 ; § VII.1 ; § VII.4 | Dépend du tir sur les populations, absent pour toutes les classes |

Chaque lot reprend le précédent quand c’est possible ; R2 change de base, comme
M3 pour le Missionnaire. La matrice des `*_supported` et d’`action_supported` des
profils existants doit rester identique à chaque lot.

- **Combats hors tranche, avant tout usage réel** : la base de R1 accepte au
  dépôt des tirs qu’elle refuse à la résolution (voir la recette de R1). Avant
  qu’une partie réelle n’admette le Robotron, il faut soit refuser au dépôt les
  combats hors tranche (pire cas de destruction d’une flotte, plusieurs tireurs
  sur une orbite, fuite d’une cible), soit n’exposer la classe qu’à partir de R2
  (base `mines-conventions/1`, qui admet tirs concentrés et flottes vidées).
  R1 reste un profil de recette.
- **Coût industriel** (§ IV.5 p. 20 : 5 UP par industrie, 6 VI par industrie) :
  la base de R1 ne construit ni ne transforme d’industrie. Le Robotron entre dans
  `INDUSTRY_COST_ROLES` au lot R2, le premier dont la base (`mines-conventions/1`)
  raccorde `C x I` et `T x VI I` ; son coût est alors publié à l’aperçu et
  contrôlé au dépôt comme celui du Missionnaire (5 UP, 5 VI), dont la classe
  est entrée dans `INDUSTRY_COST_ROLES` sur la même base. La matrice des autres
  profils n’en dépend pas.
- **Trésor recherché** (§ VI.5 p. 31 : la machine noire) : déjà porté par
  `treasure_scores` dans les profils de trésors, qui n’admettent pas la classe.
  Comme la croix sacrée du Missionnaire, il reste hors des lots R1 à R9 ; il
  n’entrera qu’avec un lot qui chaîne un profil de trésors au Robotron, à
  définir après R3 (les robots changent la possession des mondes porteurs).

## R1 — Profil `robotron-destructions/1`

Ce profil optatif admet la classe `robotron` sur la base du profil
`trajet-ordinaire/1` : émigration et capture d’un monde neutre, constructions de
VC, VT, VI et VP, sondages, transferts, tir de flotte et trajets ordinaires,
toutes les flottes en paix. Les autres classes admises sont l’Empereur et
l’Antiquaire, comme dans la base. Le profil n’ajoute aucun ordre ; sa matrice
des `*_supported` et d’`action_supported` est celle de la base plus
`robotron_destructions_supported`, et celle des 88 autres profils est identique
avant et après le lot.

- **Maxima** (§ IV.3.2–3 pp. 16–17) : ATT et DEF au plus 10 ; au-delà, l’instantané
  est refusé (`technologie_de_combat_invalide`).
- **Points** ([NBL-D67](decisions.md#nbl-d67--ce-que-le-robotron-gagne-par-vaisseau-détruit-acceptée-le-13-décembre-2026)) :
  2 points par VC ou VT que le Robotron détruit lui-même au poids 14, par un tir
  direct ou un tir conditionnel déclenché. La base n’a ni tir concentré ni tir
  sur protections : chaque destruction vient d’un tir isolé. Les MP perdues avec
  une cargaison, les vaisseaux que le Robotron perd et ceux que d’autres joueurs
  détruisent ne lui rapportent rien. Un autre Robotron visé n’est pas une
  exception.
- **Chaîne** : `robotron_destructions_supported` est le premier maillon, comme
  `missionary_possession_supported` ; un lot suivant y ajoute son prédicat. Seules
  les destructions des tirs isolés (`combat.shots`) sont comptées : ni les tirs
  sur protections ni les parts d’un tir concentré, absents de la base, tant que
  R2 ne les a pas tranchés. Le motif n’est publié que si le prédicat est vrai.
- **Motif et rapport** : `vaisseaux_detruits` (« Vaisseaux détruits »), publié
  à chaque tour dans le seul rapport privé du Robotron, même à zéro, comme les
  mondes possédés du Missionnaire (D45). Une trace interne
  `destruction_du_robotron` (flotte tireuse, cible, nombre) n’est publiée à
  personne. Les pertes restent publiées comme dans la base.
- **Hors tranche, sans résultat partiel** : les robots (aucun dans l’état, donc
  aucun monde robotisé ni motif `mondes_robotises`), l’attaque de robots et la
  bombe (`ordre_hors_tranche` au dépôt et à la résolution), les populations et
  industries détruites (aucun ordre de la base n’en détruit), les autres classes
  (Pirate, Marchand, Explorateur, Missionnaire) et la combinaison avec les autres
  profils.
- **Parité** : aucun code nouveau, ni au dépôt ni à la résolution. Les limites de
  combat de la base (`combat_multilateral_hors_tranche`,
  `combat_flotte_detruite_hors_tranche`, `fuite_combat_hors_tranche`,
  `combat_flotte_vide_hors_tranche`) valent pour le Robotron comme pour un
  Empereur, sans contrôle de plus au dépôt que dans la base ; elles ne
  dépendent pas de la classe.
- **Limites** : ces refus de combat n’arrivent qu’à la résolution, pour toutes
  les classes (proportion mesurée ci-dessous). Hors périmètre, défaut antérieur
  commun à la base : `GameTurns.open` accepte un instantané invalide (par
  exemple ATT 11 pour un Robotron, ou une classe non admise par le profil) ; le
  refus (`technologie_de_combat_invalide`, `classe_hors_tranche`) n’arrive
  qu’à la résolution.
- **Brouillon et aperçu** : inchangés ; le brouillon propose au Robotron les tirs
  de la base.
- **Pilote** : `provision_pilot` amorce le profil avec des Robotrons ; le profil
  de base le refuse (`classe_hors_tranche`).

La [recette](../tests/test_robotron_destructions.py) couvre la matrice des
profils, le refus de la classe ailleurs et des autres classes ici, l’attaque de
robots et la bombe refusées au dépôt et à la résolution, les maxima ATT/DEF, le
tir direct, le tir conditionnel déclenché ou non, les VT détruits et la cargaison
perdue, les pertes du Robotron et les tirs des autres, le tir sur un autre
Robotron, le motif à zéro et une seule fois par destruction, l’égalité avec la
base (Robotron joué en Empereur) hors de ses points et de sa trace, le libellé,
l’absence de fuite vers les autres joueurs, le rejeu et l’ordre de saisie, le
dépôt et le brouillon, un pilote durable, et le décompte des seuls tirs isolés
dans un profil chaîné simulé qui admettrait tirs concentrés et tirs sur
protections (aucune part ni protection comptée avant R2). Un tirage de 250
petites galaxies (deux Robotrons, un Empereur, un Antiquaire ; tirs directs et
conditionnels, ripostes, déplacements, transferts, émigrations et constructions
déposés par `GameTurns.submit`, avec un second dépôt sans les ordres refusés)
joue deux tours avec ordres puis deux tours sans ordre : un tour avec ordres ne
lève que si la base lève le même code sur le même lot (25 fois) ; aucun tour sans
ordre ne lève (450 résolus) ; sur les 464 tours avec ordres résolus, l’état final,
les tirages, les événements hors trace et les scores des autres classes sont ceux
de la base, et chaque Robotron gagne deux fois les VC et VT qu’il détruit
(928 points, 143 tirs de Robotrons acceptés).

Ce tirage est **biaisé** : neuf fois sur dix, `fuzz_orders` ne tire que sur une
cible plus de trois fois plus grosse que le tireur (`b.vc + b.vt > 3 * (a.vc +
a.vt) + 2`) et une seule fois par orbite, pour rester dans la base. Il recette la
parité avec la base, pas la fréquence des refus. Avec un générateur non biaisé,
la revue indépendante de R1 mesure 298 lots sur 413 contenant un tir accepté au
dépôt d’un Robotron qui lèvent à la résolution (72 %) ; la même mesure, sans le
filtre et avec un seul tir par orbite, donne 140 lots sur 243 (58 %), presque
tous `combat_flotte_detruite_hors_tranche`. Les refus sont identiques dans la
base, Robotrons joués en Empereurs : la limite est celle de `trajet-ordinaire/1`
(`combat_multilateral_hors_tranche`, `combat_flotte_detruite_hors_tranche`,
`fuite_combat_hors_tranche`), dont le dépôt n’applique pas le pire cas. D’où la
ligne du plan sur les combats hors tranche avant tout usage réel.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_robotron_destructions.py -v
```
