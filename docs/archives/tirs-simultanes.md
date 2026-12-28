# M08a — Tirs simultanés en domaine convergent

Sources effectivement consultées. [Règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § VII.1.2 p. 37–38 pour le calcul par tir et le duel Miria–Gaskor, § VIII p. 45 et § VIII.1 p. 46–47 pour la simultanéité, les ordres exclusifs et les passes de résolution. La [FAQ historique R‑N06](https://nebula.ludimail.net/FAQ.html) donne une attribution pour des bombes sur un monde. Elle ne fournit pas de règle pour des tirs concentrés visant une même flotte et n’est pas transposée.

La primitive `tirs-directs-convergents/1` reçoit un instantané privé de forces et des tirs directs déjà admissibles. Le contrôle de position, les ordres exclusifs autres que les tirs reçus et la qualification des cibles appartiennent à un futur intégrateur. Ici, une flotte tire au plus une fois, l’entrée n’est jamais modifiée et chaque tir utilise les forces initiales. Un tireur dont les vaisseaux sont tous perdus au même poids inflige donc ses dégâts.

| Cas | Domaine et oracle |
| --- | --- |
| Un tireur par cible | Utiliser le calcul de duel existant. Un cycle de trois flottes est possible. Dans le test, C élimine A, mais le tir initial d’A détruit tout de même un VC de B. Le duel réglementaire reste à 11 VC d’un côté et 2 VT avec quatre unités de cargaison de l’autre. |
| Plusieurs tireurs sur une cible | N’accepter que la cible exclusivement composée de VC, sans cargaison et de défense 100, avec une puissance de tir entière avant arrondi pour chaque tireur. Arrondir chaque tir ou leur somme, avant ou après l’application de la défense, ne change alors rien. Les pertes totales sont plafonnées par le stock initial. Un tir de puissance 1 et un de puissance 3 y enlèvent quatre VC, si le stock le permet. |
| Cas discriminant non tranché | Deux tireurs n’ayant chacun qu’un VC à attaque 50 contre des VC à défense 100 donnent deux pertes si leur puissance est arrondie séparément, une si leurs puissances sont d’abord fusionnées. La primitive refuse le cas. Elle ne déduit ni crédit pour chaque tireur en cas de surnombre, ni ordre de retrait global pour une cargaison et des vaisseaux mixtes. |

Les [oracles](../../tests/test_fleet_volley.py) vérifient la permutation des tirs, les pertes communes plafonnées, l’absence de mutation et les refus. Cette primitive n’est pas raccordée à l’arbitrage des tours, aux rapports ou au web. Riposte conditionnelle, embuscade, fuite, protections au sol, points, disparition d’enveloppes, captures et rapprochement de flottes restent inchangés.

## M08b — Chaînes et cycles dans la résolution

Le profil `combat-chaines/1` reprend la tranche d'observation et active au poids 14 les chaînes et cycles de tirs de flottes. Les profils précédents, y compris le pilote v2, conservent leur garde sur les duels isolés. Le règlement 2002, § VII.1.1–3 p. 36–39 et § VIII.1 p. 46–47, sépare le relevé des dégâts potentiels, le déclenchement conditionnel et l'application des pertes. Le raccord utilise le calcul réglementaire du duel, une fois par tir actif, toujours avec les effectifs et la cargaison de début de poids.

Au plus un tir peut atteindre une cible. Un conditionnel non déclenché ne compte pas parmi les tirs reçus. Les conditionnels activés ne propagent pas de nouveaux déclenchements et un ordre de tir reste exclusif avec les autres ordres de flotte concernés. Plusieurs tirs actifs sur la même cible refusent le lot, même lorsque le total est calculable isolément par M08a. L'attribution de dégâts, les arrondis de tirs concentrés et leur influence éventuelle sur les scores n'y sont pas intégrés.

Dans le cycle testé, A, B et C débutent avec respectivement 10, 12 et 14 VC. Les coefficients d'attaque sont 50, 55 et 61. La défense vaut 100 pour A et B et 90 pour C. Les tirs A→B, B→C et C→A font perdre 5, 7 et 9 VC. Il en reste ainsi 1, 7 et 7 après le poids 14, quel que soit l'ordre de soumission. Le tir de B est calculé avec ses 12 VC du début du poids, pas avec les 7 survivants.

Une cible qui se déplace, une flotte impliquée vide ou une flotte entièrement détruite restent hors tranche. La résolution ne décide donc ni du statut d'une enveloppe vidée ni d'une capture. Les protections planétaires, alliances et scores supplémentaires sont inchangés. Aucun ordre de tir nouveau n'est ouvert dans l'éditeur web. L'aperçu ne révèle ni pertes ni déclenchements, et le rapport publié garde la visibilité ALI et les comptes rendus propres de chaque joueur. Aucun format d'instantané ou de rapport n'est changé.

Les [oracles M08b](../../tests/test_combat_chains_turn.py) couvrent les chaînes, les cycles, les conditionnels, les refus, la non-régression de l'ancien profil, les rapports séparés et le rejeu après disparition de la base SQLite.

## M08c — Préparer un tir dans le brouillon par monde

Ce lot transcrit les ordres R02 VII.1.1 et VII.1.3 dans le [formulaire par monde déjà validé](maquettes-nebutil.md). Il n'ouvre aucun écran ou mécanisme moteur supplémentaire. Lorsque le profil le permet, une flotte propre non vide du rapport courant peut recevoir un « Tir direct » ou un « Tir conditionnel ». Le sélecteur n'affiche que les flottes adverses déjà publiées dans la même orbite. Il ne se fonde ni sur la composition, ni sur la puissance, ni sur la cargaison. Aucun identifiant de cible inconnu ou neutre et aucun autre monde ne sont acceptés par le serveur. L'ordre reste sous son monde d'origine.

L'aperçu vérifie la disponibilité sur le seul rapport connu et signale les ordres exclusifs. Il ne prédit ni pertes ni riposte. Le service utilise le rapport exact du contexte de dépôt et revalide le dépôt explicite. Créer, modifier ou prévisualiser un ordre ne produit pas de reçu.

La [recette WSGI et SQLite](../../tests/test_combat_forms_web.py) vérifie les cibles refusées, une modification et un aperçu périmé, la stabilité à composition adverse différente et l'absence de formulaire dans un profil sans combat. Elle teste aussi le cycle M08b depuis trois brouillons par monde, avec trois dépôts distincts. Les pertes sont publiées seulement après la résolution officielle. Il s'agit exclusivement de parties fictives.

## M08d — Fuite lors d’un saut direct

Le profil `fuite-directe/1` prolonge `capture-ordinaire/1`. Il n’ajoute pas d’ordre. Un saut direct validé par les règles habituelles devient une fuite pour le tir reçu sur son monde d’origine. Le [R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § VII.1.6 p. 41, divise par deux le coefficient de défense **effectif** de la flotte touchée, cargaison comprise. L’arrondi des pertes intervient après cette division. Les forces de tir et les capacités de départ restent l’instantané commun du poids 14, conformément au § VIII.1 p. 47. Les VC sont détruits avant les VT, puis seule la cargaison qui ne tient plus dans la capacité restante est perdue (§ VII.1.2 p. 37–38).

Dans l’exemple Miria–Gaskor, les 18 VC de Miria touchent 13 fois. Le coefficient effectif de Gaskor passe de `917/850` à `917/1700`. Les pertes arrondies passent de 15 à 8 vaisseaux. Gaskor perd 4 VC et 4 VT, puis ses 9 VT restants quittent le monde d’origine avec leurs 12 MP. Il ne tire pas en même temps, le mouvement et le tir étant exclusifs.

| Limite de la tranche | Comportement |
| --- | --- |
| Combat isolé | La fuite touchée exige un seul tireur et aucun autre tir actif impliquant les deux mêmes flottes. Les autres combats du profil restent possibles s’ils sont indépendants. Les tirs concentrés restent refusés. |
| Déplacement | Seul le saut direct validé peut compter comme une fuite. Une cible qui emprunte un trajet multi-sauts est refusée, sans simuler d’embuscade. À l’arrivée, les gardes existantes de mouvement, production et capture s’appliquent, sans nouvelle modification de défense ni exception de capture. |
| Destruction totale | La tranche refuse le lot. Elle ne détermine ni le devenir de l’enveloppe interceptée ni le statut qui en résulterait. |
| Visibilité | Aucun changement de l’aperçu, des formulaires ou du format des rapports. Un mouvement adverse non publié n’est pas une information d’aperçu. Les archives et profils précédents ne changent pas. |

Les [oracles M08d](../../tests/test_flee_turn.py) comparent le duel d’origine, les coefficients exacts avant et après division, la capacité restante en cas de cargaison plus forte, les cas exclus et une capture déjà attestée à l’arrivée. Le dossier d’arbitrage se rejoue sans base SQLite après la publication.

## D11 — Concentrer les tirs visant une flotte

Dans le profil `tirs-concentres/1`, [NBL-D11](../decisions/README.md) regroupe les
tirs actifs par flotte cible. Le moteur additionne leurs puissances
exactes avant le premier arrondi du calcul R02. Il applique une seule
fois le coefficient effectif de défense, cargaison comprise, puis
répartit les pertes entre VC et VT selon le même ordre que le duel.
Deux tirs de puissance 0,5 sur des VC à défense 100 causent une perte
unique, pas deux. Les autres profils conservent leurs limites.

Les tirs se calculent sur les mêmes forces initiales au poids 14.
Un conditionnel non déclenché ne contribue pas à la somme et une
riposte déclenchée n'en provoque pas une autre. Le moteur journalise le
tir propre de chaque flotte, puis une perte commune par type sans
crédit individuel ni nouveau score.

L'aperçu ne calcule ni les pertes ni le nombre de tireurs. Le rapport
ne publie que les résultats d'ordres propres et les flottes déjà
autorisées. La concentration sur des protections terrestres, une cible
qui fuit sous plusieurs tirs et la destruction totale restent hors tranche.
Les [oracles D11](../../tests/test_concentrated_fire_turn.py) vérifient
le cas discriminant, la cargaison, les conditions, les refus et le rejeu
SQLite indépendant de la base.

## M10b — Flottes vidées par un tir

Le profil expérimental `flottes-videes/1` reprend `mines-conventions/1`.
Il n’ajoute pas d’ordre, de réglage de partie, de donnée de rapport ni de
format de point de reprise. Les profils précédents, dont `pilote-ordinaire/4`,
gardent leur refus de ce cas. Le profil expérimental n’est pas activé dans
les pilotes existants.

| Cas | Résultat et référence |
| --- | --- |
| Tir au poids 14 | Les vaisseaux sont détruits jusqu’au dernier et toute la cargaison homogène de MP est perdue puisque la capacité devient nulle. Aucun surplus n’est déposé sur le monde. L’identifiant de la flotte demeure en orbite. Si elle avait un tir actif, celui-ci lit quand même l’instantané de début de poids. R02 §§ III.4, VII.1.2 et VIII.1, p. 9, 37–38 et 47. |
| Fuite sous un tir isolé | La destruction est calculée avec la défense de fuite habituelle. Sans aucun VC ni VT, le saut ne se fait pas et l’enveloppe reste au monde d’origine. Le moteur garde le résultat d’ordre « flotte vide » et n’enregistre ni saut ni visite d’arrivée. R02 § VII.1.6 p. 41 et § VIII.1 p. 47. |
| Après le poids 15 | À la capture, sur un monde sans aucun vaisseau en guerre, l’enveloppe vide devient neutre. Les VI et VP comptent comme vaisseaux en guerre. Si le propriétaire était déjà le seul camp qualifié, il garde la flotte vide. Les cas antérieurement refusés par la classification et la garde de posture restent refusés en bloc. R02 §§ VII.3.4, VII.4 et VIII.1, p. 43–44 et 47. |
| Tir concentré sur une cible immobile | NBL-D11 donne un calcul commun des pertes. Au dernier vaisseau, la même règle s’applique à l’enveloppe. Les pertes ne sont toujours pas attribuées à un tireur. La fuite concentrée et les autres fuites hors duel isolé restent exclues. |

L’oracle prend 18 VC attaquants à 67, face à 1 VC et 1 VT défendeurs
transportant 3 MP sur une capacité de 3. Les 13 touches suffisent à perdre
les deux vaisseaux, même avec le CDef de fuite de 0,85. La flotte vidée est
encore présente au poids 14 avec 0 MP, puis devient neutre lorsqu’aucun
vaisseau en guerre ne reste. Un second exemple fait perdre simultanément
leur seul VC à chacune des deux flottes. Le tir conditionnel du défenseur
reste appliqué puisqu’il était actif avant les pertes. Aucun tirage n’est
ajouté et aucun point n’est attribué pour ces destructions.

La suite n’introduit aucune posture pour une enveloppe fraîchement prise à
un tiers. Par exemple, avec un survivant en guerre contre un monde peuplé
non protégé, la règle générale de capture indique le nouveau propriétaire
mais le comportement de l’enveloppe nouvellement possédée demeure hors
tranche. Le cas d’une enveloppe sur un monde sans population avec un camp
armé reste également refusé. Les gardes héritées sur les flottes déjà
vides avant le tir, les groupes non admis, les changements de blocage et
les conditions minières restent inchangées.

Sources consultées. [Règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
via l’[index Ludimail](https://nebula.ludimail.net/regles/).
La [FAQ historique R-L01](https://nebula.ludimail.net/FAQ.html) confirme une
capture d’enveloppe déjà neutre et n’est pas extrapolée à sa posture après
une prise à un tiers. Le rapport joueur reste limité aux renseignements
et ordres propres déjà prévus. Avant publication la base officielle ne
livre aucun détail de résolution. La recette vérifie aussi le maintien de
l’enveloppe au tour suivant et le rejeu du dossier hors de SQLite.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_fleet_destruction_turn.py -v
```
