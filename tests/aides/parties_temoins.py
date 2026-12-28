"""Parties témoins : des parties entières, jouées par des robots, dont chaque tour doit garder le même résultat.

Elles servent de filet quand on réorganise le moteur sans vouloir changer une règle. Si un changement de règle est voulu,
relire les écarts, puis mettre le fichier à jour : `PYTHONPATH=src python3 -m tests.aides.parties_temoins`.
"""

import json
import random
import sys
from hashlib import sha256
from pathlib import Path

ICI = Path(__file__).resolve().parent
FICHIER = ICI / "parties_temoins.json"
TOURS = 20
# (graine, variante, trésors)
PARTIES = tuple((seed, "complet", (False, "mondes", "flottes")[seed % 3]) for seed in range(9)) + tuple(
    (seed, "cruel", False) for seed in range(9, 12))


def empreinte(value) -> str:
    return sha256(repr(value).encode()).hexdigest()[:16]


def jouer(seed: int, variante: str, tresors) -> list[str]:
    """Empreinte du résultat de chaque tour. Les ordres viennent d'abord de robots prudents, puis du hasard."""
    from tests.aides import partie_complete_mesure as mesure
    from tests.aides import robotron_mi_partie as robots

    rng = random.Random(seed)
    if variante == "cruel":
        state, reports, names = mesure.make_cruel_start(seed)
    else:
        state, reports, names = mesure.make_start(rng, seed, mesure.CLASSES, "petit", TOURS, tresors)
    roles = {p.id: p.role for p in state.players}
    game, found = mesure.Game(state, reports, names), []
    for step in range(TOURS):
        prudent = step < 8
        for player in game.state.players:
            orders = mesure.gen_orders(rng, game.report(player.id), player.id, roles[player.id],
                                       "bot" if prudent else "fuzz")
            if prudent:
                orders = robots.bot_raids(rng, game.state, player.id, orders, player.dep)
            game.deposit(player.id, orders)
        error, played = game.advance(seed * 100 + step)
        if error:
            raise AssertionError(f"tour {step + 1} non résolu : {error}")
        found.append(empreinte(played[1]))
    return found


def nom(partie) -> str:
    seed, variante, tresors = partie
    return f"{variante} {seed}" + (f" trésors {tresors}" if tresors else "")


if __name__ == "__main__":
    sys.path[:0] = [str(ICI.parent / "src")]
    FICHIER.write_text(json.dumps({nom(p): jouer(*p) for p in PARTIES}, ensure_ascii=False, indent=1) + "\n",
                       encoding="utf-8")
