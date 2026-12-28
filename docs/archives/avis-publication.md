# Lot 15b — Registre durable des avis de publication

Avis internes prêts à être intégrés à un transport. Aucun courriel ou autre
message n'est envoyé par ce module. Aucun contact ni contenu de rapport
n'est stocké dans le registre.

## Sources

[Scénario pilote § 4 et T12](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal),
[NBL-D04](../decisions/README.md), [référence 2002 v1.0 § 6](../regles/reference-jeu-2002.md#6-gestion-des-parties-et-tours-onr),
[enchaînement durable](orchestration-tour.md) et [guide d'exploitation](../../.agents/skills/nebula-exploitation/SKILL.md).

## Contrat

`seed_publication_notices` ne crée de clés que pour un tour publié dans
le stockage de partie. Une clé partie/tour/pseudonyme/type est unique.
Rejouer cette étape après panne ne crée pas un deuxième avis. Le registre
SQLite peut être rouvert séparément du fichier de partie.

Une prise en charge atomique retourne un identifiant d'essai et inscrit
« issue non confirmée ». Un deuxième processus ne peut pas reprendre
cet avis comme neuf. Après redémarrage, l'identifiant d'essai peut être
retrouvé pour confirmer le résultat auprès d'un futur transport. Celui-ci
devra propager cette référence et présenter une preuve certaine avant
de marquer un avis remis ou de le remettre en attente. Un résultat
inconnu ne produit aucune relance. Ni résolution, ni publication ni
report d'échéance ne sont déclenchés à la reprise d'un avis.

## Vérification

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_notices.py -v
```

Sur données fictives, aucun avis avant publication même après calcul.
Une fois publié, un avis par joueur et pas de doublon à la réouverture.
Un échec certain peut libérer un essai et seul le jeton courant peut
enregistrer son issue. Un résultat inconnu ne peut pas être repris
automatiquement. Les [relances d’ordres H−48 et H−6](relances-ordres.md)
utilisent ce registre par une réserve distincte. Aucun transport effectif
n’est fourni.
