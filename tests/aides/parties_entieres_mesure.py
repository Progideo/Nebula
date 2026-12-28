"""Des parties entières, avec ou sans trésors, doivent toutes atteindre leur dernier tour (NBL-D339).

Usage : PYTHONHASHSEED=0 PYTHONPATH=src python3 -m tests.aides.parties_entieres_mesure BASE PARTIES
        [--moyen] [--tresors=mondes|flottes] [--tours=20] [--reprise] [--cruel]

Chaque partie joue tous ses tours, dernier tour compris : quelques tours d'ordres de développement, puis des ordres tirés
au sort pour les sept classes, déposés sur le rapport publié de chaque joueur. Aucun lot n'est écarté : un cas non prévu
rend un ordre sans effet (`nebula.regles.fallback`). Compteurs : `parties`, `completes`, `arretees` (avec leur levée), tours où
un ordre est resté sans effet et leurs codes, rejeux identiques, écarts des oracles et, avec `--reprise`, reprises exactes
et verdicts de la vérification par rejeu. Une partie de 20 tours prend environ 5 secondes, le double avec `--reprise`.
"""
from collections import Counter
import random
import sys

from nebula.regles.fallback import unforeseen_code
from tests.aides import partie_complete_mesure as mesure, robotron_mi_partie as robots_mi_partie


def play(base, count, fmt="petit", treasures=False, turns=20, cruel=False):
    """Rend (compteurs, codes des cas non prévus, levées des parties arrêtées)."""
    stats, codes, stops = Counter(), Counter(), Counter()
    rng = random.Random(base)
    for number in range(count):
        warm, seed = rng.randint(5, 10), base * 10000 + number
        state, reports, bindings = (mesure.make_cruel_start(seed) if cruel else
                                    mesure.make_start(rng, seed, mesure.CLASSES, fmt, turns, treasures))
        roles = {p.id: p.role for p in state.players}
        game = mesure.Game(state, reports, bindings)
        stats["parties"] += 1
        for step in range(turns):
            mode = "bot" if step < warm else "fuzz"
            for p in game.state.players:
                orders = mesure.gen_orders(rng, game.report(p.id), p.id, roles[p.id], mode)
                if mode == "bot":
                    orders = robots_mi_partie.bot_raids(rng, game.state, p.id, orders, p.dep)
                stats["ordres"] += len(game.deposit(p.id, orders))
            stats["tours"] += 1
            error, info = game.advance(seed * 100 + step)
            if error:
                stats["arretees"] += 1
                stops[f"{seed}|{step}|{error}"] += 1
                break
            same, result = info[0], info[1]
            stats["rejeu_ok" if same else "REJEU_DIFFERENT"] += 1
            idle = [unforeseen_code(o) for o in result.outcomes if unforeseen_code(o)]
            stats["tours_avec_cas_non_prevu"] += bool(idle)
            codes.update(idle)
        else:
            stats["completes"] += 1
    return stats, codes, stops


def main(argv):
    flags = {a for a in argv if a.startswith("--")}
    base, count = (int(a) for a in argv if not a.startswith("--"))
    value = lambda name, default: next((f.split("=", 1)[1] for f in flags if f.startswith(name + "=")), default)
    if "--reprise" in flags:
        mesure.RESTORE = Counter()
    stats, codes, stops = play(base, count, "moyen" if "--moyen" in flags else "petit", value("--tresors", False),
                               int(value("--tours", 20)), "--cruel" in flags)
    print("STATS", dict(sorted(stats.items())))
    print("CAS_NON_PREVUS", dict(codes.most_common()))
    print("ARRETS", dict(stops))
    print("ORACLES_ECARTS", {k: v for k, v in mesure.ORACLE.items() if "ECART" in k})
    if mesure.RESTORE is not None:
        print("REPRISES", dict(mesure.RESTORE), "VERIFICATION", dict(mesure.VERIFY))


if __name__ == "__main__":
    main(sys.argv[1:])
