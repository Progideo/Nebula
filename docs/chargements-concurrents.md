# T09p — Chargements concurrents de matières premières

Le profil optatif `chargements-mp-concurrents/1` prolonge
`tresors-traversee-trou-noir/1`. Il applique [D29](decisions.md#nbl-d29--prorata-des-chargements-de-mp-sans-priorité-au-propriétaire-acceptée-le-7-décembre-2026)
en résolvant les demandes autorisées simultanément, sur le
stock de chaque monde au poids 13. Les ordres de déchargement
et les droits en vigueur à ce poids ne changent pas.

Dans le [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ V.3 p. 24, le chargement `F_f C (x) MP` respecte la capacité
de la flotte, et § VIII.1 p. 47 prévoit le règlement des conflits.
Le prorata sans priorité du propriétaire est une décision de
Nebula et non une méthode historique attestée.

| Cas | Résultat |
| --- | --- |
| Stock de 5 MP, le propriétaire en demande 6 et un joueur autorisé en demande 4. | 3 MP et 2 MP. Le stock du monde tombe à zéro. |
| Quantité non précisée. | La demande vaut la capacité d’emport libre à ce poids, avant partage. |
| Quantité demandée supérieure au stock mais compatible avec la capacité. | Une attribution partielle est possible, y compris si une seule flotte demande. Une demande excédant la capacité reste hors tranche. |
| Un joueur demande depuis plusieurs flottes. | L’agrégation par joueur précède la répartition entre ses flottes. Un reste à égalité ne tient pas à l’ordre de dépôt. |
| Demande sans droit, ou part égale à zéro. | Rien n’est chargé. Les demandes refusées ne réduisent pas la part des autres. |

Le moteur enregistre les quantités réalisées. Le calcul marchand
D28 les utilise pour déduire les matières effectivement reprises,
sans utiliser la demande initiale. Les rapports restent individuels.
L’aperçu ne connaît ni les demandes adverses ni le tirage à venir.
Les anciens profils conservent leur comportement.

La [recette](../tests/test_mp_contention_turn.py) vérifie le
partage, la conservation des MP, les droits, les classements
du Marchand et le rejeu hors base.
