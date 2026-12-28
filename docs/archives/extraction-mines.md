# T09b2 · Mines ordinaires et durée de possession

Le profil `mines-ordinaires/1` reprend `construction-vaisseaux/1` et ajoute l’extraction ordinaire sur les mondes miniers déjà possédés. `MiningWorld` porte le nombre de tours de possession consécutifs du propriétaire. Les mondes neutres et ceux de capacité zéro gardent le format précédent, sans compteur. Aucun ordre, transfert de propriété ou nouvel écran n’est ajouté.

## Règles et oracles

| Cas | Résultat et source |
| --- | --- |
| Main-d’œuvre attestée | Une MP occupe un habitant. L’extraction est le minimum entre la capacité et les habitants disponibles. R02 § III.1.6, p. 8 donne deux habitants pour une mine de capacité 8, soit 2 MP, puis 11 habitants dont 8 occupés aux industries pour une mine de capacité 5, soit 3 MP. L’appelant de la primitive `settle_ordinary_mine` fournit le nombre d’habitants disponibles. Les dépenses de construction attestées du moteur occupent une personne par UP sans la détruire, R02 §§ IV–IV.1, p. 13–14. |
| Compteur et nouveaux rendements | Le cas imprimé du monde 125 passe de 6 à 7 tours, de capacité 2 à 3, et de stock 5 à 8 dans la même mise au point (R02 § III.1.6, p. 9). Pour une possession continue, on compte un nouveau palier à chaque bloc de sept tours, jusqu’à la capacité 10. Le second palier à 14 est une interprétation de la règle des sept tours, corroborée par la notion de prochaine hausse dans § VI.6.2, p. 34, pas un deuxième exemple chiffré du PDF. La capacité zéro ne déclenche aucun compteur en l’absence de MEVA. Les mondes neutres n’extraient pas. |
| Cadeau ordinaire | Le compteur du donneur ne déclenche pas de hausse au tour du cadeau et ne passe pas au bénéficiaire. Le cadeau remet le compteur à zéro selon F03 R-M08. La capacité déjà gagnée reste. Le cadeau n’extrait pas, même si la croissance demeure possible hors pillage, conformément à A5 et au passage spécifique R02 § VII.3.6, p. 44. La règle est vérifiée en composant les primitives, sans ajouter l’ordre de cadeau. Le crédit particulier des MEVA lors d’un cadeau (§ VI.6.2, p. 34) reste hors tranche. |
| Capture | Aucun gain de population ni extraction le tour de capture, R02 § III.1.5, p. 7 et § VII.4, p. 44. Le profil accepte toujours la capture d’un monde sans mine. Pour une mine positive qui change de propriétaire, il ne déduit pas du cas du cadeau le point de départ du nouveau compteur. Il refuse ce scénario d’arbitrage avant d’établir un résultat officiel. |
| Décompte, rapports et reprise | Une exploitation possédée par un empereur avec 100 habitants, 10 industries dont 7 actives après extraction et une capacité de 2 donne 29 points (R02 § VI.1, p. 27 et T09). Le compteur figure dans les détails de monde uniquement lorsque ce monde est déjà visible au joueur, comme la notation du propriétaire en R02 § III.1.3, p. 7. Le stock extrait ne finance pas rétroactivement la construction du même tour. Des sous-types additifs permettent la reprise SQLite sans changer les représentations des mondes ou rapports anciens. |

Sources effectivement consultées : [R02, PDF du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) via l’[index Ludimail](https://nebula.ludimail.net/regles/), [F03, FAQ du 1er septembre 2003](https://nebula.ludimail.net/FAQ.html), [déroulement historique H99](https://nebula.ludimail.net/regles/eval.html) et [référence approuvée A5 et T09](../regles/reference-jeu-2002.md).

## Garde avant raccordement des situations litigieuses

R02 § III.1.6 retire les habitants ayant accompli des tâches. R02 § VIII.1, p. 47 fait successivement avancer les compteurs, croître la population, extraire la mine et déterminer les industries actives. Ces passages ne précisent pas la disponibilité immédiate des nouveau-nés ni la façon de tenir compte des habitants déjà déplacés. Le raccordement actuel accepte les cas où le résultat est le même avec les deux décomptes. Par exemple, une mine de capacité 3 avec 19 à 21 habitants disponibles produit 3 MP dans tous les cas. Aucun taux ni refus de saisie joueur n’est déduit du stock caché ou des ordres adverses.

Trois cas discriminants à établir avant d’élargir le profil :

- Un monde de 7 habitants passe à 8 et la mine a une capacité de 10. Le nouveau-né peut-il extraire une huitième MP ce tour-là ? Si un habitant a déjà émigré, son départ suffit-il ou occupe-t-il aussi une place de travail parmi les restants ?
- Il y a cinq habitants, une personne a construit et les quatre autres ont extrait. L’unique industrie peut-elle redevenir active au prochain tour dès lors que le stock le permet, ou reste-t-elle inactive parce que personne n’était libre à la mise au point ?
- Une mine déjà ouverte vient d’être capturée. Le compteur du nouveau propriétaire démarre-t-il à zéro, comme pour un cadeau, ou le tour de capture est-il déjà son premier tour de possession ?

En cas de désaccord entre les décomptes, le moteur n’invente ni rendement ni industrie active. Le résultat du tour n’est pas partiellement publié. Les profils antérieurs ne sont pas concernés.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_mining_turn.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```

## D08 et D09 · Profil `mines-conventions/1`

Ce profil reprend aussi les tirs concentrés et le sondage avec perte du
seul surplus. Leurs gardes restent distinctes. Un oracle cumule la
croissance d'une mine, la perte d'une MP après sondage et l'arrondi unique
de deux tirs de 0,5 sur un même tour.

Ce profil expérimental reprend `blocage-industriel/1` et applique deux [conventions du projet](../decisions/README.md), sans modifier les profils enregistrés, les ordres ni le format des sauvegardes.

| Cas | Effet du nouveau profil |
| --- | --- |
| NBL-D08, possession continue | Après le tirage de croissance habituel, les nouveau-nés sont disponibles pour l'extraction. On retire les travailleurs déjà engagés par des tâches de production, puis on borne l'extraction à la capacité actualisée. Un monde sans autre tâche passe de 7 à 8 habitants et extrait 8 MP avec une capacité de 10. Sans naissance, il extrait 7 MP. Aucun tirage propre à l'extraction. R02 §§ III.1.6 et VIII.1, p. 8 et 47, fixe les tâches et l'ordre, pas cette disponibilité. |
| NBL-D09, prise par émigration ordinaire | Au poids 5, une mine neutre rejoint l'auteur du plus grand apport strict, avec ses protections existantes. Le nouveau compteur vaut 1 à cette phase. Un ex æquo ne donne ni propriétaire ni compteur à ce poids. L'émigration n'attribue pas de flotte. R02 §§ IV.2, VII.4 et VIII.1, p. 14–15 et 44–46, et règle A2. |
| NBL-D09, prise par les forces | Après le poids 15, une capture de mine ordinaire non protégée déjà admise par la classification VII.4 reçoit le même compteur à 1. L'ancien compteur disparaît. La capacité acquise et le stock restent au monde. Aucun palier, extraction ou croissance n'est appliqué à une mine capturée, peu importe le poids de la prise. Un ancien compteur de 6 n'attribue pas le palier 7 au nouveau propriétaire. R02 §§ III.1.5–6, VII.4 et VIII.1, p. 7–9 et 44–47, ne fixe pas le point de départ fixé par D09. |

La mise au point suivante fait passer le compteur à 2 si le propriétaire conserve la mine. Sa première hausse de capacité après la prise survient au septième tour depuis celle-ci, en comptant le tour de capture. Le cadeau garde sa règle distincte dans la primitive et reste hors de l'arbitrage de ce profil. La surpopulation minière et la neutralisation d'une mine possédée sans nouveau propriétaire qualifié restent hors tranche. Le blocage industriel minier est relevé depuis [NBL-D55](../decisions/mondes.md#nbl-d55--blocage-dune-mine-et-relevé-repris-à-la-capture-dans-les-profils-ordinaires-acceptée-le-13-décembre-2026). Avant [NBL-D89](../decisions/mondes.md#nbl-d89--main-dœuvre-dune-mine-selon-d13-dans-les-profils-du-blocage-acceptée-le-13-décembre-2026), pour une mine déjà possédée et non capturée, le résultat devait rester identique que l'on retranche ou non les habitants déplacés au tour courant, et les cas où le cumul des travaux empêche de déterminer les industries actives étaient refusés. Depuis le lot P4, ce profil et tous ceux du blocage industriel calculent ces deux valeurs selon D13 à la mise au point, sans publier l'activité ni en limiter le budget suivant.

L'aperçu ne prédit ni naissance ni extraction, et ne rend pas publique la présence d'une mine. Le compteur fait partie des détails déjà autorisés du monde et les archives ne sont pas réécrites. Les tests couvrent les deux poids de prise, un ex æquo, le premier palier, les différences de visibilité, l'absence de résultat si une garde de main-d'œuvre échoue après une capture provisoire, ainsi que la réouverture SQLite et le rejeu indépendant.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_mining_conventions_turn.py -v
```

## D13 · Main-d’œuvre locale après émigration

Le profil distinct `mines-population-locale/1` reprend
`nommage-mondes/1`. D13 est une convention d’interprétation de
R02 § III.1.6 p. 8 et § VIII.1 p. 47. Le premier passage exclut les
habitants occupés et le second place l’extraction après l’émigration et la
croissance. Le profil utilise la population **restée ou arrivée** sur le
monde, puis les naissances du même tour (D08), et retire les autres tâches
de production déjà engagées sur le monde. Le départ a déjà été déduit de
la population au poids 5. Il n’est pas retranché une seconde fois. Un
arrivant peut travailler sur son monde d’arrivée, y compris chez un autre
propriétaire. L’émigration conserve son coût d’une UP par personne selon
R02 § IV.2 p. 14.

| Moment | Décompte |
| --- | --- |
| Avant les ordres | Les UP sont limitées par les industries, la population, le stock d’ouverture et, pour une mine ayant déjà fait sa mise au point, son activité enregistrée au tour précédent. Sans valeur précédente, par exemple dans un instantané initial, le minimum ordinaire s’applique. Les MP extraites en fin de tour ne financent pas un ordre du tour qui les a produites. |
| Extraction | Les travailleurs disponibles sont les habitants locaux après départs, arrivées et croissance, moins les travailleurs occupés à d’autres tâches de production. L’extraction est bornée à la capacité de la mine actualisée, comme auparavant. |
| Activité suivante | R02 § VIII.1 p. 47 calcule les industries actives à partir des habitants restés libres après extraction. Le profil les borne aussi au stock final de MP et au nombre d’installations. Ce plafond suit le monde jusqu’au prochain instantané. |
| Capture | D09 ne change pas. La mine ne croît pas et n’extrait pas au tour de sa prise. Le compteur du nouveau propriétaire vaut 1 et le traitement de l’activité des mines fraîchement capturées reste celui de D09. |

Dans l’oracle discriminant, un habitant quitte un monde minier de 5
habitants pour un autre de 5. Sans naissance ni autre tâche, ils passent
à 4 et 6 habitants et produisent respectivement **4 et 6 MP**, au lieu de
5 et 5 sans départ. Le monde source paie l’UP avec son stock d’ouverture de
4 MP. Son stock final vaut donc 7 MP et celui de la destination passe de
3 à 9 MP. Les deux mines emploient toute leur population à l’extraction,
d’où zéro industrie active au tour suivant, malgré leurs MP. Un second
oracle vérifie un plafond de 3 UP sur une mine dont le minimum physique
est de 4.

Le rapport publié ne montre ce décompte d’industries actives qu’au
propriétaire. L’aperçu utilise ce plafond seulement s’il fait partie du
rapport. Il ne prédit ni naissance, ni extraction ni activité calculée pour
la prochaine mise au point. Aucun nouvel ordre ni nouvel écran n’est ajouté
et les anciens profils conservent leur format ; depuis NBL-D89, ceux du
blocage industriel calculent l'extraction et l'activité selon D13 au lieu de
leurs gardes de main-d'œuvre, sans publier l'activité ni en limiter le budget. Les
contre-oracles et la reprise SQLite portent sur deux tours, y compris la
limite de production après réouverture et le rejeu sans la base.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_local_mining_workforce_turn.py -v
```

Le profil de l’Explorateur `explorateur-meva-mines/1` applique aussi D13
à ses mines possédées, sans le reste de la chaîne de
`mines-population-locale/1`. Voir
[T09z-e](explorateur-decouvertes.md#t09z-e--effet-capacité-minière).

## Neutralisation d'une mine disputée

Le profil optatif `neutralisation-mines/1` prolonge
`cadeaux-mondes/1` et applique la capture ordinaire à une mine
possédée qui devient neutre. Il ne rend pas
capturable un monde dont les protections empêchent déjà la prise.
Selon [R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VII.4, p. 44, un monde non protégé où plusieurs camps ennemis
débarquent en guerre peut devenir neutre. Le § III.1.6, p. 8,
interdit aux mondes neutres de produire des MP. Le § III.1.5, p. 7,
interrompt la croissance lorsqu'un monde change de propriétaire.

La neutralisation retire le compteur d'appartenance, mais garde
le stock, la capacité acquise et, le cas échéant, l'historique de
pillage et son délai restant. Au tour de la neutralisation, il n'y
a ni croissance, ni extraction, ni palier minier. Une reprise
ultérieure ouvre une nouvelle ancienneté à 1 selon D09, sans
réutiliser celle du précédent propriétaire. Le délai de récupération
d'un pillage continue de diminuer selon D17.

Exemple testé : une mine à 30 habitants, 7 MP, capacité 4 et compteur
6 devient neutre. Elle reste à 30 habitants et 7 MP, avec une capacité
de 4, sans compteur ni palier. Si un camp la reprend au tour suivant,
son compteur vaut 1 et son stock reste à 7 MP. Après un tour de
possession continue, il vaut 2, et le stock passe à 11 MP.

Les rapports n'indiquent la neutralisation que via la vue ordinaire
du monde, pour les joueurs qui l'observent. Depuis
[NBL-D105](../decisions/captures.md#nbl-d105--règles-complètes-de-capture-là-où-la-base-refuse-acceptée-le-13-décembre-2026),
les profils antérieurs dotés de D09 neutralisent aussi une mine disputée, au lieu
de leur ancien refus. La recette couvre le cas pillé, la
réouverture SQLite, la recapture et le rejeu hors base.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_mine_neutralisation_turn.py -v
```
