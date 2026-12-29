# Site, comptes et administration

Connexion, courriels, inscriptions, administrateurs, arbitre. [Toutes les décisions](README.md).

## NBL-D02 — Échanges après rencontre (acceptée)

Le serveur n'autorise les échanges privés et collectifs qu'entre joueurs qui se sont rencontrés dans la partie. La rencontre doit être officielle et publiée avant d'ouvrir la messagerie. L'identité réelle ne doit jamais être exposée aux autres joueurs. La [matrice de visibilité](../regles/reference-jeu-2002.md#5-visibilité-et-parcours-joueur) distingue contact, connaissance du nom et rencontre.

## NBL-D343 — Connexion par lien reçu par courriel, sans mot de passe (acceptée le 24 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D424.**

- **Origine** : étape 2 du plan simplifié. Choix du projet.
- **Compte** : l'exploitant invite une adresse ; elle reçoit un numéro de compte privé. Pas d'inscription libre, sauf sur un site à
  inscriptions (NBL-D404).
- **Connexion** : un lien à usage unique, valable 30 minutes, cinq demandes par heure au plus. Une demande répétée
  dans la minute, comme un double clic, n'envoie pas de second courriel. Ouvrir le lien ne suffit pas : le
  joueur appuie sur « Entrer », car certaines messageries visitent les liens. La session dure 30 jours sur l'appareil.
- **Discrétion** : la page répond la même chose pour une adresse invitée ou non. La base ne garde que l'empreinte des liens
  et des sessions ; le lien en clair n'existe que dans le courriel en attente, effacé après l'envoi.
- **Barrière** : `nebula.comptes.access_web.with_access` retire tout `REMOTE_USER` reçu et pose celui de la session.
- **Courriels** (`nebula.comptes.courier`) : lien de connexion, rapport disponible, rappel d'ordres. Ni contenu de partie, ni nom de
  joueur. Un refus certain du serveur est réessayé ; un envoi dont l'issue est inconnue ne l'est pas, pour éviter un
  doublon. Un rappel ne part plus après la clôture. Aucun envoi réel sans l'accord du propriétaire.
- **Tests** : `tests/comptes/test_access.py`, `tests/comptes/test_courier.py`.

## NBL-D345 — Service d'une partie (acceptée le 24 décembre 2026)

- **Origine** : étape 2 du plan simplifié ; hébergement sur PRGDS001 choisi par le propriétaire le 23 décembre 2026.
- **Dossier** : une partie est un dossier (partie, avis, comptes, brouillons, conversations, réglages), créé en entier ou pas.
- **Horloge** : chaque minute, le service clôt, résout, publie et ouvre ce qui est dû. Après une panne, l'échéance suivante
  laisse toujours au moins un demi-tour pour jouer.
- **Lecture** : les pages partagent l'état déjà contrôlé tant que l'empreinte enregistrée n'a pas changé ; un dépôt relit
  toujours le fichier. Le décodeur du point de reprise est préparé une fois par type, avec les mêmes contrôles.
- **Courriels** : si le serveur est injoignable ou refuse le compte d'envoi, tout attend cinq minutes. Un refus passager ne retarde
  que son courriel ; un refus définitif l'abandonne. Aucun courriel ne part
  plus de sept jours après sa mise en file.
- **Exploitation** : `docs/hebergement.md`. Aucun déploiement ni envoi réel sans l'accord du propriétaire.
- **Tests** : `tests/site/test_service.py`.

## NBL-D404 — Site à inscriptions, avec toujours une partie ouverte (acceptée le 24 décembre 2026)

- **Origine** : demande du propriétaire, le 24 décembre 2026 : « Le site doit toujours proposer au moins une partie pour 7 à 24 joueurs. Les
  joueurs peuvent créer un compte puis s'inscrire, anonymement, à la prochaine partie. »
- **Site** : un dossier porte les comptes, les inscriptions et plusieurs parties, chacune avec ses propres fichiers. La partie suivante
  ouvre dans la même transaction que le départ de la précédente. Un joueur peut jouer plusieurs parties.
- **Compte** : toute adresse qui demande un lien reçoit un compte. Soixante comptes nouveaux par heure et deux cents par jour au plus
  sur tout le site, pour protéger la boîte d'envoi. La page le dit quand la limite est atteinte ; un compte existant entre toujours.
- **Anonymat** : un joueur voit le nombre d'inscrits, jamais leurs pseudonymes ni leurs adresses. Seule exception : un pseudonyme déjà pris est
  refusé. L'administrateur voit adresses et pseudonymes, mais ni les classes après le départ, ni aucune vue de jeu d'un autre.
- **Classes** : R02, formulaire d'inscription, « L'arbitre essayera […] de donner le premier choix à chaque joueur ». Choix du projet : un
  pseudonyme, trois classes par préférence, un tour final. Les sept classes sont présentes et réparties à une près, au plus près
  des préférences ; les égalités sont tirées au sort.
- **Tests** : `tests/site/test_lobby.py`.

## NBL-D405 — Départ d'une partie publique (acceptée le 24 décembre 2026)

- **Origine** : même demande : « Quand la partie est pleine, ou après un délai configurable […], à condition que suffisamment de joueurs aient
  accepté de participer avec le nombre de joueurs éligibles, la partie commence. »
- **Minimum d'un joueur** : il ne joue que si la partie réunit au moins ce nombre. Au départ, le site retient le plus grand groupe dont
  chacun accepte la taille, dans les limites de la partie. Un minimum au-dessus du maximum de la partie vaut ce maximum.
- **Délai** : il compte depuis l'ouverture des inscriptions. S'il passe sans groupe possible, les inscrits sont prévenus une fois et la
  partie commence dès qu'un groupe existe.
- **Écartés** : ils passent dans la partie suivante avec les mêmes choix.
- **Univers** : il est tiré au départ, selon NBL-D402. Le premier tour dure un tour entier à partir de là.
- **Reprise** : le groupe et les classes sont figés avant la création des fichiers. Après un arrêt ou une erreur, le même
  groupe repart avec un univers neuf et un premier tour entier. L'administrateur est prévenu d'un départ qui échoue.
- **Réglages généraux** : durée d'un tour, délai, nombre de joueurs. Ils valent pour la partie ouverte ; une partie commencée garde les siens.
- **Courriels** : inscription, délai passé, report, départ, retrait, puis rapport de chaque tour, rappels et fin de partie. Un rappel part
  48 heures avant la clôture, ou à mi-tour si le tour dure moins de trois jours, puis six heures avant.
- **Tests** : `tests/site/test_lobby.py`.

## NBL-D406 — Parties privées et administration (acceptée le 24 décembre 2026)

> **Complétée par NBL-D513**, le 28 décembre 2026 : une partie créée peut aussi être publique, CRUEL et datée.

- **Origine** : même demande : une partie privée « avec des paramètres spécifiques, où pourront s'inscrire uniquement ceux qui sont invités », au
  « lancement […] manuel ».
- **Paramètres** : nom, durée d'un tour, nombre de joueurs, mondes par joueur. L'administrateur invite par adresse ; un compte est créé au
  besoin. Les autres joueurs ne voient pas que la partie existe.
- **Départ** : manuel, avec tous les inscrits, entre 7 et 24. Les joueurs n'y donnent donc pas de minimum. Elle peut aussi être annulée.
- **Retrait** : l'administrateur retire un inscrit de toute partie non commencée. Le joueur est prévenu et ne peut pas s'y réinscrire,
  sauf s'il est de nouveau autorisé ou invité.
- **Administrateur** : le premier est désigné à l'ouverture du site, par la commande `ouvrir` ; les autres, selon NBL-D407.
- **Tests** : `tests/site/test_lobby.py`.

## NBL-D407 — Autres administrateurs et adresses bloquées (acceptée le 24 décembre 2026)

- **Origine** : demande du propriétaire après la mise en ligne : « un mécanisme pour qu'un admin puisse bloquer des emails » et
  « d'autres admins ».
- **Administrateurs** : un administrateur en ajoute un par son adresse et peut retirer les autres. Tous ont les mêmes droits. Personne
  ne se retire soi-même : il en reste toujours un. La commande `administrateur` du service rétablit une adresse écartée ou bloquée.
- **Blocage** : une adresse, connue ou non, ne reçoit plus ni lien ni aucun courriel ; ses sessions sont fermées et ses courriels en
  attente effacés. Elle quitte les parties ouvertes aux inscriptions, sans courriel. Une partie déjà lancée garde son joueur, qui ne peut plus
  donner d'ordres : le retirer changerait la partie des autres.
- **Discrétion** : la page de connexion répond la même chose à une adresse bloquée qu'à une autre.
- **Limites** : un administrateur ne se bloque pas sans perdre d'abord ce droit. Le blocage vise une adresse exacte, pas la personne,
  qui peut revenir avec une autre. Débloquer ne rend pas les inscriptions perdues.
- **Base existante** : la table des adresses bloquées s'ajoute à la réouverture.
- **Tests** : `tests/site/test_lobby.py`.

## NBL-D408 — Départ forcé et tours clos par un administrateur (acceptée le 25 décembre 2026)

> **Remplacée en partie par NBL-D513**, le 28 décembre 2026 : l’arbitre clôt les tours de toute partie ; sans arbitre, rien ne change pour une partie lancée de force.
> **Et par NBL-D515**, le même jour : une IA joue les places vides.

- **Origine** : demande du propriétaire, « pour pouvoir tester » : « forcer le démarrage d'une partie, même avec un seul inscrit », avec
  « un univers pour 7 personnes ». Puis, sur proposition, un bouton « clore le tour maintenant ».
- **Départ** : un administrateur force le départ d'une partie publique ou privée dès un inscrit. Tous les inscrits commencent, quel que soit
  leur minimum ; leur courriel de départ le dit. Si le nombre d'inscrits a changé depuis l'affichage, rien ne part. Si la partie est
  publique, la suivante ouvre aussitôt.
- **Clore un tour** : seulement dans une partie lancée de force. L'échéance du tour est avancée à maintenant, dans l'état enregistré de la
  partie, puis la clôture suit le chemin habituel : gel, résolution, publication, avis. Les dépôts reçus comptent et le rejeu reste
  identique. Le tour suivant dure un tour entier.
- **Places vides** : le moteur demande sept classes. Sous sept inscrits, un « Absent » tient chaque classe restante. Il n'a pas de compte,
  ne donne jamais d'ordres et ne reçoit rien. Pour le reste, c'est un joueur comme un autre : il a son départ, compte dans la partie et
  peut être attaqué. Aucune règle du moteur ne change.
- **Dernier tour** : la moyenne des inscrits, sans que les absents la déplacent.
- **Tests** : `tests/site/test_lobby.py`.

## NBL-D412 — Qui a rendu ses ordres, avant de clore un tour (acceptée le 25 décembre 2026)

- **Origine** : demande du propriétaire : « Au moment de forcer la fin d'un tour, il faut afficher la liste des joueurs et signaler ceux qui ont
  rendu leurs ordres ou non. »
- **Écran** : la page d'administration d'une partie en cours, pour qui peut en clore un tour (NBL-D513), liste les joueurs, ceux qui n'ont rien rendu d'abord, avec le nombre et
  l'heure du dernier envoi. La confirmation rappelle combien n'ont rien rendu. Le contenu des ordres et les brouillons ne sont jamais montrés.
- **Tests** : `tests/site/test_lobby.py`.

## NBL-D418 — Demandes de lien protégées et suppression de compte (acceptée le 25 décembre 2026)

> **Remplacée, en tout ou en partie, par NBL-D424.**

- **Origine** : revue globale du 25 décembre 2026, constat 4 ; le propriétaire, le même jour : la création de compte reste ouverte,
  avec une protection contre les robots et une limite des demandes de connexion par unité de temps.
- **Robots** : le formulaire pose une addition écrite en lettres, à répondre en chiffres, et porte un champ caché qu'une personne ne
  remplit pas. Champ rempli : la réponse habituelle s'affiche et rien ne part. Mauvaise réponse, formulaire de plus de 30 minutes ou
  déjà envoyé : une nouvelle question. Aucun service extérieur, aucun script, aucun témoin de plus.
- **Limite** : 8 demandes par 10 minutes et 30 par jour pour un même visiteur, quelle que soit l'adresse de courriel demandée et que
  la réponse soit bonne ou non ; au-delà, réponse 429. Un visiteur est une adresse IPv4 ou un réseau IPv6 /64, lu dans la dernière
  adresse de `X-Forwarded-For`, que le serveur HTTP du service doit laisser passer : par défaut, il l'efface. Les limites antérieures restent : une demande par minute et par adresse de courriel, 60 comptes
  nouveaux par heure et 200 par jour pour le site.
- **Compte** : l'écran « Mon compte » dit ce que le site garde. La personne supprime son compte elle-même : adresse effacée, sessions
  et liens fermés, inscriptions aux parties non commencées retirées. Refusé à un administrateur et pendant une partie en cours. Une
  partie terminée garde le pseudonyme et ce qui y a été joué, rattachés à un compte sans adresse.
- **Limites** : la question arrête les robots ordinaires, pas un attaquant qui vise ce site ; la limite par visiteur et celles du site
  bornent alors les envois. Question et comptes par visiteur sont en mémoire : un redémarrage les oublie. Plusieurs personnes derrière
  une même adresse partagent la limite. Les notes et messages d'une partie terminée ne sont pas effacés à la suppression du compte.
- **Accessibilité** : la question demande un petit calcul, sans autre voie ; une personne que le calcul gêne doit se faire aider ou
  demander un lien à un administrateur (`lien`). À revoir si un joueur le signale. Un joueur retiré d'une partie par l'administrateur
  peut supprimer son compte et en recréer un : pour l'écarter, l'administrateur bloque son adresse.
- **Tests** : `tests/comptes/test_access.py` (question, champ piège, limite, visiteur), `tests/site/test_lobby.py` (`test_supprimer_son_compte`,
  `test_mon_compte_et_sa_suppression`).

## NBL-D419 — Fin de partie : classement complet, courriel final, résultats gardés (acceptée le 25 décembre 2026)

- **Origine** : le propriétaire, le 25 décembre 2026, après le constat que le courriel final annonçait un classement que le site ne
  montrait pas : « OK pour l'écran de fin de partie », « il faut un email de fin de partie pour tous les joueurs ».
- **Change NBL-D302** : une fois le dernier tour publié, tous les joueurs de la partie lisent le classement complet : place,
  pseudonyme, classe et points de chacun, et les points tour après tour. Pendant la partie, rien ne change : chacun ne voit que son score.
- **Écran** : `/classement` dans la partie ; l'accueil d'une partie terminée y mène. Vainqueur nommé ; à égalité de points, même
  place, sans départage (NBL-D302). L'administrateur voit le même classement sur la page de la partie, avec les classes.
- **Courriel** : le courriel de fin part à chaque joueur qui a un compte ; il donne sa place, le vainqueur et le classement entier.
  Une place tenue par une IA (NBL-D515) figure au classement et ne reçoit rien.
- **Résultats gardés** : à la fin d'une partie, le site garde son classement dans la base des comptes (table `result`) : il sert à
  l'historique et aux statistiques. Un compte supprimé y laisse son pseudonyme, détaché du compte (NBL-D418).
- **Limites** : la carte entière de l'univers et la relecture tour par tour ne sont pas dans ce lot. Les adresses de courriel ne
  figurent jamais au classement.
- **Tests** : `tests/site/test_lobby.py` (`test_fin_de_partie`).

## NBL-D424 — Connexion par mot de passe et courriels plafonnés (acceptée le 26 décembre 2026)

- **Origine** : le propriétaire, le 26 décembre 2026 : un système d'authentification moins exposé à quelqu'un qui saisit des adresses en
  boucle. Il a choisi « Mot de passe » parmi trois propositions. Remplace la connexion par lien de NBL-D343 et les limites du site de NBL-D418.
- **Constat** : 60 adresses en boucle depuis plusieurs centaines d'accès faisaient partir 7 200 courriels par jour. Une adresse saisie
  devenait un compte et n'était plus comptée comme nouvelle.
- **Connexion** : adresse et mot de passe, sans courriel. Un lien par courriel sert seulement à choisir un mot de passe : création de
  compte (valable un jour), oubli (une heure), invitation (sept jours). Une adresse saisie ne devient un compte qu'à ce choix.
- **Plafonds**, gardés dans la base et comptés sur une période glissante : création, une par jour et deux par 30 jours pour une adresse, 60 par
  jour pour le site ; oubli, un par heure et trois par jour, 60 par jour pour le site ; invitation, une par adresse et par partie, 100
  par jour. Un compte sans mot de passe suit les plafonds de la création. Les avis de partie ne comptent pas. Au plafond, les
  administrateurs reçoivent un courriel par jour. L'écran répond la même chose pour toutes les adresses.
- **« Ne plus m'écrire »** : lien des courriels envoyés à une adresse sans compte ; il la bloque comme le ferait un administrateur, qui peut
  la débloquer. Sans effet une fois le compte confirmé : un joueur ne s'écarte pas lui-même par erreur.
- **Mots de passe** : 12 à 128 caractères, sans composition imposée ; refusés s'ils figurent parmi les plus courants ou se devinent
  aisément. L'OWASP recommande 15 caractères sans second facteur ; 12 est un compromis pour un jeu. Empreinte scrypt (N=2^14, r=8, p=5) avec
  un sel par compte, deux calculs à la fois. Changer ou remplacer le mot de passe ferme les autres sessions.
- **Essais** : 10 par quart d'heure et 50 par jour pour une adresse, 30 par 10 minutes et 300 par jour pour un visiteur ; un essai juste ne
  compte pas. Un formulaire envoyé depuis un autre site est refusé (`Sec-Fetch-Site`).
- **Comptes antérieurs** : les sessions ouvertes restent ; l'accueil propose de choisir un mot de passe. Les liens déjà envoyés ne valent plus.
- **Limites** : un attaquant patient peut encore atteindre le plafond de 60 créations et fermer les inscriptions jusqu'au lendemain ; les
  joueurs inscrits et les invitations n'en souffrent pas. Qui connaît l'adresse d'un joueur peut suspendre sa connexion par des essais
  faux ; « Mot de passe oublié » la rétablit. Les essais sont comptés en mémoire : un redémarrage les oublie.
- **Tests** : `tests/comptes/test_access.py`, `tests/site/test_lobby.py` (`test_creations_de_compte_limitees`, `test_invitations_plafonnees`,
  `test_entrer_par_une_invitation`, `test_compte_d_avant_les_mots_de_passe`).

## NBL-D428 — Archiver ou supprimer une partie terminée (acceptée le 26 décembre 2026)

- **Origine** : même demande, « archiver ou supprimer une partie finie ».
- **Qui** : les administrateurs, sur la page d'une partie terminée. Une partie en cours ne s'archive ni ne se supprime.
- **Archiver** : la partie quitte l'accueil de ses joueurs et la liste principale de l'administration, et sa mémoire est libérée. Rien n'est effacé :
  elle se relit depuis « Historique » et se remet dans les listes.
- **Supprimer** : sans retour depuis le site, confirmé en tapant le nom de la partie. L'administrateur garde ou efface aussi le classement final ;
  gardé, il compte toujours dans l'historique et les statistiques. Les inscriptions partent aussitôt, les fichiers dans la minute ; un
  effacement manqué est repris, et il attend la fin d'une copie automatique en cours. Une
  copie lancée à la main au même moment peut échouer, sans rien laisser de partiel : la relancer.
- **Retour arrière** : l'état est gardé dans une table à part. Une version antérieure du site lit la même base : une partie archivée y
  redevient visible, une partie supprimée y paraît annulée.
- **Limites** : les sauvegardes déjà faites contiennent encore une partie supprimée, jusqu'à leur propre effacement ; remettre une telle
  sauvegarde la fait revenir. Aucun courriel ne prévient les joueurs.
- **Tests** : `tests/site/test_lobby.py` (`ShelfTests`).

## NBL-D433 — Envois rapprochés dans une grande partie (acceptée le 26 décembre 2026)

- **Origine** : répétition générale à 24 joueurs. Au quinzième tour, huit envois simultanés faisaient attendre le dernier jusqu'à vingt secondes.
- **Cause** : chaque envoi relit deux fois la partie, et refaisait à chaque fois l'empreinte de l'instantané de tous les tours.
- **Décision** : le début de l'empreinte d'un lot, qui ne dépend que de l'instantané, ne se calcule qu'une fois par instantané. Un tour inchangé est reconnu
  à la taille et à l'empreinte SHA-256 de son texte, au lieu d'une comparaison caractère par caractère (NBL-D403).
- **Sans effet** sur les empreintes elles-mêmes, le format du fichier et les contrôles.
- **Tests** : `tests/partie/test_reprise_partielle.py`.

## NBL-D490 — Page des utilisateurs (acceptée le 27 décembre 2026)

- **Origine** : demande du propriétaire : « Il faudrait qu'un administrateur puisse administrer les utilisateurs (liste, rôles, blocage). Une page dédiée. »
- **Liste** : `/admin/utilisateurs`, réservée aux administrateurs, montre chaque compte qui a une adresse et les adresses bloquées sans compte : rôle, état, nombre
  d'inscriptions, de parties en cours et terminées. Recherche par morceau d'adresse et filtre. Les comptes supprimés et les joueurs des parties importées, sans adresse, n'y sont pas.
- **Fiche** : les parties de la personne avec son pseudonyme, comme les pages de partie les montrent déjà aux administrateurs, jamais sa classe ni ses ordres. Les actions y sont, avec leurs effets.
- **Rôles** : lecture retenue, les deux rôles existants, joueur et administrateur. Aucun rôle nouveau. Les règles de NBL-D407 ne changent pas.
- **Déplacé** : les sections « Administrateurs » et « Adresses bloquées » quittent `/admin` pour cette page.
- **Traces** : chaque changement de rôle ou blocage est écrit dans le journal du service, par numéros de compte. La recherche part en POST pour que l'adresse cherchée n'entre pas dans les journaux d'accès.
- **Tests** : `tests/site/test_lobby.py` (`test_liste_et_fiche_des_utilisateurs`, `test_administrateurs_et_blocage_par_les_ecrans`).

## NBL-D495 — Débloquer et changer un rôle depuis la liste (acceptée le 27 décembre 2026)

- **Origine** : le propriétaire : « pouvoir débloquer un joueur et changer les rôles dans les deux sens ». Complète NBL-D490.
- **Liste** : un bouton débloque, un autre rend administrateur ou redonne le rôle de joueur, et ramène à la liste. Bloquer passe par la fiche, qui dit d'abord ce qui arrivera dans chaque partie de la personne.
- **Inchangé** : personne ne change son propre rôle, et les droits se vérifient sur le serveur à chaque demande.
- **Téléphone** : chaque utilisateur se lit en fiche, ses actions toujours à l'écran.
- **Tests** : `tests/site/test_lobby.py` (`test_debloquer_et_changer_de_role_depuis_la_liste`).

## NBL-D499 — Un arbitre par partie (acceptée le 27 décembre 2026)

- **Origine** : le propriétaire : « Chaque partie doit avoir un arbitre (un administrateur). L'arbitre peut visualiser une partie en cours (c'est le seul, même vue que pour l'historique). » Puis : « L'arbitre doit être défini avant le lancement
  de la partie. Sinon, l'arbitre est un des administrateur qui n'est pas inscrit à la partie. »
- **Choix** : dans la page d'administration de la partie, jusqu'au départ, parmi les administrateurs qui n'y sont pas inscrits. Qui crée une partie privée en est l'arbitre. Sans choix, un administrateur non inscrit est désigné d'office,
  celui qui en arbitre le moins ; les parties déjà en cours en reçoivent un de la même façon.
- **Après le départ** : il ne change plus, pour que personne ne se nomme arbitre afin de voir une partie en cours. Seule exception : il n'est plus administrateur, est bloqué ou supprime son compte ; un autre est alors désigné d'office,
  et tous les administrateurs en sont prévenus par courriel, l'ancien arbitre aussi. Qui vient de retirer le rôle d'administrateur à l'arbitre ne prend sa place que s'il est le seul possible.
- **Jouer et arbitrer** s'excluent : un arbitre qui s'inscrit cède sa place. Si tous les administrateurs sont inscrits, la partie se joue sans arbitre et l'administration le signale.
- **Ce qu'il voit** : les tours joués, comme dans NBL-D498. Jamais les ordres du tour ouvert, ni les messages entre joueurs, ni les notes, ni les brouillons. Les joueurs en sont prévenus à l'inscription et dans « Mon compte ».
- **Technique** : pages à part (`/arbitre/N/`), droit vérifié à chaque demande ; table `referee` à part, sans effet sur une version antérieure.
- **Tests** : `tests/site/test_arbitre_et_historique.py`.

## NBL-D500 — Messages de l'arbitre (acceptée le 27 décembre 2026)

- **Origine** : le propriétaire : « L'arbitre doit aussi pouvoir envoyer un message à un joueur. »
- **Écran** : l'arbitre choisit un joueur et lui écrit. Le joueur le lit dans « Messages », onglet « Arbitre », même en mode CRUEL et une fois la partie finie. Le message est signé « Arbitre », sans nom ni adresse.
- **Réponse** : le joueur peut répondre, sans pouvoir ouvrir la conversation lui-même ; 20 réponses en 24 heures au plus.
- **Courriel** : aucun ; remplacé par NBL-D501.
- **Tests** : `tests/site/test_arbitre_et_historique.py`.

## NBL-D501 — Courriel et envoi à tous de l'arbitre (acceptée le 27 décembre 2026)

- **Origine** : le propriétaire : « Si l'arbitre envoie un message, il faudrait envoyer un courriel (généralement un message important). Il faut qu'il puisse également envoyer un message à tous les joueurs. » Complète NBL-D500.
- **Courriel** : un par message et par joueur, avec le texte entier et un lien vers la partie. Il ne montre ni l'adresse de l'arbitre, ni les autres destinataires. La réponse se fait sur le site ; elle n'envoie pas de courriel à l'arbitre.
- **Tous les joueurs** : première ligne de la liste. Chacun reçoit le message dans sa propre conversation et peut y répondre ; tous le reçoivent, ou aucun.
- **Second clic** : un message identique, déjà le dernier envoyé à ce joueur depuis moins de dix minutes, ne repart pas.
- **Panne de l'envoi** : le message reste remis sur le site, et l'arbitre en est averti. Il l'est aussi quand le joueur n'a plus de compte où écrire.
- **Tests** : `tests/site/test_arbitre_et_historique.py`.

## NBL-D513 — Créer une partie, privée ou publique (acceptée le 28 décembre 2026)

- **Origine** : le propriétaire : « La partie peut être privée ou publique. Elle s'ajoute en plus des parties déjà ouvertes en attente. On peut aussi choisir le mode. […] On peut fixer une date et une heure de début. […] Dans tous les cas les tours sont automatiques, mais l'arbitre peut forcer la fin d'un tour quand il veut. »
- **Création** : un administrateur choisit l'accès, le mode, la date et les réglages de NBL-D406. Il en est l'arbitre, sauf s'il en désigne un autre ou s'y inscrit (NBL-D499). Choisir CRUEL décoche la diplomatie, qui peut être recochée ; huit joueurs y restent requis.
- **Départ** : à la date prévue, même si la partie est pleine avant. S'il manque des joueurs, les inscrits et l'arbitre sont prévenus une fois, et elle part dès qu'elle les réunit, comme en NBL-D405. Sans date, une partie publique part une fois pleine, une partie privée à la main. Un administrateur change la date, lance ou force jusqu'au départ ; les inscrits et les invités sont prévenus d'une nouvelle date.
- **Écartés** (choix du projet) : une partie créée n'a pas de suivante. Qui voulait plus de joueurs perd son inscription et le sait par courriel.
- **Clore un tour** : l'arbitre, dans toute partie. Sans arbitre, un administrateur, seulement dans une partie lancée de force : ailleurs, il jouerait en décidant de l'échéance des autres.
- **Stockage** : tables `created` et `closing`. Une version antérieure du site lit une partie créée comme privée et standard : ne pas y revenir tant qu'une partie créée publique ou CRUEL attend des joueurs.
- **Heure** : saisie et montrée à l'heure de l'appareil, envoyée en UTC ; sans script, le champ est en UTC.
- **Tests** : `tests/site/test_creation_d_une_partie.py`.

## NBL-D514 — Nom de chaque partie (acceptée le 28 décembre 2026)

- **Origine** : le propriétaire : « Il faut un champ pour la création d'une partie à la main, et juste "Partie X" où X est le numéro de la partie pour les parties automatiques, mais ça doit être éditable pour toutes les parties. »
- **Nom** : saisi à la création par un administrateur ; « Partie X » pour une partie ouverte d'office, standard ou CRUEL. X est le numéro de la partie sur le site, celui de son adresse. Une partie nommée avant cette règle garde son nom. Deux parties peuvent porter le même nom : le site les distingue par leur numéro.
- **Mode** : le nom ne le dit pas ; la page de connexion et les courriels d'inscription et de départ ajoutent « CRUEL ».
- **Renommer** : tout administrateur, sur la page de la partie, quel que soit son état. Le nom paraît aussitôt partout, sans courriel aux joueurs (choix du projet).
- **Technique** : le fichier de la partie garde le nom du départ, dont le moteur tire son hasard et auquel se rattachent les carnets. Les écrans demandent le nom actuel au site.
- **Tests** : `tests/site/test_nom_d_une_partie.py`.

## NBL-D515 — Une IA tient les places vides (acceptée le 28 décembre 2026)

- **Origine** : le propriétaire : « Intégrer une IA spécifique pour pouvoir prendre la place d'un joueur », sans « dépendre d'une IA externe ». Il a choisi sur proposition une IA entraînée. Le remplacement d'un joueur qui abandonne reste à décider.
- **Places** : celles d'un départ forcé, en standard et en CRUEL. Elle s'appelle « IA 1 », « IA 2 »… Elle figure au classement, ne compte pas dans les statistiques et ne répond à aucun message. Elle remplace les « Absents », qui ne jouaient pas ; ceux d'une partie commencée jouent dès le tour ouvert à la mise en service. Une partie déjà finie garde leur nom d'« Absents » au classement.
- **Équité** : elle ne connaît que son rapport et sa fiche, et ses ordres passent le contrôle de tous. Elle ne devine pas le dernier tour d'une partie standard. Elle ne tire rien au sort.
- **Méthode** : un petit réseau de neurones note chaque ordre possible ; ses réglages tiennent dans `ia/reglages.json`. Les premiers imitent un programme d'essai qui comparait ses ordres dans le moteur ; des parties contre elle-même les ont améliorés (`outils/entrainement_ia.py`). S'y ajoutent, par classe et pour le mode CRUEL, des goûts : ce que vaut pour elle chaque trait d'un choix. Les cartes d'entraînement couvrent toutes les tailles permises : à 7 joueurs seulement, le progrès se perdait presque entier à 24.
- **Panne** : une erreur est journalisée et le tour passe quand même. La place est reprise au passage suivant du site ; la page d'administration compte les IA sans ordres.
- **Départs** (29 décembre 2026) : une flotte garnie pendant le tour part le même tour, comme chez les joueurs. L'IA l'ignorait et ne prenait aucun monde au tour 1.
- **Face aux humains** : comparée aux 344 joueurs de treize parties d'origine, mêmes départs et mêmes classes, sur les quatre premiers tours. Au quatrième, elle a 98 % de leurs points et 16 mondes au lieu de 17.
- **Positions réelles** (29 décembre 2026) : sur proposition du propriétaire, l'IA reprend la place de chaque joueur dans de vraies parties, pendant quatre tours, les autres rejouant leurs ordres. Elle s'étendait autant que les joueurs mais marquait peu de points de classe. Elle a reçu les coups qui lui manquaient : déclarer le Jihad, livrer en plusieurs fois, piller en construisant, mettre en valeur puis repartir. Ses goûts ont été appris sur ces positions et sur des parties entières. Des parties mises de côté mesurent le progrès : sur Ombres, l'IA fait aussi bien que le joueur 74 fois sur 100, au lieu de 65.
- **Durée jugée** : quatre tours seuls apprenaient à sacrifier la suite. L'entraînement compte aussi la croissance à venir et des parties entières, et chaque classe se contrôle sur des parties entières.
- **Archives** : les parties réelles contiennent des noms ; ni elles, ni les programmes qui les lisent n'entrent dans ce dépôt.
- **Limites** : ni alliances, ni transport de trésors. Le Marchand livre bien moins que les joueurs, qui chargent aussi des MP chez leurs partenaires. Les joueurs rejoués ne réagissent pas à l'IA.
- **Tests** : `tests/ia/test_joueur_virtuel.py`, `tests/site/test_lobby.py`.

## NBL-D516 — Tutoriel jouable hors du hall (acceptée le 29 décembre 2026)

Un débutant doit pouvoir essayer les vrais ordres et lire leurs effets seul, à son rythme.
Le site confie `/tutoriel` au [guide](../guides/tutoriel.md) après connexion. Chaque scénario garde une partie par compte sous `tutoriels/`.
Les écrans et le moteur reçoivent des comptes fictifs. Le guide suit les lectures, le brouillon et l’envoi sans imposer d’ordre.
Le joueur clôt lui-même. Le hall ignore cette partie, y compris pour les classements du site, les échéances et le courrier.
On peut refaire le dernier tour. Un scénario modifié ou trente jours sans visite font repartir du début.
Les essais de `tests/tutoriel/` et `tests/browser/recette_tutoriel.test.cjs` couvrent le parcours, l’isolement et la reprise.
