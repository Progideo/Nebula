# T09p — Chargements concurrents de matières premières

Le profil optatif `chargements-mp-concurrents/1` prolonge
`tresors-traversee-trou-noir/1`. Il applique [D29](../decisions/transports.md#nbl-d29--prorata-des-chargements-de-mp-sans-priorité-au-propriétaire-acceptée-le-7-décembre-2026)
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

La [recette](../../tests/regles/test_mp_contention_turn.py) vérifie le
partage, la conservation des MP, les droits, les classements
du Marchand et le rejeu hors base.

## T09r — Quantité chargée dans le rapport propre

Le profil optatif `rapport-chargements-mp/1` reprend
`chargements-mp-concurrents/1`. Dans le rapport publié,
une ligne de chargement indique à son seul auteur la quantité
effectivement embarquée au poids 13. Elle indique zéro si
l’ordre n’a rien chargé. Aucun montant ni demande d’un autre
joueur n’est repris sur cette ligne.

Le calcul ne se déduit pas de la soute en fin de tour. Une
flotte peut, par exemple, charger 3 MP puis être donnée à un
joueur dont la capacité est plus faible. Le résultat d’ordre reste
3 MP, même si la cargaison finale est inférieure ou si l’auteur
n’a plus la flotte. L’aperçu et les droits D29 restent inchangés.

La reprise contrôle ce nombre contre l’événement de chargement,
la variation de soute et le débit du stock du poids 13, puis rattache chaque ligne
publiée au numéro d’ordre local de son auteur. Aucun rapport
ancien ni profil précédent n’acquiert ce champ.
Voir [la recette et le rejeu](../../tests/regles/test_mp_load_report.py).

Pour sélectionner ce profil sur une partie fictive, utiliser
`--profil rapport-chargements-mp --plan-tresors <fichier>`
dans le [lanceur local](recette-navigateur-multirole.md#charger-des-matières-premières-en-concurrence).
