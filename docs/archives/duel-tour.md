# T06b — Duels de flottes au poids 14

Le profil explicite `duel-tour/1` raccorde le duel et le
déclenchement conditionnel à l’arbitrage du tour. Il réutilise les
[primitives T06](duel-flottes.md) sans recopier le calcul des pertes.
Les profils précédents gardent leurs résultats, leurs phases et leurs
ordres admissibles.

## Sources effectivement consultées

- [Règles de S. Charlier, PDF du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
  obtenu par le [lien officiel Ludimail](https://nebula.ludimail.net/regles/).
  Pagination imprimée. § IV.3.2–3 p. 16–17 pour les tables ATT/DEF et les
  plafonds des classes. § VII.1.1–3 p. 36–39 pour les cibles, le calcul et
  le déclenchement. § VII.1.6 p. 41 pour la fuite, § VII.2 p. 41 pour la
  neutralité, § VII.3.4 p. 43 pour le droit de tirer en paix et
  § VII.4 p. 44 pour la capture distincte. § VIII.1 p. 46–47 pour les
  étapes et l’ordre combats → déplacements → capture.
- [Référence approuvée 2002 v1.0](../regles/reference-jeu-2002.md), A7 et T06.
  [Instructions du dépôt](../../AGENTS.md), [règles](../../.agents/skills/nebula-regles/SKILL.md)
  et [recette](../../.agents/skills/nebula-recette-tours/SKILL.md).

## Contrat et limites

- Un tir désigne deux flottes non neutres, de propriétaires distincts et
  en orbite du même monde. Le tireur appartient au donneur d’ordre. Le
  tir direct correspond à `F_f * F_g`, le tir conditionnel à
  `F_f ? F_g`. Ils restent exclusifs, même quand le second ne se déclenche
  pas. Il n’y a pas de réplique implicite à un tir unilatéral.
- Au poids 14, une seule lecture détermine les agressions directes et
  déclenchements. Dans ce profil sans alliances, une riposte conditionnelle
  part si le joueur visé a tiré directement sur son auteur. Le tir peut
  concerner une autre flotte du même joueur. Les conditionnels activés ne
  sont jamais réinjectés comme causes. Les attaques de robots et les bombes
  restent hors de ce profil. Le cas de la bombe seule et le mécanisme
  avec alliés sont couverts dans les tests de la primitive T06, pas comme
  actions d’un tour T06b.
- Un `CombatPlayer` possède ses niveaux ATT et DEF. Seuls les
  coefficients des tables imprimées sont utilisés, avec les plafonds des
  classes déjà représentées (empereur et antiquaire). Pas de recherche
  technologique. Les VT conservent leurs coefficients fixes dans
  `duel.py`. Les dommages d’un duel sont calculés sur les effectifs et
  le cargo du début de phase, indépendamment du nombre ou de l’ordre des
  mouvements ailleurs.
- La variante ne met pas une flotte en guerre lorsqu’elle tire. Les
  flottes de joueurs doivent déjà être en paix. Pas de capture
  de combat, de score spécifique ou de protection touchée. Une flotte
  neutre, une flotte impliquée vide ou entièrement détruite, une cible
  qui fuit, ou des tirs actifs reliant une même flotte à plusieurs
  adversaires sont hors tranche. Par exemple, détruire le seul VC de B
  pourrait modifier le statut de son enveloppe à l’étape de capture.
  Aucun transfert de propriété n’est deviné. Des duels disjoints restent
  possibles. La cargaison est homogène (MP) comme dans le reste de la
  tranche.
- La saisie regarde uniquement la flotte propre et les positions
  étrangères explicitement publiées, sans utiliser la puissance,
  la technologie, le cargo ou le plan adverse. L’aperçu ne calcule ni
  pertes ni déclenchement. L’arbitrage journalise les pertes internes
  par type, sans ajouter d’événement privé aux rapports d’autrui.
  Les flottes visibles restent projetées selon ALI et les cargaisons
  étrangères cachées. Aucun nouvel écran.

## Recette

Dans le duel de R02 p. 38, A a 18 VC (ATT 4, DEF 2) et B a
4 VC et 13 VT (ATT 2, DEF 1, CAR 2), avec 12 MP. Après le poids 14,
A a 11 VC et B a 2 VT et 4 MP. Les résultats sont les mêmes dans
l’ordre inverse. Un tir direct de A avec un conditionnel de B
donne le même résultat, alors que deux conditionnels restent inactifs.

Les [tests T06b](../../tests/regles/test_combat_tour.py) vérifient aussi la
riposte au niveau du joueur, les refus de périmètre, la validation
et la visibilité A/B. Le format des anciens `Player` est inchangé.
Seul `CombatPlayer` apporte deux champs de niveau. La réouverture
SQLite est vérifiée avant puis après l’arbitrage et la publication.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -q
```

Aucun déploiement, lancement de partie réelle ni changement d’interface.
