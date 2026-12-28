# T09d · Transport de matières premières

Le profil local `logistique-mp/1` ajoute deux ordres structurés. La flotte propre est le sujet. Il n’y a pas de monde cible saisi, car l’ordre porte sur l’orbite qu’occupe la flotte à la phase prévue. Une quantité positive peut être donnée. `None` représente l’absence de quantité. Cette tranche reprend les trajectoires ordinaires et les mines déjà prises en charge sans modifier les profils précédents.

| Poids | Ordre et effet | Vérification |
| --- | --- | --- |
| 8 | `UNLOAD_MP`, historiquement `F_f D (x) MP`. Les MP vont de la flotte au monde ordinaire courant, même s’il est neutre ou appartient à un autre joueur. Sans quantité, toute la cargaison de MP est déchargée. | Un déchargement de trois MP sur le monde de B augmente son stock avant le chargement. Les déchargements de flottes différentes s’additionnent sans dépendre de l’ordre de saisie. Ils ne financent pas la construction déjà traitée au poids 3. |
| 13 | `LOAD_MP`, historiquement `F_f C (x) MP`. La flotte charge sur un monde qui appartient à son joueur à cette phase. Sans quantité, le chargement est limité par le stock et la place réelle restante. Un VC porte une MP, un VT en porte `CAR`, et la cargaison existante occupe déjà des places. | Le test tient compte de l’émigration avec capture au poids 5, du déchargement au 8 et des vaisseaux obtenus au 11. L’extraction à la mise au point arrive trop tard pour charger ces MP. |
| 14 | Un chargement n’empêche pas le mouvement. Une flotte peut décharger et charger sur son orbite de départ, puis partir avec son stock. La destination du mouvement ne reçoit pas un déchargement du même tour. | Les instantanés 8, 13 et 14 et les événements internes sont vérifiés. Sans construction, extraction ou destruction, la somme stock au sol plus cargaison reste constante. |

Sources réellement consultées : [PDF R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § IV.3.5 p. 18, **§ V.3** p. 23–24 pour les cargaisons, § VII.3.2 p. 42 pour les déclarations de chargeur et § VIII.1 p. 46–47 pour l’ordre des phases, ainsi que l’exemple historique [Chargement–Déplacement](https://nebula.ludimail.net/regles/chagement-depl.htm). La référence locale [§§ 3 et 5](../regles/reference-jeu-2002.md) distingue ordre, résolution et projection.

Un chargement sur monde non possédé échoue sans rechercher ni déduire une déclaration de chargeur. Le simple fait de connaître un joueur ou d’être sur son monde n’en confère aucune. Le profil n’ajoute ni déclaration, ni cargo autre que les MP, ni calcul marchand. Les restrictions des tranches de combat, sondage et transfert de vaisseaux ne sont pas modifiées.

Les demandes sont évaluées sur le même état au début de la phase. Des demandes de plusieurs flottes tiennent si leur somme ne dépasse pas le stock. Si deux flottes demandent chacune deux MP d’un stock de trois, le profil refuse le scénario sans choisir qui reçoit la dernière. De même, une quantité explicite supérieure au stock ou à la place disponible ne devient pas un chargement partiel. Les ordres répétés d’une même flotte à la même phase sont hors tranche, pas automatiquement fusionnés. Un ordre automatique avec un maximum de zéro ne déplace rien. Aucun de ces garde-fous n’est présenté comme une règle historique de partage ou de troncature.

L’aperçu renvoie l’intention sous condition de stock, de capacité et de possession au moment applicable, sans connaître le CAR réel ni les cargaisons ou ordres d’autrui. Les rapports utilisent leurs projections existantes : le joueur voit ses propres cargaisons et résultats d’ordres, ainsi que le stock d’un monde normalement visible, mais pas la cargaison ni l’ordre de la flotte voisine. Aucun nouvel écran n’est ajouté. La reprise SQLite garde le même format de lot et de checkpoint, avec deux valeurs d’action supplémentaires uniquement pour ce profil.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_mp_logistics.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```
