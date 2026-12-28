---
name: nebula-recette-tours
description: Concevoir, exécuter ou relire les tests d'arbitrage, de rejeu et de visibilité par joueur pour des tours Nébula.
---

# Recetter un tour

1. Lire `AGENTS.md`, `docs/decisions/README.md` et la spécification de la règle.
   Définir le résultat attendu avant d'utiliser le moteur comme moyen de
   comparaison. Ne pas transformer une sortie observée en référence sans preuve.
2. Décrire le plus petit état initial pertinent, la version et les variantes,
   les ordres par joueur et les tirages imposés ou la graine reproductible.
3. Attendre explicitement les effets intermédiaires qui comptent, l'état
   final et les événements. Vérifier les points si la mécanique les modifie.
   Documenter les exclusions, conflits et égalités applicables.
4. Comparer les comptes rendus d'au moins deux joueurs quand la visibilité
   diffère. Poser des assertions négatives sur ce qui doit rester caché. Pour
   la messagerie, couvrir l'accès après rencontre et son refus en l'absence
   de rencontre, y compris pour les destinataires d'un envoi collectif.
5. Vérifier le rejeu à entrées identiques. Permuter des ordres uniquement
   lorsqu'ils sont équivalents selon la règle. Signaler séparément les tests
   d'orchestration de clôture, de publication et de notification.
6. Rapporter les cas, leurs sources, les commandes, les résultats et les
   vérifications non exécutées. Ne pas inventer de résultat si une décision
   de règle est encore ouverte.
