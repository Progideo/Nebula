# Lot 9 — Maquettes Nebula

**Maquettes validées le 7 décembre 2026.** Ces planches statiques utilisent des exemples fictifs.
Elles décrivent des parcours et leurs états, sans créer d'interface applicative
ni déclencher d'action. La validation ouvre le développement des écrans,
pas le lancement d'une partie ni un déploiement. **Nebula** est le seul nom du jeu affiché sur les écrans.

## Parcours joueur

Aster ouvre son rapport officiel du tour 04. En sélectionnant la capture de N,
il retrouve le monde sur la carte et peut préparer un ordre sans ressaisir son
identifiant. Il peut choisir un autre objet, comme A0 vers X, pour compléter son
brouillon du tour 05. Il vérifie les diagnostics, consulte un aperçu non
officiel et dépose ses ordres avant l'échéance. Le reçu privé de la dernière
révision acceptée reste visible même si la tentative suivante est refusée.

**Ordres du tour.** La liste regroupe les ordres par identifiant de monde. Un
ordre local apparaît sous le monde où il s’applique. Un déplacement ou un
transfert apparaît sous le monde de départ, avec la destination dans le
libellé et sans seconde ligne sous la destination. Les ordres sans monde de
rattachement ont une section « Sans monde ». Ce classement ne change ni le
contenu du dépôt ni l’ordre de résolution.

**Carte.** Chaque monde est un carré avec son identifiant à l’intérieur.
L’espace entre les mondes est réservé aux liaisons révélées, tracées de bord
à bord. Aucun commentaire, texte, coordonnée ou trait de renvoi en pointillés
n’est accolé aux mondes. La sélection ouvre la fiche latérale, qui présente
les seuls renseignements autorisés, dont leur date d’observation, les
coordonnées si elles sont connues, les flottes et les liaisons connues. Les
voisins sans coordonnées gardent un placement schématique.

1. [Rapport et carte](maquettes-nebutil/01-rapport-carte.svg) — rapport, carte à cases compactes, sélection synchronisée, fiche latérale et comparaison avec le point de vue de Boréal, en annotation de maquette hors écran joueur.

   ![Rapport officiel, carte des renseignements et fiche du monde N](maquettes-nebutil/01-rapport-carte.svg)

2. [Saisie et aperçu](maquettes-nebutil/02-ordres-apercu.svg) — liste d’ordres par monde, choix d'actions et de cibles, avertissement conditionnel et exemple d'erreur bloquante.

   ![Brouillon avec formulaire structuré et aperçu explicitement non officiel](maquettes-nebutil/02-ordres-apercu.svg)

   Le bouton d’aperçu de cette planche est remplacé par la
   [vérification à l’envoi](maquette-ordres-diplomatiques.md#ajouter-vérifier-envoyer).

3. [Dépôt et reçu](maquettes-nebutil/03-depot-recu.svg) — reçu valide malgré une révision refusée, dépôt à zéro ordre, absence de reçu et fermeture stricte à l'échéance.

   ![Dernier reçu accepté et autres états possibles d'un dépôt](maquettes-nebutil/03-depot-recu.svg)

4. [Diplomatie](maquettes-nebutil/04-diplomatie.svg) — l'échange avec Boréal s'ouvre depuis la rencontre officielle publiée au tour 04. L'exemple collectif illustre un refus générique, pas l'identité d'un tiers. Une conversation n'est pas un ordre.

   ![Correspondants rencontrés, conversation fictive et refus collectif générique](maquettes-nebutil/04-diplomatie.svg)

## Parcours arbitre

L'arbitre désigné ouvre le suivi du tour 05. L'échéance est affichée dans le
fuseau de la partie fictive (UTC). Après l'échéance, il voit le lot
gelé en lecture seule, dont le dépôt vide de Boréal et l'ONR de Cygnus. Le suivi
présente quatre étapes **Dépôts → Gel → Résolution → Publication**. Dans
**Résolution**, « En attente de l’accord de l’arbitre » indique que le calcul
n'a pas commencé. L'arbitre peut autoriser la résolution de **ce lot exact**
ou la laisser en attente. Sans accord, le lot reste gelé et aucun calcul
ne démarre. L'accord est horodaté et conservé dans le journal privé.

Si la résolution aboutit mais que la publication échoue, les joueurs
continuent de voir le rapport 04. La reprise technique réutilise le résultat
déjà enregistré sans nouvelle approbation. Les avis éventuels restent une
étape distincte, non implémentée. En automatique avec l'option ONR et une
absence, seul un administrateur habilité donne l'accord. Ce n'est pas un
deuxième accord dans le mode arbitré.

5. [Suivi du tour](maquettes-nebutil/05-suivi-arbitre.svg) — échéance, gel, accord et confirmation horodatée dans l’étape Résolution, calcul privé, publication et reprise.

   ![Suivi privé avec état du tour, ONR, lot gelé et accord de l'arbitre désigné](maquettes-nebutil/05-suivi-arbitre.svg)

## Renseignements à respecter au développement

| Vue | Disponible au rôle concerné | Ancien, inconnu ou non accessible |
| --- | --- | --- |
| Rapport, carte, recherche et fiches joueur | Sa projection du dernier tour publié, ses événements et son score, coordonnées selon RAD, flottes selon ALI | Une archive ne s'actualise pas. Un voisin signalé est placé schématiquement. Un champ inconnu n'est pas égal à zéro. N a des coordonnées pour Aster, mais pas pour Boréal dans l'exemple. Le reste du graphe est masqué. |
| Saisie et aperçu joueur | Ordres propres, champs structurés, connaissances publiées, recevabilité connue et conditions | Aucun résultat officiel, tirage, rencontre anticipée ou ordre adverse. Modifier le brouillon rend l'aperçu périmé. |
| Dépôt joueur | Son reçu (tour, révision, heure serveur et nombre d'ordres) | Aucune révision des autres joueurs, liste d'ONR ou référence du lot gelé. |
| Diplomatie joueur | Conversations autorisées à partir de rencontres officielles publiées | Ni annuaire des joueurs inconnus, ni identité civile, ni explication qui identifie un membre bloquant. Un ancien message ne rafraîchit pas un renseignement. |
| Suivi arbitre | Présence du dépôt, révision retenue, ONR, lot et journal d'arbitrage privés | Pas d'édition du lot et pas de lecture des conversations privées. Les éventuels avis ne rouvrent ni la résolution ni la publication. |

## Critères à respecter au développement

- Conserver le rapport et la carte synchronisés avec la fiche d'objet et le contexte de saisie, sans promettre l'import ou l'export historique.
- Vérifier que plusieurs ordres d’un même monde partagent une section, qu’un trajet n’apparaît qu’une fois et qu’un ordre sans monde reste accessible. La carte reste lisible sans libellé extérieur aux cases ni renvoi vers une annotation. La fiche latérale change avec la sélection, sans révéler de donnée cachée.
- Garder la frontière entre aperçu, dépôt, résultat officiel et publication.
- Afficher Nebula sur les cinq planches. Dans le suivi arbitre, montrer l’attente d’accord dans Résolution, sans étape Autorisation distincte. La résolution ne commence qu’après l’accord requis sur le lot gelé.
- Les parcours joueur et arbitre sont validés. Les exemples ne prouvent pas les droits côté serveur. Le lot de développement les testera séparément.

## Sources

- [Référence 2002 approuvée, §§ 5–6](../regles/reference-jeu-2002.md#5-visibilité-et-parcours-joueur) et [décisions NBL-D02 et D04](../decisions/README.md).
- [Conception approuvée du lot 3](https://chatgpt.com/library?file_id=libfile_fde3_f-989f77370090819197a7b2490647cbca_72ea1bff1f588191993ad969985db4cb&account_id=personal), [scénario pilote approuvé du lot 4](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal) et cas V06, V07, V09.
- [Clôture et ONR](cloture-onr.md), [reprise durable](reprise-durable.md), procédures [conception des écrans](../../.agents/skills/nebula-nebutil-web/SKILL.md), [visibilité](../../.agents/skills/nebula-visibilite/SKILL.md) et [exploitation](../../.agents/skills/nebula-exploitation/SKILL.md).
