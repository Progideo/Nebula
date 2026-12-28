# T05 — Transferts simultanés de VC et VT entre flottes

Le profil explicite `transferts-flottes/1` prolonge le sondage et la
construction. Le transfert n’est ni un mouvement ni un cadeau de flotte.
Le joueur possède la source, mais n’a pas besoin de posséder la destination.
Les flottes sont distinctes, toutes deux non neutres et en orbite du
même monde. La décision de ne traiter que ce cas borne cette tranche.

## Sources réellement consultées

- [R02, PDF de S. Charlier du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
  obtenu depuis [Ludimail](https://nebula.ludimail.net/regles/).
  § V.4 p. 25 pour le transfert à autrui et l’interdiction de transférer
  le même vaisseau deux fois, § VIII.1 p. 46 pour le poids 11, et annexe
  p. 50 pour les deux syntaxes. Pagination imprimée.
- [H99, Tout sur l’éval](https://nebula.ludimail.net/regles/eval.html),
  étape 11 et fin des transferts, pour la description explicite des
  retraits, puis des arrivées.
- [Référence de jeu 2002 v1.0](../regles/reference-jeu-2002.md), § 3, décision A1
  et oracles T03/T05. Les procédures
  [règles](../../.agents/skills/nebula-regles/SKILL.md) et
  [recette](../../.agents/skills/nebula-recette-tours/SKILL.md) ont cadré
  les résultats attendus avant l’implémentation.

## Contrat et garde-fous

- Action structurée `TRANSFER_VC` ou `TRANSFER_VT`, source et destination
  par identifiant de flotte, quantité entière positive. Correspondances
  historiques `F_f T x VC F_g` et `F_f T x VT F_g`. Aucune importation,
  exportation ou lecture de syntaxe historique n’est ajoutée.
- Le stock est celui du début du poids 11, après les sondages et les
  constructions. Une ligne qui dépasse à elle seule le stock initial
  de sa source n’a aucun effet. Si plusieurs lignes chacune admissible
  dépassent ensemble ce stock, le scénario est refusé avant de livrer
  quoi que ce soit. Par exemple, une flotte à 2 VC ne départage pas deux
  demandes de 2 VC par ordre d’arrivée ou par identifiant. Les sources
  consultées ne donnent pas de priorité pour cette allocation.
- Deux passes séparent tous les retraits de toutes les livraisons.
  Si A envoie son seul VC à B tandis que B (vide) tente d’en envoyer
  un à C, la ligne de B reste sans effet et B conserve le VC reçu. B
  pourrait donner un VC qu’il possédait avant le poids 11, jamais celui
  de A. Une flotte équipée après les transferts peut ensuite sauter
  au poids 14 si le déplacement est recevable.
- Aucun MP ne suit les vaisseaux. La source doit pouvoir garder sa
  cargaison avec la capacité minimale garantie après ses retraits,
  avant tout apport. Une perte ou un déplacement de la cargaison
  n’est pas inventé et l’aperçu ne dépend pas d’un niveau CAR ni
  d’une cargaison adverse cachée. Les transformations, les transferts
  vers une flotte neutre et les transferts flotte-monde, autres que la
  conversion VP→VI déjà présente, restent hors tranche.
- La saisie repose sur les flottes propres et, pour une cible d’autrui,
  sur le seul rapport officiel du compte. Elle n’utilise que l’identifiant
  et la position des flottes étrangères publiées. Le refus ne distingue
  pas une cible inconnue, une cible hors orbite ou une cible inéligible.
  L’aperçu ne prédit pas les transferts d’autrui. Pour une flotte vide,
  un donneur étranger co-orbitant et déjà publié permet seulement de
  signaler un déplacement **conditionnel**. Le calcul, pas la saisie,
  tranche s’il y a bien eu livraison. Aucun écran n’est ajouté.

## Recette

Les [tests T05](../../tests/regles/test_transferts_flottes.py) exercent le cas
A→B→C, le cumul des deux types, l’indépendance de l’ordre de saisie,
le dépassement de stock, le surplus de cargaison, le VC déjà consommé
par un sondage (T03), le déplacement consécutif, la visibilité et la
réouverture SQLite. Les anciens profils continuent de refuser ces ordres
et leurs scénarios de recette restent inchangés.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -q
```

Aucune nouvelle interface, exécution de partie réelle ou publication.
