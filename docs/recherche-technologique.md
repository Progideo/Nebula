# M03a — Coûts et progression technologique

Sources effectivement consultées. [Règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § IV.3 p. 15–18 et § VIII.1 p. 46, puis [référence de jeu § 3](reference-jeu-2002.md#3-matrice-des-phases-et-des-ordres). La recherche `M_m C x XXX` est au poids 3. Les UP sont affectées à une technologie et peuvent s’accumuler sur plusieurs mondes et plusieurs tours. Le tableau de la dernière partie que présente le PDF est versionné comme tel, parce que le règlement prévoit des coûts et plafonds paramétrables.

La primitive décrit les six technologies et calcule une progression à partir d’UP déjà allouées. L’état conserve le crédit de la catégorie, sans transfert entre catégories. Exemple du PDF, un DEP de 4 et quatre UP conservées donnent DEP 5 exactement après six UP supplémentaires. Les coûts et caps des différentes classes sont testés séparément, y compris ceux de CAR et ALI sans plafond. Au-delà d’un plafond fini, aucun remboursement, report ni gaspillage d’UP n’est supposé. Le cas est refusé par cette tranche.

Le moteur, le débit de MP, la visibilité radar/ALI et les effets du nouveau niveau sur les poids suivants ne sont pas raccordés ici. Les projections restent inchangées. Voir [tests de recherche](../tests/test_research.py).
