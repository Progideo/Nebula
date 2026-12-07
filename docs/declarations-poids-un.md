# Déclarations directionnelles au poids 1

La primitive privée `declarations-r02/1` applique les déclarations d’un même tour sans modifier le moteur en place. Elle renvoie un nouvel état immuable, des résultats individuels d’ordres et les seuls changements effectifs. Aucune route, aucun profil jouable, aucun rapport et aucun checkpoint existant ne sont modifiés.

| Déclaration et retrait | Droit porté du déclarant vers le bénéficiaire | Source |
| --- | --- | --- |
| `A : j` et `E : j` | Alliance dans ce sens uniquement. L’absence d’alliance signifie en principe ennemi. `E` n’annule que l’alliance, pas les permissions indépendantes. | R02 § VII.3.1, p. 42 |
| `C : j` et `N : j` | Droit de charger des MP sur les mondes du déclarant. Une alliance ne donne pas ce droit. | R02 §§ V.3, p. 24 et VII.3.2, p. 42 |
| `CP : j` et `NCP : j` | Droit de charger des populations sur les mondes du déclarant, distinct du chargement des MP. | R02 §§ V.3, p. 24 et VII.3.3, p. 42–43 |
| `DP : j` et `NDP : j` | Droit de décharger des populations sur les mondes du déclarant. Révoquer la charge ne révoque pas la décharge. | R02 §§ V.3, p. 24 et VII.3.3, p. 42–43 |
| `PI : j` et `NPI : j` | Désignation de pilleur. La permission est disponible pour T08, qui exige toujours la classe pirate et la possession à l’ouverture si le déclarant est le nouveau propriétaire. Aucun droit de nommage n’est conféré. | R02 § VI.2.1, p. 27–28 et A6 |

Sources réellement consultées : [PDF du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), §§ VII.2–3, p. 41–43, VIII.1, p. 45–46 et annexe des ordres, p. 48–49, [déroulement historique](https://nebula.ludimail.net/regles/eval.html) et [référence approuvée A6 et A9](reference-jeu-2002.md).

`DeclarationState(game, turn, players, grants)` garde les droits actifs entre tours. `resolve_declarations_v1` reçoit le lot du tour suivant et un `PublishedNames` par participant issu du dernier rapport publié, exactement rattaché à cette partie et à ce tour. La rubrique officielle est utilisée dans le même sens pour les [cadeaux de flotte](cadeaux-flottes.md). L’import antérieur `fleet_gifts.PublishedNames` reste valide. Connaître un nom ne donne pas un droit de messagerie, et une rencontre ne remplace pas la rubrique des noms officiels dans cette primitive. Une cible neutre, son propre pseudonyme et une cible non autorisée ou inconnue reçoivent le même refus, sans divulgation supplémentaire.

Les droits sont immédiats au poids 1, mais ne se déduisent ni en sens inverse ni par transitivité. Répéter un ordre compatible ne crée pas un second effet. Des ordres admissibles opposés portant sur le même droit, le même déclarant et la même cible suspendent entièrement cette résolution. R02 ne fixe pas de priorité entre de tels ordres, et la tranche n’en invente pas. Les ordres inadmissibles ne participent pas à ce contrôle, pour ne rien révéler sur les cibles non autorisées.

Cette primitive ne donne pas encore effet aux nouvelles déclarations dans un tour jouable. Le code appelant devra conserver leur résultat dans l’état réel et fournir la rubrique officielle des noms lors du raccordement. La paix et la guerre des flottes, le Jihad, les embuscades et leurs effets restent hors lot.

## T08b · Raccordement de PI et NPI

Le profil optatif `declarations-pilleurs/1` descend de
`cadeaux-flottes/1`. Il raccorde seulement la déclaration de pilleur
et son retrait, suivant [R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
§ VI.2.1 p. 28, § VII.3 p. 42 et § VIII.1 p. 46–47, et l'interprétation
[A6](reference-jeu-2002.md#7-écarts-et-décisions-dinterprétation).
Les autres déclarations de la primitive ne sont pas activées.

L'ordre structuré prend l'auteur comme sujet et le pseudonyme du
destinataire comme cible. Les codes historiques restent `PI : j` et
`NPI : j`. Au dépôt, le destinataire doit figurer dans le rapport
publié de l'auteur au tour précédent. Les déclarations contradictoires
du même auteur pour une même cible sont rejetées avant le gel. Au
poids 1, la [rubrique gelée](noms-officiels.md#t10d--rattacher-les-noms-au-lot-gelé)
reste la source de vérification de l'arbitrage. Les paires effectives
`(déclarant, pilleur)` persistent d'un tour au suivant et n'ont pas
d'effet en sens inverse.

Au poids 16, le propriétaire courant peut toujours piller. Un ancien
propriétaire peut aussi piller s'il est Pirate, si le monde lui
appartenait à l'ouverture, et si le nouveau propriétaire l'a déclaré
pilleur sans avoir révoqué le droit. Le monde doit avoir récupéré
d'un pillage antérieur. Le nommage ne suit pas cette exception.
Si deux ordres sont admissibles pour le même monde, le profil refuse
le scénario sans modifier l'état ni départager les joueurs. L'ordre
de saisie et les identifiants ne servent pas à imposer une priorité.

Le PDF autorise les deux acteurs séparément (§ V.2, p. 23, et
§ VI.2.1, p. 28), mais ne décrit pas leur concurrence. Le délai de
récupération est un argument pour ne piller qu'une fois, pas une
règle de priorité. Le § VIII.1, p. 46–47, place les pillages au
même poids et ne donne aucune priorité de saisie. La
[FAQ Ludimail, R-M09 et O-02](https://nebula.ludimail.net/FAQ.html)
et [l'exemple de la déclaration de pilleur](https://nebula.ludimail.net/regles/pilleur.htm)
illustrent la propriété ou l'autorisation sans montrer deux ordres
admissibles. La présence de deux Pirates en orbite n'est pas en soi
un droit de pillage (§ VII.4, p. 44).
Le [profil D20](pillages-concurrents.md) ajoute le tirage de priorité
sans modifier `declarations-pilleurs/1`.

Seul l'auteur reçoit le résultat individuel de sa déclaration. Le
registre des droits fait partie de l'instantané et du résultat
privés, y compris au redémarrage et dans le rejeu. Il n'est pas
ajouté aux rapports, à la carte ou aux dépôts publics. Les profils
antérieurs gardent leurs champs et empreintes. Aucun formulaire
de déclaration n'est ajouté par cette tranche.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_plunder_declarations_turn.py -v
```

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_declarations.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -p test_fleet_gifts.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```
