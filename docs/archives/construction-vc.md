# T02 — Construire des VC puis se déplacer

La tranche `construction-vc/1` ajoute un seul ordre. Un monde possédé
construit des VC sur une flotte propre présente dans son orbite. La tranche
est choisie explicitement avec `CONSTRUCTION_PROFILE`. Le profil
`coloniser-n/1` garde ses phases, ses résultats et ses refus. Le profil d’une
partie n’est pas modifié implicitement après son premier tour ouvert.

## Sources effectivement consultées

- [Règles de S. Charlier, PDF du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
  édition annoncée le 16 septembre dans [Ludimail](https://nebula.ludimail.net/regles/).
  Pagination imprimée. § III.4 p. 9–10 et V.5 p. 25–26 pour la construction
  sur une flotte vide puis son déplacement. § IV et IV.1–2 p. 13–14 pour
  les UP, la consommation de MP et leurs coûts respectifs. § VII.2 p. 41
  et VII.4 p. 44 pour le neutre et la capture des flottes vides. § VIII.1
  p. 46–47 pour les poids 3, 5 et 14 et la capture qui les suit.
- [Référence approuvée 2002 v1.0](../regles/reference-jeu-2002.md), §§ 3 et 8
  dont T02, et [NBL-D01](../decisions/README.md). Les exigences du dépôt ont été
  cadrées avec [AGENTS.md](../../AGENTS.md) et les procédures
  [règles](../../.agents/skills/nebula-regles/SKILL.md) et
  [recette](../../.agents/skills/nebula-recette-tours/SKILL.md).

## Contrat de cette tranche

- **Ordre structuré.** `Action.BUILD_VC`, sujet = monde, cible = flotte,
  quantité entière strictement positive. Correspondance documentée
  `M_m C x VC F_f`. La source et la flotte doivent appartenir au joueur,
  et la flotte doit être au monde source au poids 3.
- **Contrôle puis construction.** Chaque VC coûte 1 UP. La quantité
  disponible par monde de départ est le minimum entre industries,
  population et MP. Les constructions et émigrations demandées partagent
  ce budget. Le dépassement est refusé sans appliquer partiellement un
  ordre ni en privilégier un selon son identifiant. Le poids 3 débite les
  MP et ajoute les VC. Il ne consomme ni industrie ni population.
- **Déplacement.** Au poids 14, le saut direct suit les vérifications
  existantes de liaison et de DEP. Une flotte encore vide ne bouge pas.
  La saisie refuse un déplacement d’une flotte connue vide sans construction
  recevable dans le même brouillon. L’arbitrage d’un lot qui contient malgré
  tout cet ordre rapporte son absence d’effet. L’aperçu reste conditionnel.
- **Capture.** Dans ce profil, les flottes de joueurs doivent être en paix.
  Une enveloppe encore vide sur un monde sans VI ni VP devient neutre à la
  phase de capture, même s’il s’y trouve une flotte de joueur en paix.
  L’enveloppe neutre est en guerre au sens de VII.2, mais ne contient ni
  vaisseau ni cargaison. Elle n’est plus propre au joueur et ne crée pas de
  rencontre. Les protections VI/VP comptent comme vaisseaux en guerre.
  Par exemple, avec un VI en A0, le même cas d’enveloppe vide n’est pas
  neutralisé par raccourci. Ce cas est refusé comme hors tranche plutôt que
  de lui attribuer silencieusement un propriétaire.
- **Périmètre.** Ni construction de VT/VP/VI, ni technologie, ni flottes
  de joueur en guerre, ni autre capture de flotte. Aucun formulaire web
  de construction. Une flotte neutre observée est libellée « Neutre »,
  sans apparaître comme contact ni divulguer de renseignement caché.

## Recette

L’oracle T02 part d’un monde avec 3 industries, 3 populations et 3 MP.
Au poids 3, les trois VC sont sur FA, toujours en orbite, avec zéro MP sur
le monde qui garde sa population de 3. Au poids 14, FA et ses trois VC
arrivent en N. Sans construction, FA ne saute pas et son enveloppe se
neutralise à la phase de capture. Ces deux cas ne tirent aucun aléa.

Les [tests T02](../../tests/regles/test_construction_vc.py) vérifient aussi la
permutation des ordres, chaque borne d’UP, l’agrégation avec l’émigration,
l’orbite et la possession, l’absence de fuite entre deux projections, le
profil figé et le rejeu SQLite avec un ordre de construction ou une
flotte neutralisée. Les cas historiques V01–V09 et les tests de dépôt
restent des contrôles de régression.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -q
```

Aucune partie réelle, exécution de navigateur ou mise en production.
