# La vue et les relations

Le serveur calcule un rapport par joueur (`partie/projection.py`). Ce qui n’y est pas ajouté n’est jamais publié, ni par une page, ni par un refus, ni par un aperçu.

## Ce qu’un joueur voit

Un monde est **vu** ce tour si le joueur :

- le possède à la fin du tour, y a une flotte à la fin du tour, ou en avait une au poids 5 ;
- l’a traversé, sondé, ou y a envoyé des habitants ou des robots ;
- y a des convertis de sa Foi, ou l’a perdu par conversion ce tour ;
- y est sorti d’un trou noir, y a perdu à l’arrivée une flotte piratée, ou le voit grâce à la Chose.

Le rapport décrit alors le monde : propriétaire, population, industries et industries actives, MP, protections, liaisons. Il montre les flottes en orbite, et les flottes qui y
sont passées. Les voisins d’un monde vu sont seulement signalés, par leur numéro. Les anciens renseignements restent, avec leur date.

| Recherche | Ce qu’elle ajoute |
| --- | --- |
| RAD 1, 2, 3 | Coordonnées de ses mondes ; puis des mondes vus ; puis de leurs voisins |
| ALI 0 | Nombre de vaisseaux d’une flotte étrangère |
| ALI 1 | VC et VT séparés |
| ALI 2, 3 | DEF, puis ATT des joueurs rencontrés. Un joueur d’ALI 4 ou plus ne se montre qu’à une ALI au moins égale |

Restent cachés aux joueurs jusqu’à la fin de la partie : la cargaison d’une flotte étrangère (sauf une bombe), les trésors des autres, leur classe et leur score, leurs
ordres, et le numéro du dernier tour (connu de tous en CRUEL). Le compte et le courriel d’un joueur ne sont jamais montrés aux autres.

L’arbitre voit les tours déjà joués, jamais les ordres en préparation (NBL-D499). Une fois la partie finie, « Revoir » montre tout à tous ses joueurs.

**Espionner** (poids 3) donne un classement estimé sur un sujet : populations, mondes, vaisseaux… La marge d’erreur va de 50 % avec un espion à zéro avec sept.
Le premier, le dernier et les joueurs rencontrés y paraissent ; un inconnu reste sans nom.

Fichiers : `regles/report_mentions.py`, `partie/projection.py`, `regles/radar.py`, `regles/espionage.py`.

## Rencontrer un joueur

Deux joueurs se rencontrent quand une flotte de chacun, avec au moins un vaisseau, finit le tour sur le même monde. La rencontre reste acquise. Un sondage, une trace ou le
nom d’un propriétaire ne suffit pas.

Il faut avoir rencontré un joueur pour lui écrire, lui montrer sa carte, le déclarer allié, l’autoriser, lui offrir un monde ou une flotte, ou viser son Jihad sur lui.
Un message à plusieurs demande que tous se soient rencontrés entre eux. L’arbitre écrit à qui il veut, même en CRUEL, et chacun peut lui répondre (NBL-D500). Dans
une partie [sans diplomatie](deroulement.md#les-parties-sans-diplomatie), les joueurs n’échangent rien entre eux, mais peuvent écrire à l’arbitre les premiers.

## Déclarer

Une déclaration vaut dès le tour où elle est jouée, jusqu’à son retrait. Elle ne vaut que **dans un sens** : A peut déclarer B allié sans que B le fasse.

| Déclaration de A pour B | Effet |
| --- | --- |
| Allié | Les vaisseaux de A n’embusquent pas ceux de B, ne prennent pas ses mondes (mais peuvent les rendre neutres, voir [les prises](prises.md)), ne bloquent pas ses industries et ne piratent pas ses flottes. Une agression contre B déclenche les tirs conditionnels de A |
| Chargeur de MP | B charge des MP sur les mondes de A |
| Chargeur, déchargeur de populations | B charge, ou décharge, des habitants et des robots sur les mondes de A |
| Pilleur | B peut piller un monde que A vient de lui prendre |

Fichiers : `regles/declarations.py`, `partie/diplomacy.py`.
