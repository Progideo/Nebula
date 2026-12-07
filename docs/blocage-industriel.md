# M09c — Blocage industriel en domaine convergent

La primitive `blocage-industriel-r02/1` calcule les industries empêchées de produire sur un monde possédé. Elle s'appuie sur le [règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § IV.7 p. 21–22 et § VII.3.1 et VII.3.4 p. 42–43. Elle ne dépense ni UP, ni populations, ni MP et ne consulte aucun ordre. Elle ne change pas les rapports ou le moteur de tour.

| Règle attestée | Oracle |
| --- | --- |
| Le dépassement des VC adverses sur la défense se retranche des UP disponibles sans blocage, soit le minimum entre industries, population et MP, sans tomber sous zéro. VI × 2 et VP × 1 entrent dans la défense. | R02 p. 22 : 30 industries, 100 habitants et 25 MP donnent 25 UP avant blocage. Les 10 VC adverses dépassent les 3 VI et le VP de 3 unités. Il reste 22 UP. |
| Seuls les VC adverses en guerre comptent dans le blocage. Le nombre de VT ne change rien. Un attaquant qui a déclaré le propriétaire allié ne bloque pas, même sans réciprocité. | Deux adversaires actifs s'additionnent. Mettre un attaquant en paix ou ajouter la déclaration dans son sens le retire du calcul. La déclaration inverse n'a pas cet effet. |
| Cas sans effet de la défense en paix. | Huit VC adverses contre trois VC propres en paix bloquent exactement quatre industries sur un site qui n'en a que quatre, quelle que soit la lecture défensive. |

Le paragraphe IV.7 parle du total des VC du propriétaire, mais § VII.3.4 ne tranche explicitement que la contribution **offensive** des VC en paix. En reprenant l'exemple p. 22, ajouter deux VC propres en paix donnerait 24 UP s'ils comptent et 22 sinon. La primitive refuse ce cas. Elle ne refuse pas les cas où le plafonnement donne le même résultat dans les deux lectures. Les flottes neutres déjà armées et les mondes sans propriétaire restent également hors tranche.

Les [tests](../tests/test_industry_blockade.py) vérifient les coefficients, l'orientation des alliances, les formules de plafond, l'invariance à l'ordre des flottes et l'absence de décision implicite. Le raccordement futur doit choisir explicitement l'état à utiliser dans chaque phase de production.
