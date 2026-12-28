# Lot 14d · Recette intégrale du pilote fictif

[La recette](../../tests/test_pilot_end_to_end.py) joint sur de vraies connexions SQLite les écrans [Inscription](inscription-web.md), [Préparation](preparation-web.md), [Dépôt](depot-web.md), [Suivi arbitre](suivi-arbitre-web.md) et [Archive](archive-pilote.md). Elle utilise les formulaires effectivement rendus par WSGI et les commandes internes séparées de lancement, de résolution et de publication. Les trois bases et toutes les identités sont temporaires ou fictives. Aucun serveur réseau, aucun transport de notification et aucun déploiement ne sont utilisés.

| Étape | Preuve attendue |
| --- | --- |
| Inscription et carte | Trois préférences par compte. L’administrateur génère la carte, crée une liaison ramenant les départs à moins de six sauts, constate l’échec du contrôle, puis rétablit la carte. L’arbitre voit les rangs et départs validés sans identifiants de compte. |
| Gel et amarrage | Une erreur SQLite injectée après la tentative de verrouillage laisse les inscriptions ouvertes. La reprise gèle le dossier et les inscriptions ensemble. Les durées retenues de 1 et 2 donnent 2 tours selon NBL-D06. La base du pilote et les rapports n’apparaissent qu’après l’appel interne explicite à `provision_pilot`. |
| Tours et publication | Un joueur ajoute puis enlève un ordre, confirme la révision vide et reçoit un reçu à zéro ordre. L’autre reste ONR. Aux deux échéances, l’accord de l’arbitre porte sur l’empreinte du lot exact. Au dernier tour, une panne pendant la seconde projection laisse les deux anciens rapports inchangés et aucune archive consultable. |
| Reprise, archive et rejeu | Après réouverture, le résultat déjà calculé est publié sans nouveau calcul ni double publication. Chaque compte n’archive que son résultat et ses anciens rapports, sans nouveau dépôt. Le dossier interne rejoue à l’identique, avec ordre et tirages, après suppression de la base temporaire du pilote. |
| Avis de publication | Avant commit, aucun avis n’est préparé. Après commit, un avis par joueur. La réouverture du registre ne recrée pas les avis et ne permet pas de réserver de nouveau un avis confirmé ou incertain. Une confirmation ultérieure est enregistrée avec le jeton initial. Aucun transport n’est simulé au-delà de ces états. |

La durée rapprochée est limitée à cette recette `fin-pilote-sans-tresors/1`. Elle ne qualifie pas l’ensemble des règles classiques ni une mise en exploitation réelle.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_pilot_end_to_end.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```

## Vues de démonstration

Depuis la racine du dépôt, le script local ne lit aucune base existante. Il
crée uniquement des fichiers SQLite temporaires et utilise le même rendu web
que la recette. Le rôle est fixé au démarrage et ne peut pas être choisi par
une requête. Ce script ne fournit pas une authentification de production.

```sh
PYTHONPATH=src python3 examples/parcours_pilote.py --vue inscription
```

Ouvrir l’adresse locale affichée. Pour changer de vue, arrêter le script et
remplacer `inscription` par `preparation`, `affectations`, `ordres` ou `archive`. Le
serveur écoute uniquement sur `127.0.0.1`. Chaque démarrage repart de données
fictives. Le test vérifie les cinq pages en mémoire WSGI et ne qualifie pas le
rendu dans un navigateur.

## Pilote ordinaire v3

Le profil fictif `pilote-ordinaire/3` ouvre la publication terminale avec
les opérations ordinaires déjà raccordées : postures, capture, fuite,
blocus sur orbite stable, production, recherche et logistique. Ce profil
n'étend pas la portée de chacune de ces règles. Il ne calcule ni
trésor ni bonus final historique. Les profils de règles non terminaux
et les pilotes précédents gardent leur contrat et leurs anciens rapports.

Une seconde [recette WSGI/SQLite](../../tests/test_pilot_end_to_end.py) part de
l'inscription et du même gel arbitré. A prépare sa flotte, se déplace et
investit deux UP en CAR. B ne dépose pas d'ordre. Au dernier tour, A remet
sa flotte en paix, revient à son départ et dépense treize UP réparties
entre CAR, plafond de population et construction d'industrie. Après
panne de projection, la reprise publie le résultat déjà calculé et
l'archive de 49 points reste propre au seul compte de A. Le dossier
rejoue sans base et retrouve CAR 2, 21 habitants, 14 industries et 5 MP.

Le [test de terminaison sous blocus](../../tests/test_blockade_turn.py) relie
séparément l'oracle NBL-D07 et la publication terminale. Les 24 UP
sont admises dans le v3. Avant publication, l'archive reste inaccessible,
même après résolution. Ces contrôles restent fictifs. Ils ne remplacent ni la
qualification du navigateur ni la validation d'une partie intégrant les sept
classes et l'ensemble des règles de 2002.

## Pilote ordinaire v4

Le profil terminal `pilote-ordinaire/4` reprend le moteur des
[conventions minières](extraction-mines.md), avec les arbitrages du
sondage et du tir concentré. Les profils v1–v3 et
`mines-conventions/1` gardent leur droit de terminaison précédent.

Le [dernier tour fictif](../../tests/test_terminal_mining_pilot.py) réunit
trois joueurs, dont un ONR. Une mine produit 8 MP grâce à sa naissance,
une autre passe à un tour de possession après une émigration et ne
produit pas, une sonde perd un seul MP excédentaire et deux demi-tirs
détruisent un seul VC. L'archive de **17 points** n'apparaît qu'après
publication officielle. La réouverture conserve les archives propres et
le dossier rejoue sans la base SQLite.

Ce cas n'ajoute pas les trésors, les règles propres aux autres classes,
ni les bonus historiques. Aucun déclenchement, avis ou lancement réel.

## Pilote ordinaire v5

`pilote-ordinaire/5` prolonge le profil expérimental
`annulation-embuscade/1`, y compris les flottes vidées par un tir et les
embuscades isolées déjà couvertes. Il autorise la publication terminale et
l’archive privée existantes, sans changer les pilotes v1 à v4 ni élargir les
gardes des [embuscades et de leur annulation](embuscades.md). Ce n’est pas
une finale du jeu classique complet. Aucun trésor, bonus historique,
autre classe, ordonnance d’exploitation ni nouvelle interface n’est ajouté.

La [recette spécifique](../../tests/test_terminal_combat_pilot.py) réutilise
deux combats sur des mondes distincts. Une flotte subit une embuscade en
traversant N et termine sur S avec 4 VC et 4 MP, après la perte de 8 VC et
6 MP. En B0, un tir détruit le dernier VT d’une autre flotte et son MP.
L’enveloppe vide reste en B0 puis devient neutre. A garde 30 habitants,
30 industries et 30 industries actives sur A0. Son score final est donc
**63 points** (3 + 30 + 30). L’antiquaire B reste à **0** sans trésor. Un
second oracle vérifie séparément qu’un `Z m` du propriétaire peut annuler
l’embuscade dans ce profil et ne modifie pas la flotte défensive.

Le dernier tour fictif est arbitré. A remet deux révisions avant
l’échéance et seule la seconde entre dans le lot gelé. L’absence de dépôt
de B reste un ONR, même si B tente de confirmer zéro ordre à H. Le calcul
attend l’accord de l’arbitre sur l’empreinte exacte du lot. Avant publication,
aucun rapport final ni aucune archive n’est accessible. Après publication
et réouverture de SQLite, chaque joueur lit uniquement son archive et ses
anciens rapports, sans nouveau dépôt. Le dossier interne rejoue le résultat
à l’identique une fois la base supprimée. Aucun transport n’est activé.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_terminal_combat_pilot.py -v
```

## Pilote ordinaire v6

Le profil fictif `pilote-ordinaire/6` étend la qualification de fin de
partie à la [traversée directe d’un trou noir](traversee-trou-noir.md) et
aux [livraisons marchandes](marchand-livraisons.md). Les profils v1 à v5
et les profils expérimentaux conservent leurs capacités antérieures.

Dans le [test de fin de partie](../../tests/test_terminal_trade_pilot.py),
A décharge dix MP sur un marché à quatre industries et envoie une autre
flotte dans un trou noir. B ne dépose rien. L’accord se fait sur le lot
gelé, puis le résultat reste privé tant que le tour n’est pas publié.
La reprise publie les pertes et les 56 points dans le rapport d’A, met
à disposition les archives individuelles et ne crée pas de tour suivant,
même si une échéance avait été fournie. Le dossier rejoue les mêmes
tirages et résultats après suppression de SQLite.

Ce pilote reste partiel et fictif. Il ne raccorde ni les trésors, ni tous
les effets des sept classes, ni un calendrier ou un transport réel.

## Pilote ordinaire v7

Le profil fictif `pilote-ordinaire/7` prolonge la recette v6 avec le
[sondage par VI et VP](sondage-vi-vp.md), la
[conversion marchande sur une même flotte](marchand-transformation-vt.md)
et la [capture d'enveloppes vides](enveloppes-vides.md). Les autres
profils, dont v6, ne gagnent aucun ordre ni effet.

Dans le [test de finale](../../tests/test_terminal_exploration_pilot.py), A
prépare un sondage VI et une traversée directe dans le brouillon, puis
dépose explicitement les deux ordres. B est ONR. Au poids 2, le VI est
consommé. Au poids 14, la traversée vide la flotte. B n'en récupère que
l'enveloppe, en guerre, grâce à ses protections au point d'arrivée.
L'accord de l'arbitre et le résultat privé ne publient encore rien.
Après réouverture de SQLite, A reçoit ses ordres et son résultat de
traversée. B reçoit la flotte, sans information sur le trajet. Les
deux archives s'ouvrent et aucun nouveau tour ne démarre. Le rejeu
reproduit le résultat à l'identique sans SQLite. Les avis sont seulement
préparés dans un registre local.

Le [lanceur](recette-navigateur-multirole.md) propose `--profil v7`
sur des données fictives. La dotation de départ comprend un VI pour
essayer l'ordre de sondage sur un voisin dès le premier tour. Le test
de recette locale vérifie ce parcours avec deux comptes, persistance
du brouillon, clôture, accord, publication et archive. Ce profil
n'active ni la conversion marchande vers une autre flotte ni les
fonctionnalités encore hors tranche.

## Répétition sur trois tours avec ALI et relances

Le [scénario approuvé, § 3 à 6](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal)
fixe le dépôt zéro, l’ONR, les créneaux et la reprise. La répétition
applique [NBL-D04](../decisions/deroulement-du-tour.md#nbl-d04--modes-de-gestion-et-validation-des-tours-acceptée),
le [contrat des relances](relances-ordres.md) et le
[contrat des avis](avis-publication.md). Les oracles de révélation et de
masquage reprennent [R02 § IV.3.6, p. 18](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
et sa [tranche M03e](recherche-technologique.md#m03e--renseignements-ali-et-contre-espionnage).

Le [test de répétition](../../tests/test_pilote_ali_relances.py) utilise le profil
`renseignements-ali/1`, un instantané fictif avant le tour 4, deux fichiers
SQLite temporaires et une horloge UTC injectée. Les échéances des trois
tours sont espacées de sept jours. Le mode est automatique avec validation
administrateur uniquement en cas d’ONR.

| Tour | Données du scénario | Résultat attendu |
| --- | --- | --- |
| 4 | A dépose un ordre de recherche de 15 UP et atteint ALI 3. B confirme un dépôt de zéro ordre après la préparation de H−48. C garde un brouillon et tente de le déposer à H. Une panne interrompt la projection du rapport de B après le calcul officiel. | Seul C peut être relancé aux deux créneaux. La réserve H−48 de B est refusée après son dépôt et C est le seul ONR. Le lot attend l’administrateur. Aucun rapport ni avis du tour 4 avant la publication complète. Après réouverture, une seule publication, sans nouveau calcul. A reçoit DEF 9 et ATT 7 de B. B à ALI 2 ne reçoit que DEF 3 de A. |
| 5 | C revient et confirme zéro ordre, comme A. B investit 8 UP et atteint ALI 4. Une confirmation d’avis de B est perdue après la réserve, tandis que celle de A est enregistrée. | Aucun ONR ni accord requis. A connaît toujours B, mais ne reçoit plus ses niveaux militaires dans le rapport 5. Le rapport 4 reste inchangé. Le tour suivant est ouvert. L’avis déjà confirmé de A et l’avis incertain de B ne sont pas réservés à nouveau. |
| 6 | A investit 5 UP et atteint aussi ALI 4. B et C remettent zéro ordre. | À ALI égal, A revoit DEF 9 et ATT 7. La réouverture ne répète pas les publications acquises. Les trois dossiers internes rejouent les résultats exacts hors base. Le registre d’avis ne contient que des clés partie/tour/pseudonyme/type et les données d’état de ces avis, aucune adresse de compte. |

Les ordres et le reçu du premier tour passent par le service WSGI
existant avec comptes fictifs. Les niveaux sont aussi comparés dans les
rapports HTML. Les états d’avis sont enregistrés comme données d’essai
dans le registre, sans transport ni remise effective.

Ce cas ne qualifie ni une finale sous `renseignements-ali/1`, ni un
ordonnanceur, une authentification, un navigateur réel ou une politique
de relance en production. La fin et les archives restent vérifiées sur
les profils terminaux fictifs décrits ci-dessus. Cette répétition n’est
pas une autorisation de lancer une partie ni de passer en publication
automatique réelle.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_pilote_ali_relances.py -v
```
