# T09c — Barèmes privés de trésors

Sources effectivement consultées. [Règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), §§ III.6 et VI.3.1, puis [référence approuvée A11](../regles/reference-jeu-2002.md#7-écarts-et-décisions-dinterprétation). Les points positifs et négatifs ne sont pas arrondis ni plafonnés par cette primitive.

| Entrée interne déjà vérifiée | Résultat testé |
| --- | --- |
| Nom et adjectif d'un trésor normal, classe du propriétaire | Priorité au trésor le plus recherché, puis à un seul critère correspondant. La malédiction s'ajoute au barème usuel sauf pour l'antiquaire. |
| Type de trésor spécial | Barèmes des diamants, des mangeurs et des tomes. Aucun effet ni score associé à la Chose n'est introduit. |
| Nombre de tomes distincts au dernier tour | Un seul bonus de 500 à 3500, pour toutes les classes, selon A11. |
| Collections recherchées complètes, par nom ou par adjectif | Chaque catégorie rapporte 1500 à l'antiquaire et 500 aux autres classes selon A11. Les deux bonus se cumulent selon [D22](../decisions/tresors.md#nbl-d22--cumul-des-bonus-de-collection-recherchée-acceptée-le-7-décembre-2026). |
| Famille d'antiquaire détenue au même endroit | Barème par nombre et type de correspondance. Zéro si réunie sur une flotte. |
| Douze trésors distincts ou plus réunis sur un monde d'antiquaire | Un seul musée par monde selon [D23](../decisions/tresors.md#nbl-d23--un-musée-par-monde-acceptée-le-7-décembre-2026). 100 points par tour et 1000 au décompte final. |

La tranche ne traite ni la génération, ni les mouvements, ni l'agrégation des inventaires. Les primitives calculent les primes finales par nom et par adjectif à partir d'un catalogue initial et d'une possession finale fournis. Le profil fictif terminal T09c.5 ci-dessous raccorde ces barèmes à un inventaire immobile, sans modifier le profil historique.

## T09c.1 — Points récurrents pour un inventaire prépositionné

Le profil non terminal et optatif `tresors-statiques/1` reprend `renseignements-ali/1`. Seul un instantané privé de confiance fourni à l'ouverture interne de la partie peut prépositionner ces trésors. L'inventaire du nouveau profil est explicite, y compris vide. Les instantanés et résultats des anciens profils ne comportent pas ce champ dans le lot gelé ni dans le point de reprise.

| Source R02 (pages imprimées) | Règle attestée et périmètre du moteur | Oracle dans `tests/test_static_treasures_turn.py` |
| --- | --- | --- |
| III.6, p. 11 | Un trésor est identifié et se trouve sur un monde ou sur une flotte. La possession suit le propriétaire du contenant. Les identifiants de monde et de flotte sont dans deux espaces distincts. | Le monde P rapporte à A et la flotte P à B. Un trésor neutre ne rapporte à personne. |
| III.6, pp. 12–13 | Le barème par classe est récurrent. L'effet maudit s'ajoute au barème ordinaire. Diamants, mangeurs de points et tomes sont distincts des objets ordinaires. | Le motif ordinaire de l'empereur comprend +15 et −5. La statue ancienne rapporte +90 à l'antiquaire. Les points spéciaux valent respectivement +10 (petit diamant) et +30 (tome). Les motifs négatifs restent visibles. |
| V.3, p. 24 et VII.3.6, p. 44 | Aucun encombrement, y compris sur une flotte vide, et le jeu classique prévoit des changements de contenant ou de propriétaire. Ce profil refuse ces effets plutôt que de les résoudre partiellement. | Une flotte neutre vide et stable est admise. Une neutralisation effective, un transfert de coques impliquant une flotte porteuse, un trajet aller-retour et une capture suivie d'un cadeau au propriétaire d'origine sont refusés. |
| VI.3–3.1, pp. 28–29 | Une famille rapporte dès cinq trésors ordinaires partageant nom ou adjectif sur un monde d'antiquaire, pas sur une flotte. Il faut au moins douze trésors quelconques sur un même monde d'antiquaire pour un musée. | Les deux formes de famille et le premier seuil de musée sont refusés. Les seuils inférieurs et une famille à bord sont admis. Aucun bonus de famille ou de musée n’est calculé dans ce profil. |
| VIII.1, pp. 47–48 | Les points sont décomptés après la mise au point. Le jeu web ne publie que les deux motifs agrégés dans le rapport personnel officiel. | Le tour résolu reste privé avant publication. La page publiée ne montre ni objets, ni motifs adverses. Après réouverture et au tour suivant, les scores s'accumulent sans double résolution. |

Les clés normalisées de nom et d'adjectif sont des données de confiance, pas un catalogue exhaustif ni un début de génération. Le moteur exige des identifiants canoniques triés et distincts, refuse les paires ordinaires répétées et vérifie la multiplicité attestée des objets spéciaux (un par taille de diamant ou mangeur, neuf tomes au plus). Le monde porteur doit être ordinaire. Le contenant est vérifié à chaque phase et à la réouverture suivante. Un ordre de déplacement ou de transfert de vaisseaux impliquant une flotte porteuse est hors tranche même si plusieurs effets de la phase pouvaient s'annuler.

L'inventaire figé fait partie de l'empreinte et du dossier d'arbitrage privé, dont le codec est fermé. Il n'apparaît pas dans le brouillon, la carte, les rapports joueurs, ni l'archive joueur. Le test de non-régression compare à l'empreinte et au contenu SQLite sérialisé capturés sous le profil ALI précédent.

Aucun chargement, déchargement ou déplacement de trésor, aucune génération, aucun calcul des familles, musées ou bonus finaux, aucun classement et aucune règle de la Chose n'est ajouté.

## T09c.2 — Cumul des primes finales de collection

La primitive privée reçoit deux états de complétude déjà validés, un pour le
nom recherché et un pour l'adjectif recherché. Les oracles dans
`tests/test_treasure_scores.py` vérifient 0 sans collection, 1500 ou 500 pour
l'une ou l'autre, puis respectivement 3000 ou 1000 pour les deux. Ils
préservent le barème d'une seule catégorie.
Aucun profil de partie ne change et cette primitive ne publie ni classement
ni score final.

## T09c.3 — Un musée par monde

R02 § III.6, p. 11–13, distingue les trésors et leur support.
Le § VI.3, p. 28, fixe le barème, et le § VI.3.1, p. 29, définit le
seuil atteint sur un même monde d'antiquaire, sans préciser le cas de
plusieurs groupes de douze. D23 fixe le maximum à un musée par monde.

La primitive reçoit le nombre de trésors distincts déjà comptés sur un
monde d'antiquaire. Elle ne reçoit ni inventaire de flotte ni monde d'une
autre classe. Dans `tests/test_treasure_scores.py`, 11 trésors donnent 0
point, tandis que 12, 23, 24, 25 ou 36 donnent tous 100 points par tour
et 1000 à la fin de partie. Deux mondes distincts qui réunissent chacun
le seuil ouvrent chacun ce barème. Le profil `tresors-statiques/1`
continue de refuser les inventaires qui déclencheraient un musée.
Aucun profil de partie ni classement final n'est modifié.

## T09c.4 — Collection complète selon les trésors de la partie

R02 § III.6, p. 11–13, distingue les deux critères recherchés et
attribue une prime finale à une catégorie entière. La
[FAQ U-2](https://nebula.ludimail.net/FAQ.html) signale que le nombre
de trésors par catégorie peut être inférieur selon la partie. La
[décision D24](../decisions/tresors.md#nbl-d24--collection-complète-selon-les-trésors-de-la-partie-acceptée-le-7-décembre-2026)
fixe le dénominateur au catalogue privé des trésors ordinaires placés
au départ, sans exiger le catalogue théorique complet.

La primitive reçoit deux ensembles figés de paires distinctes (nom,
adjectif) prévalidées. Le premier représente tout le catalogue initial.
Le second représente la possession d'un seul joueur au dernier tour.
Une catégorie recherchée est complète si elle n'est pas vide et si
toutes ses paires initiales figurent parmi les possessions finales.
Une paire hors catalogue ne remplace jamais un trésor initial absent.
Une paire du catalogue qui correspond aux deux critères est requise
dans les deux catégories. Les trésors spéciaux ne sont pas des paires
ordinaires. Le calcul applique D22 quand les deux catégories sont complètes.

Les oracles dans `tests/test_treasure_scores.py` comparent 8/8 et 7/8,
y compris si une autre croix hors catalogue est détenue au dernier tour.
Ils couvrent une catégorie vide et un trésor partagé entre les deux
catégories. Aucun catalogue n'est créé ou persisté ici. Aucun profil,
score récurrent ou classement officiel n'est modifié.


## T09c.5 — Musées et bonus au dernier tour du pilote statique

Sources consultées : R02 § III.6, p. 11–13, § VI.3–3.1, p. 28–29,
§§ II et VIII, p. 5–6 et 47–48. La [référence approuvée A11](../regles/reference-jeu-2002.md#7-écarts-et-décisions-dinterprétation)
retient le tableau des primes finales. Les [décisions D22 à D24](../decisions/README.md)
complètent la répartition des collections et le seuil des musées.
La conception Nebutil approuvée (lot 3) et le scénario fictif approuvé
(lot 4) distinguent la résolution privée, sa publication et la reprise.

Le nouveau profil optatif `tresors-statiques/2` peut se terminer. Son amorce
interne exige l'inventaire privé exhaustif, même vide, fourni explicitement.
Toutes les paires ordinaires placées, y compris les pièces neutres, font
partie du catalogue initial. Le lot gelé et le dossier privé de rejeu
contiennent cet inventaire. Les supports et l'inventaire restent immobiles
selon les gardes du profil statique. La possession est celle du
propriétaire du monde ou de la flotte, pas celle d'un observateur.

| Score | Application et oracle |
| --- | --- |
| Musée, D23 | Un monde d'Antiquaire avec 24 trésors rapporte 100 par tour, y compris le dernier, et 1000 en prime finale. Deux mondes admissibles rapportent 200 et 2000. Les trésors d'une flotte, d'un monde neutre ou d'une autre classe ne créent pas de musée. |
| Tomes, R02 § III.6 et A11 | Ne compter que les tomes détenus par le joueur. Un seul palier final, 500 pour trois tomes. Les points récurrents propres aux tomes ne changent pas. |
| Collections, D22 et D24 | Comparer les paires possédées au catalogue initial, séparément par nom et par adjectif. Les deux catégories complètes d'un Empereur valent 1000 au dernier tour. Une catégorie vide ou un trésor requis encore neutre ne donne pas sa prime. |
| Classement, R02 § VIII et A11 | Ajouter les montants au total du dernier tour avant d'établir la place. Dans la fixture, A mène après le tour 4. Le score final publié place B premier à 2600 et A deuxième à 2126. |

Avant la publication finale, aucune archive finale n'est lisible. Les
rapports publiés exposent uniquement les montants agrégés du joueur, sans
identifiant d'objet, inventaire, compte privé ou détail de score adverse.
La recette provoque une panne d'écriture de publication, rouvre SQLite,
publie sans recalcul ni doublon, puis rejoue le résultat hors base.
Voir [les oracles de barème](../../tests/test_treasure_collection_motives.py)
et [la recette de bout en bout](../../tests/test_terminal_treasures_pilot.py).

Le profil `tresors-statiques/1` reste non terminal et refuse toujours
les inventaires qui déclencheraient un musée ou une famille. Le profil
`/2` refuse encore les familles qui rapporteraient des points.
Il n'ajoute ni classe, ni génération, ni transfert de trésor, ni
comportement de La Chose. Aucun déploiement ni lancement de partie réelle
n'est couvert par ce lot.


## T09c.6 — Familles sur un monde et palier D25

Le profil terminal optatif `tresors-statiques/3` reprend `/2` et
ajoute les familles de trésors à l'inventaire statique et à son score.
Les versions `/1` et `/2` conservent leurs refus et leur calcul.
Les règles attestées se trouvent dans R02 § VI.3.1, p. 29. La
[FAQ U-2](https://nebula.ludimail.net/FAQ.html) permet 14 trésors de même
nom, cas pour lequel [D25](../decisions/tresors.md#nbl-d25--famille-de-même-nom-plafonnée-au-palier-de-13-acceptée-le-7-décembre-2026)
retient le plafonnement du barème, sans retirer la 14e pièce de l'inventaire.

| Cas | Oracle du pilote |
| --- | --- |
| Familles d'Antiquaire | Regrouper sur chaque monde possédé, indépendamment par nom et adjectif. Un groupe de 4 ne rapporte rien. Un trésor peut contribuer aux deux groupes. Les points récurrents s'ajoutent aux points ordinaires et au musée éventuel. |
| 14 trésors du même nom | Barème de 13. 190 points par tour, 1900 au dernier tour en plus du récurrent. |
| 14 trésors du même adjectif | Barème de 14. 235 points par tour, 2350 au dernier tour en plus du récurrent. |
| Non-éligibilité et limites | Aucun point de famille pour les trésors spéciaux, la flotte, le monde neutre ou le monde d'une autre classe. Les groupes de deux mondes ne sont jamais réunis. Famille de plus de 14 hors tranche. |
| Publication privée et rejeu | Une famille de 14 par axe partageant une pièce rapporte 425 chaque tour et 4250 en prime finale. Le rapport affiche l'agrégat du joueur, sans objet ni détail adverse. Le classement paraît après publication et le résultat est rejouable hors base. |

Voir [les barèmes](../../tests/test_treasure_scores.py),
[les oracles d'inventaire](../../tests/test_treasure_collection_motives.py)
et [la recette de la finale](../../tests/test_terminal_treasure_families_pilot.py).
L'amorce, l'immobilité de l'inventaire et de ses supports, la fermeture du
tour final et les limites sur La Chose sont celles du profil `/2`.
Aucune partie réelle ni déploiement ne sont couverts par ce lot.


## T09c.7 — Trésors d’un monde capturé

Sources : [R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
§ III.6, p. 11, situe les trésors sur un monde ou une flotte et attribue
leurs points au détenteur ; § VII.4, pp. 44–45, définit la capture
ordinaire ; § VIII.1, pp. 46–48, sépare la capture et le décompte.
L’application retenue est la possession des pièces déjà présentes par
le propriétaire du monde au décompte du tour. La prise n'est ni un
déchargement ni un nouvel ordre historique ou web.

Le profil optatif terminal `tresors-capture-monde/1` reprend le barème
de `tresors-statiques/3`. Il admet qu’un monde ordinaire habité porteur
soit capturé par un joueur lors de la phase de capture militaire.
La pièce reste attachée au même monde et le catalogue exhaustif de la partie
ne change pas. Une neutralisation, une prise par émigration, un don ou
un changement de support de flotte porteuse restent hors tranche.
Les profils statiques `/1`, `/2` et `/3` conservent leurs garde-fous.

| Cas | Résultat attendu |
| --- | --- |
| P appartient à A au poids 14, B l’obtient à la capture. P porte cinq statues et un petit diamant. | B reçoit 210 points de trésors ordinaires, 30 de trésor spécial et 10 de famille au même tour. La flotte stable d’A et ses propres pièces ne sont pas transférées. |
| Réouverture et prochain tour | L’inventaire reste identique. Le propriétaire du monde porteur doit correspondre au résultat officiel précédent. Le calcul des primes suit D22 à D25 et n’utilise pas de copie du catalogue par joueur. |
| Limites de résolution | Une bascule ultérieure au poids 17 reste refusée, même si elle rend le monde à son propriétaire initial. Une famille devenue admissible chez le nouvel Antiquaire est revalidée avant le score. |
| Visibilité et archive | Les deux rapports ne montrent que leurs propres motifs agrégés, après publication. Ni les pièces ni leur emplacement ne sont révélés par ce lot. Le classement terminal est privé jusqu’à publication. |

La [recette durable et de rejeu](../../tests/test_world_capture_treasures_pilot.py)
fige ce cas, contrôle les rapports de deux joueurs, la reprise sans
recalcul, le passage au dernier tour puis l’archive. Aucun déploiement,
ouverture de partie réelle, transfert d’objet ou nouvelle interface de
trésors n'est couvert.


## T09c.8 — Trésors d’un monde donné

[R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) § VII.3.6,
p. 44, inclut explicitement les trésors présents à la surface dans le
cadeau. Les §§ III.6, p. 11, et VIII.1, pp. 47–48, ancrent respectivement
la détention par le propriétaire du support et le décompte après le don.

Le profil terminal optionnel `tresors-cadeau-monde/1` hérite de
`tresors-capture-monde/1` et autorise la bascule d’un monde porteur
lors d’un don `M_m C : j` réussi au poids 17. Il réutilise l’ordre
structuré `offrir_monde` et ses contraintes, dont le nom du destinataire
dans le rapport gelé et la possession à l’entrée du poids 17.
[D21](../decisions/captures.md#nbl-d21--un-cadeau-de-monde-par-tour-acceptée-le-7-décembre-2026)
continue d’empêcher une chaîne de deux dons du même monde dans un tour.
Une capture militaire puis un seul don du monde reste possible,
y compris un don vers son propriétaire initial.

| Cas | Résultat attendu |
| --- | --- |
| A possède P, B capture P puis l’offre à C au poids 17. | C est le seul détenteur des trésors de P au décompte. Les pièces restent sur P, sans modification du catalogue. |
| P abrite une flotte de B portant un trésor et ayant le même identifiant P que le monde. | Le don du monde ne donne pas la flotte ni ses pièces. B conserve ses 40 points de diamant à bord. |
| C reçoit les cinq statues et le petit diamant de P au dernier tour. | Dans la recette, l’Empereur C reçoit 5 points pour la statue royale, 10 pour le petit diamant et 500 de bonus final d’adjectif. L’Antiquaire B, détenteur intermédiaire, n’obtient aucun point de famille pour ce monde. |
| Publication, archives et rejeu | Avant publication, aucun résultat terminal n’est visible. Après réouverture et publication, seuls les résultats propres sont visibles, sans ordre adverse ni identité de trésor. Le dossier privé permet le rejeu sans SQLite. |

Les règles de production du don ne changent pas. Les flottes porteuses
et les objets restent immobiles dans ce profil. Le don d’une flotte
porteuse, l’émigration et la neutralisation d’un monde porteur restent
hors tranche. Le profil `tresors-capture-monde/1` conserve son refus
d’un don qui changerait le détenteur d’un monde porteur après capture.
Voir [la recette durable](../../tests/test_world_gift_treasures_pilot.py)
et [les gardes du poids 17](../../tests/test_treasure_world_gift_guards.py).
Aucun nouveau formulaire, déploiement ni ouverture de partie réelle.


## T09c.9 — Déchargement de trésor au poids 10

[R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) § V.3,
pp. 24–25, atteste l’encombrement nul et l’ordre `T_t M`. Le propriétaire
de la flotte largue la pièce sur le monde où elle se trouve au début
du tour, sans obligation de posséder le monde. Le chapitre VIII.1,
p. 46, place ce déchargement au poids 10, avant les transferts et les
chargements.

Le profil terminal `tresors-dechargement/1` hérite de
`tresors-cadeau-monde/1` et ajoute l’ordre structuré `decharger_tresor`
désignant la pièce. Il couvre les mondes ordinaires, possédés,
adverses ou neutres. Chaque largage conserve l’identité et les
caractéristiques de la pièce, ne modifie que son support et ne
touche pas à la cargaison de matières premières. Une flotte vide
peut avoir transporté la pièce. La famille, le musée, la collection
et le score utilisent la détention effective au décompte.

| Cas | Oracle |
| --- | --- |
| La flotte de B largue un petit diamant sur le monde P d’A. | Au poids 10 la pièce est posée sur P. Au décompte, A obtient les 10 points et B ne compte plus ce diamant. |
| B dépose deux ordres pour la même pièce. | Le dépôt entier est rejeté. Aucun ordre adverse ne peut réserver ou déplacer la pièce. |
| Une pièce est inexistante, non détenue ou non transportée sur une flotte du joueur. | Le même diagnostic de dépôt ne confirme aucune information adverse. L’aperçu ne lit pas l’inventaire privé et aucun formulaire n’est ajouté. |
| Le résultat conservé présente le bon catalogue avec un mauvais support. | Le point de reprise refuse le transfert non attesté. Le prochain tour doit reprendre exactement la position et le porteur issus du résultat précédent. |

L’amorce reste privée. Le déchargement réussi est conservé avec ses
entrées dans le dossier interne de rejeu. Le rapport ne révèle pas
l’identifiant de la pièce et ne publie que les résultats du joueur
et ses agrégats de score. Les gardes des flottes porteuses initiales
restent conservatrices, même après largage. Les mondes déjà porteurs
restent eux aussi soumis aux limites des profils précédents. Les
profils antérieurs gardent leur égalité d’inventaire en reprise.
Le chargement au poids 12, les transferts de trésors entre flottes,
le transport en mouvement, les formulaires, la partie réelle et le
déploiement ne sont pas dans cette tranche.

Voir [la recette du dépôt, du score et de la reprise](../../tests/test_treasure_unload_pilot.py).


## T09c.10 — Transferts sans restriction de classe

[R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) § V.3,
pp. 24–25, atteste `T_t F_f`, l’encombrement nul, la coprésence
et l’ordre du propriétaire de l’objet. Ses restrictions liées à
l’Antiquaire sont remplacées par la [décision D26](../decisions/README.md),
pas présentées comme la règle historique. R02 § VIII.1, p. 46,
place le chargement au poids 12, après le largage et les transferts
de vaisseaux.

Le profil terminal optionnel `tresors-transferts/1` hérite de
`tresors-dechargement/1`. L’ordre structuré `charger_tresor` désigne
la pièce et la flotte de destination. Le donneur peut charger depuis
un monde ou une flotte dont il détient le trésor. La flotte de
destination doit appartenir à un joueur et être sur le même monde,
indépendamment des classes. Une flotte qui reçoit une pièce reste
soumise aux garde-fous statiques à partir du chargement. Les
barèmes et le nombre d’objets du catalogue restent inchangés.

| Cas | Résultat attendu |
| --- | --- |
| A largue sur le monde de B au poids 10. B propose la pièce à une flotte de C sur ce monde. | Après le poids 10, B détient la pièce. Au poids 12, B peut la transférer à C, même si C n’est pas Antiquaire. Seul C obtient les points au décompte. |
| A essaie de charger après avoir perdu la pièce. C essaie de la retransférer au même poids. | Les deux ordres sont sans effet. Les chargements sont évalués sur le même état d’entrée au poids 12, sans reprise du transfert à l’intérieur de cette phase. |
| Objet inconnu ou non détenu, orbite différente ou flotte non disponible. | L’ordre ne déplace rien et l’issue interne est uniforme. Les doublons d’un même donneur pour la même pièce ne réservent pas la pièce au détriment de son détenteur légitime. |
| Dépôt, publication et reprise | La flotte cible doit figurer dans le dernier rapport du joueur. Le dépôt et l’aperçu ne vérifient pas la détention future et ne sondent pas l’inventaire caché. Le point de reprise reconstruit le déchargement au poids 10 et le plan du poids 12, sans relancer un tour. |

Les gardes sur les mouvements et le don d’une flotte porteuse restent en
place. Les pièces ne sont pas publiées dans le rapport. Aucun formulaire
ni lancement réel n’est ajouté. Voir [les oracles moteur](../../tests/test_treasure_transfer_turn.py)
et [la recette durable](../../tests/test_treasure_transfer_pilot.py).


## T09c.11 — Saut direct d’une flotte porteuse

[R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) § V.3,
p. 24, définit les trésors comme des cargaisons sans encombrement.
Le § V.5, pp. 25–26, exige une flotte non vide et une liaison
pour sauter. Le § VIII.1, pp. 46–47, place le chargement au poids 12
et le déplacement, après les tirs, au poids 14.

Le profil terminal optionnel `tresors-trajet-direct/1` hérite de
`tresors-transferts/1`. Une flotte porteuse à l’ouverture ou
receveuse au poids 12 peut utiliser l’ordre existant de déplacement
direct sur une liaison entre deux mondes ordinaires. Seule son orbite
change à l’exécution du saut. La pièce reste sur la même flotte,
sans effet sur la capacité, les coques ni le propriétaire. Le saut
n’est pas un ordre de transfert de trésor ni une nouvelle forme
historique.

| Cas | Oracle |
| --- | --- |
| C reçoit un diamant sur sa flotte FC au poids 12 et saute de N vers P au poids 14. | Le support de la pièce est FC avant et après le saut. Le décompte du tour donne les points à C. |
| C largue avant de sauter au même tour. | Le trésor reste sur le monde de départ. Le saut n’emmène que les pièces effectivement à bord. |
| Reprise et tour suivant | Une reprise conserve le dernier porteur et son orbite d’arrivée. Replacer FC en orbite de N dans l’ouverture suivante est refusé. Au tour suivant, un largage à P utilise cette nouvelle orbite initiale. |
| Mouvement non exécuté ou hors domaine | Le cas non exécuté ne change pas l’orbite autorisée. Les routes multi-sauts et les trous noirs d’une flotte porteuse restent hors tranche. Une flotte vidée n’obtient pas de mouvement grâce à ses trésors. |

Le profil ne rend pas les changements de coques, de propriétaire ou
les pertes de flottes porteuses calculables au-delà des gardes
existantes. Aucun changement de projection n’est ajouté : seul
le déplacement habituel apparaît selon les droits publiés, sans
inventaire adverse ni confirmation de trésor. Les profils précédents
gardent leur refus du déplacement d’une flotte porteuse. Voir
[les tests moteur](../../tests/test_treasure_fleet_move_turn.py) et
[la recette durable](../../tests/test_treasure_fleet_move_pilot.py).
Aucun déploiement ni partie réelle.


## T09c.12 — Trésors d’une flotte donnée

[R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) § VII.3.6,
pp. 43–44, prévoit qu’une flotte donnée est mise en paix et que ce
qu’elle transporte, trésors compris, est donné avec elle. Le § VIII.1,
p. 47, place le don au poids 17, après la capture, le pillage et le
piratage. Le destinataire doit être connu de nom dans le rapport
précédent du donneur.

Le profil optionnel `tresors-cadeau-flotte/1` hérite de
`tresors-trajet-direct/1`. Seul un don exécuté par le résolveur du
poids 17 transmet la détention des pièces à bord. L’identifiant de
la flotte, son orbite et ses coques ne changent pas. Il n’y a ni
nouvel ordre, ni transfert séparé de l’inventaire. L’excédent de
matières premières peut être perdu selon D19, indépendamment des
trésors qui n’occupent pas de place.

| Cas | Oracle |
| --- | --- |
| Une flotte reçoit un diamant au poids 12, puis son propriétaire l’offre au poids 17. | Le diamant reste sur la même flotte. Le bénéficiaire, quelle que soit sa classe, est le seul à obtenir les points de ce diamant. |
| Un ordre de don est refusé ou la flotte est également destinée à se déplacer. | Aucun don n’est appliqué dans le premier cas. Le dépôt conflictuel est rejeté dans le second selon l’exclusivité existante. |
| Le tour suivant reprend le résultat. | Le nouveau propriétaire peut larguer la pièce. Un nouvel état qui restaurerait l’ancien propriétaire est refusé. Les archives restent privées et le rejeu conserve le résultat. |

Le don d’un monde ne concerne que les pièces à sa surface, même s’il
existe une flotte portant le même identifiant. Les profils précédents
conservent leurs gardes. Ce lot ne raccorde ni la capture ou le
piratage de flottes porteuses, ni la saisie web de l’inventaire.
Voir [les tests moteur](../../tests/test_treasure_fleet_gift_turn.py)
et [la recette durable](../../tests/test_treasure_fleet_gift_pilot.py).


## T09c.13 — Trésors d’une flotte vidée au combat

La [décision D27](../decisions/README.md) complète R02 § III.4, V.3, VII.1.6
et VII.4. Dans le profil optionnel `tresors-flotte-videe/1`, héritier
de `tresors-cadeau-flotte/1`, les tirs orbitaux du poids 14 peuvent
détruire tous les vaisseaux d’une flotte porteuse. Les trésors restent
à bord de la même enveloppe. Celle-ci ne fait pas le saut direct
qu’elle avait éventuellement ordonné. L’attribution de l’enveloppe
reste celle de D15.

| Cas | Oracle |
| --- | --- |
| Les tirs du poids 14 vident une flotte qui tentait un saut direct. | Aucun saut. La flotte conserve son identifiant et l’orbite d’origine. Les pièces restent à bord et ne sont pas affectées par la perte des matières premières. |
| La flotte vidée est capturée. | Le camp retenu par D15 détient toutes les pièces au décompte. Le tireur ne gagne pas de point par le seul fait d’avoir tiré. |
| La flotte vidée devient neutre. | Le catalogue et le support restent inchangés. Aucun joueur ne reçoit les points des pièces restées sur cette flotte neutre. |
| Réouverture et rejeu. | L’ouverture reprend l’enveloppe et son détenteur depuis le dernier résultat. Le nouveau propriétaire peut larguer la pièce depuis l’orbite réelle au tour suivant. |

Ce lot ne modifie ni les profils précédents ni les projections.
Les pertes partielles, les routes avec embuscade, les trous noirs
et le piratage d’une flotte porteuse ne sont pas raccordés ici.
L’attribution couverte est celle de l’enveloppe vidée par les tirs
de ce tour. Elle n’étend pas la capture des flottes déjà vides à
l’ouverture.
Voir [les tests moteur](../../tests/test_treasure_fleet_depletion_turn.py)
et [la recette durable](../../tests/test_treasure_fleet_depletion_pilot.py).


## T09c.14 — Récupérer les trésors d’une flotte déjà vide

Le [règlement 2002 R02](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
autorise le portage sur flotte vide (§ V.3, p. 24) et réévalue
l’attribution de ces flottes à chaque tour (§ VII.4, p. 44).
La [FAQ R-L01](https://nebula.ludimail.net/FAQ.html) illustre la
prise d’une enveloppe après disparition du camp adverse.
Les décisions [D15 et D27](../decisions/README.md) fixent l’attribution,
la posture et la conservation des trésors.

Le profil optionnel `tresors-capture-flotte-vide/1` hérite de
`tresors-flotte-videe/1`. Il autorise l’attribution D15 d’une
flotte porteuse qui était déjà vide à l’entrée des tirs orbitaux.
Le même identifiant, la même orbite et les mêmes coques nulles
sont conservés. Cette attribution ne nécessite aucun ordre de
prise de trésor. Elle peut concerner une enveloppe neutre déjà
présente à l’ouverture ou une flotte vide chargée au poids 12.

| Cas | Oracle |
| --- | --- |
| Des tirs vident une flotte au tour 4 et aucun camp en guerre ne la prend. | La flotte devient neutre. Les trésors ne quittent pas son bord et ne rapportent aucun point ce tour. |
| Au tour 5, un joueur devient le seul camp en guerre à la même orbite. | Il prend l’enveloppe et ses trésors selon D15. Si le monde est inhabité, il reste neutre. |
| Aucun camp, ou plusieurs camps en guerre, à la capture. | L’enveloppe reste ou devient neutre. Les trésors restent au même support et dans le catalogue initial. |
| Reprise au tour suivant. | Elle restitue la neutralité et le support du tour 4. Un état qui s’attribue la flotte avant le tour 5 est refusé. |

Ni le transfert de coques d’une flotte déjà porteuse au poids 11,
ni les pertes partielles, les embuscades, les trous noirs et le
piratage ne sont élargis. Rien ne change pour les rapports joueurs
et les profils précédents. Voir [les oracles moteur](../../tests/test_treasure_empty_fleet_capture_turn.py)
et [la recette de récupération sur deux tours](../../tests/test_treasure_empty_fleet_capture_pilot.py).


## T09d — Inventaire privé et ordres de trésor sur le web

Le profil optionnel `tresors-web/1` hérite de
`tresors-capture-flotte-vide/1`. Les calculs de détention et les
poids 10 et 12 sont inchangés. Le parcours suit la
[maquette validée des trésors](maquette-tresors.md) et la
[page Ordres déjà validée](maquette-ordres-diplomatiques.md).

- La fiche de monde lit le rapport authentifié. Elle liste toutes
  les pièces propres au sol et toutes celles à bord, par flotte.
  Le musée appartient au monde, pas à la flotte. Le rapport archivé
  conserve ses données, sans action d’ordre.
- La création d’ordres propose une pièce de ce rapport. Les
  destinataires sont les flottes publiées de joueurs à la même
  orbite, hors flotte porteuse de départ. L’écran ne montre ni
  inventaire ni occupation de capacité adverse. Un ordre peut
  encore échouer au poids prévu selon la détention réelle.
- Le brouillon est sous les formulaires. La vue intégrale présente
  tous les groupes et seule cette vue permet de vérifier l’envoi.
  Une fiche ou une vue locale ne produit aucune preuve de vue
  intégrale. La confirmation porte sur la même révision de tous
  les ordres. Une liste intégrale vide accepte un dépôt vide
  explicite.
- À la création d’une partie de ce profil par l’orchestrateur,
  l’amorce privée est dérivée de l’instantané initial avant
  enregistrement. Les publications suivantes dérivent exclusivement
  du résultat officiel. La reprise contrôle exactement chaque
  inventaire et musée contre sa source. Elle n’ajoute aucun champ
  aux anciens rapports.

Les tests [de publication et de dépôt](../../tests/test_own_treasure_publication.py)
et [du parcours web](../../tests/test_treasure_web_pilot.py) couvrent
le transfert entre classes, les deux poids sur une même pièce,
le refus d’un identifiant caché ou absent, le musée, la publication
et les preuves d’envoi. Aucun changement de barème, de règle de
capture ou de périmètre des profils précédents.

## T09e — Recette navigateur des trésors

La [recette Chromium](recette-navigateur-multirole.md#recette-navigateur-des-trésors)
rejoue T09d dans un navigateur réel avec deux joueurs fictifs.
Elle vérifie en particulier l’inventaire intégral sur petit écran,
la préparation et l’envoi du brouillon complet, puis les deux
rapports après résolution et publication séparées. Elle ne modifie
aucun profil de jeu ni écran.

## T09f — Placement privé au lancement

Le catalogue est fourni explicitement, sans position. Le
[règlement de 2002, § III.6, p. 11–13](https://nebula.ludimail.net/regles/Regles_Nebula.pdf)
distingue pièces ordinaires et spéciales. La [FAQ U-2 à U-4](https://nebula.ludimail.net/FAQ.html)
cite une quantité variable selon la partie et décrit pour Jarnac un
placement aléatoire entre mondes et flottes, avec un monde de départ
éligible. Le lot n’instaure ni nombre automatique ni sélection dans
le catalogue théorique. La Chose reste exclue suivant D03.

Le placement `placement-tresors/1` donne à chaque pièce la même
chance d’être au sol ou à bord. Dans chaque famille, le support est
tiré uniformément. Cela est une convention d’implémentation, pas
une affirmation sur le générateur historique. Les mondes ordinaires,
leurs flottes même vides et les supports neutres peuvent recevoir
plusieurs pièces. Les trous noirs sont exclus. Sur une même partie
avec les mêmes supports et la même graine privée, les mêmes
identifiants donnent le même placement, indépendamment de l’ordre
des entrées.

### Provisionnement interne

Passer à `provision_pilot` un plan `treasure_setup` construit côté
opérateur à partir d’un dossier de départ déjà gelé. Par exemple,
pour une partie de recette et un catalogue de deux pièces :

```python
from secrets import token_hex
from nebula.coloniser import TREASURE_WEB_PROFILE
from nebula.local_pilot import provision_pilot
from nebula.treasure_scores import SpecialTreasure
from nebula.treasure_setup import OrdinaryTreasureSpec, SpecialTreasureSpec, TreasureSetup

plan = TreasureSetup(
    catalogue=(
        OrdinaryTreasureSpec("t-01", "couronne", "royal"),
        SpecialTreasureSpec("t-02", SpecialTreasure.SMALL_DIAMOND),
    ),
    seed=token_hex(32),
)
with provision_pilot(path, start, TREASURE_WEB_PROFILE, deadline, revision,
                     clock=clock, treasure_setup=plan) as game:
    report = game.report(account, 0)
```

Utiliser une graine privée générée indépendamment de la carte.
Ne pas la transmettre aux joueurs ni la dériver du réglage
public de la carte. Pour auditer ultérieurement le placement,
conserver le plan et sa version séparément, côté opérateur.
La base de partie ne contient que le résultat matérialisé.
Le tour zéro ne publie pour chacun que ses propres pièces.
Les reprises et les tours suivants reprennent l’inventaire
figé sans relancer le placement.

Cette entrée est réservée aux profils qui gèrent l’attribution
d’une enveloppe déjà vide. Une flotte porteuse, vide au départ,
peut en effet devenir neutre au premier tour sans perdre ses
trésors. L’entrée historique `treasures=` reste disponible pour
un inventaire déjà placé, mais ne se combine pas avec
`treasure_setup=`. Un plan vide est explicite et n’ajoute
aucune pièce.

La [recette de placement](../../tests/test_treasure_setup.py) fixe
des sorties reproductibles et des refus. La
[recette de provisionnement](../../tests/test_treasure_provisioning.py)
couvre la publication privée du tour zéro, la reprise sans graine
et la conservation des pièces sur une flotte devenue neutre.
Le lot ne crée pas de nouvel écran et ne lance pas de partie réelle.

## T09g — Charger un plan dans le lanceur de recette

Le [lanceur local multirôle](recette-navigateur-multirole.md#lancer-la-recette-multirôle-avec-un-plan-de-trésors)
raccorde T09f au parcours depuis l’inscription jusqu’au gel.
L’opérateur indique `--profil tresors --plan-tresors <chemin>`.
Le plan est validé en mémoire avant l’écoute locale. Il n’est
ni transmis à l’interface, ni relu après le lancement. Le
tout premier placement se fait sur le dossier gelé au moment
de `lancer`. Les profils de recette précédents restent inchangés.

## T09h — Recetter le lancement avec plan dans Chromium

La [recette multirôle](recette-navigateur-multirole.md#lancer-la-recette-multirôle-avec-un-plan-de-trésors)
vérifie le vrai lanceur, de l’inscription au gel, puis au placement
initial et à la reprise SQLite. Le catalogue de recette distingue
les deux inventaires propres et une pièce neutre sur une fiche
autorisée. Le plan temporaire est supprimé avant le gel.
Le brouillon repris ne produit pas de reçu avant confirmation.
Au premier tour, le déchargement autorisé est publié sans modifier
l’inventaire archivé du tour zéro.
Ce parcours complète T09e, qui vérifie le transfert et sa
publication à partir d’une partie déjà préparée.

## T09i — Recetter la finale privée du profil web

La [recette de finale](../../tests/test_terminal_treasure_web_pilot.py)
relie le dépôt web d’un transfert entre deux classes, la résolution
du dernier tour et l’archive privée de `tresors-web/1`. Elle applique
le transfert D26 au poids 12 avant le décompte, le musée D23 selon
les seules pièces restées au sol et la collection D24 selon le
catalogue initial. Les règles et les barèmes restent ceux de la
[référence 2002 v1.0](../regles/reference-jeu-2002.md) et des
[décisions approuvées](../decisions/README.md).

Dans ce scénario, le don de la couronne royale fait passer le monde
de l’Antiquaire de douze à onze pièces au sol. L’Empereur complète
ses deux catégories et reçoit deux primes de 500 points (D22).
Le rapport final attend 1 171 points pour l’Empereur (1er) et 505
pour l’Antiquaire (2e). Son musée ne rapporte ni points récurrents
ni prime finale au dernier tour. Les 100 points du tour précédent
restent acquis.

La résolution n’ouvre aucun accès au rapport final. Après
réouverture du fichier SQLite, la publication donne à chacun son
propre rapport et son propre classement, sans modifier le rapport
précédent ni rendre un ordre possible depuis l’archive. Le dossier
privé se rejoue sans le fichier de partie. Cette vérification suit
le transport WSGI, sans ajouter de scénario Chromium ni qualifier
la finale complète de toutes les classes.

## T09j — Parcourir la finale dans Chromium

La [recette navigateur](recette-navigateur-multirole.md#finale-privée-des-trésors)
reprend les mêmes oracles que T09i. Elle vérifie la confirmation
du dépôt depuis la page Ordres, la fermeture des accès jusqu’à
publication même après réouverture de SQLite, puis les trois
archives privées et le refus du compte non inscrit. L’archive
permet de relire les rapports sans réactiver les ordres. Aucun
écran, barème ni profil ne change.
