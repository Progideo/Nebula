# D15 · Capture et neutralisation des enveloppes vides

Le profil optatif `capture-enveloppes/1` reprend
`marchand-transformation-vt/1`. Il ajoute uniquement l’arbitrage des
enveloppes vides approuvé par [D15](../decisions/README.md), lors de la capture
automatique après le poids 15 et avant les actions du poids 16.
Les autres profils, y compris le pilote v6, gardent leurs règles ; depuis
[NBL-D105](../decisions/captures.md#nbl-d105--règles-complètes-de-capture-là-où-la-base-refuse-acceptée-le-13-décembre-2026)
(lot P3 de la parité), ils appliquent D15 et les protections du neutre au seul
monde que leur base refusait, sans changer la projection des rencontres.

| Situation au moment de la capture | Résultat de l’enveloppe |
| --- | --- |
| Aucun camp en guerre | Neutre et en guerre. |
| Plusieurs camps en guerre | Neutre et en guerre, sans désigner un gagnant. Les VI/VP d’un monde possédé comptent pour son propriétaire et les VC/VT d’une flotte en guerre pour leur propriétaire. |
| Un seul camp joueur en guerre | Ce joueur capture l’enveloppe, même sur un monde sans habitants. Le monde inhabité reste neutre. |
| Le joueur attributaire possédait déjà l’enveloppe | Aucune transition de propriété ni de posture. |

Une capture ne crée ni flotte neuve, ni nouvel identifiant. Une enveloppe
prise par un autre joueur passe en guerre, que son ancien propriétaire
ait été un joueur ou le neutre. La phase utilise la situation réelle
après le déplacement et les pertes. Pour une traversée de trou noir avec
pertes totales, l’enveloppe est donc classée au monde de sortie, pas au
départ ni au trou noir.

Le classement du monde reste indépendant et inchangé. Les alliances et
les flottes neutres armées restent hors tranche. Dans ce profil,
la présence de VI/VP neutres auprès d’une enveloppe maintient le refus
existant de ce cas, même si le monde est inhabité. Les mêmes gardes
des mines, du blocus et des interactions précédentes restent en place.

Le gagnant voit l’enveloppe et sa posture dans ses propres flottes à la
publication. Les autres ne voient que les observations déjà autorisées.
L’ancienne flotte vide en orbite ne donne aucune rencontre nouvelle, dans
un sens comme dans l’autre. Le rapport de D14 sur la traversée reste réservé
à celui qui l’a effectuée. L’enveloppe seule n’accorde pas de renseignement
supplémentaire sur son point de sortie. La trace de capture reste interne
au moteur. Aucun nouvel ordre ni formulaire n’est ajouté.

Sources effectivement consultées : [R02, 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§§ VII.2, VII.4 et VIII.1, p. 41, 44 et 47,
et [FAQ R-L01 à R-L04](https://nebula.ludimail.net/FAQ.html).
La FAQ décrit notamment le besoin d’un camp unique et la neutralité d’un
monde sans habitants. Les résultats d’enveloppe au-delà des anciennes
gardes et la posture de l’acquisition relèvent ici de D15.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_empty_fleet_capture_turn.py -v
```

## Protections du neutre

Le profil optatif `enveloppes-protections-neutres/1` descend de
`neutralisation-mines/1` et lève uniquement le refus
`enveloppe_protection_neutre_hors_tranche`. À la capture ordinaire, les
VI/VP du neutre comptent comme un camp en guerre, même sans habitants.
Qu’ils soient seuls ou qu’une flotte armée d’un autre camp soit en
guerre, l’enveloppe devient ou reste neutre et en guerre. Une fois les
protections disparues, un camp joueur seul en guerre peut reprendre
l’enveloppe selon D15. Le classement du monde et ses protections ne sont
pas modifiés par ce traitement des enveloppes.

La [règle R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
§ VII.2, p. 41, traite le neutre comme un joueur et ses flottes comme
étant toujours en guerre. Le § VII.4, p. 44, compte les VI/VP parmi les
forces du monde et distingue sa capture de celle des flottes. La
[FAQ R-L01 et R-L04](https://nebula.ludimail.net/FAQ.html) confirme
l’exigence d’un camp unique et la survie des protections d’un monde
sans population. L’application aux enveloppes suit D15. Les tirs sur
VI/VP déjà neutres, les flottes neutres armées et les alliances restent
hors tranche.

Le [piratage D18](piratage-automatique.md) peut ensuite prendre une
enveloppe neutre si son propre seuil est atteint. La capture ordinaire
ne lui attribue pas l’enveloppe à l’avance et le piratage ne prend ni
le monde ni ses protections. La reprise et le rejeu vérifient que les
rapports publiés ne révèlent pas la transition privée de propriété
derrière l’observation autorisée d’une enveloppe neutre.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_neutral_protected_envelopes_turn.py -v
```
