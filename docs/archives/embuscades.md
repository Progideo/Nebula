# M10c — Embuscade d’une flotte en orbite

Le profil `embuscade-orbite/1` ajoute une embuscade automatique dans les
itinéraires à plusieurs sauts. Il reprend le [règlement du 14 septembre
2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § VII.1.5
p. 39–40 pour la traversée et le tir gratuit et § VIII.1 p. 47 pour sa
place dans le déplacement, après les tirs et avant la capture.

- Une flotte d’un autre joueur, encore en orbite, en guerre, et sans
  ordre exclusif, peut tirer automatiquement sur la flotte en transit.
  Les mondes de départ et d’arrivée ne sont pas traversés. Une flotte en
  paix ou sous ordre de tir conditionnel, même non déclenché, ne tire pas.
- Le calcul double le coefficient d’attaque avant l’arrondi, VT compris.
  La cible utilise sa défense effective avec cargaison, sans malus de
  fuite à cette étape. La flotte survivante poursuit son itinéraire.
  Les pertes et les étapes sont tracées dans le résultat interne.
- Cette tranche accepte un seul tir d’embuscade par itinéraire. Elle ne
  calcule pas les batteries au sol, les embuscades multiples, le
  croisement de flottes étrangères en mouvement ni le cas où la cible
  perd tous ses vaisseaux. Si un adversaire peut tirer lors d'une
  revisite du monde de départ ou d'arrivée, le trajet reste hors tranche
  pour ne pas décider comment définir les extrémités d'un cycle.
  Aucune alliance ni action d’annulation
  d’embuscade n’est ajoutée. Le profil reprend le traitement déjà
  attesté des [flottes vidées par un tir](tirs-simultanes.md), mais ne
  l'étend pas aux flottes vidées par une embuscade. Les profils
  antérieurs gardent leurs refus.

Dans [les oracles](../../tests/regles/test_ambush_turn.py), 3 VC à attaque 50 et un
VT à attaque 30 doublent une puissance de 1,8. Les 4 touches après
arrondi causent 8 pertes à la flotte de 12 VC dont la cargaison vaut
10 MP. Il reste 4 VC et 4 MP à l’arrivée. Un saut direct au même monde
ne déclenche rien. Le test de reprise rejoue l’itinéraire et ses pertes
sans sa base de partie. Les rapports n’acquièrent ni accès aux ordres
adverses ni nouveau détail de trace ou droit de rencontre. Aucun
formulaire ou lancement de partie n’est ajouté.

## M10d — Annuler l’embuscade sur un monde

Le profil expérimental `annulation-embuscade/1` reprend `embuscade-orbite/1`
et ajoute l’ordre structuré `SUPPRESS_AMBUSH`, dont le sujet est un **monde**
et non une flotte. Le PDF imprime `Z m` et distingue la variante globale
`Z`, non raccordée. C’est une déclaration immédiatement active au poids 1,
valable uniquement pour ce tour, et non un ordre exclusif. Un tir direct
ou conditionnel reste possible selon ses propres règles. Voir R02
§ VII.1.5 p. 39–40, § VII.3.5 p. 43, § VIII et VIII.1 p. 45–47, et
annexe p. 49. [PDF du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
via l’[index Ludimail](https://nebula.ludimail.net/regles/).

Au poids 1, le déclarant doit posséder le monde ordinaire ciblé. Quand une
flotte le traverse au poids 14, la tranche vérifie que le propriétaire n’a
pas changé et qu’aucune force d’un tiers ne peut y faire une embuscade. Dans
ce cas, le règlement indique que les VC, VT, VI et VP du lieu laissent
passer. La tranche peut donc supprimer le tir automatique des protections
VI et VP du propriétaire sans calculer une embuscade au sol. Les unités
restent présentes, leur posture ne change pas et les règles de tir direct,
de blocus et de capture ne sont pas modifiées. Les gardes sur les croisements
de déplacements distincts restent en vigueur.

R02 ne dit pas expressément si un propriétaire peut contraindre un
stationnaire tiers ni si le propriétaire d’une flotte peut employer `Z m`
sur un monde étranger. La tranche ne tranche pas ces deux cas. Par exemple,
si B déclare `Z N` sur son monde N où une flotte armée et éligible d’un autre
joueur stationne au moment d’un passage, il faudrait décider si seule la
flotte B ou aussi la flotte tierce cesse ses embuscades. Le moteur refuse
cette interaction sans publier de résultat partiel. Les déclarations sur
les mondes étrangers ou neutres, le `Z` global et les alliances restent
hors tranche.

Les tests confrontent le même passage sous une embuscade de 8 VC et après
la déclaration, sans aucune perte. Ils vérifient aussi le passage en
présence de VI/VP propres, l’expiration au tour suivant, le tir direct
inchangé, les refus, et le rejeu du dossier officiel après réouverture puis
suppression de SQLite. L’aperçu vérifie seulement la possession publiée et
ne donne aucun ordre adverse ni droit de rencontre. Les rapports et les
anciens profils conservent leur format. Aucun formulaire n’est ajouté.

*Lot Q, bloc F (Q40, NBL-D262)* : le brouillon web propose désormais
« Annuler l’embuscade sur le monde » sur son propre monde vu au tour, dans
tout profil qui raccorde `Z m` ; la saisie passe par le même
`knowledge.validate` qu’au dépôt.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_ambush_suppression_turn.py -v
```
