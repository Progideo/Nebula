# Les prises

## Un monde

| Moyen | Poids | Condition |
| --- | --- | --- |
| Émigrer ou décharger des habitants | 5 | Sur un monde neutre, et sans habitant pour un déchargement. Qui en envoie le plus le prend ; des convertis comptent pour leur Foi ; à égalité, il reste neutre. Ses VI et VP n’y changent rien |
| Des robots | 5 ou 14 | Il reste des robots après le combat. Les protections n’arrêtent pas les robots |
| La conversion | 15 | Tous ses habitants sont convertis : il passe à leur Foi, quels que soient les vaisseaux présents |
| Des vaisseaux en guerre | 15 | Le monde a des habitants, mais ni VI ni VP, et un seul joueur y est en guerre |

Pour la prise par des vaisseaux :

- si plusieurs joueurs y sont en guerre, le monde devient **neutre**. Le propriétaire et le neutre comptent, les flottes de VT aussi, et deux agresseurs alliés
  entre eux restent deux joueurs ;
- il reste à son propriétaire si tous ceux qui y sont en guerre l’ont déclaré allié. Si un seul ne l’a pas fait, ses alliés comptent comme les autres et le monde peut devenir neutre ;
- un monde robotisé ou entièrement converti ne se prend pas ainsi.

Émigrer se fait vers un monde voisin. Vers un trou noir, les émigrés sont perdus. Sur un monde qui a déjà un propriétaire, ils s’ajoutent à sa
population, sans le prendre ; sur un monde robotisé, ils combattent les robots. L’envoi refuse d’émigrer des habitants vers un monde que le joueur sait robotisé, et
des robots vers un trou noir ou un monde qu’il ne voit pas ce tour.

Fichiers : `regles/phases/arrivals.py`, `regles/ordinary_capture.py`, `regles/phases/conquest.py`.

## Convertir

Au poids 15, chaque converti, chaque VC d’une flotte en guerre d’un Missionnaire et chaque VP d’un monde à lui convertit un quart d’habitant. Le reste
se tire au sort. Si plusieurs Foi sont présentes, une seule l’emporte, tirée au sort selon leurs forces, les plus faibles étant écartées (NBL-D473) ; les convertis des autres
redeviennent des non-convertis. Les robots ne se convertissent pas.

Fichiers : `regles/phases/faith.py`, `regles/conversion.py`.

## Une flotte

- Une **flotte sans vaisseau** suit son monde : elle va au seul joueur qui y est en guerre ou y a des protections. Sinon, elle devient neutre.
- **Piratage** (automatique, poids 17) : un Pirate dont les VC en guerre sont au moins trois fois plus nombreux que tous les vaisseaux adverses en guerre, ceux de ses alliés
  et les VI et VP du monde compris, prend toutes les autres flottes en orbite, même neutres, vides ou en paix, sauf celles de ses alliés déclarés.
- En **CRUEL**, tout joueur pirate de la même façon, à vingt contre un (NBL-D509).
- La cargaison suit la flotte. Ce qui dépasse la place du nouveau propriétaire est perdu.

Fichier : `regles/piracy_turn.py`.

## Piller

Le propriétaire pille son monde (poids 16). L’ancien propriétaire qui vient de le perdre le peut aussi, si le nouveau l’a déclaré pilleur. S’ils sont deux à le demander, un
seul pille, tiré au sort.

- Le monde perd un tiers de ses habitants, arrondi au plus proche, et en garde un au moins. Les robots sont épargnés.
- Il n’extrait rien pendant quatre tours, et peut être pillé de nouveau au quatrième tour qui suit.

Les points dépendent de la classe : voir [les classes](classes-et-points.md#pillages).

Fichiers : `regles/world_phase.py`, `regles/phases/conquest.py`.

## Offrir

Un monde ou une flotte s’offre (poids 17) à un joueur déjà rencontré. La flotte arrive en paix. Un cadeau ne se transmet pas deux fois dans le tour.

Fichiers : `regles/world_gifts.py`, `regles/fleet_gifts.py`.
