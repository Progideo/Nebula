# Missionnaire

Source : [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
(NBL-D01). Les primitives isolées de conversion sont décrites dans
[T07](conversion-robots.md), avec les interprétations
[A3 et A4](reference-jeu-2002.md#7-écarts-et-décisions-dinterprétation).

## Analyse des mécaniques

| Mécanique | Source R02 | Lot |
| --- | --- | --- |
| 5 points par tour par monde possédé | § VI.4 p. 29 ; § VIII.1 p. 47 | **M1** (`missionnaire-possession/1`), avec [NBL-D45](decisions.md#nbl-d45--mondes-du-missionnaire-comptés-à-la-mise-au-point-acceptée-le-12-décembre-2026) |
| ATT et DEF au plus 10, coût 10 UP par niveau | § IV.3.2–3 pp. 16–17 | **M1** pour les maxima ; le coût suit la table de recherche existante |
| Composition N / C de la population, notation `[P=86(167)/12C:"Miria"]` | § III.1.5 pp. 7–8 | **M2** (`missionnaire-convertis/1`) : convertis d’une seule Foi par monde, publiés avec la population |
| Croissance en non-convertis, sauf monde entièrement converti | § III.1.5 p. 8 | **M2** |
| Surpopulation au prorata N / C | § IV.6 p. 21 | Avec un profil de population (le profil M2 n’a pas de surpopulation) |
| 20 points supplémentaires par monde entièrement converti | § VI.4 p. 29 | **M2** |
| 1 point par tour pour 10 convertis possédés | § VI.4 p. 29 | **M2**, au total de la galaxie ([NBL-D47](decisions.md#nbl-d47--1-point-pour-10-convertis-au-total-de-la-galaxie-acceptée-le-12-décembre-2026)) |
| Conversion automatique : 0,25 par converti et par VC en guerre, arrondi aléatoire, flottes en paix et VT exclues | § VI.4.2 p. 30 ; § VII.3.4 p. 43 ; § VIII.1 p. 47 (après les combats, avant la capture) | M3, en raccordant la primitive T07 |
| Capture d’un monde entièrement converti, avec ses protections | § VI.4.2 p. 30 ; § VII.4 p. 44 | **M2** à l’étape de capture ; M3 pour les mondes convertis par conversion automatique |
| Conflit de foi entre missionnaires, A3 | § VI.4.2 pp. 30–31 | M3 (primitive T07 déjà vérifiée) |
| Exception du pillage qui rend un monde entièrement converti | § VI.4.2 p. 30 ; § VI.2.1 pp. 27–28 | M3, avec le pillage |
| Émigration, chargement et déchargement de convertis (`E x C`, `C x C`, `D x C`) | § IV.2 pp. 14–15 ; § V.3 pp. 23–24 | M4 ; dès M2, l’émigration raccordée (« E x N ») n’emmène que des non-convertis ([NBL-D46](decisions.md#nbl-d46--lémigration-raccordée-nemmène-que-des-non-convertis-acceptée-le-12-décembre-2026)) |
| Déconversion par PC (`F_f D x PC`), 1 chance sur 2 par PC, points du marchand | § VI.4.3 p. 31 ; § VI.7 p. 35 ; § VIII.1 p. 46 (poids 9) | M5 |
| −1 point par vaisseau, population ou industrie détruit en combat, sauf Jihad | § VI.4 p. 29 | M6 |
| 2 points par martyr, sauf s’il est tué par la cible du Jihad | § VI.4 p. 29 | M6, après les tirs sur les populations |
| Ordre `J:j`, un seul Jihad, changement après 5 tours | § VI.4.1 p. 29 ; annexe « Liste des ordres » | M7 |
| +4 en ATT contre la cible du Jihad, au-delà du maximum | § VI.4.1 p. 29 | M7 |
| 2 points par population, vaisseau ou industrie de la cible détruit, y compris sur un monde corrompu | § VI.4 et VI.4.1 p. 29 | M7 |
| Mondes corrompus : premier capteur, propriétaire actuel ou 5 tours de possession, indication dans le CR | § VI.4.1 p. 29 ; § VIII.1 p. 47 (compteurs) | M7 |
| Bombe sans pénalité de 100 points en Jihad | § VII.1.4 p. 39 | M7, avec la bombe |
| Tirs sélectifs des VP sur convertis ou non-convertis | § VI.4.2 p. 30 ; § VII.1.1 p. 36 | Avec les tirs sur les populations |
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
La [recette](../tests/test_missionnaire_possession.py) couvre les points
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
  ([NBL-D46](decisions.md#nbl-d46--lémigration-raccordée-nemmène-que-des-non-convertis-acceptée-le-12-décembre-2026)). Émigrer au-delà des non-convertis du monde est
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
  [NBL-D47](decisions.md#nbl-d47--1-point-pour-10-convertis-au-total-de-la-galaxie-acceptée-le-12-décembre-2026)). Libellés du rapport privé : « Mondes possédés »,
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

Restent hors tranche : la conversion automatique et le conflit de Foi
(M3), les ordres `E x C`, `E x N`, `C x C`, `D x C` (M4), la déconversion
(M5), les martyrs, les pénalités de combat et le Jihad (M6, M7), la
surpopulation au prorata, l’espionnage par les convertis et les tirs
sélectifs des VP. Aucun converti ne peut apparaître en partie amorcée par
le pilote tant que M3 n’est pas livré : les mécaniques se recettent sur
des instantanés amorcés.

```sh
PYTHONPATH=src:tests python3 -m unittest tests/test_missionnaire_convertis.py -v
```

