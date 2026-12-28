# Missionnaire

Source : [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
(NBL-D01). Les primitives isolées de conversion sont décrites dans
[T07](conversion-robots.md), avec les interprétations
[A3 et A4](../regles/reference-jeu-2002.md#7-écarts-et-décisions-dinterprétation).

## Analyse des mécaniques

| Mécanique | Source R02 | Lot |
| --- | --- | --- |
| 5 points par tour par monde possédé | § VI.4 p. 29 ; § VIII.1 p. 47 | **M1** (`missionnaire-possession/1`), avec [NBL-D45](../decisions/missionnaire.md#nbl-d45--mondes-du-missionnaire-comptés-à-la-mise-au-point-acceptée-le-12-décembre-2026) |
| ATT et DEF au plus 10, coût 10 UP par niveau | § IV.3.2–3 pp. 16–17 | **M1** pour les maxima ; le coût suit la table de recherche existante |
| Composition N / C de la population, notation `[P=86(167)/12C:"Miria"]` | § III.1.5 pp. 7–8 | **M2** (`missionnaire-convertis/1`) : convertis d’une seule Foi par monde, publiés avec la population |
| Croissance en non-convertis, sauf monde entièrement converti | § III.1.5 p. 8 | **M2** |
| Surpopulation au prorata N / C | § IV.6 p. 21 | **M3** (`missionnaire-conversion/1`), surpopulation d’ouverture |
| 20 points supplémentaires par monde entièrement converti | § VI.4 p. 29 | **M2** |
| 1 point par tour pour 10 convertis possédés | § VI.4 p. 29 | **M2**, au total de la galaxie ([NBL-D47](../decisions/missionnaire.md#nbl-d47--1-point-pour-10-convertis-au-total-de-la-galaxie-acceptée-le-12-décembre-2026)) |
| Conversion automatique : 0,25 par converti et par VC en guerre, arrondi aléatoire, flottes en paix et VT exclues | § VI.4.2 p. 30 ; § VII.3.4 p. 43 ; § VIII.1 p. 47 (après les combats, avant la capture) | **M3**, primitive T07 raccordée |
| Capture d’un monde entièrement converti, avec ses protections | § VI.4.2 p. 30 ; § VII.4 p. 44 | **M2** à l’étape de capture ; **M3** avec la capture ordinaire ([NBL-D48](../decisions/missionnaire.md#nbl-d48--la-capture-par-conversion-prime-sur-la-capture-ordinaire-acceptée-le-12-décembre-2026)), mines selon D09 ([NBL-D50](../decisions/missionnaire.md#nbl-d50--mine-prise-par-conversion-et-blocage-repris-à-la-capture-acceptée-le-12-décembre-2026)), puis D13 et blocage d’une mine ([NBL-D51](../decisions/mondes.md#nbl-d51--blocage-dune-mine-dans-missionnaire-conversion1-acceptée-le-12-décembre-2026)) au tour suivant ; enveloppes vides selon D15 ; mondes de Foi selon [NBL-D52](../decisions/missionnaire.md#nbl-d52--un-monde-de-foi-suit-les-règles-complètes-de-capture-acceptée-le-13-décembre-2026) |
| Conflit de foi entre missionnaires, A3 | § VI.4.2 pp. 30–31 | **M3** (primitive T07 raccordée) |
| Exception du pillage qui rend un monde entièrement converti | § VI.4.2 p. 30 ; § VI.2.1 pp. 27–28 | Avec le pillage (absent de la base de M3) |
| Information du Missionnaire par ses convertis ; information de l’ancien propriétaire | § VI.4.3 p. 31 | **M3** ([NBL-D49](../decisions/missionnaire.md#nbl-d49--ce-que-les-convertis-et-la-perte-dun-monde-font-voir-acceptée-le-12-décembre-2026)) |
| Émigration de convertis (`E x C`, `E x P`), capture par la Foi des convertis émigrés | § IV.2 pp. 14–15 ; § V.3 p. 24 (prorata) | **M4** (`missionnaire-emigration/1`), prorata selon [NBL-D53](../decisions/missionnaire.md#nbl-d53--répartition-de--e-x-p--au-prorata-acceptée-le-13-décembre-2026), arrivée et conflit de Foi selon [NBL-D54](../decisions/missionnaire.md#nbl-d54--les-convertis-émigrés-restent-à-leur-foi-acceptée-le-13-décembre-2026) ; dès M2, « E x N » n’emmène que des non-convertis ([NBL-D46](../decisions/missionnaire.md#nbl-d46--lémigration-raccordée-nemmène-que-des-non-convertis-acceptée-le-12-décembre-2026)) |
| Chargement et déchargement de populations et de convertis (`C x C`, `D x C`, `C x P`, `D x P`) | § V.3 pp. 23–24 ; § VIII.1 pp. 46–47 (poids 5 et 13) | **C5** (`missionnaire-cargaison/1`, sur M7, avec C1 et C2), son propre monde seulement : [NBL-D130 à NBL-D132](../decisions/missionnaire.md#nbl-d130--lot-c5--nouveau-profil-missionnaire-cargaison1-acceptée-le-14-décembre-2026) ; monde d’autrui, déclarations et monde vide hors tranche ([NBL-D135](decisions-des-lots.md#nbl-d135--hors-tranche-de-c5-acceptée-le-14-décembre-2026)) ; [plan](cargaison-populations.md) |
| Déconversion par PC (`F_f D x PC`), 1 chance sur 2 par PC, points du marchand | § V.3 p. 24 ; § VI.4.3 p. 31 ; § VI.7 p. 35 ; § VIII.1 p. 46 (poids 9) | **M5** (`missionnaire-deconversion/1`) : ordre selon [NBL-D56](../decisions/missionnaire.md#nbl-d56--qui-décharge-des-pc-où-et-combien-acceptée-le-13-décembre-2026), tirages selon [NBL-D57](../decisions/missionnaire.md#nbl-d57--un-tirage-par-pc-monde-par-monde-acceptée-le-13-décembre-2026), capture selon [NBL-D58](../decisions/missionnaire.md#nbl-d58--monde-déconverti-et-règles-complètes-de-capture-acceptée-le-13-décembre-2026) ; points du Marchand hors tranche (classe absente de la base) |
| −1 point par vaisseau, population ou industrie détruit en combat, sauf Jihad | § VI.4 p. 29 | **M6** (`missionnaire-penalites/1`) pour les vaisseaux, selon [NBL-D59](../decisions/missionnaire.md#nbl-d59--ce-que-le-missionnaire-paie-pour-ses-tirs-acceptée-le-13-décembre-2026) et, dans un tir concentré, [NBL-D60](../decisions/missionnaire.md#nbl-d60--part-du-missionnaire-dans-un-tir-concentré-acceptée-le-13-décembre-2026) ; aucune population ni industrie ne peut être détruite ([NBL-D61](decisions-des-lots.md#nbl-d61--martyrs-et-tir-sélectif-des-vp-hors-tranche-acceptée-le-13-décembre-2026)) ; populations d’une cargaison dans **C5** ([NBL-D134](../decisions/missionnaire.md#nbl-d134--combat-dune-flotte-chargée-de-convertis--partage-n--c-martyrs-et-points-acceptée-le-14-décembre-2026)) ; exception du Jihad dans **M7** ([NBL-D64](../decisions/missionnaire.md#nbl-d64--points-du-jihad-et-vaisseaux-dun-monde-corrompu-acceptée-le-13-décembre-2026)) |
| 2 points par martyr, sauf s’il est tué par la cible du Jihad | § VI.4 p. 29 | **C5** pour les convertis d’une cargaison tués au combat ([NBL-D134](../decisions/missionnaire.md#nbl-d134--combat-dune-flotte-chargée-de-convertis--partage-n--c-martyrs-et-points-acceptée-le-14-décembre-2026)) ; convertis d’un monde : avec les tirs sur les populations, livrés par le lot R9 sur la seule chaîne du Robotron, sans convertis (`robotron-tirs/1`, `martyrs_tir_populations_hors_tranche`, [NBL-D151](decisions-des-lots.md#nbl-d151--hors-tranche-du-lot-r9-acceptée-le-14-décembre-2026)), à reprendre par un lot de la chaîne du Missionnaire ([NBL-D61](decisions-des-lots.md#nbl-d61--martyrs-et-tir-sélectif-des-vp-hors-tranche-acceptée-le-13-décembre-2026), [NBL-D66](decisions-des-lots.md#nbl-d66--martyrs-populations-industries-et-bombe-du-jihad-hors-tranche-acceptée-le-13-décembre-2026)) ; repris par le lot « Martyrs » (`missionnaire-tirs/1`, [NBL-D179 à NBL-D185](../decisions/missionnaire.md#nbl-d179--lot--martyrs---profil-missionnaire-tirs1-et-partage-n--c-acceptée-le-14-décembre-2026)) : convertis d’un monde tués par « F_f * P » |
| Ordre `J:j`, un seul Jihad, changement après 5 tours | § VI.4.1 p. 29 ; annexe « Liste des ordres » | **M7** (`missionnaire-jihad/1`), selon [NBL-D62](../decisions/missionnaire.md#nbl-d62--lordre--jj--et-le-délai-de-cinq-tours-acceptée-le-13-décembre-2026) |
| +4 en ATT contre la cible du Jihad, au-delà du maximum | § VI.4.1 p. 29 | **M7**, selon [NBL-D63](../decisions/missionnaire.md#nbl-d63--le-4-en-att-ne-vaut-que-contre-la-cible-du-jihad-acceptée-le-13-décembre-2026) |
| 2 points par population, vaisseau ou industrie de la cible détruit, y compris sur un monde corrompu | § VI.4 et VI.4.1 p. 29 | **M7** pour les vaisseaux, selon [NBL-D64](../decisions/missionnaire.md#nbl-d64--points-du-jihad-et-vaisseaux-dun-monde-corrompu-acceptée-le-13-décembre-2026) ; **C5** pour les populations d’une cargaison (NBL-D134) ; populations d’un monde et industries hors tranche ([NBL-D66](decisions-des-lots.md#nbl-d66--martyrs-populations-industries-et-bombe-du-jihad-hors-tranche-acceptée-le-13-décembre-2026)) ; populations et industries d’un monde par « F_f * P » et « F_f * I » dans le lot « Martyrs » (NBL-D181 ; sur un monde corrompu possédé par un tiers, « vaisseaux et populations » seulement : ses industries coûtent −1) |
| Mondes corrompus : premier capteur, propriétaire actuel ou 5 tours de possession, indication dans le CR | § VI.4.1 p. 29 ; § VIII.1 p. 47 (compteurs) | **M7**, selon [NBL-D65](../decisions/missionnaire.md#nbl-d65--compteurs-de-corruption-et-indication-dans-le-compte-rendu-acceptée-le-13-décembre-2026) |
| Bombe sans pénalité de 100 points en Jihad | § VII.1.4 p. 39 | Avec la bombe, absente de la base ([NBL-D66](decisions-des-lots.md#nbl-d66--martyrs-populations-industries-et-bombe-du-jihad-hors-tranche-acceptée-le-13-décembre-2026)) |
| Tirs sélectifs des VP sur convertis ou non-convertis | § VI.4.2 p. 30 ; § VII.1.1 p. 36 | Avec les tirs sur les populations ([NBL-D61](decisions-des-lots.md#nbl-d61--martyrs-et-tir-sélectif-des-vp-hors-tranche-acceptée-le-13-décembre-2026)) |
| Statistiques d’espionnage des convertis | § IV.4 pp. 18–19 | Avec l’espionnage |
| Trésor recherché : la croix sacrée | § III.6 pp. 11–12 | Déjà porté par les profils de trésors, hors de M1 |

## M1 — Profil `missionnaire-possession/1`

Ce profil optatif admet la classe `missionnaire` sur la base du profil
`trajet-ordinaire/1` : émigration et capture d’un monde neutre,
constructions de VC, VT, VI et VP, sondages, transferts, tir de flotte
et trajets ordinaires. Les autres classes admises sont l’Empereur et
l’Antiquaire, comme dans le profil de base.

À la mise au point, chaque Missionnaire reçoit le motif
`mondes_possedes` : 5 points par monde dont il est propriétaire dans
l’état final du tour (NBL-D45). Un monde pris par émigration au poids 5
compte dès ce tour. Un Missionnaire sans monde reçoit le motif à zéro.
Le rapport privé l’affiche sous le libellé « Mondes possédés ».

Les motifs de conversion (20 points par monde entièrement converti,
1 point pour 10 convertis) ne sont pas publiés : le modèle de
population n’a pas de convertis dans ce profil, et aucun ne peut y
apparaître. La conversion exige des VC en guerre (§ VI.4.2 ; § VII.3.4 p. 43) et le profil
n’admet que des flottes en paix ; un instantané avec une flotte en
guerre est refusé (`flotte_neutre_ou_en_guerre`).

Restent hors tranche, sans résultat partiel :

- tout tir direct ou conditionnel d’un Missionnaire
  (`tir_du_missionnaire_hors_tranche`), au dépôt comme à la résolution,
  car il ferait perdre des points au tireur ;
- le Jihad, les martyrs, la déconversion et la conversion, qui n’ont ni
  ordre ni état dans ce profil ;
- la perte d’un monde possédé : ce profil n’a ni capture ordinaire ni
  cadeau de monde ;
- les autres classes (Pirate, Marchand, Explorateur, Robotron) et la
  combinaison avec les autres profils.

Le tir d’un autre joueur sur une flotte du Missionnaire reste résolu :
la perte de vaisseaux ne lui coûte aucun point et ne crée aucun martyr.

`provision_pilot` amorce ce profil depuis un dossier de lancement avec
des Missionnaires ; le profil de base le refuse (`classe_hors_tranche`).
La [recette](../../tests/regles/test_missionnaire_possession.py) couvre les points
sur plusieurs tours, la capture et l’émigration contestée, l’égalité des
autres scores avec le profil de base, les refus, le libellé du rapport,
le rejeu et un aller-retour durable jusqu’à l’ouverture du tour 2.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_missionnaire_possession.py -v
```

## M2 — Profil `missionnaire-convertis/1`

Ce profil optatif prolonge M1 sans autre mécanique : mêmes ordres, mêmes
classes admises, mêmes refus (tir du Missionnaire, flottes en guerre). Il
ajoute à l’état les convertis : `Snapshot.converts` et `Resolution.converts`
(état final) sont des tuples de `Converts(world, faith, count)` triés par
monde ; hors de ce profil le champ vaut `None` et un instantané qui en porte
est refusé (`convertis_hors_tranche`). Le moteur refuse un instantané
incohérent (`InvalidTurn`) : monde inconnu ou non ordinaire, plusieurs
entrées pour un monde (une seule Foi reste, § VI.4.2), Foi qui n’est pas un
Missionnaire, nombre nul ou supérieur à la population, monde entièrement
converti qui n’appartient pas au Missionnaire de cette Foi.

- **Émigration (poids 5)** : l’ordre raccordé, « E x N », n’emmène que des non-convertis
  ([NBL-D46](../decisions/missionnaire.md#nbl-d46--lémigration-raccordée-nemmène-que-des-non-convertis-acceptée-le-12-décembre-2026)). Émigrer au-delà des non-convertis du monde est
  refusé au dépôt et gardé à la résolution
  (`emigration_de_convertis_hors_tranche`). Sans surpopulation dans ce
  profil, les non-convertis publiés au propriétaire sont ceux du poids 5 ;
  l’ouverture d’un tour vérifie que les convertis publiés dans les rapports
  sont ceux de l’instantané. Les arrivées sont des non-convertis.
- **Capture par conversion complète** (§ VI.4.2 p. 30 ; § VIII.1 p. 47) :
  à l’étape de capture, un monde sans non-converti passe au Missionnaire
  de la Foi, avec ses VP et VI (événement `capture_conversion`). Il compte
  comme capturé : pas de croissance ce tour (§ III.1.5), et il rapporte dès
  ce tour (D45). Dans ce profil, cela n’arrive que lorsque le propriétaire
  émigre tous ses non-convertis.
- **Croissance** : même calcul et même tirage sur la population totale ;
  les naissances sont des non-convertis, sauf sur un monde entièrement
  converti où elles sont des convertis (§ III.1.5 p. 8).
- **Points** (§ VI.4 p. 29), sur l’état final, publiés même à zéro :
  `mondes_possedes` (5 par monde, D45), `mondes_convertis` (20 par monde
  possédé entièrement converti à sa Foi) et `convertis` (total de ses
  convertis dans la galaxie divisé par 10, arrondi à l’inférieur,
  [NBL-D47](../decisions/missionnaire.md#nbl-d47--1-point-pour-10-convertis-au-total-de-la-galaxie-acceptée-le-12-décembre-2026)). Libellés du rapport privé : « Mondes possédés »,
  « Mondes convertis », « Convertis ».
- **Publication** : partout où un rapport décrit la population d’un monde,
  `ConvertedWorldDetails` y ajoute le nombre de convertis et la Foi
  (identifiant de partie du Missionnaire, comme le propriétaire observé),
  affichés « Convertis : 12 · Foi de Miria ». Le Missionnaire n’apprend
  rien sur un monde qu’il ne voit pas. La capture par conversion figure
  dans les captures du rapport des joueurs qui voient le monde.
- **Pilote** : `provision_pilot` amorce le profil avec `converts=()` et
  `next_snapshot` transporte les convertis du résultat ; l’ouverture d’un
  tour refuse des convertis différents du résultat précédent.

Restent hors tranche dans ce profil : la conversion automatique et le conflit de Foi
(livrés par M3 dans un profil distinct), les ordres `E x C` et `E x P` (livrés par M4 dans un profil distinct), `C x C`, `D x C`, la déconversion
(M5), les martyrs, les pénalités de combat et le Jihad (M6, M7), la
surpopulation au prorata, l’espionnage par les convertis et les tirs
sélectifs des VP. Aucun converti ne peut apparaître en partie amorcée par
le pilote tant que M3 n’est pas livré : les mécaniques se recettent sur
des instantanés amorcés.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_missionnaire_convertis.py -v
```


## M3 — Profil `missionnaire-conversion/1`

Ce profil optatif réunit M1 et M2 sur la base de `mines-conventions/1`, la
plus petite qui admet des flottes en guerre (§ VII.3.4 p. 43) et raccorde à
la fois le blocage industriel IV.7 (`blocage-industriel/1`) et la capture
ordinaire d’une mine avec le compteur D09 : ordres de posture, capture
ordinaire, tirs de flotte, chaînes de tirs, tirs concentrés (D11), fuite,
tirs sur protections, sondage avec perte du seul surplus (D10), recherche,
industries, logistique MP, mines (D08, D09), plafond et surpopulation. Une
base plus courte, `capture-ordinaire/1`, refusait à la résolution la prise
d’une mine et tout VC en guerre sur un monde industriel ennemi ; la
neutralisation des mines (`neutralisation-mines/1`) n’existe qu’au bout de
la chaîne des pillages, cadeaux et trésors et n’est pas reprise. Le profil
ajoute aux maillons de cette base les seuls maillons du Missionnaire ; les
profils existants ne changent pas. Classes admises : celles de la base et le
Missionnaire, avec ses maxima ATT/DEF 10 et ses points (D45 à D47).

- **Conversion** (§ VI.4.2 pp. 30–31 ; § VIII.1 p. 47), après les combats et
  les déplacements du poids 14 et avant la capture : sur chaque monde peuplé,
  chaque Missionnaire a pour unités ses convertis présents plus les VC de ses
  flottes en guerre présentes (ni VT, ni VI, ni flotte en paix, ni VC d’une
  autre classe), même sur le monde d’un autre joueur. Ses nouveaux convertis
  potentiels valent un quart des unités, avec un arrondi aléatoire
  (`round_converts`, tirage de borne 4 seulement en cas de fraction, clé
  `(partie, tour, "conversion", "arrondi_conversion", "monde:Foi", 0)`).
  Une Foi seule obtient au plus la population du monde ; aucun tirage
  n’est fait si son résultat est déjà certain. Quand plusieurs Foi sont en
  lice, l’arrondi de chacune est toujours tiré (s’il y a une fraction), même si
  le résultat du conflit est déjà certain, car les potentiels comparés par A3
  ne sont pas plafonnés par la population : c’est la primitive T07 telle
  quelle, et ces tirages restent au journal du tour. Plusieurs Foi en lice : conflit
  `resolve_faith` (A3) sur les potentiels, sans tenir compte de la population,
  clé `(partie, tour, "conversion", "conflit_de_foi", monde, 0)`, distribution
  dans l’ordre des identifiants de Foi ; le gagnant garde au plus la population,
  les convertis des autres Foi redeviennent des non-convertis. Événements
  `conversion`, `conflit_de_foi`, `convertis_perdus`.
- **Capture** ([NBL-D48](../decisions/missionnaire.md#nbl-d48--la-capture-par-conversion-prime-sur-la-capture-ordinaire-acceptée-le-12-décembre-2026)) :
  un monde entièrement converti passe à sa Foi avec ses protections
  (`capture_conversion`), même disputé, et ne peut être pris ni neutralisé par
  la capture ordinaire, y compris une mine disputée ; un monde partiellement
  converti reste soumis à la capture ordinaire et garde ses convertis. Les
  enveloppes vides d’un monde entièrement converti suivent D15 (attribution au
  seul camp en guerre, protections du Missionnaire comprises, en guerre chez
  lui ; neutres si plusieurs camps), y compris une enveloppe tierce sur un monde
  protégé (`capture_flotte_vide`), au lieu des refus de la base.
- **Mondes de Foi** ([NBL-D52](../decisions/missionnaire.md#nbl-d52--un-monde-de-foi-suit-les-règles-complètes-de-capture-acceptée-le-13-décembre-2026)) : un monde où des convertis sont présents après
  l’étape de conversion, ou où un conflit de Foi a eu lieu, suit aussi D15 pour
  ses enveloppes, et une mine disputée y est neutralisée comme dans
  `neutralisation-mines/1` (`_remove_mine_possession` : stock et capacité
  acquise conservés, compteur perdu). Une autre Foi qui gagne le conflit au tour
  suivant une prise ne fait donc pas sortir de la tranche.
- **Mines** ([NBL-D50](../decisions/missionnaire.md#nbl-d50--mine-prise-par-conversion-et-blocage-repris-à-la-capture-acceptée-le-12-décembre-2026)) : une
  mine prise par conversion, possédée ou neutre, suit D09 comme une capture
  ordinaire de la base (`_start_mine_possession`) : compteur 1, capacité et
  stock conservés, ni croissance, ni extraction, ni palier au tour de la prise.
  Les convertis travaillent la mine comme les autres habitants (D08). La
  main-d’œuvre locale de [NBL-D13](../decisions/mondes.md#nbl-d13--population-locale-disponible-pour-la-mine-acceptée-le-7-décembre-2026)
  est reprise seule (`local_mining_workforce_supported`, comme
  `explorateur-meva-mines/1`) : l’extraction réduit les industries actives,
  l’activité retenue limite le budget du tour suivant et elle est publiée au
  propriétaire (`ActiveIndustryMineDetails`, `ConvertedActiveIndustryMineDetails`).
- **Blocage industriel** (§ IV.7 pp. 21–22, NBL-D07, [NBL-D50](../decisions/missionnaire.md#nbl-d50--mine-prise-par-conversion-et-blocage-repris-à-la-capture-acceptée-le-12-décembre-2026), [NBL-D51](../decisions/mondes.md#nbl-d51--blocage-dune-mine-dans-missionnaire-conversion1-acceptée-le-12-décembre-2026)) :
  les VC en guerre sur un monde industriel d’un autre joueur, mine comprise
  (D51), bloquent sa production comme ceux de toute classe ; ceux du
  Missionnaire convertissent aussi. À la mise au point d’une mine, croissance
  et extraction ignorent le blocage ; les industries actives sont l’activité D13
  moins les UP bloquées (D51), publiées et comptées comme sur un monde ordinaire.
  Le relevé du poids 1 fixe le budget des UP ; à l’étape de capture, un monde qui
  change de propriétaire (conversion, capture ordinaire ou neutralisation), mine
  comprise, reprend son relevé face au nouveau propriétaire pour l’activité de
  la mise au point, au lieu du refus `blocage_industriel_variable_hors_tranche`
  que la base opposait avant NBL-D55. Tout monde dont une flotte change à cette étape (enveloppe
  attribuée ou rendue neutre, D15 sur un monde de D48 ou de D52, ou enveloppe
  sans camp en guerre) est repris de même : l’orbite change, pas le budget.
- **Population** : la surpopulation d’ouverture tire la catégorie de chaque
  excédentaire au prorata N / C (`opening_losses`, clé
  `surpopulation_categorie`), avant sa chance sur deux de mourir (clé
  historique `surpopulation`, inchangée sans convertis) ; événement
  `mortalite_convertis`. Un monde vidé perd propriétaire et convertis. Le
  dépôt de « E x N » tient compte du pire cas (tous les excédentaires
  non convertis meurent) pour garder la parité avec la garde de D46 à la
  résolution. Constructions, industries, recherche, logistique, sondage, fuite
  et tirs ne changent pas l’effectif ; la croissance suit M2. Aucun ordre de la
  base ne tue de population : le tir sur protections ne détruit que des VI et
  des VP, les tirs de flotte que des vaisseaux et des MP ; pas de bombe, de
  robots ni de pillage. Aucun martyr n’est donc possible.
- **Visibilité** ([NBL-D49](../decisions/missionnaire.md#nbl-d49--ce-que-les-convertis-et-la-perte-dun-monde-font-voir-acceptée-le-12-décembre-2026)) :
  le Missionnaire voit les mondes où sont ses convertis en fin de tour et ceux
  où il en a perdu ; l’ancien propriétaire voit le monde qu’il perd par
  conversion. Le motif `convertis` (D47) ne porte donc que sur des mondes que
  le Missionnaire voit. Les convertis sont publiés sur tous les détails de la
  base : `ConvertedWorldDetails`, `ConvertedIndustryWorldDetails` (monde du
  lecteur), `ConvertedMiningWorldDetails` et `ConvertedIndustryMineDetails`
  (mines à compteur, `MiningWorld`).
- **Pilote** : `provision_pilot` amorce le profil avec `converts=()` ; une
  flotte mise en guerre sur le monde de départ y fait apparaître des convertis.

Restent hors tranche, sans résultat partiel :

- tout tir direct, conditionnel ou sur protections d’un Missionnaire
  (`tir_du_missionnaire_hors_tranche`), au dépôt comme à la résolution : ses
  destructions coûteraient des points (§ VI.4 p. 29, M6) ; le brouillon ne les
  propose pas ;
- le Jihad, les martyrs et les pénalités de destruction (M6, M7) ; le tir d’un
  autre joueur sur une flotte ou les protections du Missionnaire ne coûte que
  des vaisseaux ;
- la déconversion (M5), « C x C », « D x C » ; « E x C » et « E x P » (livrés
  par M4 dans un profil distinct), émigrer des convertis restant refusé au
  dépôt et à la résolution dans ce profil (D46) ;
- le pillage, les cadeaux de monde, les alliances et les tirs sélectifs des
  VP, absents de la base ; l’espionnage des convertis.

Limites de la base `mines-conventions/1`, inchangées et refusées à la
résolution comme dans la base, sans contrôle au dépôt (« un dépôt recevable ne
promet pas que le budget officiel suffira », [M09d](blocage-industriel.md)).
Depuis D52, aucune n’est atteinte par la seule conversion : un tour sans ordre
se résout, même quand une autre Foi gagne le conflit après une prise par
conversion (recette sur trois tours ci-dessous). Avant D52, ce cas levait
`neutralisation_miniere_hors_tranche` ou `enveloppe_plusieurs_camps_hors_tranche`.
Un cas étroit subsiste. Il faut d’abord un tour avec ordres : une émigration
au-delà du plafond vers un monde disputé, qui porte peu de convertis et une
enveloppe neutralisée sous D52. Au tour suivant, la surpopulation d’ouverture
peut tuer les derniers convertis. Le monde n’est alors plus un monde de Foi,
et la garde de la base `enveloppe_plusieurs_camps_hors_tranche` reprend
jusqu’à ce qu’un camp quitte l’orbite.

- un relevé de blocage qui change en cours de tour hors de l’étape de capture
  (arrivée ou départ d’une flotte, construction, sondage, tir, émigration
  `emigration_et_blocage_hors_tranche`, désormais aussi sur une mine bloquée),
  et un budget bloqué inférieur à celui que l’aperçu, qui ignore les postures
  adverses, a accepté (`budget_de_production_insuffisant`). Depuis
  [NBL-D160](../decisions/deroulement-du-tour.md#nbl-d160--lot-p7--budget-du-poids-1-insuffisant-ordres-exécutés-par-poids-puis-dans-lordre-de-saisie-acceptée-le-14-décembre-2026),
  seuls les ordres qui ne tiennent plus dans ce budget sont refusés
  (`budget_du_poids_1_insuffisant`), et non plus le tour ;
- les enveloppes vides d’un monde sans converti ni conflit de Foi : enveloppe
  tierce sur un monde protégé, plusieurs camps, protections neutres, posture
  d’une enveloppe attribuée (D15 n’est repris que par D48 et D52) ;
- la surpopulation d’une mine (`surpopulation_et_mine_hors_tranche`) et la
  neutralisation d’une mine disputée sans converti ni conflit de Foi.

La [recette](../../tests/regles/test_missionnaire_conversion.py) couvre l’arrondi et
son tirage borné, les exemples R02 du conflit (60/40 → 70 %, 10/5/3 →
78/22/0 %), les exclusions (paix, VT, VI, autres classes), la capture avec
protections, D48, la prise d’une mine par conversion (D09) et d’une mine
disputée, le blocage et sa reprise à la capture (D50), la surpopulation au
prorata, les refus avec parité dépôt et résolution, D49 et l’absence de fuite
vers les tiers, le rejeu et l’ordre de saisie, le point de reprise, un pilote
durable sur deux tours et l’égalité avec la base sans effet du Missionnaire
(inchangée par D13 : les mines de ces cas n’ont pas d’industrie limitée par
l’extraction). Elle couvre aussi les enveloppes d’un monde pris par conversion
(D48, D15), le blocage d’une mine au tour suivant une prise et ses industries
actives comptées comme sur un monde ordinaire (D51), la reprise du relevé d’une
mine prise à l’étape de capture, la main-d’œuvre D13 d’une mine prise par
conversion, et les deux cas de D52 sur trois tours (mine reprise par une autre
Foi puis neutralisée, enveloppe restée neutre).
Un test de non-régression tire 400 petites galaxies (mines, mondes
industriels, convertis, flottes en guerre de deux Missionnaires et de deux
Empereurs, ordres aléatoires déposés par `GameTurns.submit`) : un lot accepté
ne lève jamais un refus propre au Missionnaire, et ne lève à la résolution
que si la base refuse aussi le même lot gelé (Missionnaires joués en
Empereurs, sans convertis). Un second tirage de 2 000 galaxies ajoute
protections, mines industrielles, enveloppes vides (joueurs et neutres),
transferts qui vident des flottes et un ou deux duels de Foi (VC en guerre de
deux Missionnaires sur le même monde, souvent une mine sans protection, avec
un Empereur en guerre et une enveloppe), puis joue deux tours sans ordre ; le
premier tour est joué avec ordres une fois sur deux. Au premier tour, M3 ne
refuse que si la base refuse aussi (même code, ou code d’une limite plus
précoce de la base : blocage d’une mine au poids 1, autre monde fautif à
l’étape de capture) ; aux deux tours sans ordre, M3 ne refuse jamais. Les
tirages dépendent de la galaxie et du tour. Sur ce tirage, 1 110 premiers tours
se résolvent (dont 1 098 que la base refuse) et les 1 110 deuxièmes et
troisièmes tours aussi, avec, sur ces deux tours, 3 791 conflits de Foi,
233 Foi supplantées, 834 prises par conversion, 9 mines neutralisées,
65 enveloppes attribuées ou rendues neutres, 1 094 blocages de mines et
2 135 activités de mines réduites (D13 ou blocage). Sans D52, cinq tours sans
ordre du même tirage sont refusés.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_missionnaire_conversion.py -v
```


## M4 — Profil `missionnaire-emigration/1`

Ce profil optatif reprend M3 (`missionnaire-conversion/1`, sur la base
`mines-conventions/1`) sans autre mécanique et y raccorde les deux ordres
d’émigration manquants de R02 § IV.2 pp. 14–15. Les autres profils, M3
compris, ne changent pas et refusent ces ordres (`ordre_hors_tranche`) au
dépôt comme à la résolution. Classes admises, maillons, refus et limites :
ceux de M3.

| Ordre structuré | Code historique | Poids |
| --- | --- | --- |
| `emigrer_non_convertis` (inchangé) | `M_m E x N M_n` | 5 |
| `emigrer_convertis` | `M_m E x C M_n` | 5 |
| `emigrer_populations` | `M_m E x P M_n` | 5 |

- **Qui donne l’ordre** : le propriétaire du monde de départ, comme pour
  « E x N » (liaison, budget de 1 UP par population, monde non vidé). Il peut
  émigrer des convertis d’une autre Foi ; le Missionnaire ne peut pas émigrer
  ses convertis d’un monde qu’il ne possède pas.
- **Foi des convertis émigrés** ([NBL-D54](../decisions/missionnaire.md#nbl-d54--les-convertis-émigrés-restent-à-leur-foi-acceptée-le-13-décembre-2026)) :
  au poids 5, ils comptent pour leur Foi, réputée avoir émigré ; sur un monde
  neutre, la majorité capture et l’égalité laisse le monde neutre
  (`capture_emigration` au nom de la Foi). Événement `emigration_convertis`
  (monde, Foi, destination, nombre), en plus de `emigration` au nom du donneur
  d’ordre.
- **« E x P »** ([NBL-D53](../decisions/missionnaire.md#nbl-d53--répartition-de--e-x-p--au-prorata-acceptée-le-13-décembre-2026)) :
  prorata N / C de ce que laissent les « E x N » et « E x C » du même monde,
  arrondi déterministe (demi-unité aux non-convertis), cumulé dans l’ordre des
  identifiants. M_15, 86 habitants dont 12 convertis : « E 43 P » emmène 37 N
  et 6 C. Sans converti, « E x P » vaut « E x N ».
- **Arrivée** (NBL-D54) : les convertis rejoignent ceux de leur Foi. Une autre
  Foi présente, ou deux Foi arrivées au même tour, entrent dans le conflit A3
  de l’étape « Conversion » (`resolve_faith`, mêmes clés de tirage que M3) ;
  les perdants redeviennent non-convertis (`convertis_perdus`, un événement par
  Foi perdante). Puis D48 et D52 s’appliquent à l’étape de capture.
- **Parité dépôt / résolution** : `knowledge.validate` refuse, par monde,
  « E x N » au-delà des non-convertis connus (`emigration_non_convertis_insuffisants`)
  et « E x C » au-delà des convertis connus (`emigration_convertis_insuffisants`),
  chacun dans le pire cas de la surpopulation d’ouverture (tous les
  excédentaires tirés dans cette catégorie, puis morts). La résolution garde les
  mêmes règles sous les mêmes codes, plus `emigration_populations_insuffisantes`,
  que le budget du poids 3 rend inatteignable. Les autres gardes d’émigration de
  la base restent celles de M3.
- **Capture potentielle au dépôt** (NBL-D54) : une cible neutre ou inconnue ne
  compte comme capture potentielle du donneur (transferts depuis ce monde,
  chargements de MP, conversions VP → VI) que si ses propres émigrants
  l’emportent strictement sur la part de chaque autre Foi de son lot, calculée
  avec D53 (`emigration_parts`, la fonction de la résolution) dans tous les cas
  de surpopulation d’ouverture. Égalité ou Foi gagnante : un transfert de VC
  vers les VI ou VP de ce monde est refusé au dépôt
  (`protection_de_monde_neutre_hors_tranche`, le code de la résolution), au lieu
  d’un refus du tour gelé (égalité) ou de protections données au monde de la Foi.
  Ce refus vaut aussi pour un monde neutre sans émigration, dans ce profil
  seulement.
- **Coût industriel du Missionnaire** (R02 § IV.5 p. 20 : 5 UP, 5 VI) : publié
  à l’aperçu comme celui des autres classes, dans tous les profils du
  Missionnaire ; « C 1 I » et « C 4 VP » sur un budget de 8 UP sont refusés au
  dépôt (`budget_connu_insuffisant`), au lieu de la seule condition
  `cout_classe_non_publie` suivie d’un refus à la résolution.
- **Points et visibilité** : inchangés (D45 à D49), lus sur l’état final. Le
  donneur d’ordre voit le monde d’arrivée comme pour toute émigration, et rien
  de plus (mêmes mondes décrits qu’avec « E x N ») ; la Foi le voit par ses
  convertis présents ou perdus (D49) ; les tiers n’apprennent rien.
- **Pilote** : `provision_pilot` amorce le profil comme M3 ; le dépôt durable
  et les points de reprise transportent les nouveaux ordres sans changement de
  format.

Restent hors tranche :

- **chargement et déchargement de populations** (« C x N », « C x C »,
  « C x P », « D x N », « D x C », « D x P ») : aucune base ne transporte de
  population dans les flottes (`Fleet` ne porte que des MP), ni ne connaît le
  déchargement d’une population au poids 5 ou le chargement au poids 13 avec ses
  conflits. Les raccorder suppose d’abord une cargaison de populations pour
  toutes les classes : depuis le lot C1 ([plan](cargaison-populations.md),
  NBL-D108 à NBL-D113), « C x N » et « D x N » existent dans la seule chaîne du
  Robotron (`cargaison-populations/1`) ; les convertis sont le lot C5
  (`missionnaire-cargaison/1`, ci-dessous), maillon du Missionnaire qui reprend
  `population_cargo_supported`, avec le prorata de D53 pour « C x P » et
  « D x P » ;
- l’émigration de robots (« E x R ») et vers un trou noir (refusée par la base,
  comme dans M3) ;
- ~~le brouillon web ne propose pas encore « E x C » ni « E x P »~~ : *levé par
  le lot Q, bloc F (Q40, NBL-D262)* : le brouillon les propose depuis son monde
  non robotisé (« E x C » seulement avec des convertis publiés), et le même
  `knowledge.validate` qu’au dépôt les juge ;
- les émigrants d’un autre joueur vers la même cible restent une condition
  vérifiée au poids 5, comme dans la base : une égalité avec eux peut encore
  laisser neutre un monde où le donneur a déposé des protections
  (`protection_de_monde_neutre_hors_tranche` à la résolution). Les autres profils
  à transferts étendus acceptent toujours au dépôt un transfert vers les
  protections d’un monde neutre, que leur résolution refuse ;
- les limites de la base et de M3, inchangées (blocage variable, enveloppes
  hors D15, surpopulation d’une mine, etc.).

La [recette](../../tests/regles/test_missionnaire_emigration.py) couvre les exemples de
§ IV.2 (capture d’un monde neutre par la Foi des convertis émigrés par un autre
joueur, majorité, égalité et autre émigrant), le prorata de « E x P » et ses
arrondis, la fusion avec la même Foi et les conflits à l’arrivée (monde d’un
tiers, deux Foi sur un monde neutre), la visibilité comparée à « E x N », les
refus avec parité (pire cas de surpopulation, somme des ordres d’un monde,
monde sans converti, non-propriétaire, monde vidé), l’aperçu, l’égalité avec M3
sans ordre M4 (150 galaxies, dépôts et résultats identiques), le rejeu et
l’ordre de saisie, un point de reprise et un pilote durable sur deux tours (le
Missionnaire émigre son converti et prend un monde neutre), la capture potentielle
au dépôt (égalité, Foi gagnante, donneur devant, plusieurs mondes de départ, pire
cas de surpopulation, chargements et transferts depuis la cible), le coût
industriel du Missionnaire et les libellés du brouillon. Un tirage de
1 200 petites galaxies (`faith_state` de M3, mondes possédés capables
d’émigrer, ordres « E x N », « E x C », « E x P » et postures déposés par
`GameTurns.submit`, avec un second dépôt sans les ordres refusés) joue trois
tours, les deux derniers sans ordre : au tour 4, M4 ne refuse que ce que la
base refuse aussi pour les mêmes quantités en « E x N » ; aux tours 5 et 6, rien
n’est refusé. Sur ce tirage, 930 tours 4 se résolvent (270 refusés par les
limites de la base, aucun par M4), puis 930 tours 5 et 930 tours 6 ; 132 ordres
« E x C » et 107 « E x P » acceptés, 84 arrivées de convertis, 21 captures par la
Foi, 31 conflits de Foi à l’arrivée, 44 refus M4 au dépôt. Un second tirage de
1 200 galaxies (`FleetFuzzTests`) ajoute des déplacements, des transferts de VC
vers les VI ou VP du monde d’orbite et entre flottes, et des flottes en guerre
en orbite de mondes neutres voisins, que le donneur vise souvent par
émigration ; il joue deux tours, le second sans ordre. Les ordres qui
toucheraient un monde industriel assiégé sont écartés (limite de la base
`blocage_industriel_variable_hors_tranche`). Sur ce tirage, 935 tours 4 se
résolvent (265 refusés par les limites de la base, aucun par M4 ni par une
protection de monde neutre), puis 935 tours 5 ; 1 330 transferts vers les
protections d’un monde neutre refusés au dépôt, 536 transferts vers protections
et 622 entre flottes acceptés, 438 déplacements, 185 ordres « E x C » ou
« E x P », 14 captures par la Foi et 9 mondes pris au poids 5 avec des
protections déposées.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_missionnaire_emigration.py -v
```


## M5 — Profil `missionnaire-deconversion/1`

Ce profil optatif reprend M4 (`missionnaire-emigration/1`, donc M3 et la base
`mines-conventions/1`) et y raccorde le déchargement de produits de
consommation de R02 § V.3 p. 24 et § VI.4.3 p. 31. Les autres profils, M4
compris, ne changent pas et refusent l’ordre (`ordre_hors_tranche`) au dépôt
comme à la résolution ; la matrice des `*_supported` et d’`action_supported`
de tous les profils est identique avant et après le lot. Classes admises : celles
de M3 et M4 (Empereur, Antiquaire, Missionnaire).

| Ordre structuré | Code historique | Poids |
| --- | --- | --- |
| `decharger_mp` (inchangé) | `F_f D (x) MP` | 8 |
| `decharger_pc` | `F_f D (x) PC` | 9, puis « Résolution des déchargements de PC » |

- **Qui et où** ([NBL-D56](../decisions/missionnaire.md#nbl-d56--qui-décharge-des-pc-où-et-combien-acceptée-le-13-décembre-2026)) :
  le propriétaire de la flotte, quelle que soit sa classe, sur le monde
  ordinaire de son orbite, possédé, étranger, neutre ou inhabité (« Il est
  possible de décharger des MP sur n’importe quel monde »). Sans quantité, toute
  la cargaison restante après le poids 8. Un seul ordre de PC par flotte. Les PC
  sont consommés et ne vont jamais au stock du monde.
- **Tirages** ([NBL-D57](../decisions/missionnaire.md#nbl-d57--un-tirage-par-pc-monde-par-monde-acceptée-le-13-décembre-2026)) :
  les PC d’un monde sont mis en commun et numérotés par identifiant de flotte ;
  un tirage de borne 2 par PC (succès sur 0, clé `(partie, tour, "9",
  "deconversion", monde, rang)`), jusqu’au dernier converti ; ensuite, ou sans
  converti, aucun tirage. Plusieurs Foi présentes après le poids 5 : le converti
  perdu est tiré uniformément parmi les restants (clé `deconversion_foi`). Le
  résultat ne dépend pas de l’ordre de saisie. Événements internes
  `dechargement_pc` (flotte), `pc_efficaces` (flotte) et `deconversion` (monde,
  Foi), et un instantané de phase « 9 ».
- **Monde déconverti** ([NBL-D58](../decisions/missionnaire.md#nbl-d58--monde-déconverti-et-règles-complètes-de-capture-acceptée-le-13-décembre-2026)) :
  le propriétaire ne change pas au poids 9 ; l’étape « Conversion » peut rendre
  le monde de nouveau entièrement converti ; sinon D48 ne le protège plus et la
  capture ordinaire s’applique, convertis conservés. Les règles complètes de
  capture (D15, neutralisation d’une mine disputée, protections du neutre) valent
  pour tous les mondes de ce profil, pour qu’aucun tour sans ordre ne retombe sous
  les gardes de la base après la disparition des convertis d’un monde.
- **Points** (§ VI.7 p. 35) : +15 par PC efficace et +1 par PC inutilisé ne
  reviennent qu’au Marchand, que la base n’admet pas (`classe_hors_tranche`) ;
  ces points restent hors tranche et aucun cas atteignable ne donne de résultat
  faux. Aucune autre classe ne marque de point pour des PC ; les motifs du
  Missionnaire (D45, D47) se lisent toujours sur l’état final.
- **Parité dépôt / résolution** : `knowledge.validate` refuse une quantité qui
  dépasse la cargaison connue moins les MP du poids 8, dans le pire cas du
  sondage du poids 2 (D10), sous le code de la résolution
  (`cargaison_pc_insuffisante`) ; une flotte absente ou d’un autre joueur
  (`flotte_logistique_non_autorisee` au dépôt, `logistique_flotte_non_possedee`
  à la résolution) ; deux ordres de PC d’une flotte (`ordres_mp_multiples_hors_tranche`).
  Les PC libèrent la place que les transferts du poids 11 vérifient.
- **Visibilité** (NBL-D49) : la Foi qui perd des convertis par déconversion voit
  l’état final du monde, même sans converti restant ni flotte ; l’auteur ne voit
  que le résultat de son ordre et le monde de son orbite ; les tiers n’apprennent
  rien (rapports identiques avec ou sans PC). Le marqueur historique « PC=2 » et
  l’indicateur « D » de flotte ne sont pas publiés.
- **Aperçu et brouillon** : conditions `cargaison_disponible_au_poids_9`,
  `orbite_avant_deplacement` et `deconversion_aleatoire` ; le brouillon affiche
  l’ordre et explique ses refus. *Lot Q, bloc F (Q40, NBL-D262)* : il le propose
  aussi, pour toute flotte propre qui porte des MP, quantité facultative.

Restent hors tranche : les points du Marchand et le Marchand lui-même dans cette
base ; le chargement et le déchargement de populations (M4) ; l’indication
publique des PC déchargés ; le Jihad, les martyrs et les pénalités (M6, M7) ; les
limites de la base et de M3, inchangées hors de l’étape de capture (blocage
variable, surpopulation d’une mine, etc.).

La [recette](../../tests/regles/test_missionnaire_deconversion.py) couvre l’exemple chiffré
de D57, la cargaison entière sans quantité, les PC sans converti (monde peuplé ou
vide), toutes les classes sur tout monde, l’ordre sans cargaison restante,
plusieurs flottes sur un monde (rangs indépendants des identifiants d’ordre),
plusieurs Foi après une émigration de convertis, le monde entièrement converti
pris par capture ordinaire, tenu par ses protections ou reconverti, les enveloppes
d’un monde déconverti au tour suivant (D58, refus de M4 sur le même état), les
refus avec parité (cargaison, poids 8, sondage, flotte, doublon), les transferts,
l’aperçu, les libellés, l’absence de points, la visibilité de la Foi et des tiers,
le rejeu et l’ordre de saisie, un point de reprise et un pilote durable sur deux
tours (chargement de MP, puis PC). Sans ordre M5, 150 galaxies donnent les mêmes
diagnostics de dépôt qu’en M4 et, pour les 126 lots que M4 résout, le même
résultat (sans l’instantané « 9 ») ; 22 lots refusés par M4 à l’étape de capture
se résolvent (D58), 2 sont refusés à l’identique. Un tirage de 500 galaxies
(`emigration_state` de M4 avec cargaisons et flottes porteuses sur des mondes de
Foi ; ordres de M4, PC, MP et sondages déposés par `GameTurns.submit`, avec un
second dépôt sans les ordres refusés) joue trois tours, les deux derniers sans
ordre : 495 tours 4 se résolvent, les 5 autres sont aussi refusés par M4 sans les
PC (limites de la base), puis 495 tours 5 et 495 tours 6 ; 1 719 ordres de PC,
1 573 déconversions, 7 361 PC inutilisés, 101 mondes entièrement déconvertis,
13 mondes entièrement convertis qui ne le sont plus, 448 refus M5 au dépôt.
Le tirage n’atteint pas plusieurs Foi au poids 9, couvertes par les cas unitaires.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_missionnaire_deconversion.py -v
```


## M6 — Profil `missionnaire-penalites/1`

Ce profil optatif reprend M5 (`missionnaire-deconversion/1`, donc M4, M3 et la
base `mines-conventions/1`) et y admet les tirs du Missionnaire, avec leur prix
en points (R02 § VI.4 p. 29). Il n’ajoute aucun ordre : tir direct, tir
conditionnel et tir sur protections existent déjà dans la base ; seul le refus
`tir_du_missionnaire_hors_tranche` tombe, au dépôt (`GameTurns.submit`) comme à
la résolution. M3, M4 et M5 le gardent. La matrice des `*_supported` et
d’`action_supported` des 86 autres profils est identique avant et après le lot ;
celle de M6 est celle de M5 plus `missionary_penalties_supported`. Le nom
« pénalités » plutôt que « martyrs » dit ce que livre la tranche : les martyrs
restent hors tranche.

- **Pénalité** ([NBL-D59](../decisions/missionnaire.md#nbl-d59--ce-que-le-missionnaire-paie-pour-ses-tirs-acceptée-le-13-décembre-2026)) : 1 point par vaisseau que le Missionnaire détruit au
  poids 14 : VC et VT d’une flotte (tir isolé, direct ou conditionnel
  déclenché), VI et VP d’un monde (tir sur protections). Les MP perdues avec une
  cargaison, les vaisseaux qu’il perd lui-même et les tirs non déclenchés ne
  coûtent rien. Une autre Foi n’est pas une exception.
- **Tir concentré** ([NBL-D60](../decisions/missionnaire.md#nbl-d60--part-du-missionnaire-dans-un-tir-concentré-acceptée-le-13-décembre-2026)) : la perte commune de D11 est répartie entre les
  flottes tireuses au prorata de leur puissance exacte (VC × CAtt + VT × 30), par
  plus forts restes, égalités dans l’ordre des identifiants de flotte
  (`split_grouped_loss`). Sans tirage, indépendant de l’ordre de saisie.
- **Motif et rapport** : `destructions_en_combat` (« Destructions en combat »),
  négatif, publié dans le seul rapport privé du Missionnaire, et seulement s’il
  n’est pas nul. Une trace interne `destruction_du_missionnaire` (flotte
  tireuse, cible, nombre) n’est publiée à personne. Les pertes restent
  publiées comme dans la base (`perte_vc_combat`, etc.).
- **Jihad** (M7) : absent ; l’exception « sauf Jihad » ne s’applique jamais.
  `destruction_penalties` reçoit le joueur visé de chaque destruction et une
  table des cibles de Jihad, toujours vide dans ce profil : M7 n’aura qu’à la
  remplir et à ajouter ses 2 points.
- **Martyrs** ([NBL-D61](decisions-des-lots.md#nbl-d61--martyrs-et-tir-sélectif-des-vp-hors-tranche-acceptée-le-13-décembre-2026)) : aucun ordre de la base ne tue de population ni ne
  détruit d’industrie ; tir sur les populations ou les industries, tir sélectif
  des VP, bombe, robots et pillage sont absents ou refusés (`ordre_hors_tranche`)
  au dépôt et à la résolution. Les populations et les convertis ne changent pas
  au poids 14 ; la surpopulation d’ouverture (`mortalite_convertis`) n’est pas un
  martyr. Les convertis tués, le jour où un ordre en tuera, seront publiés comme
  le reste de la population, et vus par leur Foi selon D49.
- **Parité** : aucun code nouveau. Les limites de combat de la base
  (`combat_flotte_detruite_hors_tranche`, `tirs_concentres_protections_hors_tranche`,
  `repartition_protections_mixtes_hors_tranche`, `blocage_industriel_variable_hors_tranche`,
  etc.) valent pour le Missionnaire comme pour un Empereur, sans contrôle de plus
  au dépôt que dans la base.
- **Points des autres classes** : inchangés ; un même tir par un Empereur ne
  coûte rien et laisse les scores de tous les autres joueurs identiques.
- **Brouillon et aperçu** : le brouillon propose au Missionnaire les tirs de la
  base ; l’aperçu les accepte avec les mêmes conditions que pour les autres
  classes.
- **Pilote** : `provision_pilot` amorce le profil comme M5 ; points de reprise
  et dépôt durable sans changement de format.

Restent hors tranche : les martyrs, la pénalité pour une population ou une
industrie détruite et le tir sélectif des VP (D61) ; le Jihad et ses bonus (M7) ;
la bombe ; les limites de la base, de M3 et de M5, inchangées.

La [recette](../../tests/regles/test_missionnaire_martyrs.py) couvre le tir direct, le tir
conditionnel déclenché ou non, le tir sur VP et sur VI, la cargaison perdue,
le tir sur une autre Foi, le point d’extension du Jihad, l’égalité des scores des
autres classes, la répartition D60 (primitive, Missionnaire et Empereur, deux
Missionnaires, égalité), l’absence de toute mort au poids 14, la surpopulation
sans martyr, les refus de la bombe, des robots et du pillage, le refus maintenu
dans M3, M4 et M5 (dépôt et résolution), le brouillon, l’aperçu, la visibilité,
le rejeu et l’ordre de saisie, un point de reprise et un pilote durable sur
quatre tours (deux flottes se rejoignent en trois tours, le Missionnaire tire au
quatrième et perd 1 point). Sans tir du Missionnaire, 120 galaxies (ordres de M5
et tirs d’Empereurs) donnent les mêmes diagnostics de dépôt et le même résultat
qu’en M5. Un tirage de 500 galaxies (`deconversion_state` de M5 avec une ou deux
arènes ; tirs directs, conditionnels et sur protections, postures, sondages et
PC déposés par `GameTurns.submit`, avec un second dépôt sans les ordres refusés)
joue trois tours, les deux derniers sans ordre : 425 tours 4 se résolvent ; les
75 autres sont refusés par une limite de la base, avec le même code pour M5 où
les Missionnaires jouent en Empereurs sans convertis ; puis 425 tours 5 et 425
tours 6. Sur ce tirage : 169 tirs du Missionnaire acceptés, 46 pénalités, 169
points perdus, 7 tirs concentrés avec un Missionnaire, 6 protections détruites
par un Missionnaire.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_missionnaire_martyrs.py -v
```


## M7 — Profil `missionnaire-jihad/1`

Ce profil optatif reprend M6 (`missionnaire-penalites/1`, donc M5, M4, M3 et la
base `mines-conventions/1`) et y raccorde le Jihad de R02 § VI.4 et § VI.4.1
p. 29. Les autres profils, M6 compris, ne changent pas et refusent l’ordre
(`ordre_hors_tranche`) au dépôt comme à la résolution, et tout registre de Jihad
(`jihad_hors_tranche`). La matrice des `*_supported` et d’`action_supported` des
87 autres profils est identique avant et après le lot ; celle de M7 est celle de
M6 plus `missionary_jihad_supported` et `declarer_jihad`. Classes admises :
celles de M3 à M6 (Empereur, Antiquaire, Missionnaire).

| Ordre structuré | Code historique | Poids |
| --- | --- | --- |
| `declarer_jihad` (sujet : le Missionnaire ; cible : pseudonyme d’un joueur rencontré) | `J:j` | 1 |

- **Déclaration** ([NBL-D62](../decisions/missionnaire.md#nbl-d62--lordre--jj--et-le-délai-de-cinq-tours-acceptée-le-13-décembre-2026)) : immédiatement active, elle remplace la
  précédente ; un seul Jihad par Missionnaire, sans ordre de levée. Nouvelle
  déclaration admise à partir du tour T + 5 (T : tour de la déclaration en cours) ;
  la même cible est toujours refusée ; un seul « J:j » par tour. La cible doit
  être un joueur rencontré (rencontres du rapport précédent) : un pseudonyme
  inconnu, le sien ou un joueur jamais rencontré reçoivent le même refus
  (`cible_de_jihad_non_autorisee`). Les autres refus ont le même code au dépôt et
  à la résolution : `jihad_reserve_au_missionnaire`, `jihad_deja_declare_a_cette_cible`,
  `changement_de_jihad_trop_tot`, `declarations_de_jihad_multiples`
  (`cible_de_jihad_invalide` à la résolution). Événement interne `declaration_jihad`.
- **Registre** : `Snapshot.jihad` et `Resolution.jihad` (`JihadLedger`) portent
  les Jihad (`Jihad(missionary, target, declared)`) et les compteurs de chaque
  monde (`WorldRecord(world, first_owner, possession)`), contrôlés à l’ouverture
  (`check_jihad_ledger`), dans le point de reprise, le dossier de rejeu et
  l’empreinte du lot gelé ; hors de M7, le champ vaut `None` et les empreintes
  historiques ne changent pas.
- **+4 en ATT** ([NBL-D63](../decisions/missionnaire.md#nbl-d63--le-4-en-att-ne-vaut-que-contre-la-cible-du-jihad-acceptée-le-13-décembre-2026)) : contre les flottes et les protections de la
  cible, dans les tirs directs, conditionnels, concentrés (et la répartition D60)
  et sur protections ; CAtt 157 et 173 aux niveaux 13 et 14. Pas de bonus contre
  un tiers, même sur un monde corrompu. Le dépôt refuse
  (`tir_en_jihad_destruction_complete_hors_tranche`) le tir direct ou
  conditionnel du Missionnaire sur une flotte de sa cible (registre d’ouverture
  ou déclaration du même lot) qui pourrait, au pire cas avec le +4, la vider :
  pertes au moins égales à sa taille publiée (`TotalFleet`), avec le DEF publié
  de la cible, sinon DEF 1, cargaison pleine et sans fuite. Le profil
  `missionnaire-cargaison/1` (lot C5, NBL-D134) étend cette garde à tous les
  tirs de toutes les classes sur une flotte d’autrui
  (`tir_destruction_complete_hors_tranche` hors de la cible du Jihad) ; M7 ne
  change pas. *Lot G* ([NBL-D191](decisions-des-lots.md#nbl-d191--lot-g--garde-du-combat-relâchée-destruction-complète-cible-vide-répartition-mixte-acceptée-le-17-décembre-2026)) :
  depuis P8 (NBL-D163), la base vide la flotte visée sans lever ; ces deux refus ne sont plus rendus.
- **Points** ([NBL-D64](../decisions/missionnaire.md#nbl-d64--points-du-jihad-et-vaisseaux-dun-monde-corrompu-acceptée-le-13-décembre-2026)) : +2 par vaisseau détruit de la cible, ou situé
  sur un monde corrompu par elle, sans la pénalité de D59 ; la pénalité reste due
  pour les autres. Motif `destructions_en_jihad` (« Destructions en Jihad »),
  publié au seul Missionnaire, s’il n’est pas nul ; trace interne
  `destruction_en_jihad`, publiée à personne. `destruction_penalties` reçoit la
  table des cibles. Chaque destruction porte le monde du tir (monde visé, ou
  orbite de la flotte visée avant les tirs) : la corruption ne le devine jamais
  depuis l’identifiant de la cible, qu’une flotte peut partager avec un monde.
- **Mondes corrompus** ([NBL-D65](../decisions/missionnaire.md#nbl-d65--compteurs-de-corruption-et-indication-dans-le-compte-rendu-acceptée-le-13-décembre-2026)) : premier propriétaire et tours de
  possession cumulés, amorcés au lancement (premier propriétaire = propriétaire
  actuel, aucun tour compté : exact au tour 1, mais un amorçage en cours de
  partie écrase le passé), augmentés à la mise au point. Le rapport du seul
  Missionnaire en Jihad porte `JihadIntel` (cible, tour de déclaration, premier
  tour de changement, mondes qu’il voit ce tour et que la cible a corrompus) ; la
  fiche web l’affiche sous le nom du monde. Les rapports des autres joueurs sont
  identiques avec ou sans Jihad.
- **Martyrs, populations, industries, bombe** ([NBL-D66](decisions-des-lots.md#nbl-d66--martyrs-populations-industries-et-bombe-du-jihad-hors-tranche-acceptée-le-13-décembre-2026)) : hors tranche,
  comme dans M6 (NBL-D61) : l’exception des martyrs « sauf si le tueur est la
  cible du Jihad » est sans objet, et la bombe n’est pas raccordée.
- **Aperçu et brouillon** : l’aperçu vérifie la rencontre et l’unicité, avec les
  conditions `jihad_actif_au_poids_1` et `remplace_le_jihad_precedent` ; le dépôt
  (`GameTurns.submit`) ajoute la classe et le délai, sur le registre d’ouverture.
  *Lot Q, bloc F (Q40, NBL-D262)* : le brouillon propose l’ordre au Missionnaire,
  parmi les ordres généraux, vers un joueur rencontré ; la classe et le délai
  restent vérifiés au dépôt.
- **Pilote** : `provision_pilot` amorce le registre ; `next_snapshot` le reporte ;
  l’ouverture d’un tour refuse un registre différent du résultat précédent
  (`registre_jihad_different_du_resultat`).

Restent hors tranche : les populations et industries détruites, les martyrs et la
bombe (D66) ; un formulaire de déclaration ; les limites de la base et de M3 à
M6, inchangées. Le +4 peut vider une flotte de la cible que M6 laisserait en
vie ; la base refuserait alors le tour à la résolution :
`combat_flotte_detruite_hors_tranche`, ou `fuite_flotte_detruite_hors_tranche`
si la flotte visée fuit. Le dépôt refuse donc ce tir quand, au pire cas, il
pourrait vider la flotte (D63) : DEF publié de la cible s’il est connu du
Missionnaire, sinon DEF 1 ; coefficient 70 des VT s’il est plus fort ;
cargaison pleine ; pas de fuite, qui divise la défense par deux et couvre donc
la variante de fuite ; ATT après la recherche ATT du lot ; constructions et
transferts du lot vers la flotte tireuse comptés comme des VC ; plusieurs
flottes du Missionnaire sur la même cible additionnées (D11). Reste la même
limite de base que M6 pour un tir sans bonus : ce que le dépôt d’un joueur ne
voit pas, transferts du poids 11 des autres joueurs (flotte visée allégée,
flotte du Missionnaire alimentée) et tirs concentrés de plusieurs joueurs sur
la même flotte ; la base refuse alors le tour à la résolution, comme M6.

La [recette](../../tests/regles/test_missionnaire_jihad.py) couvre la déclaration active le
tour même, le remplacement au tour T + 5 et son refus avant, la même cible, la
persistance sans ordre, les refus avec parité (soi-même, pseudonyme inconnu, autre
classe, doublon), la cible non rencontrée, l’aperçu ; le CAtt 13 et 14, ATT 10 → 14,
l’absence de bonus contre un tiers ou pour la cible, le tir conditionnel, le tir
concentré (D60), les protections de la cible et d’un monde corrompu d’un tiers ;
les points (+2, sans pénalité, pénalité maintenue ailleurs), les trois conditions
de corruption, la primitive, les scores inchangés des autres classes ; l’amorce
et l’incrément des compteurs, le premier preneur par émigration, des possessions
non consécutives, les registres invalides ; le rapport du Missionnaire et sa page
web, l’absence de fuite vers les autres joueurs et des traces internes ; le rejeu
et l’ordre de saisie ; un point de reprise et un pilote durable sur cinq tours
(refus avant la rencontre, rencontre au tour 3, Jihad et tir au tour 4 : +2 au
lieu de −1, refus de la même cible au tour 5). Sans Jihad, 70 galaxies de M6
donnent les mêmes diagnostics de dépôt et le même résultat qu’en M6. Un tirage de
300 galaxies (`combat_state` de M6 avec Jihad et compteurs aléatoires, au tour 4
ou au tour 9 ; postures, sondages, PC, tirs et « J:j » valides ou non, déposés par
`GameTurns.submit` avec un second dépôt sans les ordres refusés) joue trois
tours, les deux derniers sans ordre : 253 tours avec ordres se résolvent ; les
47 autres sont refusés à l’identique par M6 sur le même lot sans déclaration
(seul un tir concentré de plusieurs joueurs pourrait encore s’en écarter) ; puis
253 et 253 tours sans ordre. Sur ce tirage : 108 déclarations acceptées dont 28
changements, 288 refus M7 au dépôt, 45 vaisseaux détruits en Jihad (90 points),
dont 3 destructions sur un monde corrompu d’un tiers. La garde du dépôt est
couverte par le scénario de la revue (4 VC d’ATT 1 en Jihad contre E depuis le
tour 1, 3 VC d’E sur E0, « FM * FE » au tour 4 : refusé au dépôt, alors que la
résolution aurait levé `combat_flotte_detruite_hors_tranche`), une flotte assez
grosse (7 VC, admise), deux flottes du Missionnaire additionnées, la formule du
pire cas, et un tirage de 150 parties sur quatre tours (deux avec ordres, deux
sans ordre ; tirs et fuites aléatoires) où aucun lot accepté ne lève à la
résolution, hors des limites de base que M6 lève à l’identique ; ce tirage
échoue (fuite et combat) si la garde est retirée. Une flotte de P nommée « N »
(comme le monde neutre N) en orbite d’E0 rapporte +4 comme une flotte « FX ».

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_missionnaire_jihad.py -v
```

## C5 — Profil `missionnaire-cargaison/1`

Lot C5 du [plan de la cargaison de populations](cargaison-populations.md#lot-c5), décisions NBL-D130 à NBL-D135.
Maillon sur `missionnaire-jihad/1` (M1 à M7) qui reprend C1 et C2 (`population_cargo_supported`) et ajoute les
convertis transportés (`convert_cargo_supported`, champ `convert_cargo`).

- **Ordres** : « F_f C (x) C » et « F_f C (x) P » au poids 13, « F_f D (x) C » et « F_f D (x) P » au poids 5, avec
  « C x N » et « D x N » de C1, sur son propre monde seulement. « Un missionnaire est le seul à pouvoir charger ses
  convertis » (§ V.3 p. 24) : « C x C » est réservé au Missionnaire et à sa Foi ; « C x P » d’un autre joueur ne
  prend que des non-convertis. Un chargement et un déchargement au plus par flotte et par tour (NBL-D131).
- **Prorata** : « C x P » et « D x P » gardent le rapport N / C avec l’arrondi de D53 (NBL-D132). M0, 10 habitants
  dont 4 convertis : « C 5 P » emporte 3 N et 2 C.
- **Arrivée** : les convertis déchargés sont des émigrés de la Foi de la flotte (D54) : avec les convertis de sa
  Foi, ou en conflit A3 avec une autre Foi présente, à l’étape « Conversion » ; limite plafond + 10.
- **À bord** : ni conversion, ni « 1 point pour 10 convertis », ni déconversion par les PC (NBL-D133).
- **Combat** (NBL-D134) : perte d’une flotte chargée répartie N / C au prorata ; 2 points par martyr à la Foi,
  sauf converti tué par la cible de son Jihad ; Missionnaire tireur −1 par population détruite, +2 en Jihad ;
  Empereur et Antiquaire −1. FM (M) 2 VC + 6 VT, 4 N et 2 C, touché par 5 VC : 1 converti tué, M +2.
- **Hors tranche** (NBL-D135) : monde d’autrui ou neutre, déclarations « CP » / « DP », prise d’un monde vide,
  mines ; refus au dépôt (`cargaison_populations_monde_d_autrui_hors_tranche`,
  `cargaison_populations_et_mine_hors_tranche`) et à la résolution (refus motivé ou même code).
- **Visibilité** : le propriétaire seul voit ses convertis à bord (`[2,7N,3C]`) ; motif `martyrs` publié à la Foi.
- **Brouillon** (lot Q, bloc F, Q40, NBL-D262) : les quatre ordres, jusque-là admis sans être proposés, sont proposés
  sur son propre monde ordinaire et humain : « C x C » au seul Missionnaire, avec ses convertis publiés, « C x P » si
  la flotte a de la place, « D x C » et « D x P » pour une flotte qui porte des convertis ou des populations ;
  quantité facultative.

Mesures (NBL-D70, matrice, fuzz différentiel) : voir [le plan](cargaison-populations.md#mesures-du-lot-c5).

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_missionnaire_cargaison.py -v
```

## Lot « Martyrs » — Profil `missionnaire-tirs/1`

Maillon sur `missionnaire-cargaison/1` (C5) qui raccorde « F_f * P » et « F_f * I » du lot R9
([robotron.md](robotron.md#r9--profil-robotron-tirs1)) dans la chaîne du Missionnaire et lève, pour cette chaîne,
le hors tranche `martyrs_tir_populations_hors_tranche` de NBL-D151. Sources : R02 § VII.1.1 p. 36 (« sans distinction
de convertis et de non-convertis »), § VI.4 p. 29 (martyrs, pénalités, exception du Jihad), § VI.4.1 p. 29 (monde
corrompu), § VI.4.2 p. 30 (une flotte ne tire pas sélectivement), § VI.1 p. 27 et § VI.3 p. 28 (−1 par population),
§ VII.4 p. 44 (monde sans population neutre), § VIII.1 p. 47 (poids 14). Décisions
[NBL-D179 à NBL-D185](../decisions/missionnaire.md#nbl-d179--lot--martyrs---profil-missionnaire-tirs1-et-partage-n--c-acceptée-le-14-décembre-2026).

- **Profil** (NBL-D179) : `MISSIONARY_WORLD_FIRE_PROFILE`, prédicat de chaîne `missionary_world_fire_supported`
  (appelé par `missionary_population_cargo_supported`), mécanique `world_fire_martyrs_supported` ;
  `world_fire_supported` devient vrai dans ce profil. Même plan que R9 (`src/nebula/_world_fire_turn.py`, mêmes
  gardes et refus motivés) ; le paramètre optionnel `converted` de `plan_world_fire` et `faiths` de
  `world_fire_events` ne sont transmis que dans ce profil.
- **Partage N / C** (NBL-D179) : sur un monde qui porte des convertis d’une seule Foi au poids 14, la perte de
  populations (après les VP) se partage au prorata (`_split_cargo_loss`, arrondi de D53, demi-unité aux
  non-convertis) ; plusieurs tireurs : non-convertis et convertis partagés séparément au prorata de la puissance
  exacte (NBL-D60, comme NBL-D134). J0 (10 habitants dont 4 convertis de M) sous 10 VC d’E : 5 tués, 3 N et 2 C.
- **Martyrs** (NBL-D180) : 2 points par converti tué à sa Foi (motif `martyrs`, partagé avec la cargaison), sauf
  s’il est tué par sa propre Foi ou par la cible du Jihad de sa Foi.
- **Tireurs** (NBL-D181) : Missionnaire −1 par population (convertie ou non), industrie, VP ou VI détruits
  (D59), +2 en Jihad contre le propriétaire (D64) ; sur un monde corrompu par sa cible mais possédé par un tiers,
  +2 pour les populations et les VP ou VI, −1 pour les industries (§ VI.4.1 : « vaisseaux et populations »
  seulement) ; Empereur et Antiquaire
  −1 par population (`populations_detruites`), rien pour une industrie (comme R9).
- **Monde vidé** (NBL-D182) : neutre (NBL-D149) et retiré du registre des convertis ; un monde dont il ne reste que
  des convertis passe à leur Foi à l’étape de capture (D48). Les convertis restants entrent dans la conversion du
  même tour.
- **Hors tranche** (NBL-D183) : plusieurs Foi sur le monde visé au poids 14 (`martyrs_plusieurs_fois_hors_tranche`) ;
  refus au dépôt de « F_f * P » avec une émigration de convertis (« E x C », « E x P ») du même lot vers le monde visé
  (`tir_populations_et_emigration_convertis_hors_tranche`) ; ailleurs, information cachée. Mines, tir sur les
  protections et sur le monde ensemble, tir sélectif des VP : comme R9 (NBL-D151). Le point I2 (+4 en ATT aussi
  contre les tiers d’un monde corrompu) est tranché par le lot Q (NBL-D217) : NBL-D63 est confirmée, pas de +4 contre
  un tiers.
- **Point de reprise** (NBL-D184) : convertis au poids 14 lus de `convertis_avant_tir` et contrôlés (Foi de
  Missionnaire, bornes : population, et ouverture plus arrivées du tour ; ouverture inchangée si aucun évènement
  antérieur ne touche le monde ; entrée exigée si des convertis de l’ouverture n’ont pas pu partir), puis plan,
  partage N / C, martyrs, `populations_detruites`, traces de Jihad (aucune pour les industries d’un tiers) et borne
  de `destructions_en_combat` recalculés. Le registre final des convertis n’est pas contrôlé par la base (NBL-D184,
  toujours ouvert, NBL-D190) ; les convertis publiés d’un monde vu sont recoupés avec ce registre (NBL-D186).
- **Évènements internes** : `convertis_avant_tir`, `convertis_tues_par_tir`, `martyrs_tir_populations`.
- **Brouillon** (lot Q, bloc F, Q40, NBL-D262) : « F_f * P » et « F_f * I » sont proposés au Missionnaire comme dans
  R9, sur le monde d’orbite d’un autre joueur.

### Mesures du lot « Martyrs » (NBL-D185)

- **Matrice** (`/tmp/mardev/matrix.py`, `matrix_diff.py`) : 102 profils de `main` (e0ed28c), 19 686 cases,
  0 différence ; `missionnaire-tirs/1` = C5 + `world_fire_supported`, `missionary_world_fire_supported`,
  `world_fire_martyrs_supported`, `tir_populations`, `tir_industries`. Test : `ProfileTests` de
  `tests/test_missionnaire_tirs.py`.
- **NBL-D70** (`run_fuzz` de `tests/test_missionnaire_tirs.py`, `/tmp/mardev/run_fuzz.py`, graines 1 à 8, 400
  parties chacune, NBL-D185) : 15 044 lots acceptés, dont 7 934 avec un tir (12 384 tirs acceptés) ; 8 876 tirs sur
  les populations et 2 894 sur les industries appliqués, 23 454 populations tuées dont 11 517 convertis, 7 576
  martyrs, 3 360 mondes vidés ; 9 095 tours résolus dont 3 145 sans ordre. Levées d’un lot seul : **0** propre au
  lot ; 3 par information cachée et 2 limites de C5 (`surpopulation_et_mine_hors_tranche`, le lot sans ses tirs
  lève aussi). Lots combinés de plusieurs joueurs : `tir_monde_et_protections_hors_tranche` 165 (hérité de R9),
  `martyrs_plusieurs_fois_hors_tranche` 27 (émigration d’un autre joueur), `surpopulation_et_mine_hors_tranche` 5.
  Partage N / C, martyrs, points, monde vidé : 0 incohérence ; aucun rejeu différent ; 4 454 tours avec tir capturés
  et restaurés, tous recalculés sans refus. Refus au dépôt propres au lot :
  `tir_populations_et_emigration_convertis_hors_tranche` 28.
- **Différentiel contre `main`** : `tests/parite_fuzz.py 150 --traces` identique octet pour octet ; trace des dépôts
  et résolutions de huit modules des chaînes du Missionnaire et du Robotron (252 tests, 83 121 entrées) identique.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_missionnaire_tirs.py -v
```

## Lot G — gardes relâchées (NBL-D191, NBL-D192)

Dans `missionnaire-jihad/1`, `missionnaire-cargaison/1` et `missionnaire-tirs/1`, le dépôt ne refuse plus le tir qui
peut vider sa cible (`tir_en_jihad_destruction_complete_hors_tranche`, et `tir_destruction_complete_hors_tranche` de
la garde de C5, environ 10 % des lots tirés) ni deux tirs du même auteur sur les mêmes protections
(`tirs_concentres_protections_hors_tranche`). Points du Jihad (NBL-D63 à NBL-D66), pénalités, martyrs et cargaison
(NBL-D134, NBL-D179 à NBL-D185) lisent les pertes et ne supposent pas que la cible survit : contournés, ces refus
n’ont jamais fait lever un lot seul ni les 3 tours suivants sans ordre (mesures :
[G — gardes relâchées](parite-depot-resolution.md#g--gardes-relâchées)). `missionnaire-penalites/1` et les profils
antérieurs, sans l’invariant NBL-D70, gardent le refus des tirs concentrés sur les protections.
