# Émigration ordinaire vers un trou noir

Le profil optatif `emigration-trou-noir/1` reprend le profil
`mines-population-locale/1`. Les anciens profils gardent leur refus de
cette destination et leurs formats. Aucun nouvel ordre n’est introduit.

| Point | Règle attestée et portée |
| --- | --- |
| Départ | [R02, 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § IV.2, p. 14–15, exige un monde de départ industrialisé et une liaison. La correspondance pour les habitants non convertis reste `M_m E x N M_n`. Comme pour un départ ordinaire, chaque habitant coûte 1 UP, débitée avec le départ au poids 5 (§ VIII.1, p. 46). |
| Destination | R02 § IV.2, p. 15, dit que les émigrants sont perdus et ne sont pas envoyés sur un monde au hasard. Il n’y a ni arrivée, ni capture, ni changement de possession dans le trou noir, et aucun report sur un autre monde. Plusieurs départs vers le même trou noir ne concourent pas à une capture. Aucun tirage de téléportation n’est demandé. |
| Mine de départ | Les habitants perdus ont déjà quitté la population locale au poids 5. D13 les exclut de la main-d’œuvre de mise au point une seule fois, comme pour les autres départs. L’extraction éventuelle n’alimente pas le budget de ce tour. |
| Visibilité | R02 § III.3, p. 9, décrit la découverte lors du passage d’une flotte et le cas particulier de l’explorateur. R02 § V.1, p. 22, indique explicitement l’identification lors d’un sondage. § IV.2 ne l’atteste pas pour des habitants perdus. Cette tranche n’en tire donc aucune identification, coordonnée, liaison, observation ou rencontre nouvelle. Les mécanismes de connaissance déjà autorisés, dont le sondage et le RAD, ne sont pas modifiés. |

L’arbitrage trace le départ perdu avec sa quantité dans ses données internes.
Le rapport propre confirme l’exécution de l’ordre, mais ne reproduit pas la
trace interne ni ne transforme le signalement en observation. Le rapport de
l’autre joueur ne reçoit aucune trace de l’ordre. L’aperçu, limité au rapport
précédent, est le même pour un voisin signalé, qu’il soit réellement ordinaire
ou un trou noir. Le parcours de saisie garde son refus si la nature du trou
noir est déjà publiée. Ce refus est une borne actuelle de l’interface, pas
une interdiction de la règle de 2002.

L’oracle utilise une mine de 5 habitants et 4 MP. Une personne part par une
liaison signalée. Au poids 5, la mine a 4 habitants et 3 MP. Le trou noir et
le monde voisin au-delà restent vides et neutres. Sans naissance et avec une
capacité d’extraction suffisante, la mine extrait 4 MP et termine à 7 MP.
Le seul tirage est celui de la croissance déjà prévue, pas un tirage de
destination. À connaissance publique identique, le contre-oracle remplace
le trou noir par un monde ordinaire et vérifie une arrivée réelle sans
changement de l’aperçu.

Les gardes de la tranche héritée, notamment le blocus et le départ qui vide
entièrement un monde possédé, restent en place. Les convertis, les robots,
la traversée par une flotte, le traitement de l’explorateur et ses éventuels
points ne font pas partie de ce lot.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_black_hole_emigration.py -v
```
