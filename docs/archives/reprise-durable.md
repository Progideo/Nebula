# Lot 8 — Stockage durable et reprise après redémarrage

La tranche « Coloniser N » peut rouvrir une partie de recette depuis son
fichier SQLite sans ressaisie des joueurs, des ordres ou de l'aléa déjà fixé.
Le moteur Python, ses règles et ses projections ne changent pas. Le lot ne
crée pas de planificateur, d'API HTTP, de notification, ni de partie jouée.

## Sources effectivement consultées

- [Registre NBL-D04](../decisions/README.md) et [référence 2002 v1.0, § 6, T12 et T14](../regles/reference-jeu-2002.md#6-gestion-des-parties-et-tours-onr)
  pour la séparation entre gel, autorisation, résolution et publication.
- [Lot 2 v1, § 2 et § 4](https://chatgpt.com/library?file_id=libfile_fde3_f-5e88d12bdf008191ab89ce9037e17ce5_72ea1bff1f588191993ad969985db4cb&account_id=personal)
  pour le rejeu sur les mêmes entrées et tirages. [Lot 4 v0, §§ 3–4 et 6](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal)
  pour les attendus de reprise et le maintien des droits. [Lot 3 v0, parcours et confidentialité](https://chatgpt.com/library?file_id=libfile_fde3_f-989f77370090819197a7b2490647cbca_72ea1bff1f588191993ad969985db4cb&account_id=personal).
- [AGENTS.md](../../AGENTS.md), les guides [règles](../../.agents/skills/nebula-regles/SKILL.md),
  [recette](../../.agents/skills/nebula-recette-tours/SKILL.md),
  [exploitation](../../.agents/skills/nebula-exploitation/SKILL.md) et
  [visibilité](../../.agents/skills/nebula-visibilite/SKILL.md).
  [Lot 6, publication et diplomatie](publication-diplomatie.md) et
  [lot 7, clôture et autorisation](cloture-onr.md), rouverts depuis `4c99e43`.

## Contrat

`DurableGame.create` produit un fichier neuf. Le premier point est écrit et
fermé dans un répertoire temporaire privé du même volume avant d'être
installé sous son nom définitif, sans écraser de fichier existant. Une
erreur SQLite avant ce point ne laisse pas un fichier vide à ce nom. Le
volume local doit prendre en charge les liens physiques.
`DurableGame.reopen` exige
un fichier existant et l'horloge UTC du serveur. Il ne demande pas les
données de la partie ni les paramètres d'aléa déjà enregistrés. Utiliser une
connexion par instance et par fil d'exécution, puis la fermer, par exemple
avec un bloc Python `with`. L'accès joueur garde le contrat de
`GameTurns`, avec son compte déterminé par le transport authentifié.

Le checkpoint JSON v1 a un schéma de types fermé et une empreinte
d'intégrité. Il contient la configuration, les comptes et pseudonymes, le
rapport initial de chaque joueur et une entrée par tour ouvert. Sont
enregistrés les dépôts courants et leurs reçus, l'instantané initial, la
première observation de l'échéance, la référence du gel et les ONR, l'accord
éventuel, le plan de tirages, le résultat officiel privé et les rapports
publiés. Le lot moteur est reconstitué à partir des dépôts gelés et son
identité est contrôlée avant de restaurer un accord ou un résultat. Aucun
verrou, objet exécutable ni nom de type fourni par le fichier ne sont chargés.
Une version inconnue, une empreinte invalide ou des liens incohérents entre
étapes sont refusés. L'empreinte détecte la corruption ordinaire, pas une
réécriture délibérée de la base et de son empreinte. La reprise ne recalcule
aucune règle du jeu
([NBL-D340](../decisions/sauvegarde.md#nbl-d340--reprise-allégée--intégrité-du-fichier-sans-recalcul-des-règles-acceptée-le-23-décembre-2026)).
La [vérification par rejeu](../decisions/sauvegarde.md#nbl-d329--lot-s2-bloc-0--vérification-dune-partie-par-rejeu-hors-reprise-acceptée-le-23-décembre-2026)
est une opération distincte, lancée à la demande, qui ne fait pas partie de la reprise.

Le [tour final secret NBL-D06](../decisions/creation.md#nbl-d06--tour-final-à-la-demi-unité-acceptée-le-7-décembre-2026)
est calculé lors de la préparation. À partir du premier instantané ouvert,
ni l'ouverture du suivant ni une résolution directe ne peuvent modifier ce
numéro. La réouverture SQLite réapplique la garde sans exposer ce paramètre
dans les rapports ou les contextes de dépôt. Cela ne rend pas encore le
dernier tour jouable ni l'archivage disponible.

Les transitions suivantes relisent le dernier état sous verrou d'écriture
SQLite (`BEGIN IMMEDIATE`) puis le valident et le remplacent en un seul commit.
Un lecteur voit l'ancien état tant que le nouvel état n'est pas commité.

| Transition | Point de reprise |
| --- | --- |
| Dépôt | L'heure est mesurée sous la transaction avant l'enregistrement applicatif. Le reçu n'est renvoyé qu'après le commit. Un dépôt tardif peut mémoriser le premier franchissement de H malgré son refus. Cet effet est commité avant de rendre le refus. |
| Gel et autorisation | La clôture retrouve le même lot. Les vérifications de rôle et de référence restent celles de `GameTurns`. L'accord ne déclenche pas le moteur. |
| Aléa | `prepare_draws(tour, {clé: (borne, valeur)})` fixe, pour le lot gelé, un plan de tirages `tirage-injecte/1` dans une transaction distincte, avant tout calcul. Répéter le plan à l'identique est sans effet. Une autre valeur, un plan absent, une clé requise manquante ou une borne incohérente ne donnent pas lieu à une substitution. |
| Résolution | `resolve(tour)` ne reçoit aucun lot ou aléa alternatif. Si le résultat officiel n'a pas été commité, le moteur repart des mêmes entrées et du même plan durable. S'il a été commité, aucun calcul du moteur et aucun tirage supplémentaire ne sont exécutés. |
| Publication | Les projections sont toutes préparées avant l'écriture. Une panne laisse les anciens rapports et droits visibles. Une publication déjà commitée est lue telle quelle, sans autre projection ni modification de la diplomatie. |

Le fichier de données, y compris les rapports privés, reste réservé à
l'application. Ce lot vise un processus ou plusieurs connexions locales,
pas un stockage partagé entre hôtes. Il ne traite pas les migrations de format.

## Copie privée et restauration locale

Ces opérations internes couvrent la reprise d'une partie du
[scénario pilote, §§ 4–6](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal).
Elles ne constituent ni une route Web ni un nouveau mode de partie.

- `game.backup_to(chemin_neuf)` lit le checkpoint SQLite déjà validé,
  avec son empreinte et son schéma, puis l'installe dans un nouveau fichier privé.
  Une écriture concurrente non validée n'entre pas dans la copie.
- `DurableGame.restore_copy(copie, destination_neuve, clock=horloge_utc)`
  vérifie la source en lecture seule et installe son état tel quel.
  L'installation se termine lorsque le fichier prend son nom final.
  Ouvrir la partie avec `DurableGame.reopen` dans une opération séparée.
- Sur un volume local avec liens physiques, le nom final est créé après
  l'écriture complète, sans remplacer une destination existante. Une
  copie corrompue produit un refus sans destination.

Ces fichiers incluent les comptes rattachés, les dépôts, le suivi d'arbitrage
et les rapports privés. Ils restent réservés à l'exploitation. Ils
ne sont pas un [dossier de rejeu](dossier-rejeu.md) et ne copient pas les
bases séparées de préparation, brouillons, conversations ou avis.
Une copie de partie seule ne suffit donc pas pour basculer un service en
activité. L'automatisation, la rétention et une sauvegarde coordonnée de
tous les fichiers sont hors de ce lot.

La recette simule notamment une perte de la base après résolution, restaure
les rapports encore privés, retrouve le gel et le reçu, puis publie le
résultat mémorisé sans recalcul. Elle vérifie également qu'une publication
répétée ne reprojette aucun rapport.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_durable.py -v
```

## Preuves locales

La [recette durable](../../tests/partie/test_durable.py) a été écrite avant l'adaptateur.
Elle a d'abord échoué à son import. Après implémentation, elle vérifie les
attendus suivants sur des bases et des comptes fictifs.

| Cas | Attendu observé |
| --- | --- |
| Dépôt puis redémarrage | Un autre processus peut retrouver la révision 1, un dépôt vide et l'échéance exacte, accepter la révision 2 avant H et refuser à H. Une écriture annulée ne donne pas de reçu et n'efface pas la révision précédente. |
| Franchissement de H | Après refus tardif, fermeture et retour d'horloge, aucun dépôt n'est accepté. Le gel est retrouvé à l'identique à la réouverture. |
| Autorisation | Le mauvais rôle et le mauvais lot sont refusés après réouverture. L'autorisation précédente, une fois écrite, est retrouvée sans nouvelle décision. Le plan préparé ne peut pas être remplacé. |
| Résultat privé | Une panne avant commit annule le résultat. La reprise sans ressaisie obtient le même résultat et les mêmes tirages. Une fois le résultat écrit et le processus arrêté brutalement, la reprise détecte tout appel du moteur comme une régression. Aucun nouveau rapport ou droit n'est visible avant publication. |
| Publication | Une panne du troisième rapport ou une interruption après l'écriture SQL mais avant commit ne rend aucun rapport partiel visible. Après commit et arrêt brutal, on retrouve les mêmes rapports privés destinés à chacun et les seuls liens diplomatiques publiés. Aucune reprojection. |
| Concurrence et intégrité | Une connexion de clôture attend le dépôt sous transaction. Un lecteur ne voit rien avant commit, puis le gel retient le dépôt enregistré avant H. Les versions inconnues, l'intégrité rompue, l'état incohérent, le fichier absent et le plan manquant sont refusés. |

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Python 3.9.6, **37 tests réussis** (27 précédents, 10 de reprise). Les arrêts
brutaux sont simulés par une sortie immédiate du sous-processus sans
fermeture Python, après l'écriture SQL avant commit, puis après commit.
Pas de simulation de perte d'alimentation, de panne de matériel ou de
notification réelle.
