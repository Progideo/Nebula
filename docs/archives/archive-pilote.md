# Lot 14c — Dernier tour et archive privée du pilote

Les [maquettes approuvées](maquettes-preparation-archives.md), le [scénario pilote](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal), [R02 §§ II et VIII](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) et [NBL-D06](../decisions/README.md) distinguent le tour final secret, la résolution privée et la publication. Le rapport final publié reste lisible comme les anciens rapports propres. Aucun ordre ne peut être déposé après la fin.

Le profil réservé à la recette `fin-pilote-sans-tresors/1` reprend les trajectoires ordinaires et peut résoudre son dernier tour si aucune mécanique supplémentaire n'est présente. Il utilise les seuls scores du moteur pris en charge. Les bonus de trésors, le profil classique complet et les effets de La Chose ne sont pas mis en service par ce lot. Après publication finale, chaque joueur voit la place correspondant au nombre de scores strictement supérieurs plus un. Les égalités restent des ex æquo sans ordre secondaire.

Le profil de démonstration `pilote-ordinaire/2` permet aussi de terminer une partie. Il reprend les opérations prises en charge dans `recherche-dep-car/1`, dont la logistique, les échanges de vaisseaux et RAD 0–3. Les gardes de ce profil restent actives. La recette supplémentaire publie un dernier tour avec acquisition de DEP et CAR, chargement et trajet puis rouvre l’archive. Il ne s’agit pas d’une extension des bonus, classes ou conditions d’exploitation.

`/archive` est en lecture seule, désactivé par défaut. Il ne reçoit que le pseudonyme et le résultat propres au compte authentifié, ainsi que la liste des numéros de rapports déjà publiés. Aucun choix de compte dans l'URL, aucun classement des autres joueurs, aucune identité de compte ni aucun export d'arbitrage. Le résultat final n'est utilisable ni pendant le gel ni après une résolution privée non publiée. Après publication, les rapports masquent la navigation de saisie, les ouvertures futures sont refusées et la diplomatie est fermée, aucune archive des conversations n'étant fournie. Aucune notification n'est envoyée.

La recette emploie trois comptes fictifs et un dernier tour rapproché. Elle vérifie les anciens profils, les rapports distincts des joueurs, le résultat ex æquo, l'absence de duplication, la réouverture SQLite avant et après publication et les chemins HTTP directs. Voir [test_final_archive.py](../../tests/test_final_archive.py).

## Pilote terminal avec trésors prépositionnés

Le profil fictif [`tresors-statiques/2`](scores-tresors.md#t09c5--musées-et-bonus-au-dernier-tour-du-pilote-statique)
ajoute au score officiel les musées et les primes finales de musées, de
tomes et de collections. Leur détail agrégé reste dans le rapport propre
publié. L'archive utilise le même calcul de place et n'ouvre aucune vue
sur les objets ou les scores adverses. Une panne avant l'écriture de la
publication ne rend aucun résultat visible. La reprise réutilise le
résultat privé déjà enregistré et ne permet pas un tour supplémentaire.

Le profil [`tresors-statiques/3`](scores-tresors.md#t09c6--familles-sur-un-monde-et-palier-d25)
ajoute les familles au même classement. Le rapport personnel distingue
les points de famille du tour et le bonus du dernier tour. L'archive
conserve la même visibilité et ne détaille pas la composition des familles.
