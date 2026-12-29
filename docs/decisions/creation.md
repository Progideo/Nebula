# Création d’une partie

Univers, départs, ressources, mode CRUEL, La Chose. [Toutes les décisions](README.md).

## NBL-D03 — La Chose est optionnelle (acceptée)

> **Complétée par NBL-D467** dans `complet/1`, le 26 décembre 2026.

L'arbitre ou l'administrateur choisit à la création si la Chose participe. Désactivée, elle n'est pas placée et n'agit pas. Aucune source ne décrit précisément son comportement. De futurs effets pourront être proposés et éventuellement inspirés de témoignages, sans être présentés comme des règles historiques. Une partie qui l'active doit pointer vers un comportement défini et versionné. Cette décision ne valide aucun effet particulier.

## NBL-D06 — Tour final à la demi-unité (acceptée le 7 décembre 2026)

> **Remplacée par NBL-D466** dans `complet/1`, le 26 décembre 2026.

Calculer la moyenne des durées des choix retenus. Conserver l'entier le plus
proche, et prendre le supérieur si la moyenne est exactement entre deux
entiers. Une moyenne de 12,5 donne le tour 13. Le calcul exact n'est pas
communiqué aux joueurs avant la fin de partie.

R02, §§ II et VIII, p. 5–6 et 48, prescrit le tour final secret et la
moyenne arrondie mais ne fixe pas le départage à la demi-unité. Ce point
est une convention du projet.

## NBL-D344 — Départ d'une partie à sept classes (acceptée le 24 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D402.**

- **Origine** : étape 2 du plan simplifié ; R02 § III.1 à III.6 (pp. 6 à 13). Choix du projet pour ce que R02 laisse à l'arbitre.
- **Partie** : 7 à 9 joueurs, chaque classe présente au moins une fois, 60 mondes dont 2 trous noirs, profil `complet/1`,
  sans arbitre. Le tour final est la moyenne arrondie des souhaits, entre 10 et 40 tours (NBL-D06).
- **Monde de départ** : l'exemple de R02 p. 9, soit 30 industries, 50 habitants sur 100, 1 VI et 1 VP. Le stock passe de 30 à
  60 MP et la petite mine (+2) disparaît : plusieurs ordres ne sont pas encore écrits sur une mine.
- **Autres mondes** : habitants, plafond, stock et mines variés ; industries et protections rares. Un monde sur trois environ
  porte une flotte neutre, armée une fois sur quatre.
- **Équité** : six sauts au moins entre deux départs et deux sorties par départ. De 40 cartes tirées, le lanceur garde celle où
  les richesses à moins de quatre sauts diffèrent le moins entre les joueurs.
- **Secret** : les numéros des mondes et des flottes sont tirés au sort, pour ne révéler ni trou noir, ni départ.
- **Trésors** : 31, soit trois par famille recherchée, trois maudits, deux diamants, deux mangeurs et trois tomes, posés par le
  placement `placement-tresors/1`.
- **Mesure** : 48 parties jouées au hasard jusqu'au dernier tour, aucune arrêtée. Un tour sur cinq a eu au moins un ordre sans
  effet, surtout des émigrations au-dessus du plafond d'une mine : premier cas à écrire à l'étape 4.
- **Tests** : `tests/site/test_service.py`, classe `LaunchTests`.

## NBL-D402 — Univers tiré au hasard sur le modèle des parties d'origine (acceptée le 24 décembre 2026)

> **Amendée par NBL-D466** dans `complet/1`, le 26 décembre 2026.

- **Origine** : demande du propriétaire, le 24 décembre 2026 : « créer tout l'univers de manière aléatoire », « avec des paramètres
  similaires aux parties de référence », jusqu'à 24 joueurs, en s'appuyant sur « les plans de tous les tours 0 des archives ».
- **Sources** : comportement observé au tour 0 de 18 parties de 1997 à 2003, de 20 à 32 joueurs. Aucun fichier, nom ni carte n'est repris.
- **Carte** : 21 mondes par joueur, 71 % des cases d'un tore, 3,4 liaisons par monde. Toutes les liaisons des 18 cartes suivent une
  ligne, une colonne ou une diagonale : le tirage aussi. Il met 0,85 trou noir par joueur.
- **Équité** : chaque départ a trois voisins, dix mondes à deux sauts au plus et, sauf impossibilité, dix-huit à trois sauts. Six sauts au
  moins séparent deux départs. De douze univers, le lanceur garde celui où les richesses proches diffèrent le moins.
- **Départs** : R02 § III.2 p. 9, soit 30 industries, 100 de plafond, 30 MP, mine de +2, 1 VI et 1 VP, avec 50 habitants. Ils sont tous
  convertis chez le Missionnaire. Le Robotron a 40 robots à la place. Les dix-huit parties ont ces départs.
- **Mondes neutres** : tous peuplés, plafond de 1 à 500 (114 en moyenne), 0 à 7 MP, mine de 0 à 9, 1 à 4 industries sur 29 % d'entre
  eux, VI et VP seulement là où il y a des industries. Flottes neutres vides, 0,9 par monde.
- **Trésors** : à partir de 20 joueurs, 199 : quatorze noms, treize adjectifs, quatre diamants, quatre mangeurs de points et neuf tomes. La
  Chose, que le moteur ne connaît pas, manque. Au-dessous, neuf par joueur et 73 au moins (choix du projet), soit 0,4 à 0,5 par
  monde comme dans les archives. Le placement `placement-tresors/2` les pose tous sur des mondes neutres. La FAQ U-3
  décrit moitié monde, moitié flotte ; les archives, non.
- **Remplace** la partie, le monde de départ, les autres mondes, l'équité et les trésors de NBL-D344. Les parties déjà créées ne changent pas.
- **Tests** : `tests/site/test_service.py`, classe `LaunchTests`.

## NBL-D429 — Les flottes de départ sont en guerre (acceptée le 26 décembre 2026)

- **Origine** : répétition générale. Les flottes de départ étaient en paix : arrivées sur un monde neutre, elles ne le prenaient jamais, et rien ne le disait.
- **Source** : R02, § III.4 (p. 9 et 10), montre les flottes de départ sans marque de paix. Dans cinq parties d'origine (Odysse, Ombres, Onirik, Quark, Quasar), les
  660 flottes de joueurs sont en guerre au tour 0. Les cadeaux restent en paix, les captures et la piraterie en guerre, comme avant.
- **Décision** : toute nouvelle partie part avec ses flottes en guerre, et le rapport du tour 0 publie cette attitude. Un départ rejoué d'une archive
  garde celle de l'archive. L'écran d'un trajet prévient quand la flotte est en paix.
- **Limite** : une partie déjà commencée n'est pas modifiée. Ses joueurs mettent eux-mêmes leurs flottes en guerre, par ordre.
- **Tests** : `tests/site/test_service.py`, `tests/ecrans/test_board_web.py` (`test_une_flotte_en_paix_est_signalee_avant_de_partir`).

## NBL-D466 — Ressources réparties comme l'outil de création d'origine (acceptée le 26 décembre 2026)

> **Complétée par NBL-D504**, le 28 décembre 2026.

- **Origine** : demande du propriétaire, « on applique les règles de répartition des ressources au plus proche ». Outil lu : `DebPar`, livré avec le même code.
- **Décision** : l'univers de NBL-D402 reste tiré au hasard, avec les tirages de l'outil :
  1. chaque monde neutre a un plafond tiré jusqu'à 100 (quatre fois sur dix), 260 (cinq) ou 500 (une), et une population au hasard jusqu'à ce plafond ;
  2. deux mondes sur sept ont une à quatre industries, et eux seuls peuvent avoir des VI et des VP ;
  3. la capacité minière va de 0 à 9, selon les fréquences de l'outil ;
  4. il y a autant de flottes que de mondes, dont cinq par joueur ;
  5. à deux sauts au plus de chaque départ, le nombre de flottes neutres et le nombre de trésors sont les mêmes pour tous ;
  6. la valeur des mondes voisins est rapprochée à 10 % de la moyenne à un saut, puis à 5 % à deux sauts, en tirant de nouveau le moins bon ou le meilleur.
  7. douze univers sont comparés, et le plus égal à trois sauts est gardé (choix du projet).
- **Tour final** : à la demi-unité, l'arrondi va au nombre pair, comme dans l'outil. Remplace NBL-D06 pour ces parties.
- **Mesuré** à 7, 16 et 24 joueurs : flottes et trésors strictement égaux à deux sauts, valeur entre 94 et 105 % de la moyenne ; création en moins de quatre secondes.
- **Tests** : `tests/regles/test_regles_code_source.py` (`StartTests`), `tests/creation/test_start_setup.py`, `tests/creation/test_treasure_setup.py`.

## NBL-D467 — La Chose (acceptée le 26 décembre 2026)

- **Origine** : le propriétaire, « elle est présente par défaut, mais peut être enlevée à la création de la partie par choix de l'arbitre ». Ses effets, qu'aucune règle
  écrite ne décrivait, sont lus dans le code d'origine. Complète NBL-D03.
- **Moment** : après la construction des bombes, avant la conversion et les captures.
- **Chez un neutre**, elle part à chaque tour sur un monde tiré au hasard, jamais un trou noir.
- **Chez un joueur**, elle agit une fois sur deux. Un tirage sur dix-neuf choisit alors l'effet :
  1. sur le monde où elle se trouve : industries (jusqu'à ±10), plafond (±20), population (±20, des robots ne peuvent que gagner), capacité minière (±5), VI (±10), VP (±10) ;
  2. un à dix mondes tirés au hasard sont montrés à son possesseur, sauf à un Explorateur ;
  3. son score change de −1 000 à +999 ;
  4. elle part ailleurs (quatre tirages) ;
  5. une technologie change de −2, −1, +1 ou +2 (deux tirages), sans dépasser le maximum de la classe ;
  6. les six autres tirages n'ont aucun effet.
- **Points** : 15 par tour pour l'Antiquaire, 0 pour les autres.
- **Ce que voit le joueur** : le trésor « La Chose », et la ligne « La Chose » de son score, comme dans l'original. La simulation du tour ne prévoit pas ses effets.
- **Choix** : case cochée à la création d'une partie privée ; bouton sur la page d'administration de toute partie qui n'a pas commencé ; `--sans-la-chose` en ligne de
  commande. Une partie sans elle l'annonce avant l'inscription.
- **Bornes ajoutées** : l'original laisse DEP, RAD, ALI et CAR descendre sous zéro. Ici, DEP et CAR s'arrêtent à 1, RAD et ALI à 0. La capacité minière reste entre 0 et 10,
  et une mine déjà avancée de sept tours par une MEVA garde au moins 1. Quand CAR baisse, ce qui ne tient plus à bord est perdu, au prorata (NBL-D464).
- **Tests** : `tests/regles/test_regles_code_source.py` (`ThingTests`), `tests/site/test_lobby.py`.

## NBL-D468 — Le mode CRUEL (acceptée le 26 décembre 2026)

- **Origine** : le propriétaire : « En CRUEL, tout le monde joue Empereur, pas de diplomatie, 20 tours fixes, 8 joueurs. » Le code d'origine a ce mode (`PartieCRUEL`, `DiploInterdite`)
  et un tirage de mondes à part dans son outil de création.
- **Règle** : huit joueurs exactement, tous Empereurs ; le dernier tour est le vingtième, et tous le savent. Toutes les autres règles sont celles de `complet/1`.
- **Code** : profil `cruel/1` ; `complete_supported` y est vrai. `--cruel` en ligne de commande.
- **Gardés** (interprétation) : les trésors et La Chose, comme dans une partie standard ; l'administrateur peut retirer La Chose.
- **Tests** : `tests/site/test_mode_cruel.py` ; parties entières avec `tests/aides/parties_entieres_mesure.py --cruel`.

## NBL-D469 — CRUEL : aucune diplomatie (acceptée le 26 décembre 2026)

- **Code d'origine** : `DiploInterdite` refuse les déclarations d'allié et d'ennemi, de chargeur, de déchargeur et de pilleur, et les dons de flotte ou de monde.
  Pour un joueur sans coéquipier, il refuse aussi les ordres « paix », « guerre » et « annuler mes embuscades » : seul le Jihad y échappe.
- **Règle** : ces ordres ne sont ni proposés, ni acceptés à l'envoi, ni exécutés. L'administrateur peut en décider autrement avant le départ (NBL-D510).
- **Conséquence** : toute flotte reste en guerre, comme au départ, et embusque toujours.
- **Restent possibles** : les notes privées sur les joueurs, et nommer un monde, comme dans l'original.
- **Choix du projet** : la messagerie, les messages anonymes et la carte montrée à un autre joueur sont fermés aussi, puisque l'original interdisait la diplomatie que ces écrans servent.
- **Tests** : `tests/site/test_mode_cruel.py` (`RulesTests`, `PlayedTests`).

## NBL-D470 — CRUEL : répartition des ressources (acceptée le 26 décembre 2026)

> **Complétée par NBL-D504**, le 28 décembre 2026.

- **Source** : outil de création d'origine, tirage et harmonisation propres à CRUEL.
- **Tirage d'un monde neutre** : plafond de 20 à 99 (3 sur 10), 70 à 149 (4), 120 à 199 (2) ou 150 à 299 (1) ; population de 3 au plafond moins un ; mines et MP comme dans une
  partie standard ; industries (1 à 4) deux fois sur sept, toujours avec au moins un VI ou un VP et une mine.
- **Égalité** : comptée sur les mondes à trois sauts au plus de chaque départ, sans ceux qui sont à trois sauts de deux départs : mêmes industries, même capacité minière,
  populations à vingt près de la même cible ; trois flottes neutres à un saut, la moyenne à deux sauts, la moyenne à trois sauts (trois au moins).
- **Écarts** : les flottes en trop sont toutes mises en réserve avant de compléter les autres départs, pour que la réserve suffise ; l'original en vide une partie d'abord, dans le même but.
  Douze univers sont comparés, comme pour NBL-D466.
- **Tests** : `tests/site/test_mode_cruel.py` (`StartTests`).

## NBL-D471 — CRUEL : classement partiel (acceptée le 26 décembre 2026)

- **Code d'origine** : aux tours 10 et 15, le compte rendu donne le score du premier et la place du joueur.
- **Règle** : la même, dans « Vos points » du compte rendu. Le nom du premier n'est pas dit.
- **Tests** : `tests/site/test_mode_cruel.py` (`PlayedTests`).

## NBL-D472 — CRUEL : toujours une partie proposée (acceptée le 26 décembre 2026)

- **Origine** : le propriétaire : « Comme le mode normal, il y aura toujours une partie proposée aux joueurs (à côté de la partie standard). »
- **Règle** : une partie CRUEL est toujours ouverte. L'inscription ne demande qu'un pseudonyme. Elle commence dès le huitième inscrit, sans délai ni minimum, et la suivante ouvre aussitôt.
  Elle suit les réglages généraux pour la durée d'un tour seulement. Lancée de force, des IA tiennent les places vides (NBL-D515).
- **Historique** : le classement est lisible de tous ; les statistiques par classe et par joueur ne la comptent pas, car une seule classe y joue.
- **Stockage** : valeur 2 dans la colonne `private`, qu'une version antérieure du site lit comme une partie privée. Une base existante reçoit sa première partie CRUEL à l'ouverture du site.
- **Retour à une version antérieure** : elle ne sait pas lire une partie CRUEL commencée, qui s'arrête sans rien perdre et reprend avec la version nouvelle. Les autres parties continuent.
  D'ici là, ne pas lancer ni annuler la partie CRUEL ouverte, que cette version montre comme privée.
- **Tests** : `tests/site/test_mode_cruel.py` (`LobbyTests`), `tests/site/test_lobby.py`.

## NBL-D504 — Cartes égales autour des départs (acceptée le 28 décembre 2026)

- **Origine** : le propriétaire : « Tout doit être relativement équitable », pour les mondes, les liaisons et les trous noirs, « au moins sur les 3 premières couronnes ».
- **Constat** : 1 050 parties tirées avant ce choix. Les mondes étaient égaux, pas le reste : chez deux joueurs d'une même partie, 54 et 78 liaisons, ou aucun trou noir et deux.
- **Décision** (choix du projet ; dans les parties d'origine, l'arbitre dessinait la carte à la main) :
  1. aucun trou noir à moins de quatre sauts d'un départ ;
  2. les liaisons ajoutées vont d'abord au départ dont les mondes proches en ont le moins ;
  3. de quarante cartes, le lanceur garde celle dont les départs se valent le plus, puis la plus égale de douze répartitions des ressources ;
  4. la valeur des mondes à trois sauts au plus est rapprochée à 5 % de la moyenne. Pas en CRUEL, qui garde les réglages de NBL-D470.
- **Mesuré** : 65 à 68 liaisons ; valeur, entre le mieux et le moins bien placé, 6 % d'écart à 7 joueurs, 8 % à 24, 12 % en CRUEL. Création en 1,5 s à 7 joueurs, 11 à 16 s à 24.
- **Limite** : les mondes à portée de deux départs restent inégalement répartis, surtout à 24 joueurs ; 21 mondes par joueur ne laissent pas assez de place.
- **Portée** : les parties commencées gardent leur carte.
- **Tests** : `tests/regles/test_regles_code_source.py` (`StartTests`).

## NBL-D510 — Diplomatie au choix (acceptée le 28 décembre 2026)

- **Origine** : le propriétaire : « Ajoute une option à la création d'une partie pour désactiver la diplomatie (pas de message entre joueurs, mais possible avec l'arbitre). Par défaut la diplomatie est active en standard, mais désactivée en CRUEL. »
- **Portée** : la même qu'en NBL-D469, confirmée par le propriétaire : messages, cartes et fiches montrées, alliances, autorisations, cadeaux et paix.
- **Choix** : à la création d'une partie privée, puis sur la page d'administration de toute partie jusqu'à son départ, CRUEL comprise. La partie proposée ensuite reprend l'usage. La page d'inscription annonce une partie sans diplomatie.
- **Arbitre** : sans diplomatie, un joueur peut lui écrire le premier, puisqu'il n'a personne d'autre à qui écrire. Sans arbitre, l'écran n'est pas proposé. « Mes parties » compte les messages que l'arbitre n'a pas lus ; aucun courriel ne lui est envoyé. Complète NBL-D500.
- **Code** : `variants` du profil porte l'écart à l'usage (`sans-diplomatie` ou `avec-diplomatie`) ; les profils d'avant ne changent pas. En ligne de commande : `--diplomatie oui` ou `non`.
- **Tests** : `tests/site/test_diplomatie_au_choix.py`.

## NBL-D512 — Durée d'une partie avec des absents (acceptée le 28 décembre 2026)

- **Contexte** : NBL-D466 arrondit la moyenne des vœux, la demie au nombre pair. Le vœu prêté aux absents arrondissait déjà cette moyenne, la demie
  vers le haut : la partie pouvait durer un tour de trop.
- **Décision** : les deux arrondis suivent la même règle, et tombent donc sur le même tour.
- **Exemple** : trois vœux de 20, trois de 21 et un absent. La moyenne est 20,5 : la partie dure 20 tours, et non 21.
- **Conséquence** : une partie déjà lancée garde sa durée.
- **Test** : `tests/site/test_duree_avec_des_absents.py`.
