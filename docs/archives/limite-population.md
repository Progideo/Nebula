# M04a — Plafond de population et surpopulation

Sources effectivement consultées. [Règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § IV.6 p. 21 et chronologie VIII.1 p. 46, puis [référence classique § 3](../regles/reference-jeu-2002.md#3-matrice-des-phases-et-des-ordres).

L'ordre `M_m C x P` ouvre `x` places au poids 4 et coûte `x` unités de production sur ce monde. Au moins une industrie doit pouvoir produire. Les arrivées peuvent donner jusqu'à 10 habitants excédentaires. Il n'y a pas de mortalité **par surpopulation** au tour de leur arrivée. À l'ouverture suivante, pour une population réelle `p` supérieure au plafond `P`, le nombre de candidats est `p − P`. Le `P − p` de la dernière phrase du résumé IV.6 est une inversion de signe, contredite à la fois par la condition `p > P` et par la description de la population en trop.

Pour représenter la sélection proportionnelle à la composition du monde, la primitive choisit des individus sans remise parmi les non-convertis et convertis, puis applique une chance sur deux de décès à chaque candidat. Elle expose des clés séparées pour le choix et la survie, sans source d’aléa cachée. Toute population négative, tout tirage hors borne et les excédents hors de l'enveloppe ordinaire sont refusés.

Cet oracle n'ouvre aucune place ni ne retire d'individu au moteur actuel. Le raccordement devra appeler le calcul de pertes à l'ouverture d'un tour, jamais au poids de l'arrivée, et traiter les autres populations et la MEVA par leurs propres règles. Voir [test_population_limits.py](../../tests/regles/test_population_limits.py).

## M04b — Plafond et arrivées dans la résolution

Le profil cumulatif `plafond-population/1` active seulement la population ordinaire non convertie déjà représentée. Les profils précédents conservent leurs limites et leurs formats. Les protections, la flotte, la MEVA, les conversions religieuses et les robots ne sont pas modifiés.

| Règle | Contrat vérifié |
| --- | --- |
| R02 § IV p. 14, § IV.6 p. 21 et annexe p. 49. | L’action structurée `agrandir_limite_population` ouvre autant de places qu’elle consomme d’UP. Elle exige un monde possédé au moment de l’ordre, une quantité entière positive et aucune cible. Elle débite les MP au poids 4 avant l’émigration. Le budget commun inclut les autres productions et l’émigration. Une industrie doit pouvoir produire et chaque UP mobilise une population sans la consommer. |
| R02 § IV.2 p. 14, § IV.6 p. 21 et § VIII.1 p. 46. | Après tous les départs et l’application du plafond du poids 4, les arrivées au poids 5 peuvent porter la population jusqu’à ce plafond plus dix. Les nouveaux excédentaires ne subissent aucune mortalité par surpopulation pendant ce tour. La croissance existante ne fait pas de nouveau dépassement. |
| R02 § IV.6 p. 21, § VII.4 p. 44 et § VIII.1 p. 46. | À l’initialisation suivante, un tirage de borne deux par excédentaire précède le contrôle du budget. Les morts diminuent la population de fait et un monde sans population est neutre. Le calcul numérique du score utilise le nombre d’habitants survivants sans malus supplémentaire pour ces décès, conformément à la [FAQ historique R‑N04](https://nebula.ludimail.net/FAQ.html#N). |
| Aperçu et reprise. | Budget et capacité vérifiés avec le seul rapport publié et les ordres propres. Si les pertes possibles modifient les UP disponibles ou la place à l’arrivée, le diagnostic est conditionnel. Une destination inconnue, ancienne ou adverse n’est pas traitée comme un stock courant disponible. Aucun résultat, tirage ni déplacement adverse n’est prédit. Les clés d’aléa incluent le jeu, le tour, la phase `initialisation`, le motif `surpopulation`, le monde et l’index de l’excédentaire. |

Ce profil reste expérimental. Un dépassement de plus de dix à l’arrivée, une interaction entre surpopulation et mine, ou un budget officiel insuffisant après mortalité fait refuser le lot entier, sans ordre partiel ou nouveau tirage. Aucune procédure d’arbitrage de ces situations ni nouvelle action web n’est ajoutée ici. Les [tests de tour et de reprise SQLite](../../tests/regles/test_population_turn.py) vérifient les deux tours, les seuils, V07 et la rejouabilité. Les tests de compatibilité des profils précédents restent en place.
