# T08 · Piller, nommer et régler le tour d’un cadeau

Le lot initial fournit des primitives de résolution officielles sans ordre jouable. À cette étape, aucun profil, checkpoint, rapport ou aperçu n’était modifié. Les raccordements du nommage et du pillage ordinaire sont décrits ci-dessous.

La référence est le [PDF R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), avec les décisions A5–A6 et l’oracle T08 de la [référence du jeu](../regles/reference-jeu-2002.md).

| Moment | Règle retenue | Source et vérification |
| --- | --- | --- |
| Poids 16, après capture | Le propriétaire à cette phase peut piller (`M_m P`). Un pirate qui a perdu le monde le peut aussi s’il le possédait à l’ouverture et si le propriétaire courant l’a déclaré pilleur. La déclaration va du propriétaire au pirate (`PI : j`) et sa révocation (`NPI : j`) retire ce droit. Une déclaration par un tiers, une déclaration inverse ou une autorisation au profit d’un joueur qui ne possédait pas le monde à l’ouverture ne suffit pas. | R02 § V.2, p. 23, § VI.2.1, p. 27–28 et § VIII.1, p. 47, décision A6. `PlunderAndNamingTests` couvre ces cas et un monde désormais neutre. |
| Poids 16, nommage | Seul le propriétaire courant peut donner un nom (`M_m = "Nom"`), même si le pirate évincé peut encore piller. On ne lit pas la propriété résultant d’un cadeau, qui intervient au poids 17. | R02 § III.1.1, p. 6 et § VIII.1, p. 47, décision A6. L’oracle T08 distingue P, qui a perdu le monde, et M, qui vient de le prendre. |
| Mise au point, cadeau | Une population ordinaire non pillée croît normalement dans la limite du plafond. Le tour où le monde est donné (`M_m C : j`), il n’extrait pas de MP. La règle spécifique du cadeau prime sur le passage général qui l’excepte. La capture bloque croissance et extraction. | R02 § III.1.5–6, p. 7–8, § VII.3.6–VII.4, p. 44 et § VIII.1, p. 47, décision A5. L’oracle T08 vérifie qu’un cadeau passe de 7 à 8 populations avec le tirage favorable et n’extrait rien malgré des mines disponibles. |
| Mise au point, pillage | Le pillage réussi interrompt la croissance ce tour-là, pas les suivants. Il bloque les mines le tour du pillage et les trois suivants. Au dernier rapport, `Pi=…/1` signifie que le monde récupère au tour en cours. Il peut alors être repillé. Sinon l’extraction reprend, sauf autre motif d’interdiction. | R02 § V.2, p. 23, § VI.2.1, p. 27–28 et annexe A, p. 52. Les tests rejouent la suite `4, 3, 2, 1` des compteurs d’ouverture après un pillage. |

`WorldAtWeight16` reçoit les deux propriétaires et les déclarations effectives sous forme de paires `(déclarant, pilleur)`, après application des déclarations et révocations. Le délai de récupération provient de l’état officiel à l’ouverture, celui dont le rapport précédent a été tiré. Zéro représente l’absence de délai, pas le nombre de pillages passés.

`settle_ordinary_world` reçoit la population après les autres effets et les faits déjà établis du tour. Le tirage injecté n’est utilisé que pour un arrondi de croissance ayant un effet possible. Le calcul normal d’extraction est fourni par l’appelant, avec la capacité minière et la main-d’œuvre disponible. Quand l’extraction est bloquée, ce calcul n’est pas appelé. Si capture et cadeau sont tous deux présents dans les faits fournis, le cadeau ne rétablit pas une croissance bloquée par la capture.

Ces primitives ne changent pas le propriétaire ou le nom. Elles ne résolvent pas les déclarations concurrentes, les conditions de capture et de cadeau, la neutralisation, la perte de population, le score du pillage, le renouvellement du compteur, les populations spécialisées ou l’extraction elle-même. En particulier, si le propriétaire courant et le pirate évincé autorisé donnent chacun un ordre de pillage sur le même monde, les deux passent le contrôle individuel. Le [profil D20](pillages-concurrents.md) tranche cette concurrence et le [profil T10f](cadeaux-mondes.md) raccorde le cadeau suivant.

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
La [décision D17](../decisions/mondes.md#nbl-d17--capacité-minière-pendant-la-récupération-acceptée-le-7-décembre-2026)
distingue capacité nominale et effective. Comme dans le rapport du PDF
p. 23, la capacité nominale reste inscrite pendant le blocage et atteint
son palier dès le septième tour de possession, quel que soit le délai.
La capacité effective vaut zéro pendant les quatre tours bloqués. Elle
ne donne alors ni MP ni points de capacité à l'Empereur. Un rapport avec
`Pi=…/1` indique que le tour publié était encore bloqué et que le suivant
récupérera sans repillage. Le score utilise de nouveau la capacité dès
cette récupération, même si la main-d'œuvre ne permet pas de l'extraire
entièrement. Une capture conserve le délai du monde. Elle remet le compteur
de possession à 1 et interdit l'extraction de ce tour selon D09, sans
modifier la règle D17 de score liée à la récupération.

Le rapport publié restitue les compteurs comme observation datée, et
seulement pour les mondes dont les détails sont observables. Un monde
simplement signalé ne révèle rien. Un souvenir n'est pas actualisé hors
observation. L'adversaire ne reçoit ni le détail de l'ordre ni son motif
de score, même s'il voit le monde. L'aperçu vérifie le sujet connu et
indique les conditions sans calculer ni pertes, ni réussite, ni score.
Un délai supérieur à 1 sur une observation du dernier rapport bloque le
dépôt. Ni la classe Empereur ni l'imminence d'un palier n'interdisent
désormais l'ordre. Le [formulaire et la fiche latérale](formulaire-pillage.md)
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
le stock à 11 MP. Si le pillage a lieu dès le septième tour de possession,
la capacité passe à 4 au même tour, sans point de capacité ni nouveau MP
au cours des quatre tours bloqués. Elle vaut 4 points à l'Empereur à la
reprise. Un repillage à l'ouverture `Pi=1/1` reste possible, avec ou sans
palier ce tour-là.

Les tests couvrent l'arrondi, la capture, les doubles ordres, l'aperçu,
la reprise SQLite et le rejeu sans la base. La classe Pirate, le piratage
de flottes, `PI/NPI`, la conversion et les robots, les cadeaux et la
parité des anciennes notations à l'écran restent hors tranche.

Dans `complet/1`, le pillage d'un monde à convertis (prorata), d'un monde
robotisé (robots épargnés), d'un monde bombé (« vierge de pillage ») et d'un
monde dont une avance minière attend suit NBL-D319 à NBL-D321
([partie complète, § 5.8.11](partie-complete.md)).

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_world_plunder_turn.py -v
```

## Pillage du Pirate sur un monde possédé

Le profil optatif `pillage-du-pirate/1` prolonge
[`piratage-automatique/1`](piratage-automatique.md) sans changer ce dernier.
Il raccorde le premier cas de R02 § VI.2.1 p. 28 : le Pirate peut donner
`M_m P` pour un monde ordinaire qui lui appartient au poids 16, dont un
monde capturé ce tour avant le pillage. Il n'a pas besoin d'une flotte
sur place. Le même ordre échoue si le monde a été perdu entre-temps
ou si son délai d'ouverture est supérieur à 1. Aucun ordre ni effet
de `PI/NPI` n'est activé et le cas de deux pilleurs autorisés reste ouvert.
Le profil optatif [`declarations-pilleurs/1`](declarations-poids-un.md#t08b--raccordement-de-pi-et-npi)
est la seule extension de cette règle au Pirate évincé. Il ne résout
pas le cas de deux ordres admissibles concurrents.

Le barème est **80, 50, 40, 30, puis 20 points** par pillage réussi. Il
utilise le rang du **monde**, y compris si le premier pillage a été fait
par un autre joueur ou par une autre classe. R02 § V.2 p. 23 décrit
`Pi=1` comme le premier pillage, avant de distinguer récompense et
malus selon la classe. L'annexe p. 52 rattache `Pi` au monde sans nommer
l'auteur. Le cas de R02 § VI.2.1 p. 28 associe 80 points à la première
fois du monde et laisse 20 habitants sur 30. Il sert aussi d'oracle
pour ne pas soustraire le malus de destruction aux disparitions
du pillage. Les autres classes restent à −40 points (R02 p. 23).
L'ancienne proposition H99 de points proportionnels aux ressources
et de perte de MP n'est pas retenue dans le profil R02.

D16 et D17 restent inchangées. Le stock de MP ne diminue pas, la
croissance est suspendue ce tour-là et l'extraction s'arrête quatre tours.
Le compteur de possession et ses paliers restent distincts du rang de
pillage. Par exemple, après un premier pillage par un Antiquaire (−40),
un Pirate qui récupère le monde doit attendre la fin du délai, puis peut
le piller comme deuxième pillage (50 points). Le piratage de flottes
intervient ensuite et son score reste distinct.

Le [formulaire](formulaire-pillage.md) présente le barème par rang sans
calculer d'effet chiffré sur un monde. Le motif de score est réservé
au Pirate dans son rapport publié. Les autres rapports ne montrent
que le monde tel qu'il est observable, sans dévoiler l'ordre ni le
score d'un autre joueur. Aucun format de point de reprise n'est changé.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_*plunder*.py' -v
```
