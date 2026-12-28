# M10a — Tirs directs sur les protections

Le profil `tirs-protections/1` prolonge `blocage-industriel/1`. L’action exclusive `tir_protections` correspond à `F_f * M` du [règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § VII.1.1 p. 36. Elle désigne la flotte possédée et utilise son monde d’orbite, sans cible supplémentaire ni quantité. Elle ne vise jamais les populations ou les industries. Cette tranche ne retient que les mondes ordinaires non miniers effectivement possédés par un autre joueur. Elle ne suppose aucun coefficient de défense pour le neutre.

| Calcul et phase | Oracle |
| --- | --- |
| Les VI et VP relèvent du même type que les VC selon R02 § III.5.1 p. 10. Appliquer les deux arrondis et le CDef du propriétaire selon § IV.3.3 p. 16–17 et § VII.1.2 p. 36–38, sans cargaison de cible. | D’après ces tables, 26 VC à ATT 1 touchent 13 fois. Ils retirent 13 des 16 VI à DEF 1 ou 12 à DEF 2. Un lot homogène de 16 VP donne le même oracle. Les pertes sont bornées par le stock de protection et ne se reportent jamais sur le monde. |
| Les protections sont traitées avant les autres dégâts, puis viennent les déplacements et la capture. R02 § VIII.1 p. 47 et [FAQ historique R‑J03](https://nebula.ludimail.net/FAQ.html). | Les protections construites au poids 3 font partie de l’instantané utilisé au poids 14. Un tir peut épuiser les protections avant l’arrivée directe d’une autre flotte. La capture reste une phase distincte et conserve ses propres gardes. |
| Un tir direct peut déclencher une riposte conditionnelle existante. Les tirs de la phase restent calculés sur l’instantané antérieur aux pertes. R02 § VII.1.3 p. 38–39 et § VIII.1 p. 47. | Une riposte détruit quatre des 26 VC du tireur, sans réduire rétroactivement ses 13 pertes infligées aux protections. Il n’y a ni tir automatique des protections ni cascade de ripostes. Un tir légal en paix ne transforme pas la posture du tireur. |

La répartition d’une perte partielle sur une défense mixte reste hors du profil `tirs-protections/1`. Si toute la défense tombe, les deux types sont détruits. Par exemple, le décor de R‑J03 comporte 2 VI, 2 VP et un tir de 8 VC. À ATT 1 et DEF 1, les quatre protections sont détruites sans avoir à trancher de priorité. Il s’agit d’une déduction du barème, non d’un résultat chiffré publié dans la FAQ.

Le serveur n’autorise la préparation que sur les protections figurant dans le renseignement courant de la flotte. Si le rapport montre un mélange, l’aperçu signale simplement la limite de la tranche. Il ne révèle ni CDef, ni perte probable, ni succès. Un tir concentré, une traversée multi-sauts d’un monde visé, une protection absente au poids 14 ou un état hors tranche refuse le lot concerné. Les règles existantes du blocus, de la fuite, de la capture et de la publication continuent de s’appliquer.

Les [oracles M10a](../../tests/test_protection_fire_turn.py) couvrent les deux protections, les refus et la simultanéité, l’invariance de l’aperçu face à une défense cachée, les rapports avant et après publication et le dossier de rejeu après réouverture SQLite. Aucun nouveau formulaire, aucun nouveau barème de score et aucun changement de format des anciens profils.

## M11 · Défense mixte avec pertes partielles

Le profil `tirs-protections-mixtes/1` applique
[NBL-D12](../decisions/combat.md#nbl-d12--pertes-partielles-vi-et-vp-acceptée-le-7-décembre-2026)
au tir direct sur les protections d’un monde ordinaire admissible. R02
§ VII.1.1–2, p. 36–38, calcule toujours le total. La [FAQ R-J04](https://nebula.ludimail.net/FAQ.html)
décrit un retrait du type le plus nombreux, sans documenter le sens de l’égalité.
Le départage de Nebula retire un VP à égalité. À 5 VI, 2 VP et 4 pertes,
l’ordre des pertes est VI, VI, VI, VP. Il reste 2 VI et 1 VP, sans
tirage ni report de dégâts sur des populations ou des industries.

Seul l'avertissement obsolète de destruction totale disparaît de l'aperçu
de ce profil. L'aperçu ne révèle toujours ni défense adverse ni pertes.
Le [test M11](../../tests/test_mixed_protections_turn.py) compare le calcul à
des retraits un par un, vérifie le cas historique, la confidentialité
avant publication et le rejeu SQLite. Les anciens profils conservent
exactement leur refus en cas de pertes mixtes partielles. Les tirs
concentrés sur les protections et les autres ordres de tir sont hors lot.
