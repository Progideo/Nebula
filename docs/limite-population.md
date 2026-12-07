# M04a — Plafond de population et surpopulation

Sources effectivement consultées. [Règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § IV.6 p. 21 et chronologie VIII.1 p. 46, puis [référence classique § 3](reference-jeu-2002.md#3-matrice-des-phases-et-des-ordres).

L'ordre `M_m C x P` ouvre `x` places au poids 4 et coûte `x` unités de production sur ce monde. Au moins une industrie doit pouvoir produire. Les arrivées peuvent donner jusqu'à 10 habitants excédentaires. Il n'y a pas de mortalité **par surpopulation** au tour de leur arrivée. À l'ouverture suivante, pour une population réelle `p` supérieure au plafond `P`, le nombre de candidats est `p − P`. Le `P − p` de la dernière phrase du résumé IV.6 est une inversion de signe, contredite à la fois par la condition `p > P` et par la description de la population en trop.

Pour représenter la sélection proportionnelle à la composition du monde, la primitive choisit des individus sans remise parmi les non-convertis et convertis, puis applique une chance sur deux de décès à chaque candidat. Elle expose des clés séparées pour le choix et la survie, sans source d’aléa cachée. Toute population négative, tout tirage hors borne et les excédents hors de l'enveloppe ordinaire sont refusés.

Cet oracle n'ouvre aucune place ni ne retire d'individu au moteur actuel. Le raccordement devra appeler le calcul de pertes à l'ouverture d'un tour, jamais au poids de l'arrivée, et traiter les autres populations et la MEVA par leurs propres règles. Voir [test_population_limits.py](../tests/test_population_limits.py).
