"""Lot Q, bloc B : reprise de parties de la chaîne du Missionnaire (registre des convertis, Q11).

Outil de mesure hors de la découverte de `unittest` (nom sans préfixe `test`). Pour chaque famille, des galaxies tirées
par les générateurs des tests de la chaîne jouent deux tours avec ordres (dépôt réel, second dépôt sans les ordres
refusés) puis un tour sans ordre, sur `GameTurns` (clôture, résolution, publication). Après chaque tour publié, toute
la partie passe par le point de reprise (`_checkpoint.capture` puis `restore`) : `reprise_ok` si la reprise redonne la
même capture, sinon `REPRISE_<motif>` (faux refus à expliquer). Les familles `cargaison` et `tirs` sont mesurées par
les fuzz de `test_missionnaire_cargaison` (`restore=True`) et `test_missionnaire_tirs` (`restore_all=True`).

Usage :

    PYTHONPATH=src:tests python3 tests/reprise_lot_q_mesure.py <graine> <parties> [famille…]

Familles : `conversion` (`faith_state`, `envelope_orders`), `emigration`, `deconversion`, `jihad` ; défaut : toutes.
"""

from collections import Counter
from dataclasses import replace
from datetime import timedelta
import random
import sys

from nebula import _checkpoint
from nebula.coloniser import InvalidTurn, UnsupportedScenario
from test_missionnaire_conversion import seeded_draws
from test_turns import H, TICK


def _families():
    import test_missionnaire_conversion as m3
    import test_missionnaire_deconversion as m5
    import test_missionnaire_emigration as m4
    import test_missionnaire_jihad as m7
    return {
        "conversion": (m3.faith_state, m3.envelope_orders, m3.open_game),
        "emigration": (m4.emigration_state, m4.emigration_orders, m3.open_game),
        "deconversion": (m5.deconversion_state, m5.deconversion_orders, m3.open_game),
        "jihad": (m7.jihad_state, m7.jihad_orders, m7.open_game),
    }


def following(state, result):
    """Instantané du tour suivant : état final, registres du résultat, scores."""
    return replace(state, turn=state.turn + 1, revision=f"v{state.turn + 1}", worlds=result.final.worlds,
                   fleets=result.final.fleets, converts=result.converts, jihad=result.jihad, robots=result.robots,
                   bombs=result.bombs, population_cargo=result.population_cargo, convert_cargo=result.convert_cargo,
                   robot_cargo=result.robot_cargo,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players))


def play(family, rng, seed, stats, turns=((True,), (True,), (False,))):
    make_state, make_orders, open_game = _families()[family]
    try:
        state = make_state(rng, seed)
        app = open_game(state)
    except Exception:  # noqa: BLE001 — départ refusé par le générateur.
        stats["depart_refuse"] += 1
        return
    now = [H - TICK]
    app._clock = lambda: now[0]
    deadline, plans = H, {}
    for index, (with_orders,) in enumerate(turns):
        if index:
            app.open(state, deadline)
        now[0] = deadline - TICK
        for p in state.players if with_orders else ():
            account = "compte-" + p.id.lower()
            orders = make_orders(rng, state, p.id)
            first = app.submit(account, state.turn, orders)
            if first.receipt is None:
                flagged = {i for d in first.review.diagnostics if d.severity == "erreur" for i in d.orders}
                kept = tuple(o for o in orders if o.id not in flagged)
                if not kept or app.submit(account, state.turn, kept).receipt is None:
                    app.submit(account, state.turn, ())
        now[0] = deadline
        batch = app.close(state.turn)
        try:
            app.resolve(state.turn, seeded_draws(seed * 10 + index))
        except (InvalidTurn, UnsupportedScenario) as error:
            stats["tour_leve:" + str(error)] += 1
            return
        app.publish(state.turn)
        result = app._publication._resolved[state.turn].result
        stats["tours_resolus"] += 1
        stats["tours_avec_convertis"] += bool(result.converts)
        stats["conversions"] += sum(e.kind == "conversion" for e in result.events)
        stats["conflits_de_foi"] += sum(e.kind == "conflit_de_foi" for e in result.events)
        plans[state.turn] = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        payload = _checkpoint.capture(app, plans)
        try:
            restored, again = _checkpoint.restore(payload, lambda: deadline)
            stats["reprise_ok" if _checkpoint.capture(restored, again) == payload else "REPRISE_differente"] += 1
        except ValueError as error:
            stats["REPRISE_" + str(error)] += 1
        state = following(state, result)
        deadline += timedelta(days=7)


def main(argv):
    seed0, count = int(argv[1]), int(argv[2])
    families = tuple(argv[3:]) or tuple(_families())
    total = Counter()
    for family in families:
        rng, stats = random.Random(f"{seed0}:{family}"), Counter()
        for i in range(count):
            play(family, rng, seed0 * 100000 + i, stats)
        total.update({k: v for k, v in stats.items() if k.startswith(("reprise", "REPRISE"))})
        print(f"## {family} — " + ", ".join(f"{k}={v}" for k, v in sorted(stats.items())))
    print("TOTAL " + ", ".join(f"{k}={v}" for k, v in sorted(total.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
