# Sondage par VI ou VP depuis un monde

Le profil optatif `sondage-protections/1` reprend `capture-enveloppes/1`.
Il ajoute les deux sondages planétaires, sans remplacer le
[sondage par VC](sondage-vc.md) et sans ouvrir de formulaire.

| Ordre structuré | Correspondance R02 | Vaisseau sacrifié |
| --- | --- | --- |
| `PROBE_VI` | `VI M_m S M_n` | Un VI du monde de départ. |
| `PROBE_VP` | `VP M_m S M_n` | Un VP du monde de départ. |

Ces ordres portent le monde de départ possédé et sa cible voisine, sans
champ quantité. [R02, 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ V.1 p. 22, fixe le sacrifice d’un vaisseau de protection déjà présent
à l’ouverture et la liaison de voisinage. Le § VIII.1 p. 46 place le
sondage au poids 2, avant les constructions, et précise que le monde
est vu dans son état de fin de tour.

Les demandes sont comptées par monde et par type avant tout sacrifice.
Deux demandes de VI avec un seul VI disponible font refuser le lot avec
le diagnostic de pénurie, sans attribuer le vaisseau à la première ligne.
Un VP n’est pas substitué à un VI et une construction au poids 3 ne
rend pas rétroactivement un sondage possible. Le sacrifice ne coûte
aucune UP et ne déplace ni flotte ni cargaison. Les gardes de blocus
variable demeurent en place si le retrait change les défenses du blocus.

L’aperçu exige le monde propre et la liaison vers une destination du
rapport publié. Il compte les protections d’ouverture pour les sondages
et retranche ensuite les sacrifices des stocks connus des poids 7 et 11.
Il ne prédit pas ce que le joueur trouvera à la cible. À connaissance
égale, une destination signalée donne le même aperçu qu’elle soit
ordinaire ou un trou noir.

Le rapport propre autorise une observation de fin de tour comme pour un
sondage par VC. Un trou noir est identifié sans traversée, sans nouvelles
liaisons et sans tirage. Aucun ordre, message ni rencontre de sondage
n’est communiqué au joueur sondé ou à un tiers. Leurs observations
indépendantes gardent leurs droits ordinaires. L’archive du rapport
précédent, les sauvegardes et les profils antérieurs sont inchangés.

L’oracle joint un sondage VI d’un voisin ordinaire, un sondage VP d’un
trou noir et deux constructions. Au poids 2, le monde source passe de
2 VI et 1 VP à 1 VI et 0 VP sans dépenser de MP. Son VI du poids 3
n’arrive qu’ensuite. Le rapport propre voit néanmoins le VP construit
par l’autre joueur sur le monde ordinaire, à la fin du tour.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_protection_probes_turn.py -v
```
