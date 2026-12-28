# Points et fin de partie

Partage des points, barème des destructions, classement final. [Toutes les décisions](README.md).

## NBL-D05 — Arrondi des scores partagés (acceptée le 7 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D479.**

Calculer les quotas exacts à partir des contributions, attribuer leurs parties
entières, puis distribuer les points restants aux plus grands restes. En cas
d'égalité au seuil d'attribution seulement, tirer au sort parmi les joueurs
concernés, sans remise, avec l'aléa journalisé du tour. Le total est conservé
et le résultat ne dépend pas de l'ordre de saisie. Ainsi 120 points pour des
contributions de 4 et 5 donnent 53 et 67.

Le PDF R02, § VI.6.2, p. 35, donne un exemple de prorata sans préciser
l'arrondi. Cette décision complète A8 en tant que convention de projet. Elle
ne modifie ni l'éligibilité aux points ni les plafonds propres à chaque règle.

## NBL-D273 — Lot S1, PC6 : barème croisé des destructions (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : pour tout moyen (tir de flotte ou de protections, tir sur un monde,
  embuscade, robots lancés, émigrés ou déchargés, bombe, cargaison détruite) : Empereur, Pirate, Antiquaire,
  Explorateur, Marchand −1 par population humaine (N ou C) détruite ; Missionnaire −1 par vaisseau, population ou
  industrie détruit, +2 si la victime est la cible de son Jihad ou sur un monde corrompu par elle (NBL-D64, D181) ;
  Robotron +2 par population humaine, industrie, vaisseau (VC, VT, VI, VP) détruit. Un robot détruit ne rapporte ni
  ne coûte rien. Les populations disparues par pillage, surpopulation, trou noir ou excédent de cargaison ne sont pas
  des destructions.
- **Contrôle R02** : § VI.1 p. 27, § VI.2 p. 27, § VI.3 p. 28, § VI.6 p. 33, § VI.7 p. 35 (« Il perd un point par
  population (convertie ou non convertie) détruite ») ; § VI.4 p. 29 ; § VI.5 p. 31 ; § VI.2.1 p. 27 (« Les robots
  ne comptent pas comme des populations »). Interprétation du projet : le Missionnaire perd ses points « en combat »
  (§ VI.4) ; le plan range tout moyen de destruction du poids 14 (tirs, embuscade, robots, bombe) dans le combat.
  Aucune contradiction.
- **État** : bloc 6 (S1-b). Dans `complet/1`, les levées « autres classes » (`populations_tuees_par_tir_hors_tranche`,
  `industries_detruites_par_tir_hors_tranche`, `populations_tuees_par_robots_decharges_hors_tranche`,
  `populations_detruites_en_cargaison_hors_tranche`) restent ; elles sont classées « structurel (S1-b) ».

## NBL-D274 — Lot S1, PC7 : bombe du Missionnaire (acceptée le 19 décembre 2026, recommandation corrigée ; confirmée par le propriétaire le 23 décembre 2026)

> **Amendée par NBL-D456** dans `complet/1`, le 26 décembre 2026.

- **Recommandation du plan** : pas de pénalité de 100 points sur un monde possédé par la cible de son Jihad au moment
  du largage ; +2 par population et industrie de la cible détruites. Sur tout autre monde, −100 et −1 par population
  (NBL-D99).
- **Contradiction relevée** : § VI.4 p. 29 fait perdre au Missionnaire « un point par vaisseau, population ou par
  industrie qu’il détruit en combat », et PC6 (NBL-D273) range la bombe parmi les moyens de destruction. Retenir
  seulement −1 par population (la règle de NBL-D99, écrite pour l’Empereur et l’Antiquaire) contredirait § VI.4 pour
  les industries, les VI et les VP que la bombe détruit (§ VII.1.4 p. 39 : « les industries retombent à zéro, les VP
  et VI disparaissent »).
- **Décision (corrigée)** : sur un monde possédé par la cible de son Jihad au moment du largage, aucune perte de
  points (§ VI.4 : « Larguer la bombe sur un des mondes de cet ennemi ne lui fait plus perdre de points ») et +2 par
  population, industrie et VI ou VP de la cible détruits (§ VI.4 : « 2 points par population ou vaisseau ennemi ou
  industrie détruit »). Sur tout autre monde : −100 (§ VII.1.4) et le barème du Missionnaire de NBL-D273 : −1 par
  population, industrie, VI et VP détruits, sauf +2 pour ceux d’un monde corrompu par la cible de son Jihad
  (NBL-D181), la pénalité de 100 restant due (le monde n’est pas « un des mondes de cet ennemi »).
- **Arbitrage du projet, signalé au propriétaire (revue de S1, m2)** : cette décision tranche entre deux textes de
  R02 qui ne disent pas la même chose, et R02 ne les départage pas. § VII.1.4 p. 39 : « tout joueur non robotron
  utilisant la bombe se verra pénalisé de 100 points. La seule exception à cette règle est le missionnaire en
  Jihad » (exception attachée à l’état du Missionnaire). § VI.4 p. 29 : « Larguer la bombe sur un des mondes de cet
  ennemi ne lui fait plus perdre de points » (exception attachée au monde visé). La lecture retenue est celle de
  § VI.4, la plus étroite : la pénalité n’est levée que sur un monde possédé par la cible du Jihad au moment du
  largage. **Lecture alternative, non retenue** : celle de § VII.1.4 prise à la lettre, où tout Missionnaire qui a un
  Jihad en cours largue sa bombe sans la pénalité de 100 points, quel que soit le propriétaire du monde bombé (ses
  destructions y suivant le barème ordinaire : −1, ou +2 sur un monde corrompu par la cible).
- **Confirmée par le propriétaire le 23 décembre 2026** : la pénalité de 100 points n’est levée que sur un monde de la
  cible du Jihad (p. 29). La lecture alternative est écartée ; la condition de
  `destruction_scores.destruction_motives` et la scène
  `test_partie_complete_revue.CheckpointReviewTests.test_bombe_du_missionnaire_en_jihad` ne changent pas.
- **État** : bloc 6 (S1-b) et lot S2 (I7).

## NBL-D276 — Lot S1, PC9 : finale (acceptée le 19 décembre 2026)

- **Décision** (recommandation du plan) : tour terminal pour toutes les classes ; bonus finaux des trésors (p. 13), des
  musées (1 000 points par musée, p. 28) et des familles (p. 29) ; aucun autre bonus ; ex æquo à égalité ; rapport final
  publié après le dernier tour.
- **Contrôle R02** : § VIII p. 48 (« est déclaré vainqueur le joueur qui possède le plus de points à la fin du dernier
  tour ») ; § VI.3 p. 28 ; § III.6 p. 13. Aucune contradiction.
- **État** : `terminal_turn_supported(complet/1)` est vrai dès S1-a (chaîne des trésors) : le tour final ne lève plus
  `fin_de_partie`. Contenu de la finale à sept classes : S1-d (bloc 9).

## NBL-D282 — Lot S1-b, bloc 6 : barème croisé unique des destructions (acceptée le 19 décembre 2026)

- **Question** (PC6, PC7 ; NBL-D273, NBL-D274) : dans `complet/1`, chaque chaîne calculait les points de ses seules
  destructions (`robotron_kills`, `human_losses`, `industry_kills`, `destructions` du Missionnaire…) et levait pour les
  « autres classes » (`populations_tuees_par_tir_hors_tranche`, `industries_detruites_par_tir_hors_tranche`,
  `populations_tuees_par_robots_decharges_hors_tranche`, `populations_detruites_en_cargaison_hors_tranche`).
- **Décision** : un seul module, `nebula.regles.destruction_scores`, appelé dans `complet/1` seulement. La résolution y verse
  chaque destruction (`Destruction` : auteur, moyen, nature, nombre, victime, monde) : tir de flotte (`tir`), tir sur
  les protections (`tir_protections`), tir sur un monde (`tir_monde` : VP, VI, populations, industries), embuscade
  (`embuscade`, NBL-D283), robots lancés, émigrés ou déchargés (`robots`, évènements `populations_tuees` des poids 5 et
  14), bombe (`bombe` : populations, industries, VI et VP) et populations détruites en cargaison (`cargaison`).
  Natures : vaisseaux (VC, VT, VI, VP), populations humaines (N et C), industries ; un robot détruit, le pillage, la
  surpopulation, les trous noirs et l'excédent de cargaison n'ont pas d'entrée. Barème de NBL-D273 et NBL-D274 :
  Robotron +2 par vaisseau, population ou industrie et 200 par bombe ; Missionnaire −1 par destruction, +2 si la
  victime est la cible de son Jihad ou, pour un vaisseau ou une population, sur un monde corrompu par elle (NBL-D64,
  NBL-D181), −100 par bombe sauf sur un monde possédé par sa cible au largage ; Empereur, Pirate, Antiquaire,
  Explorateur, Marchand −1 par population et −100 par bombe. Les motifs gardent leurs noms publiés
  (`vaisseaux_detruits`, `populations_detruites`, `industries_detruites`, `bombes_larguees` ; `destructions_en_combat`,
  `destructions_en_jihad`) ; la bombe du Missionnaire passe de `populations_detruites` (NBL-D99) à ces deux derniers.
  Une trace interne non publiée par destruction, `bareme:<moyen>:<nature>[:jihad]` (monde, auteur, victime, nombre),
  remplace dans `complet/1` les traces `destruction_du_missionnaire` et `destruction_en_jihad` (la bombe du Robotron
  garde sa trace `destruction_du_robotron`, sans effet). Les quatre levées « autres classes » ne jouent plus dans
  `complet/1` ; elles restent, à l'octet près, dans les autres profils.
- **Interprétations du projet** : les humains tués en défense par les robots d'un monde robotisé (émigrants de
  plusieurs joueurs mêlés, Q16) n'ont pas de victime nommée, donc pas de +2 de Jihad ; le monde corrompu est lu, pour
  toutes les destructions du tour (poids 5 compris), sur les compteurs d'ouverture et les propriétaires du poids 14,
  comme les tirs (NBL-D64).
- **Lien** : `tests/regles/test_partie_complete_bareme.py` (`ModuleTests`, `SceneTests`).

## NBL-D283 — Lot S1-b, bloc 5 : points des embuscades (acceptée le 19 décembre 2026)

- **Décision** (PC4, NBL-D271) : chaque part de VC et VT détruite par une embuscade (`AmbushLeg.losses`, parts de
  NBL-D60) est une destruction de moyen `embuscade`, à l'auteure de la part : propriétaire de la flotte présente sur
  le monde de l'embuscade, ou du monde pour ses protections (Q22) ; victime, le propriétaire de la flotte prise ;
  monde, celui de l'embuscade. Robotron +2 par vaisseau (NBL-D67, part de NBL-D243) ; Missionnaire −1 (NBL-D59), +2
  contre la cible de son Jihad (NBL-D64) ; les autres classes ne paient pas un vaisseau. Les MP perdues ne comptent
  pas.
- **Lien** : `SceneTests.test_ambush_points`.

## NBL-D302 — Lot S1-d, PC9 : finale de `complet/1`, tour terminal et classement (acceptée le 19 décembre 2026)

- **Sources** : R02 § VIII p. 48 (« est déclaré vainqueur le joueur qui possède le plus de points à la fin du dernier
  tour de jeu » ; dernier tour connu d'aucun joueur) ; référence A11 (ex æquo) ; NBL-D06, NBL-D276 (PC9).
- **Vérification** : la chaîne principale porte déjà la finale (lots 14c, T09c.5 et T09c.6 : `terminal_turn_supported`,
  `collection_motives(final=…)`, `GamePublication.own_archive`, `next_turn.next_snapshot`, `runner`). `complet/1` en
  hérite par `treasure_collections_supported` : `terminal_turn_supported(COMPLETE_PROFILE)` est vrai depuis S1-a, sans
  code propre. Le moteur n'est pas modifié par ce lot.
- **Décision** : dans `complet/1`, le dernier tour (`turn == final_turn`) se résout comme tout autre tour pour les sept
  classes ; les registres des nouvelles classes y sont mis au point comme à chaque tour (compteurs de possession et de
  corruption du Missionnaire, mondes robotisés, compteurs E, mémoire et PE de l'Explorateur). Aucun tour ne s'ouvre
  après lui (`fin_de_partie` à l'instantané, `partie_terminee` à l'ouverture, `tour_final_hors_tranche` au pilote).
- **Classement** : il n'est pas conservé ; l'archive privée le déduit des totaux du dernier tour publié : place =
  nombre de totaux strictement supérieurs plus un ; égalité = ex æquo, sans départage (deux premiers ex æquo, puis un
  troisième). Chaque joueur ne lit que son pseudonyme, sa place, son total et la liste de ses rapports
  (`show_foreign_scores` faux).
- **Rapport final** : c'est le rapport du dernier tour, publié par la même étape que les autres ; l'archive n'existe
  qu'après cette publication (rien après la seule résolution). La publication n'envoie aucun avis : les avis restent
  l'étape séparée de `reconcile_publication_notices`. Après la fin, dépôts, ouvertures et échanges sont refusés.

## NBL-D303 — Lot S1-d, PC9 : bonus finaux de `complet/1` (acceptée le 19 décembre 2026)

- **Sources** : R02 § III.6 p. 13 (tableau des bonus de fin de partie : 500, ou 1 500 à l'Antiquaire, pour « tous les
  trésors d'une catégorie recherchée » ; 500 à 3 500 pour 3 à 9 tomes magiques) ; § VI.3 p. 28 (« 1000 points par musée
  possédé en fin de partie ») ; § VI.3.1 p. 29 (tableau « Bonus de fin de partie » des familles, 100 à 2 350) ; A11 ;
  NBL-D22 à NBL-D25.
- **Constat** : R02 ne donne de bonus de fin de partie dans aucun autre paragraphe de classe (§ VI.1, VI.2, VI.4 à
  VI.7) : ni les mondes robotisés ou les destructions du Robotron, ni les convertis, les martyrs ou les compteurs de
  corruption du Missionnaire, ni les PE restants ou les compteurs E de l'Explorateur, ni les marchés du Marchand, ni les
  flottes du Pirate n'en ouvrent.
- **Décision** : au dernier tour de `complet/1`, les seuls motifs ajoutés sont `bonus_final_musees`,
  `bonus_final_familles` (Antiquaire, sur un monde), `bonus_final_tomes` et `bonus_final_collections` (toutes les
  classes), en plus des motifs ordinaires du tour. Les PE non crédités d'un monde de départ, les compteurs du Jihad et
  les avances minières sont perdus à la fin : ils ne se convertissent pas en points. Aucun bonus hors du dernier tour.
- **Tests** : `test_partie_complete_finale.FinaleMoteurTests` (musée 100 et 1 000, famille de cinq 10 et 100, trois
  tomes 500, seule croix du catalogue 500 ; même tour hors du dernier : le reste du score des sept classes est
  identique).
