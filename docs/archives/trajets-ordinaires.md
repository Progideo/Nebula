# T11b · Trajets multi-sauts sur mondes ordinaires

Le profil `trajet-ordinaire/1` reprend la tranche [construction-vaisseaux/1](construction-vaisseaux.md), elle-même cumulative sur `duel-tour/1`, puis ajoute un ordre interne `Action.ROUTE` représenté par `RouteOrder`. Le saut simple garde son ancien ordre, son événement et ses résultats, y compris dans le nouveau profil. Aucun formulaire ni lecteur de syntaxe historique n’est ajouté.

Source effectivement consultée : [PDF R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), depuis l’[index Ludimail](https://nebula.ludimail.net/regles/). La [FAQ F03 du 1er septembre 2003](https://nebula.ludimail.net/FAQ.html) est citée comme éclairage historique et non comme nouvelle version de règle.

| Sujet | Règle ou limite appliquée | Source et vérification |
| --- | --- | --- |
| Longueur et liaisons | `RouteOrder(id, joueur, Action.ROUTE, flotte, path=(…))` liste les mondes atteints, pas le départ. Avec DEP 3, `A0 → W1 → W2 → W3` comporte trois transitions. Le moteur contrôle chaque connexion et ne cherche aucun chemin de remplacement. `F_f MM m n ... o` est le code attesté. Un seul saut reste `Action.MOVE`. | R02 § IV.3.1, p. 16 et § V.5, p. 25–26. Tests de budget DEP, liaison intermédiaire manquante et absence de déplacement automatique vers un autre monde. |
| Poids 14 et exclusivité | Les tirs sont résolus avant les déplacements. La flotte doit posséder au moins un VC ou VT à ce moment. Un trajet par la même flotte est exclusif avec le saut simple et les tirs. Le cas de fuite présent dans les combats directs ne devient pas soudainement jouable. | R02 § V.5, p. 25–26 et § VIII.1, p. 47. Tests de flotte vide, construction préalable, conflit et fuite refusée. |
| Trous noirs et interactions de transit | Aucun trou noir ne peut figurer dans le trajet. Un monde simplement traversé n’est ni le départ ni l’arrivée. La tranche ne résout pas l’embuscade, la présence d’une flotte étrangère ou neutre à l’étape traversée, ni le croisement avec un autre déplacement à ce point. Elle refuse aussi les protections adverses ou neutres sur un monde traversé. Une flotte tierce en paix ne provoque pas d’embuscade selon R02 mais demeure hors tranche en cas de croisement, car la chronologie d’observation n’est pas modélisée. | R02 §§ III.3, p. 9, VII.1.5, p. 39–40, VII.3.4–5, p. 43 et VIII.1, p. 47. Tests de gardes, d’arrivée en parallèle et de protection propre sans danger. Aucun résultat partiel ni tirage lié à ces refus. |
| Visibilité après résolution | Les événements internes notent chaque saut effectivement parcouru. Le rapport du propriétaire de la flotte peut actualiser ces mondes, selon les filtres déjà appliqués au détail et aux coordonnées. Le trajet ne donne aucune rencontre en lui-même. Ni les étapes ni les événements ne sont remis aux tiers. Les traces historiques de passage, dont certains segments peuvent être masqués, restent hors tranche. | R02 § VIII, p. 45 et annexe A, p. 53, FAQ R-I03 sur les mondes parcourus et [référence § 5](../regles/reference-jeu-2002.md#5-visibilité-et-parcours-joueur). Tests des deux rapports avec étape réservée au voyageur, route non exécutée et connaissance adverse cachée. |
| Aperçu et rejeu | L’aperçu restitue au joueur son intention seulement si les liaisons sont attestées dans son rapport, avec DEP et flotte connus. Un trou noir déjà identifié bloque la saisie. Il n’annonce ni visite, ni protection, ni croisement à partir de l’état réel. Le lot gelé incorpore le tuple ordonné du chemin dans son empreinte et la reprise conserve la forme précédente pour les autres ordres. | [Référence § 5 et T11](../regles/reference-jeu-2002.md). Tests V07, rejeu, réouverture SQLite avant et après calcul et empreintes de contrôle calculées sur le code précédent. |

Le refus de périmètre d’arbitrage ne vaut pas un rejet de saisie ni un mouvement partiel. Les anciens lots continuent d’être lisibles et d’obtenir les mêmes empreintes. Une version antérieure du programme ne peut pas interpréter un nouveau `RouteOrder` dans une sauvegarde. T11b ne prétend pas couvrir le cas T11 de téléportation par un trou noir.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_route_turn.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```

## Préparer un itinéraire dans l’éditeur web

Dans les profils qui prennent en charge le trajet, la fiche du monde de
départ ouvre l’éditeur d’ordres existant. Sur une flotte propre, le lien
« Préparer un itinéraire » affiche les liaisons publiées vers la prochaine
étape. Le joueur peut retirer la dernière étape et revenir en arrière.
Ces lectures n’initialisent ni ne modifient le brouillon, même en cas de
refus. Si un lien direct valide est ouvert avant le premier accès à
l’écran normal des ordres, il redirige vers cet écran, qui initialise le
brouillon vide et son jeton comme auparavant. L’enregistrement d’au moins
**deux sauts** passe par le formulaire et la révision habituels. Une fois
ajouté, l’ordre reste classé sous le monde d’origine et son édition
recharge les étapes dans l’ordre. Un seul saut garde son formulaire
« Déplacer la flotte ».

Le serveur vérifie à nouveau la flotte et chaque liaison contre le même
rapport, avec le DEP **déjà publié**, même si un ordre de recherche DEP
figure dans le brouillon. Un monde simplement signalé n’offre pas de
suite sans liaison publiée. Les trous noirs déjà identifiés ne sont pas
proposés ni acceptés. Un refus de saisie ne confirme pas l’existence d’un
monde ni d’une liaison absente du rapport. L’aperçu montre l’intention en
attendant l’arbitrage du passage, sans annoncer d’embuscade, d’arrivée ni
d’observation. Aucun changement des règles de déplacement ou de combat
n’est ajouté à cette interface.

Le stockage facultatif SQLite accepte une sixième valeur JSON, le tableau
ordonné d’étapes, seulement pour `RouteOrder`. Les ordres ordinaires
gardent leur représentation à cinq valeurs. Il n’y a ni réécriture à la
réouverture ni migration. Une ancienne version du magasin ne peut pas lire
un brouillon qui contient ce nouveau type. Le dépôt reste une action
séparée et seule sa confirmation peut produire un reçu.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_route_forms_web.py -v
```

La recette contrôle la navigation sans JavaScript, le contrôle de chaque
liaison, le refus des étapes cachées ou hors DEP, l’invariance si une
protection non publiée change, l’édition et le dépôt après réouverture
SQLite, et la conservation des anciens ordres.
