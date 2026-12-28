# T03 — Sondage par VC

La tranche versionnée `sondage-vc/1` complète les actions de
`construction-vc/1`. Une flotte propre utilise un VC pour sonder un monde
adjacent à son orbite. Le vaisseau est consommé au poids 2, avant la
construction, le transfert et le déplacement. Le monde sondé ne reçoit
aucune trace de l’ordre. Son état de fin de tour est projeté pour l’auteur
seulement, sans créer de présence ni de rencontre officielle.

## Sources effectivement consultées

- [Règles de S. Charlier, PDF du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
  obtenu par le lien de l’[édition récente sur Ludimail](https://nebula.ludimail.net/regles/).
  Pagination imprimée. § V.1 p. 22 et annexe p. 49 pour l’ordre, le VC
  détruit, l’absence de trace et la détection du trou noir. § VIII.1 p. 46
  pour la dépense au poids 2 et la lecture de fin de tour. § III.3 p. 9
  pour la nature du trou noir et la distinction avec sa traversée. § IV.3.4
  p. 17 pour RAD et § IV.3.5–6 p. 18 pour la cargaison et ALI.
- [Référence approuvée 2002 v1.0](../regles/reference-jeu-2002.md) §§ 3, 5, A10, T03
  et [registre NBL-D01 et D02](../decisions/README.md). Les procédures locales
  [règles](../../.agents/skills/nebula-regles/SKILL.md),
  [recette](../../.agents/skills/nebula-recette-tours/SKILL.md) cadrent
  l’implémentation et les oracles.

## Contrat et limites

- `Action.PROBE_VC`, sujet = flotte, cible = monde voisin connu, quantité
  implicite de 1, correspondance historique `F_f S M_m`. La flotte ne
  doit pas être en guerre dans cette tranche et un VT ne finance jamais
  un sondage. Plusieurs sondages de la même flotte partagent les VC du
  début du tour. Un dépassement refuse le lot, sans donner la priorité à
  une ligne particulière ni à un VC construit plus tard.
- Aucune modification de la cargaison n’est simulée. Les cas acceptés
  sont ceux où la cargaison tient dans la capacité minimale des vaisseaux
  restants, à raison d’une unité par vaisseau. Par exemple, 1 VC seul
  transportant 1 MP ne peut pas sonder dans cette tranche. Avec un VT et
  le même MP, le VC peut sonder et la cargaison reste à bord. Le sort
  d’un surplus après perte du VC n’est pas défini ici, et le niveau CAR
  n’est pas dans le DTO actuel de connaissance. La saisie et l’arbitre
  utilisent exactement cette borne de périmètre.
- La flotte reste à sa position au poids 2. Le mouvement éventuellement
  ordonné n’est évalué qu’au poids 14. Une flotte rendue vide ne bouge
  pas, sauf si une construction de poids 3 la réarme ou si un autre
  vaisseau est resté à bord. La capture des enveloppes vides reste celle
  de T02, notamment son refus sur un monde protégé.
- Sur un monde ordinaire, le sondage enrichit le renseignement de son seul
  auteur avec les données autorisées de fin de tour. RAD 1 ne révèle pas
  les coordonnées des mondes non possédés, et ALI continue de limiter les
  données des flottes adverses. Le sondage ne donne aucun droit à écrire
  à un joueur, ni aucune observation au sens des points d’explorateur.
- Un trou noir identifié apparaît uniquement dans la connaissance de
  l’auteur sous forme `BlackHoleIntel`, sans coordonnées, voisinage
  supplémentaire ni détail de monde. Le sondage n’appelle aucun tirage et
  ne traverse pas le trou noir. Les ordres de déplacement ou d’émigration
  vers un trou noir, la téléportation et ses pertes, le sondage par VI/VP
  et le transfert de VC sont hors tranche. Le cas T03 « VC dépensé avant un
  transfert de ce même VC » est couvert sur le débit et l’état du poids 11,
  pas par un ordre de transfert VC exécutable. La fiche existante indique
  le trou noir quand le renseignement est publié. Aucun nouvel écran fourni.
- Les profils précédents n’obtiennent ni ordre ni phase supplémentaire.
  L’ancien `WorldIntel` reste sérialisé à l’identique. Le nouveau cas
  `BlackHoleIntel` ajoute un champ discriminant au seul enregistrement
  identifié. Le lecteur SQLite actuel lit les deux formes, sans migration
  des anciens checkpoints.

## Recette

Les [tests T03](../../tests/regles/test_sondage_vc.py) fixent les résultats attendus
avant lecture du moteur. En phase 2, A perd son dernier VC et B n’a pas
encore construit. La construction de B est pourtant visible dans le
rapport de fin de tour de A. Le rapport de B est identique à celui du
même tour sans sondage. Les autres cas couvrent le mouvement après
réarmement, les deux vues du trou noir, le rejet du surplus de cargaison,
la permutation des lignes et la réouverture SQLite.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -q
```

Aucune partie réelle, création d’écran ou téléportation.

## D10 — Cargaison après sacrifice du VC

Le profil `sondage-cargaison/2` applique [NBL-D10](../decisions/README.md).
Au poids 2, la capacité est celle des VC restants et des VT avec le
CAR en vigueur à cet instant. Seul le dépassement est perdu. La
construction et la recherche du poids 3 ne recréent pas la cargaison.
Les anciens profils conservent leur borne conservatrice.

Dans [les oracles D10](../../tests/regles/test_probe_surplus_turn.py), 2 VC, 1 VT
à CAR 2 et 4 MP deviennent 1 VC, 1 VT et 3 MP après un sondage. Avec
deux sondages il reste 2 MP, même après amélioration de CAR et ajout
d'un VC au poids 3. Une cargaison qui tient encore n'est pas touchée.
La validation ne révèle pas CAR et présente le risque comme conditionnel
si le minimum connu ne suffit pas. L'événement de perte est interne,
et le rapport de l'autre joueur reste inchangé. Aucun nouveau
formulaire ni règle de passage par un trou noir n'est ajouté.
