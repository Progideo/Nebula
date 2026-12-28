# T09s — Détection des trous noirs par l’Explorateur

Dans le [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ III.3 p. 9 et § VI.6.3 p. 35, l’Explorateur identifie un
trou noir parmi les voisins mentionnés dans son compte rendu
sans avoir à y passer. La même règle de projection s’applique
au tour zéro et dans les rapports suivants.

Le serveur part des mondes ordinaires dont le joueur peut
voir les liaisons du tour. Il indique la nature d’un trou noir
déjà mentionné comme voisin. Il ne suit aucune liaison du
trou noir, ne révèle aucune sortie, ne livre pas de détails sur
le trou noir et ne donne pas de coordonnées supplémentaires.
Le radar garde son propre périmètre. Un ancien rapport mémorisé
ne donne pas accès à une nouvelle observation et un trou noir
identifié n’est pas oublié.

La [recette](../../tests/regles/test_explorer_detection.py) sépare un
simple signalement, une nouvelle identification à partir d’un
monde vu et le rapport d’un autre joueur. Pour le rapport de
mise au point, elle teste une projection synthétique. Le moteur
refuse encore de résoudre une partie avec un Explorateur. Ce
lot n’accorde ni point, ni nouvel ordre, ni nouveau droit.
