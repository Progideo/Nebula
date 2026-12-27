# Nebula · Refonte de l’interface

Ce dossier regroupe les 51 planches du 27 décembre 2026 et les consignes d’ergonomie. Les exemples utilisent des données fictives. Le dossier ne modifie ni l’application ni le jeu.

## Parcourir les maquettes

- [Parcours cliquable](Nebula-Parcours-illustre.html) — Télécharger le fichier et l’ouvrir localement dans un navigateur. Il fonctionne hors ligne. « Zones actives » montre les liens entre exemples fixes. Les formulaires ne transmettent rien.
- [Maquettes et guide d’utilisabilité](Nebula-Maquettes-et-guide-UX.pdf) — Les recommandations figurent sous chaque écran. Le sommaire est en page 51. Télécharger le PDF pour utiliser ses liens internes.
- [Carte](Nebula-Carte.png) · [Légende des cadres](Nebula-Reperes.png) · [Gestion des utilisateurs](Nebula-Utilisateurs.png)

| Planches | Parcours |
| --- | --- |
| 1 à 12 | Carte, flottes, ordres, simulation facultative, envoi, reçu, rapport et archives |
| 13 à 15 | Téléphone, sélection du monde de départ et visibilité des repères |
| 16 à 22 | Diplomatie, messagerie, carte d’équipe, outils et aide |
| 23 à 32 | Connexion, salon, inscriptions, compte, historique et rejeu |
| 33 à 43 | Administration, utilisateurs (34 à 39), parties et suivi du pilote |
| 44 à 50 | Style, navigation, formulaires, partage, accessibilité, vérifications et sources |

## Périmètre de la refonte

Lire [AGENTS.md](../../AGENTS.md) et les [décisions](../decisions.md). Les maquettes orientent la présentation, la navigation et l’ergonomie. Les règles, calculs, autorisations, données visibles et effets des actions restent ceux de Nebula. Signaler tout écart qui exigerait une évolution fonctionnelle.

- **Carte.** Le contour blanc épais suit la sélection. Le double cadre fin indique un monde de départ connu du joueur, le sien ou celui qui lui a été explicitement communiqué. Si les deux se cumulent, le trait extérieur épaissit et le filet intérieur reste visible. Une observation, une supposition privée, une fiche ou une carte partagée sans indication explicite ne confirment aucun départ adverse. Si la vue autorisée ne fournit pas cette information, ne rien déduire ni dévoiler.
- **Ordres.** Distinguer le brouillon du dernier envoi accepté et conserver la simulation facultative. Le bouton de relecture ne dépose aucun ordre.
- **Utilisateurs.** Écran prévu, non déployé lors de la revue. Se référer à [NBL-D490](https://github.com/Progideo/Nebula/blob/b58958e0ba819cb7801c14edd1e34d0959c291b6/docs/decisions.md#L9742-L9751). Préserver les deux rôles existants, les restrictions d’accès et les effets du blocage et du déblocage.
- **Vérifications.** Prévoir des essais locaux sur ordinateur et téléphone avec des données fictives. Ne lancer aucune CI, aucun déploiement ni aucune partie réelle.
