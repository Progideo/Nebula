# M08a — Tirs simultanés en domaine convergent

Sources effectivement consultées. [Règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § VII.1.2 p. 37–38 pour le calcul par tir et le duel Miria–Gaskor, § VIII p. 45 et § VIII.1 p. 46–47 pour la simultanéité, les ordres exclusifs et les passes de résolution. La [FAQ historique R‑N06](https://nebula.ludimail.net/FAQ.html) donne une attribution pour des bombes sur un monde. Elle ne fournit pas de règle pour des tirs concentrés visant une même flotte et n’est pas transposée.

La primitive `tirs-directs-convergents/1` reçoit un instantané privé de forces et des tirs directs déjà admissibles. Le contrôle de position, les ordres exclusifs autres que les tirs reçus et la qualification des cibles appartiennent à un futur intégrateur. Ici, une flotte tire au plus une fois, l’entrée n’est jamais modifiée et chaque tir utilise les forces initiales. Un tireur dont les vaisseaux sont tous perdus au même poids inflige donc ses dégâts.

| Cas | Domaine et oracle |
| --- | --- |
| Un tireur par cible | Utiliser le calcul de duel existant. Un cycle de trois flottes est possible. Dans le test, C élimine A, mais le tir initial d’A détruit tout de même un VC de B. Le duel réglementaire reste à 11 VC d’un côté et 2 VT avec quatre unités de cargaison de l’autre. |
| Plusieurs tireurs sur une cible | N’accepter que la cible exclusivement composée de VC, sans cargaison et de défense 100, avec une puissance de tir entière avant arrondi pour chaque tireur. Arrondir chaque tir ou leur somme, avant ou après l’application de la défense, ne change alors rien. Les pertes totales sont plafonnées par le stock initial. Un tir de puissance 1 et un de puissance 3 y enlèvent quatre VC, si le stock le permet. |
| Cas discriminant non tranché | Deux tireurs n’ayant chacun qu’un VC à attaque 50 contre des VC à défense 100 donnent deux pertes si leur puissance est arrondie séparément, une si leurs puissances sont d’abord fusionnées. La primitive refuse le cas. Elle ne déduit ni crédit pour chaque tireur en cas de surnombre, ni ordre de retrait global pour une cargaison et des vaisseaux mixtes. |

Les [oracles](../tests/test_fleet_volley.py) vérifient la permutation des tirs, les pertes communes plafonnées, l’absence de mutation et les refus. Cette primitive n’est pas raccordée à l’arbitrage des tours, aux rapports ou au web. Riposte conditionnelle, embuscade, fuite, protections au sol, points, disparition d’enveloppes, captures et rapprochement de flottes restent inchangés.

## M08b — Chaînes et cycles dans la résolution

Le profil `combat-chaines/1` reprend la tranche d'observation et active au poids 14 les chaînes et cycles de tirs de flottes. Les profils précédents, y compris le pilote v2, conservent leur garde sur les duels isolés. Le règlement 2002, § VII.1.1–3 p. 36–39 et § VIII.1 p. 46–47, sépare le relevé des dégâts potentiels, le déclenchement conditionnel et l'application des pertes. Le raccord utilise le calcul réglementaire du duel, une fois par tir actif, toujours avec les effectifs et la cargaison de début de poids.

Au plus un tir peut atteindre une cible. Un conditionnel non déclenché ne compte pas parmi les tirs reçus. Les conditionnels activés ne propagent pas de nouveaux déclenchements et un ordre de tir reste exclusif avec les autres ordres de flotte concernés. Plusieurs tirs actifs sur la même cible refusent le lot, même lorsque le total est calculable isolément par M08a. L'attribution de dégâts, les arrondis de tirs concentrés et leur influence éventuelle sur les scores n'y sont pas intégrés.

Dans le cycle testé, A, B et C débutent avec respectivement 10, 12 et 14 VC. Les coefficients d'attaque sont 50, 55 et 61. La défense vaut 100 pour A et B et 90 pour C. Les tirs A→B, B→C et C→A font perdre 5, 7 et 9 VC. Il en reste ainsi 1, 7 et 7 après le poids 14, quel que soit l'ordre de soumission. Le tir de B est calculé avec ses 12 VC du début du poids, pas avec les 7 survivants.

Une cible qui se déplace, une flotte impliquée vide ou une flotte entièrement détruite restent hors tranche. La résolution ne décide donc ni du statut d'une enveloppe vidée ni d'une capture. Les protections planétaires, alliances et scores supplémentaires sont inchangés. Aucun ordre de tir nouveau n'est ouvert dans l'éditeur web. L'aperçu ne révèle ni pertes ni déclenchements, et le rapport publié garde la visibilité ALI et les comptes rendus propres de chaque joueur. Aucun format d'instantané ou de rapport n'est changé.

Les [oracles M08b](../tests/test_combat_chains_turn.py) couvrent les chaînes, les cycles, les conditionnels, les refus, la non-régression de l'ancien profil, les rapports séparés et le rejeu après disparition de la base SQLite.

## M08c — Préparer un tir dans le brouillon par monde

Ce lot transcrit les ordres R02 VII.1.1 et VII.1.3 dans le [formulaire par monde déjà validé](maquettes-nebutil.md). Il n'ouvre aucun écran ou mécanisme moteur supplémentaire. Lorsque le profil le permet, une flotte propre non vide du rapport courant peut recevoir un « Tir direct » ou un « Tir conditionnel ». Le sélecteur n'affiche que les flottes adverses déjà publiées dans la même orbite. Il ne se fonde ni sur la composition, ni sur la puissance, ni sur la cargaison. Aucun identifiant de cible inconnu ou neutre et aucun autre monde ne sont acceptés par le serveur. L'ordre reste sous son monde d'origine.

L'aperçu vérifie la disponibilité sur le seul rapport connu et signale les ordres exclusifs. Il ne prédit ni pertes ni riposte. Le service utilise le rapport exact du contexte de dépôt et revalide le dépôt explicite. Créer, modifier ou prévisualiser un ordre ne produit pas de reçu.

La [recette WSGI et SQLite](../tests/test_combat_forms_web.py) vérifie les cibles refusées, une modification et un aperçu périmé, la stabilité à composition adverse différente et l'absence de formulaire dans un profil sans combat. Elle teste aussi le cycle M08b depuis trois brouillons par monde, avec trois dépôts distincts. Les pertes sont publiées seulement après la résolution officielle. Il s'agit exclusivement de parties fictives.
