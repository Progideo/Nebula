# M15b · Transformer des VC en VT sur la même flotte

Le profil optatif `marchand-transformation-vt/1` reprend
`marchand-livraisons/1`. Il ouvre une seule forme de la transformation
attestée par [R02, 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VI.7.1, p. 35–36, et l’annexe p. 50. L’ordre `F_f T x VC VT` transforme
`x` VC en autant de VT qui restent sur la même flotte. L’ordre structuré
`CONVERT_VC_TO_VT` porte l’identifiant de la flotte et une quantité entière
positive. Il ne prend pas de cible. La flotte doit appartenir au marchand,
mais pas nécessairement le monde sur lequel elle est en orbite.
Cet ordre n’ajoute pas d’exclusivité et ne rapporte aucun point par lui-même.

| Point | Comportement vérifié |
| --- | --- |
| Poids 11 | R02 §§ V.4 et VIII.1, p. 25 et 46, et [H99, étape 11](https://nebula.ludimail.net/regles/eval.html). Les retraits sont évalués ensemble, sur le stock disponible à l’ouverture de ce poids. Les VT apparaissent ensuite avec les autres livraisons. Ni les VC reçus ni les VT produits ne peuvent alimenter un autre ordre du poids 11. |
| Pénurie | Une demande dépassant à elle seule le stock de VC reste sans effet, selon le traitement existant des transferts. Si plusieurs demandes possibles séparément dépassent ensemble le stock, la tranche refuse le lot sans partage ni priorité d’ordre de saisie. |
| Cargaison | Les MP restent sur la flotte. Pour une conversion sur place, la capacité retient les VT convertis et le CAR en vigueur sans compter d’éventuels apports externes. La garde de surcharge existante conserve son refus plutôt que de jeter des MP ou de supposer qu’une livraison les sauvera. Les transferts sans conversion gardent leur garde précédente. |
| Poids suivants | Le chargement au poids 13 utilise la nouvelle capacité. Le mouvement au poids 14 utilise les nouvelles coques et la cargaison mise à jour. |
| Visibilité | L’aperçu ne compte que les vaisseaux connus et les constructions/sacrifices propres déjà ordonnés. Il ne promet ni CAR ni place supplémentaires. Il requiert un rapport propre ayant établi la classe marchande, sans ajouter une condition de possession du monde à l’arbitrage. Si la capacité réelle reste nécessaire, il signale la vérification au poids 11. Le compte rendu n’expose pas la conversion ni la cargaison d’un autre joueur. |

Exemple avec 3 VC, 1 VT et 5 MP, CAR 2. Transformer deux VC donne 1 VC
et 3 VT aux mêmes identifiant et orbite. Le chargement maximal qui suit
embarque 2 MP de plus si le stock du monde possédé le permet. La flotte
se déplace ensuite avec 7 MP. Le contre-oracle montre qu’un VC reçu d’une
autre flotte n’est pas convertible avant le tour suivant.

Le profil ne couvre ni la conversion vers une autre flotte, ni VI→VT,
ni VP→VT, ni le sens inverse. Les formats de sauvegarde et les profils
antérieurs sont conservés.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_merchant_conversion_turn.py -v
```

## Saisie dans le brouillon

Dans un profil prenant en charge l’ordre, **Transformer des VC en VT**
apparaît pour les flottes propres lorsque la classe de marchand figure
déjà dans le rapport du joueur. Le formulaire demande une quantité,
sans flotte cible. Le brouillon reste groupé sous le monde d’orbite.
L’aperçu rappelle la phase 11 et ne modifie ni la flotte publiée ni le
reçu de dépôt. Après publication, la fiche latérale indique la nouvelle
composition selon les droits habituels du rapport.
