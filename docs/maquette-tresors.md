# Nebula — Maquette des trésors

**Proposition à valider.** Cette planche statique utilise une partie fictive.
Elle ne modifie ni le moteur, ni les rapports, ni les écrans existants.

![Aster consulte ses trésors et prépare un chargement pour la flotte d’un autre joueur à la même orbite](maquettes-nebutil/10-tresors.svg)

## Parcours proposé

Depuis le dernier rapport publié, Aster ouvre le monde N sur la carte.
La fiche latérale sépare les pièces **au sol** et les pièces **à bord**
de ses flottes. Les coordonnées et la carte ne changent pas. Les
mondes restent des carrés avec leur identifiant à l’intérieur et
la fiche porte la date de la dernière observation.

| Point de départ | Action | Ce que le joueur vérifie |
| --- | --- | --- |
| Pièce détenue, sur un monde ou une flotte propre | **Charger sur une flotte** | Une seule pièce est sélectionnée. La destination est une flotte propre ou d’un autre joueur, publiée en orbite du même monde ordinaire. Si la pièce est déjà embarquée, sa flotte actuelle est exclue. Aucun filtre de classe ni détail de cargaison. |
| Pièce à bord d’une flotte propre | **Décharger sur le monde** | La destination est le monde ordinaire de l’orbite de départ. Le joueur n’a pas besoin de le posséder. Un saut prévu plus tard ne change pas le lieu du déchargement. |
| Monde d’un Antiquaire | **Musée** dans la fiche et le score publié | Un seul musée pour le monde à partir de 12 pièces au sol. Les pièces à bord sont exclues. Les points déjà publiés sont distincts de l’inventaire ou des ordres en attente. |

**Ajouter au brouillon** insère l’ordre dans la section du monde de
départ sans quitter **Ordres**. Il ne réserve pas le trésor et ne
garantit pas le résultat. Les ordres de tous les mondes restent
visibles. **Envoyer mes ordres**, sous la liste complète, ouvre
**Vérifier mes ordres**. Seul **Confirmer l’envoi** déclenche le
dépôt. Si la vérification détecte un doublon ou si
le dépôt est refusé, le dernier reçu accepté reste valable et le
brouillon reste modifiable jusqu’à l’échéance.

## Visibilité proposée pour la première version

| Situation | Affichage et action |
| --- | --- |
| Dernier rapport publié, joueur détenteur | Nom de la pièce, support et tour de publication. Action uniquement si le profil et le tour l’autorisent. |
| Rapport archivé ou ancienne observation | Information datée et en lecture seule. Aucun raccourci n’anticipe une détention actuelle. |
| Flotte adverse connue dans l’orbite | Nom public de la flotte et pseudonyme déjà publié si autorisé. Elle peut être destinataire. Ni le nombre ni l’identité de ses trésors ne sont affichés. |
| Inventaire propre vide ou aucun destinataire admissible | « Aucun trésor détenu dans ce rapport » ou « Aucune flotte connue dans cette orbite ». Les liens, erreurs et listes ne distinguent pas un objet caché d’un objet inexistant. |
| Tour clos, résolu mais non publié, ou profil incompatible | Le dernier rapport publié reste consultable. Aucun futur inventaire, résultat adverse ou détail du catalogue de la partie n’est révélé. |

Le choix **inventaire propre seulement** est une proposition pour ce
premier écran. Dans l’exemple de R02 § V.3, un rapport historique
montre aussi une pièce identifiée sur une flotte adverse. Étendre
ensuite cet affichage aux observations autorisées demanderait une
projection explicite. Ce n’est pas une interdiction de les observer
dans les règles de jeu ni une permission de les chercher dans
l’état de l’arbitre.

## Vérifications attendues avant réalisation

- Une pièce au sol et une pièce à bord sur la même orbite apparaissent
  dans des listes distinctes. Une destination publiée de classe
  différente reste proposée. Un changement de cargaison adverse
  cachée ne modifie ni cette liste ni les diagnostics.
- Un largage puis un saut placent la pièce au départ. Un chargement
  puis un saut la laissent sur la flotte. La fiche ne prédit ni le
  transfert ni le score. Les poids 10, 12 et 14 restent ceux du moteur.
- Un monde de l’Antiquaire avec 24 pièces affiche toujours un seul
  musée. Le dénominateur d’une collection finale et les pièces
  neutres ou adverses ne sont pas révélés par cet écran.
- Un brouillon n’altère pas le rapport ni le reçu. Une publication
  valide, et elle seule, met à jour l’inventaire et les lignes de score.

D’après la [maquette validée des ordres](maquette-ordres-diplomatiques.md),
la [référence de jeu approuvée](reference-jeu-2002.md#5-visibilité-et-parcours-joueur),
les [décisions D23 à D27](decisions.md) et la
[recette du moteur de trésors](scores-tresors.md). Le portage et la
syntaxe historique sont décrits par [R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ V.3, pp. 24–25. Aucun code d’écran dans ce lot.
