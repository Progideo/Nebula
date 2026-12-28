# Nebula — Maquette de la mise en valeur (MEVA)

**Maquette validée le 12 décembre 2026**, avec un avertissement quand
le nombre de VC dépasse les places restantes du rapport. La planche
statique utilise une partie fictive.

Sources : R02 § VI.6.2 pp. 33–35 (ordre `F_f E x VC P` ou `CM`,
indicateur « visible par tous », cas particulier), § VIII.1 p. 47
(poids 12), [D31 et D35](../decisions/README.md). Parcours repris de la
[maquette des trésors validée](maquette-tresors.md).

![Fiche du monde W1 avec E = 3/8, formulaire Mettre en valeur, ordre ajouté puis rapport publié avec E = 5/8 et le motif Mises en valeur.](maquettes-nebutil/12-meva.svg)

## Parcours proposé

1. Depuis la carte du dernier rapport, Aster, Explorateur, ouvre W1.
   La fiche affiche l’indicateur **Mises en valeur E = 3/8**, daté
   de l’observation. Elle propose **Mettre en valeur** si une flotte
   propre avec des VC y est publiée.
2. Le formulaire, dans le bloc de création de la page Ordres, demande
   une action nommée et des champs typés :
   - la flotte propre en orbite ;
   - le nombre de VC, borné par la flotte publiée ;
   - l’effet, **Population** ou **Capacité minière**.

   Il rappelle les places restantes selon le rapport, `8 − E`, et la
   règle D35 en cas de dépassement collectif.
3. **Ajouter au brouillon** range l’ordre sous le monde W1. L’aperçu
   le marque comme effet conditionnel. Rien ne réserve une place.
   **Envoyer mes ordres** reste sous la liste intégrale, comme dans
   les maquettes validées.
4. Après publication, le rapport montre le nouvel indicateur, les VC
   restants et le motif de score **Mises en valeur**.

## Visibilité

| Rôle ou situation | Affichage |
| --- | --- |
| Tout joueur voyant W1 au tour T | E = x/8 du tour T, comme les autres détails du monde. |
| Observation ancienne | « E = x/8 au tour t » en lecture seule. Aucun calcul de places à jour. |
| Autres Explorateurs | Ni l’ordre, ni les VC engagés, ni les points d’Aster. Seul l’indicateur publié change. |
| Classe autre qu’Explorateur | Indicateur visible, formulaire absent. |
| Arbitre | Inchangé : ordres gelés et résultat dans le suivi existant. |

## Choix validés

- **Saisie des VC.** Le champ propose de 1 au total des VC publiés de
  la flotte, sans plafonner aux places restantes. Au-delà des places
  du rapport, le formulaire et l’aperçu affichent un avertissement :
  « Au-delà de N places, tous les VC engagés seront perdus (D35). »
  Ce n’est pas un refus, car D35 autorise l’ordre.
- **Indicateur public.** Il est affiché dans la fiche de tout monde
  vu en détail, pour toutes les classes.
- **Effets.** La croissance (+2,5 % par VC et +5 au maximum de
  population) et l’avance de trois tours du compteur minier ne sont
  pas affichées dans la première version. Seuls l’indicateur et le
  score sont publiés.
