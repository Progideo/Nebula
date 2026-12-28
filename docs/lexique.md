# Lexique

Les noms du code sont en anglais, les commentaires et les écrans en français. Cette page fait le lien.

## Le jeu

| Mot | Sens | Dans le code |
| --- | --- | --- |
| Monde | Une case de la carte, avec sa population, ses industries et ses liaisons | `World` |
| Flotte | Un groupe de vaisseaux en orbite d’un monde | `Fleet` |
| Neutre | Sans propriétaire | `owner=None` |
| En paix, en guerre | L’attitude d’une flotte : en guerre, elle peut prendre un monde et tendre une embuscade | `peaceful` |
| VC | Vaisseau de combat, sur une flotte | `vc` |
| VT | Vaisseau de transport, sur une flotte | `vt` |
| VI, VP | Vaisseaux posés sur un monde, qui protègent ses industries ou ses populations | `vi`, `vp` |
| MP | Matière première | `mp`, `cargo_mp` |
| UP | Unité de production : une industrie, une population et une MP en donnent une | budget d’un monde |
| PC | Produits de consommation : MP déchargées pour déconvertir une population | `UNLOAD_PC` |
| Capacité minière | MP extraites chaque tour | `mining_capacity` |
| Industrie active | Industrie qui aura de quoi produire au prochain tour | `active` |
| Embuscade | Tir automatique sur une flotte qui traverse un monde occupé | `ambush` |
| Tir conditionnel | Tir de riposte, seulement si l’autre attaque | `CONDITIONAL_…` |
| Trou noir | Faux monde qui détruit des vaisseaux et envoie le reste au hasard | `kind="trou_noir"` |
| La Chose | Trésor capricieux, régi par le hasard | `regles/thing_turn.py` |

## Les classes

| Mot | Sens | Dans le code |
| --- | --- | --- |
| Foi, convertis | Populations gagnées par un Missionnaire | `faith`, `Converts` |
| Jihad | Cible désignée par un Missionnaire | `JihadLedger` |
| Monde corrompu | Monde que la cible du Jihad possède, a possédé la première ou a tenu cinq tours en tout | `is_corrupted` |
| Martyr | Converti tué par un autre joueur | `martyrs` |
| Monde robotisé | Monde peuplé de robots | `robots` |
| MEVA | Mise en valeur : l’Explorateur sacrifie des VC pour améliorer un monde | `Action.MEVA` |
| PE | Potentiel d’exploration du monde de départ d’un joueur | `regles/exploration.py` |
| Pillage, piratage | Prendre les richesses d’un monde ; prendre une flotte | `PLUNDER_WORLD`, `piracy` |
| Musée, famille | Réunions de trésors qui rapportent des points | `regles/treasure_scores.py` |

## Les recherches

| Mot | Effet |
| --- | --- |
| DEP | Déplacements par tour |
| ATT | Dégâts des tirs |
| DEF | Résistance des vaisseaux |
| CAR | Cargaison d’un VT |
| RAD | Coordonnées des mondes |
| ALI | Détail des flottes observées |

## Le déroulement

| Mot | Sens | Dans le code |
| --- | --- | --- |
| Poids | Rang d’une phase du tour, de 1 à 17. Le [tableau des phases](regles/deroulement.md#les-phases-du-tour) les donne tous ; les combats sont au poids 14 | `Rule.phase` |
| Mise au point | Fin du tour : naissances, extraction, points | dernière phase |
| Dépôt | Envoi des ordres au serveur | `submit` |
| Brouillon | Les ordres préparés, pas encore envoyés | `partie/drafts.py` |
| Numéro de joueur | Sa désignation dans un ordre d’origine, comme `A : 3` ; montré avec son nom | `partie/player_numbers.py` |
| IA, joueur virtuel | Le programme qui donne les ordres d’une place sans joueur | `ia/`, `virtual_orders` |
| Mode Legacy | Saisie des ordres dans un seul texte, sous leur forme d’origine | `ecrans/legacy_orders.py` |
| Lot gelé | Les ordres retenus à l’échéance | `FrozenOrders` |
| ONR | Ordres non rendus : aucun envoi avant l’échéance | `partie/turn_closing.py` |
| Résolution | Calcul du tour | `resolve_turn` |
| Rapport, compte rendu | Ce qu’un joueur apprend du tour | `PublishedReport`, `TurnAccount` |
| Point de reprise | Ce qui permet de reprendre une partie après un arrêt | `partie/checkpoint.py` |
| Garde | Refus d’un ordre, avant l’envoi, parce que le moteur ne saurait pas le jouer | `partie/deposit_guard.py` |
| Fiche | Les données propres d’un joueur : classe, recherches, points ; à l’écran, le détail d’un monde | `Sheet` |
| Profil | Variante de règles d’une partie | `Profile` |

## Les sources

| Mot | Sens |
| --- | --- |
| R02 | Le règlement du 14 septembre 2002, règles de référence |
| FAQ | Les réponses des auteurs, de 2003 |
| Nebutil | Le logiciel d’époque pour préparer ses ordres. Ses fichiers `NBT` et `NBA` se lisent encore |
| NBL-D… | Le numéro d’une [décision du projet](decisions/README.md) |
| `…_hors_tranche` | Fin d’un code de refus : un cas que le moteur ne traite pas |
