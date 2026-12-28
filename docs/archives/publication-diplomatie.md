# Lot 6 — Publier un tour et ouvrir la diplomatie

Recette applicative **V09** en mémoire, à partir du tour synthétique « Coloniser
N ». Aucun changement au moteur, à son aléa ni aux règles de colonisation.

## Sources et décisions applicables

- [Référence approuvée 2002 v1.0](../regles/reference-jeu-2002.md#5-visibilité-et-parcours-joueur),
  § 5/A9, T10, et [NBL-D02, NBL-D04](../decisions/README.md). Publier une rencontre officielle
  avant d'ouvrir l'échange est une décision web, pas une règle ajoutée au moteur.
- [Lot 2 v1, § 5, V09](https://chatgpt.com/library?file_id=libfile_fde3_f-5e88d12bdf008191ab89ce9037e17ce5_72ea1bff1f588191993ad969985db4cb&account_id=personal),
  [Lot 3 v0, Diplomatie](https://chatgpt.com/library?file_id=libfile_fde3_f-989f77370090819197a7b2490647cbca_72ea1bff1f588191993ad969985db4cb&account_id=personal)
  et [Lot 4 v0, états du tour et tour 2](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal).
- [Tranche moteur V01–V08](coloniser-n.md), [AGENTS.md](../../AGENTS.md) et procédures
  [règles](../../.agents/skills/nebula-regles/SKILL.md) et
  [recette](../../.agents/skills/nebula-recette-tours/SKILL.md), lus sur la base
  `8cae087`. Le lot réutilise la projection de rencontre déjà qualifiée par le
  moteur. Il n'introduit pas d'interprétation supplémentaire du PDF 2002.

## Contrat applicatif

`GamePublication` est instancié par partie à partir de rapports déjà publiés et
d'une correspondance privée compte–pseudonyme. Ces entrées d'amorçage sont internes.

- La primitive interne `_resolve` appelle le moteur avec l'instantané, le lot
  gelé et l'aléa. Le [lot 7](cloture-onr.md) appelle cette primitive uniquement
  depuis `GameTurns.resolve`, après vérification du gel et de son autorisation.
  Le résultat officiel est privé. Un nouvel appel avec le même instantané et le
  même lot réutilise ce résultat. Des entrées différentes pour ce tour sont refusées.
- `publish` projette un rapport par joueur, vérifie son destinataire et prépare
  l'ensemble hors de la vue des joueurs. Une écriture sous verrou rend visibles
  les rapports, les connaissances et les rencontres ensemble. Une projection
  manquante ou mal rattachée laisse le dernier tour publié intact. Après échec,
  reprendre `publish` sans rejouer le moteur. Un deuxième succès pour le même tour
  ne change ni les rapports ni les droits.
- `report` sélectionne le pseudonyme depuis le compte authentifié et ne retourne
  que le rapport de ce pseudonyme, y compris dans l'historique. Une fois publiée,
  sa connaissance est utilisable pour la validation et l'aperçu.
- `authorize_exchange` autorise un échange ou un groupe entier uniquement si
  chaque paire est reliée par une rencontre mutuelle publiée. Un contact
  unilatéral n'est pas une rencontre. La disparition du contact ne révoque pas
  une rencontre acquise. Un refus ne précise ni si un pseudonyme existe, ni qui
  bloque le groupe. Le service n'envoie et ne stocke aucun message.

Un futur adaptateur doit fournir le compte depuis la session authentifiée,
contrôler l'accès à la joueuse ou au joueur dans la partie, ne pas exposer les
commandes internes et réappliquer l'autorisation à chaque opération d'échange.

## Recette

Les tests réutilisent l'oracle du lot 5. Ils ajoutent C et son monde hors de la
vue de A et B, sans modifier les ordres ni les tirages du cas nominal.

| Cas | Attendu |
| --- | --- |
| V09, avant publication | A, B et C ne voient que leurs anciens rapports. Même après résolution, A et B ne peuvent pas échanger et le nouveau numéro de rapport est inaccessible. |
| V09, après publication | A et B voient la capture et la rencontre. Ils obtiennent des rapports différents, dont le score +15/+0 et les coordonnées de N pour A seulement. A et B peuvent échanger. Ni A→C, ni A→{B, C}, ni la lecture d'un rapport par un compte non membre ne sont possibles. Aucun identifiant de compte ni donnée de C n'apparaît dans les rapports de A ou B. |
| T10, échanges collectifs et contacts | A peut écrire séparément à B et à C s'il les a rencontrés, mais reconstituer un groupe requiert aussi B↔C. Un contact unilatéral ne donne pas de droit et ne retire pas un droit antérieur. |
| Lot 4, reprise | Échec simulé à la projection du troisième rapport. Aucun rapport n'est publié et aucun droit ne s'ouvre. La reprise réutilise le même objet de résolution. Répéter la résolution ou la publication ne produit pas de doublon. |
| Garde-fous | Refuser un tour sauté, une autre partie, d'autres entrées après résolution ou une projection destinée au mauvais joueur. Une erreur du moteur ne crée rien de publiable. |

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Vérification locale sur Python 3.9.6 : 18 tests réussis, dont les 9 du lot 5.
La recette a d'abord échoué à l'import du module applicatif absent.
Aucune CI n'a été lancée.

Limites **simulation, un seul processus**. Pas de récupération après un
redémarrage, de stockage durable, de clôture/ONR, de notification, d'API web,
d'interface, de déploiement ni de lancement de partie.
