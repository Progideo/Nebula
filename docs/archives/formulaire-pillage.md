# Préparer un pillage et relire son résultat

Sur le [profil `pillage-ordinaire/1`](phases-du-monde.md#pillage-ordinaire-raccordé-au-poids-16), le brouillon par monde propose
**Piller le monde**, sans quantité ni cible supplémentaire. Le formulaire
ne garantit ni la possession au poids 16, ni le résultat. Un monde dont
le dernier rapport confirme qu’il n’aura pas récupéré bloque le dépôt.
Le brouillon et l’aperçu ne modifient pas le rapport et ne créent pas de reçu.

Le [profil `pillage-du-pirate/1`](phases-du-monde.md#pillage-du-pirate-sur-un-monde-possédé)
réutilise le même formulaire. L'aide distingue le barème du Pirate et
le coût des autres classes, sans calculer le prochain score. Le Pirate
peut déposer l'ordre dans ce profil. Le profil précédent
`piratage-automatique/1` refuse toujours son dépôt et ne crée pas de reçu.

La fiche latérale affiche le nombre de pillages et le délai à la date
d’observation, uniquement lorsque la projection les contient. Le score
de pillage reste celui de son seul auteur. Une observation ancienne ne
se rafraîchit pas automatiquement. Aucun nouvel écran ou droit d’accès
n’est créé.

Sur une mine bloquée, la fiche affiche la capacité acquise et signale
séparément l’arrêt de l’extraction. La capacité peut augmenter au palier
habituel sans rétablir l’extraction ni les points de capacité de l’Empereur.
Après récupération, la fiche affiche la capacité disponible et le rapport
de l’Empereur rétablit son crédit de capacité.

La [recette WSGI sur SQLite](../../tests/test_world_plunder_web.py) vérifie
le refus d’un monde hors rapport, le refus dans un ancien profil, le
dépôt explicite et la publication, ainsi que la récupération au tour suivant.
