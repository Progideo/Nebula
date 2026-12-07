# M09c — Blocage industriel et défense en paix

La primitive `blocage-industriel-r02/2` calcule les industries empêchées de produire sur un monde possédé. Elle s'appuie sur le [règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § IV.7 p. 21–22 et § VII.3.1 et VII.3.4 p. 42–43. Elle ne dépense ni UP, ni populations, ni MP et ne consulte aucun ordre. Elle ne change pas les rapports ou le moteur de tour.

| Règle attestée | Oracle |
| --- | --- |
| Le dépassement des VC adverses sur la défense se retranche des UP disponibles sans blocage, soit le minimum entre industries, population et MP, sans tomber sous zéro. VI × 2 et VP × 1 entrent dans la défense. | R02 p. 22 : 30 industries, 100 habitants et 25 MP donnent 25 UP avant blocage. Les 10 VC adverses dépassent les 3 VI et le VP de 3 unités. Il reste 22 UP. |
| Seuls les VC adverses en guerre comptent dans le blocage. Le nombre de VT ne change rien. Un attaquant qui a déclaré le propriétaire allié ne bloque pas, même sans réciprocité. | Deux adversaires actifs s'additionnent. Mettre un attaquant en paix ou ajouter la déclaration dans son sens le retire du calcul. La déclaration inverse n'a pas cet effet. |
| Convention [NBL-D07](decisions.md#nbl-d07--défense-des-industries-par-les-vc-propres-en-paix-acceptée-le-7-décembre-2026). Les VC du propriétaire défendent même en paix. | Avec deux VC propres en paix dans l’exemple R02, il ne reste qu’une UP bloquée et 24 UP sont disponibles. |

Le paragraphe IV.7 parle du total des VC du propriétaire et § VII.3.4
retire aux flottes en paix le pouvoir de bloquer la production ennemie. La
version 1 de la primitive refusait les cas où le comptage des VC propres
en paix changeait le résultat. NBL-D07 tranche ce point pour le projet.
La posture des flottes n'est pas modifiée par ce calcul. Une flotte neutre
armée et un monde sans propriétaire restent hors tranche.

Les [tests](../tests/test_industry_blockade.py) vérifient les coefficients, l'orientation des alliances, les formules de plafond, l'invariance à l'ordre des flottes et l'absence de décision implicite. Le raccordement futur doit choisir explicitement l'état à utiliser dans chaque phase de production.
