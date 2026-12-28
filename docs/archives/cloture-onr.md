# Lot 7 — Clôture des dépôts et ordres non rendus

Ce lot met en œuvre le gel et l'autorisation en mémoire sur la tranche
« Coloniser N ». Le moteur et le calcul des phases ne changent pas. Aucun
mécanisme historique, remplacement, report ou ordre de substitution n'est ajouté.

## Sources effectivement consultées

- Sur la base `bd96fed`, [AGENTS.md](../../AGENTS.md), [registre NBL-D04](../decisions/README.md),
  [référence approuvée 2002 v1.0, § 5–6 et T12/T14](../regles/reference-jeu-2002.md#6-gestion-des-parties-et-tours-onr),
  et les deux procédures [règles](../../.agents/skills/nebula-regles/SKILL.md) et
  [recette](../../.agents/skills/nebula-recette-tours/SKILL.md). Le déroulement des
  automatismes est celui du moteur existant. La référence cite R02 § II et
  § VIII, p. 45–48, pour distinguer les ordres volontaires des automatismes.
- [Lot 2 v1, § 2 et V04/V07](https://chatgpt.com/library?file_id=libfile_fde3_f-5e88d12bdf008191ab89ce9037e17ce5_72ea1bff1f588191993ad969985db4cb&account_id=personal),
  [lot 3 v0, parcours et reçu](https://chatgpt.com/library?file_id=libfile_fde3_f-989f77370090819197a7b2490647cbca_72ea1bff1f588191993ad969985db4cb&account_id=personal)
  et [lot 4 v0, §§ 3–4 et 6](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal).
  Heure serveur, dépôt vide explicite et accès au reçu du compte sont des
  choix d'exploitation du pilote, pas des interprétations nouvelles du PDF.
- [Lot 5, oracle et moteur de la tranche](coloniser-n.md) et
  [lot 6, service de publication](publication-diplomatie.md).

## Contrat

`GameTurns` possède une instance de `GamePublication` par partie. L'appelant
de confiance fournit le mode et les comptes habilités, un instantané par tour
ouvert et son échéance UTC. Le prochain tour ne s'ouvre qu'après publication
du précédent. Répéter l'ouverture avec les mêmes entrées est sans effet.

- **Dépôt.** Le compte authentifié détermine le pseudonyme. Seule sa
  connaissance publiée au tour précédent et le profil public sont utilisés
  par `validate`. Avant d'enregistrer, le serveur échantillonne l'heure UTC
  sous le même verrou que le gel. Le premier constat d'une heure à H ou après
  est conservé, y compris lorsqu'il entraîne le refus d'un dépôt. Un recul
  ultérieur de l'horloge ne permet pas d'accepter un dépôt. Pour ce lot, le
  point d'enregistrement est cette transition sous verrou dans un seul processus.
- **Reçu.** Une tentative refusée ne change ni la révision ni le reçu
  précédent. Le reçu privé indique tour, révision, heure et nombre d'ordres.
  Un dépôt explicite à zéro ordre a un reçu. Un brouillon n'en a pas.
- **Gel.** Dès que H a été atteint, le premier déclenchement de la clôture
  scelle les dernières révisions acceptées et les ONR. Si l'heure courante
  est revenue en arrière, le gel est daté au plus tôt au premier franchissement
  observé. Les déclenchements suivants retrouvent le même objet.
  La référence du gel associe partie, tour, révision de l'instantané et
  empreinte versionnée des entrées et de leur provenance. Elle couvre
  l'instantané, l'échéance, le mode, la révision, l'heure et le contenu de
  chaque dépôt retenu, ainsi que les ONR. Elle distingue donc deux lots
  dont les ordres à exécuter sont identiques mais dont les dépôts diffèrent.
- **Autorisation.** En mode arbitré, seul l'arbitre désigné peut autoriser.
  En mode automatique avec garde ONR, un administrateur habilité peut le
  faire uniquement si au moins un ONR est présent. Tous les autres cas
  n'attendent aucun feu vert. Le premier accord conserve le rôle, l'acteur,
  la référence du gel, l'heure et le motif. Un refus ne révèle pas si le lot
  existe. Un accord répété ne modifie rien et ne lance pas le calcul.
- **Résolution et publication.** L'orchestrateur ne fournit aucun autre lot
  à `resolve`, qui transmet seulement le lot qu'il a gelé. Le moteur ne reçoit
  ni heure, ni identifiant de compte, ni autorisation, ni ONR synthétique.
  Les identifiants d'ordres, uniques localement à la saisie, sont qualifiés
  par pseudonyme pour la résolution sans contrôler les dépôts des autres.
  Le rapport du joueur retrouve ses identifiants d'origine. Le résultat
  reste privé jusqu'à l'appel séparé de publication. Les rapports et la
  diplomatie ne divulguent ni lot gelé ni reçus ou ONR adverses.

Les commandes internes ne doivent pas être exposées comme opérations joueur.
Un adaptateur futur doit tirer le compte de la session, contrôler l'accès à
la partie et n'exposer que les DTO adéquats par rôle.

## Recette

Les [oracles T12 et T14](../../tests/partie/test_turns.py) reprennent l'instantané
et les tirages synthétiques des lots 5 et 6. Les attendus ont été posés avant
l'implémentation et le module de recette a d'abord échoué à l'import du
service absent. La suite vérifie notamment les cas suivants.

| Source | Attendu vérifié |
| --- | --- |
| Lot 4, § 3 et § 6, T12, V04 | A dépose deux révisions acceptées, la dernière à H moins une microseconde. Deux mouvements exclusifs sont ensuite refusés. B dépose zéro ordre. C ne fait qu'un aperçu et essaie de déposer exactement à H. Clôture en retard, A2 et B1 sont conservés, C seul est ONR. |
| Lot 4, § 6, T12 | Pendant une validation commencée à temps, l'heure atteint H et deux clôtures sont déclenchées. Le dépôt en cours ne s'enregistre pas. Les deux clôtures retrouvent le même gel et la révision précédente est retenue. |
| Lot 4, § 3, T12 | Une tentative arrivée à H ou achevant sa validation après H est refusée. Après un recul à H moins une microseconde, les dépôts restent fermés. Le gel conserve les dépôts antérieurs et date au plus tôt du premier franchissement attesté. |
| NBL-D04, T14 | Sans garde ONR, les deux variantes passent sans validation. Avec garde, seule la variante ONR exige l'administrateur. En arbitré, les deux variantes exigent l'arbitre désigné. Pas de résolution sans le bon accord, pas de publication prématurée, pas de seconde exécution au rejeu. |
| NBL-D04, § 6, T14 | Refus avant gel et pour un autre acteur, une autre partie, un autre tour, un autre instantané ou une autre empreinte. Rejet d'un lot contenant les mêmes ordres mais une autre révision ou un dépôt vide à la place d'un ONR. |
| Lot 2 § 2 et V07, lot 3, lot 4 § 3 | Modifier un secret ou un dépôt adverse ne change pas la réponse de saisie. Des identifiants locaux identiques ne mélangent pas les ordres, ni les rapports. Un absent garde zéro ordre et sa population peut quand même croître (B0, 20 → 22). |

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Vérification locale sur Python 3.9.6, 27 tests réussis, dont les 18 des lots
5–6. La matrice est exercée par six sous-cas. Aucun stockage durable,
redémarrage, planificateur, vraie notification, interface ni partie réelle
n'a été testé.
