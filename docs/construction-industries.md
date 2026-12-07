# M06a — Coûts des industries et des transformations de VI

Sources effectivement consultées. [Règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), §§ IV.5 p. 20–21 et VIII.1 p. 46, puis [phases approuvées](reference-jeu-2002.md#3-matrice-des-phases-et-des-ordres). Les industries se construisent sur le monde où elles sont installées, et chaque industrie se termine en un tour. Utiliser le tableau explicite par classe. La fourchette dans la légende de l'ordre ne remplace pas ce tableau.

| Forme attestée | Poids | Ressource consommée |
| --- | --- | --- |
| `M_m C x I` | 6 | 4 UP par industrie pour l'empereur, 5 UP pour les autres classes |
| `VI M_m C x I` | 7 | 4 VI par industrie pour l'empereur, 5 VI pour le missionnaire, 6 VI pour les autres classes |

Cette primitive calcule les deux coûts pour des quantités entières distinctes. Elle ne valide pas la possession, ne débite pas les stocks et ne détermine pas la main-d'œuvre. Le raccordement officiel devra utiliser les stocks à la phase correspondante et ne pas anticiper un apport de VI effectué aux transferts du poids 11. Tests de la table par classe et des entrées non entières dans [test_industry.py](../tests/test_industry.py).
