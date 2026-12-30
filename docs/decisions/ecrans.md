# Écrans

Carte, fiches, compte rendu, historique, aide. [Toutes les décisions](README.md).

## NBL-D278 — Lot S1-a, bloc 3 : projection du rapport dans `complet/1` (acceptée le 19 décembre 2026)

- **Constat (générateur)** : la projection du rapport supposait une seule chaîne : l’indicateur E de l’Explorateur
  (`MevaWorldDetails`) n’existe que sur les détails de base, et `project_report` levait `indicateur_meva_hors_tranche`
  dès qu’un joueur de `complet/1` possédait un monde (détails industriels) ; un monde bombé nommé levait
  `monde_bombe_publie_hors_tranche` ; une mine robotisée du propriétaire (activité D13 publiée, `ActiveIndustryMineDetails`)
  levait `robots_publies_hors_tranche`.
- **Décision** (dans `complet/1` seulement) : l’indicateur E est publié sur les détails de base (monde ou mine vus de
  l’extérieur, sans convertis ni robots) et omis ailleurs (détails industriels du propriétaire, convertis, robots) ;
  un monde bombé publie la marque `M#` sans son nom ; une mine robotisée publie ses détails industriels sans
  l’activité, comme dans la chaîne du Robotron. Formats complets : lot S3 (PC32).
- **Limite** : l’Explorateur ne voit pas E sur ses propres mondes, et le brouillon ne lui propose la MEVA que sur un
  monde dont E est publié.
- **Lien** : `test_sept_classes.CumulativeBranchTests.test_report_projection_after_a_turn`.

## NBL-D370 — Un seul écran de jeu, autour de la carte (acceptée le 24 décembre 2026)

- **Sources** : consignes du propriétaire du 14 décembre (« Les ordres doivent […] être créés sur l'écran où se trouve la carte, sauf
  éventuellement pour les ordres généraux ») et du 15 décembre (étude de Nebutil validée) ; Nebutil pour l'ergonomie.
- **Décision** (service en ligne) : `/carte` réunit la carte, la fiche du monde, ses ordres, les flottes, le brouillon et le compte
  rendu. Un ordre naît du monde ou de la flotte choisis, un déplacement se trace sur la carte et le monde visé par un ordre
  se choisit d'un clic. Seuls les déclarations et les cadeaux de confiance, qui visent un joueur, se préparent dans « Joueurs ». L'envoi reste
  un acte séparé, avec la liste complète et les refus.
- **Carte** : cinq modes (général, économique, militaire, exploration, trésors), toujours doublés d'un signe ou d'un texte ;
  mondes à portée, trajets prévus et trajets du tour précédent. Le tore est déroulé là où la carte connue est vide, à partir des
  seules coordonnées publiées ou notées par le joueur.
- **Remplace**, pour le service, les pages séparées rapport, ordres, dépôt, diplomatie et archive : leurs adresses redirigent. Sans
  carnet (`create_app` sans `annexes`), les anciens profils de recette gardent leurs pages.
- **Tests** : `tests/ecrans/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D371 — Script de confort et carnet du joueur (acceptée le 24 décembre 2026)

- **Décision** : tout le jeu fonctionne sans script. Un script unique, autorisé par son empreinte dans la politique de contenu,
  ajoute le zoom, le glissement, le choix de cible sur la carte et la mise à jour sans rechargement. Aucun fichier ni service
  extérieur n'est appelé.
- Les notes privées sur les mondes et les joueurs, les rappels écartés, les fichiers chargés et les messages anonymes vivent dans
  `carnets.sqlite3`, à part de la partie. La base est créée à la première ouverture : une partie en cours n'est pas recréée. Une note
  n'entre ni dans les connaissances officielles, ni dans la validation, ni dans l'arbitrage.
- **Tests** : `tests/ecrans/test_board_web.py`.

## NBL-D372 — Consulter les fichiers NBT et NBA (acceptée le 24 décembre 2026)

- **Sources** : demande du propriétaire du 15 décembre ; [formats NBT/NBA](https://nebula.ludimail.net/nebutil-beta/fichier_NBT_NBA.html).
- **Décision** : un joueur charge un fichier NBT ou NBA et le lit, monde par monde. Le fichier n'est visible que de lui, les adresses
  de courriel, noms réels et mots de passe en sont retirés, sa taille et son nombre de mondes sont bornés, et rien n'en passe dans la carte ou les ordres d'une partie en cours. L'import d'ordres, l'AVD et
  l'export ne sont pas promis.
- **Remplace** « Aucune compatibilité de fichiers n'est promise » pour la seule lecture. **Tests** : `tests/ecrans/test_board_web.py`, sur un
  extrait inventé.

## NBL-D373 — Messages anonymes (acceptée le 24 décembre 2026)

- **Source** : choix du propriétaire du 15 décembre (« Autoriser les messages anonymes »).
- **Décision** : un joueur peut écrire sans signer à un joueur de son annuaire diplomatique, dix fois par 24 heures. Le destinataire
  sait que le message est anonyme et ne peut pas y répondre. L'auteur est gardé sur le serveur pour la limite d'envoi et n'est
  jamais rendu par le site.
- **Tests** : `tests/ecrans/test_board_web.py`.

## NBL-D374 — Danger et chemin conseillé (acceptée le 24 décembre 2026)

- **Décision** : le tracé propose le chemin le plus court ou le plus sûr dans la limite du DEP. Le danger d'un monde vient du dernier
  rapport du joueur et de sa confiance notée envers les autres joueurs ; il est affiché en toutes lettres et ne prédit rien. Le
  simulateur de combat emploie les nombres saisis et les règles du moteur, sans renseignement caché.
- **Tests** : `tests/ecrans/test_board_web.py`.

## NBL-D375 — Suggestions d'ordres (acceptée le 24 décembre 2026)

- **Décision** : l'écran propose des ordres utiles d'après le rapport et le brouillon. Aucun n'est ajouté sans clic du joueur, et un
  ordre ajouté passe la même validation que les autres. Les rappels avant l'envoi mènent au monde concerné et peuvent être écartés.
- **Tests** : `tests/ecrans/test_board_web.py`.

## NBL-D378 — L'écran montre au joueur sa classe et son crédit de recherche (acceptée le 24 décembre 2026)

- **Sources** : remarques du propriétaire en jouant (24 décembre) ; R02 § IV.3 p. 15 (« DEPlacement : 4 (+4/10) »).
- **Décision** : la condition `cout_classe_non_publie` disparaît quand la classe vient de la fiche, déjà employée pour le coût
  (NBL-D257). `PlayerTurn.fiche_research` porte le niveau et le crédit propres du joueur ; la carte les affiche et annonce le niveau
  après les ordres préparés, ou le refus au plafond. La garde du dépôt n'arrête plus
  l'ALI au niveau 1 là où les renseignements militaires existent (`ali_intelligence_supported`), comme NBL-D253 le prévoyait. Le rapport publié ne change pas : le format complet reste celui prévu par NBL-D255.
- **Tests** : `tests/ecrans/test_board_web.py`.

## NBL-D380 — Déplacer les mondes sur sa carte (acceptée le 24 décembre 2026)

- **Source** : demande du propriétaire du 24 décembre (glisser-déposer, seulement dans un mode choisi).
- **Décision** : le mode « Déplacer les mondes » montre les cases libres. Un monde sans coordonnées publiées s'y glisse, ou se choisit
  puis se pose d'un clic, aussi sans script. La place est privée et toute la carte affichée est gardée avec elle, pour que rien d'autre
  ne bouge. Des coordonnées publiées passent avant, et chaque place suit alors
  le monde publié le plus proche.
- **Précision** (24 décembre, demande du propriétaire) : pendant le glissement, les liaisons du monde porté le suivent ; ce mode ne
  montre aucun trajet de flotte, seulement les liaisons entre les mondes.
- **Tests** : `tests/ecrans/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D381 — Entrer les coordonnées d'un monde (acceptée le 24 décembre 2026)

- **Source** : demande du propriétaire du 24 décembre (« en entrant les coordonnées, si la place cible est libre »).
- **Décision** : dans le mode « Déplacer les mondes », chaque case montre sa colonne et sa ligne, celles du rapport quand il les publie.
  Le monde choisi se place aussi en entrant ces deux nombres, de −99 à 99. Une case prise par un autre monde est refusée avec un message,
  selon la même règle que le glisser-déposer. Sur un tore dont la taille est déduite, une coordonnée au-delà du bord revient de l'autre côté.
- **Tests** : `tests/ecrans/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D382 — Placement automatique des mondes (acceptée le 24 décembre 2026)

- **Source** : demande du propriétaire du 24 décembre : liaisons verticales, horizontales ou en diagonale, aucune à travers un monde,
  la meilleure solution possible même si ce n'est pas la vraie position.
- **Décision** : dans le mode « Déplacer les mondes », un bouton calcule une proposition pour tous les mondes sans coordonnées publiées.
  Elle réduit d'abord le nombre de liaisons imparfaites, puis la longueur des liaisons. Les mondes publiés ne bougent pas. Rien n'est
  enregistré avant « Garder cette proposition » ; l'écran prévient qu'elle remplace aussi les places choisies à la main, et nomme les
  liaisons qui restent imparfaites. La même carte donne toujours la même proposition.
- **Limite** : tant que le rapport ne révèle pas la taille du tore, une liaison qui passe par un bord peut rester en biais. Le calcul
  n'emploie que le rapport du joueur.
- **Tests** : `tests/ecrans/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D409 — Compte rendu complet d'un tour (acceptée le 25 décembre 2026)

- **Origine** : demande du propriétaire : « un écran qui présente le compte rendu complet d'un tour, avec les statistiques importantes, les
  évolutions, etc. »
- **Écran** : « Compte rendu », pour chaque tour publié : chiffres importants et leur écart, ordres, combats et événements, points par motif,
  évolution sur huit tours, mondes et flottes avec leur écart, relevés des espions. L'onglet de la carte y mène et garde le résumé.
- **Source** : le résultat officiel déjà enregistré, lu à la demande. Aucun recalcul, aucun changement de format ni de règle : les tours déjà
  joués ont aussi leur compte rendu, et le rejeu ne change pas.
- **Ordres** : le texte vient de l'envoi reçu, pas du brouillon. La quantité est celle que le moteur a exécutée. Un ordre sans effet donne sa
  raison. Le code d'un cas non prévu reste caché (NBL-D339).
- **Tests** : `tests/ecrans/test_compte_rendu.py`, `tests/ecrans/test_board_web.py`.

## NBL-D410 — Ce que le récit des combats montre à chacun (interprétation, 25 décembre 2026)

- **Source** : R02 pp. 52–53, légende du compte rendu : sur chaque monde que le rapport décrit, les tirs, les embuscades, les morts, les
  captures, les pillages, les cadeaux et les piratages.
- **Règle** : ces faits sont dits à tout joueur dont le rapport décrit le monde. Les pertes d'une flotte, des VI et des VP ne sont dites qu'à la
  victime et à l'auteur du tir ; sous un tir concentré, à tous les tireurs.
- **Hors de vue** : un joueur qui perd un monde qu'il ne voit plus apprend la perte, sans le nom de l'auteur ni de sa flotte.
  Celui dont l'embuscade a porté sur un monde qu'il ne voit plus apprend les pertes infligées, sans la victime ni sa flotte. Un tir direct
  garde ces noms : son ordre désignait déjà la cible.
- **Robots** : l'auteur des morts n'est pas nommé, car l'événement du moteur nomme tantôt l'attaquant, tantôt le propriétaire.
- **Doute** : une flotte et un monde peuvent porter le même numéro. Si une embuscade peut venir de l'un ou de l'autre, l'arme n'est pas dite, et le
  joueur n'est nommé que si les deux sont à lui.
- **Émigration perdue** : rien n'est dit. L'annoncer révélerait qu'un monde seulement signalé est un trou noir (`docs/emigration-trou-noir.md`).
- **Reste privé** : économie, conversions, pertes de cargaison hors combat. Les traces internes du barème ne sortent jamais.
- **Tests** : `tests/ecrans/test_compte_rendu.py`.

## NBL-D413 — Liaisons lues dans les deux sens (acceptée le 25 décembre 2026)

- **Constat** : « À portée du monde choisi » et le tracé des trajets s'arrêtaient sur un monde signalé mais jamais observé, car seul le monde
  observé publie ses liaisons. La carte, elle, dessinait déjà le trait.
- **Règle** : toutes les liaisons sont réciproques (contrôle de l'instantané par le moteur). Une liaison publiée sur un seul de ses deux mondes vaut donc
  dans les deux sens, pour la portée, le tracé et le dépôt de `complet/1`. Un trou noir connu termine toujours un trajet.
- **Tests** : `tests/ecrans/test_compte_rendu.py`.

## NBL-D414 — Fiche d'un monde en icônes (acceptée le 25 décembre 2026)

- **Origine** : le propriétaire trouvait les ordres à côté de la carte trop chargés : des icônes, le minimum d'informations par défaut, le détail au
  clic. Maquette acceptée le même jour.
- **Écran** : la planète, la jauge de production, puis une icône par sujet (population, industries, matières, mine, défenses, recherche) et une par
  flotte en orbite. Un clic ouvre le détail et ses ordres ; un seul détail et un seul ordre sont ouverts à la fois. Une pastille compte les ordres
  préparés. Les flottes vides sans ordre sont regroupées dès qu'il y en a deux.
- **Aucun ordre perdu** : les ordres proposés restent ceux du dépôt. Ceux qu'aucune icône ne réclame vont sous « Autres ordres du monde ».
  Sur un monde qui n'est pas au joueur, la fiche rappelle qu'ils ne valent que s'il est pris avant leur phase.
- **Sans script** : une icône est l'étiquette d'un bouton radio ; tout s'ouvre et se ferme sans script. Le script ajoute les boutons −, + et Max.
- **Max** : une aide de saisie tirée du rapport, moins les UP et les transferts déjà préparés ; en recherche, jusqu'au dernier niveau. Le contrôle du dépôt reste seul juge.
- **Tests** : `tests/ecrans/test_fiche_monde.py`, `tests/ecrans/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D415 — Couleur du bouton « Envoyer mes ordres » (acceptée le 25 décembre 2026)

- **Origine** : demande du propriétaire : rouge quand aucun ordre n'est envoyé, orange si les ordres sont incomplets ou en partie erronés, vert si
  tout semble bon, en restant modifiables.
- **Rouge** : aucun envoi reçu pour ce tour, même avec des ordres au brouillon.
- **Orange** : ordres changés depuis l'envoi, ordre bloquant, zéro ordre envoyé, budget ou mise en valeur qui peut échouer, ou rappel non écarté
  (flotte avec des vaisseaux et sans ordre, industries sans production).
- **Rappels** : la construction de robots, la mise en valeur et les trésors chargés ou déchargés comptent aussi comme des ordres donnés.
- **Vert** : le reste. Une flotte vide ne compte pas ; un rappel écarté non plus. Les simples conditions d'un ordre, que le rapport ne permet pas de
  vérifier, n'empêchent pas le vert.
- **Mots** : la raison est écrite sous le bouton ; la couleur n'est jamais seule à la dire.
- **Tests** : `tests/ecrans/test_board_web.py`, `tests/partie/test_send_checks.py`.

## NBL-D420 — Historique des parties et statistiques (acceptée le 25 décembre 2026)

- **Origine** : le propriétaire, le 25 décembre 2026 : « prévoir une page avec l'historique des parties, des statistiques par joueur,
  par classe, des top 10 ».
- **Écran** : « Historique », pour tout compte connecté. Il liste les parties terminées (fin, joueurs, tours, vainqueur), ouvre le
  classement de chacune avec les points tour après tour, puis donne les statistiques : les siennes, par classe, par joueur, et les dix
  meilleurs (totaux, points par tour, victoires).
- **Qui voit quoi** : une partie publique terminée est lisible de tous les comptes ; une partie privée, de ses joueurs et des
  administrateurs seulement. Rien d'une partie en cours n'y figure. Aucune adresse de courriel.
- **Ce qui compte** : les statistiques ne retiennent que les parties publiques qui n'ont pas été lancées de force, et les places
  réellement jouées (pas les « Absents »). Un joueur est son compte, montré sous le pseudonyme de sa partie la plus récente. Une place
  dont le compte a été supprimé compte pour sa classe, plus pour un joueur. Une victoire est une première place, même partagée.
- **Limites** : les totaux de parties de longueurs différentes ne se comparent pas ; le tableau « points par tour » le compense en
  partie. Les statistiques sont recalculées à chaque lecture depuis la table `result` (NBL-D419).
- **Tests** : `tests/ecrans/test_history.py`.

## NBL-D421 — Revoir une partie terminée, tour par tour, univers entier (acceptée le 25 décembre 2026)

- **Origine** : le propriétaire, le 25 décembre 2026 : « la possibilité de revoir une partie en tour par tour » ; écran de fin avec la
  carte entière.
- **Écran** : « Revoir », dans une partie terminée, pour ses joueurs. Du départ (tour 0) à la fin de chaque tour : tous les mondes
  à leur place, leur propriétaire (couleur et lettre), les vaisseaux présents, les liaisons, les trous noirs ; puis un tableau des
  joueurs à ce moment (mondes, flottes, vaisseaux, populations, industries, points). Liens tour précédent, tour suivant, et tous les tours.
- **Secret levé à la fin seulement** : cet écran lit l'état complet de la partie. Il n'existe qu'une fois le dernier tour publié ;
  avant, l'adresse renvoie à la carte du joueur. Il ne montre ni ordres, ni messages, ni trésors, ni adresses.
- **Limites** : ordres et combats absents de cette première version, ajoutés depuis par NBL-D426.
  L'administrateur qui ne joue pas la partie et les autres comptes n'y ont pas accès. La taille de l'univers est déduite des
  coordonnées les plus grandes : une liaison par le bord peut être tracée un peu court. Huit couleurs seulement : au-delà de huit
  joueurs, la lettre distingue.
- **Tests** : `tests/site/test_lobby.py` (`test_fin_de_partie`, `test_rien_de_l_univers_entier_pendant_la_partie`).

## NBL-D423 — Avis au bas de la fiche, et recette sur trois navigateurs (acceptée le 26 décembre 2026)

- **Origine** : le propriétaire, le 26 décembre 2026 : corriger l'affichage et essayer Safari, Firefox et un téléphone avant l'ouverture.
- **Avis** : le message d'un ordre ajouté, modifié ou refusé se colle au bas du panneau. En haut, il cachait le nom du monde quand la
  fiche était défilée.
- **Recette** : l'écran de jeu est joué à chaque proposition sous Chromium, Firefox et WebKit, le moteur de Safari, à la souris puis au
  doigt dans un écran de téléphone.
- **Limites** : WebKit sous Linux n'est pas Safari sur un iPhone ; le glissement d'un monde au doigt n'est simulé que sous Chromium.
- **Tests** : `tests/browser/recette_ecran_de_jeu.test.cjs`, `tests/ecrans/test_history.py`.

## NBL-D425 — Simuler le tour suivant et les populations (acceptée le 26 décembre 2026)

- **Origine** : le propriétaire, le 26 décembre 2026, demande de développer quatre améliorations, dont « simuler le tour suivant et
  l'évolution des populations avant d'envoyer ses ordres ».
- **Écran** : « Simuler le tour », depuis les ordres préparés, l'écran d'envoi et le simulateur de combat. Il joue le brouillon, sans rien
  envoyer ni enregistrer : sort de chaque ordre, combats, mondes, flottes, points, puis la population de chaque monde sur six tours.
- **Secret** : la simulation ne reçoit jamais l'instantané de la partie. Elle rebâtit un univers supposé avec le dernier rapport publié, la
  fiche du joueur et ses notes, puis y fait jouer le moteur de la partie. Deux joueurs aux mêmes connaissances ont la même simulation.
- **Suppositions, dites à l'écran** : les autres joueurs ne donnent aucun ordre, mais leurs flottes et protections embusquent, sauf celles d'un
  allié déclaré ou noté « Allié sûr » ou « Plutôt fiable » ; un niveau inconnu vaut celui du joueur ; un monde jamais observé est vide et neutre,
  ses résultats ne sont pas montrés ; un monde vu autrefois garde son dernier état connu ; les tirages viennent d'une graine fixe ; le
  dernier tour, secret, est supposé lointain.
- **Limites** : les trésors ne sont pas simulés (complété par NBL-D435). Les ordres bloquants sont laissés de côté. Après
  le premier tour, personne ne donne plus d'ordres.
- **Mesure** : sur des parties fictives aux ordres tirés au sort (7 à 25 joueurs), le sort simulé d'un ordre est le vrai dans plus de 99 % des cas ;
  la population simulée d'un monde est exacte dans environ trois quarts des cas, le plus souvent à une unité près sinon.
- **Tests** : `tests/partie/test_simulation_et_relecture.py` (`ForecastTests`), `tests/ecrans/test_board_web.py` (`test_simuler_le_tour_sans_rien_envoyer`).

## NBL-D426 — Revoir une partie avec ses ordres et ses combats (acceptée le 26 décembre 2026)

- **Origine** : même demande, « revoir une partie avec ses ordres et ses combats ». Complète NBL-D421.
- **Écran** : pour chaque tour, la carte montre d'une flèche les trajets des flottes et d'un cadre rouge les mondes où il s'est passé quelque
  chose. Dessous : les combats, captures, pillages et cadeaux, monde par monde ; puis les ordres de chaque joueur, repliés, avec leur résultat.
- **Secret** : inchangé, rien n'existe avant le dernier tour publié, et seuls les joueurs de la partie y ont accès. Les ordres de tous leur
  deviennent alors lisibles : la page « Mon compte » le dit. Les messages, les notes et les brouillons restent privés.
- **Limites** : rien ne s'anime ; les pertes hors combat et l'évolution propre de chaque monde restent dans le compte rendu de son joueur. Le code
  d'un cas non prévu par les règles n'est pas montré.
- **Tests** : `tests/partie/test_simulation_et_relecture.py` (`ReplayTests`), `tests/site/test_lobby.py` (`test_fin_de_partie`).

## NBL-D427 — Carte d'équipe (acceptée le 26 décembre 2026)

- **Origine** : même demande, « fusionner les cartes entre coéquipiers ». Le jeu n'a pas d'équipe officielle : un coéquipier est un joueur
  rencontré à qui l'on choisit de montrer sa carte.
- **Partage** : chacun montre la sienne depuis « Joueurs » ou « Équipe », à un joueur à la fois, et l'arrête quand il veut. Montrer sa carte ne
  donne pas à voir celle de l'autre. Seuls deux joueurs qui se sont rencontrés le peuvent, comme pour les messages.
- **Contenu** : ce que le rapport du tour dit des mondes, des liaisons et des flottes, celles du joueur comprises (VC, VT, bombe). Jamais les ordres,
  les notes, les trésors, les cargaisons, l'attitude des flottes, les points, les niveaux ni la classe.
- **Réunion** : pour un monde, l'observation la plus récente l'emporte, celle du lecteur à égalité ; pour une flotte, ce qu'en dit son propriétaire.
  L'écran dit qui a vu quoi, et à quel tour.
- **Lecture seule** : la carte réunie ne sert ni aux ordres, ni aux conseils, ni à la simulation, qui ne lisent que le rapport du joueur. À la fin
  de la partie, « Revoir » la remplace.
- **Limites** : aucun courriel ne signale un nouveau partage ; le lien « Équipe » apparaît dans le menu. Un compte ne se supprime pas
  pendant une partie (NBL-D418) : le partage reste donc toujours révocable par son auteur.
- **Tests** : `tests/partie/test_simulation_et_relecture.py` (`TeamTests`), `tests/ecrans/test_board_web.py` (`test_montrer_sa_carte_puis_arreter`).

## NBL-D430 — Page « Aide » (acceptée le 26 décembre 2026)

- **Origine** : même répétition. Un nouveau joueur choisissait sa classe sans explication, et aucun écran ne disait ce que sont VC, UP ou MP.
- **Décision** : une page « Aide » avec le jeu en bref, le premier tour, la prise des mondes, les sept classes et leurs points, le vocabulaire et la
  recherche. Elle se lit avant de créer un compte, depuis l'accueil et dans la partie, où la classe du joueur est ouverte. Le formulaire
  d'inscription présente aussi les classes.
- **Sources** : R02, § III à VIII. Le tableau de recherche est lu dans les barèmes du moteur (`research.standard_terms`).
- **Tests** : `tests/site/test_lobby.py` (`test_aide_pour_un_nouveau_joueur`), `tests/ecrans/test_board_web.py` (`test_l_aide_ouvre_la_classe_du_joueur`).

## NBL-D435 — Les trésors dans « Simuler le tour » (acceptée le 26 décembre 2026)

- **Origine** : le propriétaire, le 26 décembre 2026, demande pourquoi la simulation ignore les trésors, puis accepte de les y ajouter. Complète NBL-D425.
- **Décision** : la simulation place les trésors que le rapport publie à leur détenteur, relus d'après leur nom, joue leurs chargements et
  déchargements, et compte leurs points : trésors, musées et familles.
- **Secret** : un trésor d'un autre joueur ou d'un monde neutre n'y est jamais. Prendre un tel monde, ou une telle flotte, n'annonce donc aucun point de trésor, et l'écran le dit.
  Les bonus du dernier tour, dont la date est secrète, restent exclus.
- **Pas simulé** : un trésor envoyé à un joueur dont ni les notes ni le rapport ne donnent la classe, puisque seul un Antiquaire peut le recevoir (NBL-D358).
  Un Antiquaire qui donne de flotte à flotte n’a pas cette limite.
- **Tests** : `tests/partie/test_simulation_et_relecture.py` (`ForecastTests`).

## NBL-D475 — Chances de conversion dans le simulateur (acceptée le 26 décembre 2026)

- **Origine** : le propriétaire : « Côté Nebutil on peut ajouter le calcul des chances de conversion, et la fiche par adversaire. »
- **Écran** : page « Simulateur ». Entrées : population, convertis et VC en guerre d'une Foi, et d'une Foi rivale. Résultats : convertis attendus, chance de garder le monde à sa Foi, chance de le
  convertir en entier, VC nécessaires. Le calcul suit la résolution du jeu, pas l'ancienne règle de Nebutil, où chaque vaisseau tirait à part.
- **Accès** : la fiche d'un monde ouvre le calcul déjà rempli, pour un Missionnaire ou pour un monde qui porte des convertis. Absent d'une partie CRUEL.
- **Tests** : `tests/ecrans/test_board_web.py` (`OddsTests`, `BoardTests`).

## NBL-D476 — Envoyer la fiche d'un monde (acceptée le 26 décembre 2026)

- **Origine** : partage d'un extrait de compte rendu ; proposition acceptée par le propriétaire (« Oui, ça me convient »).
- **Règle** : depuis la fiche d'un monde qu'il a vu, un joueur l'envoie à un joueur déjà rencontré, trente fois par jour au plus. Celui-ci la lit dans ses messages, avec le nom de l'expéditeur et le tour, et
  peut l'ajouter à sa carte, où elle porte « reçu de X, tour N ».
- **Contenu** : ce que le compte rendu dit du monde, et les flottes d'autres joueurs vues dessus. Ni les flottes de l'expéditeur, ni sa classe. Seuls l'expéditeur, le monde et le tour sont enregistrés : la fiche se
  relit dans le vrai compte rendu, donc personne ne peut la falsifier.
- **Priorité** : à date égale ou plus récente, l'observation du joueur l'emporte. Une fiche ne sert ni aux ordres, ni aux conseils, ni à la simulation, et ne se renvoie pas.
- **Fermé** en CRUEL et après la fin de la partie.
- **Stockage** : table `sheet` du carnet, ajoutée à l'ouverture ; une version antérieure du site l'ignore.
- **Tests** : `tests/ecrans/test_board_web.py`.

## NBL-D477 — Fiche par adversaire (acceptée le 26 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D494.**

- **Écran** : « Joueurs », puis le nom d'un joueur. Tour de la rencontre, mondes connus, dernière trace de chaque flotte dans tous les comptes rendus, ATT et DEF avec leur effet, indices sur la classe, notes.
- **Accords** : le jeu ne dit pas à un joueur ce qu'un autre a déclaré pour lui. Il coche donc lui-même ce qu'on lui a annoncé (allié, chargeur, déchargeur, pilleur), comme dans Nebutil.
- **Source** : seulement les comptes rendus du joueur, les fiches posées sur sa carte et ses notes.
- **Tests** : `tests/ecrans/test_board_web.py`.

## NBL-D491 — En-tête d'un tour passé (acceptée le 27 décembre 2026)

- **Origine** : défaut relevé pendant la revue des maquettes de refonte ; correction demandée par le propriétaire le même jour.
- **Défaut** : la carte et le compte rendu d'un tour passé annonçaient « tour clos, calcul en cours » et retiraient le bouton d'envoi, alors que
  le tour en cours était ouvert.
- **Écran** : l'en-tête parle toujours du tour en cours : son numéro, son échéance, les ordres préparés et la couleur du bouton (NBL-D415). Le
  rapport passé reste en lecture seule : aucun ordre ne s'y prépare.
- **Tests** : `tests/ecrans/test_board_web.py` (`test_un_tour_passe_garde_l_echeance_et_l_envoi_du_tour_en_cours`).

## NBL-D492 — Cadre commun des écrans (acceptée le 27 décembre 2026)

- **Origine** : maquettes de la branche Git `docs/refonte-ux` et consignes du propriétaire : adapter la charte à tous les écrans, développer ceux qui manquent, garder un style de carte très proche de
  l'existant à toute taille, une police disponible partout, l'heure locale et le temps restant, les couleurs actuelles du bouton d'envoi (NBL-D415) et la fiche d'un monde en icônes (NBL-D414).
- **En-tête** : première ligne, les écrans du jeu, le menu « Outils » (Simuler le tour, Simulateur, Fichiers, Aide) et le bouton d'envoi ; seconde ligne, « Mes parties », le nom de la partie, le joueur et sa classe,
  l'échéance. Le même en-tête sert à l'accueil et à l'administration.
- **Police** : la police du système de chaque appareil. Rien à télécharger, la règle NBL-D371 (aucune ressource extérieure) reste entière.
- **Heures** : heure locale et temps restant ; l'heure UTC au survol, en clair sur l'accusé de réception, et partout sans script.
- **Téléphone** : le menu se replie ; la fiche est une feuille sous la carte, à trois hauteurs (repliée, partagée, en grand). Téléphone couché : carte et fiche côte à côte.
- **Sans script** : menus, onglets et feuille restent utilisables ; ce sont des cases, des boutons radio et des liens.
- **Écarts aux maquettes** : les modes de la carte restent des boutons visibles, et non une liste ; la carte garde sa densité.
- **Tests** : `tests/ecrans/test_board_web.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D493 — Double cadre du monde de départ (acceptée le 27 décembre 2026)

- **Origine** : le propriétaire : « On doit voir clairement son monde départ. […] je préfère le double cadre (à la place). » Le signe ⌂ disparaît.
- **Écran** : deux traits fins autour du monde de départ, de la couleur de son propriétaire, d'épaisseur constante quel que soit le zoom. Choisi, un trait blanc entoure le tout.
- **Départ d'un autre joueur** : révélé seulement par le partage existant, fiche d'un monde (NBL-D476) ou carte d'équipe, et par les fichiers importés. Avant l'envoi d'une fiche ou le partage de la carte, l'écran prévient le joueur qu'il le révèle.
  Le serveur ne transmet rien d'autre de plus.
- **Partages déjà faits** : le départ se lit du rapport du tour 0, pas de la fiche. Une fiche ou une carte partagée avant cette version le révèle donc aussi. Accepté : le partage lui-même était voulu ; signalé au propriétaire.
- **Supposé** : un départ noté par le joueur lui-même a un cadre extérieur en tirets.
- **Tests** : `tests/ecrans/test_board_web.py`.

## NBL-D494 — Joueurs et Messages (acceptée le 27 décembre 2026)

- **Joueurs** : la liste des joueurs connus et une seule fiche à onglets, observations, notes privées et partage de carte. Remplace la page séparée de NBL-D477, sans changer ce qu'elle montre. `?joueur=` ouvre un joueur, `&voir=` un onglet.
- **Messages** : trois onglets, conversations, fiches reçues et messages anonymes.
- **Tests** : `tests/ecrans/test_board_web.py`.

## NBL-D496 — Messages non lus (acceptée le 27 décembre 2026)

- **Origine** : idée proposée au propriétaire, acceptée : « OK pour les 2 premiers. »
- **Écran** : le menu « Messages » porte le nombre de messages non lus ; chaque onglet et chaque conversation portent le leur. Un point le rappelle sur le bouton du menu replié. « Messages » s'ouvre sur l'onglet qui a du nouveau.
- **Lu** : l'onglet ou la conversation sur lequel la page s'ouvre, et rien d'autre. Un courrier reçu avant cette version et resté sans réponse compte une fois comme non lu. Répondre à une conversation vaut lecture de ce qui précède : les échanges d'avant cette version ne reviennent pas tous comme non lus.
- **Gardé** : dans les notes privées du joueur. Aucun accusé de lecture n'est montré à l'auteur d'un message.
- **Tests** : `tests/site/test_arbitre_et_historique.py`.

## NBL-D497 — Monde suivant à traiter (acceptée le 27 décembre 2026)

- **Origine** : seconde idée acceptée avec NBL-D496.
- **Écran** : en tête de la fiche, un bouton mène au monde suivant qui porte encore un rappel (NBL-D370), dans l'ordre des numéros, puis revient au premier. Une flotte sans vaisseau n'attend rien.
- **Rien à faire ici** : écarte les rappels de ce monde pour ce tour et passe au suivant. Ils se rétablissent comme avant dans « Ordres ».
- **Tests** : `tests/site/test_arbitre_et_historique.py`.

## NBL-D498 — Historique détaillé (acceptée le 27 décembre 2026)

- **Origine** : le propriétaire : « Quand on visualise un historique, il faut pouvoir visualiser le détail de chaque monde et le compte rendu de chaque joueur, tour par tour. » Complète NBL-D421 et NBL-D426.
- **Monde** : chaque monde de la carte s'ouvre : propriétaire, populations, industries, réserves, mines, défenses, flottes et cargaisons, trésors, événements du tour, ordres donnés ici, évolution depuis le départ.
- **Joueur** : son compte rendu tel qu'il l'a reçu ce tour-là. « Vous » le désigne donc, et l'écran le dit.
- **Jamais montrés** : messages, notes, cartes partagées et brouillons.
- **Droit** : inchangé pour les joueurs, après la fin de la partie seulement.
- **Tests** : `tests/site/test_arbitre_et_historique.py`, `tests/partie/test_simulation_et_relecture.py`.

## NBL-D502 — Écrans au plus près des maquettes (acceptée le 27 décembre 2026)

- **Origine** : le propriétaire, après avoir vu la version en ligne : « la plupart des écrans ont été beaucoup simplifiés par rapport à la proposition de base. Refait la conception et met moi côte à côte les propositions de ChatGPT et ta version. » Il a validé la comparaison le soir même. Complète NBL-D492 et suivantes.
- **Connexion, création de compte, aide publique** : une illustration du ciel dessinée dans la page, sans fichier extérieur. L'aide publique explique le jeu en quatre temps ; le reste se déplie.
- **Pages séparées** : `/inscription?partie=…` pour s'inscrire, `/admin/nouvelle` pour créer une partie, `/admin/blocage?compte=…` pour confirmer un blocage. Lire ces pages ne change rien ; une partie privée ou une page d'administration reste introuvable pour qui n'y a pas droit.
- **Carte** : ses réglages sont rangés dans trois menus, « Affichage », « Portée » et « Options », qui s'ouvrent sans script.
- **Fiche du monde** : une tuile ouverte remplace les autres ; la flèche y revient. Un second clic ne sert plus à refermer (change NBL-D414).
- **Ordres** : toujours deux lignes, ce qui est fait puis où et combien, avec les mêmes mots au brouillon, à la simulation et au compte rendu.
- **Relecture** : ordres, événements et combats à côté de la carte ; quatre mondes d'abord, les autres se déplient.
- **Téléphone** : en partie, le nom de la partie prend la place du logo.
- **Écarts voulus avec les maquettes** : couleurs du bouton d'envoi, heure locale, fiche du monde en icônes, police du système, notes du joueur dans sa fiche, compte rendu en une page avec sommaire, changement de rôle depuis la liste, question contre les robots.
- **Tests** : `tests/site/test_lobby.py`, `tests/ecrans/test_board_web.py`, `tests/ecrans/test_compte_rendu.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D505 — Saisie Legacy : tous les ordres dans un texte (acceptée le 28 décembre 2026)

- **Origine** : d'anciens joueurs veulent écrire ou importer leurs ordres comme dans Nebutil. Le propriétaire demande deux modes, au choix du joueur : l'actuel et « Legacy ». Complète NBL-D370.
- **Écran** : l'onglet « Ordres » porte un texte rangé par monde, pré-rempli : rapport en commentaires, puis ordres à compléter. Il s'exporte et s'importe (UTF-8 ou Windows-1252). Changer de mode ne perd rien.
- **Un seul brouillon** : enregistrer le texte remplace les ordres préparés, par le même contrôle que les formulaires. Une ligne refusée reste dans le texte, avec sa raison, et ne part pas ; les autres partent.
- **Lignes contraires** : comme dans le programme d'origine, la première valable compte ; pour une posture ou une déclaration, la dernière ; les cargaisons d'une même flotte s'additionnent. Les formulaires refusent toujours l'envoi.
- **Trajets** : `F_12 -> 34` devient un trajet choisi avec les critères de Nebutil, dans leur ordre : mondes traversés jamais vus, absents du rapport, vaisseaux dont se méfier, mondes d'autrui, longueur. Nebutil le remplace à la touche Entrée, le site à l'enregistrement.
- **Tests** : `tests/partie/test_texte_des_ordres.py`, `tests/partie/test_ordres_contraires.py`, `tests/ecrans/test_mode_legacy.py`, `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D506 — Un numéro par joueur (acceptée le 28 décembre 2026)

- **Origine** : les ordres d'origine désignent un joueur par son numéro (`A : 3`). Le propriétaire demande de garder cette forme, pour les fichiers écrits par d'autres outils.
- **Décision** : dans chaque partie, les joueurs ont un numéro, de 1 à leur nombre. Il ne change jamais et vaut aussi pour les parties commencées. Le texte des ordres accepte le numéro ou le pseudonyme et écrit le numéro, suivi du pseudonyme en commentaire.
- **Secret** : un joueur ne voit que le numéro de ceux dont il connaît le nom. L'ordre vient d'une empreinte de la partie et du pseudonyme, pas de l'alphabet. Un joueur qui la recalcule peut écarter certains noms supposés, jamais en découvrir un.
- **Conséquence** : rien de plus n'est enregistré, et le moteur ne connaît toujours que les pseudonymes. Ces numéros ne sont pas ceux des archives importées.
- **Tests** : `tests/partie/test_numeros_des_joueurs.py`, `tests/ecrans/test_mode_legacy.py`.

## NBL-D517 — Bas de la fiche sur un petit écran (acceptée le 29 décembre 2026)

- **Origine** : le propriétaire : « Sur téléphone portable, la zone "X ordres au brouillon, rien d'envoyer... Relire et Envoyer.. Monde suivant" prend énormément de place. Il faut la masquer complétement, ou bien laisser uniquement "Monde suivant". » Complète NBL-D497.
- **Décision** : sous 960 pixels de large, le bas de la fiche ne garde que « Monde suivant à traiter », sur une ligne, et l'avis qui suit une action. Quand il n'y a ni l'un ni l'autre, il disparaît. Un écran plus large ne change pas.
- **Envoi** : le bouton « Mes ordres », toujours visible en haut, porte le nombre d'ordres et l'état de l'envoi, et mène à la relecture. Si l'envoi ne correspond plus au brouillon, l'onglet « Ordres » le dit aussi, dans les deux modes de saisie. « Rien à faire ici » se fait en écartant les rappels du monde un à un, dans « Ordres », « À vérifier ».
- **Tests** : `tests/browser/recette_ecran_de_jeu.test.cjs`.

## NBL-D518 — Règles complètes et histoire du jeu (acceptée le 30 décembre 2026)

- **Origine** : le propriétaire garde l’aide comme règles simplifiées et demande une version complète qui reprend l’ancien règlement : auteurs cités, erreurs corrigées, deux façons de saisir les ordres, compléments pour CRUEL. Il demande aussi une page d’histoire qui cite les contributeurs.
- **Décision** : `/regles` et `/histoire`, ouvertes depuis l’aide, avant la connexion, dans le hall et en partie. Un seul texte pour tous : il ne lit rien de la partie.
- **Texte réécrit** : le plan du règlement de 2002 est gardé, pas ses phrases, car aucun accord de ses auteurs n’est connu. Les règles décrites sont celles du moteur ; l’annexe C liste les écarts. À la demande du propriétaire, aucun écran n’annonce les effets de la Chose, que le règlement de 2002 taisait aussi.
- **Personnes** : seuls figurent des noms déjà publiés par les sources citées, sans courriel. La page invite à demander un retrait. À la demande du propriétaire, aucun lien ne mène au programme d’origine.
- **Conséquence** : barèmes et tableaux d’ordres viennent du moteur ; les phrases se relisent à chaque changement de règle.
- **Tests** : `tests/ecrans/test_regles_completes.py`, `tests/site/test_lobby.py`, `tests/ecrans/test_board_web.py`.
