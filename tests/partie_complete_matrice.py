"""Matrice des prédicats et des actions par profil : contrôle du lot S1 (NBL-D268, § 5.1 de `docs/archives/partie-complete.md`).

Outil de recette hors de la découverte de `unittest` (nom sans préfixe `test`). Il évalue, pour chaque profil
`*_PROFILE` de `nebula.coloniser` et pour le profil par défaut `Profile()`, tous les prédicats
`*_supported(profile)`, `action_supported(profile, action)` pour chaque action, ainsi que `_combat_player_type`
et `_blockade_rules`. Usage :

    PYTHONPATH=src python3 tests/partie_complete_matrice.py                 # matrice JSON de ce dépôt
    python3 tests/partie_complete_matrice.py --comparer <src_a> <src_b>     # deux moteurs, processus séparés

Avec `--comparer`, chaque côté est évalué dans un processus séparé (`PYTHONPATH=<src>`), puis les deux matrices
sont comparées sur les profils et les prédicats communs. Le résultat est « IDENTIQUE » si aucune case ne diffère ;
les profils et prédicats présents d'un seul côté sont listés, et un prédicat nouveau doit être faux pour tous les
profils communs (sinon « DIFFERENT »). Code de sortie 0 si identique, 1 sinon.

Mesure du lot S1 : `python3 tests/partie_complete_matrice.py --comparer /tmp/s1/base/src src` (base : `main`
289413f).
"""
import inspect
import json
import os
import subprocess
import sys


def matrix():
    import nebula.coloniser as C

    profiles = {name: value for name, value in vars(C).items()
                if name.endswith("_PROFILE") and isinstance(value, C.Profile)}
    profiles["Profile()"] = C.Profile()
    predicates = {name: f for name, f in vars(C).items()
                  if name.endswith("_supported") and callable(f)
                  and list(inspect.signature(f).parameters) == ["profile"]}
    out = {}
    for pname, profile in sorted(profiles.items()):
        row = {"slice": profile.slice}
        for name, f in sorted(predicates.items()):
            row[name] = bool(f(profile))
        for action in C.Action:
            row["action:" + action.name] = bool(C.action_supported(profile, action))
        row["_combat_player_type"] = C._combat_player_type(profile).__name__
        row["_blockade_rules"] = C._blockade_rules(profile).slice
        out[pname] = row
    return out


def _run(src):
    env = dict(os.environ, PYTHONPATH=src)
    done = subprocess.run([sys.executable, os.path.abspath(__file__)], env=env, capture_output=True, text=True,
                          check=True)
    return json.loads(done.stdout)


def compare(a, b):
    common = sorted(set(a) & set(b))
    only_a, only_b = sorted(set(a) - set(b)), sorted(set(b) - set(a))
    diffs, new_true = [], []
    keys_a = set().union(*(a[p].keys() for p in common)) if common else set()
    keys_b = set().union(*(b[p].keys() for p in common)) if common else set()
    for p in common:
        for k in sorted(keys_a & keys_b):
            if a[p].get(k) != b[p].get(k):
                diffs.append((p, k, a[p].get(k), b[p].get(k)))
        for k in sorted(keys_b - keys_a):
            if b[p][k] not in (False,):
                new_true.append((p, k, b[p][k]))
        for k in sorted(keys_a - keys_b):
            if a[p][k] not in (False,):
                new_true.append((p, k, a[p][k]))
    cells = len(common) * len(keys_a & keys_b)
    print(f"profils communs {len(common)} ; cases comparées {cells} ; prédicats et actions communs "
          f"{len(keys_a & keys_b)}")
    print("profils seulement a :", only_a)
    print("profils seulement b :", only_b)
    print("clés seulement a :", sorted(keys_a - keys_b))
    print("clés seulement b :", sorted(keys_b - keys_a))
    for d in diffs[:50]:
        print("DIFF", *d)
    for d in new_true[:50]:
        print("NOUVELLE_CLE_VRAIE", *d)
    ok = not diffs and not new_true
    print("IDENTIQUE" if ok else f"DIFFERENT ({len(diffs)} cases, {len(new_true)} clés nouvelles vraies)")
    return ok


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--comparer":
        sys.exit(0 if compare(_run(os.path.abspath(sys.argv[2])), _run(os.path.abspath(sys.argv[3]))) else 1)
    json.dump(matrix(), sys.stdout, sort_keys=True, ensure_ascii=False)
