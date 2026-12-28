# D19 · Cargaison lors d’un changement de propriétaire

Le profil optatif `cargaison-changement-proprietaire/1` prolonge
`declarations-pilleurs/1`. Il applique [D19](../decisions/captures.md#nbl-d19--excédent-de-cargaison-lors-dun-changement-de-propriétaire-acceptée-le-7-décembre-2026)
pour les cadeaux et le piratage de flottes. La capacité vient du
[PDF R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ IV.3.5, p. 18 et § V.3, p. 23. Le changement de propriétaire
est attesté par § VI.2.2, p. 28 et § VII.3.6, p. 44. Ces passages
ne déterminent pas le sort du surplus. D19 est une décision de la
refonte, pas un fonctionnement historique établi.

| Transfert réussi | Phase et posture | Calcul partagé |
| --- | --- | --- |
| Piratage | Après le poids 16. La flotte est en guerre chez le Pirate. | Chaque VC peut contenir 1 MP. Chaque VT peut contenir autant de MP que le CAR du nouveau propriétaire. La flotte garde le minimum entre son stock et cette capacité. Le reste est perdu immédiatement. |
| Cadeau | Poids 17, après le piratage. La flotte est en paix chez le destinataire. | Même calcul. La perte ne crée ni déchargement ni stock sur le monde. |

Un VT chargé à 2 MP avec CAR 2 qui passe à un joueur de CAR 1 garde
1 MP. À égalité ou en dessous de la capacité, il garde l’intégralité.
Un ordre qui échoue ne réduit pas la cargaison. Si le donneur a déjà
perdu sa flotte pendant le piratage, son cadeau échoue au poids 17
sans perte supplémentaire. Le compte rendu du propriétaire courant
montre la cargaison finale comme d’habitude. L’événement chiffré
est interne à l’arbitrage et au rejeu, sans élargir les rapports
ou la visibilité des autres joueurs. Aucun aléa ni format tiers
n’est ajouté.

Les profils précédents conservent leur refus du dépassement. Ce lot
ne change aucune autre condition de cadeau ou de piratage, ni les
interactions entre Pirates ou les déclarations du poids 1.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_ownership_cargo_turn.py -v
```
