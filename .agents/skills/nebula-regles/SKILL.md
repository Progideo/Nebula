---
name: nebula-regles
description: Analyser et spécifier une mécanique Nébula, un ordre, une classe, un score ou une règle de visibilité en confrontant les sources à la référence de 2002.
---

# Spécifier une règle Nébula

1. Lire `AGENTS.md` et `docs/decisions/README.md` à la racine du dépôt. Identifier
   la version, le mode de jeu et les variantes applicables.
2. Repérer le passage normatif du PDF 2002, le chapitre sur le déroulement
   du tour et, si besoin, l'annexe des ordres. Citer le chapitre et la page
   imprimée. Préciser si une autre source décrit une variante ou un comportement
   observé et non une règle approuvée.
3. Décrire le déclencheur et, s'il y a un ordre, son code attesté, ses paramètres,
   ses préconditions, sa phase, ses effets, son aléa, ses interactions et sa
   visibilité par rôle. Distinguer refus de saisie et échec lors de la résolution.
4. En cas d'ambiguïté pouvant changer le résultat, présenter les lectures
   possibles, un exemple discriminant et la décision attendue. Ne pas combler
   le manque par un comportement inventé.
5. Livrer une fiche sourcée et au moins un exemple calculable. Pour une
   implémentation autorisée, relier la règle et l'interprétation au test associé.
   Utiliser `nebula-recette-tours` si plusieurs phases ou joueurs interagissent.
