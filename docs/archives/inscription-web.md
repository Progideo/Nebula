# Lot 14a · Inscription privée à Nebula

L’écran « S’inscrire à la partie » de la maquette 06 recueille trois préférences ordonnées. Chaque préférence contient une classe, un pseudonyme proposé et une durée souhaitée. L’écran rappelle la version des règles, le mode, le rythme, la plage de durée et la règle ONR. Le compte authentifié ne sert jamais de pseudonyme et ne figure ni dans les champs ni dans l’URL. L’écran n’annonce ni l’affectation retenue, ni la durée calculée, ni les choix des autres inscrits.

Sources : maquette 06 « Inscription » approuvée dans la PR #31, [référence 2002 § 2](../regles/reference-jeu-2002.md#2-création-paramétrable-de-la-partie), [décisions NBL-D04 et D06](../decisions/README.md), [R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf) §§ II, p. 5–6 et VIII, p. 48, et [présentation historique](https://nebula.ludimail.net/present.html). R02 fixe le contenu et l’ordre des choix. Le questionnaire et la confirmation par courriel décrits sur l’ancien site ne font pas partie du parcours web approuvé.

## Intégration locale

- `DurableEnrollment.create(path, config, eligible_accounts)` crée un fichier SQLite par partie. La liste des comptes autorisés à s’inscrire et la configuration proviennent de l’orchestrateur. Aucun compte ni nouvelle partie n’est créé depuis l’écran.
- `create_app(enrollment=store)` active `GET`, `HEAD` et `POST` sur `/inscription`, même en l’absence de rapport. Il est aussi possible de garder une source de rapports avec `create_app(source, enrollment=store)`. Le transport est seul à authentifier le compte dans `REMOTE_USER`. Sans service d’inscription, la route reste indisponible.
- Le compte peut lire et modifier uniquement son propre dernier enregistrement. La mise à jour des trois choix est atomique et protégée par un jeton rattaché à la partie, au compte et à la révision. Un onglet périmé ne peut écraser des choix plus récents. Après verrouillage, le dernier enregistrement propre reste lisible sans formulaire. Une nouvelle instance de l’application émet de nouveaux jetons, pas de nouvelles préférences.
- `private_snapshot()` et `seal(expected_snapshot)` sont des opérations réservées à la préparation de confiance, sans exposition HTTP. Le verrouillage échoue si les préférences ont changé depuis la capture, et peut être rejoué sur la même capture. Il ne sélectionne aucune préférence, ne calcule aucun tour final et ne publie rien. `DurableEnrollment.reopen(path)` retrouve les révisions et le verrouillage écrits en SQLite.

La saisie accepte un pseudonyme proposé sans interroger les choix des autres. La collision entre pseudonymes **retenus** se traite dans la préparation, pas dans l’écran d’inscription. Ne jamais présenter `EnrollmentSnapshot` ou une erreur issue de la préparation au joueur. Aucun envoi de courriel, création de compte, ouverture de tour ou déploiement n’est effectué par ce lot.

## Recette

- Trois préférences dans l’ordre, conditions affichées et dernier enregistrement propre après réouverture. Échappement des pseudonymes et aucune donnée de compte dans le rendu.
- Refus neutres pour compte étranger, faux en-tête, paramètre de compte, jeton d’un autre compte ou champs répétés. Les valeurs invalides ne remplacent pas le dernier enregistrement. Deux écritures concurrentes ne peuvent pas valider la même révision.
- Un autre inscrit peut proposer le même pseudonyme sans modifier ce que voit le premier. Le verrouillage exige la capture exacte, persiste et interdit toute nouvelle écriture, sans ouvrir de tour.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_enrollment_web.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```
