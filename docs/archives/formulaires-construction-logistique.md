# Formulaires de construction et de logistique

Le [brouillon par monde approuvé](ordres-apercu-web.md) expose les [constructions du poids 3](construction-vaisseaux.md), la [logistique des MP](logistique-mp.md) et les [recherches DEP et CAR](recherche-technologique.md) lorsque le profil du tour les prend en charge. Aucun nouvel écran ni code d'ordre à apprendre.

La construction propose les mondes dont la possession est connue et les flottes propres en orbite pour les VC et VT. Le déchargement se prépare sur une flotte propre en orbite d'un monde ordinaire, y compris s'il est étranger. Pour le chargement, cette tranche de l'interface propose uniquement un monde dont la possession est déjà publiée. Une quantité de MP laissée vide signifie le maximum possible. Le serveur recalcule les options, refuse les cibles non proposées et ne consulte aucun stock adverse pour l'aperçu. Tous les ordres apparaissent sous leur monde de rattachement d'après le rapport courant, sans changer leur phase de résolution.

La recherche peut être préparée sur un monde dont la possession est publiée. Saisir les unités de production à investir, pas un niveau à atteindre. L’aperçu n’annonce jamais un niveau acquis. Le crédit et le plafond restent évalués en résolution. Un brouillon modifié ou un aperçu ne vaut toujours pas dépôt. La recette WSGI vérifie les paramètres forgés, la quantité absente, l'ancien profil et le passage jusqu'au dépôt et aux résultats distincts des poids 3, 8, 13 et 14. Les trajets multi-sauts et les transferts n'ont pas encore de formulaires dans ce lot.

## Industries et plafond de population

L’éditeur ajoute les opérations locales déjà raccordées dans [Industries](construction-industries.md) et [Plafond de population](limite-population.md). Le profil Industries propose la construction industrielle (phase 6) et la transformation de VI (phase 7), tandis que Plafond de population propose aussi l’augmentation du plafond (phase 4). Le pilote ordinaire v2 conserve son catalogue.

Une quantité entière strictement positive est requise. Elle désigne le nombre d’industries à créer ou de places à ajouter. Il n’y a pas de cible distincte du monde concerné. Le serveur exige une possession attestée par le rapport courant, recalcule les options avant de modifier le brouillon et rejette les champs inattendus. Toutes les lignes restent groupées par monde.

L’aperçu indique la phase, les conditions de stock et le budget en termes lisibles. Le coût en UP ou en VI est affiché si la classe est déjà publiée dans les renseignements propres du joueur. Sinon, le coût reste conditionnel et aucune classe ni valeur cachée n’est déduite. Dans le profil Plafond de population, des pertes possibles à l’ouverture peuvent modifier le budget et l’aperçu ne prévoit pas le tirage. Aucune préparation ni simulation ne vaut dépôt. Le reçu du dépôt explicite n’annonce pas la réussite des ordres.

La [recette WSGI sur SQLite fictive](../../tests/test_industry_population_web.py) couvre requêtes invalides, profil et possession, édition et aperçu périmé, coûts publiés ou non, V07, dépôt séparé, résolution publiée et non-régression du pilote ordinaire v2.

## Recherches ATT, DEF, RAD et ALI

Le même brouillon propose ATT et DEF dans les profils qui prennent en charge [la recherche de combat](recherche-technologique.md#m03c--att-et-def-dans-le-duel-du-même-tour), et RAD et ALI dans ceux qui prennent en charge [la recherche d’observation](recherche-technologique.md#m03d--rad-et-ali-dans-les-rapports-existants). Le pilote ordinaire v2 conserve DEP et CAR sans ces quatre nouveaux formulaires.

L’action correspond à une dépense d’UP entière et positive au poids 3, sans cible ni niveau demandé, sur un monde dont le rapport courant établit la possession. Le serveur vérifie ces conditions aussi bien à l’ajout qu’à la modification. L’aperçu rappelle la phase et le budget commun et ne promet aucune progression, victoire ou information. Il n’expose ni niveau ni crédit non publié. Il précise qu’un passage au-delà d’ALI 1 sort de cette tranche, sans en faire un plafond historique.

Seul le dépôt séparé transmet une révision au service de tours. Les résultats des recherches n’affectent le rapport qu’après résolution et publication. La [recette WSGI sur SQLite fictive](../../tests/test_research_forms_web.py) vérifie les profils, les refus et l’invariance de l’aperçu face à des niveaux ou crédits cachés.

## Flotte neutre et chargement conditionnel

Le formulaire de transfert ordinaire d’un VC ou d’un VT propose les
flottes neutres de la même orbite, uniquement si elles figurent au
rapport publié et si le [profil flottes neutres armées](flottes-neutres-armees.md)
est actif. Il les identifie dans la liste et rappelle qu’armer le
neutre peut lui permettre de disputer ou prendre le monde. Il ne les
propose pas pour un tir, une conversion marchande ou un transfert
depuis des protections.

Dans le [profil avec autorisation de chargement](declarations-poids-un.md#t12a--déclarer-et-retirer-le-droit-de-charger-des-mp),
le formulaire de chargement est accessible à une flotte propre en
orbite d’un monde adverse dont le propriétaire figure dans le rapport
courant. Le formulaire et l’aperçu ne disent pas si ce propriétaire a
accordé le droit. La quantité est toujours facultative, et le stock,
la place et l’autorisation sont vérifiés au poids 13. Les anciens
profils gardent leur formulaire limité à un monde possédé.

Les mêmes choix contrôlent l’affichage et le POST. Ni la saisie ni
l’aperçu ne modifient le reçu, et seuls les rapports publiés montrent
les résultats des ordres propres. Les déclarations C/N et PI/NPI
ne disposent pas d’un formulaire dans cette tranche.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_foreign_logistics_forms_web.py -v
```
