# T09t — Garder la mémoire des découvertes de l’Explorateur

Le [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VI.6 pp. 32–33, distingue la première localisation d’un monde
sur le compte rendu et la première observation en présence de
vaisseaux. Le moteur de calcul garde ces deux historiques
séparément. Une entrée mémorisée ne rapporte pas une seconde
fois si elle disparaît du rapport puis réapparaît.

Le calcul reçoit les mondes dont la mention est déjà autorisée
dans le rapport du joueur. Il ne crée aucune nouvelle vue.
Une première localisation vaut 20 points. Pour l’observation,
il faut au bilan final au moins un VC ou VT du joueur, ou un
VI ou VP sur un monde qu’il possède. Une flotte vide, un simple
passage, un sondage seul et un trou noir ne sont pas des
présences recevables.

Le barème individuel est 40 moins 10 par unité déjà comptée.
La [note publique des règles de septembre 1999](https://nebula.ludimail.net/regles/new_regles.html)
précise le plancher de zéro et explique que le compteur intègre
les premières observations gratuites et les mises en valeur.
La [recette](../../tests/regles/test_exploration_discovery.py) fixe le
barème, les distinctions de présence, les répétitions et les
faits nécessaires au calcul.

Cette brique ne publie aucun score et n’admet pas la classe
dans une partie jouable. La sélection des mentions qui ouvrent
des points, l’amorce du tour zéro, le potentiel des mondes de
départ et la MEVA restent distincts du calcul individuel.

## T09u — Compter les observations simultanées

Avec [D30](../decisions/explorateur.md#nbl-d30--même-compteur-pour-les-premières-observations-simultanées-acceptée-le-8-décembre-2026),
le calcul de fin de tour reçoit les premières observations déjà
filtrées et le compteur de chaque monde à cet instant. Il garantit
le même barème à tous les joueurs qui découvrent le même monde
par présence ce tour. À compteur zéro, deux observateurs marquent
40 points chacun et le résultat ajoute deux observations.

La [recette](../../tests/regles/test_exploration_simultanee.py) couvre aussi
les compteurs différents d’un monde à l’autre, le plancher zéro
et l’invariance à l’ordre des joueurs. Le calcul renvoie les
points et les incréments séparément, sans ouvrir un profil,
modifier des compteurs historiques ni décider du plafond de la MEVA.

## T09v — Préparer le bilan privé de découverte

`settle_exploration` assemble les premières localisations (R02 § VI.6,
pp. 32–33) et les observations simultanées (D30). Il reçoit, pour
chaque Explorateur, la mémoire privée, les mentions déjà autorisées et
les présences finales éligibles. Les compteurs fournis sont ceux établis
après les MEVA et avant les observations (R02 § VIII.1, p. 47).
Les points de localisation et d’observation restent séparés.

Si deux Explorateurs observent le même monde à compteur zéro, ils
marquent chacun 40 points d’observation. Celui qui le connaissait
déjà ne gagne pas à nouveau les 20 points de localisation. Le prochain
compteur vaut 2. Une première observation sans points incrémente
quand même le compteur. Une mention sans présence n’en a pas besoin.

Le résultat ordonne les joueurs et les compteurs par identifiant
pour le rejeu. Il ne modifie ni les entrées ni une archive. Il ne
sélectionne pas les mentions, ne publie aucune information et
n’active ni tour zéro, ni MEVA, ni potentiel de départ, ni nouveau
profil jouable. Voir les [tests du bilan](../../tests/regles/test_exploration_turn.py).

## T09w — Prendre les présences dans l’état final commun

`settle_exploration_from_final_state` dérive les présences du seul
état final fourni, après les changements de propriétaire et de
support (R02 § VI.6.1, p. 33 et § VIII.1, p. 47). Dans un monde
ordinaire, un VC ou VT propre en orbite suffit, ou un VI ou VP
sur un monde possédé à cette étape. Les flottes vides, un autre
propriétaire et les trous noirs ne donnent pas de présence.
Plusieurs vaisseaux du même joueur au même monde ne comptent
qu’une fois.

L’appelant fournit seulement la mémoire privée et les mentions
déjà autorisées pour les Explorateurs concernés. Si une présence
finale manque dans ces mentions, le bilan est refusé sans ajouter
de monde. Une mention d’ancien transit, de sondage ou d’un trou
noir n’est donc jamais transformée en présence. Le calcul réutilise
le bilan T09v et son D30. Il ne traite ni le PE, ni la MEVA,
ni le tour zéro, ne produit aucun rapport public et n’active
pas de profil jouable.

La [recette](../../tests/regles/test_exploration_turn.py) vérifie 40 points
d’observation pour deux Explorateurs présents au même monde à
compteur zéro, sans attribuer les présences d’un tiers et sans
effet de l’ordre des entrées.

## T09z-a — Partager les mentions du rapport

R02 § VI.6.1 p. 33 rattache la localisation à ce que le joueur voit
sur son compte rendu. `report_mentions` donne, pour un joueur et un
résultat, les mondes décrits sur leur propre ligne, les trous noirs
identifiés par sondage ou traversée et les mondes seulement signalés
(voisins et sorties privées). `project_report` construit le rapport
à partir de cette même fonction, sans changer aucun rapport existant.
Le moteur pourra donc calculer les points avant la projection sans
dupliquer la règle de visibilité.

La nature d’un voisin trou noir indiquée à l’Explorateur (T09s) reste
un signalement. La fonction ne lit ni la connaissance précédente ni la
classe, et un monde caché modifié ne change pas les mentions.

Le choix des mentions qui rapportent 20 points n’est pas tranché :
un voisin signalé par son seul numéro vaut-il une localisation ? Ce
lot ne compte aucun point et fonctionne sous les deux lectures. La
[recette](../../tests/regles/test_report_mentions.py) vérifie, sur huit
scénarios réels, que les entrées du rapport sont exactement les
souvenirs précédents plus ces mentions.

## T09z — Profil `explorateur-decouvertes/1`

Ce profil optatif admet l’Explorateur avec les trajets ordinaires.
Sources : R02 § VI.6 et VI.6.1 pp. 32–33, § VIII.1 p. 47,
[D30, D32 à D34 et D36](../decisions/README.md). L’instantané porte un registre
privé `ExplorationLedger` :

- la mémoire de chaque Explorateur ;
- le compteur brut E de chaque monde ordinaire ;
- le PE et le titulaire initial de chaque départ.

À la mise au point, le moteur calcule les mentions de chaque
Explorateur avec `report_mentions`, celles que son rapport publiera.
Il compte ensuite trois motifs de son score privé : 20 points par
nouvelle localisation (D36), les premières observations selon D30
et le PE des départs adverses (D32, D34). Le résultat porte le
registre suivant. Un tour de ce profil ne s’ouvre pas sans registre,
et le tour suivant doit reprendre celui du résultat à l’identique,
sinon l’ouverture est refusée. Le point de reprise SQLite le
conserve.

Exemple de la [recette](../../tests/regles/test_explorer_discovery_turn.py).
A part de son départ et arrive sur W1, inconnu, qui a pour voisins
W2 et le trou noir H. A marque 40 points de localisation (W2 et H)
et 40 points d’observation. C arrive sur le départ de B, qu’il avait
déjà localisé. Il marque 40 points d’observation et 300 des
400 PE. Le départ garde 100 PE. Ni le registre, ni les compteurs,
ni le PE n’apparaissent dans un rapport. Le rapport privé n’ajoute
que les trois motifs de score de l’Explorateur.

Restent hors de ce profil :

- la MEVA, ajoutée par le profil `explorateur-meva/1` (T09z-c) ;
- l’indicateur public E = x/8, publié par ce même profil (T09z-d) ;
- la perte d’un point par population détruite ;
- les combinaisons avec les autres profils.

Les niveaux maximaux d’ATT et de DEF de l’Explorateur (9 et 9,
R02 § IV.3.2–3 pp. 16–17) sont ajoutés pour la validation des joueurs.

## T09z-b — Amorcer le registre au lancement (D33)

`provision_pilot` crée le registre du tour 1 pour le profil
`explorateur-decouvertes/1` avec `seed_exploration_ledger`. Chaque
Explorateur mémorise comme localisés les mondes de son rapport du
tour zéro (départ, voisins signalés, trous noirs voisins identifiés).
Son départ, même sans flotte, et les mondes où il a déjà une présence
recevable sont mémorisés comme observés : le départ ne rapportera
jamais de points d’observation. Aucun point n’est compté, tous les
compteurs E valent 0 et le PE de chaque départ vaut 0. Le titulaire
initial de chaque départ est son propriétaire dans le dossier de création.

Au tour 1, un Explorateur resté sur son départ ne marque rien et
chaque départ reçoit son premier crédit de 100 PE. Celui qui gagne
un voisin marque 40 points d’observation, plus 20 par voisin de ce
monde absent de son rapport du tour zéro. La
[recette](../../tests/creation/test_explorer_turn_zero.py) part d’une galaxie
générée et d’un dossier figé à trois joueurs.

## T09z-c — Profil `explorateur-meva/1` : ordre MEVA et effet population

Ce profil reprend `explorateur-decouvertes/1` et ajoute l’ordre
`MEVA` (« Mettre en valeur le monde »), code historique
`F_f E x VC P` ou `CM`, non exclusif, au poids 12. Sources : R02
§ VI.6 p. 32 (20 points par MEVA), § VI.6.2 pp. 33–35, § III.1.5 p. 7,
§ VIII.1 p. 47, [D05, D31, D35 et D40](../decisions/README.md) et la
[brique de partage](meva-partage.md).

- **Saisie.** Le dépôt refuse l’ordre d’un joueur d’une autre classe
  (`meva_reservee_a_l_explorateur`), d’une flotte inconnue ou en orbite
  d’un trou noir. L’aperçu indique que les VC et les places se
  vérifient au poids 12, sans réserver de place. Il avertit
  (`vc_meva_au_dela_des_vc_connus`) quand une flotte engage plus de VC
  qu’elle n’en a selon le rapport, ses constructions, sondages et
  transferts de VC prévus.
- **Poids 12.** Les VC sont comptés après sondages, constructions et
  transferts. Les MEVA d’une flotte s’exécutent dans l’ordre de saisie
  ([D40](../decisions/README.md)) : un ordre qui dépasse les VC restants est
  refusé sans perte (`vc_meva_insuffisants_au_poids_12`). Les VC des
  ordres admis sont retirés, puis chaque monde est réglé par
  `settle_meva_from_exploration_count` : places `max(0, 8 − E)`,
  20 points par place partagés selon D05, D35 au-delà des places.
  E augmente du nombre de MEVA effectives, avant les observations.
- **Effet population.** Chaque effet P ajoute 5 au maximum de
  population du monde et 2,5 % à son taux de croissance, de façon
  permanente et quel que soit le propriétaire. La croissance de la mise
  au point, qui suit le poids 12, applique la règle de III.1.5 au taux
  majoré : avec 3 VC, 63 populations donnent 11 de plus et 2,5 % de
  chances d’en avoir 12. Le calcul se fait en quarantièmes
  (`croissance_meva`, borne 40). Un monde sans MEVA garde le tirage
  historique sur 10.
- **Score.** Chaque Explorateur reçoit le motif « Mises en valeur »,
  y compris à 0.
- **Registre.** `MevaLedger` ajoute à `ExplorationLedger` le nombre de
  VC P déjà appliqués par monde (`growth`, entre 1 et 8). Le point de
  reprise le conserve et le contrôle, et le registre d’un ancien profil
  se relit sans changement.

Exemple de la [recette](../../tests/regles/test_explorer_meva_turn.py). A
sacrifie 2 VC P sur W1, à 10 populations pour un maximum de 10 et
E = 0. Il perd 2 VC et marque 40 points. W1 passe à un maximum de 20
et à 15 % de croissance : 1 population de plus, et une seconde avec
un tirage inférieur à 20 sur 40. E vaut 2 au sortir du poids 12. C,
qui observe W1 pour la première fois, marque 40 − 20 = 20 points.

Restent hors de ce profil :

- l’effet capacité minière, refusé au dépôt et à l’ouverture
  (`meva_capacite_miniere_hors_tranche`). Il suppose les compteurs de
  possession que ce profil ne gère pas. Le profil distinct
  `explorateur-meva-mines/1` l’ajoute ([T09z-e](#t09z-e--effet-capacité-minière)) ;
- la perte d’un point par population détruite ;
- une flotte chargée de MP : retirer ses VC peut laisser une cargaison
  sans place (`cargaison_et_meva_hors_tranche`). Ce profil ne charge
  pas de MP et ses flottes de départ n’en portent pas.

## T09z-d — Indicateur public et formulaire

Sources : R02 § VI.6.2 p. 33 (indicateur `E = 3/8` « visible par
tous »), [D31, D35 et D39](../decisions/README.md) et la
[maquette MEVA validée](maquette-meva.md). Ces écrans ne concernent que
le profil `explorateur-meva/1`.

- **Indicateur.** Le rapport de chaque joueur, quelle que soit sa
  classe, joint `MevaWorldDetails.meva_count` aux détails de tout monde
  ordinaire décrit ce tour. C’est la valeur brute de E après les MEVA
  du poids 12 et les observations de la mise au point, même au-delà
  de 8 (D39). Le rapport du tour zéro publie E = 0 sur les mondes vus
  en détail. Un souvenir plus ancien reste tel qu’il a été publié. Rien
  d’autre ne sort du registre privé : ni mémoire, ni départs, ni PE, ni
  croissance. Les autres profils gardent des rapports identiques et les
  anciens points de reprise se relisent sans changement. Ce profil n’a
  ni mine possédée ni industrie détaillée, donc seuls les détails
  ordinaires reçoivent l’indicateur.
- **Fiche.** La fiche du monde affiche « Mises en valeur E = x/8 » pour
  une observation du rapport courant et « E = x/8 au tour t » pour une
  observation ancienne.
- **Formulaire.** Sur la fiche d’un monde qui n’est pas un trou noir,
  l’Explorateur voit « Mettre en valeur » pour chaque flotte propre en
  orbite avec au moins un VC publié. La classe du joueur vient de son
  propre contexte de dépôt. Les autres classes ne voient pas le
  formulaire et le serveur refuse un envoi forgé. Les champs sont la
  flotte, les VC sacrifiés (de 1 aux VC publiés de la flotte, sans
  plafond aux places) et l’effet. Seul l’effet **Population** est
  proposé : la capacité minière reste refusée au dépôt
  (`meva_capacite_miniere_hors_tranche`). Le profil
  `explorateur-meva-mines/1` propose aussi **Capacité minière**
  ([T09z-e](#t09z-e--effet-capacité-minière)).
- **Places et avertissement.** Si le dernier rapport publie E pour ce
  monde, le formulaire rappelle les places restantes `max(0, 8 − E)`.
  Quand les VC dépassent ces places, le formulaire, la ligne du
  brouillon et l’aperçu affichent « Au-delà de N places, tous les VC
  engagés seront perdus (D35). » Ce n’est pas un refus. Pour la ligne
  et l’aperçu, on additionne les MEVA propres du brouillon sur ce monde.
  Sans indicateur à jour, aucune place n’est calculée et la fiche
  rappelle le dernier indicateur daté.
- **Brouillon.** L’ordre se range sous le monde de la flotte. L’aperçu
  le marque comme effet conditionnel au poids 12, sans réserver de
  place.

Exemple de la [recette](../../tests/ecrans/test_explorer_meva_screens.py). W1
est publié avec E = 6/8. A, Explorateur, prépare 3 VC de FA en
Population. Le formulaire et le brouillon annoncent 2 places et
l’avertissement D35. B, Empereur, ne voit que l’indicateur. Après
publication, A a perdu les 3 VC et marque 40 points. A et B voient
tous deux E = 8/8.

Limites : la croissance et le maximum de population majorés ne sont
pas présentés comme des effets de la MEVA, ni, avec T09z-e, l’avance
du compteur minier. L’avertissement ne tient
pas compte des MEVA d’autres Explorateurs, qui restent inconnues.

## T09z-e — Effet capacité minière

Le profil `explorateur-meva-mines/1` reprend `explorateur-meva/1`
(T09z-c et T09z-d) et ajoute l’effet **CM** (`F_f E x VC CM`) ainsi
que les mondes miniers possédés avec leur compteur de possession.
Sources : R02 § VI.6.2 pp. 33–35 (« avancera de trois tours par VC
sacrifié la prochaine augmentation de la capacité minière », exemples
M_50 et M_55), § III.1.6 p. 7 (sept tours, plafond 10, capacité nulle
sans compteur), [D08, D09, D35, D37, D41 à D44](../decisions/README.md).

- **Profil.** Les mines possédées suivent les conventions D08
  (naissances disponibles pour l’extraction), D09 (prise par
  émigration : compteur 1) et D13 (main-d’œuvre locale, voir
  [D13](extraction-mines.md#d13--main-dœuvre-locale-après-émigration)).
  Le profil ne passe ni par `mining_conventions_supported`, dont la
  chaîne activerait aussi les tirs concentrés, la capture, les
  industries et la logistique, ni par `mining_workforce_supported`,
  dont la chaîne activerait le nommage et les protections mixtes :
  `local_mining_workforce_supported` raccorde D13 seul. Il
  n’ajoute ni posture, ni cadeau de monde, ni autre ordre. Le dépôt,
  l’ouverture du moteur et le formulaire acceptent l’effet CM. Le
  profil `explorateur-meva/1` le refuse toujours.
- **Registre.** `MevaMinesLedger` ajoute à `MevaLedger` la liste triée
  `mining` des triplets (monde, propriétaire, avance) des mondes
  possédés ayant une avance. Le contrôle exige un monde ordinaire, le
  propriétaire courant du monde, une avance entière d’au moins 1, et
  moins de 7 sur une capacité nulle. Le lanceur l’amorce vide. Les
  anciens registres se relisent sans changement.
- **Poids 12.** Chaque effet CM tiré (D35) ajoute 3 à l’avance du
  propriétaire courant. Sur un monde neutre, l’avance est perdue, mais
  la MEVA compte dans E et rapporte ses points (D41). Sur un monde pris
  au poids 5 du même tour, l’avance profite au preneur : compteur 1
  (D09) plus 3 par effet, sans extraction, paliers appliqués dès ce
  tour ([D44](../decisions/README.md)).
- **Capacité positive (D37).** Le compteur effectif vaut possession +
  avance. À la mise au point, la possession augmente de 1 comme
  d’habitude et la capacité gagne un point par multiple de 7 franchi
  depuis l’ouverture, jusqu’à 10 ([D43](../decisions/README.md)). L’extraction utilise la capacité
  actualisée. Un monde sans avance garde le calcul historique.
- **Capacité nulle (M_55).** L’avance est le compteur. Il ne compte pas
  le tour de la MEVA, puis augmente de 1 à chaque mise au point
  suivante, plus 3 par nouvel effet. Au premier multiple de 7, la
  capacité devient 1 et le monde devient une mine de possession 0, avec
  une avance égale au compteur. Le compteur effectif reste donc
  continu.
- **Main-d’œuvre locale (D13).** Comme dans `mines-population-locale/1`,
  l’extraction emploie les habitants restés ou arrivés après le poids 5,
  naissances comprises, moins les travailleurs des constructions. Les
  industries actives du tour suivant sont les habitants restés libres,
  bornées par les industries et le stock final de MP. Elles limitent
  le budget de production du tour suivant (émigration, constructions).
  Une mine peu peuplée qui a des industries, une mine qui s’ouvre sur
  une capacité nulle ou une émigration depuis une mine ne font donc
  plus échouer le tour. Exemples : A0 (2 habitants, 2 industries,
  5 MP) reçoit 3 VC CM, s’ouvre et extrait 1 MP, puis n’a qu’une
  industrie active ; M1 (3 habitants, 2 industries) extrait 2 MP et
  garde une industrie active ; M1 (3 habitants) envoie 2 habitants
  vers W1 et le dernier extrait 1 MP.
- **Prise (D42).** Si le propriétaire change, l’avance disparaît et D09
  fixe le compteur du preneur. Sur une capacité nulle, le compteur
  disparaît.
- **Rapport.** Tout monde ordinaire décrit garde le seul indicateur
  E = x/8, mine possédée comprise. Ni le compteur de possession, ni
  l’avance, ni le registre ne sont publiés. Comme le prévoit D13, le
  propriétaire d’une mine reçoit en plus ses industries actives au
  prochain tour (`ActiveMevaMineDetails`), affichées dans son rapport :
  l’aperçu et le dépôt refusent (`budget_connu_insuffisant`) un lot que
  ce plafond ferait échouer à la résolution. Les points restent ceux de
  T09z-c (motif « Mises en valeur »).

Exemples de la [recette](../../tests/regles/test_explorer_meva_mines_turn.py) :

- D37 : M1, possédé depuis 5 tours, de capacité 2, reçoit 1 VC CM. La
  MEVA porte son compteur à 8, la mise au point à 9 : la capacité passe
  à 3 et M1 extrait 3 MP. La capacité 4 arrive cinq tours plus tard,
  au compteur 14. Avec 4 VC, les paliers 7 et 14 sont franchis au même
  tour (capacité 4). À la capacité 9, 3 VC donnent 10, plafond compris.
- M_55 : A0, de capacité nulle, reçoit 1 VC CM. Son compteur vaut 3
  au sortir du tour, puis 4, 5 et 6. Le quatrième tour suivant, il
  atteint 7 : la capacité passe à 1 et A0 extrait 1 MP.
- D41 : 1 VC CM sur W1 neutre rapporte 20 points et E = 1, sans avance.
  Maxtor prend W1 par émigration au tour suivant avec un compteur de 1.
- D35 : 2 VC CM et 1 VC P pour 2 places donnent, selon le tirage,
  2 effets CM (avance 6) ou 1 CM et 1 P.
- D44 : Maxtor prend W1 par émigration et A y sacrifie 2 VC CM au même
  tour. Le compteur de Maxtor vaut 1 + 6 = 7, la capacité passe à 3
  sans extraction ce tour, puis W1 extrait 3 MP au tour suivant.

Limites :

- La prise d’un monde possédé (D42 et D09) n’est pas atteignable dans
  ce profil : il n’a ni posture de guerre ni cadeau, et l’émigration ne
  prend que des mondes neutres. La recette force seulement un changement
  de propriétaire à l’étape de capture, sans marquer le monde comme pris
  au tour. Elle vérifie que ce changement efface l’avance, pas le
  compteur de 1 fixé par D09.
- Une avance sur un monde déjà à la capacité 10 est conservée au
  registre. Elle n’a aucun effet tant que le cadeau de monde (D38) n’est
  pas pris en charge.
- Le cadeau de monde après une MEVA CM (D38) n’est pas pris en charge,
  faute d’ordre de cadeau dans les profils de l’Explorateur.
- Le compteur de possession et son avance ne sont pas affichés, comme
  le prévoit la maquette validée pour une première version.
- Un dossier de départ dont un monde possédé a une capacité minière
  positive est refusé à l’amorce (`compteur_mine_requis`) : le compteur
  initial d’un départ n’est pas fixé.
