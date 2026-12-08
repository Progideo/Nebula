# T09t — Garder la mémoire des découvertes de l’Explorateur

Le [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VI.6 pp. 32–33, distingue la première localisation d’un monde
sur le compte rendu et la première observation en présence de
vaisseaux. Le moteur de calcul garde ces deux historiques
séparément. Une entrée mémorisée ne rapporte pas une seconde
fois si elle disparaît du rapport puis réapparaît.

Le calcul reçoit les mondes dont la mention est déjà autorisée
dans le rapport du joueur. Il ne crée aucune nouvelle vue.
Une première localisation vaut 20 points. Pour l’observation,
il faut au bilan final au moins un VC ou VT du joueur, ou un
VI ou VP sur un monde qu’il possède. Une flotte vide, un simple
passage, un sondage seul et un trou noir ne sont pas des
présences recevables.

Le barème individuel est 40 moins 10 par unité déjà comptée.
La [note publique des règles de septembre 1999](https://nebula.ludimail.net/regles/new_regles.html)
précise le plancher de zéro et explique que le compteur intègre
les premières observations gratuites et les mises en valeur.
La [recette](../tests/test_exploration_discovery.py) fixe le
barème, les distinctions de présence, les répétitions et les
faits nécessaires au calcul.

Cette brique ne publie aucun score et n’admet pas la classe
dans une partie jouable. La sélection des mentions qui ouvrent
des points, l’amorce du tour zéro, l’évolution du compteur, les
cas simultanés, le potentiel des mondes de départ et la MEVA
restent distincts du calcul individuel.
