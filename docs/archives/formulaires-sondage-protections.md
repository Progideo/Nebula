# Préparer un sondage ou un tir sur protections

Le [brouillon par monde déjà validé](maquettes-nebutil.md) propose des
actions de sondage et de tir selon le profil de partie. Il ne change ni
les règles ni le transport de dépôt.

- **Sonder un monde** sélectionne un voisin connu de l'orbite d'une
  flotte propre disposant d'un VC. Le formulaire ne reçoit pas de
  quantité. L'aperçu avertit que le VC sera consommé, que l'état du monde
  sera publié au seul auteur et qu'une partie de la cargaison pourrait
  dépasser la capacité restante. NBL-D10 fixe cette perte pour les
  profils compatibles. Aucun renseignement n'est créé par l'aperçu.
- **Sonder un monde avec un VI ou un VP** ajoute deux choix au même
  parcours dans le [profil de sondage planétaire](sondage-vi-vp.md).
  Le rapport courant doit confirmer que le monde de départ vous
  appartient et possède déjà le bon type de protection. Le formulaire
  ne demande que le voisin publié, sans quantité ni flotte. Construire
  un VI ou un VP dans le brouillon ne rend pas le sondage disponible.
  Le résultat reste propre à l’auteur et n’apparaît qu’à la publication.
- **Tirer sur les protections du monde** n'est proposé que lorsque le
  rapport courant publie un monde adverse ordinaire, non minier, protégé
  et en orbite d'une flotte propre non vide. Il ne reçoit ni quantité ni
  cible distincte. L'aperçu ne calcule aucune perte et ne confirme pas
  d'information sur la défense historique ou les ordres adverses.

Le [test WSGI/SQLite](../../tests/test_scout_protections_web.py) dépose
expressément un sondage avec perte du surplus puis, dans une autre
partie fictive, un tir réduisant la protection sans modifier les autres
données du monde. Les cibles et paramètres inattendus, l'ancien
renseignement et le profil hors périmètre sont refusés. Il n'y a ni
nouvelle route ni nouvelle partie réelle.

Le [parcours VI/VP](../../tests/test_protection_probes_web.py) vérifie aussi
la séparation entre l’aperçu, le dépôt explicite et la publication,
le cumul sur une protection unique et les refus par profil, rapport
périmé ou compte tiers.
