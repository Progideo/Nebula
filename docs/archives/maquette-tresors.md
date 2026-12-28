# Nebula — Maquette des trésors

**Maquette validée le 7 décembre 2026.** Les planches statiques
utilisent une partie fictive. Elles décrivent le parcours du profil
`tresors-web/1`.

## Parcours proposé

### Fiche du monde et de ses flottes

Depuis le dernier rapport publié, Aster ouvre le monde N sur la carte.
La fiche latérale sépare les pièces **au sol** et les pièces **à bord**
de ses flottes, en distinguant chaque flotte. Toutes les pièces
autorisées sont affichées, y compris quand la fiche devient longue.
On fait défiler la page, sans liste tronquée, pagination, repli
par défaut ni lien « Voir les autres pièces ». Les coordonnées et
la carte ne changent pas. La fiche porte la date de la dernière
observation. Elle permet de préparer un ordre, sans bouton d’envoi
du tour.

![La fiche du monde N affiche les douze trésors au sol et les deux trésors de FA. Elle n’affiche pas le bouton d’envoi.](maquettes-nebutil/11-fiche-tresors.svg)

| Point de départ | Action | Ce que le joueur vérifie |
| --- | --- | --- |
| Pièce détenue, sur un monde ou une flotte propre | **Charger sur une flotte** | Une seule pièce est sélectionnée. La destination est une flotte propre ou d’un autre joueur, publiée en orbite du même monde ordinaire. Si la pièce est déjà embarquée, sa flotte actuelle est exclue. Aucun filtre de classe ni détail de cargaison. |
| Pièce à bord d’une flotte propre | **Décharger sur le monde** | La destination est le monde ordinaire de l’orbite de départ. Le joueur n’a pas besoin de le posséder. Un saut prévu plus tard ne change pas le lieu du déchargement. |
| Monde d’un Antiquaire | **Musée** dans la fiche et le score publié | Un seul musée pour le monde à partir de 12 pièces au sol. Les pièces à bord sont exclues. Les points déjà publiés sont distincts de l’inventaire ou des ordres en attente. |

### Page Ordres

La [maquette des ordres déjà validée](maquette-ordres-diplomatiques.md)
reste la référence. Le formulaire de trésor s’ajoute au bloc de
création de nouveaux ordres. **Mes ordres du tour**, avec tous les
ordres déjà créés et ceux nouvellement ajoutés, reste sous ce bloc
sur ordinateur comme sur petit écran. **Ajouter au brouillon**
insère l’ordre dans le groupe de son monde de départ. Cela ne
réserve pas le trésor et ne garantit pas le résultat.

**Envoyer mes ordres** est affiché uniquement sous la liste intégrale
du tour. Il est absent des fiches et de toute vue partielle, filtrée, paginée
ou en cours de chargement. Une liste complète plus longue que
l’écran reste complète et peut défiler jusqu’au bouton. Une liste
intégrale vide permet toujours le dépôt explicite à zéro ordre.
Le clic ouvre **Vérifier mes
ordres**. Seul **Confirmer l’envoi** déclenche le dépôt. Si la
vérification détecte un doublon ou si
le dépôt est refusé, le dernier reçu accepté reste valable et le
brouillon reste modifiable jusqu’à l’échéance.

![Page Ordres validée avec un formulaire de trésor ajouté au bloc de création, les quatre ordres sous le bloc, puis le bouton d’envoi.](maquettes-nebutil/10-tresors.svg)

## Visibilité de la première version

| Situation | Affichage et action |
| --- | --- |
| Dernier rapport publié, joueur détenteur | Nom de la pièce, support et tour de publication. Action uniquement si le profil et le tour l’autorisent. |
| Rapport archivé ou ancienne observation | Information datée et en lecture seule. Aucun raccourci n’anticipe une détention actuelle. |
| Flotte adverse connue dans l’orbite | Nom public de la flotte et pseudonyme déjà publié si autorisé. Elle peut être destinataire. Ni le nombre ni l’identité de ses trésors ne sont affichés. |
| Inventaire propre vide ou aucun destinataire admissible | « Aucun trésor détenu dans ce rapport » ou « Aucune flotte connue dans cette orbite ». Les liens, erreurs et listes ne distinguent pas un objet caché d’un objet inexistant. |
| Tour clos, résolu mais non publié, ou profil incompatible | Le dernier rapport publié reste consultable. Aucun futur inventaire, résultat adverse ou détail du catalogue de la partie n’est révélé. |

Le premier écran affiche **l’inventaire propre seulement**. Dans
l’exemple de R02 § V.3, un rapport historique
montre aussi une pièce identifiée sur une flotte adverse. Étendre
ensuite cet affichage aux observations autorisées demanderait une
projection explicite. Ce n’est pas une interdiction de les observer
dans les règles de jeu ni une permission de les chercher dans
l’état de l’arbitre.

## Critères de recette

- Les 12 pièces au sol et les deux pièces de FA sont toutes
  présentes dans des listes distinctes. Refaire le contrôle avec
  plusieurs flottes et assez de pièces pour faire défiler la page.
  Une destination publiée de classe
  différente reste proposée. Un changement de cargaison adverse
  cachée ne modifie ni cette liste ni les diagnostics.
- Un largage puis un saut placent la pièce au départ. Un chargement
  puis un saut la laissent sur la flotte. La fiche ne prédit ni le
  transfert ni le score. Les poids 10, 12 et 14 restent ceux du moteur.
- Un monde de l’Antiquaire avec 24 pièces affiche toujours un seul
  musée. Le dénominateur d’une collection finale et les pièces
  neutres ou adverses ne sont pas révélés par cet écran.
- La page Ordres complète montre les quatre ordres, sans filtre,
  sous les formulaires. Son unique bouton d’envoi suit la
  dernière ligne. Il n’est pas rendu dans une vue limitée à N
  ni dans la fiche de monde ou de flotte.
- Un brouillon n’altère pas le rapport ni le reçu. Une publication
  valide, et elle seule, met à jour l’inventaire et les lignes de score.

D’après la [maquette validée des ordres](maquette-ordres-diplomatiques.md),
la [référence de jeu approuvée](../regles/reference-jeu-2002.md#5-visibilité-et-parcours-joueur),
les [décisions D23 à D27](../decisions/README.md) et la
[recette du moteur de trésors](scores-tresors.md). Le portage et la
syntaxe historique sont décrits par [R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ V.3, pp. 24–25. La [recette web](../../tests/test_treasure_web_pilot.py)
contrôle le parcours et les droits en conditions fictives.
