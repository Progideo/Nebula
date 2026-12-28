---
name: nebula-nebutil-web
description: Concevoir, maqueter ou recetter le parcours Nebutil web du joueur et de l’arbitre, du rapport publié et de la carte jusqu’au reçu d’ordres, à la diplomatie et au suivi du tour.
---

# Transposer Nebutil au web

1. Lire « L’écran de jeu » dans `docs/architecture.md` et les décisions sur les écrans (`docs/decisions/ecrans.md`). Une adresse se cherche dans `ecrans/board_web.py` ou `site/lobby_web.py` ; la lecture d’une demande est dans `…_web.py`, l’écriture d’une page dans `…_html.py`, le style dans `ecrans/charte/`.
2. Partir d'un événement du rapport publié et garder le contexte lors du passage à la carte, à la fiche puis au formulaire d'ordre. Montrer la date d'observation et une légende distinguant renseignement courant, ancien et inconnu. Utiliser aussi un libellé ou une forme, pas seulement une couleur.
3. Montrer le cycle complet brouillon → diagnostics → aperçu → dépôt → reçu. Distinguer erreur certaine, effet conditionnel, reçu du dernier dépôt accepté et dépôt vide explicite. Maquetter les états dépôt refusé, échéance dépassée et aperçu périmé.
4. Maquetter la diplomatie à partir des rencontres publiées, puis le suivi arbitre de l'échéance jusqu'à la publication. Une autorisation s'applique à un lot gelé précis et ne permet pas de corriger des ordres. Appliquer `nebula-visibilite` aux vues joueur et arbitre.
5. Essayer le parcours dans Chromium et Firefox, de 320 à 1 440 pixels de large, au clavier et sans script. Employer des données fictives, sans effet réel. Suivre de près les maquettes fournies par le propriétaire, illustrations et mise en page comprises. Leur validation préalable n’est plus demandée.
