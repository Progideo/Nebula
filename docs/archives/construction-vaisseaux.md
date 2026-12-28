# T02b — Construire des vaisseaux au poids 3

La règle de référence est le [règlement du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), §§ IV.1 et VIII.1, repris dans la [référence approuvée](../regles/reference-jeu-2002.md). Cette tranche complète la [construction de VC](construction-vc.md) sans modifier les profils déjà enregistrés.

| Ordre structuré | Correspondance R02 | Résultat au poids 3 |
| --- | --- | --- |
| `construire_vc` | `M_m C x VC F_f` | VC sur la flotte du joueur en orbite du monde source |
| `construire_vt` | `M_m C x VT F_f` | VT sur la flotte du joueur en orbite du monde source |
| `construire_vi` | `M_m C x VI` | VI sur le monde source, sans cible flotte |
| `construire_vp` | `M_m C x VP` | VP sur le monde source, sans cible flotte |

Chaque vaisseau consomme une UP. Dans le profil de la tranche, le joueur doit posséder le monde au départ, et le budget commun des constructions et de l'émigration est borné par les industries, la population et les MP. Seuls les MP sont débités par la construction. Le sondage au poids 2 ne bénéficie pas du stock construit au poids 3. Un VP ou VT construit est disponible au transfert du poids 11. Un VT suffit à rendre une flotte non vide pour un saut ordinaire.

Le nouveau profil `construction-vaisseaux/1` conserve les gardes du profil duel. Il ne gère ni la production d'industries ni les captures de flotte sur monde protégé, ni la sélection des nouveaux codes dans le formulaire web. L'aperçu raisonne uniquement sur la possession, l'orbite et les stocks publiés. Les tests d'intégration couvrent les permutations, les budgets, les poids 3/11/14 et les projections distinctes, ainsi que le refus dans l'ancien profil.
