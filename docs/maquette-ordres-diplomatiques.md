# Nebula — Maquette des ordres diplomatiques

Cette planche illustre l’écran **Ordres** et la confirmation d’envoi. Les
données sont fictives. La messagerie et les règles de résolution restent distinctes.

![Page Ordres après les ajouts, avec la liste du tour, le bouton d’envoi en bas et la fenêtre de confirmation](maquettes-nebutil/09-ordres-diplomatiques.svg)

## Où trouve-t-on chaque action ?

| Depuis | Ce qu’on peut faire | Où l’ordre apparaît |
| --- | --- | --- |
| **Ordres**, section **Sans monde** | Autoriser ou retirer le chargement de MP, déclarer ou retirer un pilleur selon le profil. Choisir un pseudonyme officiel déjà publié. | Sous **Sans monde**, avec son action et son destinataire. |
| Fiche d’un monde ou d’une flotte, puis **Ordres** | Préparer un cadeau de monde ou de flotte selon le profil. Le formulaire rappelle les conditions de possession au poids 17. Une flotte offerte passe en paix et ne peut pas aussi se déplacer ou tirer. | Sous le monde ou l’orbite de départ, sans doubler l’ordre sous sa destination. |
| **Diplomatie** | Lire et envoyer les messages aux joueurs ayant une rencontre mutuelle publiée. Une déclaration ou un don ne part jamais de l’éditeur de messages. | Aucun ordre n’est créé par un message. |

## Ajouter, vérifier, envoyer

**Ajouter au brouillon** fait apparaître l’ordre dans **Mes ordres du tour**,
sur la même page et dans le bon groupe. La liste contient aussi les ordres
déjà préparés.

**Envoyer mes ordres** se trouve sous la liste complète. Ce bouton ouvre
la fenêtre **Vérifier mes ordres**. Elle signale les flottes propres sans
ordre ni réception prévue, et les mondes propres qui semblent avoir des
industries en état de produire, mais aucun ordre qui utilise des unités
de production. Seuls les renseignements du dernier rapport et le brouillon
sont utilisés. Les oublis possibles sont des rappels, pas des refus.

**Annuler** ramène à la liste sans l’altérer. **Confirmer l’envoi** présente
la révision vérifiée au service des tours. Un brouillon modifié doit être
vérifié à nouveau. Seul un envoi accepté donne un reçu.

## Cas de recette

- Avec un ordre déjà présent, ajouter une déclaration et un cadeau.
  La liste montre les trois ordres. Le bouton commun se trouve après le
  dernier, sur ordinateur comme sur petit écran.
- Afficher une flotte propre sans ordre et un monde propre sans ordre de
  production. Annuler ne change ni le brouillon, ni un reçu existant.
  La confirmation accepte ces rappels si les ordres sont valides.
- Un seul nom connu est suffisant pour préparer un ordre autorisé. Un nom
  officiellement connu n’apparaît pas comme correspondant sans rencontre
  mutuelle publiée. Sans aucun nom, présenter « Aucun destinataire connu
  dans le dernier rapport », sans liste d’attente ni annuaire.
- Le serveur contrôle la même liste à l’ajout, à la modification et au
  dépôt. Un nom connu ce tour mais non encore publié ne peut pas être
  anticipé. Un destinataire saisi hors liste reçoit un refus neutre.
- Deux intentions opposées pour le même droit et le même destinataire
  bloquent le nouveau dépôt en identifiant les deux lignes du brouillon.
  Le précédent reçu reste valide. Les vérifications ne consultent pas le registre
  des permissions et ne prédisent ni prise ni transfert.
- La fiche et le rapport donnent seulement des renseignements publiés.
  L’état des ordres dans le brouillon, leur dépôt et leur résultat propre
  ne sont jamais confondus. Aucun résultat adverse ni contact privé
  n’est révélé.

## Sources

Les correspondances et phases restent celles des références liées ci-dessous.
L’ouverture de la fenêtre avant envoi et les rappels sont des décisions
d’interface, sans changement de la résolution 2002. Les tests
`test_diplomatic_orders_web.py`, `test_send_checks.py` et
`test_deposit_web.py` distinguent l’ajout, les rappels, la confirmation
de la révision et le reçu.

D’après la [conception approuvée du lot 3](https://chatgpt.com/library?file_id=libfile_fde3_f-989f77370090819197a7b2490647cbca_72ea1bff1f588191993ad969985db4cb&account_id=personal),
le [scénario pilote approuvé du lot 4](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal)
et les [maquettes déjà validées](maquettes-nebutil.md).
La [rubrique des noms officiels](noms-officiels.md), la
[messagerie](diplomatie-web.md), les [déclarations](declarations-poids-un.md)
et les [cadeaux](cadeaux-mondes.md) décrivent les règles existantes.
