"""Fuzz NBL-D70 du profil `alliances/1` (NBL-D177).

Pour chaque galaxie de `parite_fuzz` (registre d'alliances tiré, Empereurs ou Pirate), aux tours 4 et 6, le lot
accepté au dépôt de chaque joueur (rapport projeté par `view_of`, contrôle `validate`, déclarations « A : j » et
« E : j » comprises) est résolu seul, puis suivi de trois tours sans ordre. Toute levée est comparée à celle du même
lot, sans ses déclarations d'alliance, sous `rapport-chargements-mp/1` sur le même état sans registre, puis sur cet
état avec les flottes des autres joueurs en paix (posture cachée au dépôt) : une levée que la base a aussi (même code)
est une levée de base héritée ; toute autre est imputable au lot « Alliances ».

    PYTHONPATH=src:tests python3 tests/alliances_fuzz.py 300 [--pirates]
"""

from collections import Counter
from dataclasses import replace
import random
import sys

from nebula.coloniser import ALLIANCE_DECLARATIONS, ALLIANCES_PROFILE, MP_LOAD_REPORT_PROFILE
import parite_fuzz as pf


def _chain(state, orders, seed, idle=3):
    """Code de la première levée du lot puis de `idle` tours sans ordre, ou `None` ; et le nombre de tours."""
    result, code = pf.outcome_of(state, orders, seed)
    if code is not None:
        return code, 0
    for step in range(1, idle + 1):
        state = pf.following(state, result, state.turn + 1)
        result, code = pf.outcome_of(state, (), seed)
        if code is not None:
            return code, step
    return None, idle


def _base(state):
    return replace(state, profile=MP_LOAD_REPORT_PROFILE, alliance_grants=None)


def run(galaxies, *, base_seed=20261214, pirates=False):
    stats, inherited, own = Counter(), Counter(), Counter()
    for seed in range(galaxies):
        rng = random.Random(f"{base_seed}-alliances-{'pirates-' if pirates else ''}{seed}")
        state = pf.random_state(rng, ALLIANCES_PROFILE, seed, pirates=pirates)
        stats["registres_non_vides"] += bool(state.alliance_grants)
        for turn in (4, 6):
            base, _ = pf.outcome_of(state, (), seed)
            if base is None:
                stats["ouverture_ou_automatique"] += 1
                break
            batch = []
            for player in pf.PLAYER_IDS:
                orders, ok = pf.accepted_orders(state, player, pf.random_orders(rng, state, player))
                if not ok:
                    continue
                stats["lots_acceptes"] += 1
                stats["declarations"] += sum(o.action in ALLIANCE_DECLARATIONS for o in orders)
                batch.extend(orders)
                code, _ = _chain(state, orders, seed)
                if code is None:
                    stats["lots_sans_levee"] += 1
                    continue
                plain = tuple(o for o in orders if o.action not in ALLIANCE_DECLARATIONS)
                # Une alliance n'a, sur le blocage, l'embuscade et la capture, que l'effet de la paix des flottes du
                # déclarant (§ VII.3.4 p. 43) ; leur posture est cachée au dépôt (NBL-D70). Référence : la base, sur
                # le même état, puis avec les flottes des autres joueurs en paix.
                calm = replace(_base(state), fleets=tuple(
                    replace(f, peaceful=True) if f.owner not in (None, player) else f for f in state.fleets))
                references = {_chain(_base(state), plain, seed)[0], _chain(calm, plain, seed)[0]}
                (inherited if code in references else own)[code] += 1
            result, _ = pf.outcome_of(state, tuple(batch), seed)
            if result is None:
                break
            stats["tours_resolus"] += 1
            stats["effets_possibles"] += bool(result.alliance_grants)
            state = pf.following(state, result, turn + 1)
            nxt, _ = pf.outcome_of(state, (), seed)
            if nxt is None:
                break
            state = pf.following(state, nxt, turn + 2)
    return stats, inherited, own


if __name__ == "__main__":
    count = int(next((a for a in sys.argv[1:] if not a.startswith("--")), 200))
    print(*run(count, pirates="--pirates" in sys.argv), sep="\n")
