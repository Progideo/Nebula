# T09y — Partager les points et les effets de la MEVA

Le [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
prévoit 20 points par MEVA effectuée (§ VI.6, p. 32). Au poids 12
(§ VIII.1, p. 47), l’ordre non exclusif `F_f E x VC P` destine les
VC à la population et `F_f E x VC CM` à la capacité minière
(§ VI.6.2, pp. 34–35). Cette brique reçoit les sacrifices déjà
validés et le nombre de places disponibles sur le monde.

Tant que tous les sacrifices rentrent, chacun perd ses VC et
reçoit 20 points par unité. Si plusieurs Explorateurs présentent
plus de sacrifices que de places, chacun perd tout ce qu’il a
engagé. L’enveloppe de points de ce monde vaut 20 fois le nombre
de places. Elle est répartie au prorata des sacrifices totaux
par joueur et arrondie suivant [NBL-D05](../decisions/README.md).

Les effets sont distincts des points. Chaque VC sacrifié a la
même chance d’être tiré sans remise. Le résultat conserve le
nombre d’effets P et CM, sans attribuer individuellement les
effets aux joueurs. Deux intervalles pondérés représentent les
VC de chaque type et leur taille diminue à chaque tirage. Dès
qu’il ne reste qu’un seul type, les effets restant à appliquer
sont déterminés et aucun autre tirage n’est nécessaire.
Les tirages d’effet et d’arrondi ont des adresses de rejeu
distinctes. L’ordre des entrées ne change pas le résultat.

Dans l’exemple R02, E1 sacrifie 4 VC en CM et E2 2 VC en P
et 3 VC en CM. Avec six places, tous les 9 VC sont perdus.
E1 marque 53 points et E2 67. Les tirages peuvent donner
6 CM ou 4 CM et 2 P, sans modifier les pertes ni les points.
La [recette](../../tests/regles/test_meva.py) vérifie ces deux issues,
les bornes de tirage, D05 et le rejeu.

Le dépassement par un seul joueur ou sans place suit D35
(section ci-dessous). Restent hors tranche les critères
d’admissibilité des ordres, le calcul du nombre de places,
l’application des effets à la croissance ou aux mines, le
compteur d’observations, le profil jouable et les rapports.

## D31 — Quota partagé avant les observations

`settle_meva_from_exploration_count` reçoit E au poids 12 et
déduit les places d’après [NBL-D31](../decisions/README.md). Les premières
observations antérieures prennent chacune une place, comme les
MEVA effectives antérieures. Aux cinq MEVA et deux observations
correspond E = 7. Deux Explorateurs sacrifiant chacun un VC
perdent leurs deux VC, marquent 10 points chacun et produisent
ensemble un seul effet. Le compteur au sortir du poids 12
vaut 8.

Ce compteur peut être fourni ensuite aux premières observations
de D30. Deux nouvelles observations marquent alors zéro point
chacune et portent E à 10. Au prochain poids 12, cela donne
zéro place, sans écraser le compteur brut. La
[recette](../../tests/regles/test_meva.py) exerce les deux calculs dans
cet ordre, sans les raccorder à la résolution officielle,
le dépassement sans place suivant D35.

## D35 — Dépassement seul ou sans place

[D35](../decisions/README.md) remplace le refus `sursouscription_meva_hors_perimetre`.
Au-delà des places, seul ou à plusieurs, tous les VC engagés sont
perdus et les points et effets sont limités aux places. À deux places,
un Explorateur seul engageant 3 VC CM marque 40 points et produit
2 effets CM. Sans place, les VC sont perdus sans point, effet ni
tirage. La [recette](../../tests/regles/test_meva.py) couvre ces cas et la
suite D31 où E dépasse 8.

## T09z-c — Raccord au tour

Le profil `explorateur-meva/1` appelle cette brique au poids 12 pour
chaque monde ayant des sacrifices admis. Voir
[le profil](explorateur-decouvertes.md#t09z-c--profil-explorateur-meva1--ordre-meva-et-effet-population).

## T09z-e — Effet capacité minière

Le profil `explorateur-meva-mines/1` applique aussi les effets CM
tirés par cette brique : trois tours d’avance par effet pour le
propriétaire du monde (D37), perdus sur un monde neutre (D41). Voir
[le profil](explorateur-decouvertes.md#t09z-e--effet-capacité-minière).
