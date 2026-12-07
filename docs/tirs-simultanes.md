# M08a — Tirs simultanés en domaine convergent

Sources effectivement consultées. [Règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § VII.1.2 p. 37–38 pour le calcul par tir et le duel Miria–Gaskor, § VIII p. 45 et § VIII.1 p. 46–47 pour la simultanéité, les ordres exclusifs et les passes de résolution. La [FAQ historique R‑N06](https://nebula.ludimail.net/FAQ.html) donne une attribution pour des bombes sur un monde. Elle ne fournit pas de règle pour des tirs concentrés visant une même flotte et n’est pas transposée.

La primitive `tirs-directs-convergents/1` reçoit un instantané privé de forces et des tirs directs déjà admissibles. Le contrôle de position, les ordres exclusifs autres que les tirs reçus et la qualification des cibles appartiennent à un futur intégrateur. Ici, une flotte tire au plus une fois, l’entrée n’est jamais modifiée et chaque tir utilise les forces initiales. Un tireur dont les vaisseaux sont tous perdus au même poids inflige donc ses dégâts.

| Cas | Domaine et oracle |
| --- | --- |
| Un tireur par cible | Utiliser le calcul de duel existant. Un cycle de trois flottes est possible. Dans le test, C élimine A, mais le tir initial d’A détruit tout de même un VC de B. Le duel réglementaire reste à 11 VC d’un côté et 2 VT avec quatre unités de cargaison de l’autre. |
| Plusieurs tireurs sur une cible | N’accepter que la cible exclusivement composée de VC, sans cargaison et de défense 100, avec une puissance de tir entière avant arrondi pour chaque tireur. Arrondir chaque tir ou leur somme, avant ou après l’application de la défense, ne change alors rien. Les pertes totales sont plafonnées par le stock initial. Un tir de puissance 1 et un de puissance 3 y enlèvent quatre VC, si le stock le permet. |
| Cas discriminant non tranché | Deux tireurs n’ayant chacun qu’un VC à attaque 50 contre des VC à défense 100 donnent deux pertes si leur puissance est arrondie séparément, une si leurs puissances sont d’abord fusionnées. La primitive refuse le cas. Elle ne déduit ni crédit pour chaque tireur en cas de surnombre, ni ordre de retrait global pour une cargaison et des vaisseaux mixtes. |

Les [oracles](../tests/test_fleet_volley.py) vérifient la permutation des tirs, les pertes communes plafonnées, l’absence de mutation et les refus. Cette primitive n’est pas raccordée à l’arbitrage des tours, aux rapports ou au web. Riposte conditionnelle, embuscade, fuite, protections au sol, points, disparition d’enveloppes, captures et rapprochement de flottes restent inchangés.
