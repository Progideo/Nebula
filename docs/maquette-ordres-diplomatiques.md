# Nebula — Maquette des ordres diplomatiques

Proposition à valider. Cette planche complète l’écran **Ordres** et
ne modifie pas la messagerie. Rien n’est exécuté depuis la maquette.

![Page Ordres après les ajouts, avec la liste du tour, l’aperçu et le bouton d’envoi sous la liste](maquettes-nebutil/09-ordres-diplomatiques.svg)

## Où trouve-t-on chaque action ?

| Depuis | Ce qu’on peut faire | Où l’ordre apparaît |
| --- | --- | --- |
| **Ordres**, section **Sans monde** | Autoriser ou retirer le chargement de MP, déclarer ou retirer un pilleur selon le profil. Choisir un pseudonyme officiel déjà publié. | Sous **Sans monde**, avec son action et son destinataire. |
| Fiche d’un monde ou d’une flotte, puis **Ordres** | Préparer un cadeau de monde ou de flotte selon le profil. L’aperçu rappelle les conditions de possession au poids 17. Une flotte offerte passe en paix et ne peut pas aussi se déplacer ou tirer. | Sous le monde ou l’orbite de départ, sans doubler l’ordre sous sa destination. |
| **Diplomatie** | Lire et envoyer les messages aux joueurs ayant une rencontre mutuelle publiée. Une déclaration ou un don ne part jamais de l’éditeur de messages. | Aucun ordre n’est créé par un message. |

## Ajouter, vérifier, envoyer

**Ajouter au brouillon** fait apparaître l’ordre immédiatement dans
**Mes ordres du tour**, sur la même page et dans le bon groupe. La liste
contient tous les ordres du brouillon, y compris ceux déjà préparés. Elle
reste visible sans ouvrir l’aperçu.

**Aperçu** ouvre un panneau sur la page **Ordres**, sans changer d’écran.
Il indique les problèmes détectables et les conditions à connaître,
d’après les ordres et les renseignements du joueur. Il est facultatif
et une modification du brouillon rend l’aperçu précédent périmé.

**Envoyer mes ordres** est placé sous la liste complète. Il envoie tous
les ordres du tour en une fois, déclarations et cadeaux compris. Seul
un envoi accepté donne un reçu.

Sur petit écran, les formulaires se placent sous la section qui les ouvre,
sans dialogue flottant. L’aperçu s’affiche sous la liste, avant l’envoi.

## États à recetter après validation

- Avec un ordre déjà présent, ajouter une déclaration et un cadeau.
  Les trois ordres sont visibles immédiatement dans la même liste, sans
  recharger la page ni ouvrir l’aperçu. Ouvrir et fermer l’aperçu ne change
  ni la liste ni l’emplacement de l’envoi après le dernier ordre.
- Un seul nom connu est suffisant pour préparer un ordre autorisé. Un nom
  officiellement connu n’apparaît pas comme correspondant sans rencontre
  mutuelle publiée. Sans aucun nom, présenter « Aucun destinataire connu
  dans le dernier rapport », sans liste d’attente ni annuaire.
- Le serveur contrôle la même liste à l’ajout, à la modification et au
  dépôt. Un nom connu ce tour mais non encore publié ne peut pas être
  anticipé. Un destinataire saisi hors liste reçoit un refus neutre.
- Deux intentions opposées pour le même droit et le même destinataire
  bloquent le nouveau dépôt en identifiant les deux lignes du brouillon.
  Le précédent reçu reste valide. L’aperçu ne consulte pas le registre
  des permissions et ne prédit ni prise ni transfert.
- La fiche et le rapport donnent seulement des renseignements publiés.
  L’état des ordres dans le brouillon, leur dépôt et leur résultat propre
  ne sont jamais confondus. Aucun résultat adverse ni contact privé
  n’est révélé.

D’après la [conception approuvée du lot 3](https://chatgpt.com/library?file_id=libfile_fde3_f-989f77370090819197a7b2490647cbca_72ea1bff1f588191993ad969985db4cb&account_id=personal),
le [scénario pilote approuvé du lot 4](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal)
et les [maquettes déjà validées](maquettes-nebutil.md).
La [rubrique des noms officiels](noms-officiels.md), la
[messagerie](diplomatie-web.md), les [déclarations](declarations-poids-un.md)
et les [cadeaux](cadeaux-mondes.md) décrivent les règles existantes.
