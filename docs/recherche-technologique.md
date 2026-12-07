# M03a — Coûts et progression technologique

Sources effectivement consultées. [Règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § IV.3 p. 15–18 et § VIII.1 p. 46, puis [référence de jeu § 3](reference-jeu-2002.md#3-matrice-des-phases-et-des-ordres). La recherche `M_m C x XXX` est au poids 3. Les UP sont affectées à une technologie et peuvent s’accumuler sur plusieurs mondes et plusieurs tours. Le tableau de la dernière partie que présente le PDF est versionné comme tel, parce que le règlement prévoit des coûts et plafonds paramétrables.

La primitive décrit les six technologies et calcule une progression à partir d’UP déjà allouées. L’état conserve le crédit de la catégorie, sans transfert entre catégories. Exemple du PDF, un DEP de 4 et quatre UP conservées donnent DEP 5 exactement après six UP supplémentaires. Les coûts et caps des différentes classes sont testés séparément, y compris ceux de CAR et ALI sans plafond. Au-delà d’un plafond fini, aucun remboursement, report ni gaspillage d’UP n’est supposé. Le cas est refusé par cette tranche.

Le moteur, le débit de MP, la visibilité radar/ALI et les effets du nouveau niveau sur les poids suivants ne sont pas raccordés ici. Les projections restent inchangées. Voir [tests de recherche](../tests/test_research.py).

## M03b — DEP et CAR dans la résolution

Le profil distinct `recherche-dep-car/1` raccorde uniquement DEP et CAR à la tranche cumulant transferts ordinaires et RAD 0–3. Les classes admises restent l’empereur et l’antiquaire. Le profil sélectionne explicitement le barème R02 de M03a `bareme-r02-derniere-partie/1`, sans imposer ces valeurs aux autres profils.

| Règle ou frontière | Contrat vérifié |
| --- | --- |
| R02 § IV.3 p. 15, § III.1, § VIII.1 p. 46. Ordres structurés `rechercher_dep` et `rechercher_car`, monde possédé, quantité entière d’UP strictement positive, aucune cible. | Le budget de départ est partagé avec constructions et émigration. Une UP affectée coûte une MP et mobilise une unité de production sans consommer la population. Les mondes cumulent par joueur et par technologie, sans priorité entre les lignes. Les poids suivants ne financent pas la recherche. |
| R02 § IV.3.1 p. 16 et § VIII.1 p. 46–47. | DEP gagné au poids 3 disponible sur le trajet du poids 14. Chaque liaison et les gardes existantes restent obligatoires. L’investissement exact au plafond est admis. Au-delà, la tranche refuse le lot sans inventer de traitement pour l’excédent. |
| R02 § IV.3.5 p. 18, § VII.1.3 p. 38 et § VIII.1 p. 46–47. | CAR gagné au poids 3 disponible pour le chargement de MP au poids 13. Le niveau rejoint l’état courant du moteur, y compris les calculs existants qui lisent déjà CAR. Pas de nouvelle mécanique de transport ni d’élargissement des gardes de cargaison des sondages et transferts. |
| Crédits partiels persistants et séparation de l’aperçu. | `ResearchPlayer` garde deux crédits privés dans l’état et le checkpoint. La provision interne commence à zéro. L’aperçu ne lit que le dernier rapport publié. Il ne promet pas un niveau et ne permet un trajet dépassant le DEP publié qu’à titre conditionnel si la dépense DEP prévue pourrait suffire avec un crédit compatible et que le chemin est déjà connu. |

Le rapport existant publie uniquement le DEP acquis du joueur et les issues de ses propres ordres. La publication de son CAR et de ses crédits, attestée pour les comptes rendus historiques, reste hors tranche, comme les nouveaux formulaires, les classes et variantes supplémentaires et les recherches ATT, DEF, RAD et ALI. Les champs et empreintes des anciens joueurs et profils ne sont pas modifiés. Les oracles sont dans [les tests d’intégration](../tests/test_research_turn.py) et [les tests de projection radar](../tests/test_radar_projection.py), dont la reprise d’un ancien checkpoint à l’octet près.

Un trajet admis sous condition dans l’aperçu peut encore faire refuser le lot officiel si le DEP réellement acquis est insuffisant. Cette tranche expérimentale ne raccourcit pas le trajet et ne publie pas de résultat partiel.

## M03c — ATT et DEF dans le duel du même tour

Le profil distinct `recherche-att-def/1` prolonge Plafond de population, Industries et les recherches DEP/CAR sans modifier leurs anciens instantanés. Il conserve les deux classes de la tranche et le barème R02 versionné. Les actions moteur `rechercher_att` et `rechercher_def` correspondent respectivement à `M_m C x ATT` et `M_m C x DEF`. Elles désignent un monde possédé, sans cible supplémentaire, et une quantité entière strictement positive d’UP.

| Règle | Contrat vérifié |
| --- | --- |
| R02 § IV p. 14, § IV.3 p. 15–17 et § VIII.1 p. 46. | Le débit a lieu au poids 3 avec les vaisseaux et les autres recherches. Le budget du monde reste partagé avec le plafond du poids 4, l’émigration et la construction d’industries. Les crédits sont distincts par joueur et technologie et s’accumulent entre les mondes et les tours. |
| R02 § IV.3.2–3 p. 16–17. | L’empereur achète un niveau ATT pour 5 UP et un niveau DEF pour 10 UP, avec des plafonds respectifs de 12 et 10. L’antiquaire paie 10 et 5 UP pour des plafonds de 10 et 12. Les coefficients de VC suivent la table imprimée. ATT 1 puis 2 donne 50 puis 55 et DEF 1 puis 2 donne 100 puis 90. Les coefficients des VT restent inchangés. La tranche refuse le dépassement du plafond sans inventer de report. |
| R02 § VII.1.2 p. 37–38 et § VIII.1 p. 46–47. | La technologie acquise au poids 3 est immédiatement disponible. Au poids 14, le duel existant lit les niveaux mis à jour pour chacun des tirs simultanés. Dans l’oracle de deux flottes de 20 VC, sans recherche chacune perd 10 VC. Si une seule développe ATT et DEF au même tour, elle subit 9 pertes et en inflige 11. |

L’aperçu générique peut valider la dépense à partir des renseignements propres publiés, sans prédire le niveau acquis ni les pertes. Le rapport conserve le même format et n’y ajoute ni niveaux ATT/DEF ni crédits pour aucun joueur. Aucun nouveau formulaire, ni recherche RAD ou ALI, ni effet sur les relations, ni nouvelle règle de combat multilatéral. Les [oracles M03c](../tests/test_combat_research_turn.py) couvrent les coûts, les plafonds, la confidentialité, SQLite, le rejeu et l’empreinte exacte d’un ancien checkpoint DEP/CAR avec crédits non nuls.

## M03d — RAD et ALI dans les rapports existants

Le profil `recherche-rad-ali/1` prolonge la recherche ATT/DEF et ajoute uniquement les actions structurées `rechercher_rad` et `rechercher_ali`. Elles reprennent `M_m C x RAD` et `M_m C x ALI`, monde possédé, quantité entière d’UP strictement positive et aucune cible. Au poids 3, les dépenses entrent dans le même budget par monde que les constructions, les autres recherches, le plafond et l’émigration. Les crédits partiels restent privés, distincts et conservés entre tours. R02 § IV.3 p. 15–18 et § VIII.1 p. 46–47.

| Règle | Portée de ce profil |
| --- | --- |
| RAD, R02 § IV.3.4 p. 17. | Cinq UP par niveau pour les deux classes admises, jusqu’au plafond historique trois. Le niveau acquis s’applique au rapport de ce tour selon [les droits RAD déjà raccordés](radar-projection.md). Un voisin localisé n’est pas un nouveau monde observé et ne révèle ni son contenu ni les mondes au-delà. |
| ALI, R02 § IV.3.6 p. 18. | Cinq UP par niveau pour l’empereur, quatre pour l’antiquaire. Au niveau zéro, seule la somme des VC et VT d’une flotte étrangère visible est montrée. Au niveau un, le même joueur voit la répartition sans connaître la cargaison. L’exemple réglementaire passe de 24 au total à 6 VC et 18 VT. |
| Au-delà d’ALI 1, même source. | ALI reste illimité dans le barème historique. La progression est calculée selon ce barème puis refusée dans son ensemble si elle atteint un niveau au moins égal à deux. Il n’y a ni écrêtage ni abandon implicite des UP. Les crédits sous le seuil restent possibles. DEF ou ATT étrangers, contre-espionnage et extensions de rencontre ne sont pas ajoutés. |
| Saisie, publication et anciens rapports. | L’aperçu ne lit que le rapport publié et ne peut pas promettre une acquisition si le crédit n’y figure pas. La résolution fournit les droits au rapport candidat, mais seule la publication le rend accessible. Les rapports et archives antérieurs ne changent jamais. Pas de nouveaux formulaires ni de champ de niveau ou de crédit dans les rapports. |

Les [oracles M03d](../tests/test_observation_research_turn.py) comparent les deux joueurs, les quatre seuils RAD, la composition masquée à ALI 0, l’absence d’extension de la rencontre et le rejeu SQLite. Le checkpoint conserve une forme nouvelle seulement pour l’état privé de ce profil et laisse les empreintes anciennes intactes.
