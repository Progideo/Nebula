# T08 · Piller, nommer et régler le tour d’un cadeau

Cette tranche fournit des primitives de résolution officielles. Elle n’ajoute pas d’ordres jouables. Les profils courants n’ont ni historique du pillage, ni déclarations PI/NPI, ni nom de monde, ni capture d’un monde déjà possédé, ni cadeau. Aucun profil, checkpoint, rapport ou aperçu n’est modifié.

La référence est le [PDF R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), avec les décisions A5–A6 et l’oracle T08 de la [référence du jeu](reference-jeu-2002.md).

| Moment | Règle retenue | Source et vérification |
| --- | --- | --- |
| Poids 16, après capture | Le propriétaire à cette phase peut piller (`M_m P`). Un pirate qui a perdu le monde le peut aussi s’il le possédait à l’ouverture et si le propriétaire courant l’a déclaré pilleur. La déclaration va du propriétaire au pirate (`PI : j`) et sa révocation (`NPI : j`) retire ce droit. Une déclaration par un tiers, une déclaration inverse ou une autorisation au profit d’un joueur qui ne possédait pas le monde à l’ouverture ne suffit pas. | R02 § V.2, p. 23, § VI.2.1, p. 27–28 et § VIII.1, p. 47, décision A6. `PlunderAndNamingTests` couvre ces cas et un monde désormais neutre. |
| Poids 16, nommage | Seul le propriétaire courant peut donner un nom (`M_m = "Nom"`), même si le pirate évincé peut encore piller. On ne lit pas la propriété résultant d’un cadeau, qui intervient au poids 17. | R02 § III.1.1, p. 6 et § VIII.1, p. 47, décision A6. L’oracle T08 distingue P, qui a perdu le monde, et M, qui vient de le prendre. |
| Mise au point, cadeau | Une population ordinaire non pillée croît normalement dans la limite du plafond. Le tour où le monde est donné (`M_m C : j`), il n’extrait pas de MP. La règle spécifique du cadeau prime sur le passage général qui l’excepte. La capture bloque croissance et extraction. | R02 § III.1.5–6, p. 7–8, § VII.3.6–VII.4, p. 44 et § VIII.1, p. 47, décision A5. L’oracle T08 vérifie qu’un cadeau passe de 7 à 8 populations avec le tirage favorable et n’extrait rien malgré des mines disponibles. |
| Mise au point, pillage | Le pillage réussi interrompt la croissance ce tour-là, pas les suivants. Il bloque les mines le tour du pillage et les trois suivants. Au dernier rapport, `Pi=…/1` signifie que le monde récupère au tour en cours. Il peut alors être repillé. Sinon l’extraction reprend, sauf autre motif d’interdiction. | R02 § V.2, p. 23, § VI.2.1, p. 27–28 et annexe A, p. 52. Les tests rejouent la suite `4, 3, 2, 1` des compteurs d’ouverture après un pillage. |

`WorldAtWeight16` reçoit les deux propriétaires et les déclarations effectives sous forme de paires `(déclarant, pilleur)`, après application des déclarations et révocations. Le délai de récupération provient de l’état officiel à l’ouverture, celui dont le rapport précédent a été tiré. Zéro représente l’absence de délai, pas le nombre de pillages passés.

`settle_ordinary_world` reçoit la population après les autres effets et les faits déjà établis du tour. Le tirage injecté n’est utilisé que pour un arrondi de croissance ayant un effet possible. Le calcul normal d’extraction est fourni par l’appelant, avec la capacité minière et la main-d’œuvre disponible. Quand l’extraction est bloquée, ce calcul n’est pas appelé. Si capture et cadeau sont tous deux présents dans les faits fournis, le cadeau ne rétablit pas une croissance bloquée par la capture.

Ces primitives ne changent pas le propriétaire ou le nom. Elles ne résolvent pas les déclarations concurrentes, les conditions de capture et de cadeau, la neutralisation, la perte de population, le score du pillage, le renouvellement du compteur, les populations spécialisées ou l’extraction elle-même. En particulier, si le propriétaire courant et le pirate évincé autorisé donnent chacun un ordre de pillage sur le même monde, les deux passent le contrôle individuel. Cela ne décide ni d’un ordre de priorité ni d’un double pillage. Ce cas est à établir avant raccordement des ordres au moteur.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_world_phase.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```
