# Robotron

Source : [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
(NBL-D01). Les numéros de page sont ceux imprimés. Le conflit de robots est
déjà une primitive isolée ([T07](conversion-robots.md)), avec l’interprétation
[A4](../regles/reference-jeu-2002.md#7-écarts-et-décisions-dinterprétation) pour plus de
deux forces. Le plan suit la méthode du [Missionnaire](missionnaire.md) : chaque
lot crée un nouveau profil chaîné `Profile(slice=...)`, avec un prédicat
`*_supported` dans `src/nebula/coloniser.py`, sans changer les autres profils.

## Sources

| Passage | Contenu attesté |
| --- | --- |
| § VI.5 p. 31 | Classe, propriété spéciale (robotisation, attaque de robots), trésor (la machine noire). Points : 2 par population détruite, 2 par industrie détruite, 2 par vaisseau détruit, 200 par bombe larguée, 20 par tour par monde robotisé possédé. |
| § VI.5.1 pp. 31–32 | 1 robot tue 4 populations et 4 populations tuent 1 robot. Attaque de robots `F_f T x R` : la flotte transforme x/2 VC en x robots lancés sur le monde. S’il reste des robots, le Robotron capture le monde. Contre un monde robotisé d’un autre joueur, le plus grand nombre l’emporte et garde la différence (exemple 60 contre 40 : 20 robots). Une flotte qui attaque et subit des tirs perd d’abord les VC destinés aux robots. `M_m C x R` : 1 UP par robot. `M_m T x R I` (x/12 industries), `M_m T x R F_f` (x/2 VC), `M_m T x R VI` et `M_m T x R VP` (x/2 VI ou VP). Seul le Robotron transforme des robots en VC. |
| § III.1.5 pp. 7–8 | Trois types de population ; seul un Robotron construit des robots, sur un monde sans population humaine ; robots et humains ne coexistent pas. Notation `[P=25R(167)]`. Les robots peuvent dépasser la limite de population (p. 7 et légende p. 52 `P=50R(26)`, `{-7R}`). |
| § IV.2 pp. 14–15 | `M_m E x R M_n` : l’émigration de robots est traitée comme une attaque de robots ; capture seulement si toute la population est tuée et qu’au moins un robot survit. |
| § IV.4 pp. 18–19 | Statistique « Robots » ; les robots ne comptent pas dans le total des populations. |
| § IV.5 p. 20 | Robotron : 5 UP par industrie, 6 VI par industrie. |
| § IV.3.2–3 pp. 16–17 | ATT et DEF : maximum 10, coût 10 (« les autres personnages »). |
| § V.3 pp. 23–24 | Cargaison mixte (`[2,7N,3C,2R]`), `F_f C (x) R`, `F_f D (x) R` ; déchargement sur son monde, avec la permission du propriétaire ou sur un monde sans population ni robot (capture) ; robots et populations s’entre-tuent, conflit avec les robots du monde. |
| § VI.2.1 p. 27 | Le pillage épargne les robots : « Les robots ne comptent pas comme des populations dans ce cas et ne disparaissent donc pas suite à un pillage. » (lot R3) |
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
  (`F_f L BOMBE`), exclusifs, et `construire_bombe` (`F_f C BOMBE`, poids 15,
  non exclusif) ; l’attaque est raccordée à partir de R5, la bombe dans le seul
  profil de R7 (`ordre_hors_tranche` ailleurs, au dépôt et à la résolution) ;
  `duel.Fire.ROBOTS` est l’agression de l’attaque pour le tir conditionnel.
- Depuis R3, `Snapshot.robots` et `Resolution.robots` (profil `robotron-robots/1`
  seulement) nomment les mondes robotisés, dont la population est entièrement
  faite de robots. Depuis R4 (profil `robotron-construction/1` seulement), le
  Robotron construit des robots sur ses mondes robotisés et les transforme en
  VC, VI, VP ou industries. Depuis R5 (profil `robotron-attaque/1` seulement),
  il lance des robots depuis ses flottes, et l’ensemble robotisé varie. Depuis R6
  (profil `robotron-emigration/1` seulement), le propriétaire d’un monde
  robotisé y émigre des robots (`emigrer_robots`, `M_m E x R M_n`). Depuis R7
  (profil `robotron-bombe/1` seulement), `Snapshot.bombs` et `Resolution.bombs`
  (`BombLedger`) nomment les flottes porteuses et les mondes bombés, et toute
  classe admise construit et largue la bombe. Le profil `cargaison-populations/1`
  (lot C1, [plan](cargaison-populations.md)) reprend R7 et ajoute la cargaison de
  non-convertis (« F_f C (x) N », « F_f D (x) N ») ; le lot C2 y résout le combat
  d’une flotte chargée (2 points au Robotron par non-converti transporté détruit,
  NBL-D116). Le lot R8 (`robotron-cargaison/1`) charge et décharge des robots ;
  le lot R9 (`robotron-tirs/1` seulement) tire sur les populations et les
  industries d’un monde (`_world_fire_turn`).
- Avant R1, aucun profil n’admettait la classe (`classe_hors_tranche`). R1 à R7
  l’admettent dans leurs seuls profils ; R8 et R9 aussi.

## Lots

| Lot | Profil | Périmètre | Sources | Points de règle à trancher |
| --- | --- | --- | --- | --- |
| **R1** (livré) | `robotron-destructions/1`, base `trajet-ordinaire/1` | Admission, maxima ATT/DEF 10, 2 points par VC ou VT que le Robotron détruit par un tir isolé | § VI.5 p. 31 ; § IV.3.2–3 | Quelles destructions comptent ([NBL-D67](../decisions/robotron.md#nbl-d67--ce-que-le-robotron-gagne-par-vaisseau-détruit-acceptée-le-13-décembre-2026)) |
| **R2** (livré) | `robotron-combat/1`, base `mines-conventions/1` | Flottes en guerre, capture ordinaire, tirs concentrés et tirs sur protections du Robotron : VI et VP comptent comme vaisseaux ; coût industriel publié ; garde du dépôt | § VI.5 ; § VII.1.1 p. 36 (« vaisseaux de protection ») ; § IV.5 p. 20 ; D11 | Part d’une perte commune ([NBL-D68](../decisions/robotron.md#nbl-d68--part-du-robotron-dans-une-perte-commune-acceptée-le-13-décembre-2026)), VI et VP ([NBL-D69](../decisions/robotron.md#nbl-d69--vi-et-vp-détruits-par-le-robotron-acceptée-le-13-décembre-2026)), garde du dépôt ([NBL-D70](../decisions/controle-des-ordres.md#nbl-d70--garde-du-dépôt-de-robotron-combat1-acceptée-le-13-décembre-2026)), embuscades ([NBL-D71](decisions-des-lots.md#nbl-d71--embuscades-hors-de-robotron-combat1-acceptée-le-13-décembre-2026)) |
| **R3** (livré) | `robotron-robots/1`, base `robotron-combat/1` | Robots dans l’état du monde, amorcés par l’instantané (comme M2 pour les convertis) : jamais avec des humains, au-delà du plafond sans surpopulation, publiés `P=25R` avec la population, hors des populations de l’Empereur, 20 points par monde robotisé possédé ; ni capture ordinaire, ni émigration depuis ou vers un monde robotisé ; garde du dépôt étendue | § III.1.5 ; § IV.4 ; § IV.6 ; § VI.2.1 p. 27 ; § VI.5 ; § VII.4 ; § VIII.1 | Croissance ([NBL-D72](../decisions/robotron.md#nbl-d72--les-robots-ne-croissent-pas-acceptée-le-13-décembre-2026)), main-d’œuvre ([NBL-D73](../decisions/robotron.md#nbl-d73--les-robots-font-fonctionner-industries-et-mines-acceptée-le-13-décembre-2026)), points et propriétaire non Robotron ([NBL-D74](../decisions/robotron.md#nbl-d74--vingt-points-par-monde-robotisé-du-robotron-et-autres-propriétaires-acceptée-le-13-décembre-2026)), visibilité ([NBL-D75](../decisions/robotron.md#nbl-d75--qui-voit-les-robots-dun-monde-acceptée-le-13-décembre-2026)), surpopulation, capture, émigration et garde ([NBL-D76](../decisions/robotron.md#nbl-d76--surpopulation-capture-et-émigration-dun-monde-robotisé-et-garde-du-dépôt-acceptée-le-13-décembre-2026)) |
| **R4** (livré) | `robotron-construction/1`, base `robotron-robots/1` | `M_m C x R` (poids 3, 1 UP), transformations `T x R F_f/VI/VP` (poids 3) et `T x R I` (poids 6), robots construits comptés comme émigrés au poids 5 ; garde du dépôt étendue | § III.1.5 ; § VI.5.1 p. 32 ; § VIII.1 | Qui et où ([NBL-D77](../decisions/robotron.md#nbl-d77--qui-construit-et-transforme-des-robots-et-où-acceptée-le-13-décembre-2026)), quantités ([NBL-D78](../decisions/robotron.md#nbl-d78--quantités-de-robots-transformés-acceptée-le-13-décembre-2026)), budget, poids et main-d’œuvre ([NBL-D79](../decisions/robotron.md#nbl-d79--budget-main-dœuvre-et-poids-des-ordres-de-robots-acceptée-le-13-décembre-2026)), monde jamais vidé et limites de R3 ([NBL-D80](../decisions/robotron.md#nbl-d80--un-monde-robotisé-nest-jamais-vidé-et-limites-de-r3-revues-acceptée-le-13-décembre-2026)), garde ([NBL-D81](decisions-des-lots.md#nbl-d81--garde-du-dépôt-étendue-aux-ordres-de-robots-acceptée-le-13-décembre-2026)) |
| **R5** (livré) | `robotron-attaque/1`, base `robotron-construction/1` | `F_f T x R` au poids 14 : 1 VC → 2 robots, échange 1 robot / 4 populations à l’arrondi inférieur, conflit avec les robots du monde (T07, A4), VC destinés aux robots perdus en premier sous le feu, capture avec protections, agression pour le tir conditionnel, 2 points par population tuée ; ensemble robotisé variable ; garde du dépôt étendue | § VI.5 ; § VI.5.1 ; § VII.1.3 ; § VII.4 ; § VIII.1 | Échange ([NBL-D82](../decisions/robotron.md#nbl-d82--échange-entre-robots-et-populations-à-larrondi-inférieur-acceptée-le-13-décembre-2026)), cibles et capture ([NBL-D83](../decisions/robotron.md#nbl-d83--cibles-de-lattaque-et-capture-par-les-robots-acceptée-le-13-décembre-2026)), points ([NBL-D84](../decisions/robotron.md#nbl-d84--deux-points-par-population-humaine-tuée-acceptée-le-13-décembre-2026)), flotte ([NBL-D85](../decisions/robotron.md#nbl-d85--la-flotte-qui-attaque-acceptée-le-13-décembre-2026)), plusieurs attaquants et autres classes ([NBL-D86](../decisions/robotron.md#nbl-d86--plusieurs-attaquants-autres-classes-et-missionnaire-acceptée-le-13-décembre-2026)), limites de R3 et R4 et visibilité ([NBL-D87](../decisions/robotron.md#nbl-d87--ensemble-robotisé-variable-limites-de-r3-et-r4-revues-visibilité-acceptée-le-13-décembre-2026)), garde ([NBL-D88](decisions-des-lots.md#nbl-d88--garde-du-dépôt-étendue-à-lattaque-de-robots-acceptée-le-13-décembre-2026)) |
| **R6** (livré) | `robotron-emigration/1`, base `robotron-attaque/1` | `M_m E x R M_n` au poids 5, traité comme une attaque : 1 UP par robot, par tout propriétaire d’un monde robotisé, monde de départ jamais vidé, renfort d’un monde robotisé propre, échange et capture avec protections d’un monde neutre ; autres arrivées hors tranche ; garde du dépôt étendue | § IV.2 ; § VII.4 ; § VIII.1 | Qui et coût ([NBL-D90](../decisions/robotron.md#nbl-d90--qui-émigre-des-robots-et-à-quel-coût-acceptée-le-13-décembre-2026)), départ ([NBL-D91](../decisions/robotron.md#nbl-d91--le-monde-de-départ-nest-jamais-vidé-acceptée-le-13-décembre-2026)), arrivées ([NBL-D92](../decisions/robotron.md#nbl-d92--arrivée-sur-un-monde-robotisé-propre-ou-sur-un-monde-neutre-acceptée-le-13-décembre-2026)), hors tranche ([NBL-D93](../decisions/robotron.md#nbl-d93--arrivées-hors-tranche-acceptée-le-13-décembre-2026)), visibilité, travail et points ([NBL-D94](../decisions/robotron.md#nbl-d94--visibilité-travail-et-points-des-robots-émigrés-acceptée-le-13-décembre-2026)), garde ([NBL-D95](decisions-des-lots.md#nbl-d95--garde-du-dépôt-étendue-à-lémigration-de-robots-acceptée-le-13-décembre-2026)) |
| **R7** (livré) | `robotron-bombe/1`, base `robotron-emigration/1` | `F_f C BOMBE` (poids 15, 25 VC, toute classe admise), `F_f L BOMBE` (poids 14, exclusif, même par une flotte vide), monde rasé, neutre et marqué, flottes intactes, +200 et destructions au Robotron, −100 et −1 par population humaine détruite aux autres ; mines, bombes de plusieurs joueurs, bombe et attaque de robots sur un même monde hors tranche ; garde du dépôt étendue | § VI.5 ; § VII.1.3 ; § VII.1.4 ; § VIII.1 ; notations p. 49 | Construction ([NBL-D96](../decisions/robotron.md#nbl-d96--construction-de-la-bombe-acceptée-le-13-décembre-2026)), largage ([NBL-D97](../decisions/robotron.md#nbl-d97--largage-de-la-bombe-acceptée-le-13-décembre-2026)), effets ([NBL-D98](../decisions/robotron.md#nbl-d98--effets-de-la-bombe-sur-le-monde-acceptée-le-13-décembre-2026)), points ([NBL-D99](../decisions/robotron.md#nbl-d99--points-de-la-bombe-acceptée-le-13-décembre-2026)), visibilité ([NBL-D100](../decisions/robotron.md#nbl-d100--qui-voit-la-bombe-acceptée-le-13-décembre-2026)), hors tranche ([NBL-D101](decisions-des-lots.md#nbl-d101--bombe-hors-tranche-acceptée-le-13-décembre-2026)), garde ([NBL-D102](decisions-des-lots.md#nbl-d102--garde-du-dépôt-étendue-à-la-bombe-acceptée-le-13-décembre-2026)) |
| **R8** (livré) | `robotron-cargaison/1`, base `cargaison-populations/3` (C1 à C4) | `F_f C (x) R` (poids 13, son monde robotisé, après MP et non-convertis, un robot reste) et `F_f D (x) R` (poids 5, compté comme une émigration de robots : renfort, prise d’un monde neutre vide, attaque d’un monde humain ou robotisé chez un déclarant « DP ») ; robots dans la place et la défense, pertes partagées avec les non-convertis ; garde du dépôt étendue | § V.3 ; § IV.2 ; § VI.5 ; § VI.5.1 ; § VII.1.2 ; § VIII.1 | Profil et représentation ([NBL-D136](../decisions/robotron.md#nbl-d136--lot-r8--nouveau-profil-robotron-cargaison1-et-robots-à-bord-acceptée-le-14-décembre-2026)), chargement ([NBL-D137](../decisions/README.md)), déchargement ([NBL-D138](../decisions/README.md)), combat et points ([NBL-D139](../decisions/robotron.md#nbl-d139--combat-dune-flotte-chargée-de-robots--défense-partage-et-points-acceptée-le-14-décembre-2026)), hors tranche ([NBL-D140](decisions-des-lots.md#nbl-d140--hors-tranche-du-lot-r8-et-garde-du-dépôt-acceptée-le-14-décembre-2026)), reprise et NBL-D70 ([NBL-D141](decisions-des-lots.md#nbl-d141--reprise-et-invariant-nbl-d70-du-lot-r8-acceptée-le-14-décembre-2026)) |
| **R9** (livré) | `robotron-tirs/1`, base `robotron-cargaison/1` (R8) | « F_f * P » et « F_f * I » (poids 14, exclusifs, toute classe admise) : VP puis populations (humains ou robots), VI puis industries, comme des VC du propriétaire ; tirs concentrés D11 ; monde vidé neutre et hors de l’ensemble robotisé ; agression ; Robotron +2 par population humaine, industrie, VP ou VI détruits, Empereur et Antiquaire −1 par population humaine ; mines, monde neutre, protections et monde visés ensemble, martyrs hors tranche ; garde du dépôt étendue | § VI.1 ; § VI.3 ; § VI.5 ; § VII.1.1–3 ; § VII.4 ; § VIII.1 | Profil ([NBL-D145](../decisions/robotron.md#nbl-d145--lot-r9--nouveau-profil-robotron-tirs1--f_f--p--et--f_f--i--acceptée-le-14-décembre-2026)), calcul ([NBL-D146](../decisions/robotron.md#nbl-d146--calcul-dun-tir-sur-un-monde--vp-ou-vi-dabord-comme-des-vc-du-propriétaire-acceptée-le-14-décembre-2026)), plusieurs tireurs ([NBL-D147](../decisions/robotron.md#nbl-d147--plusieurs-tireurs-sur-un-même-monde-acceptée-le-14-décembre-2026)), admission ([NBL-D148](../decisions/robotron.md#nbl-d148--qui-tire-sur-quel-monde-et-refus-motivés-acceptée-le-14-décembre-2026)), monde vidé ([NBL-D149](../decisions/robotron.md#nbl-d149--monde-vidé-par-le-feu-robots-et-ensemble-robotisé-acceptée-le-14-décembre-2026)), points ([NBL-D150](../decisions/robotron.md#nbl-d150--points-des-tirs-sur-un-monde-acceptée-le-14-décembre-2026)), hors tranche ([NBL-D151](decisions-des-lots.md#nbl-d151--hors-tranche-du-lot-r9-acceptée-le-14-décembre-2026)), garde ([NBL-D152](decisions-des-lots.md#nbl-d152--garde-du-dépôt-et-invariant-nbl-d70-du-lot-r9-acceptée-le-14-décembre-2026)), reprise ([NBL-D153](decisions-des-lots.md#nbl-d153--reprise--tirs-sur-un-monde-recalculés-acceptée-le-14-décembre-2026)) |

Chaque lot reprend le précédent quand c’est possible ; R2 change de base, comme
M3 pour le Missionnaire ; R3 reprend R2, R4 reprend R3, R5 reprend R4, R6 reprend R5, R7 reprend R6 ; R8 reprend C4 (`cargaison-populations/3`, lui-même sur R7) ; R9 reprend R8. La matrice des `*_supported` et d’`action_supported` des
profils existants doit rester identique à chaque lot.

- **Combats hors tranche, avant tout usage réel** : la base de R1 accepte au
  dépôt des tirs qu’elle refuse à la résolution (voir la recette de R1) ; R1
  reste un profil de recette. R2 refuse au dépôt ce que la base ne sait pas
  résoudre et que le joueur peut prévoir ([NBL-D70](../decisions/controle-des-ordres.md#nbl-d70--garde-du-dépôt-de-robotron-combat1-acceptée-le-13-décembre-2026)) ;
  la base `mines-conventions/1` n’admet pas les flottes vidées
  (`combat_flotte_detruite_hors_tranche`), d’où la garde du pire cas. Le reste,
  mesuré ci-dessous, dépend des ordres des autres joueurs.
- **Coût industriel** (§ IV.5 p. 20 : 5 UP par industrie, 6 VI par industrie) :
  la base de R1 ne construit ni ne transforme d’industrie. Le Robotron entre dans
  `INDUSTRY_COST_ROLES` au lot R2, le premier dont la base (`mines-conventions/1`)
  raccorde `C x I` et `T x VI I` ; son coût est publié à l’aperçu et contrôlé au
  dépôt comme celui du Missionnaire (5 UP, 5 VI). La matrice des autres profils
  n’en dépend pas : seul un rapport de Robotron porte `own_role="robotron"`, et R1
  n’a pas d’industrie détaillée.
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
- **Points** ([NBL-D67](../decisions/robotron.md#nbl-d67--ce-que-le-robotron-gagne-par-vaisseau-détruit-acceptée-le-13-décembre-2026)) :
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

La [recette](../../tests/regles/test_robotron_destructions.py) couvre la matrice des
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

## R2 — Profil `robotron-combat/1`

Ce profil optatif reprend R1 sur la base de `mines-conventions/1`, comme M3 pour
le Missionnaire : flottes en guerre et en paix (§ VII.3.4), capture ordinaire
(§ VII.4) avec mines D08 et D09, blocage industriel IV.7 (D07), tirs de flotte,
chaînes, tirs concentrés (D11), fuite directe, tirs sur protections, sondage du
surplus (D10), recherche, industries, logistique MP et plafond de population.
Classes admises : Empereur, Antiquaire et Robotron (ATT et DEF au plus 10). Il
n’ajoute aucun ordre. `robotron_combat_supported` est chaîné sous
`robotron_destructions_supported` (vrai pour R1 et R2) et sous
`mining_conventions_supported` ; la matrice des `*_supported` et
d’`action_supported` du profil est celle de la base plus ces deux prédicats, et
celle des 89 autres profils est identique avant et après le lot (contrôle par
script sur `main` et sur la branche, et `ProfileTests`).

- **Points** (NBL-D67) : 2 points par vaisseau que le Robotron détruit au poids
  14 : tir isolé (direct ou conditionnel déclenché), sa part d’une perte commune
  ([NBL-D68](../decisions/robotron.md#nbl-d68--part-du-robotron-dans-une-perte-commune-acceptée-le-13-décembre-2026),
  `split_grouped_loss` de D60) et les VI et VP de ses tirs sur protections
  ([NBL-D69](../decisions/robotron.md#nbl-d69--vi-et-vp-détruits-par-le-robotron-acceptée-le-13-décembre-2026)).
  Même motif `vaisseaux_detruits`, même trace interne `destruction_du_robotron`
  (une par part non nulle), publiés comme en R1. Dans R1, seuls les tirs isolés
  comptent toujours.
- **Coût industriel** (§ IV.5 p. 20) : 5 UP par industrie construite, 6 VI par
  industrie transformée, publiés à l’aperçu (`IndustryPreviewEffect`) et contrôlés
  au dépôt (`budget_connu_insuffisant`). Le rapport du tour zéro ne publie pas la
  classe : depuis [NBL-D104](../decisions/README.md),
  le dépôt la lit dans la fiche du joueur et contrôle aussi le tour 1 au coût du
  Robotron (`vi_de_conversion_insuffisants` au lieu d’une levée du tour gelé).
- **Garde du dépôt** ([NBL-D70](../decisions/controle-des-ordres.md#nbl-d70--garde-du-dépôt-de-robotron-combat1-acceptée-le-13-décembre-2026)),
  `src/nebula/_combat_guard.py`, appelée par `GameTurns.submit` pour tous les
  joueurs du profil, après l’aperçu : `tir_destruction_complete_hors_tranche`
  (formule `fire_may_deplete`, partagée avec la garde du Jihad, dont le
  comportement ne change pas), `combat_flotte_vide_hors_tranche`,
  `repartition_protections_mixtes_hors_tranche`,
  `blocage_industriel_variable_hors_tranche` et `emigration_et_blocage_hors_tranche`
  (retirés depuis [NBL-D103](../decisions/deroulement-du-tour.md#nbl-d103--relevé-du-blocage-repris-après-chaque-phase-budget-engagé-au-poids-1-acceptée-le-13-décembre-2026) :
  la base reprend le relevé),
  `budget_sous_blocage_hors_tranche`, `capture_en_orbite_hors_tranche`,
  `interaction_en_trajet_hors_tranche`,
  `arrivee_en_guerre_monde_non_observe_hors_tranche`,
  `main_d_oeuvre_miniere_hors_tranche`, et, sous les codes mêmes de la base
  (le refus du dépôt annonce celui de la résolution) : `up_au_dela_du_plafond`
  (recherche au-delà du plafond ATT, DEF, RAD, DEP, calculée sur le niveau et
  le crédit de la fiche), `niveau_ali_hors_tranche` (ALI au-delà de 1 : les
  renseignements militaires, `ali_intelligence_supported`, ne sont pas actifs
  dans ce profil), `quantite_chargement_mp_hors_tranche` (quantité explicite
  au-delà des MP publiées moins les dépenses du lot sur le monde, ou de la place
  au plus bas), `conflit_chargement_mp_hors_tranche` (plus d’un chargement de MP
  du même joueur sur un monde), `quantite_dechargement_mp_hors_tranche`
  (déchargement explicite au-delà de la cargaison laissée par un sondage, D10),
  `surpopulation_et_mine_hors_tranche` et `surpopulation_a_l_arrivee`
  (émigration vers un monde observé — propre, neutre ou d’un autre joueur —
  au-delà du plafond d’une mine, ou du plafond plus 10, population publiée
  comptée entière moins les départs du lot, plafond agrandi par le lot),
  `budget_de_production_insuffisant` (monde propre en surpopulation : dépenses
  au-delà du budget garanti si tout l’excédent meurt à l’ouverture),
  `dep_insuffisant` (trajet plus long que le DEP atteint après la recherche DEP
  du lot), `blocage_industriel_minier_hors_tranche` (mise en guerre, avec des
  VC, sur la mine industrielle d’un autre joueur, protégée ou non),
  `protection_de_monde_neutre_hors_tranche` (VC versés aux protections d’un
  monde propre de plafond nul, que l’ouverture peut rendre neutre),
  `tir_protections_ou_orbite_invalide` (tir sur les protections d’un monde
  d’autrui que l’ouverture peut vider et rendre neutre) ;
  `deplacement_flotte_videe_hors_tranche` refuse le départ d’une flotte que son
  propre lot vide (elle resterait sur place, enveloppe vide) ;
  `main_d_oeuvre_miniere_hors_tranche` compte les industries construites ou
  transformées par le lot (sinon le tour suivant sans ordre lèverait) et refuse
  l’émigration vers la mine d’un autre joueur trop peu peuplée pour ses
  industries et son extraction. Pour la capture, les émigrants de l’auteur
  prennent un monde neutre au poids 5 : une mine neutre où une flotte d’un autre
  joueur pourrait la disputer est refusée (`capture_en_orbite_hors_tranche`),
  comme une mine neutre industrielle trop peu peuplée pour ses industries et son
  extraction (`main_d_oeuvre_miniere_hors_tranche`). La capture parcourt
  l’attitude de chaque autre joueur présent, la population publiée ou ramenée
  au plafond à l’ouverture (un monde vidé redevient neutre ; un trajet ou un tir
  sur protections y est alors refusé aussi), et, aux tours suivants sans ordre,
  la population d’arrivée ramenée au plafond ; une flotte dont le trajet revient
  à son départ (A → B → A) y compte. Le contrôle est incrémental : une hypothèse
  où la même orbite sans le lot lève déjà n’est pas imputée au lot. La prise
  d’un monde ordinaire neutre et industriel n’est refusée que si une flotte
  étrangère est publiée sur l’orbite.
  Elle lit le rapport publié, la fiche (données propres, tirée de l’instantané
  par le dépôt) et le lot de l’auteur, jamais l’état des mondes ou des flottes ni
  un autre rapport ; un refus fondé sur la recherche révèle au joueur une part
  de son propre crédit, comme la garde du Jihad. L’aperçu (`validate`) est
  inchangé.
- **Embuscades** ([NBL-D71](decisions-des-lots.md#nbl-d71--embuscades-hors-de-robotron-combat1-acceptée-le-13-décembre-2026)) :
  absentes de la base ; un trajet par un monde observé occupé ou protégé par un
  autre joueur est refusé au dépôt.
- **Hors tranche, sans résultat partiel** : robots, attaque de robots et bombe
  (`ordre_hors_tranche` au dépôt et à la résolution), populations et industries
  détruites (R9), trésor du Robotron, autres classes (Missionnaire, Pirate,
  Marchand, Explorateur : `classe_hors_tranche`).
- **Visibilité** : le motif n’est publié qu’au Robotron ; les rapports des autres
  joueurs sont ceux de la base, Robotrons joués en Empereurs ; la trace n’est
  publiée à personne.
- **Pilote et reprise** : aucun champ nouveau dans l’instantané ni dans le
  résultat ; point de reprise, dossier de rejeu et lot gelé inchangés.

**Mesure de ce qui reste** (`UnbiasedFuzzTests`, `run_fuzz`, `fuzz_game`,
générateur `fuzz_state`/`fuzz_orders`) : sur les vrais rapports publiés, comme
une partie : chaque tour passe par `GameTurns` (`open`, `report`, `submit`,
`close`, `resolve`, `publish`), un tour d’amorce sans ordre, trois tours avec
ordres puis deux sans ordre. Galaxies de 5 à 8 mondes en chaîne avec raccourcis
(industries, protections souvent mixtes, stocks de MP, un quart des mondes
possédés en surpopulation jusqu’au plafond plus 10, mines possédées protégées ou
non, mines neutres), deux Robotrons, un Empereur, un Antiquaire, ATT, DEF, DEP
(3 à 7), RAD, ALI et crédits aléatoires jusqu’aux maxima de chaque classe, 1 à
4 flottes de 1 à 25 vaisseaux par joueur, VT souvent chargés, 30 % en paix, le
plus souvent sur une à trois orbites communes, dont une mine possédée une fois
sur deux. Chaque joueur tire son lot seul, sans filtre de tranche, dans toutes
les familles d’ordres du profil (32 actions), jusqu’à quatre ordres par flotte
et trois par monde : postures (mise en guerre sur une mine d’un autre joueur),
tirs directs et conditionnels (d’où des tirs concentrés de plusieurs joueurs),
tirs sur protections, déplacements et trajets jusqu’à DEP + 2 sauts avec
recherche DEP de faible montant, transferts VC et VT (dont ceux qui vident une
flotte avant son départ), sondages multiples, VC vers VI ou VP, chargement et
déchargement de MP, constructions VC, VT, VI et VP, industries construites et
transformées, six recherches, agrandissement du plafond, émigration (souvent
vers ses propres mondes, avec agrandissement du plafond d’arrivée), dépenses
d’un monde surpeuplé entre budget garanti et budget publié, VI et VP échangés ou
versés à une flotte ; le test vérifie que chaque famille passe le dépôt au moins
une fois et que la garde a refusé au moins une fois `dep_insuffisant`,
`budget_de_production_insuffisant`, `surpopulation_a_l_arrivee`,
`blocage_industriel_minier_hors_tranche` et
`deplacement_flotte_videe_hors_tranche`. Second dépôt sans les ordres refusés.
Chaque lot accepté est aussi résolu seul (les autres joueurs sans ordre), suivi
de deux tours sans ordre ; un échec n’est admis que si le même lot sans ses
entrées dans un monde non observé passe.

La recette écarte les instantanés de départ qui lèvent déjà au premier tour sans
aucun ordre (environ 63 % avec ce générateur : flotte étrangère en guerre sur un
monde industriel ou une mine, limite de la base sans lien avec un lot), et ne
mesure un tour avec ordres que si la base le résout sans aucun lot. La base peut
aussi lever plus tard sans aucun ordre, par la seule croissance de la population
d’une mine (`industrie_et_main_d_oeuvre_miniere_hors_tranche`) : le test l’admet
seulement si la même partie, sans aucun lot, lève aussi. « Tours sans ordre tous
résolus » repose donc sur ce filtrage.

Dans la suite (graines 1 à 3, 200 parties chacune, environ 10 s) : 1 032 lots
acceptés, 0 levée d’un lot seul hors monde non observé ; 548 tours avec ordres
résolus sur 564 ; 764 tours sans ordre, tous résolus (après la troisième revue ;
1 073, 559 sur 579 et 763 avant : les tirages s’enchaînent sur un même
générateur, et un refus de plus ou de moins déplace toute la suite). Hors suite, graines 4 à
12, 400 parties chacune :

| Mesure | Résultat |
| --- | --- |
| Lots acceptés, résolus seuls puis deux tours sans ordre | 5 841 ; 0 levée d’un lot seul, sauf 99 lots qui font entrer une flotte en paix ou des émigrants dans un monde non observé (39 `emigration_et_blocage_hors_tranche`, 38 `blocage_industriel_variable_hors_tranche`, 14 `surpopulation_et_mine_hors_tranche`, 6 `interaction_en_trajet_hors_tranche`, 1 `surpopulation_a_l_arrivee`, 1 `neutralisation_miniere_hors_tranche`) |
| Tours avec ordres (tous les lots ensemble) | 3 162 ; 3 051 résolus (96,5 %), 111 refusés |
| Refus combinés | 38 `emigration_et_blocage_hors_tranche`, 37 `blocage_industriel_variable_hors_tranche`, 14 `surpopulation_et_mine_hors_tranche`, 11 `interaction_en_trajet_hors_tranche`, 4 `tirs_concentres_protections_hors_tranche`, 2 `repartition_protections_mixtes_hors_tranche`, 2 `surpopulation_a_l_arrivee`, 1 `neutralisation_miniere_hors_tranche`, 1 `combat_flotte_detruite_hors_tranche`, 1 `enveloppe_plusieurs_camps_hors_tranche` |
| Tours sans ordre | 4 441 ; tous résolus |
| Tirs du Robotron acceptés ; points | 273 ; 1 008 points, cohérents avec les traces ; aucun motif ni trace publié à tort, rejeu identique |
| Refus de la garde au premier dépôt | 893 `blocage_industriel_variable_hors_tranche`, 663 `up_au_dela_du_plafond`, 403 `arrivee_en_guerre_monde_non_observe_hors_tranche`, 338 `tir_destruction_complete_hors_tranche`, 239 `budget_sous_blocage_hors_tranche`, 172 `emigration_et_blocage_hors_tranche`, 64 `interaction_en_trajet_hors_tranche`, 58 `capture_en_orbite_hors_tranche`, 47 `repartition_protections_mixtes_hors_tranche`, 46 `main_d_oeuvre_miniere_hors_tranche`, 35 `budget_de_production_insuffisant`, 16 `surpopulation_et_mine_hors_tranche`, 14 `quantite_chargement_mp_hors_tranche`, 8 `niveau_ali_hors_tranche`, 7 `blocage_industriel_minier_hors_tranche`, 5 `deplacement_flotte_videe_hors_tranche`, 3 `dep_insuffisant`, 2 `surpopulation_a_l_arrivee`, 2 `conflit_chargement_mp_hors_tranche` |

Le générateur indépendant du réviseur (`fuzz2.py` : lots combinés par flotte et
par monde, DEP 3 à 7, surpopulation, trois tours sans ordre), graines 1 à 10,
500 parties chacune, donne 18 404 lots acceptés et 0 levée d’un lot seul hors
monde non observé (avant correction : `blocage_industriel_minier_hors_tranche`,
`enveloppe_plusieurs_camps_hors_tranche`, `posture_enveloppe_capturee_hors_tranche`,
`enveloppe_monde_sans_population_hors_tranche`, `budget_de_production_insuffisant`,
`dep_insuffisant`, `surpopulation_a_l_arrivee`). Ses 13 arrêts d’un tour sans
ordre lèvent aussi dans la même partie sans aucun lot (croissance d’une mine).
En cours de lot, les deux générateurs (recette, graines 4 à 30 ; `fuzz2.py`,
graines 1 à 30) ont trouvé trois familles de plus, corrigées :
émigration vers la mine d’un autre joueur trop peu peuplée
(`emigration_et_mine_hors_tranche`), industrie transformée sur sa mine qui fait
lever le tour suivant (`industrie_et_main_d_oeuvre_miniere_hors_tranche`), VC
versés aux protections d’un monde propre de plafond nul
(`protection_de_monde_neutre_hors_tranche`) ; après correction, 0 levée d’un lot
seul sur ces graines aussi. Ces chiffres ne valent que pour ces générateurs.

Après la troisième revue (code final) :

| Générateur | Tirage | Lots acceptés | Levées d’un lot seul hors monde non observé |
| --- | --- | --- | --- |
| Mi-partie (`tests/robotron_mi_partie.py`, repris de `gen3.py` du réviseur : vraie galaxie, 5 à 10 tours d’amorce scriptés, 5 tours d’ordres tirés du seul rapport publié, 3 tours sans ordre) | graines 11 à 40, 250 parties | 146 520 | 0 (2 149 par un monde non observé ou un trou noir : 1 436 `interaction_en_trajet_hors_tranche`, 606 `traversee_trou_noir_hors_tranche`, 74 `surpopulation_et_mine_hors_tranche`, 32 `emigration_trou_noir_hors_tranche`, 1 `industrie_et_main_d_oeuvre_miniere_hors_tranche`) |
| `fuzz2.py` (deuxième revue, arguments `<graine> 500 4 2`) | graines 1 à 10, 500 parties | 18 975 | 0 (399 par un monde non observé) ; 20 arrêts d’un tour sans ordre, qui lèvent aussi dans la même partie sans aucun lot |
| Recette (`run_fuzz`) | graines 4 à 20, 200 parties | 5 266 | 0 (78 par un monde non observé) ; 2 811 tours avec ordres résolus sur 2 892, 4 119 tours sans ordre tous résolus, 220 tirs du Robotron, 824 points cohérents |
| `gen4.py` (revue finale : six joueurs, arènes de capture, réalisations cachées perturbées) | graines 11 à 16, puis 21 à 23 après correctif | 40 894, puis 12 631 | 1 famille d’un ordre (conversion de VI en industrie sur un monde propre de plafond insuffisant, `industrie_monde_non_possede`), corrigée ; puis 0 |

Le générateur de mi-partie classe une levée « monde non observé » si le lot sans
ses entrées dans un monde non observé passe, ou si son lot réduit (ddmin) ne
tient qu’à ces entrées (une fois sur ces graines : trajet par un monde vu deux
tours plus tôt, où stationnait une flotte d’un autre joueur). Il a trouvé en
cours de lot, outre les familles de la revue (trajet aller-retour, monde de
plafond insuffisant vidé à l’ouverture, prise sans témoin d’un monde neutre
industriel, capture non incrémentale), trois familles corrigées : mine neutre
industrielle prise par des émigrants trop peu nombreux, protections d’un monde
propre perdu à l’ouverture que le lot ne peut plus retirer, et capture disputée
par un seul autre joueur quand les attitudes étrangères n’étaient parcourues
qu’ensemble. Il reste hors de la découverte de `unittest` (nom sans préfixe
`test`) : 250 parties prennent environ 75 s ; la suite n’en joue qu’un
échantillon (`MidGameFuzzTests`, graine 12, 8 parties, environ 2,5 s ; le module
entier environ 14 s).

**Coût de la garde pour le joueur** : elle refuse, sur ce tirage (graines 4 à
12, ordres soumis, refus de la garde au premier ou au second dépôt : elle ne
tourne que sur un lot que l’aperçu accepte ; entre parenthèses, graines 4 à 20
après la troisième revue) :

| Ordre | Refusé par la garde |
| --- | --- |
| Tir direct (`FIRE`) | 49 % (1 241 sur 2 521) ; 50 % (1 149 sur 2 277) |
| Tir conditionnel (`CONDITIONAL_FIRE`) | 48 % (1 204 sur 2 505) ; 49 % (1 176 sur 2 387) |
| Déplacement (`MOVE`) | 44 % (3 316 sur 7 529) ; 44 % (3 095 sur 7 037) |
| Tir sur protections (`FIRE_PROTECTIONS`) | 32 % (787 sur 2 436) ; 31 % (701 sur 2 247) |
| Sondage (`PROBE_VC`) | 30 % (4 044 sur 13 379) ; 30 % (3 705 sur 12 506) |
| Transfert de VC | 28 % (1 136 sur 3 985) ; 29 % (1 044 sur 3 583) |
| Trajet (`ROUTE`) | 8 % (550 sur 6 795) ; 8 % (495 sur 6 213) |
| Autres ordres | 0 à 26 % (chargement de MP 6 %, recherche 6 à 24 %) |

Ces taux dépassent ceux du générateur précédent (une action par flotte,
premier dépôt : 33 %, 32 %, 25 %, 16 %, 10 % et 9 % pour tir direct,
conditionnel, déplacement, protections, sondage et trajet) : les lots sont plus
chargés, et un seul monde bloqué fait refuser tous les ordres du lot qui le
touchent. Sur le générateur de mi-partie, où l’aperçu refuse d’abord la plupart
des lots tirés, la garde refuse (tous dépôts, un ordre redéposé compté à chaque
dépôt) 7 % des tirs directs et conditionnels, 4 % des déplacements, 8 % des
trajets et des émigrations, 17 % des chargements de MP. Deux refus
collatéraux restent assumés (M2 et M3 de la troisième revue) :

- sur un monde jugé à risque (blocage, capture), tous les ordres du lot qui le
  touchent sont refusés, même ceux qui n’y changent rien (une mise en paix, un
  sondage) ; le joueur doit retirer l’ordre fautif ou tout le groupe ;
- un tir conditionnel est jugé comme un tir direct : il ne part que si la cible
  tire, ce qui dépend des ordres d’autrui, mais la garde ne peut pas exclure
  qu’il parte.

Exemples :

- un Robotron d’ATT 10 ne peut tirer que sur une flotte plus de 2,4 fois plus
  grande que la sienne (5 VC : 13 vaisseaux au moins ; 10 VC : 25 ; 20 VC : 49) ;
  aucun DEF étranger n’est publié dans ce profil, la garde retient donc DEF 1
  pour toute cible ;
- une flotte en guerre ne peut entrer dans un monde voisin non observé ce tour,
  même vide ; le contournement est de la mettre en paix (`SET_PEACE`, poids 1)
  et de la déplacer (`MOVE`) dans le même lot, accepté et résolu, au prix
  d’arriver en paix ;
- un monde industriel où stationne une flotte d’un autre joueur ne peut ni
  construire, ni émigrer, ni rien changer à son relevé de blocage.

Ce coût est **temporaire** : il vient des limites de la base `mines-conventions/1`
(D07 à D11), pas de R02. Chaque refus disparaîtra avec le lot qui qualifiera la
situation dans la base (destruction complète, répartition mixte, blocage
variable, capture disputée, embuscades) ; la garde devra alors être réduite
d’autant.

**Limites** : l’invariant est exact pour ce qu’un lot provoque seul ; restent les
refus de la base sur des informations cachées au dépôt, tous mesurés ci-dessus :
tirs concentrés de plusieurs joueurs sur une flotte ou des protections, fuite ou
trajet d’une flotte sous le feu d’un autre joueur, transferts du poids 11 qui
allègent une cible, constructions de protections qui rendent un tir mixte,
protections retirées ou détruites avant un tir (`protections_absentes_hors_tranche`,
*levé par le lot Q, bloc D, NBL-D248*), trajets croisés (en partie levés par le
bloc D, NBL-D242 à NBL-D246), et entrée en paix ou émigration dans un monde non observé.
La surpopulation est prise au pire cas des pertes d’ouverture : aucun mort pour
la place à l’arrivée, tout l’excédent mort pour le budget, ce qui refuse aussi
des lots que la plupart des tirages auraient résolus. La
garde est prudente : elle refuse aussi des ordres que la résolution aurait
admis (flotte étrangère en paix, DEF faible, monde surpeuplé qui ne perd pas
tout son excédent, prise d’un monde neutre industriel sous les yeux d’une flotte
étrangère en paix), et interdit à une flotte en guerre
d’entrer dans un monde non observé ou dans un monde industriel ennemi (la base
ne sait pas y relever le blocage). Choix du pire cas :

- DEF retenu pour une cible dont le DEF n’est pas publié : 1 pour les flottes
  (le moins de pertes pour l’auteur, le plus de chances de vider la cible) et
  12 pour les protections mixtes (le moins de pertes infligées) ; aucun DEF
  étranger n’est publié dans ce profil, puisque `ali_intelligence_supported`
  n’y est pas actif ;
- ATT de l’auteur : son niveau de la fiche et son crédit `att_credit` (données
  propres), plus la recherche ATT du lot comptée comme acquise ;
- taille d’une flotte étrangère : la composition publiée (`DetailedFleet`)
  donne les VC pour le blocage ; le tir et la capture comptent tous ses
  vaisseaux comme des VC, plus prudent que la composition, que les transferts
  du poids 11 et les pertes du poids 14 peuvent changer avant la capture ;
- contrôle incrémental de la capture : il compare l’orbite avec et sans le lot
  sous la même hypothèse (ouverture, attitude de chaque autre joueur), d’après
  le rapport publié ; aux tours suivants sans ordre, il ne compare que si le
  lot ne change pas la population du monde (sinon les tirages diffèrent). Sa
  sûreté repose sur les trois générateurs ci-dessus, pas sur une preuve.

Hors périmètre, comme en R1 : `GameTurns.open` accepte un instantané invalide.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_robotron_combat.py -v
```

Avec NBL-D55 (blocage d’une mine relevé dans les profils ordinaires, `robotron-combat/1`
compris), la mise en guerre seule d’une flotte sur la mine industrielle d’un autre joueur
se résout ; la garde de R2 la refuse encore (`blocage_industriel_minier_hors_tranche`), par
prudence. Ce refus devenu excessif est à relâcher dans un lot de parité. *Relâché par le lot G* : depuis P1 le
code `blocage_industriel_minier_hors_tranche` n’est plus rendu, et le contrôle de capture qui refusait encore la
prise d’un monde industriel ne la refuse plus (NBL-D195).

Avec NBL-D89 (lot P4), la mise au point des quatre profils Robotron compte la main-d’œuvre
d’une mine selon D13 (les robots construits au tour ne travaillent pas, NBL-D79) : la base ne
lève plus `industrie_et_main_d_oeuvre_miniere_hors_tranche` ni `emigration_et_mine_hors_tranche`.
La garde refuse encore ces lots (`main_d_oeuvre_miniere_hors_tranche`) et l’instantané garde la
réserve d’une mine robotisée industrielle (NBL-D76) : ces refus deviennent seulement prudents. *Lot G* (NBL-D196) :
le refus ne vaut plus que pour une mine robotisée ou touchée par un ordre de robots du lot ; une mine humaine n’est
plus refusée.


## R3 — Profil `robotron-robots/1`

Ce profil optatif reprend R2 (`robotron-combat/1`) et ajoute les robots à l’état
du monde, amorcés par l’instantané comme les convertis de M2 : aucun ordre
nouveau (ni `M_m C x R`, ni `T x R`, ni attaque, lots R4 à R6).
`robotron_robots_supported` est chaîné sous `robotron_combat_supported` (vrai
pour R2 et R3) ; la matrice des `*_supported` et d’`action_supported` du profil
est celle de R2 plus ce prédicat, et celle des 90 autres profils est identique
avant et après le lot (contrôle par script sur `main` et sur la branche, et
`ProfileTests` de R1, R2 et R3).

- **Représentation** : `Snapshot.robots` et `Resolution.robots`, tuple trié des
  mondes robotisés, `None` hors du profil (exigé dans le profil, refusé ailleurs :
  `robots_hors_tranche`). La population d’un monde robotisé est entièrement faite
  de robots (§ III.1.5 p. 8 : robots et humains ne coexistent pas), au moins un
  (`robots_monde_sans_population`) ; un monde robotisé neutre reste hors tranche
  (`monde_robotise_neutre_hors_tranche`, lots R5 et R6). L’ensemble ne change pas
  dans R3 : aucun ordre n’ajoute ni ne retire de robots, et aucun monde robotisé
  ne change de propriétaire.
- **Règles** : pas de croissance
  ([NBL-D72](../decisions/robotron.md#nbl-d72--les-robots-ne-croissent-pas-acceptée-le-13-décembre-2026)) ;
  main-d’œuvre des industries et des mines
  ([NBL-D73](../decisions/robotron.md#nbl-d73--les-robots-font-fonctionner-industries-et-mines-acceptée-le-13-décembre-2026)) ;
  20 points par monde robotisé possédé par un Robotron (motif `mondes_robotises`),
  propriétaire non Robotron admis sans points, robots hors des populations de
  l’Empereur
  ([NBL-D74](../decisions/robotron.md#nbl-d74--vingt-points-par-monde-robotisé-du-robotron-et-autres-propriétaires-acceptée-le-13-décembre-2026)) ;
  ni surpopulation ni perte d’ouverture, pas de capture ordinaire (D48, enveloppes
  D15), émigration depuis ou vers un monde robotisé hors tranche, réserve de
  robots d’une mine industrielle robotisée (industries plus 10), pillage absent de
  la chaîne (§ VI.2.1 p. 27 pour le lot qui le chaînera)
  ([NBL-D76](../decisions/robotron.md#nbl-d76--surpopulation-capture-et-émigration-dun-monde-robotisé-et-garde-du-dépôt-acceptée-le-13-décembre-2026)).
- **Visibilité**
  ([NBL-D75](../decisions/robotron.md#nbl-d75--qui-voit-les-robots-dun-monde-acceptée-le-13-décembre-2026)) :
  les robots sont publiés avec la population, à qui la voit
  (`RobotWorldDetails`, `RobotMiningWorldDetails`, `RobotIndustryWorldDetails`,
  `RobotIndustryMineDetails`, champ `robots`), affichés « Population : 10R · robots » dans le
  rapport HTML ; le motif n’est publié qu’au Robotron. `GameTurns.open` vérifie que les
  rapports publiés suivent l’instantané (`robots_publies_differents_de_l_instantane`).
- **Garde du dépôt** (NBL-D70 étendue, `src/nebula/_combat_guard.py`) : l’ouverture
  ne fait rien perdre à un monde robotisé (budget, blocage, protections, trajets) ;
  la capture incrémentale y garde le propriétaire et applique D15 aux enveloppes,
  tout changement de camp ou neutralisation d’enveloppe étant signalé ; la
  main-d’œuvre minière exige la réserve de NBL-D76 (`main_d_oeuvre_miniere_hors_tranche`
  pour « C x I » ou « T x VI I » sur une mine robotisée). L’aperçu (`validate`)
  refuse les émigrations depuis un monde robotisé et vers un monde robotisé
  observé, même anciennement (`emigration_de_robots_hors_tranche`,
  `emigration_vers_monde_robotise_hors_tranche`).
- **Pilote et reprise** : `local_pilot` amorce `robots=()` et reporte
  `Resolution.robots` à l’instantané suivant ; le point de reprise
  (`_checkpoint`) encode le champ et les quatre variantes de détails, décode
  strictement, et les anciens points de reprise (sans `robots`) se décodent à
  l’identique ; l’empreinte du lot gelé omet le champ quand il vaut `None`
  (empreintes des autres profils inchangées). `GameTurns.open` refuse
  `robots_absents_ou_hors_tranche` et `robots_differents_du_resultat`.

**Mesures** (générateurs de R2 étendus de mondes robotisés : environ 40 % des
mondes possédés, robots au-delà du plafond une fois sur trois, mondes robotisés
de chaque classe, mines robotisées industrielles avec leur réserve ; chaque lot
accepté résolu seul puis suivi de tours sans ordre, sur les vrais rapports
publiés ; contrôles à chaque tour : robots inchangés, points, populations de
l’Empereur, visibilité, rejeu) :

| Générateur | Tirage | Lots acceptés | Levées d’un lot seul hors monde non observé |
| --- | --- | --- | --- |
| Recette (`run_fuzz` avec `robot_state` et `check_turn`, deux tours sans ordre) | graines 4 à 12, 400 parties | 6 956 | 0 (172 par un monde non observé : 104 `emigration_vers_monde_robotise_hors_tranche`, 28 `blocage_industriel_variable_hors_tranche`, 26 `emigration_et_blocage_hors_tranche`, 9 `interaction_en_trajet_hors_tranche`, 5 `surpopulation_et_mine_hors_tranche`) ; 3 653 tours avec ordres résolus sur 3 843, 5 541 tours sans ordre tous résolus, 196 060 points de mondes robotisés cohérents, 314 tirs du Robotron |
| Mi-partie (`tests/robotron_mi_partie.py <graine> 100 7 4 robots`, trois tours sans ordre) | graines 11 à 30, 100 parties | 31 427 (170 338 ordres) | 0 (385 par un monde non observé ou un trou noir, dont 2 `emigration_vers_monde_robotise_hors_tranche`) ; aucun arrêt d’un tour sans ordre, rejeu identique, 1 022 780 points cohérents |
| `gen4.py` de la revue finale de R2, adapté (instantanés robotisés ; réel, second tirage, réalisations cachées perturbées) | graines 11 à 16, 300 parties | 8 670 (plus 8 667 au second tirage et 13 255 perturbés) | 0 (214 par un monde non observé au tirage réel, dont 119 `emigration_vers_monde_robotise_hors_tranche`) ; 2 arrêts d’un tour où la base lève sans aucun lot sur un monde humain (mine humaine qui croît, enveloppe d’un monde de plafond nul vidé), comme en R2 |

Aucun robot modifié, aucun motif publié à tort, aucune incohérence de
visibilité ni de populations. En cours de lot, la mi-partie a trouvé deux
familles corrigées : mise en guerre sur un monde robotisé industriel et protégé
qui neutralise l’enveloppe du propriétaire (D15) et fait varier le blocage
(garde de capture étendue), et mine robotisée industrielle que la capacité
croissante finit par priver de main-d’œuvre un tour sans ordre (réserve de
NBL-D76). Refus au dépôt propres à R3 (mi-partie) : 4 468
`emigration_de_robots_hors_tranche`, 1 042
`emigration_vers_monde_robotise_hors_tranche`. Sur R2, recette (graines 1 et
2), mi-partie, empreinte du lot gelé et point de reprise sont identiques avant
et après le lot.

**Limites** :

- une émigration vers un monde robotisé non observé n’est refusée qu’à la
  résolution (information cachée au dépôt) : c’est la première cause de refus
  d’un tour combiné dans la recette (103 sur 190) ;
- la réserve d’une mine robotisée industrielle (industries plus 10) est plus
  stricte que l’extraction du tour ; elle disparaîtra avec D13 (revue en R4 :
  maintenue, mais `C x R` permet de la tenir, voir NBL-D80) ;
- pas de pillage dans la chaîne, pas de statistique « Robots » (aucun rapport
  n’a de section de statistiques), pas de créateur de robots gardé ;
- la garde reste prudente comme en R2, et sa sûreté repose sur les générateurs
  ci-dessus, pas sur une preuve.
- le refus au dépôt d’une émigration vers un monde vu robotisé lors d’un tour
  précédent repose sur l’invariance des mondes robotisés dans ce profil (aucun
  ordre n’en ajoute ni n’en retire) ; R4 la conserve (NBL-D80) ; R5, qui fait
  varier l’ensemble, garde ce refus par prudence (NBL-D87) ;
- les références au pillage (§ VI.2.1) citent p. 27 ici, p. 28 ailleurs : le
  paragraphe commence p. 27 et se poursuit p. 28 ; à harmoniser.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_robotron_robots.py -v
PYTHONPATH=src:tests python3 tests/robotron_mi_partie.py 11 100 7 4 robots
```

De même en R3 : avec NBL-D55, la mise en guerre sur un monde robotisé industriel
et protégé se résout ; la garde la refusait encore (`capture_en_orbite_hors_tranche`)
jusqu’au lot P3 de la parité. Depuis
[NBL-D105](../decisions/captures.md#nbl-d105--règles-complètes-de-capture-là-où-la-base-refuse-acceptée-le-13-décembre-2026),
la base tranche toute enveloppe selon D15 et une mine disputée par neutralisation, là
où elle refusait : la garde ne signale plus ces issues, ni les enveloppes en orbite
d’une attaque de robots, d’un largage de bombe ou d’une émigration de robots vers un
monde neutre (voir [la parité dépôt-résolution](parite-depot-resolution.md#garde-du-dépôt-du-robotron-1)).

## R4 — Profil `robotron-construction/1`

Ce profil optatif reprend R3 (`robotron-robots/1`) et raccorde les ordres de
robots de § VI.5.1 p. 32 : `M_m C x R` (`construire_robots`) et
`M_m T x R F_f | VI | VP | I` (`transformer_robots_en_vc`,
`transformer_robots_en_vi`, `transformer_robots_en_vp`,
`transformer_robots_en_industries`). `robotron_construction_supported` est
chaîné sous `robotron_robots_supported` (vrai pour R3 et R4) ; la matrice du
profil est celle de R3 plus ce prédicat et les cinq ordres, et celle des autres
profils, coûts compris, est identique avant et après le lot (contrôle par
script sur `main` et sur la branche, et `ProfileTests` de R1 à R4). Les
attaques de robots, leur émigration, leur chargement et la bombe restent aux
lots R5 à R8.

- **Qui et où**
  ([NBL-D77](../decisions/robotron.md#nbl-d77--qui-construit-et-transforme-des-robots-et-où-acceptée-le-13-décembre-2026)) :
  le Robotron seul, sur un monde robotisé qu’il possède ; un monde humain, même
  le sien, est refusé (`robots_monde_humain`), un autre propriétaire de monde
  robotisé aussi (`robots_reserves_au_robotron`), un monde d’autrui de même
  (`robots_monde_non_possede`). Les VC transformés vont à une flotte de l’auteur
  en orbite (`construction_source_ou_flotte_invalide`). Aucun point nouveau.
- **Quantités**
  ([NBL-D78](../decisions/robotron.md#nbl-d78--quantités-de-robots-transformés-acceptée-le-13-décembre-2026)) :
  x pair pour VC, VI et VP (x/2), multiple de 12 pour les industries (x/12),
  sinon `robots_quantite_non_multiple`, sans arrondi.
- **Budget, poids et main-d’œuvre**
  ([NBL-D79](../decisions/robotron.md#nbl-d79--budget-main-dœuvre-et-poids-des-ordres-de-robots-acceptée-le-13-décembre-2026)) :
  `C x R` coûte 1 UP par robot sur le budget commun du poids 3, fixé à
  l’ouverture ; les robots construits arrivent au poids 5 (évènement
  `arrivee_robots_construits`) et, comme des émigrants, ne travaillent pas sur
  une mine au tour de leur construction. Les transformations en VC, VI et VP
  (poids 3) puisent dans les robots de l’ouverture sans réduire le budget ;
  `T x R I` (poids 6) puise dans les robots présents après le poids 5.
- **Jamais vidé**
  ([NBL-D80](../decisions/robotron.md#nbl-d80--un-monde-robotisé-nest-jamais-vidé-et-limites-de-r3-revues-acceptée-le-13-décembre-2026)) :
  au moins un robot reste après le poids 3 et après le poids 6
  (`monde_vide_apres_transformation_hors_tranche`), au plus les robots
  disponibles (`robots_insuffisants`). L’ensemble des mondes robotisés reste
  celui de l’instantané ; seuls leurs robots changent, et ils sont publiés avec
  la population au tour suivant, à qui la voit (NBL-D75).
- **Garde du dépôt**
  ([NBL-D81](decisions-des-lots.md#nbl-d81--garde-du-dépôt-étendue-aux-ordres-de-robots-acceptée-le-13-décembre-2026)) :
  l’aperçu (`validate`) vérifie exactement les règles ci-dessus sur les mondes
  et les robots propres ; `combat_guard` compte les VC transformés pour le tir,
  les flottes vidées, le blocage et la capture, les VI et VP transformés comme
  protections, `T x R I` comme industries construites, la population changée
  pour le blocage IV.7, la capture et la main-d’œuvre minière, et `C x R` dans
  le budget bloqué et le stock de MP.
- **Brouillons et formulaires** : les cinq ordres sont proposés au seul
  Robotron qui possède un monde robotisé (`drafts`), avec le libellé
  « Nombre de robots » et, pour les VC, « Flotte en orbite » ; l’aperçu publie
  les conditions (robots de l’ouverture, poids 5 et 6).
- **Pilote et reprise** : aucun champ nouveau ; `Resolution.robots` et les
  populations suivent les ordres, le point de reprise et les anciens points se
  décodent à l’identique.

**Limites de R3 revues** (NBL-D80) : le refus au dépôt d’une émigration vers un
monde vu robotisé lors d’un tour précédent reste exact dans R4 (un monde
robotisé le reste) ; la réserve des mines robotisées industrielles (industries
plus 10) n’est pas relâchée, car les tours sans ordre ne construisent rien,
mais `C x R` permet désormais de la tenir quand on ajoute une industrie.

**Mesures** (code final ; générateurs de R2 et R3 étendus d’ordres de robots
tirés sans filtre, refus compris ; chaque lot accepté résolu seul sur les vrais
rapports publiés puis suivi de trois tours sans ordre ; contrôles à chaque
tour : robots de chaque monde selon les ordres, ensemble robotisé inchangé,
points, populations de l’Empereur, visibilité, rejeu) :

| Générateur | Tirage | Lots acceptés | Levées d’un lot seul hors information cachée |
| --- | --- | --- | --- |
| Recette (`run_fuzz` avec `construction_state`, `construction_orders` et `check_turn`, trois tours sans ordre) | graines 4 à 12, 400 parties | 6 487 (13 979 ordres) | 0 (165 par un monde non observé : 90 `emigration_vers_monde_robotise_hors_tranche`, 37 `blocage_industriel_variable_hors_tranche`, 31 `emigration_et_blocage_hors_tranche`, 4 `interaction_en_trajet_hors_tranche`, 3 `surpopulation_et_mine_hors_tranche`) ; 3 625 tours avec ordres résolus sur 3 799, 5 699 tours sans ordre tous résolus ; 1 518 robots construits, 16 598 transformés |
| Mi-partie (`tests/robotron_mi_partie.py <graine> 150 -1 5 construction`) | graines 11 à 22, 1 800 parties | 35 349 (197 450 ordres) | 0 (601 par un monde non observé ou un trou noir, dont 3 `emigration_vers_monde_robotise_hors_tranche`) ; aucun arrêt d’un tour sans ordre ; 3 166 robots construits, 52 608 transformés |
| Générateur de la revue de R3, étendu des ordres de robots (réel, hors dépôt) | graines 1 à 8, 300 parties | 13 782 (32 353 ordres, dont 3 683 de robots) | 0 (280 par un monde non observé : 145 `emigration_vers_monde_robotise_hors_tranche`, 95 `interaction_en_trajet_hors_tranche`, 28 `blocage_industriel_variable_hors_tranche`, 8 `emigration_et_blocage_hors_tranche`, 4 `surpopulation_et_mine_hors_tranche`) |

Soit 55 618 lots acceptés, aucune incohérence de robots, de points, de
populations ni de visibilité. Taux de refus des ordres de robots par la garde
dans la recette : 10 % pour `C x R`, 14 % pour VI et industries, 17 % pour VP,
19 % pour VC (blocage IV.7 et tirs surtout). Sur R2 et R3, recette (graines 1
et 2), mi-partie, empreinte du lot gelé et point de reprise sont identiques
avant et après le lot.

**Limites** :

- la garde reste prudente : tout ordre de robots sur un monde exposé au blocage
  IV.7 est refusé, même quand le blocage ne changerait pas ; sa sûreté repose
  sur les générateurs ci-dessus, pas sur une preuve ;
- la construction sur un monde humain reste refusée : la robotisation d’un
  monde humain passe par l’attaque de robots (R5) ;
- les levées par information cachée de R3 demeurent (émigration vers un monde
  robotisé non observé, blocage variable) ;
- le refus d’une émigration vers un monde anciennement vu robotisé est gardé
  par R5, par prudence (NBL-D87) ;
- le générateur de la revue de R3 étendu n’est pas versé au dépôt ; la recette
  et la mi-partie le sont.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_robotron_construction.py -v
PYTHONPATH=src:tests python3 tests/robotron_mi_partie.py 11 150 -1 5 construction
```

## R5 — Profil `robotron-attaque/1`

Ce profil optatif reprend R4 (`robotron-construction/1`) et raccorde l’attaque
de robots `F_f T x R` (`attaque_robots`) de § VI.5.1 pp. 31–32 au poids 14.
`robotron_attack_supported` est chaîné sous `robotron_construction_supported`
(vrai pour R4 et R5, donc pour R1 à R5) ; la matrice du profil est celle de R4
plus ce prédicat et l’ordre, et celle des autres profils, coûts compris, est
identique avant et après le lot (contrôle par script sur `main` et sur la
branche, et `ProfileTests` de R1 à R5). L’émigration et le chargement de
robots, la bombe et les tirs sur les populations restent aux lots R6 à R9.

- **Échange**
  ([NBL-D82](../decisions/robotron.md#nbl-d82--échange-entre-robots-et-populations-à-larrondi-inférieur-acceptée-le-13-décembre-2026)) :
  R robots contre P populations humaines : min(P, 4R) populations tuées,
  min(R, ⌊P/4⌋) robots détruits, en une fois ; 10 robots contre 39 populations
  prennent le monde avec 1 robot.
- **Cibles et capture**
  ([NBL-D83](../decisions/robotron.md#nbl-d83--cibles-de-lattaque-et-capture-par-les-robots-acceptée-le-13-décembre-2026)) :
  le monde d’orbite de la flotte, après les déplacements ; s’il reste des
  robots, le Robotron le prend avec ses protections, même sous des vaisseaux en
  guerre (`capture_robots`, dans les captures du rapport) ; contre un monde
  robotisé d’autrui, duel de T07 (égalité : monde vidé et neutre) ; sur son
  monde robotisé, renfort ; sur un monde neutre vide, prise avec tous les
  robots ; sur son propre monde humain, robotisation s’il reste des robots (sinon
  les humains survivants restent humains) ; mines hors tranche
  (`attaque_robots_mine_hors_tranche`).
- **Points**
  ([NBL-D84](../decisions/robotron.md#nbl-d84--deux-points-par-population-humaine-tuée-acceptée-le-13-décembre-2026)) :
  2 par population humaine tuée, motif privé `populations_detruites`, publié à
  chaque tour, même à zéro ; les robots détruits ne comptent pas.
- **Flotte**
  ([NBL-D85](../decisions/robotron.md#nbl-d85--la-flotte-qui-attaque-acceptée-le-13-décembre-2026)) :
  ordre exclusif du Robotron sur sa flotte, x pair, x/2 au plus des VC du poids
  14 (`vc_d_attaque_insuffisants`) ; VC perdus sous le feu pris d’abord sur ceux
  qui se transforment ; flotte jamais vidée
  (`attaque_robots_flotte_videe_hors_tranche`), sans MP
  (`attaque_robots_cargaison_hors_tranche`) ; agression contre le propriétaire
  du monde, qui déclenche son tir conditionnel.
- **Plusieurs attaquants**
  ([NBL-D86](../decisions/robotron.md#nbl-d86--plusieurs-attaquants-autres-classes-et-missionnaire-acceptée-le-13-décembre-2026)) :
  les flottes d’un même joueur s’additionnent ; deux joueurs sur un même monde
  levaient `attaques_robots_concurrentes_hors_tranche` (ordres d’autrui :
  information cachée) ; depuis le lot I, conflit A4 entre les robots lancés
  d’abord, puis les survivants contre les populations
  ([NBL-D201](../decisions/README.md)). La base n’a ni Missionnaire, ni convertis, ni martyrs.
- **Ensemble robotisé, limites et visibilité**
  ([NBL-D87](../decisions/robotron.md#nbl-d87--ensemble-robotisé-variable-limites-de-r3-et-r4-revues-visibilité-acceptée-le-13-décembre-2026)) :
  l’ensemble varie par les seules attaques (le point de reprise le vérifie) ;
  un monde robotisé n’est jamais neutre ; l’émigration vers un monde robotisé
  est refusée au dépôt, même sur une observation ancienne (prudence) ; capture,
  robots et population se voient au
  tour suivant comme une capture ordinaire (NBL-D75), les points restent privés.
- **Garde du dépôt**
  ([NBL-D88](decisions-des-lots.md#nbl-d88--garde-du-dépôt-étendue-à-lattaque-de-robots-acceptée-le-13-décembre-2026)) :
  VC du poids 14 au plus bas (constructions, robots transformés et transferts
  propres comptés, sondages, retraits et touches possibles déduits), flotte
  vidée, cargaison et chargement, blocage IV.7 d’un monde industriel exposé,
  enveloppes en orbite ; toutes les issues (prise, humains restants, monde vidé)
  se résolvent pour toute population au poids 14.
- **Brouillons et formulaires** : « Lancer une attaque de robots » est proposé
  au seul Robotron, pour ses flottes avec des VC en orbite d’un monde vu au tour
  et non minier (`drafts`), avec le libellé « Nombre de robots » ; l’aperçu
  publie les conditions `vc_et_orbite_au_poids_14`,
  `vc_perdus_d_abord_sous_le_feu`,
  `agression_declenchant_les_tirs_conditionnels` et
  `population_au_poids_14_a_verifier`.
- **Pilote et reprise** : aucun champ nouveau ; `Resolution.robots` suit les
  attaques ; les anciens points de reprise de R3 et R4 se décodent à
  l’identique.

**Mesures** (code final ; générateurs de R2, R3 et R4 étendus d’attaques tirées
sans filtre, refus compris, sur les flottes du Robotron et parfois des autres
classes ; chaque lot accepté résolu seul sur les vrais rapports publiés puis
suivi de trois tours sans ordre ; contrôles à chaque tour : ensemble robotisé
selon les évènements, robots des mondes non attaqués selon les ordres, points
des populations tuées et des mondes robotisés, populations de l’Empereur,
robots publiés, captures publiées hors vue, motif chez un autre joueur, rejeu) :

| Générateur | Tirage | Lots acceptés | Levées d’un lot seul hors information cachée |
| --- | --- | --- | --- |
| Recette (`run_fuzz` avec `attack_state`, `attack_orders` et `check_turn`, trois tours sans ordre) | graines 4 à 12, 400 parties | 3 959 (9 459 ordres) | 0 (66 par un monde non observé : 35 `emigration_vers_monde_robotise_hors_tranche`, 23 `blocage_industriel_variable_hors_tranche`, 6 `emigration_et_blocage_hors_tranche`, 1 `interaction_en_trajet_hors_tranche`, 1 `surpopulation_et_mine_hors_tranche`) ; 1 154 attaques résolues, 483 captures, 13 mondes vidés, 176 robotisations de mondes propres, 162 renforts, 6 759 populations tuées ; 5 820 tours sans ordre tous résolus |
| Mi-partie (`tests/robotron_mi_partie.py <graine × 1000> 150 7 4 attaque`) | graines 11 000 à 22 149, 1 800 parties | 23 898 (141 629 ordres, dont 1 838 attaques) | 0 (291 par un monde non observé ou un trou noir : 156 `interaction_en_trajet_hors_tranche`, 95 `traversee_trou_noir_hors_tranche`, 27 `emigration_vers_monde_robotise_hors_tranche`, 11 `surpopulation_et_mine_hors_tranche`, 2 `emigration_trou_noir_hors_tranche`) ; 3 498 attaques résolues, 1 097 captures, 37 mondes vidés ; une partie arrêtée pendant l’amorce par la base sans ordre (`industrie_et_main_d_oeuvre_miniere_hors_tranche`, mine neutre industrielle prise par émigration sans avoir été observée : information cachée, hors robots) |
| Générateur de la revue de R4, étendu des attaques (réel, hors dépôt) | graines 101 à 4 100, 1 626 parties | 11 386 (38 921 ordres) | 0 (116 par un monde non observé : 80 `interaction_en_trajet_hors_tranche`, 30 `blocage_industriel_variable_hors_tranche`, 6 `emigration_vers_monde_robotise_hors_tranche`) ; 758 attaques résolues, 255 captures, 34 mondes vidés ; aucun rejeu différent |

Soit 39 243 lots acceptés, aucune incohérence de robots, de points, de
populations ni de visibilité. Dans la recette, la garde refuse 22 % des
attaques déposées (VC au plus bas, blocage IV.7 surtout) et l’aperçu 23 %
(parité, mines, classe). Les combinaisons de lots lèvent en outre
`attaques_robots_concurrentes_hors_tranche` (24 tours de la recette), que le
dépôt ne peut pas prévoir. Sur R2, R3 et R4, recette (graines 1 et 2),
mi-partie, empreinte du lot gelé et point de reprise sont identiques avant et
après le lot.

**Limites** :

- la garde reste prudente : toute attaque sur un monde industriel exposé au
  blocage IV.7 est refusée, même quand le relevé ne changerait pas ; sa sûreté
  repose sur les générateurs ci-dessus, pas sur une preuve ;
- mines, flottes chargées ou vidées et attaques concurrentes de deux joueurs
  sont hors tranche ; l’émigration de robots (R6), leur chargement (R8), les
  tirs sur les populations (R9) et la bombe (R7) restent à faire ;
- les levées par information cachée de R3 et R4 demeurent ;
- le contrôle du point de reprise vérifie que l’ensemble robotisé ne change que
  sur les mondes attaqués, sans recalculer le sens du changement ;
- l’ancien propriétaire d’un monde pris par les robots ne l’apprend qu’à sa
  prochaine observation, comme pour une capture ordinaire (NBL-D49 ne vaut que
  pour la conversion) ;
- le générateur de la revue de R4 étendu n’est pas versé au dépôt ; la recette
  et la mi-partie le sont.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_robotron_attaque.py -v
PYTHONPATH=src:tests python3 tests/robotron_mi_partie.py 11000 150 7 4 attaque
```

## R6 — Profil `robotron-emigration/1`

Ce profil optatif reprend R5 (`robotron-attaque/1`) et raccorde l’émigration de
robots `M_m E x R M_n` (`emigrer_robots`) de § IV.2 pp. 14–15 au poids 5,
« traitée comme une attaque de robots sur le monde où ils arrivent ».
`robotron_emigration_supported` est chaîné sous `robotron_attack_supported`
(vrai pour R5 et R6, donc pour R1 à R6) ; la matrice du profil est celle de R5
plus ce prédicat et l’ordre, et celle des 92 autres profils est identique avant
et après le lot (contrôle par script sur `main` et sur la branche, et
`ProfileTests` de R1 à R6). Le chargement de robots, la bombe et les tirs sur
les populations restent aux lots R7 à R9.

- **Qui et coût**
  ([NBL-D90](../decisions/robotron.md#nbl-d90--qui-émigre-des-robots-et-à-quel-coût-acceptée-le-13-décembre-2026)) :
  tout propriétaire d’un monde robotisé, quelle que soit sa classe, vers un
  monde voisin ; 1 UP par robot, sur le budget commun du poids 3 ; les robots
  appartiennent au propriétaire du monde de départ. « E x N » depuis un monde
  robotisé devient invalide (`emigration_non_convertis_monde_robotise`) : le
  refus `emigration_de_robots_hors_tranche` de R3 est levé dans ce seul profil.
- **Départ**
  ([NBL-D91](../decisions/robotron.md#nbl-d91--le-monde-de-départ-nest-jamais-vidé-acceptée-le-13-décembre-2026)) :
  les robots partent de ceux restés après le poids 3 ; le monde en garde au
  moins un (`monde_vide_apres_emigration_de_robots_hors_tranche`), les robots
  construits n’arrivant qu’après les départs ; robots arrivés et construits
  sont transformables en industries au poids 6.
- **Arrivées**
  ([NBL-D92](../decisions/robotron.md#nbl-d92--arrivée-sur-un-monde-robotisé-propre-ou-sur-un-monde-neutre-acceptée-le-13-décembre-2026)) :
  sur un monde robotisé du même propriétaire, renfort sans plafond
  (`renfort_robots`) ; sur un monde neutre, échange de NBL-D82 avec ses
  populations au poids 5 et, s’il reste des robots, capture avec protections,
  même sous des vaisseaux en guerre (`capture_robots`) ; sinon le monde reste
  neutre, peuplé ou vide ; un monde neutre vide est pris avec tous les robots.
- **Hors tranche**
  ([NBL-D93](../decisions/robotron.md#nbl-d93--arrivées-hors-tranche-acceptée-le-13-décembre-2026)) :
  son propre monde humain, le monde humain ou robotisé d’un autre joueur, les
  mines (départ ou arrivée), le trou noir, un monde d’arrivée non observé au
  tour (dépôt), robots et populations vers un même monde, plusieurs joueurs vers
  un même monde (`emigrations_robots_concurrentes_hors_tranche`, information
  cachée). Depuis le lot J, sur un monde neutre, les robots de plusieurs joueurs
  s’affrontent d’abord (A4, [NBL-D203](../decisions/README.md)) et les robots attaquent
  toute la population, populations arrivées comprises ([NBL-D204](../decisions/README.md)).
- **Visibilité, travail et points**
  ([NBL-D94](../decisions/robotron.md#nbl-d94--visibilité-travail-et-points-des-robots-émigrés-acceptée-le-13-décembre-2026)) :
  le propriétaire voit le monde d’arrivée au tour suivant, pris ou non
  (`report_scope`) ; la prise se voit comme une capture ordinaire ; les robots
  émigrés ne travaillent pas au tour de leur arrivée (sans effet : budget fixé
  à l’ouverture, mines hors tranche) ; 2 points par population humaine tuée au
  seul Robotron, sous `populations_detruites`, cumulés avec ses attaques.
- **Ensemble robotisé et point de reprise** : un monde neutre entre dans
  l’ensemble par une émigration de robots, et aucun n’en sort par elle ; le
  point de reprise accepte les arrivées des émigrations du lot gelé et refuse
  qu’un monde en sorte hors des mondes attaqués. Les anciens points de reprise
  de R2 à R5 se décodent et se recalculent à l’identique.
- **Garde du dépôt**
  ([NBL-D95](decisions-des-lots.md#nbl-d95--garde-du-dépôt-étendue-à-lémigration-de-robots-acceptée-le-13-décembre-2026)) :
  robots émigrés comptés en dépense (budget, MP, surpopulation), population
  changée au départ et au renfort (blocage IV.7, capture des tours suivants),
  et, vers un monde neutre, refus (`capture_en_orbite_hors_tranche`) dès
  qu’une flotte étrangère est publiée sur l’orbite ou qu’une flotte propre peut
  y être vidée par le lot.
- **Brouillons et formulaires** : sur un monde robotisé possédé, « Émigrer des
  robots » remplace « Émigrer » (`drafts`), avec le libellé « Nombre de
  robots » et le formulaire « Phase 5 · Une unité de production par robot,
  budget partagé » ; l’aperçu publie les conditions `preconditions_au_poids_5`,
  `robots_traites_comme_une_attaque` et `population_au_poids_5_a_verifier`.

**Mesures** (code final ; quatre générateurs étendus d’émigrations de robots
tirées sans filtre, refus compris : bords de budget, tous les robots, au-delà,
destinations neutres, robotisées propres, humaines, d’autrui, minières, non
observées ; chaque lot accepté résolu seul sur les vrais rapports publiés puis
suivi de trois tours sans ordre, ddmin des échecs ; contrôles à chaque tour :
ensemble robotisé selon les évènements, robots des mondes selon les ordres,
monde de départ jamais vidé, arrivée visible au tour suivant, points des
populations tuées, populations, captures publiées hors vue, motif chez un autre
joueur, rejeu) :

| Générateur | Tirage | Lots acceptés | Levées d’un lot seul hors information cachée |
| --- | --- | --- | --- |
| Recette (`run_fuzz` avec `emigration_state`, `emigration_orders` et `check_turn`, trois tours sans ordre) | graines 4 à 30, 400 parties | 25 802 (49 039 ordres ; 3 558 lots avec 4 123 émigrations de robots) | 0 (304 par un monde non observé : 162 `emigration_vers_monde_robotise_hors_tranche`, 92 `blocage_industriel_variable_hors_tranche`, 31 `emigration_et_blocage_hors_tranche`, 11 `interaction_en_trajet_hors_tranche`, 5 `surpopulation_et_mine_hors_tranche`, 2 `surpopulation_a_l_arrivee`, 1 `neutralisation_miniere_hors_tranche` ; 9 de ces lots portent une émigration de robots) ; 4 043 émigrations de robots résolues, 1 294 captures, 2 265 renforts, 25 mondes neutres vidés, 7 021 populations tuées par émigration ; 28 028 tours sans ordre tous résolus |
| Mi-partie (`tests/robotron_mi_partie.py <graine × 1000> 150 7 4 emigration`) | graines 11 000 à 15 149, 750 parties | 9 992 (59 148 ordres, dont 136 émigrations de robots) | 0 (119 par un monde non observé ou un trou noir : 67 `interaction_en_trajet_hors_tranche`, 48 `traversee_trou_noir_hors_tranche`, 2 `emigration_trou_noir_hors_tranche`, 1 `surpopulation_et_mine_hors_tranche`, 1 `blocage_industriel_variable_hors_tranche`) ; 380 émigrations de robots résolues, 205 captures, 132 renforts ; aucune partie arrêtée |
| Générateur de la revue de R4 étendu de R5 puis de R6 (réel, hors dépôt) | graines 0 à 2 499, 2 500 parties | 27 958 (107 511 ordres) | 0 (289 par un monde non observé : 212 `interaction_en_trajet_hors_tranche`, 67 `blocage_industriel_variable_hors_tranche`, 10 `emigration_vers_monde_robotise_hors_tranche`) ; 632 émigrations de robots résolues seules, 90 captures, 530 renforts ; aucun rejeu différent |
| Arènes de la revue de R5 étendues de R6 (réel, hors dépôt) | graines 60 à 2 059, 1 964 parties | 14 759 (1 048 émigrations de robots) | 0 (13 par un monde non observé : 9 `blocage_industriel_variable_hors_tranche`, 4 `emigration_vers_monde_robotise_hors_tranche`) ; émigration puis attaque du même monde au même tour comprise ; aucun rejeu différent |

Soit 78 511 lots acceptés, aucune incohérence de robots, de points, de
populations ni de visibilité. Dans la recette, sur 51 208 émigrations de robots
déposées, l’aperçu en refuse 81 % (budget, monde non observé, mines, monde
vidé, destinations hors tranche) et la garde 7 % (blocage IV.7, flotte
étrangère sur un neutre). Les combinaisons de lots lèvent en outre
`emigrations_robots_concurrentes_hors_tranche` (5 tours de la recette) et
`attaques_robots_concurrentes_hors_tranche`, que le dépôt ne peut pas prévoir.
Sur R2, R3, R4 et R5, recette (graines 1 et 2), mi-partie, empreinte des
résolutions des modules de tests de R4, R5 et M7 et points de reprise de R2 à
R5 (246 résolutions décodées et recalculées) sont identiques avant et après le
lot.

**Limites** :

- la garde reste prudente : toute émigration de robots vers un monde neutre
  sous une flotte étrangère publiée est refusée, si bien que la prise « même
  si d’autres joueurs ont des vaisseaux en guerre », résolue par le moteur, ne
  passe le dépôt que sous des flottes propres ; sa sûreté repose sur les
  générateurs ci-dessus, pas sur une preuve ;
- arrivées sur un monde humain (propre ou d’autrui), sur un monde robotisé
  d’autrui, sur une mine ou un trou noir, mélange avec des émigrants humains et
  émigrations concurrentes sont hors tranche (NBL-D93) ;
- un monde pris au poids 5 n’est pas « immédiatement disponible pour les ordres
  qui suivent » (§ VIII.1 p. 46) : ses ordres, déposés avant la prise, sont
  refusés ;
- le chargement de robots (R8), les tirs sur les populations (R9) et la bombe
  (R7) restent à faire ; les levées par information cachée de R3 à R5
  demeurent ;
- les deux générateurs des revues étendus ne sont pas versés au dépôt ; la
  recette et la mi-partie le sont.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_robotron_emigration.py -v
PYTHONPATH=src:tests python3 tests/robotron_mi_partie.py 11000 150 7 4 emigration
```

## R7 — Profil `robotron-bombe/1`

Ce profil optatif reprend R6 (`robotron-emigration/1`) et raccorde la Bombe de
§ VII.1.4 p. 39 : `F_f C BOMBE` (`construire_bombe`, poids 15, non exclusif) et
`F_f L BOMBE` (`larguer_bombe`, poids 14, exclusif). « Tout le monde peut la
fabriquer et l’utiliser » : toute classe admise (Empereur, Antiquaire,
Robotron) construit et largue. `robotron_bomb_supported` est chaîné sous
`robotron_emigration_supported` (vrai pour R6 et R7, donc pour R1 à R7) ; la
matrice du profil est celle de R6 plus ce prédicat et les deux ordres, et celle
des 94 autres profils est identique avant et après le lot (contrôle par script
sur `main` et sur la branche, et `ProfileTests` de R1 à R7). Le chargement de
robots et les tirs sur les populations restent aux lots R8 et R9.

- **Registre** : `BombLedger` (`Snapshot.bombs`, `Resolution.bombs`, profil
  R7 seulement, exigé même vide) nomme les flottes porteuses (`F#`, une bombe
  au plus par flotte, quel que soit son propriétaire) et les mondes bombés
  (`M#`) ; `check_bombs` en vérifie les invariants ; `bombes_hors_tranche`
  ailleurs.
- **Construction**
  ([NBL-D96](../decisions/robotron.md#nbl-d96--construction-de-la-bombe-acceptée-le-13-décembre-2026)) :
  25 VC du poids 15, après les combats ; sans effet avec moins
  (`vc_insuffisants_au_poids_15`) ; une seule bombe par flotte
  (`bombe_deja_transportee`, sauf largage au même tour) ; flotte vidée ou
  cargaison en excès hors tranche ; une bombe construite ne se largue qu’à un
  tour suivant (`bombe_absente`).
- **Largage**
  ([NBL-D97](../decisions/robotron.md#nbl-d97--largage-de-la-bombe-acceptée-le-13-décembre-2026)) :
  sur le monde d’orbite, après les tirs du poids 14, même par une flotte vide
  ou sous le feu ; pas une agression (le tir conditionnel ne se déclenche
  pas) ; la bombe suit la flotte, prise comprise (D15).
- **Effets**
  ([NBL-D98](../decisions/robotron.md#nbl-d98--effets-de-la-bombe-sur-le-monde-acceptée-le-13-décembre-2026)) :
  population (robots compris), industries, VI, VP, MP et plafond à 0, monde
  neutre, marqué pour toujours, retiré de l’ensemble robotisé ; flottes en
  orbite intactes ; le monde reste ordinaire et se recolonise.
- **Points**
  ([NBL-D99](../decisions/robotron.md#nbl-d99--points-de-la-bombe-acceptée-le-13-décembre-2026)) :
  Robotron +200 par bombe (`bombes_larguees`, publié à chaque tour), plus 2 par
  population humaine (`populations_detruites`), par industrie (nouveau motif
  `industries_detruites`) et par VI ou VP (`vaisseaux_detruits`) détruits ;
  rien pour les robots ; autres classes −100 par bombe (`bombes_larguees`,
  publié s’il n’est pas nul) et −1 par population humaine que leur bombe
  détruit (`populations_detruites`, négatif, publié s’il n’est pas nul ;
  § VI.1 et § VI.3, lecture active) ; plusieurs bombes d’un joueur sur un
  monde : chacune compte, la destruction une fois.
- **Visibilité**
  ([NBL-D100](../decisions/robotron.md#nbl-d100--qui-voit-la-bombe-acceptée-le-13-décembre-2026)) :
  `OwnBombFleet`, `BombDetailedFleet`, `BombTotalFleet` à qui voit la flotte ;
  `BombedWorldIntel` à qui voit le monde au tour ; l’ancien propriétaire sans
  flotte sur place cesse de voir le monde et l’apprend à sa prochaine
  observation ; évènements non publiés, motifs privés. Le rapport HTML porte
  « Monde bombé » et « Transporte la bombe ».
- **Hors tranche**
  ([NBL-D101](decisions-des-lots.md#nbl-d101--bombe-hors-tranche-acceptée-le-13-décembre-2026)) :
  mines (`bombe_mine_hors_tranche`), bombe et attaque de robots sur un même
  monde (`bombe_et_attaque_robots_hors_tranche`), bombes de plusieurs joueurs
  sur un même monde (`bombes_concurrentes_hors_tranche`, information cachée) ;
  construction vidée par des tirs adverses (`bombe_flotte_videe_hors_tranche`,
  information cachée).
  L’exception du Missionnaire en Jihad (NBL-D66) reste hors tranche : la
  classe n’est pas admise.
- **Point de reprise et ouverture** : le registre suit le lot gelé (flottes
  porteuses moins celles qui larguent, plus les constructions appliquées ;
  mondes bombés plus les orbites des largages), sinon le point de reprise est
  refusé ; `GameTurns.open` refuse un registre absent, différent du résultat
  (`bombes_differentes_du_resultat`) ou des rapports publiés. Le champ `bombs`
  est omis quand il vaut `None` : les points de reprise de R2 à R6 sont
  inchangés.
- **Garde du dépôt**
  ([NBL-D102](decisions-des-lots.md#nbl-d102--garde-du-dépôt-étendue-à-la-bombe-acceptée-le-13-décembre-2026)) :
  largage sur un monde industriel exposé au blocage IV.7, ou sur un monde où
  resteraient une enveloppe vide et une flotte armée ; construction avec moins
  de 25 VC connus au poids 15, flotte vidée, cargaison, VC changés sur un monde
  exposé ; une flotte propre déjà vide avec un ordre de départ reste comptée
  sur son orbite (`flotte_vide`) ; transfert vers les protections d’un monde
  neutre vu au tour, ou d’autrui que l’ouverture peut vider, sans émigrant du
  lot refusé
  (`protection_de_monde_neutre_hors_tranche`, aussi dans R2 à R6, correction
  sur place sans changement de résolution).
- **Brouillons et formulaires** : « Construire la bombe » pour une flotte non
  porteuse d’au moins 25 VC publiés qui garde un vaisseau, « Larguer la
  bombe » pour une flotte porteuse en orbite d’un monde vu au tour, hors
  mine ; formulaires sans quantité, avec la phase et l’effet ; l’aperçu publie `bombe_larguee_meme_flotte_vide`,
  `monde_rase_et_neutre_au_poids_14`, `points_ou_penalite_de_bombe`,
  `vc_au_poids_15` et `flotte_garde_un_vaisseau`.

**Mesures** (code final ; cinq générateurs étendus de bombes tirées sans
filtre, refus compris : porteuses et flottes de 20 à 35 VC au départ, largages
avec ou sans retrait des ordres exclusifs, largages sans bombe, constructions
au bord de 25 VC, sans VT, en double, sur une flotte porteuse ; chaque lot
accepté résolu seul sur les vrais rapports publiés puis suivi de trois tours
sans ordre, ddmin des échecs ; contrôles à chaque tour : mondes rasés, registre
selon les évènements, VC des constructions, points de la bombe, rapports
publiés selon le registre, aucun évènement publié, motifs, rejeu ; sans bombe
larguée au tour, contrôles de R6) :

| Générateur | Tirage | Lots acceptés | Levées d’un lot seul hors information cachée |
| --- | --- | --- | --- |
| Recette (`run_fuzz` avec `bomb_state`, `bomb_orders` et `check_turn`, trois tours sans ordre) | graines 1 à 12, 800 parties chacune | 26 168 (45 154 ordres ; 18 239 largages et 23 950 constructions acceptés au dépôt) | 0 (168 par un monde non observé : 99 `emigration_vers_monde_robotise_hors_tranche`, 34 `blocage_industriel_variable_hors_tranche`, 22 `emigration_et_blocage_hors_tranche`, 9 `interaction_en_trajet_hors_tranche`, 2 `surpopulation_a_l_arrivee`, 2 `surpopulation_et_mine_hors_tranche`, 1 `neutralisation_miniere_hors_tranche`, aucun lié à la bombe) ; 7 392 bombes larguées sur 7 138 mondes, 6 778 construites ; 24 389 tours sans ordre tous résolus |
| Mi-partie (`tests/robotron_mi_partie.py <graine × 1000> 150 7 4 bombe`) | graines 11 000 à 14 149, 600 parties | 7 348 (48 760 ordres ; 796 largages et 1 010 constructions) | 0 (102 par un monde non observé ou un trou noir : 60 `interaction_en_trajet_hors_tranche`, 38 `traversee_trou_noir_hors_tranche`, 2 `emigration_trou_noir_hors_tranche`, 1 `surpopulation_et_mine_hors_tranche`, 1 `emigration_vers_monde_robotise_hors_tranche`) ; 1 061 bombes larguées, 2 373 construites ; aucune partie arrêtée |
| Générateur indépendant de la revue de R6 étendu de R7 (réel, hors dépôt) | graines 1 et 2, 2 000 parties | 13 321 | 0 (755 que le générateur classe en information cachée, code de sa liste ou monde non observé : lots réduits par ddmin à un `MOVE` ou un `EMIGRATE`, aucun ordre de bombe) ; 2 292 bombes larguées, 2 000 construites ; flottes en orbite d’un monde bombé jamais endommagées (comparaison au poids 14 sans les largages) ; contrefactuel de visibilité : aucun rapport d’un joueur sans flotte ni émigrant sur le monde bombé ne change, sauf celui de l’ancien propriétaire (145, NBL-D100) |
| Générateur de la revue de R4 étendu de R5, R6 puis R7 (réel, hors dépôt) | graines 0 à 1 199, 1 200 parties | 13 578 (53 695 ordres) | 0 (110 par un monde non observé : 79 `interaction_en_trajet_hors_tranche`, 28 `blocage_industriel_variable_hors_tranche`, 3 `emigration_vers_monde_robotise_hors_tranche`) ; 2 487 bombes larguées, 1 992 construites |
| Arènes de la revue de R5 étendues de R6 puis R7 (réel, hors dépôt) | graines 60 à 1 259, 1 178 parties | 9 727 | 0 (5 par un monde non observé) ; 3 126 bombes larguées, 1 993 construites ; aucun rejeu différent |

Soit 70 142 lots acceptés, aucune incohérence de registre, de monde rasé, de
VC, de points ni de visibilité. Les contrôles de robots propres aux deux
derniers générateurs (écrits pour R5 et R6) ne connaissent pas la bombe et
signalent les mondes robotisés bombés ; sans largage (mêmes générateurs,
20 parties chacun), ils sont à zéro. Dans la recette, l’aperçu refuse 39 % des
largages déposés (mines, bombe absente, attaque de robots au même monde) et
25 % des constructions (bombe déjà portée, constructions multiples), la garde
28 % de chacun (blocage IV.7 surtout, puis enveloppes, VC du poids 15,
cargaison). Les combinaisons de lots lèvent en outre
`bombes_concurrentes_hors_tranche`, `bombe_et_attaque_robots_hors_tranche` et
`bombe_flotte_videe_hors_tranche` (tirs d’un autre joueur sur une flotte qui
construit), que le dépôt ne peut pas prévoir. Sur R2 à R6 et M7, recette
(graines 1 et 2, 40 parties par lot), mi-partie (cinq modes, 6 parties),
empreinte des résolutions des modules de tests de R1 à R6 et M7 et points de
reprise de R2 à R6 (6 fabriqués sous `main`, 4 de la revue de R6) sont
identiques avant et après le lot.

**Correctifs de revue** (enveloppe déjà vide avec un ordre de départ, points
des populations détruites par la bombe d’une autre classe, transfert vers les
protections d’un monde neutre, choix « Construire la bombe ») : générateur de
la revue de R7 (`gen_bombe.py`, réel, dépôt compris), graines 71 à 74, 1 500
parties chacune : 21 803 lots acceptés, 6 069 largages, 5 839 constructions
appliquées, 0 levée d’un lot seul hors information cachée (259 par un monde non
observé : 128 `emigration_vers_monde_robotise_hors_tranche`, 88
`blocage_industriel_variable_hors_tranche`, 29
`emigration_et_blocage_hors_tranche`, 14 `surpopulation_et_mine_hors_tranche`),
aucune incohérence ; avant correctifs, la revue relevait le lot bloquant de
l’enveloppe vide « déplacée » et 353 et 366 transferts vers un monde neutre
levés seuls (graines 21 et 22). Recette, graines 1 à 4, 400 parties chacune : 4 481 lots
acceptés, 0 levée d’un lot seul hors information cachée, aucune incohérence
(points des autres classes compris). Recettes de R2, R4, R5 et R6 (graine 1,
150 parties) identiques avant et après ; matrice des 94 autres profils
inchangée.

**Limites** :

- la garde reste prudente : toute bombe ou construction qui touche un monde
  industriel exposé au blocage IV.7 est refusée, même si le relevé ne
  changerait pas ; sa sûreté repose sur les générateurs ci-dessus, pas sur une
  preuve ;
- mines, bombes de plusieurs joueurs et bombe avec attaque de robots sur un
  même monde sont hors tranche (NBL-D101) ; l’exception du Jihad (NBL-D66),
  le pillage (« vierge de pillage ») et les trésors (« Seuls les éventuels
  trésors […] restent ») restent hors de la chaîne ;
- la notation `* B` de la flotte qui a largué n’est pas publiée, faute
  d’ordres des flottes vues dans les rapports ;
- le chargement de robots (R8) et les tirs sur les populations (R9) restent à
  faire ; les levées par information cachée de R3 à R6 demeurent ;
- les trois générateurs des revues étendus (`/tmp/r7/gen7.py`,
  `/tmp/r7/wrap_r6.py`) ne sont pas versés au dépôt ; la recette et la
  mi-partie le sont.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_robotron_bombe.py -v
PYTHONPATH=src:tests python3 tests/robotron_mi_partie.py 11000 150 7 4 bombe
```

## R8 — Profil `robotron-cargaison/1`

Robots transportés : « F_f C (x) R » et « F_f D (x) R » (R02 § V.3 pp. 23–24, § VIII.1 pp. 46–47), sur
`cargaison-populations/3` (lots C1 à C4 du [plan de la cargaison](cargaison-populations.md), eux-mêmes sur R7).
Décisions [NBL-D136 à NBL-D141](../decisions/robotron.md#nbl-d136--lot-r8--nouveau-profil-robotron-cargaison1-et-robots-à-bord-acceptée-le-14-décembre-2026),
corrigées après revue par [NBL-D142 à NBL-D144](../decisions/robotron.md#nbl-d142--points-des-humains-tués-par-des-robots-déchargés-hors-robotron-acceptée-le-14-décembre-2026).

- **Profil** (NBL-D136) : `ROBOT_CARGO_PROFILE`, prédicats `robotron_robot_cargo_supported` (maillon) et
  `robot_cargo_supported` (mécanique) ; actions `charger_robots` (poids 13) et `decharger_robots` (poids 5) ;
  registre `robot_cargo` (`RobotCargo(fleet, count)`) dans l’instantané et le résultat, `None` ailleurs et omis de
  l’empreinte du lot gelé et du point de reprise. Matrice des 99 profils existants inchangée.
- **Place et rapport** : MP + N + R ≤ place ; une flotte qui porte des robots est publiée à son seul propriétaire
  (`OwnRobotFleet`, « + n robots » dans le rapport HTML) ; aucun évènement de cargaison de robots n’est publié.
- **« C x R »** (NBL-D137) : son monde robotisé au poids 13, toute classe, après les MP et les non-convertis ;
  min(x, place) ; un robot reste. Refus : `possession_au_poids_13_requise`, `aucun_robot_sur_monde_humain`,
  `aucun_robot_chargeable`.
- **« D x R »** (NBL-D138) : propriétaire, déclarant « DP » ou monde neutre vide, lu au poids 5 ; robots comptés
  comme des robots émigrés (R6) et traités comme une attaque (R5, code partagé `_robot_assault`) : renfort ; prise
  d’un monde vide ; sur un monde humain, 1 robot contre 4 populations (son propre monde devient robotisé :
  `robotisation_par_dechargement`) ; robots contre robots sur le monde robotisé d’un déclarant ; monde vidé
  neutre (`monde_vide_apres_dechargement_de_robots`). Pas de limite d’arrivée. 2 points par humain tué au
  Robotron ; −1 par humain tué à l’Empereur et à l’Antiquaire (NBL-D142, § VI.1 et § VI.3) ; les robots seulement
  émigrés gardent NBL-D94 ; autres classes hors tranche (absentes du profil).
- **Combat** (NBL-D139) : robots dans la défense ; MP perdues d’abord, puis N et R au prorata (demi-unité aux N,
  `perte_r_combat`) ; aucun point pour un robot détruit.
- **Hors tranche** (NBL-D140) : humains et robots vers un même monde, robots de deux joueurs vers un même monde,
  mines, « D x N » sur un monde robotisé ; au dépôt, monde d’arrivée non observé et son propre monde humain qu’un
  échange exact de 4 populations par robot viderait (refus prudent : la résolution, elle, rend le monde neutre sans
  lever).
- **Monde disputé** (NBL-D144) : un « D x R » chez autrui peut toujours, au pire cas, prendre ou vider le monde ;
  au dépôt, le tir sur ses protections et les VC transférés vers ses VP ou ses VI par l’auteur au même tour sont
  refusés (`ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche`) ; condition
  `monde_d_autrui_pris_ou_vide_au_poids_5` sur le « D x R », `possession_apres_dechargement_de_robots_a_verifier`
  sur les chargements, MP, attaque de robots et bombe de l’auteur sur ce monde.
- **Reprise** (NBL-D141, NBL-D143) : décodage strict, registre, partage des pertes, joueur des pertes et motif
  `populations_detruites` recalculés ; droits de « C x R » et « D x R » (orbite, possession, « DP », monde vacant,
  robotisation, population du monde chargé) et populations tuées recalculées du conflit (1 robot pour 4
  populations, aucune contre des robots).

Exemples (tests `tests/test_robotron_cargaison.py`) : FM (M, 4 VC) sur M0 (10 robots) charge 3 robots : M0 en garde
7. FM décharge 4 robots sur J0 (J, 10 habitants) avec « DP : M » de J : 10 humains tués, 10 // 4 = 2 robots tombent,
J0 passe à M, robotisé, avec 2 robots ; M marque 20 points de populations détruites (et 20 par monde robotisé) ; un
Empereur à sa place perdrait 10 points (NBL-D142). Avec
1 robot : 4 humains tués, le robot tombe, J0 reste humain à J. Sur P0 (P, 10 robots, « DP : M ») :
4 robots contre 10, P garde 6 ; 10 contre 10 : P0 vidé, neutre. FM (4 VC + 13 VT, CAR 2 ; 2 MP, 4 N, 4 R) visée par
18 VC d’ATT 4 : 2 MP, 1 N et 1 R perdus ; 2 points au Robotron qui tire, rien pour le robot.

### Mesures du lot R8

**Matrice** (`/tmp/r8dev/matrix.py`) : les 99 profils de `main` (c7d7fce), 180 cases chacun, identiques ; les quatre
colonnes nouvelles (`robot_cargo_supported`, `robotron_robot_cargo_supported`, `action:charger_robots`,
`action:decharger_robots`) ne sont vraies que pour `robotron-cargaison/1`, égal à `cargaison-populations/3` plus ces
quatre cases.

**NBL-D70, recette** (`r2.run_fuzz` avec `robot_state`, `robot_orders`, `check_turn` et `foreign_info` de
`tests/test_robotron_cargaison.py` : dépôt `GameTurns.submit` sur le rapport publié, trois tours avec ordres puis
deux sans ; chaque lot accepté rejoué seul puis suivi de trois tours sans ordre), graines 1 à 8, 800 parties
chacune : 6 400 parties (100 départs écartés, la base y levant sans ordre), 32 802 lots acceptés (100 492 ordres) ;
2 373 chargements et 3 335 déchargements de robots résolus (1 024 sur un monde neutre vide, 396 chez un déclarant),
1 366 robots perdus au combat, 9 mondes vidés par déchargement. Levées d’un lot seul : **0** hors monde non
observé ; 103 par un monde non observé (90 `emigration_vers_monde_robotise_hors_tranche`, 8
`interaction_en_trajet_hors_tranche`, 5 `surpopulation_et_mine_hors_tranche`), toutes levées aussi par
`cargaison-populations/3` sur le même instantané sans robots à bord ni ordres de robots ; 0 par information
cachée ; aucun tour sans ordre arrêté. Lots combinés de plusieurs joueurs : seulement des limites d’information
cachée (`bombes_concurrentes_hors_tranche` 223, `emigration_robots_et_populations_hors_tranche` 186,
`emigration_vers_monde_robotise_hors_tranche` 88, `bombe_et_attaque_robots_hors_tranche` 52,
`emigrations_robots_concurrentes_hors_tranche` 51, `surpopulation_a_l_arrivee` 44, et moins de 10 chacun pour
`interaction_en_trajet`, `combat_flotte_detruite`, `attaques_robots_concurrentes`, `surpopulation_et_mine`,
`fuite_combat`, `combat_flotte_vide`, `repartition_protections_mixtes`, `bombe_flotte_videe`). Contrôles R8 et C1 à
C4 (registres, partage, ensemble robotisé, place, points, fuites, rejeu) : 0 incohérence. Refus au dépôt : 9 706
« D x R » acceptés sur 29 495 tirés, 6 000 « C x R » sur 22 101 (le générateur tire volontairement hors tranche ;
aucun refus de garde sur ces ordres) ; tous ordres : 242 947 acceptés sur 513 165. Refus R8 les plus fréquents :
`emigration_robots_et_populations_hors_tranche` 6 571, `aucun_robot_a_decharger` 3 671,
`cargaison_robots_insuffisante` 2 651, `aucun_robot_sur_monde_humain` 801,
`monde_vide_apres_dechargement_de_robots_hors_tranche` 50.

**NBL-D70, mi-partie** (`tests/robotron_mi_partie.py <graine> 100 -1 5 robotron-cargaison`, départ réel, 5 à 10
tours d’amorce scriptés puis 5 tours d’ordres tirés du seul rapport publié), graines 11 à 14 : 400 parties, 5 936
lots acceptés (49 448 ordres, dont 911 « C x R » et 489 « D x R ») ; 1 958 chargements et 1 565 déchargements de
robots résolus (212 prises d’un monde vide) ; 0 levée d’un lot seul hors monde non observé (65 : 33
`interaction_en_trajet_hors_tranche`, 30 `traversee_trou_noir_hors_tranche`, 2 `surpopulation_et_mine_hors_tranche`),
aucune partie arrêtée, aucun rejeu différent.

**Différentiel contre `main` (c7d7fce)** : `tests/parite_fuzz.py 300 --traces` (moteur de `main` et de la branche,
3 600 galaxies, 10 558 tours résolus) : traces identiques octet pour octet ; trace des dépôts (`GameTurns.submit`,
`knowledge.validate`) et des résolutions (`resolve_turn`, empreinte du résultat sans `robot_cargo=None`) des
modules de test de `cargaison-populations/1` à `/3`, R1 à R7, M7 et `missionnaire-cargaison/1` (12 modules, 294
tests tracés : 60 070 résolutions, 38 920 dépôts, 38 943 validations ; `/tmp/r8dev/diff_trace.py`) : identiques.

### Corrections après revue (NBL-D142 à NBL-D144)

Revue indépendante (avis défavorable) : trois défauts, corrigés par un commit de suite.

- **NBL-D70** (NBL-D144) : recherche systématique `/tmp/r8dev/famille.py` (chaque action du profil, tous sujets et
  cibles, ajoutée à un « D x R » qui perd, vide ou prend un monde robotisé ou humain d’autrui, son propre monde
  humain, un monde neutre vide ; auteur Robotron ou Empereur ; flottes porteuses de bombe, de MP et de non-convertis
  en orbite) : 64 combinaisons acceptées qui levaient (68 avec les flottes porteuses), toutes du tir sur les
  protections et des VC vers les VP ou les VI ; 0 après. Fuzz du réviseur (`fz.py`, 12 séries de 300 parties :
  graines 11 à 16, 21 et 22 en ordres plausibles, 41 à 44 en quantités ciblées) : avant, 42 067 lots acceptés et
  23 levées d’un lot seul propres au lot (16 `protection_de_monde_neutre_hors_tranche`, 7
  `protections_non_admissibles_au_poids_14`) ; après, 41 882 lots acceptés et **0** (restent 340 par un monde non
  observé et 3 levées de la base, `repartition_protections_mixtes_hors_tranche`). Refus des « D x R » plausibles :
  11,75 % (2 133 sur 18 160) avant, 11,61 % (2 123 sur 18 280) après, mêmes codes
  (`emigration_robots_et_populations_hors_tranche`, `monde_vide_apres_dechargement_de_robots_hors_tranche`) : le
  nouveau refus porte sur les autres ordres de l’auteur (de 157 à 202 par série de 300 parties, contre 1 500 à
  1 800 « D x R » chez autrui conditionnés) ; « C x R » plausibles : 0 refus avant comme après. Recette
  (`/tmp/r8dev/measure.py`, graines 1 et 2, 400 parties chacune) et mi-partie (graine 11, 100 parties) : 0 levée
  d’un lot seul hors monde non observé.
- **Reprise** (NBL-D143) : contrefaçons du réviseur (`forge.py`, rejouées sur un point de reprise produit par le
  code corrigé) : les 8 contrefaçons de robots acceptées (chargement inventé, sur le monde d’autrui ou sans cible ;
  déchargement inventé, sans « DP » ; populations tuées inventées avec leur motif) sont toutes refusées ; reprises
  du fuzz identiques octet pour octet (622 sur 622).
- **Points** (NBL-D142) : un Empereur dont 4 robots déchargés tuent 10 humains perd 10 points (0 avant).
- **Profils existants** : matrice des 99 profils de `main` identique ; traces de dépôt et de résolution des 12 modules
  de test de C1 à C5, R1 à R7 et M7 identiques à `main` (294 tests, 137 933 entrées) ; `tests/parite_fuzz.py 300
  --traces` : 3 600 galaxies, 10 558 tours, identiques.

### Limites du lot R8

- Les contrôles de C1 à C4 qui ignorent les robots à bord (place en N seuls, robots des mondes sans « C x R » ni
  « D x R ») sont comptés à part sur les tours qui portent des robots ; le lot R8 les remplace par ses propres
  contrôles (registre recalculé, partage, ensemble robotisé, robots chargés), sans refaire le suivi complet des
  robots de chaque monde de R6.
- Humains et robots vers un même monde, robots de deux joueurs vers un même monde (résolus sur un monde neutre
  depuis le lot J, NBL-D203, NBL-D204), mines et « D x N » sur un monde robotisé restent hors tranche ; les tirs sur les populations et la destruction des robots d’un monde restent au
  lot R9.
- Les déchargements d’autrui restent une information cachée (cargaison non publiée) : un lot combiné peut lever
  `emigrations_robots_concurrentes_hors_tranche` ou `emigration_robots_et_populations_hors_tranche`.
- Ni piratage, ni cadeau d’une flotte chargée de robots (hors de la chaîne du Robotron).
- Les robots seulement émigrés d’un Empereur ou d’un Antiquaire ne coûtaient rien (NBL-D94), ses robots déchargés
  1 point par humain tué (NBL-D142). *Réglé par le lot Q* (NBL-D219) : −1 par humain tué dans les deux cas, dès
  `robotron-emigration/1`.
- Le refus de l’égalité exacte sur son propre monde humain (NBL-D140) est prudent : la résolution rend le monde
  neutre sans lever.
- Le refus NBL-D144 couvre aussi les « D x R » dont la prise est certaine (4 R > population visible, ou R > robots
  visibles) : environ deux tiers des refus de VC→VP/VI mesurés en revue de contrôle sont évitables ; resserrement
  possible plus tard, sans risque pour NBL-D70.
- Un « D x R » d’autrui qui laisse moins de robots que les « T x R I » du propriétaire ne fait plus lever la
  résolution : ces ordres sont sans effet (`robots_insuffisants_au_poids_6`, NBL-D154). Un monde pris au poids 5 qui
  garde assez de robots voyait encore le « T x R I » de l’ancien propriétaire s’appliquer à ses robots. *Réglé par le
  lot Q* (NBL-D221) : l’ordre est sans effet, `possession_requise`. Le « T x VI I » (poids 7) et le « C x I » (poids 6)
  de l’ancien propriétaire ne sont toujours pas contrôlés sur la possession (limite).
- Un lot combiné du propriétaire et d’un déchargeur peut encore lever, avec un motif d’information cachée,
  `emigrations_robots_concurrentes_hors_tranche` (le propriétaire décharge aussi ses robots) ou
  `protection_de_monde_neutre_hors_tranche` (ses VC vers les VP ou VI d’un monde vidé à égalité).
- Le point de reprise contrôle les droits et recalcule les tués ; depuis le lot « Reprise croisée », chaque
  évènement de chargement ou de déchargement est relié à un ordre du lot gelé (même flotte, même auteur, quantité
  bornée par celle demandée, NBL-D187), au monde d’orbite de la flotte et, pour les humains, à un monde non
  robotisé (NBL-D189). Reste : un ordre refusé par le moteur peut encore porter un évènement contrefait.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_robotron_cargaison.py -v
PYTHONPATH=src:tests python3 tests/robotron_mi_partie.py 11 100 -1 5 robotron-cargaison
```

## R9 — Profil `robotron-tirs/1`

Tirs d’une flotte sur les populations (« F_f * P ») et les industries (« F_f * I ») de son monde d’orbite, sur
`robotron-cargaison/1` (R8). Sources : R02 § VII.1.1 p. 36 (cibles : « Les populations (sans distinction de
convertis et de non-convertis) Les VP seront détruits avant les populations. Une population est équivalente à un
vaisseau au niveau des dommages » ; « Les industries du monde. Les VI seront détruits avant les industries »),
§ VII.1.2 p. 37 (résolution), § VII.1.3 p. 39 (agression), § VII.4 p. 44 (« Un monde sans population est toujours
neutre » ; un monde robotisé se prend en détruisant ses robots « en tirant sur les populations »), § VI.5 p. 31
(Robotron : 2 points par population, industrie et vaisseau détruits), § VI.1 p. 27 et § VI.3 p. 28 (−1 par
population détruite), § VIII.1 p. 47 (poids 14). Décisions
[NBL-D145 à NBL-D153](../decisions/robotron.md#nbl-d145--lot-r9--nouveau-profil-robotron-tirs1--f_f--p--et--f_f--i--acceptée-le-14-décembre-2026).

- **Profil** (NBL-D145) : `WORLD_FIRE_PROFILE`, prédicats `robotron_world_fire_supported` (maillon) et
  `world_fire_supported` (mécanique) ; actions `tir_populations` et `tir_industries` (poids 14, exclusives, sans
  cible ni quantité), toute classe admise. Planification dans `src/nebula/_world_fire_turn.py`, partagée par la
  résolution et le point de reprise.
- **Calcul** (NBL-D146, NBL-D147) : la cible est une force de VC du propriétaire (DEF du propriétaire) de VP +
  populations ou VI + industries ; pertes d’abord sur les VP (VI). Même chemin que le tir sur les protections
  (`resolve_exchange`, `resolve_concentrated` pour plusieurs tireurs, D11 ; parts `split_grouped_loss`, NBL-D60).
  Calculé avant les tirs de flotte et les déplacements du poids 14 ; l’attaque de robots (R5) et la bombe (R7)
  viennent après, sur le monde touché.
- **Admission** (NBL-D148) : au dépôt, flotte propre non vide en orbite d’un monde vu au tour et possédé par un autre
  joueur ; à la résolution, monde devenu neutre ou à l’auteur avant le poids 14, ou flotte vide : sans effet, motivé
  (`monde_non_admissible_au_poids_14`, `flotte_vide`), jamais de levée. Un tir appliqué est une agression directe
  contre le propriétaire (tir conditionnel).
- **Effets** (NBL-D149) : évènements `tir_populations` / `tir_industries`, `perte_vp_combat` / `perte_vi_combat`,
  `populations_tuees_par_tir` (humains), `robots_detruits_par_tir` (monde robotisé), `industries_detruites_par_tir`,
  `monde_vide_apres_tir` : un monde vidé devient neutre et quitte l’ensemble robotisé. Un monde dont les VP tombent
  sans être vidé peut ensuite être pris par la capture ordinaire du même tour.
- **Points** (NBL-D150) : Robotron +2 par population humaine (`populations_detruites`), par industrie
  (`industries_detruites`) et par VP ou VI (`vaisseaux_detruits`, NBL-D69) ; Empereur et Antiquaire −1 par population
  humaine ; aucun point pour un robot.
- **Hors tranche** (NBL-D151) : mines (`tir_monde_mine_hors_tranche`) ; tir sur les protections et tir sur les
  populations ou les industries d’un même monde (`tir_monde_et_protections_hors_tranche`, refusé au dépôt pour
  l’auteur) ; convertis et martyrs (`martyrs_tir_populations_hors_tranche`, aucun profil de la chaîne n’a de
  convertis ; à reprendre par la chaîne du Missionnaire, voir [missionnaire.md](missionnaire.md)) ; tir sélectif des
  VP, Jihad, Pirate, autres classes.
- **Garde du dépôt** (NBL-D152) : la garde de capture suppose, au pire, tous les VP (tir sur les populations) ou tous
  les VI (tir sur les industries) détruits et le monde vidé et neutre ; `capture_en_orbite_hors_tranche` en hérite
  (prudence de R2, mesurée ci-dessous). Un tir sur un monde que son propre « D x R » peut prendre ou vider n’est
  qu’une condition (NBL-D144).
- **Reprise** (NBL-D153) : plan recalculé sur l’état d’avant les tirs, évènements, issues et points d’industries
  comparés ; populations tuées dans le contrôle des droits de R8.
- **Brouillon** : libellés de l’ordre, des conditions et des refus dans `_draft_html`. *Lot Q, bloc F (Q40,
  NBL-D262)* : le brouillon propose « F_f * P » et « F_f * I » pour une flotte non vide en orbite d’un monde d’autrui
  vu au tour et non minier ; formulaires sobres, sans maquette, en attendant la refonte de l’interface.

Exemples (tests `tests/test_robotron_tirs.py`) : FM (M, 10 VC, ATT 1) sur J0 (J, 10 habitants, 2 VP, DEF 1) :
5 pertes, 2 VP puis 3 humains ; M marque 4 points de vaisseaux et 6 de populations, puis prend J0 sans protection.
40 VC sur J0 : 10 humains tués, J0 neutre et vide, 20 points. Sur P0 (P, 10 robots) : robots détruits, aucun point ;
vidé, P0 quitte l’ensemble robotisé. Un Empereur qui tue 5 humains perd 5 points. Deux flottes de M sur J0 : un
arrondi pour la somme (D11), parts au prorata.

### Mesures du lot R9

**Matrice** (`/tmp/r9dev/matrix.py`, `/tmp/r9dev/matrix_diff.py`) : les 100 profils de `main` (42f50eb), 184 cases
chacun (18 400), identiques ; les quatre colonnes nouvelles (`robotron_world_fire_supported`,
`world_fire_supported`, `action:tir_populations`, `action:tir_industries`) ne sont vraies que pour
`robotron-tirs/1`, égal à `robotron-cargaison/1` plus ces quatre cases.

**NBL-D70, recette** (`run_fire_fuzz` de `tests/test_robotron_tirs.py` : états de R8 avec flottes en orbite de mondes
humains, robotisés et industriels d’autrui ; lots tirés du rapport publié, dont un lot « plausible » avec les tirs
et tous les autres ordres de l’auteur sur le même monde ; dépôt `GameTurns.submit` ; chaque lot accepté rejoué seul
puis suivi de trois tours sans ordre ; levée réduite par `ddmin` et classée), graines 1 à 12, 400 parties chacune
(`/tmp/r9dev/run_fuzz.py`) : 24 543 lots acceptés (85 410 ordres), dont 11 998 avec un tir R9 ; 9 935 tirs sur les
populations et 6 521 sur les industries appliqués, 2 829 mondes vidés, 29 607 humains et 45 678 robots tués, 25 970
industries détruites. Levées d’un lot seul : **0** propres au lot ; 46 par un monde non observé (37
`emigration_vers_monde_robotise_hors_tranche`, 6 `interaction_en_trajet_hors_tranche`, 3
`surpopulation_et_mine_hors_tranche`), aucune par un tir ; 0 par information cachée ; 15 092 tours sans ordre tous
résolus, aucun tour arrêté, aucun rejeu différent. Lots combinés de plusieurs joueurs : seulement des limites
d’information cachée (`bombes_concurrentes_hors_tranche` 100, `emigration_robots_et_populations_hors_tranche` 96,
`emigration_vers_monde_robotise_hors_tranche` 36, `emigrations_robots_concurrentes_hors_tranche` 36,
`surpopulation_a_l_arrivee` 21, `bombe_et_attaque_robots_hors_tranche` 21, `tir_monde_et_protections_hors_tranche` 18
entre deux joueurs, moins de 10 chacun pour le reste) et **un défaut de la base R8** (graine 6) :
`ValueError: etat_de_capture_invalide`, reproduit sur `main` avec `robotron-cargaison/1` (voir les limites).
Contrôles R8, C1 à C4 et R9 (plan recalculé, monde vidé neutre, registre des robots, fuites) : 0 incohérence ; les
contrôles de R8 qui ignorent les tirs sont comptés à part sur les tours qui en portent (suffixe `_tour_r9`).

**Refus des ordres plausibles** (tirs et autres ordres de l’auteur sur le même monde) : 774 sur 39 982 (1,94 %) :
294 `flotte_vide_pour_tir` (flotte vidée par les autres ordres du lot), 242 `tir_monde_et_protections_hors_tranche`
(hors tranche, NBL-D151), 238 `capture_en_orbite_hors_tranche` (garde prudente, NBL-D152). Hors lot plausible, le
générateur tire volontairement des tirs hors tranche (14 343 sur une mine, 5 404 sur un monde neutre, le sien ou
non vu).

**Recherche systématique** (`/tmp/r9dev/famille.py` : chaque action du profil, tous sujets et cibles, ajoutée à un tir
de l’auteur, dans des états variés — monde humain ou robotisé, vidé ou non, VP ou VI détruits, auteur Robotron ou
Empereur, flottes porteuses de bombe, de MP, de non-convertis ou de robots, flotte d’autrui en guerre) : 152 788
paires, 3 705 acceptées au dépôt, 0 levée propre au tir. Deux scénarios où le tir seul est refusé par
`capture_en_orbite_hors_tranche` sans que la chaîne lève : sur-prudence héritée.

**NBL-D70, mi-partie** (`tests/robotron_mi_partie.py <graine> 100 -1 5 robotron-tirs`, nouveau mode), graines 11 et
12 : 200 parties, 2 971 lots acceptés (24 570 ordres, 52 tirs sur un monde au dépôt en fuzz ; 92 tirs sur les
populations et 39 sur les industries appliqués en tout, 39 mondes vidés), 0 levée d’un lot seul hors monde non
observé (38 : 24 `interaction_en_trajet_hors_tranche`, 13 `traversee_trou_noir_hors_tranche`, 1
`emigration_vers_monde_robotise_hors_tranche`), aucune partie arrêtée, aucun rejeu différent.

**Différentiel contre `main` (42f50eb)** : `tests/parite_fuzz.py 300 --traces` (3 600 galaxies, 10 558 tours
résolus) : traces identiques octet pour octet ; trace des dépôts (`GameTurns.submit`, `knowledge.validate`) et des
résolutions (`resolve_turn`) des modules de test de C1 à C5, R1 à R8, M7 et `missionnaire-cargaison/1` (13 modules,
350 tests, 142 814 entrées ; `/tmp/r9dev/diff_trace.py`) : identiques.

### Limites du lot R9

- **Défaut de la base R8 trouvé par le fuzz** (« D x R » d’autrui puis « T x R I » du propriétaire au-delà des robots
  restants, `ValueError: etat_de_capture_invalide`) : corrigé sur place par le lot de suite de R8 (NBL-D154, voir
  [la suite de R8](#suite-de-r8--corrections-sur-place-nbl-d154-nbl-d155)).
- La garde de capture est prudente (NBL-D152) : 238 refus `capture_en_orbite_hors_tranche` d’ordres plausibles sur
  39 982 dans la mesure de l’auteur (environ 4 % des tirs seuls dans celle de la revue). Le refus est systématique
  dès qu’une prise par une flotte de l’auteur en guerre est possible au pire cas, même si la chaîne ne lève pas.
  *Relâché par le lot G* (NBL-D195) : seule une levée de la capture est encore refusée.
- Défaut antérieur relevé par la revue (« FM * M » et « FM T 2 VC VI » vers J0, accepté puis
  `repartition_protections_mixtes_hors_tranche`) : corrigé au dépôt dans les onze profils de la garde (NBL-D155).
- § VIII.1 (poids 14 : phase 1 sur les vaisseaux de protection, phase 2 sur le reste) donne une piste pour la
  combinaison tir sur protections et tir sur le monde que NBL-D151 laisse hors tranche.
- Le tir sur les protections et le tir sur les populations ou les industries d’un même monde restent refusés au
  dépôt dans un même lot ; entre deux joueurs, la combinaison levait (information cachée). *Résolue par le lot H*
  (NBL-D199) : les protections d’abord, puis le tir sur le monde sur les VP ou VI restants.
- Martyrs et convertis d’un monde : hors de la chaîne du Robotron ; repris dans la chaîne du Missionnaire par le
  lot « Martyrs » (`missionnaire-tirs/1`, NBL-D179 à NBL-D185, voir [missionnaire.md](missionnaire.md#lot--martyrs---profil-missionnaire-tirs1)).
- ~~Le brouillon web affiche ces ordres mais ne les propose pas encore.~~ Levé par le lot Q, bloc F (Q40,
  NBL-D262) ; le dépôt et la résolution sont inchangés.
- Les contrôles de R8 qui ignorent les tirs (registre des robots, ensemble robotisé) sont comptés à part sur les
  tours qui en portent ; R9 les remplace par son plan recalculé et ses contrôles d’état.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_robotron_tirs.py -v
PYTHONPATH=src:tests python3 tests/robotron_mi_partie.py 11 100 -1 5 robotron-tirs
```

## Suite de R8 : corrections sur place (NBL-D154, NBL-D155)

Deux défauts présents sur `main` (0d44ddd) sous `robotron-cargaison/1` et `robotron-tirs/1`, corrigés sur place
sans nouveau profil. NBL-D155 ne change que des lots qui levaient (refus au dépôt). NBL-D154 corrige aussi 218 tours
(sur 48 000 lots combinés mesurés en revue) qui se résolvaient sur `main` par une population nulle ou négative
(« D x R » d’autrui puis bombe ou attaque de robots sur le même monde) : résultats invalides, modifiés sur place comme
pour NBL-D114, les deux profils n’ayant jamais été ouverts en partie réelle. Format publié inchangé.

- **« T x R I » après un « D x R » d’autrui** ([NBL-D154](../decisions/README.md)) :
  au poids 6, si les « T x R I » d’un monde demandent au moins sa population, ils sont sans effet
  (`robots_insuffisants_au_poids_6`) au lieu de lever `etat_de_capture_invalide` ou `robots_monde_sans_population`.
  Exemple de la revue : 15 robots de J contre 20 sur M0, « M0 T 12 R I » : M0 garde 5 robots, aucune industrie.
- **Protections mixtes créées par le lot** ([NBL-D155](decisions-des-lots.md#nbl-d155--garde-du-dépôt--protections-mixtes-créées-par-le-lot-de-lauteur-acceptée-le-14-décembre-2026)) :
  la garde `repartition_protections_mixtes_hors_tranche` compte les VI et VP versés au monde par le lot de l’auteur,
  dans les onze profils de la garde (de `robotron-combat/1` à `robotron-tirs/1`).

**Mesures** (scripts dans `/tmp/r8sdev/`, `main` exporté par `git archive` dans `/tmp/r8sdev/main`) :

| Mesure | `main` | branche |
| --- | --- | --- |
| Famille du propriétaire (`famille_proprio.py`, ordre ou paire d’ordres du propriétaire acceptés seuls + « D x R »), `robotron-cargaison/1` : 21 357 lots | 242 `ValueError` | 0 |
| Même famille, `robotron-tirs/1` : 22 877 lots | 250 `ValueError` | 0 |
| Fuzz du poids 6 (`fz_poids6.py 2 400`, 277 paires) | 65 `ValueError`, 2 `robots_monde_sans_population` | 0 (67 issues `robots_insuffisants_au_poids_6`, seules différences) |
| Fuzz des protections mixtes (`fz_mixte.py`, graines 1 à 3, onze profils) : lots acceptés | 1 203, dont 471 lèvent | 686, 0 levée |
| Levées `repartition_protections_mixtes_hors_tranche` de `fam_r9.py` (revue de R9) | 3 | refusées au dépôt |
| Mi-partie (`robotron_mi_partie.py 11 40 -1 5`, `robotron-cargaison` et `robotron-tirs`) | 598 et 604 lots acceptés | identique (compteurs et refus) |

Levées motivées restantes dans la famille du propriétaire (information cachée, inchangées) :
`emigrations_robots_concurrentes_hors_tranche` et `protection_de_monde_neutre_hors_tranche`. Refus nouveaux de la
garde : 517 sur le fuzz ciblé, dont 46 lots qui ne levaient pas avec le DEF réel (prudence au DEF 12, comme la
garde existante) ; aucun en mi-partie. Profils antérieurs à `robotron-combat/1` : code non touché (taux de refus
inchangé).

**Différentiel contre `main`** : `tests/parite_fuzz.py 300 --traces` identique octet pour octet ; trace des dépôts
et des résolutions des tests de `main` (16 modules : R1 à R9, C1, C3, C4, `missionnaire-cargaison/1`, tirs sur
protections, protections mixtes, tirs concentrés ; 345 tests, 138 177 entrées ; `/tmp/r8sdev/diff_trace.py`) :
identique.

```sh
PYTHONPATH=src:tests python3 -m unittest test_robotron_cargaison.WeightSixTests \
    test_robotron_combat.GuardTests.test_mixed_protections_made_by_the_lot -v
```

## Lot G — gardes relâchées (NBL-D191 à NBL-D197)

Depuis les lots de parité P1 à P8, la base résout plusieurs cas que la garde de R2 refusait encore au dépôt. Le lot G
les relâche, sans changer la résolution ni l’invariant NBL-D70 (détail et mesures :
[G — gardes relâchées](parite-depot-resolution.md#g--gardes-relâchées)) :

- tir qui peut vider sa cible, tir sur une enveloppe publiée, répartition mixte des protections (NBL-D191) ;
- deux tirs du même auteur sur les mêmes protections (NBL-D192) ;
- dépense sous blocage, sauf si un autre ordre du lot dépend de ce qu’elle produit (NBL-D193) ;
- départ d’une flotte vidée par son propre lot (NBL-D194) ;
- prise ou neutralisation d’un monde industriel, y compris après un tir sur un monde (NBL-D152) ou une mise en guerre
  (NBL-D195) ;
- main-d’œuvre d’une mine humaine (NBL-D196).

**Limites restantes** : la garde conserve les refus dont le contournement fait lever des lots dans la mesure :
cargaison et flotte vidée de l’attaque de robots et de la bombe, VC de bombe insuffisants, quantités et conflits de
MP (bornes de P6, NBL-D157), protection d’un monde qui peut redevenir neutre, main-d’œuvre d’une mine robotisée,
trajet par un monde occupé. Elle garde aussi `arrivee_en_guerre_monde_non_observe_hors_tranche` (information
cachée) et le refus des ordres sur un monde qu’un « D x R » peut prendre (NBL-D144, un seul refus mesuré). Plusieurs
de ces refus restent en partie excessifs (voir le tableau de mesure).

Limite relevée par la revue de G, *réglée par le lot H* (NBL-D198) : un tir désormais accepté qui vide la flotte d’une
attaque de robots d’un autre joueur faisait lever le tour combiné (`attaque_robots_flotte_videe_hors_tranche`) ;
l’attaque est maintenant sans effet, motif `flotte_vide`.

## Lot H — tours combinés (NBL-D198 à NBL-D200)

La résolution des lots acceptés de plusieurs joueurs, ensemble, ne lève plus dans les deux classes les plus
fréquentes de la mesure (détail : [H — tours combinés](parite-depot-resolution.md#h--tours-combinés)) :

- attaque de robots d’une flotte vidée par les tirs d’un autre joueur : sans effet, `flotte_vide` (NBL-D198) ;
- tir sur les protections et tir sur les populations ou les industries d’un même monde par deux joueurs : protections
  d’abord (R02 § VIII.1 p. 47), puis le tir sur le monde (NBL-D199).

**Limites restantes après H** : voir le lot I ci-dessous (les attaques de robots concurrentes y sont résolues).

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_tours_combines.py -v
PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes 7 3000
```

## Lot I — concurrences (NBL-D201, NBL-D202)

Deux joueurs (ou plus) qui lancent des robots sur un même monde au même tour ne font plus lever la résolution
(`attaques_robots_concurrentes_hors_tranche`, NBL-D86) : les forces de robots lancées s’affrontent d’abord selon A4
(la plus nombreuse garde sa force moins la somme des autres ; à égalité, aucune), les robots du propriétaire d’un monde
robotisé formant une force de plus ; sur un monde humain ou vide, les survivants attaquent ensuite les populations
comme une attaque seule ; sur un monde robotisé sans vainqueur, le monde devient neutre et vide (NBL-D201). Le point
de reprise recalcule les pertes de ce conflit et n’admet `flotte_vide` que pour une flotte vide au cadre « 14 »
(NBL-D202). Détail et mesures : [I — concurrences](parite-depot-resolution.md#i--concurrences).

**Limites restantes** (information cachée entre joueurs, toujours levée au tour combiné) : émigrations de robots de
deux joueurs vers un même monde (`emigrations_robots_concurrentes_hors_tranche`, NBL-D93) et robots et populations
émigrés vers un même monde (`emigration_robots_et_populations_hors_tranche`) ; trajets croisés
(`interaction_en_trajet_hors_tranche`). Point de reprise : la force d’un monde robotisé est lue au cadre d’avant
« 14 » (un tir sur ses populations au même tour que deux attaques concurrentes y serait refusé ; aucun cas mesuré).

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_attaques_concurrentes.py -v
```

## Lot J — émigrations concurrentes (NBL-D203 à NBL-D205)

Sur un monde **neutre** (sans propriétaire ni robots avant les arrivées du poids 5), les robots arrivés de plusieurs
joueurs (émigrés ou déchargés) ne font plus lever la résolution (`emigrations_robots_concurrentes_hors_tranche`) :
ils s’affrontent d’abord selon A4, comme les attaques concurrentes du lot I, et les survivants du vainqueur sont
traités comme une émigration seule (NBL-D203). Robots et populations arrivés sur un même monde neutre
(`emigration_robots_et_populations_hors_tranche`) : les populations arrivent d’abord, avec la capture par émigration
de § IV.2, puis les robots attaquent toute la population comme une attaque de robots (NBL-D204). Le point de reprise
rejoue ces conflits du poids 5 et, désormais, l’issue d’une attaque de robots seule sur un monde non touché avant
elle (NBL-D205). Détail et mesures : [J — émigrations concurrentes](parite-depot-resolution.md#j--émigrations-concurrentes).

**Limites restantes** : robots de plusieurs joueurs, ou robots et populations, vers un monde **possédé** ou
robotisé (par exemple le propriétaire qui renforce son monde robotisé et un déchargeur déclaré qui y décharge des
robots) ; un même joueur qui envoie robots et populations (refusé au dépôt) ; convertis arrivés avec des robots ;
trajets croisés (`interaction_en_trajet_hors_tranche`). Point de reprise : une attaque de robots seule sur un monde
touché avant elle (robots changés aux poids précédents, tir sur ses populations) reste contrôlée par R5 et R8 seulement ;
une contrefaçon du cadre d’un monde que l’attaque ne vise pas n’est pas recalculée ici.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_emigrations_concurrentes.py -v
```

## Lot Q, bloc C — robots et émigrations (NBL-D234 à NBL-D241)

Les tours combinés suivants ne font plus lever la résolution (profils de l’émigration de robots, R6 et suivants) :

- **Q14** (NBL-D234) : robots de plusieurs joueurs, ou robots et populations d’autres joueurs, arrivés au poids 5 sur
  un monde **possédé ou robotisé** : conflit A4 au poids 5 (les robots d’un monde robotisé, construits au même tour
  compris, sont la force de son propriétaire), puis attaque des survivants contre toute la population d’un monde
  humain (`emigrations_robots_concurrentes_hors_tranche`, `emigration_robots_et_populations_hors_tranche`).
- **Q16** (NBL-D236, règle de NBL-D223) : humains arrivés sur un monde devenu robotisé : ils affrontent ses robots
  (1 robot tue 4 humains, 4 humains tuent 1 robot) ; robots restants, le monde reste robotisé ; humains restants, il
  reste au propriétaire avec ces humains et quitte l’ensemble robotisé ; rien, neutre et vide
  (`emigration_vers_monde_robotise_hors_tranche`, levée « lot seul » des recettes et mi-parties ci-dessus).
- **Q17** (NBL-D237) : attaques concurrentes sur un monde touché avant le conflit (robots construits ou arrivés au
  poids 5, tir sur ses populations) : le conflit se lit sur le monde du moment (`attaques_robots_concurrentes_hors_tranche`).
- **Q18** (NBL-D238) : une flotte vidée de ses VT après avoir transformé tous ses VC lance ses robots et reste vide
  (cas inatteignable : les VC sont détruits avant les VT).
- **Q19** (NBL-D239, règle de NBL-D223) : bombe d’un joueur et attaque de robots d’un autre : la bombe d’abord, les
  robots prennent le monde rasé ; bombes de plusieurs joueurs : chacune compte, destructions partagées à parts égales
  (`bombes_concurrentes_hors_tranche`, `bombe_et_attaque_robots_hors_tranche`).

Le point de reprise rejoue ces cas (NBL-D240). **Limites restantes** : Q15, convertis arrivés avec des robots (règle
écrite, NBL-D235 ; codée dans `complet/1` seulement, NBL-D334) ; Q16 dans les profils R3 à R5, sur une mine robotisée, et pour un
déchargement d’humains « D x N » (`dechargement_sur_monde_robotise_hors_tranche`) ; un même joueur qui envoie robots
et populations, ou largue une bombe et lance des robots sur un même monde (refusés au dépôt). Mesures :
[Lot Q — bloc C](parite-depot-resolution.md#lot-q--bloc-c).

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_lot_q_robots.py -v
```
