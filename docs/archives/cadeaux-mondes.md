# T10f · Cadeau de monde au poids 17

Le profil optatif `cadeaux-mondes/1` prolonge
`pillages-concurrents/1` et raccorde `M_m C : j` à l'ordre
structuré `offrir_monde`. Les profils suivants en héritent par leurs gardes.

## Saisie et résolution

Au dépôt, le monde doit figurer dans le dernier rapport du joueur
et le destinataire dans sa rubrique officielle des noms connus.
Le dépôt ne présage pas la réussite de la capture. Si seul le nom
du destinataire sera découvert ce tour, le don doit attendre le
tour suivant et la publication du rapport. La résolution consulte
la rubrique gelée et exige la possession réelle du monde par
l'auteur au poids 17. Elle s'exécute donc après capture, nommage,
pillage et piratage. La cession conserve les structures, protections,
ressources, populations, nom et historique du monde. Les flottes
en orbite restent indépendantes et ne sont pas offertes avec lui.
Un identifiant de monde identique à celui d'une flotte ne crée
aucune exclusivité. Le cadeau ne rejoue aucune capture ni aucun
piratage. Il n'ajoute pas de contact diplomatique.

Deux offres du même auteur pour un même monde sont rejetées au dépôt.
[D21](../decisions/captures.md#nbl-d21--un-cadeau-de-monde-par-tour-acceptée-le-7-décembre-2026)
limite le transfert à un seul cadeau par monde. Toutes les possessions
sont vérifiées sur le même état, à l’entrée du poids 17. Si A donne
son monde à B, l’ordre de B pour le donner à C reste sans effet ce
tour. Ni l'ordre de dépôt ni l'identifiant des ordres ne départagent
les joueurs. B peut redéposer son ordre au tour suivant. Il n'est
jamais reporté automatiquement.

## Production, possession et visibilité

Le monde ne produit aucune MP au tour du transfert. Si c'est une
mine, sa capacité acquise est conservée mais son compteur de
possession repart à zéro au poids 17, sans gagner de palier ce tour.
Une mine capturée puis offerte passe successivement au compteur
1 de la capture (D09), puis au compteur 0 du cadeau. Le tour suivant
peut produire et crédite le premier tour de possession selon
les conditions normales. La croissance ordinaire suit A5 :
7 habitants sous le plafond passent à 8 avec un tirage favorable,
même après un cadeau. Le transfert ne rétablit pas la croissance
le tour d'une capture ou d'un pillage et ne réinitialise pas le
délai de récupération d'un pillage.

Le donneur reçoit le résultat de son ordre dans son rapport
individuel. Le bénéficiaire apprend qu'il possède le monde dans
sa vue de propriétaire après publication et ne reçoit pas l'ordre
du donneur. Le statut officiel reste privé jusqu'à la publication.
Un tiers n'observe que ce qui lui est permis par les règles
ordinaires. Aucun écran ni formulaire de cadeau n'est ajouté.

Les mondes spéciaux, convertis, robots et l’inventaire de trésors
restent hors de cette tranche initiale. Le [profil à trésors
déjà placés](scores-tresors.md#t09c8--trésors-dun-monde-donné) en étend
le cas d’un monde offert sans déplacer ses objets. Les gardes précédentes sur le blocage industriel variable
et le changement de propriétaire d'un marché marchand restent
applicables. Le nommage d'un monde minier n'est pas élargi.

## Référence et recette

[R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § VII.3 p. 42,
§ VII.3.6 p. 43–44 et § VIII.1 p. 46–47, fixe le nom connu, la phase
et l'absence de MP. La p. 45 précise que le cadeau de monde ne rend
pas les vaisseaux de protection exclusifs. Les exemples Ludimail
[Capture–Nommage–Cadeau](https://nebula.ludimail.net/regles/capture-nommage-cadeau.htm)
et [Pillage–Cadeau](https://nebula.ludimail.net/regles/pillage-cadeau.htm)
attestent les enchaînements. La [FAQ Ludimail](https://nebula.ludimail.net/FAQ.html),
R-M05, R-M08 et R-M12, distingue les flottes et le compteur de
possession. Pour la croissance, [A5](../regles/reference-jeu-2002.md#7-écarts-et-décisions-dinterprétation)
écarte l'interdiction générale de F03, tout en maintenant les
restrictions propres aux captures et pillages. A9 interdit
d'anticiper une rencontre, pas d'anticiper une capture.
La limite d'un don et l'absence de report automatique sont des
décisions D21, indépendantes des exemples historiques.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_world_gift_turn.py -v
```
