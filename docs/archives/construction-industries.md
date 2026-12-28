# M06a — Coûts des industries et des transformations de VI

Sources effectivement consultées. [Règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), §§ IV.5 p. 20–21 et VIII.1 p. 46, puis [phases approuvées](../regles/reference-jeu-2002.md#3-matrice-des-phases-et-des-ordres). Les industries se construisent sur le monde où elles sont installées, et chaque industrie se termine en un tour. Utiliser le tableau explicite par classe. La fourchette dans la légende de l'ordre ne remplace pas ce tableau.

| Forme attestée | Poids | Ressource consommée |
| --- | --- | --- |
| `M_m C x I` | 6 | 4 UP par industrie pour l'empereur, 5 UP pour les autres classes |
| `VI M_m C x I` | 7 | 4 VI par industrie pour l'empereur, 5 VI pour le missionnaire, 6 VI pour les autres classes |

Cette primitive calcule les deux coûts pour des quantités entières distinctes. Elle ne valide pas la possession, ne débite pas les stocks et ne détermine pas la main-d'œuvre. Le raccordement officiel devra utiliser les stocks à la phase correspondante et ne pas anticiper un apport de VI effectué aux transferts du poids 11. Tests de la table par classe et des entrées non entières dans [test_industry.py](../../tests/regles/test_industry.py).

## M06b — Industries ordinaires dans la résolution

`industries-ordinaires/1` prolonge le profil de recherche DEP/CAR. Les deux ordres structurés désignent un monde possédé dès le départ, sans cible supplémentaire, et un nombre entier strictement positif d’industries. Seules les classes déjà admises sont activées ici. La construction à partir de robots, les nouveaux formulaires et les situations de changement intermédiaire de propriétaire restent hors tranche.

| Étape | Comportement et vérification |
| --- | --- |
| Poids 6, R02 § IV p. 14, § IV.5 p. 20–21 et § VIII.1 p. 46. | `construire_industrie` débite 4 MP/UP par industrie pour l’empereur, 5 pour l’antiquaire. Le budget de départ est le même que pour vaisseaux, recherche et émigration. Les industries ajoutées ne génèrent aucune UP anticipée, et le déchargement du poids 8 n’est pas une source de financement. |
| Poids 7, R02 § IV.5 p. 20–21 et § VIII.1 p. 46. | `convertir_vi_en_industrie` débite 4 VI par industrie pour l’empereur, 6 pour l’antiquaire, sans débiter d’UP supplémentaires. Les VI produits au poids 3 sont disponibles, ceux reçus au poids 11 ne le sont pas encore. Les conversions et les transferts ne peuvent pas réclamer le même stock. |
| Mise au point, R02 § III.1.6 p. 8 et § VI.1 p. 27. | Les UP du poids 6 occupent autant de populations pour le calcul de l’extraction, sans les consommer. Le poids 7 suit le coût en VI seul spécifié dans le tableau, sans inventer un coût de main-d’œuvre supplémentaire. Les gardes minières existantes continuent de refuser les interactions hors tranche. Les industries ajoutées rejoignent le décompte existant. |
| Aperçu et publication. | Lire les détails courants du joueur seulement. La projection de ce profil y ajoute sa propre classe, jamais la classe adverse même si le monde adverse est observé. Si la classe manque, notamment au tour zéro, l’aperçu ne promet pas de coût, rejette ce qui excède même le coût minimal et laisse le reste conditionnel. Si les détails publiés donnent la classe, le coût exact est calculé et affichable à partir de l’intention. Les erreurs officielles de budget ou de VI refusent le lot entier dans cette tranche. |

Le gel conserve les ordres structurés et les nouveaux détails sont admis par la reprise SQLite. Les anciens profils n’obtiennent ni ces ordres, ni ces phases, ni ces détails. Les [oracles d’intégration](../../tests/regles/test_industry_turn.py) vérifient les différences entre l’empereur et l’antiquaire, l’indépendance de la saisie, le décompte des stocks, V07 et la reprise. La [recette radar](../../tests/regles/test_radar_projection.py) vérifie toujours l’empreinte d’un ancien checkpoint à l’octet près.
