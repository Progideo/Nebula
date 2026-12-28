# T11 — Graine de tour et rejeu durable

Les tirages d'un tour pourront être calculés à la demande sans les
énumérer à la main. Cette brique interne conserve la graine avant le
calcul, la rattache au lot gelé exact et ne change pas l'algorithme de
jeu. Les anciens plans par clés restent valides sans migration.

## Sources et contrat

[Spécification approuvée § 4](https://chatgpt.com/library?file_id=libfile_fde3_f-5e88d12bdf008191ab89ce9037e17ce5_72ea1bff1f588191993ad969985db4cb&account_id=personal),
[T11](../regles/reference-jeu-2002.md#8-premiers-cas-de-recette),
[reprise durable](reprise-durable.md) et [orchestration](orchestration-tour.md).

`DurableGame.prepare_seed(turn, seed)` reçoit 32 octets représentés en
hexadécimal minuscule. Le plan et son algorithme `graine-shake256/1`
sont privés. Même graine, même empreinte, clé et borne donnent le
même résultat. Un rejet des valeurs du dernier intervalle supprime
le biais de réduction modulo. Le lot, le domaine de la clé et la borne
participent au calcul. Un changement de graine ou de type de plan
pour le même lot est refusé. Le journal continue de garder chaque
clé, borne et valeur avec le protocole du moteur `tirage-injecte/1`.
À la restauration, le plan doit reproduire ces valeurs.

`run_due(game, turn, seed=...)` fixe la graine après la clôture et
après l'accord éventuel. Il ne prend jamais à la fois une liste de tirages
et une graine. La graine ne figure pas dans les rapports ni l'aperçu.
Les valeurs publiques ne dépendent pas d'un état pseudo-aléatoire
global ou de l'ordre d'appel.

L'orchestrateur interne peut également demander `use_system_seed=True`.
Après le gel et l'accord éventuel, SQLite vérifie sous verrou si le lot a
déjà un plan. À défaut, le service génère les 32 octets et les enregistre
dans la même transaction. Deux appels concurrents ne peuvent ni tirer
deux graines officielles ni remplacer une source manuelle existante. Une
panne du moteur ou de la publication ne recrée pas de graine. L'option
n'ouvre pas de tour, ne planifie pas son exécution et ne modifie pas le
mode de gestion.

## Recette

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_seeded_turn.py -v
```

Vecteur fixé par version, domaines lot/clé, une valeur en borne 1,
réouverture entre scellement et résolution, rejeu et refus d'une graine
différente ou du plan manuel concurrent. Pas d'implémentation de la
traversée du trou noir ni de planificateur dans cette tranche.
