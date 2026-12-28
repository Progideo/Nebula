# T11 · Traversée directe d’un trou noir

Le profil optatif `traversee-trou-noir/1` reprend `emigration-trou-noir/1`.
Il ajoute seulement la traversée directe par un ordre de déplacement
existant `F_f MM n`. Un voisin simplement signalé ou déjà identifié comme
trou noir peut être la destination de cet ordre si la liaison est publiée.
Les itinéraires à plusieurs sauts par un trou noir et leur composeur
restent inchangés.

Le formulaire de saut direct signale le trou noir quand son type figure
déjà au rapport, avec un avertissement sur la sortie et les pertes. Un
voisin seulement signalé conserve son libellé, sans indice sur son type
réel. La sélection ne dépose pas d’ordre et ne tire aucune issue.

| Point | Source et comportement |
| --- | --- |
| Moment | [R02, 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), §§ III.3–4, V.5 et VIII.1, p. 9–10, 25–26 et 46–47. [Déroulement H99](https://nebula.ludimail.net/regles/eval.html), étape 14. Le mouvement reste exclusif. La flotte quitte son orbite après les tirs et doit avoir au moins une coque à cet instant. Une flotte déjà vidée à l’origine ne part pas et ne tire aucune sortie. |
| Sortie | R02 § III.3 et [FAQ R-H01/H02](https://nebula.ludimail.net/FAQ.html) confirment la téléportation aléatoire et l’absence de nouvelle liaison. H99 § III.3 précise que la sortie est un monde normal. [D14](../decisions/README.md) retient une sortie uniforme sur la liste complète des mondes ordinaires réels, départ compris. Ne jamais filtrer ni tirer à nouveau une sortie à cause d’une garde de blocage, de transit ou de capture. Une telle garde refuse le tour sans résultat partiel. |
| Coques et MP | R02 indique des pertes possibles de 0 à 100 %. D14 fixe la distribution entière uniforme de 0 à N, puis un choix uniforme de coques sans remise, indépendamment du type. La capacité finale suit R02 §§ III.5.1–2 et IV.3.5. La conservation de `min(cargaison, VC survivants + CAR × VT survivants)` est D14, par analogie avec D10 pour le seul surplus, pas une règle historique supplémentaire. Seule la cargaison en MP existe dans cette tranche. |
| Enveloppe | Même identifiant même sans coque, à la sortie tirée. La phase habituelle applique R02 § VII.4, avec ses gardes existantes sur la posture d’une enveloppe capturée et les conflits non couverts. Si aucune force en guerre ne la revendique, elle devient neutre. |
| Visibilité | Le joueur reçoit au rapport publié le trou noir identifié, l’identifiant de sa flotte, la sortie et ses pertes. La traversée ne publie pas d’arête. Un point de sortie est seulement signalé si aucune présence indépendante ou flotte survivante n’autorise son observation. Une enveloppe vide seule ne donne de droit de rencontre à personne. Un tiers voit seulement ce que son propre rapport autorise au point d’arrivée, pas la traversée ni les pertes de l’autre joueur. |

L’aperçu utilise uniquement la connaissance et ne prédit aucun tirage.
Deux états réels qui diffèrent sur un voisin seulement signalé ou sur le
contenu de l’univers non publié ont le même aperçu à rapport égal. Le
profil garde le traitement existant des tirs directs à l’origine, des
arrivées normales et de la capture. Un transit ordinaire qui croise une
sortie étrangère peut être refusé par la garde des trajets. Une arrivée
peut, par exemple, créer un blocus minier non pris en charge. Aucune de
ces gardes ne modifie le bassin de tirage. Cette tranche ne couvre ni
l’explorateur et ses scores, ni les cargaisons mixtes, ni la sortie suivie
d’autres sauts.

Les clefs de tirage incluent la partie, le tour, le poids 14, la flotte, le
type `*_trou_noir_d14` et un indice. L’ordre des mondes est celui de leurs
identifiants. Seuls les choix de coques pouvant changer la répartition
entre VC et VT appellent un tirage supplémentaire. Une perte de 0 ou de
toutes les coques s’applique donc sans tirage individuel.

Oracles exécutables. La flotte de 2 VC et 3 VT avec 6 MP et CAR 2 sort
avec 1 VC, 2 VT et 5 MP si elle perd une coque de chaque type. Pour deux
pertes, les probabilités de perdre deux VC, un de chaque, ou deux VT sont
respectivement 1/10, 6/10 et 3/10. Les tests vérifient aussi les sorties
occupées et hors du graphe connu, les pertes totales, le retour au départ,
les deux rapports SQLite et le rejeu sans base après publication.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_black_hole_traversal.py -v
```
