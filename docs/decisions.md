# Décisions de projet

La [référence de jeu Nébula classique 2002](reference-jeu-2002.md), révision 1.0 acceptée le 6 décembre 2026, regroupe les sources, les matrices de règles, les interprétations et les premiers cas de recette.

## NBL-D01 — Référence de jeu (acceptée)

Retenir le [PDF des règles de S. Charlier](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) daté du 14 septembre 2002 et [annoncé par Ludimail le 16 septembre](https://nebula.ludimail.net/regles/).

Les pages HTML plus anciennes, la FAQ, les notes d'arbitrage et Nebutil sont complémentaires. Une divergence se documente avant d'être retenue et ne change pas la règle silencieusement. Le PDF n'est pas redistribué dans ce dépôt. Figer la version, la carte finale, les paramètres et les variantes à la création de chaque partie.

## NBL-D02 — Échanges après rencontre (acceptée)

Le serveur n'autorise les échanges privés et collectifs qu'entre joueurs qui se sont rencontrés dans la partie. La rencontre doit être officielle et publiée avant d'ouvrir la messagerie. L'identité réelle ne doit jamais être exposée aux autres joueurs. La [matrice de visibilité](reference-jeu-2002.md#5-visibilité-et-parcours-joueur) distingue contact, connaissance du nom et rencontre.

## NBL-D03 — La Chose est optionnelle (acceptée)

L'arbitre ou l'administrateur choisit à la création si la Chose participe. Désactivée, elle n'est pas placée et n'agit pas. Aucune source ne décrit précisément son comportement. De futurs effets pourront être proposés et éventuellement inspirés de témoignages, sans être présentés comme des règles historiques. Une partie qui l'active doit pointer vers un comportement défini et versionné. Cette décision ne valide aucun effet particulier.

## NBL-D04 — Modes de gestion et validation des tours (acceptée)

- **Automatisé.** Le système résout, publie et notifie sans intervention humaine. Une option permet de demander la validation d'un administrateur, avant la résolution, uniquement si au moins un joueur n'a pas rendu ses ordres (ONR).
- **Arbitré.** L'arbitre valide chaque tour avant la résolution, avec ou sans ONR.

Dans les deux modes, le lot d'ordres est gelé à la clôture. La validation ne le modifie pas. Résolution, publication et notification gardent des reprises distinctes. Le [tableau de gestion](reference-jeu-2002.md#6-gestion-des-parties-et-tours-onr) précise les six cas.

## NBL-D05 — Arrondi des scores partagés (acceptée le 7 décembre 2026)

Calculer les quotas exacts à partir des contributions, attribuer leurs parties
entières, puis distribuer les points restants aux plus grands restes. En cas
d'égalité au seuil d'attribution seulement, tirer au sort parmi les joueurs
concernés, sans remise, avec l'aléa journalisé du tour. Le total est conservé
et le résultat ne dépend pas de l'ordre de saisie. Ainsi 120 points pour des
contributions de 4 et 5 donnent 53 et 67.

Le PDF R02, § VI.6.2, p. 35, donne un exemple de prorata sans préciser
l'arrondi. Cette décision complète A8 en tant que convention de projet. Elle
ne modifie ni l'éligibilité aux points ni les plafonds propres à chaque règle.

## NBL-D06 — Tour final à la demi-unité (acceptée le 7 décembre 2026)

Calculer la moyenne des durées des choix retenus. Conserver l'entier le plus
proche, et prendre le supérieur si la moyenne est exactement entre deux
entiers. Une moyenne de 12,5 donne le tour 13. Le calcul exact n'est pas
communiqué aux joueurs avant la fin de partie.

R02, §§ II et VIII, p. 5–6 et 48, prescrit le tour final secret et la
moyenne arrondie mais ne fixe pas le départage à la demi-unité. Ce point
est une convention du projet.

## NBL-D07 — Défense des industries par les VC propres en paix (acceptée le 7 décembre 2026)

Les VC du propriétaire en orbite défendent ses industries, que leur flotte
soit en paix ou en guerre. Une flotte en paix ne bloque toujours pas la
production des autres joueurs. Cette convention concerne le calcul industriel
et ne rend pas une flotte en paix éligible à la capture ou à l’embuscade.

Dans le [cas R02 p. 22](blocage-industriel.md), les 10 VC ennemis dépassent
de trois la défense composée de 3 VI et 1 VP. Le monde dispose de 22 UP.
Deux VC propres en paix portent cette défense à neuf et le budget à 24 UP.
R02 § IV.7 indique le total des VC du propriétaire. R02 § VII.3.4 précise
l'effet offensif d'une mise en paix mais pas cet effet défensif. La décision
en fait une convention explicite du projet.

## Hors périmètre de la référence documentaire

Aucun code, aucun test exécutable, aucune ouverture de partie et aucun déploiement. La parité des formats historiques, les politiques d'archivage et les détails de comportement de la Chose restent hors de ce lot.
