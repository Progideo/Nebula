# T08 · Piller, nommer et régler le tour d’un cadeau

Le lot initial fournit des primitives de résolution officielles sans ordre jouable. À cette étape, aucun profil, checkpoint, rapport ou aperçu n’était modifié. Les raccordements du nommage et du pillage ordinaire sont décrits ci-dessous.

La référence est le [PDF R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), avec les décisions A5–A6 et l’oracle T08 de la [référence du jeu](reference-jeu-2002.md).

| Moment | Règle retenue | Source et vérification |
| --- | --- | --- |
| Poids 16, après capture | Le propriétaire à cette phase peut piller (`M_m P`). Un pirate qui a perdu le monde le peut aussi s’il le possédait à l’ouverture et si le propriétaire courant l’a déclaré pilleur. La déclaration va du propriétaire au pirate (`PI : j`) et sa révocation (`NPI : j`) retire ce droit. Une déclaration par un tiers, une déclaration inverse ou une autorisation au profit d’un joueur qui ne possédait pas le monde à l’ouverture ne suffit pas. | R02 § V.2, p. 23, § VI.2.1, p. 27–28 et § VIII.1, p. 47, décision A6. `PlunderAndNamingTests` couvre ces cas et un monde désormais neutre. |
| Poids 16, nommage | Seul le propriétaire courant peut donner un nom (`M_m = "Nom"`), même si le pirate évincé peut encore piller. On ne lit pas la propriété résultant d’un cadeau, qui intervient au poids 17. | R02 § III.1.1, p. 6 et § VIII.1, p. 47, décision A6. L’oracle T08 distingue P, qui a perdu le monde, et M, qui vient de le prendre. |
| Mise au point, cadeau | Une population ordinaire non pillée croît normalement dans la limite du plafond. Le tour où le monde est donné (`M_m C : j`), il n’extrait pas de MP. La règle spécifique du cadeau prime sur le passage général qui l’excepte. La capture bloque croissance et extraction. | R02 § III.1.5–6, p. 7–8, § VII.3.6–VII.4, p. 44 et § VIII.1, p. 47, décision A5. L’oracle T08 vérifie qu’un cadeau passe de 7 à 8 populations avec le tirage favorable et n’extrait rien malgré des mines disponibles. |
| Mise au point, pillage | Le pillage réussi interrompt la croissance ce tour-là, pas les suivants. Il bloque les mines le tour du pillage et les trois suivants. Au dernier rapport, `Pi=…/1` signifie que le monde récupère au tour en cours. Il peut alors être repillé. Sinon l’extraction reprend, sauf autre motif d’interdiction. | R02 § V.2, p. 23, § VI.2.1, p. 27–28 et annexe A, p. 52. Les tests rejouent la suite `4, 3, 2, 1` des compteurs d’ouverture après un pillage. |

`WorldAtWeight16` reçoit les deux propriétaires et les déclarations effectives sous forme de paires `(déclarant, pilleur)`, après application des déclarations et révocations. Le délai de récupération provient de l’état officiel à l’ouverture, celui dont le rapport précédent a été tiré. Zéro représente l’absence de délai, pas le nombre de pillages passés.

`settle_ordinary_world` reçoit la population après les autres effets et les faits déjà établis du tour. Le tirage injecté n’est utilisé que pour un arrondi de croissance ayant un effet possible. Le calcul normal d’extraction est fourni par l’appelant, avec la capacité minière et la main-d’œuvre disponible. Quand l’extraction est bloquée, ce calcul n’est pas appelé. Si capture et cadeau sont tous deux présents dans les faits fournis, le cadeau ne rétablit pas une croissance bloquée par la capture.

Ces primitives ne changent pas le propriétaire ou le nom. Elles ne résolvent pas les déclarations concurrentes, les conditions de capture et de cadeau, la neutralisation, la perte de population, le score du pillage, le renouvellement du compteur, les populations spécialisées ou l’extraction elle-même. En particulier, si le propriétaire courant et le pirate évincé autorisé donnent chacun un ordre de pillage sur le même monde, les deux passent le contrôle individuel. Cela ne décide ni d’un ordre de priorité ni d’un double pillage. Ce cas est à établir avant raccordement des ordres au moteur.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_world_phase.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```

## Nommage raccordé au poids 16

Le profil expérimental `nommage-mondes/1` reprend `tirs-protections-mixtes/1`
et ajoute `WorldNameOrder`. Le sujet reste l’identifiant de carte. Le
libellé est un champ séparé et n’est pas une autre façon de désigner le
monde dans un ordre. Une première attribution crée un `NamedWorld`. La
tranche prend en charge les mondes ordinaires non miniers, y compris après
une capture ordinaire, sans activer le pillage ni les cadeaux.

R02 § III.1.1 p. 6 réserve le nommage au propriétaire, distingue le
numéro du monde de son nom et permet de remplacer le nom. § VIII.1 p. 47
place ce contrôle au poids 16, après la capture. A6 confirme que la
permission de piller ne donne pas le droit de nommer. L’[exemple historique
Capture–Nommage–Cadeau](https://nebula.ludimail.net/regles/capture-nommage-cadeau.htm)
illustre un nommage anticipé non exclusif, sans effet si la prise échoue.
Dans cette tranche, l’ancien propriétaire ne peut donc pas renommer le
monde après sa perte, mais le nouveau propriétaire peut le faire. Un simple
changement de propriétaire ne modifie pas le nom existant.

Le libellé est du texte non vide sur une ligne. Le guillemet ASCII et
`@` sont exclus par R02. Les caractères de contrôle et séparateurs de
ligne ne sont pas acceptés comme texte. Aucune longueur maximale n’est
ajoutée et aucun effacement par nom vide n’est raccordé. Si plusieurs
ordres valides visent le même monde, seul le dernier ordre du propriétaire
courant dans **le tuple réellement déposé et gelé** s’applique. Le tri
interne des identifiants ne change pas cette priorité. Le texte et sa
position sont inclus dans l’empreinte du gel.

L’aperçu vérifie seulement le texte et les connaissances déjà publiées.
Sur un monde connu, la possession au poids 16 reste une condition, même
si le rapport précédent indiquait un autre propriétaire. Un monde caché
n’est pas proposé par l’aperçu. Le nom n’est projeté qu’avec les détails
actuellement observés du monde. Un simple signalement ne le donne pas, et
un souvenir conserve le dernier nom observé sans le rafraîchir. Le nommage
ne crée ni observation ni rencontre.

Les dossiers et points de reprise acceptent les trois formes additives
`WorldNameOrder`, `NamedWorld` et `NamedWorldIntel`. Les autres ordres,
mondes et observations gardent leur représentation. Les tests couvrent
la prise par les forces, la priorité de dépôt, les deux rapports privés,
le rejeu sans la base et la reprise du nom au tour suivant.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_world_naming_turn.py -v
```

## Nommage dans le brouillon web

Dans le profil qui le permet, l’action **Nommer le monde** prend un texte
sur une ligne pour le monde sélectionné. Le serveur n’accepte qu’un monde
du rapport et exclut un trou noir identifié ou une mine vue au dernier
tour. Il ne laisse pas entendre qu’une prise anticipée réussira. L’aperçu
indique seulement la condition de propriété à la phase 16, et aucun reçu
n’est créé avant le dépôt explicite. Le brouillon SQLite rouvre les noms
et garde les anciens formats à cinq champs et les chemins existants.

Après publication, la **fiche latérale** affiche le nom issu du seul
rapport du joueur. Le nom ne remplace pas l’identifiant dans la carte et
ne change aucune liaison. Une page d’un ancien tour ne reçoit pas le
nouveau nom. La recette WSGI vérifie la saisie, la modification, la
reprise, l’isolation des comptes et le rendu comme texte.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_world_naming_web.py -v
```

## Pillage ordinaire raccordé au poids 16

Le profil `pillage-ordinaire/1` prolonge `marchand-transformation-vt-mondes/1`
et ajoute l'ordre structuré `piller_monde`, code historique `M_m P`, avec
l'identifiant du monde comme seul argument. Les autres profils et les
pilotes existants n'activent pas cet ordre.

Après la capture et avant la mise au point, le propriétaire courant peut
piller un monde ordinaire si son délai d'ouverture est de 0 ou 1. Aucun
vaisseau présent n'est exigé. Ainsi l'ordre de l'ancien propriétaire peut
échouer et celui du nouveau réussir au même poids. Nommage et pillage ne
changent pas le propriétaire et n'influent pas sur l'autorisation de l'autre
ordre. Deux lignes du même joueur pour le même monde sont rejetées, sans
trancher un conflit futur entre deux pilleurs individuellement autorisés.

Le pillage enlève un tiers arrondi au plus proche (D16), conserve au moins
un habitant, laisse le stock de MP et les industries intacts, et attribue
un motif de score de −40 pour chacune des classes non pirates du profil.
La croissance est suspendue uniquement ce tour-là. Les industries restent
utilisables selon les conditions générales et les effectifs restants.

Le nombre de pillages est attaché au monde. Son délai est de 4 dans le
rapport du tour du pillage, puis 3, 2, 1 et 0 si le monde n'est pas repillé.
Le tour qui s'ouvre avec 1 permet de repiller. Sans nouveau pillage,
l'extraction reprend ce même tour si aucune autre condition ne l'empêche.
Capacité et production ne sont pas confondues : le PDF p. 23 montre
toujours la capacité nominale `(+1)` dans un rapport de pillage, tout en
appelant nulle la capacité durant le blocage. Le texte ne tranche pas le
calcul des points de capacité de l'Empereur (p. 27) ni le franchissement
d'un palier minier de sept tours (p. 8) pendant l'interruption. La tranche
refuse ces deux cas sans publier de résultat partiel et ne commence pas
un pillage si l'un des quatre tours bloqués atteint déjà un palier. Par
exemple une mine ayant deux tours de possession en ouverture est admissible,
mais avec trois à six tours elle atteindrait le prochain palier. Hors de ces cas,
le délai bloque l'extraction sans effacer la capacité inscrite. Il est
conservé lors d'un changement de propriétaire, distinct du compteur D09.
Une capture par un Empereur pendant la récupération peut donc nécessiter
un arbitrage du score même sans nouvel ordre de pillage.

Le rapport publié restitue les compteurs comme observation datée, et
seulement pour les mondes dont les détails sont observables. Un monde
simplement signalé ne révèle rien. Un souvenir n'est pas actualisé hors
observation. L'adversaire ne reçoit ni le détail de l'ordre ni son motif
de score, même s'il voit le monde. L'aperçu vérifie le sujet connu et
indique les conditions sans calculer ni pertes, ni réussite, ni score.
Un délai supérieur à 1 au dernier rapport interdit la saisie. Si les données
actuelles montrent une mine et que le joueur connaît sa propre classe
d'Empereur, le score est hors tranche quelle que soit la propriété actuelle
de la cible. Le palier minier se vérifie uniquement d'après une mine propre
au dernier rapport. Aucune conclusion n'est tirée d'une ancienne observation
du monde ou de la classe cachée d'un adversaire. Le [formulaire du brouillon et la fiche latérale](formulaire-pillage.md)
utilisent uniquement les informations publiées.

**Sources et oracles.** R02 § III.1.6 p. 8 (capacité acquise), § V.2 p. 23
(ordre, récupération et −40), § VI.2.1 p. 27–28 (population et exception
pirate), § VIII.1 p. 47 (poids 16) et annexe p. 52 (notation `Pi`).
[H99](https://nebula.ludimail.net/regles/new_regles.html) confirme que les
MP ne disparaissent plus et que les mines sont bloquées quatre tours.
[H99 « Pillage – Cadeau »](https://nebula.ludimail.net/regles/pillage-cadeau.htm)
confirme la non-exclusivité, sans activer les cadeaux. Avec 31 habitants,
7 MP et une capacité de 3 au deuxième tour de possession, le premier
pillage laisse 21 habitants et 7 MP. Après les trois ouvertures suivantes,
le rapport affiche `Pi=1/1`. Au septième tour de possession, sans
repillage et avec une main-d'œuvre suffisante, la capacité passe à 4 et
le stock à 11 MP. Une mine repillable en dehors du palier peut, elle,
être repillée lorsque l'ouverture affiche `Pi=1/1`.

Les tests couvrent l'arrondi, la capture, les doubles ordres, l'aperçu,
la reprise SQLite et le rejeu sans la base. La classe Pirate, le piratage
de flottes, `PI/NPI`, la conversion et les robots, les cadeaux et la
parité des anciennes notations à l'écran restent hors tranche.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_world_plunder_turn.py -v
```
