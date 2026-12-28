# Lot 5 — Tranche moteur « Coloniser N »

Cette tranche exécute en mémoire un tour synthétique non final. Elle ne peut ni
créer ni lancer de partie, ni publier un résultat. Le profil fixe classique
2002 révision 1.0, Chose désactivée, sans variante ni score adverse.

## Sources effectivement lues

- Dépôt au commit `b376386f1140af360310d3338553d87f378c096c` —
  [AGENTS.md](../../AGENTS.md), [référence 2002 v1.0](../regles/reference-jeu-2002.md),
  [registre des décisions](../decisions/README.md),
  [nebula-regles](../../.agents/skills/nebula-regles/SKILL.md) et
  [nebula-recette-tours](../../.agents/skills/nebula-recette-tours/SKILL.md).
- [Nebula_Lot2_Specification_Moteur_Recette.md](https://chatgpt.com/library?file_id=libfile_fde3_f-5e88d12bdf008191ab89ce9037e17ce5_72ea1bff1f588191993ad969985db4cb&account_id=personal),
  version 1 consignant la validation du 6 décembre 2026, en particulier le § 5.
- [R02, règles de S. Charlier du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
  sections pertinentes et pages imprimées indiquées ci-dessous.
  [Évaluation historique de 1999](https://nebula.ludimail.net/regles/eval.html),
  consultée en complément pour l'ordre et la simultanéité des transferts, pas
  comme autorité sur le départage de l'émigration.

## Recette

L'[oracle exécutable](../../tests/regles/test_tour_de_colonisation.py) définit carte, instantané,
connaissances publiées, ordres, clés et valeurs des tirages et attendus
indépendamment du résultat moteur. La première exécution, avant implémentation,
a échoué à l'import du module absent. Après implémentation, les huit cas et un
test de garde-fous passent avec Python 3.9.6.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

| Cas | Preuve | Ancrage |
| --- | --- | --- |
| V01 | Apports 5/3, MP 7/9, N à 10 sous A avec son VP au poids 5, aucun changement de flotte ni départage aléatoire. | R02 IV.2 p. 14–15, VII.4 p. 44, VIII.1 p. 46, A2/T04. |
| V02 | VP→VI au poids 11, mouvements au poids 14 sans dégâts, aucune nouvelle capture ni changement des équipages ou cargaisons. | R02 V.4–5 p. 25–26, VII.1.5 p. 39–40, VII.3.4–VII.4 p. 43–44, VIII.1 p. 46–47, A1. |
| V03 | Croissance A0/B0 à 20/22, pas de croissance/extraction à N, score +15/+0 par motif. | R02 III.1.5–6 p. 7–8, IV p. 13–14, VI.1 p. 27, VI.3 p. 28–29, VII.4 p. 44. |
| V04 | Les deux mouvements sont valides seuls. Ensemble, les deux sont signalés et le lot est refusé dans les deux permutations, sans effet ni tirage. Même conflit mouvement/tir conditionnel, sans exécuter le tir. | R02 VII.1.3 p. 38–39, VIII p. 45–47, décision web du Lot 2 § 3. |
| V05 | Apports 5/5, N reste neutre à 12 avec VP intact, transfert non appliqué. Le test fixe aussi à 2 le tirage de croissance de B0 après son passage à 18, indépendamment de la neutralité de N. Aucun départage. | R02 III.1.5 p. 7, IV.2 p. 14, VII.3.4–VII.4 p. 43–44, T04. |
| V06 | Coordonnées de N à A seulement, composition adverse selon ALI, aucune cargaison adverse, aucun détail sur un voisin seulement signalé. Chacun reçoit son score et ses résultats d'ordres. | R02 IV.3.4 p. 17, IV.3.6 p. 18, annexe p. 51–53, référence § 5/A9. |
| V07 | Diagnostics et aperçu identiques pour A malgré un stock secret différent ou un autre ordre adverse. Le transfert reste conditionnel, les arbitrages V01 et V05 diffèrent. | Référence § 5, T11. |
| V08 | Rejeu exact et 120 permutations du même lot, y compris les rapports. Tirage A0 de 2 à 9, population 20→19 et score +15→+14. Refus des tirages requis absents ou hors borne. | R02 III.1.5 p. 7, VI.1 p. 27, T11. |

## Frontières et limites

- `validate` et `preview` n'ont que la connaissance publiée du joueur, son
  profil public et ses ordres. Leurs résultats ne préjugent pas de la résolution.
  Un refus ne modifie aucun état ni aucune soumission précédente. La tranche ne
  stocke pas de soumissions.
- `resolve_turn` lit l'instantané réel et le lot gelé qui lui correspond.
  Il renvoie phases, événements, résultats et scores internes. L'aléa requis est
  fourni par clé stable. La génération de graines et leur archivage ne sont pas
  implémentés. Un refus ne produit pas de résultat partiel.
- `project_report` utilise le résultat interne et la connaissance précédente
  du destinataire pour construire une vue par liste blanche. Une projection
  n'est pas une connaissance publiée et est refusée par la saisie. La présence
  mutuelle en fin de tour figure au rapport, sans droit de messagerie. Le futur
  appelant devra authentifier le destinataire, fournir sa connaissance publiée
  et gérer la publication. Le résultat interne ne doit jamais être servi au joueur.
- Ordres exécutables uniquement **N**, **VP→VI** sur le même monde et **MM**
  en un saut. Les tirs, attaques de robots, largages et dons de flotte ne sont
  présents que dans le catalogue d'exclusivité. Ne sont pas exécutés non plus
  les transferts généraux, combats, embuscades, capacités spéciales, mécanismes
  de surpopulation, extraction des colonies déjà possédées ou évolution de
  leur capacité minière, fins de partie ou variantes. Le périmètre ne couvre
  que des flottes non vides en paix, des mondes ordinaires et les niveaux
  RAD/ALI du pilote. Les détails de traces et de renseignement des autres
  niveaux sont hors tranche.
- Le constructeur d'instantané, réservé à l'appelant de confiance, doit signaler
  explicitement les éléments non représentés, par exemple une alliance, un
  trésor, un pillage ou une population convertie. Un scénario qui les déclare,
  présente des données incompatibles ou nécessite de départager une concurrence
  non couverte est refusé. Aucun comportement de substitution n'est simulé.
- V09 côté publication et messagerie, ONR, clôture, stockage, interface,
  génération de carte, notifications, CI et déploiement ne sont pas livrés ni
  testés dans ce lot.
