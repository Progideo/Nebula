---
name: nebula-nebutil-web
description: Concevoir, maqueter ou recetter le parcours Nebutil web du joueur et de l’arbitre, du rapport publié et de la carte jusqu’au reçu d’ordres, à la diplomatie et au suivi du tour.
---

# Transposer Nebutil au web

1. Lire les décisions sur les écrans (`docs/decisions/ecrans.md`). Séparer la fonction historique attestée, la transposition web et les nouveautés. Ne pas assimiler les formats historiques à une interface de dépôt du premier lot.
2. Partir d'un événement du rapport publié et garder le contexte lors du passage à la carte, à la fiche puis au formulaire d'ordre. Montrer la date d'observation et une légende distinguant renseignement courant, ancien et inconnu. Utiliser aussi un libellé ou une forme, pas seulement une couleur.
3. Montrer le cycle complet brouillon → diagnostics → aperçu → dépôt → reçu. Distinguer erreur certaine, effet conditionnel, reçu du dernier dépôt accepté et dépôt vide explicite. Maquetter les états dépôt refusé, échéance dépassée et aperçu périmé.
4. Maquetter la diplomatie à partir des rencontres publiées, puis le suivi arbitre de l'échéance jusqu'à la publication. Une autorisation s'applique à un lot gelé précis et ne permet pas de corriger des ordres. Appliquer `nebula-visibilite` aux vues joueur et arbitre.
5. Présenter les parcours avec données fictives, sans effet réel. Suivre de près les maquettes fournies par le propriétaire, illustrations et mise en page comprises. Leur validation préalable n’est plus demandée.
