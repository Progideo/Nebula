# T10b · Cadeau de flotte et connaissance officielle du nom

La primitive interne `cadeau-flotte-r02/1` vérifie et applique le poids 17 pour une flotte, à partir de faits déjà arbitrés. Elle ne rend pas cet ordre jouable. La référence est le [PDF R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), complété par [A9 et T10](../regles/reference-jeu-2002.md) et par la [décision NBL-D02](../decisions/site.md#nbl-d02--échanges-après-rencontre-acceptée) pour la messagerie web.

| Sujet | Règle retenue | Source et oracle |
| --- | --- | --- |
| Nom officiel | Pour viser un autre joueur par une déclaration ou un cadeau, son pseudonyme doit figurer dans la rubrique des noms connus du dernier rapport officiel du donneur. Une rencontre ou un nom obtenu pendant le tour à résoudre n’y est pas encore. La connaissance est directionnelle. | R02 § VII.3, p. 42 et § VIII.1, p. 47. T10b refuse B au tour 4 s’il est absent du rapport 3. La rubrique du tour 4 peut autoriser B au tour 5, pas rétroactivement. |
| Cadeau de flotte | `F_f C : j` est exclusif. On le repère avant les déplacements et tirs, mais on ne l’applique qu’après les captures et le piratage, au poids 17. Le donneur doit posséder la flotte. S’il la donne, l’identifiant, la position, les vaisseaux et la cargaison sont conservés, le propriétaire change et la flotte est mise en paix. Le joueur neutre ne peut pas en être le destinataire. | R02 § VII.2, p. 41, § VII.3.6, p. 43–44, § VIII.1, p. 47 et annexe A, p. 52, où `C` marque le cadeau en paix. Tests de tir et déplacement incompatibles, de cible inconnue et de livraison sans perte. |
| Messagerie | Seule la rencontre mutuelle officielle et publiée ouvre l’échange. Une connaissance unilatérale du nom suffit au cadeau mais pas à la messagerie. | NBL-D02, A9 et § 5 de la référence. La recette interroge le vrai service de publication V09 pour vérifier le refus avant publication et lorsqu’un nom est connu sans rencontre mutuelle. |

`resolve_fleet_gifts_v1` reçoit un lot gelé complet pour repérer les conflits d’exclusivité, les flottes au début du poids 17 et les joueurs déjà contrôlés par l’arbitre. Il attend un enregistrement `PublishedNames` par joueur, de la même partie et du tour précédent. L’appelant de confiance doit former ces données à partir de la rubrique officielle publiée. Ni la carte, ni les traces, ni les noms saisis par un joueur, ni les rencontres de messagerie ne constituent cette rubrique. `PublishedNames.permits_reference` exprime la précondition commune aux déclarations, sans les appliquer. Le résultat de la phase est privé et ne contient pas la liste des noms connus.

Les anciens rapports ne stockent pas la rubrique des noms connus. Le
[profil optatif T10c](noms-officiels.md) la publie pour une première
situation attestée. Le [lot T10d](noms-officiels.md#t10d--rattacher-les-noms-au-lot-gelé)
la lie au lot d'ordres gelé et à l'entrée du tour pour le rejeu. Les
conditions historiques d'acquisition ne sont pas inférées depuis
l'affichage ni depuis les droits d'échange.

Si la cargaison ne tient plus après changement de propriétaire, la primitive refuse le scénario sans inventer de perte ou de déchargement. R02 § IV.3.5, p. 18 et § V.3, p. 23 rattachent la capacité des VT au niveau CAR du propriétaire, mais ne précisent pas le sort du surplus lors d’un cadeau. Par exemple, un VT contenant deux MP chez un donneur à CAR 2 ne peut en contenir qu’une chez un receveur à CAR 1. Cette garde n’est pas une règle de refus de cadeau destinée aux joueurs.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_fleet_gifts.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```

## T10e · Raccordement au poids 17

Le profil optatif `cadeaux-flottes/1` prend l'ordre structuré
`offrir_flotte`. La validation au dépôt regarde la flotte propre du
dernier rapport et n'accepte qu'un destinataire nommé dans ce même
rapport. Toute cible inconnue, y compris soi-même, reçoit le même
diagnostic. L'aperçu ne prédit pas la propriété future ou les
conditions de cargaison. Il n'y a pas de nouvel écran.

Le moteur lit le registre officiel gelé, puis vérifie la propriété
après le piratage, avant de transférer la flotte en paix. Un don
valablement déposé peut donc échouer au poids 17 si le donneur vient
de perdre la flotte. Le destinataire reçoit la cargaison dans son
rapport propre. Le donneur ne voit ni le rapport adverse, ni un
droit d'échange déduit du seul nom.

Le profil traite les cargaisons tenant dans le nouveau CAR, sans
couvrir les cadeaux de monde, les trésors, les flottes non possédées
au dépôt ou les interactions déjà exclues. Le dépassement de CAR
n'est pas interprété comme une règle de refus dans le jeu historique.

Le [profil D19](cargaison-changement-proprietaire.md) traite le surplus
lors d’un cadeau réussi. Cette règle ne remplace pas la garde
historique de `cadeaux-flottes/1`.
Le [profil de cadeau de monde](cadeaux-mondes.md) raccorde séparément
`M_m C : j` au même poids. Les deux ordres ne visent pas les mêmes objets.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_fleet_gift_turn.py -v
```
