# Contribuer à Nebula

1. Décrire le lot en quelques lignes avec résultat attendu, hors périmètre,
   sources et critères vérifiables.
2. Créer une branche courte à partir de `main`. Pour une mécanique, écrire
   d'abord un exemple avec résultat attendu relié à la source.
3. Garder le diff ciblé. Consigner dans `docs/` les décisions utiles aux
   prochains lots. Ne pas déposer de secrets, de données de comptes ni de
   fichiers historiques non autorisés.
4. Exécuter les commandes du [README](README.md). Ouvrir une pull request
   qui distingue ce qui a été testé de ce qui reste à vérifier.
5. Faire relire les changements de règle, de visibilité et d'arbitrage avant
   fusion. Maintenir `main` exploitable et conserver les tests de régression.

## Travailler avec Codex

Ouvrir Codex à la racine du dépôt. Les règles permanentes sont dans
`AGENTS.md`. Les méthodes réutilisables sont dans `.agents/skills/`.
Utiliser un prompt borné à un lot, par exemple :

> Utilise `nebula-regles` pour clarifier la mécanique indiquée. Cite le PDF
> 2002 par chapitre et page, distingue les ambiguïtés des règles attestées
> et propose des cas de recette. Ne modifie pas le moteur.

Lors d'une revue, vérifier en priorité l'ordre des phases, le déterminisme
et l'absence de divulgation entre joueurs.
