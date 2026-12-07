# T08 · Piller, nommer et régler le tour d’un cadeau

Le lot initial fournit des primitives de résolution officielles sans ordre jouable. À cette étape, aucun profil, checkpoint, rapport ou aperçu n’était modifié. Le raccordement ultérieur du seul nommage est décrit dans la dernière section.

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
