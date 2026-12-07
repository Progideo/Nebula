# Formulaires de construction et de logistique

Le [brouillon par monde approuvé](ordres-apercu-web.md) expose les [constructions du poids 3](construction-vaisseaux.md) et la [logistique des MP](logistique-mp.md) lorsque le profil du tour les prend en charge. Aucun nouvel écran ni code d'ordre à apprendre.

La construction propose les mondes dont la possession est connue et les flottes propres en orbite pour les VC et VT. Le déchargement se prépare sur une flotte propre en orbite d'un monde ordinaire, y compris s'il est étranger. Pour le chargement, cette tranche de l'interface propose uniquement un monde dont la possession est déjà publiée. Une quantité de MP laissée vide signifie le maximum possible. Le serveur recalcule les options, refuse les cibles non proposées et ne consulte aucun stock adverse pour l'aperçu. Tous les ordres apparaissent sous leur monde de rattachement d'après le rapport courant, sans changer leur phase de résolution.

Un brouillon modifié ou un aperçu ne vaut toujours pas dépôt. La recette WSGI vérifie les paramètres forgés, la quantité absente, l'ancien profil et le passage jusqu'au dépôt et aux résultats distincts des poids 3, 8, 13 et 14. Les trajets multi-sauts et les transferts n'ont pas encore de formulaires dans ce lot.
