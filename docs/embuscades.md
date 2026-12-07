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

Dans [les oracles](../tests/test_ambush_turn.py), 3 VC à attaque 50 et un
VT à attaque 30 doublent une puissance de 1,8. Les 4 touches après
arrondi causent 8 pertes à la flotte de 12 VC dont la cargaison vaut
10 MP. Il reste 4 VC et 4 MP à l’arrivée. Un saut direct au même monde
ne déclenche rien. Le test de reprise rejoue l’itinéraire et ses pertes
sans sa base de partie. Les rapports n’acquièrent ni accès aux ordres
adverses ni nouveau détail de trace ou droit de rencontre. Aucun
formulaire ou lancement de partie n’est ajouté.
