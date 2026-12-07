# Livraisons de MP du marchand

Le profil expérimental `marchand-livraisons/1` ouvre le barème industriel
des livraisons déjà pris en charge comme [primitive](scores-partages.md).
Il reprend la [traversée directe des trous noirs](traversee-trou-noir.md).
Ce profil admet le marchand aux côtés de l’empereur et de l’antiquaire,
sans modifier les autres profils. Il ne raccorde ni la transformation de
vaisseaux, ni les PC, ni les trésors, ni la finale complète du marchand.

R02 [version du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VI.7 p. 35 et § VIII.1 p. 47, crédite sept points par MP effectivement
déchargée sur un monde industriel qui n’appartient pas au marchand.
L’enveloppe totale est limitée à deux MP par industrie présente. Elle est
répartie entre les marchands au prorata, avec les [plus forts restes
D05](decisions.md) en cas de fractions. L’exemple de R02 donne 280 et
140 points pour 60/30 MP et 30 industries. Dix MP sur quatre industries
donnent 56 points. Un déchargement chez soi ne donne pas de points.

Le moteur établit ces faits à partir des transferts aboutis du poids 8.
Cette tranche se borne aux marchés dont le propriétaire existe et
ne change pas dans le tour. Un chargement abouti au même marché rend
l’attribution des MP reprises hors tranche. Le résultat est alors refusé
plutôt que de supposer quelle MP a été rechargée. Le stock se transfère
selon les règles ordinaires. Le score n’est pas prédit à la saisie et
seul le joueur reçoit son nouveau motif dans le rapport publié.

Les prix des technologies suivent le barème de classe de R02 § IV.3,
notamment 8 UP pour le DEP et 5 UP pour le CAR. L’aperçu n’utilise la
classe que si elle figure dans les renseignements propres déjà publiés.
Sans classe publiée, il ne promet pas la progression. Les profils
existants n’admettent pas le marchand et ne changent ni de score ni
de mode de rejeu.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_merchant_trade_turn.py -v
```

Les oracles du règlement, le prorata D05, les limites et la reprise
SQLite sont vérifiés dans un jeu fictif, avec rejeu une fois la base
supprimée. Aucune nouvelle interface, route ou autorisation de
publication n’est ajoutée.
