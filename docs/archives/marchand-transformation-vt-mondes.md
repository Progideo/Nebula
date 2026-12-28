# M15d · Transformer les VI ou VP d’un monde en VT

Le profil optatif `marchand-transformation-vt-mondes/1` reprend
`marchand-transformation-vt-flottes/1`. Il ouvre les deux formes
planétaires de [R02, 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VI.7.1 p. 35–36 et annexe p. 50.

| Ordre structuré | Correspondance historique | Résultat |
| --- | --- | --- |
| `CONVERT_VI_TO_VT_ON_FLEET` | `M_m T x VI VT F_f` | Retire `x` VI du monde et place `x` VT sur la flotte. |
| `CONVERT_VP_TO_VT_ON_FLEET` | `M_m T x VP VT F_f` | Retire `x` VP du monde et place `x` VT sur la flotte. |

La quantité est un entier positif. Le marchand doit posséder le monde
au poids 11 ainsi que la flotte destinataire, qui doit déjà être en
orbite. Une émigration au poids 5 peut lui donner le monde et ses
protections. Elle ne déplace pas la flotte destinataire. Les
destinations étrangères ou neutres restent hors tranche. Ces ordres
ne coûtent pas d’UP et n’ajoutent pas d’exclusivité.

R02 §§ V.4 et VIII.1, p. 25 et 46, et
[H99, étape 11](https://nebula.ludimail.net/regles/eval.html) placent
la transformation dans la même phase que les transferts, avec les
retraits avant les apports. Le stock disponible tient déjà compte des
sondages au poids 2, des constructions au poids 3 et des VI employés
aux industries au poids 7. Un VP reçu lors du poids 11 n'est pas
transformable à ce poids et un VT produit n'est pas retransférable
immédiatement. Les refus existants s’appliquent à la pénurie d’un ordre
et aux revendications concurrentes sur un même stock, sans priorité de
saisie.

Le monde source ne participe jamais au calcul de la cargaison d'une
flotte donneuse, même s’il a le même identifiant. Les MP restent sur
leur flotte. Les VT reçus ne sauvent pas une surcharge causée par un
autre retrait du poids 11, mais ils sont disponibles au poids 13 pour
le chargement, puis au poids 14 pour le déplacement.

L’aperçu s’appuie sur la classe et les flottes propres publiées, la
possession et les stocks connus. Une acquisition prévue au poids 5
est conditionnelle. Aucun état adverse ni résultat d’arbitrage n’est
lu pour établir l’aperçu. Le compte rendu privé ne donne ni ordre ni
cargaison d’autrui. Les [formulaires du brouillon par monde](formulaire-conversion-vt-mondes.md)
n’ouvrent pas ces deux actions dans les profils précédents.

Dans l’oracle avec CAR 2, le monde part de 3 VI et 2 VP et transforme
deux de chaque. Il lui reste 1 VI, aucun VP et le même stock de MP.
La flotte passe de 1 VC et 1 VT à 1 VC et 5 VT, peut charger 11 MP sur
le monde possédé au poids 13 puis partir au poids 14. Les tests couvrent
aussi la possession acquise par émigration, la collision d’identifiants,
les deux rapports privés et le rejeu sans SQLite.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_merchant_world_conversion_turn.py -v
```
