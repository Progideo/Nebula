# Lot 15c — Trois tours consécutifs en recette locale

Ce lot relie carte et dossier initial, ouverture des tours, dépôts,
accord, calcul et publication **sur une partie entièrement fictive** en
mémoire de test et SQLite temporaire. Il ne prétend pas jouer le profil
complet de 2002 ni remplacer la recette du pilote réel.

## Contrat

`next_snapshot(game, tour_precedent, revision)` utilise exclusivement le
résultat privé déjà **publié** pour ce tour. Il reconstruit le prochain
instantané à partir des mondes, flottes et scores officiels. Il conserve
la version de tranche et les autres champs de configuration. `open_next`
reçoit l'échéance choisie par l'appelant interne et s'appuie sur le
refus des révisions incohérentes du service des tours. L'opération
identique ne crée pas de doublon.

La fin avec calcul des bonus n'est pas implémentée ici. La commande
n'ouvre pas le dernier tour dans une tranche qui ne sait pas le résoudre.
Aucune tentative de déduire cette échéance de fin n'est visible sur un
écran joueur. Aucun planificateur, avis réel, formule de classement
ou déploiement.

## Recette

[Scénario pilote §§ 2–6](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal),
[NBL-D04](decisions.md), [tour zéro](tour-zero.md) et
[orchestration durable](orchestration-tour.md).

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_local_pilot.py -v
```

Trois tours arbitrés consécutifs avec échéances fictives, dont un ONR et
des dépôts vides explicites. L'accord vient d'un compte distinct. La
publication ne mélange pas les rapports. Les scores sont repris d'un
tour à l'autre. Le rapport initial propre reste lisible après réouverture
de SQLite. Les autres recettes isolent les pannes et les notifications.
