# M09a — Classement des captures ordinaires

La primitive `capture-ordinaire-r02/1` reçoit la situation privée d’un seul monde au moment de la capture. Le [règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § VIII.1 p. 47, place cette étape automatique après le poids 15 et la conversion, avant les actions du poids 16. Ce n’est pas un ordre de joueur. Les § VII.2 p. 41, VII.3.4 p. 43 et VII.4 p. 44 déterminent les forces en présence et les cas de capture.

| Situation au moment de la capture | Classement retenu |
| --- | --- |
| Aucun vaisseau en guerre. | Le propriétaire d’un monde peuplé ne change pas et les flottes sans VC ni VT deviennent neutres. Une flotte non vide en paix ne compte pas comme vaisseau en guerre. |
| Monde peuplé non protégé, un seul joueur possède des VC ou VT en guerre. | Le monde et les enveloppes vides reviennent à ce joueur. Si c’est déjà le propriétaire du monde, il reste propriétaire. Plusieurs flottes du même joueur ne créent pas plusieurs camps. |
| Monde peuplé non protégé, plusieurs joueurs ont des vaisseaux en guerre. | Dans le domaine sans alliance, le monde reste ou devient neutre. Aucun vainqueur n’est choisi d’après le nombre de flottes ou de vaisseaux. Le sort des enveloppes vides n’est pas déduit. |
| Monde peuplé protégé par au moins un VI ou VP. | Le propriétaire est conservé, y compris si le monde est neutre. Les protections comptent comme vaisseaux en guerre de leur camp. La FAQ R‑L01 confirme que le propriétaire dont les protections sont le seul camp en guerre peut prendre une enveloppe déjà neutre. |
| Aucune population ordinaire restante. | Le monde est neutre, même sous protection ou si un seul joueur a des vaisseaux en guerre. Les VI et VP ne sont ni retirés ni réattribués par la primitive. |

La [FAQ historique](https://nebula.ludimail.net/FAQ.html), R‑C01 et R‑L02, confirme que des camps en guerre concurrents neutralisent un monde sans protection. R‑L02 indique aussi que la direction d’une alliance peut changer le résultat. R‑L03 et R‑L04 corroborent la neutralité des mondes sans population, avec ou sans protection. La FAQ complète R02 sans introduire de nouvelle priorité entre des candidats.

La primitive refuse toute alliance pertinente et le cas d’une flotte neutre déjà armée. Elle refuse également le résultat complet si une enveloppe vide coexiste avec plusieurs camps en guerre, une protection neutre, un prétendant sur un monde sans population, ou appartient à un tiers sur un monde protégé. Les textes retenus ne fixent pas le sort de l’enveloppe dans toutes ces configurations. Par exemple, sur un monde de P doté d’un VI où A a un VT en guerre, le monde reste à P. Pour une enveloppe vide appartenant à D, les sources ne départagent pas maintien, neutralisation ou prise. Ce point devra être fixé avant un élargissement du domaine.

`classify_ordinary_capture` ne modifie rien. L’appelant doit fournir les forces réellement présentes après les autres phases, déclarer les alliances locales pertinentes et ne pas l’utiliser pour les mondes spéciaux ou les effets de classe. Le résultat ne décide ni l’attitude ultérieure d’une flotte ni les conséquences économiques de la capture. Mines et compteurs, rapports, pillages, cadeaux et rejeu d’un tour ne sont pas raccordés. Les [oracles unitaires](../../tests/test_ordinary_capture.py) vérifient les cas admis, les refus, l’absence de mutation et l’indépendance de l’ordre des flottes.

## M09b — Raccordement limité à la résolution

`capture-ordinaire/1` prolonge `combat-chaines/1`. Au poids 1, `mettre_flotte_en_paix` et `mettre_flotte_en_guerre` correspondent à `F_f P` et `F_f G` (R02 § VII.3.4 p. 43 et § VIII.1 p. 46). Ils ne demandent qu’une flotte possédée, sans cible ni quantité. Les deux postures différentes pour une même flotte font refuser le lot plutôt que trancher selon la saisie. La posture est applicable dès le poids 1 et ne remplace pas un ordre exclusif de déplacement ou de tir.

Le moteur applique M09a à l’orbite après le poids 14, à l’étape automatique « Capture » entre les poids 15 et 16 (R02 § VIII.1 p. 47). Il attribue les mondes ordinaires peuplés non miniers ou les neutralise dans les cas attestés. La croissance ne s’applique pas si le propriétaire change (R02 § III.1.5 p. 7, § VII.2 p. 41 et § VII.4 p. 44). Une flotte vide peut devenir neutre et en guerre d’après § VII.2/VII.4. Le raccordement refuse en revanche toute attribution d’une enveloppe à un autre joueur, car la posture obtenue n’est pas établie. La mise en paix explicitement prévue pour le cadeau n’est pas réutilisée.

Les interactions non calculées gardent des refus visibles au niveau moteur. Pour le blocage industriel de R02 § IV.7 p. 21–22, la présence de VC ennemis en guerre sur un monde industriel possédé est refusée après la déclaration, après l’émigration ou avant la mise au point. Les VT ennemis seuls, les flottes en paix et les mondes sans industrie n’activent pas cette garde. Un saut direct n’a pas de monde intermédiaire et son arrivée n’est pas une embuscade selon § VII.1.5 p. 40. Les traversées avec présence ou protection étrangère restent refusées par la garde existante, comme les cas de combat ou de fuite encore hors tranche. Les captures de mine, alliances, effets de classe, cadeaux et autres cas d’enveloppes non résolus ne sont pas étendus.

Les captures ordinaires paraissent uniquement dans la liste des mondes que le rapport autorise déjà à observer. Un ancien propriétaire sans observation actuelle garde son souvenir daté et n’obtient pas de détail nouveau. Les archives antérieures ne changent pas. L’aperçu valide la possession de la flotte d’après le rapport et présente la posture comme une intention sans promettre de capture, de renseignement ou de succès. Aucun formulaire nouveau, aucune publication de posture supplémentaire et aucun changement de format d’un ancien profil.

Les [tests M09b](../../tests/test_capture_turn.py) couvrent la capture après arrivée, la protection, la neutralité sans population, le blocage et ses gardes, la séparation des vues avant et après publication et le rejeu d’un dossier publié après réouverture SQLite.

## M09e — Posture propre dans la fiche et le brouillon

Les profils qui prennent en charge les déclarations au poids 1 proposent
« Mettre en paix » et « Mettre en guerre » sous le monde d’orbite dans le
[brouillon validé](maquettes-nebutil.md). La sélection est limitée aux
flottes propres du rapport courant. L’ordre ne reçoit ni cible ni quantité
et ne crée pas de dépôt. Deux postures opposées pour une même flotte
bloquent le brouillon et ne sont pas départagées par la saisie.

La fiche latérale affiche l’attitude de la flotte propre uniquement si
elle figure dans un rapport publié. La dernière posture ne change pas à
la saisie. Si le rapport ne porte pas cette information, l’écran ne la
déduit pas. Les flottes adverses, les anciens rapports et les profils sans
capture conservent leur projection précédente. Aucun renseignement
adverse n'est ajouté par ce lot.

La [recette WSGI/SQLite](../../tests/test_posture_forms_web.py) dépose une
déclaration et un saut depuis le brouillon, vérifie leur publication dans
la fiche, puis rouvre la base et dépose le passage en paix au tour suivant.
Elle vérifie également l’absence de reçu implicite, les paramètres rejetés
et le maintien de l’ancienne projection pour les profils précédents.
