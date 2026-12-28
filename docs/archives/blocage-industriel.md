# M09c — Blocage industriel et défense en paix

La primitive `blocage-industriel-r02/2` calcule les industries empêchées de produire sur un monde possédé. Elle s'appuie sur le [règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § IV.7 p. 21–22 et § VII.3.1 et VII.3.4 p. 42–43. Elle ne dépense ni UP, ni populations, ni MP et ne consulte aucun ordre. Elle ne change pas les rapports ou le moteur de tour.

| Règle attestée | Oracle |
| --- | --- |
| Le dépassement des VC adverses sur la défense se retranche des UP disponibles sans blocage, soit le minimum entre industries, population et MP, sans tomber sous zéro. VI × 2 et VP × 1 entrent dans la défense. | R02 p. 22 : 30 industries, 100 habitants et 25 MP donnent 25 UP avant blocage. Les 10 VC adverses dépassent les 3 VI et le VP de 3 unités. Il reste 22 UP. |
| Seuls les VC adverses en guerre comptent dans le blocage. Le nombre de VT ne change rien. Un attaquant qui a déclaré le propriétaire allié ne bloque pas, même sans réciprocité. | Deux adversaires actifs s'additionnent. Mettre un attaquant en paix ou ajouter la déclaration dans son sens le retire du calcul. La déclaration inverse n'a pas cet effet. |
| Convention [NBL-D07](../decisions/combat.md#nbl-d07--défense-des-industries-par-les-vc-propres-en-paix-acceptée-le-7-décembre-2026). Les VC du propriétaire défendent même en paix. | Avec deux VC propres en paix dans l’exemple R02, il ne reste qu’une UP bloquée et 24 UP sont disponibles. |

Le paragraphe IV.7 parle du total des VC du propriétaire et § VII.3.4
retire aux flottes en paix le pouvoir de bloquer la production ennemie. La
version 1 de la primitive refusait les cas où le comptage des VC propres
en paix changeait le résultat. NBL-D07 tranche ce point pour le projet.
La posture des flottes n'est pas modifiée par ce calcul. Une flotte neutre
armée et un monde sans propriétaire restent hors tranche.

Les [tests](../../tests/regles/test_industry_blockade.py) vérifient les coefficients, l'orientation des alliances, les formules de plafond, l'invariance à l'ordre des flottes et l'absence de décision implicite. Le raccordement futur doit choisir explicitement l'état à utiliser dans chaque phase de production.

## M09d — Raccordement au tour sur une orbite stable

Le profil `blocage-industriel/1` prolonge `fuite-directe/1`. Le [R02 § VIII.1 p. 46](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) rend les déclarations immédiatement actives au poids 1. Dans cette tranche, le relevé des forces est pris après ces déclarations. Il n’est utilisé que si les forces restent stables. R02 § IV.7 p. 21–22 et NBL-D07 donnent la formule dans cet état, mais ne fixent pas une règle de recalcul pour toutes les situations où l’orbite, la défense ou la production changent en cours de tour.

- **Budget engagé.** Sur un monde industriel possédé, la pression des VC adverses en guerre est retranchée du minimum des industries, de la population et des MP disponibles, avec plancher zéro. Chaque UP engagée coûte toujours exactement une MP. Dans l’oracle NBL-D07, 24 UP sont acceptées et 25 refusées. Depuis [NBL-D160](../decisions/deroulement-du-tour.md#nbl-d160--lot-p7--budget-du-poids-1-insuffisant-ordres-exécutés-par-poids-puis-dans-lordre-de-saisie-acceptée-le-14-décembre-2026), c’est l’ordre qui est refusé (`budget_du_poids_1_insuffisant`), et non plus le tour, tant que les dépenses tiennent dans le budget publié. Si l’adversaire passe en paix au poids 1, 25 UP sont disponibles. La formule elle-même reste dans la primitive M09c.
- **Stabilité vérifiée aux phases suivantes.** Un nouveau blocus ou un changement de propriétaire, d’installation, de population, de plafond, de protection ou de force orbitale sort de la tranche. L’émigration à destination ou en provenance d’un site concerné est refusée même lorsque le bilan serait nul. Sondage consommant un VC, construction ou transformations modifiant les protections, tirs et mouvements qui changent l’orbite restent ainsi non qualifiés sur ces sites. Les alliances ne sont pas raccordées. Les mines le sont depuis NBL-D55 (voir plus bas). Les anciennes gardes M09b continuent de s’appliquer aux profils antérieurs.
- **Activité en mise au point.** Le calcul reprend la même pression orbitale et les stocks et populations utilisés à la mise au point par ce moteur non minier (R02 § VIII.1 p. 47). Ce nombre n’est pas le budget engagé au poids 1. Après avoir dépensé 24 des 25 MP de l’oracle, il reste une MP et aucune industrie active sous une unité de blocage. Un déchargement de trois MP au poids 8 ne peut pas financer cette recherche, mais donne trois industries actives en mise au point, quand il reste quatre MP.
- **Visibilité.** La trace exacte du blocage est interne. L’aperçu garde sa validation sur le budget maximal connu d’après le rapport et n’utilise ni posture ni défense non publiées. Un brouillon ou un dépôt recevable à ce contrôle ne promet donc pas que le budget officiel suffira. Aucun formulaire, rapport ou format de sauvegarde n’est ajouté.

Les [oracles M09d](../../tests/aides/situation_blocage_industriel.py) couvrent 22 et 24 UP, les changements de posture, les refus de stabilité, l’aperçu identique face à une posture cachée différente, l’empreinte d’un ancien gel M08d et le rejeu après suppression du point de reprise SQLite.

## Parité P1 — mines et reprise à la capture (NBL-D55)

[NBL-D55](../decisions/mondes.md#nbl-d55--blocage-dune-mine-et-relevé-repris-à-la-capture-dans-les-profils-ordinaires-acceptée-le-13-décembre-2026)
étend à tout profil où `blockade_supported` est vrai (`blocage-industriel/1`
et ses successeurs) deux règles du lot M3. Une mine industrielle assiégée est
relevée comme un monde ordinaire (NBL-D51), au lieu du refus
`blocage_industriel_minier_hors_tranche`. Aux étapes de capture et de
piratage automatique, un monde qui change de propriétaire ou d’orbite reprend
son relevé pour l’activité de la mise au point (NBL-D50), au lieu du refus
`blocage_industriel_variable_hors_tranche`. Le budget engagé au poids 1 et les
autres gardes de stabilité ne changent pas. Sur l’oracle R02 p. 22 posé sur une
mine de capacité 1, A dispose de 24 UP et compte 25 industries actives après
l’extraction d’une MP. Les tours déjà résolus restent identiques. Voir
[la parité dépôt-résolution](parite-depot-resolution.md).

## Parité P2 — relevé repris après chaque phase (NBL-D103)

[NBL-D103](../decisions/deroulement-du-tour.md#nbl-d103--relevé-du-blocage-repris-après-chaque-phase-budget-engagé-au-poids-1-acceptée-le-13-décembre-2026)
généralise la reprise de NBL-D50 à toute phase : dans les mêmes profils, le
budget reste celui du poids 1, et le relevé est repris, pour la seule activité de
la mise au point, chaque fois que l’orbite, le propriétaire, la défense ou la
population d’un monde change (arrivée, départ, tir, sondage, construction,
transfert, émigration). Les refus `blocage_industriel_variable_hors_tranche` et
`emigration_et_blocage_hors_tranche` disparaissent de ces profils. Sur l’oracle
R02 p. 22, si B part au poids 14, A ne dispose toujours que de 24 UP mais compte
25 industries actives ; si B arrive au poids 14, A dispose de 25 UP et en compte 24.
