# T05b · Échanges de vaisseaux au poids 11

Le profil `transferts-ordinaires/1` ajoute les conversions et les transferts entre monde et flotte au profil [logistique MP](logistique-mp.md). Les formes historiques attestées en R02 § V.4, p. 25 et en annexe, p. 50, sont des correspondances documentaires. L’entrée demeure un `Order` structuré à quantité entière strictement positive.

| Action ajoutée | Forme attestée | Destination |
| --- | --- | --- |
| `VI_TO_VP` | `M_m T x VI VP` | VP sur le même monde, cible implicite. |
| `TRANSFER_VI_TO_FLEET` | `M_m T x VI F_f` | VC sur la flotte co-orbitante indiquée. |
| `TRANSFER_VP_TO_FLEET` | `M_m T x VP F_f` | VC sur la flotte co-orbitante indiquée. |
| `TRANSFER_VC_TO_VI` | `F_f T x VC VI` | VI sur le monde d’orbite, cible implicite. |
| `TRANSFER_VC_TO_VP` | `F_f T x VC VP` | VP sur le monde d’orbite, cible implicite. |

L’auteur doit posséder les vaisseaux source. Il ne doit pas posséder la destination, qui peut être une flotte co-orbitante ou un monde ordinaire d’un autre joueur. On vérifie la possession au début du poids 11, après les constructions et l’éventuelle capture par émigration. On ne déplace pas le transfert au monde d’arrivée du déplacement prévu pour le poids 14. Donner des vaisseaux ne donne ni une flotte entière ni un monde.

Les cinq formes rejoignent `VP_TO_VI` et les transferts de VC/VT entre flottes dans une même phase. Tous les retraits sont évalués sur les stocks au début du poids 11, et toutes les livraisons sont appliquées ensuite. Un VC reçu peut aider la flotte à se déplacer au poids 14, mais il ne peut pas être transféré en VI/VP ou à une autre flotte au poids 11. Une demande dépassant à elle seule la quantité initiale échoue sans effet. Si des demandes admissibles prises isolément dépassent ensemble un même stock, le scénario demeure hors tranche et aucun partage n’est décidé par ordre de soumission. Les profils antérieurs gardent leur chemin de résolution et leur trace.

Une destination encore neutre est hors tranche, qu’il s’agisse d’équiper une flotte neutre ou d’ajouter une protection sur un monde neutre. Ces effets pourraient introduire des vaisseaux en guerre, des captures ou des interactions non modélisées. Le garde-fou existant refuse une enveloppe qui resterait vide sur un monde protégé. La cargaison reste sur la flotte source et doit tenir dans sa capacité minimale garantie après les retraits, avant toute livraison. Ainsi une cargaison ne peut pas être sauvée par un vaisseau entrant pendant la même phase. La FAQ F03 R-D01 cite la perte des MP lorsque tous les VC sont transférés. La tranche ne généralise pas ce cas à d’autres excès de cargaison.

L’aperçu consulte seulement les positions et détails publiés. Il groupe les demandes qui tirent sur le même stock connu. Une flotte étrangère non publiée ne peut pas être suggérée comme cible. Une conversion après une émigration, ou un mouvement dépendant de vaisseaux encore non reçus, reste conditionnel. Les rapports conservent les filtres existants, sans ordre ni cargaison d’autrui. Aucun écran n’est ajouté. Le gel et la reprise réutilisent les champs existants. Le format de checkpoint, les anciens lots et leurs empreintes restent inchangés.

Sources consultées : [R02, PDF du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), §§ V.4 p. 25, VII.4 p. 44 et VIII.1 p. 46, annexe p. 50, [déroulement historique H99](https://nebula.ludimail.net/regles/eval.html) et [FAQ F03 R-D01](https://nebula.ludimail.net/FAQ.html).

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_vessel_transfers.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```

## Formulaires dans le brouillon

Le profil du tour ne propose que les transferts qu’il prend en charge.
Une source de flotte doit vous appartenir. Une source au sol doit être
un monde vu au dernier rapport et possédé. Pour un envoi à une flotte,
le choix est limité aux flottes propres ou aux flottes d’un autre joueur
publiées dans l’orbite. Une flotte neutre ou située ailleurs ne figure pas
dans la liste.

Le brouillon groupe l’ordre sous le monde de départ. L’aperçu rappelle
que les retraits précèdent les apports. Il ne garantit pas que la situation
sera identique au poids 11. Le dépôt reste explicite. La composition des
flottes ne change dans les rapports qu’après publication. Le
[test WSGI/SQLite des transferts](../../tests/test_ordinary_transfers_web.py)
vérifie notamment l’envoi à une flotte d’un autre joueur sans publier
le détail des ordres de celui qui envoie.
