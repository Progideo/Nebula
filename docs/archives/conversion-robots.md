# T07 — Arrondi de conversion et conflits de forces

Primitives de calcul isolées, non raccordées au moteur de tour. Elles
ne modifient pas les anciens profils, ne calculent pas seules
l'éligibilité des unités et ne capturent aucun monde.

[PDF R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VI.4.2 p. 30–31 et § VI.5.1 p. 31–32 effectivement consultés.
[Interprétations A3/A4 et oracle T07](../regles/reference-jeu-2002.md#7-écarts-et-décisions-dinterprétation).
Il faut distinguer le duel de robots attesté et le conflit multilatéral,
dont le traitement est un choix du projet.

- Conversion. Un quart d'unité par contributeur admissible. Tirage
  contrôlé en cas de fraction seulement. Quinze contributeurs donnent
  3 ou 4, avec trois chances sur quatre pour 4.
- Foi. Poids exact de R02, gain certain pour un poids d'au moins 100 %.
  Sinon élimination des poids négatifs et renormalisation des positifs
  selon A3. Pour 12/10/2, poids normalisés 4/7, 3/7, 0. Le nombre final
  de convertis du gagnant est plafonné à la population présente. Les
  clés et décisions de tirage sont restituées pour rejeu.
- Robots. Le chef en tête doit garder plus de robots que la somme des
  forces adverses. Duel 60/40, 20 survivent. À 60/40/30 ou à égalité en
  tête, aucun survivant attribué. Le résultat ne déclenche pas lui-même
  le remplacement de populations ni la capture.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_conversion.py -v
```

Les garde-fous de composition des populations, le Jihad, le calcul des
unités admissibles en jeu, la conversion et la capture dans l'ordre des
phases, la déconversion et le score restent à raccorder.

Le lot M3 raccorde la conversion et le conflit de Foi au moteur de tour dans
le profil [`missionnaire-conversion/1`](missionnaire.md#m3--profil-missionnaire-conversion1).

Le conflit de robots reste une primitive : le [plan du Robotron](robotron.md#lots)
le raccorde avec l’attaque de robots (lot R5). Le lot R1 admet déjà la classe
dans le profil [`robotron-destructions/1`](robotron.md#r1--profil-robotron-destructions1),
sans robots.
