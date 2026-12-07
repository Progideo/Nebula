# M15c · Transformer des VC en VT sur une autre flotte propre

Le profil optatif `marchand-transformation-vt-flottes/1` reprend
`sondage-protections/1`. Il ajoute la forme `F_f T x VC VT F_g` de
[R02, 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VI.7.1 p. 35–36 et annexe p. 50. Le marchand retire `x` VC de sa
flotte et place autant de VT sur l’autre flotte. L’ordre structuré
`CONVERT_VC_TO_VT_ON_FLEET` porte les deux identifiants et la quantité
entière positive. Il ne coûte pas d’UP et n’ajoute pas d’exclusivité.

Dans cette tranche, les deux flottes sont distinctes, détenues par le
même marchand et en orbite du même monde au poids 11. Le monde ne doit
pas nécessairement lui appartenir. La restriction aux deux flottes
propres borne la tranche, sans prétendre que la règle historique
interdit de donner les VT à un autre joueur. Les formes VI→VT, VP→VT,
la conversion inverse et les autres destinataires restent hors tranche.

| Point | Comportement vérifié |
| --- | --- |
| Poids 11 | R02 §§ V.4 et VIII.1, p. 25 et 46, et [H99, étape 11](https://nebula.ludimail.net/regles/eval.html). Les retraits sont communs à tous les transferts et transformations, avant la remise des VT à destination. Ni les VC entrants ni les VT produits ne sont utilisables une deuxième fois au poids 11. |
| Pénurie | Le refus d’une demande excédant à elle seule le stock et le refus du lot en cas de réservations admissibles individuellement mais excessives ensemble suivent M15b. Aucune priorité par ordre de saisie n’est ajoutée. |
| Cargaison | Aucun mouvement de MP avec les coques. Après retrait, les MP du donneur doivent tenir dans ses propres coques restantes avec le CAR en vigueur, sans compter une livraison externe qui arriverait à la même phase. Le garde-fou des autres transferts, notamment sur le destinataire s’il en exécute, n’est pas élargi. La tranche refuse toute surcharge sans compression, répartition ni perte silencieuse de MP. La [FAQ R-D01](https://nebula.ludimail.net/FAQ.html) décrit un cas de perte après transfert, mais ne fixe pas un traitement général de surcharge. |
| Poids suivants | La capacité des VT reçus est disponible au poids 13 pour les chargements. La flotte peut ensuite partir avec ces VT au poids 14. |
| Visibilité | L’aperçu utilise la classe du joueur si elle est établie par son rapport et les deux flottes propres publiées. Il n’utilise ni le CAR réel non publié, ni une flotte adverse, ni une arrivée externe pressentie. Le compte rendu confirme seulement les ordres propres et expose la composition d’autrui selon les droits habituels, sans cargaison ni ordre adverse. |

Oracle avec CAR 2. Une flotte disposant de 3 VC, 1 VT et 3 MP transforme
2 VC vers une autre flotte qui avait 1 VC, 1 VT et 0 MP. Au poids 11, la
première a 1 VC, 1 VT et 3 MP, et la seconde a 1 VC, 3 VT et 0 MP. Elle
peut charger 7 MP au poids 13 si le marchand possède le monde et si le
stock le permet, puis partir. Le contre-oracle garde les mêmes rapports mais fixe
CAR 1 dans l’état réel. Les MP ne tiennent plus sur la flotte source et
la résolution est refusée sans modifier l’aperçu.

Les profils antérieurs gardent leurs actions, gardes et checkpoints.
Ce lot ne modifie ni les écrans ni le brouillon Web.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_merchant_fleet_conversion_turn.py -v
```
