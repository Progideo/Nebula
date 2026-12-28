---
name: nebula-visibilite
description: Définir ou vérifier les droits et projections Nébula sur les rapports, la carte, les recherches, l’aperçu, les dépôts, la diplomatie, les écrans d’arbitrage et les exports.
---

# Vérifier les droits Nébula

1. Lire `AGENTS.md`, `docs/regles/vue-et-relations.md` et les décisions sur les écrans (`docs/decisions/ecrans.md`). Le rapport d’un joueur se calcule dans `partie/projection.py` : ce qui n’y est pas ajouté n’est jamais publié. Pour chaque rôle et donnée, distinguer l'état réel, l'observation publiée au tour T, l'inconnu et l'interdit. Un indice ancien ne devient pas un accès courant.
2. Partir de l'identité authentifiée, de son rôle et de son rattachement à la partie. Projeter les seules données autorisées, sans se fier aux contrôles d'affichage. Contrôler aussi liens directs, recherches, suggestions, erreurs et compteurs. Ne pas rendre les comptes privés, dépôts, ONR adverses ni données d'arbitrage aux joueurs.
3. Comparer des vues propres à deux joueurs. Modifier une donnée cachée et vérifier qu'à connaissances et ordres propres égaux, la réponse, les avertissements et l'aperçu restent identiques. Tester aussi la lecture interdite par un tiers, en accès direct et après reprise.
4. Faire dépendre la diplomatie d'une rencontre mutuelle officielle et publiée. Vérifier chaque paire pour un groupe et un refus qui ne révèle pas le participant bloquant. Une trace ou un contact unilatéral n'accorde aucun droit. En CRUEL, il n'y a pas de diplomatie. L'arbitre voit les tours joués (NBL-D499), et « Revoir » montre tout aux joueurs une fois la partie finie.
5. Dans une maquette, annoter les zones visibles par rôle, leurs sources et leurs états vides ou masqués. Une maquette ne prouve pas un contrôle d'accès côté serveur.
