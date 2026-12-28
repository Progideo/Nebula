# Sauvegarde et reprise

Fichiers de partie, rejeu, mémoire, copies. [Toutes les décisions](README.md).

## NBL-D329 — Lot S2, bloc 0 : vérification d'une partie par rejeu, hors reprise (acceptée le 23 décembre 2026)

- **Sources** : `docs/reprise-durable.md` (Résolution : « S'il a été commité, aucun calcul du moteur et aucun tirage
  supplémentaire ne sont exécutés » ; « L'empreinte détecte la corruption ordinaire, pas une réécriture délibérée ») ;
  AGENTS.md (rejeu à entrées et aléa identiques) ; `docs/dossier-rejeu.md` ; NBL-D328.
- **Décision** : `restore`, `_read`, `_apply` et toute lecture n'exécutent jamais le moteur, comme avant. Une opération
  séparée, `replay_verification.verify_game(partie)`, lancée à la demande par l'exploitation ou les tests, refait
  chaque tour résolu, publié ou non, depuis l'instantané, le lot gelé et le plan de tirages (injecté ou graine), et
  compare le résultat entier au résultat stocké : mêmes classes, mêmes champs, tuples dans le même ordre.
- **Compte rendu** : par tour, `conforme`, `divergent` (`resultat_different` ou `levee_du_moteur`) ou `non_resolu`.
  Ni graine, ni ordre, ni identifiant d'objet ou de joueur, ni message du moteur.
- **Lecture seule** : un `SELECT` du dernier état commité ; aucun verrou d'écriture, rien n'est écrit, publié ni
  notifié. Aucun autre module n'importe celui-ci : ni reprise, ni runner, ni web, ni lanceur.
- **Tous les profils** : l'opération ne change ni n'enregistre rien ; un verdict faux ne pourrait bloquer aucune partie.
  Mesuré sans divergence sur 93 profils (NBL-D331).
- **`arbitration_replay` non réutilisé** : un dossier ne prend qu'un tour publié et compare une empreinte JSON, qui ne
  distingue pas deux classes aux mêmes champs. La vérification lit l'état déjà validé par la reprise. Elle appelle le
  moteur par `publication.resolve_turn`, le nom que remplacent les tests qui interdisent tout recalcul.
- **Lecture écartée : rejeu à la réouverture** (proposition de NBL-D328). Il relancerait le moteur sur des tours
  commités, contre le contrat de reprise et contre `FinaleDurableTests.test_cycle_planifie_du_dernier_tour`. Une partie
  honnête deviendrait aussi illisible dès que le moteur changerait.
- **Limites** : le verdict vaut pour le moteur qui vérifie. Un tour résolu par une version dont une règle a été corrigée
  sur place (NBL-D55) sortira divergent sans fraude ; le fichier ne garde pas la version du code. Une vérification lit
  toute la partie. Un état que la reprise refuse lève `DurabilityError`, sans compte rendu. Le reste : NBL-D331.
- **Tests** : `test_verification_par_rejeu.CompleteGameTests` (partie réelle, lecture seule, absence d'appel, contrefaçon,
  ordre, levée du moteur, état refusé), `OtherProfileTests.test_plan_injecte_et_graine`.

## NBL-D330 — Lot S2, bloc 0 : l'instantané suivant est celui que le résultat dérive (acceptée le 23 décembre 2026)

- **Sources** : NBL-D171, T09z, lots M2, M7, R3 (registres déjà tenus de suivre « exactement le résultat officiel ») ;
  `docs/reprise-durable.md` (« liens incohérents entre étapes » refusés).
- **Défaut** : `GameTurns.open`, par où passent l'ouverture et la reprise, comparait au résultat N les registres de
  l'instantané N+1, mais ni les mondes, ni les flottes, ni les joueurs. Six falsifications sur six acceptées à la
  reprise : MP +5, VP +3, ordre des mondes, VC +5, score +100, ATT +1.
- **Décision** (`complet/1` seulement) : l'instantané N+1 doit être égal à `result.following_snapshot(instantané N,
  résultat N, révision)`, ordre compris ; sinon `instantane_different_du_resultat` (à la reprise : `etat_corrompu`).
  `next_turn.next_snapshot` appelle la même fonction, extraite sans changement. C'est une copie de champs : le moteur
  n'est pas lancé (vérifié par un test qui le remplace).
- **Instantanés légitimes différents** (établi par lecture du code) : la révision et l'échéance, choisies par
  l'orchestrateur, restent libres. La première ouverture n'a pas de résultat antérieur : aucun contrôle. Après le
  dernier tour, rien ne s'ouvre (`partie_terminee`). `run_scheduled_cycle` et `open_next` passent par `next_snapshot`.
  `DurableGame.open` accepte un instantané fourni par l'appelant, mais aucune opération d'arbitre ne modifie l'état
  entre deux tours. Si une telle correction est un jour voulue dans `complet/1`, elle devra être enregistrée et tracée :
  l'ouverture la refuse aujourd'hui.
- **Autres profils : même faille, non corrigée** (consigne : profils existants inchangés). Mesure dans la suite
  existante, sur les 76 ouvertures suivantes de 48 profils : les 76 instantanés réels sont égaux à la dérivation ; 442
  falsifications sur 447 sont acceptées à la reprise. Les 5 refus portent sur les VC d'une flotte, dans trois profils à
  trésors (`contenants_de_tresors_differents_du_resultat`, lu dans le code). Étendre le contrôle reste une décision à prendre.
- **Tests** : `CompleteGameTests.test_instantane_suivant_falsifie` (huit falsifications, deux tours),
  `test_ouverture_d_un_instantane_non_derive`, `test_resultat_sans_le_score_d_un_joueur`,
  `OtherProfileTests` (ouverture inchangée hors de `complet/1`).

## NBL-D340 — Reprise allégée : intégrité du fichier, sans recalcul des règles (acceptée le 23 décembre 2026)

- **Origine** : plan simplifié validé par le propriétaire, qui a aussi validé le retrait des tests correspondants.
- **Décision** (tous les profils) : la reprise ne recalcule plus aucune règle du jeu et ne cherche plus à reconnaître un
  résultat falsifié par quelqu'un qui aurait réécrit la base et son empreinte. Ce cas n'est pas une menace retenue : qui
  peut réécrire la base du serveur peut aussi réécrire le programme.
- **Restent contrôlés** : empreinte et version du fichier, schéma fermé de types, dépôts et reçus, gel du lot, accord,
  plan de tirages, identité du résultat (partie, tour, révision, profil, joueurs), concordance des tirages, type et
  rattachement des rapports, instantané suivant (NBL-D330).
- **Demeure** : un tour enregistré n'est jamais recalculé par une lecture ou une reprise. La vérification par rejeu
  (NBL-D329) refait la partie à la demande et détecte un résultat qui s'écarte des règles.
- **Remplace** les parties « point de reprise » des décisions antérieures qui citent une fonction `_valid_*` de
  `partie/checkpoint.py`, dont NBL-D162, NBL-D186 à D190, NBL-D225 à D232, NBL-D249, NBL-D267, NBL-D297, NBL-D309 à D312, NBL-D324
  à D328, NBL-D331 et NBL-D332, et la part « reprise » de NBL-D333, NBL-D334 et NBL-D337. Leurs règles de jeu ne changent pas.
- **Tests** : `tests/partie/test_durable.py`, `tests/partie/test_verification_par_rejeu.py`, `tests/partie/test_depot_et_reprise_cargaisons.py`.

## NBL-D403 — Une partie rouverte ne relit que ce qui a changé (acceptée le 24 décembre 2026)

- **Origine** : à 24 joueurs, chaque dépôt et chaque étape d'un tour relisaient et réécrivaient tous les tours joués.
- **Décision** : le processus garde la dernière lecture de chaque tour avec son texte exact. Un tour dont le texte est identique, caractère
  pour caractère, n'est ni décodé ni recontrôlé ; l'écriture reprend ce texte si le tour est fait des mêmes objets immuables. Un
  instantané déjà admis n'est pas contrôlé une seconde fois. L'empreinte du fichier est toujours vérifiée en entier.
- **Plusieurs parties** (NBL-D404) : le processus garde ainsi quatre parties, les dernières lues.
- **Sans effet** sur le format du fichier, les règles et la reprise après redémarrage, qui relit tout une fois.
- **Tests** : `tests/partie/test_reprise_partielle.py`.

## NBL-D417 — Copie quotidienne et alerte de tour en panne (acceptée le 25 décembre 2026)

- **Origine** : revue globale du 25 décembre 2026, constats 2 et 3 ; correction demandée par le propriétaire le même jour.
- **Copie** : le service copie chaque jour le dossier servi, site ou partie seule, dans `sauvegardes/` à côté de lui, et garde les
  sept dernières copies (`NEBULA_SAUVEGARDES`, `0` pour aucune). Il n'efface que les copies qu'il a nommées. Le jour est compté en UTC.
- **Alerte** : au premier échec du passage d'un tour, les administrateurs du site reçoivent un courriel, un seul par partie et par
  tour ; de même une fois par jour si la copie échoue. Les joueurs ne sont pas prévenus : le site réessaie seul.
- **Limites** : la copie reste sur le même disque ; la sortir du serveur est une tâche de l'hébergeur (`docs/hebergement.md`).
  Une partie seule, sans administrateur, n'a que le journal. Une panne qui arrête tout le service n'envoie rien.
- **Tests** : `tests/site/test_lobby.py` (`test_copie_du_jour`, `test_deux_parties_avancent_et_une_panne_ne_bloque_pas_l_autre`).

## NBL-D422 — Alerte si aucune copie ne quitte le serveur (acceptée le 25 décembre 2026)

- **Origine** : le propriétaire, le 25 décembre 2026, d'accord pour un courriel aux administrateurs quand aucune copie n'est partie vers
  l'espace de sauvegarde externe depuis deux jours.
- **Partage** : le script d'envoi appartient au serveur et n'est pas dans ce dépôt ; ses accès n'approchent pas du conteneur. Il écrit
  seulement un témoin, l'heure de son dernier succès, à côté du dossier servi. Le service le lit chaque heure et n'y écrit jamais.
- **Alerte** : un courriel par jour tant que le dernier succès a plus de deux jours, et un
  courriel différent si le témoin est illisible ou daté du futur ; le journal le dit aussi. Sans témoin,
  aucune alerte : un serveur qui n'envoie rien ailleurs n'est pas en panne.
- **Limites** : l'alerte suit la boucle des copies, donc pas si `NEBULA_SAUVEGARDES=0`. Elle dit que l'envoi a réussi, pas que la copie
  distante se restaure. Un témoin effacé arrête la surveillance.
- **Tests** : `tests/site/test_lobby.py` (`test_copie_externe_en_retard`, `test_la_boucle_des_copies_surveille_les_envois`).

## NBL-D431 — Une page ne redemande plus l'empreinte du fichier (acceptée le 26 décembre 2026)

- **Origine** : même répétition. La carte ralentissait à chaque tour : environ une seconde au tour 17 d'une partie à 7 joueurs, avec huit joueurs actifs en même temps.
- **Cause** : l'empreinte est rangée après tout l'état. SQLite parcourt donc le fichier pour la lire, et une page la demandait une quarantaine de fois.
- **Décision** : une connexion gardée ouverte demande à SQLite si une autre connexion a écrit (`PRAGMA data_version`). L'empreinte n'est lue que dans ce
  cas. Un fichier remplacé est reconnu à son identité sur le disque.
- **Tests** : `tests/ecrans/test_board_web.py` (`test_une_page_relit_la_partie_seulement_apres_une_ecriture`).

## NBL-D432 — Mémoire d'une longue partie (acceptée le 26 décembre 2026)

- **Origine** : même répétition, partie à 24 joueurs dans un conteneur limité à 1 Go. La mémoire croissait à chaque tour.
- **Décision** : dans un tour relu, les valeurs exactement pareilles ne sont gardées qu'une fois ; l'identité des parties sert de clé, pour ne jamais confondre
  `1` et `true`. Le texte exact des tours (NBL-D403) est gardé
  compressé, et la lecture et l'écriture ne recopient plus l'état entier entre chaque étape. Le conteneur limite les réserves de mémoire du système (`MALLOC_ARENA_MAX=2`).
- **Sans effet** sur le format du fichier ni sur les contrôles de la reprise.
- **Tests** : `tests/partie/test_reprise_partielle.py`.

## NBL-D434 — Une seule relecture de partie à la fois (acceptée le 26 décembre 2026)

- **Origine** : répétition générale à 24 joueurs. Au tour 25, quand huit joueurs envoient ensemble, la mémoire du conteneur montait par pointes à environ 680 Mo ;
  une partie de quarante tours aurait dépassé la limite de 1 Go.
- **Cause** : le texte entier de la partie était présent jusqu'à huit fois, dans l'envoi en cours, les relectures et la boucle des échéances.
- **Décision** : le processus ne relit ou n'écrit qu'une partie à la fois, et ne garde que l'empreinte du texte après l'avoir lu. Les envois attendent ainsi
  leur tour dans le processus, sans tomber sur le délai de trente secondes de SQLite. Une page déjà à jour ne relit rien et n'attend pas.
- **Sans effet** sur le format du fichier et les contrôles.
- **Tests** : `tests/partie/test_durable.py` (`test_une_seule_relecture_entiere_a_la_fois`).
