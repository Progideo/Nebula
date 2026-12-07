# Préparer un sondage ou un tir sur protections

Le [brouillon par monde déjà validé](maquettes-nebutil.md) propose deux
actions lorsque le profil de partie les prend en charge. Il ne change ni
les règles ni le transport de dépôt.

- **Sonder un monde** sélectionne un voisin connu de l'orbite d'une
  flotte propre disposant d'un VC. Le formulaire ne reçoit pas de
  quantité. L'aperçu avertit que le VC sera consommé, que l'état du monde
  sera publié au seul auteur et qu'une partie de la cargaison pourrait
  dépasser la capacité restante. NBL-D10 fixe cette perte pour les
  profils compatibles. Aucun renseignement n'est créé par l'aperçu.
- **Tirer sur les protections du monde** n'est proposé que lorsque le
  rapport courant publie un monde adverse ordinaire, non minier, protégé
  et en orbite d'une flotte propre non vide. Il ne reçoit ni quantité ni
  cible distincte. L'aperçu ne calcule aucune perte et ne confirme pas
  d'information sur la défense historique ou les ordres adverses.

Le [test WSGI/SQLite](../tests/test_scout_protections_web.py) dépose
expressément un sondage avec perte du surplus puis, dans une autre
partie fictive, un tir réduisant la protection sans modifier les autres
données du monde. Les cibles et paramètres inattendus, l'ancien
renseignement et le profil hors périmètre sont refusés. Il n'y a ni
nouvelle route ni nouvelle partie réelle.
