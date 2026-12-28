# T06 — Calcul du duel et déclenchement conditionnel

Deux primitives isolées, pas encore raccordées au moteur d'un tour. Elles
ne changent ni les anciens profils ni les ordres disponibles dans le web.

## Sources effectivement consultées

[R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VII.1.2–3, p. 37–39, et § VIII.1, p. 47. [Référence 2002 v1.0, T06 et A7](../regles/reference-jeu-2002.md#8-premiers-cas-de-recette).
La recette lit l'exemple chiffré de la p. 38 indépendamment du code.

## Contrat

- Tir sur flotte. Arrondi supérieur des vaisseaux touchés, défense
  pondérée par type de vaisseau et taux de remplissage, nouvel arrondi
  supérieur pour les pertes. Le calcul utilise des fractions exactes.
  Les VC sont retirés d'abord. La perte de cargaison de type unique est
  l'excédent au-delà de la capacité restante.
- Duel. Les deux tirs utilisent les flottes initiales, même si l'un
  d'eux élimine ensuite tous les vaisseaux de sa cible. Le contrôle
  d'orbite et l'admissibilité des ordres restent à l'intégrateur.
- Riposte. À partir de causes directes admissibles données par
  l'appelant, une agression par le propriétaire de la cible contre
  l'auteur du conditionnel ou un de ses alliés peut activer le tir.
  Un largage isolé ne qualifie pas. Les tirs conditionnels ne déclenchent
  pas d'autres tirs conditionnels (interprétation A7 approuvée).

## Recette

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_duel.py -v
```

L'exemple R02 produit 11 VC et, de l'autre côté, 2 VT avec 4 unités de
cargaison restantes. Vérifier aussi le plafonnement des pertes, l'inversion
des deux flottes et l'absence de cascade de riposte. Pas de moteur de
combat complet ici, pas de résolution des protections, de cargaison mixte,
d'embuscade, d'attaque de robots ou de bombe, ni de validation côté joueur.
