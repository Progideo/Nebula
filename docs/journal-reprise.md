# Journal de reprise Nébula

| Lot | Livré | Limite à conserver en tête |
| --- | --- | --- |
| 1 | [Référence approuvée 2002 v1.0](reference-jeu-2002.md) et [décisions](decisions.md) | La Chose est optionnelle et n'a pas de comportement validé. |
| 2–4 | Spécification moteur/recette, conception Nebutil web, scénario de pilote approuvés et référencés dans les lots techniques | Conception seule, ni interface ni lancement autorisés. |
| 5 | [Tranche Python « Coloniser N »](coloniser-n.md), V01–V08 | Moteur en mémoire, périmètre de règles volontairement étroit. |
| 6 | [Publication et diplomatie](publication-diplomatie.md), V09, fusion `bd96fed` | Résultat privé jusqu'à publication, droits selon les rencontres publiées. |
| 7 | [Clôture des dépôts et ONR](cloture-onr.md), T12/T14 (volet en mémoire), fusion `4c99e43` | Le gel et les autorisations sont distincts du moteur. |
| 8 | [Stockage SQLite et reprise](reprise-durable.md), dépôt, gel, autorisation, résultat privé et publication reprenables, fusion `00885f9` | Une partie par fichier local. Pas de planificateur, notification ou archivage jouable. |

**Lot 9 — [Maquettes Nebula](maquettes-nebutil.md).** Cinq planches de
conception validées le 7 décembre 2026, sans développement d’écran. Le suivi arbitre
présente l’accord préalable dans Résolution, sans modifier le contrat d’exploitation.
Le parcours joueur groupe les ordres par monde et réserve la carte aux cases
et aux liaisons. Les renseignements détaillés restent dans la fiche latérale.

**Lot 10 — [Rapport et carte](rapport-carte-web.md).** Première tranche web en
lecture seule sur les projections déjà publiées, vérifiée sur 47 tests.
Les accès métier et le moteur restent inchangés.

**Lot 11 — [Ordres par monde et aperçu](ordres-apercu-web.md).** Brouillon
privé de la tranche, saisie depuis la carte, diagnostics et aperçu non officiel.
Le brouillon ne vaut pas dépôt.

**Lot 12a — [Contexte de dépôt](contexte-depot.md).** Projection du prochain
tour et du seul reçu du joueur, en mémoire et après réouverture SQLite.

**Lot 12b — [Dépôt et reçu](depot-web.md).** Dépôt joueur distinct du
brouillon, confirmation du zéro ordre, échéance stricte et reçu propre.

**Lot 13a — [Carte torique de brouillon](carte-brouillon.md).** Graphe
paramétrable reproductible et validation des retouches.

**Lot 13b — [Tour zéro](tour-zero.md).** Dotations et choix retenus,
rapports propres, carte classique sans trou noir dans ce lot et dernier
tour secret. Un demi exact monte à l'entier supérieur (NBL-D06).

**[Suivi arbitre](suivi-arbitre-web.md).** Projection privée du tour et
autorisation du lot exact, sans lancement du calcul.

**Lots de poursuite.** [Orchestration durable](orchestration-tour.md)
sans planificateur ni notification, [conversations privées](diplomatie-conversations.md)
en mémoire et [écran Diplomatie](diplomatie-web.md), [construction de VC T02](construction-vc.md).

**Suite.** Enchaîner les familles de règles restantes de 2002, achever
la création et le pilotage, et qualifier un parcours de bout en bout en
environnement isolé. Aucun
déploiement, envoi ni lancement de partie n'est autorisé à ce stade.
