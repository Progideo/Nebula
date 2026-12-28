"""Petites parties d'essai : l'essai donne ce qui compte pour lui, le reste de l'état est complété."""

from dataclasses import fields, replace
from hashlib import sha256

from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet, OwnPosturedFleet
from nebula.partie.known_worlds import (
    ActiveIndustryMineDetails, IndustryWorldDetails, MiningWorldDetails, WorldDetails, WorldIntel,
)
from nebula.partie.publication import PublishedTreasureReport, seed_treasure_reports
from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.exploration import ExplorerLedgerEntry, MevaMinesLedger, StartPotential
from nebula.regles.jihad_turn import seed_jihad_ledger
from nebula.regles.published_names import NamesFreeze, PublishedNames
from nebula.regles.resolution import resolve_turn
from nebula.regles.state import FrozenOrders, FrozenOrdersWithNames, MiningWorld, ObservationResearchPlayer, Snapshot


def etat(*args, **kwargs) -> Snapshot:
    """Comme `Snapshot(...)`, avec des fiches complètes et les registres d'un début de partie."""
    return complete(Snapshot(*args, **kwargs))


def complete(state: Snapshot) -> Snapshot:
    """Ajoute les fiches, l'exploration et le Jihad que l'état ne donne pas."""
    players = tuple(p if type(p) is ObservationResearchPlayer else
                    ObservationResearchPlayer(**{f.name: getattr(p, f.name) for f in fields(p)}) for p in state.players)
    return replace(state, players=players,
                   exploration=state.exploration if state.exploration is not None else exploration(state),
                   jihad=state.jihad if state.jihad is not None else seed_jihad_ledger(state.worlds))


def exploration(state: Snapshot) -> MevaMinesLedger:
    """Au départ, un Explorateur connaît les mondes qu'il possède et ceux où il a une flotte."""
    ordinary = [w for w in state.worlds if w.kind == "ordinaire"]
    entries = []
    for player in sorted(p.id for p in state.players if p.role == "explorateur"):
        known = tuple(sorted({w.id for w in ordinary if w.owner == player} | {f.world for f in state.fleets if f.owner == player}))
        entries.append(ExplorerLedgerEntry(player, known, known))
    return MevaMinesLedger(tuple(entries), tuple(sorted((w.id, 0) for w in ordinary)),
                           tuple(StartPotential(w.id, w.owner, 0) for w in sorted(ordinary, key=lambda w: w.id)
                                 if w.owner is not None))


def avec(value, **changes):
    """Comme `dataclasses.replace` ; un registre laissé à son début de partie suit les nouveaux mondes et joueurs."""
    changed = replace(value, **changes)
    if type(value) is not Snapshot or not {"worlds", "players", "fleets"} & changes.keys():
        return changed
    if "exploration" not in changes and value.exploration == exploration(value):
        changed = replace(changed, exploration=None)
    if "jihad" not in changes and value.jihad == seed_jihad_ledger(value.worlds):
        changed = replace(changed, jihad=None)
    return complete(changed)


def noms_connus(state: Snapshot) -> NamesFreeze:
    """Les noms publiés au tour précédent, quand chaque joueur connaît tous les autres."""
    names = [p.id for p in state.players]
    return NamesFreeze.bind("0" * 64, tuple(PublishedNames(state.game, state.turn - 1, name, tuple(n for n in names if n != name))
                                            for name in names), names, game=state.game, turn=state.turn)


def resoudre(state, batch, draws):
    """`resolve_turn` d'un lot qui n'a pas besoin de dire quels noms étaient publiés."""
    if type(batch) is FrozenOrders:
        batch = FrozenOrdersWithNames(batch.game, batch.turn, batch.revision, batch.orders, noms_connus(state))
    return resolve_turn(state, batch, draws)


def rapport(knowledge, *args, **kwargs) -> PublishedTreasureReport:
    """Rapport publié d'une partie sans trésor ; par défaut, le joueur connaît le nom de ceux qu'il a rencontrés."""
    kwargs.setdefault("known_names", PublishedNames(knowledge.game, knowledge.turn, knowledge.player, knowledge.encounters))
    return PublishedTreasureReport(knowledge, *args, **kwargs)


def joueur(ident, role="empereur") -> ObservationResearchPlayer:
    return ObservationResearchPlayer(ident, role, 1, 1, 3, 1, 0)


def tirages(seed):
    """Source de tirages qui dépend seulement de la graine et de la clé demandée."""
    def source(key, bound):
        digest = sha256(repr((seed, key)).encode()).digest()
        return int.from_bytes(digest[:8], "big") % bound
    return source


def issue(state, orders, seed):
    """`(résultat, None)`, ou `(None, motif)` si le tour ne se résout pas."""
    try:
        return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, tuple(orders)), tirages(seed)), None
    except (UnsupportedScenario, InvalidTurn) as error:
        return None, str(error).split(":", 1)[0]


def _details(world, viewer, role="empereur"):
    base = (world.owner, world.population, world.cap, world.industries, world.mp, world.mining_capacity,
            world.vp, world.vi)
    industrial = world.owner == viewer
    if isinstance(world, MiningWorld):
        if industrial:
            active = world.active if world.active is not None else min(world.industries, world.population, world.mp)
            return ActiveIndustryMineDetails(*base, world.possession_turns, role, active)
        return MiningWorldDetails(*base, world.possession_turns)
    return IndustryWorldDetails(*base, role) if industrial else WorldDetails(*base)


def vue(state, ident):
    """Rapport publié du tour précédent, cohérent avec l'instantané (comme `project_report`)."""
    role = next(p.role for p in state.players if p.id == ident)
    seen = {w.id for w in state.worlds if w.owner == ident} | {f.world for f in state.fleets if f.owner == ident}
    intel = {}
    for w in state.worlds:
        if w.id in seen:
            intel[w.id] = WorldIntel(w.id, state.turn - 1, w.links, (1, 2), _details(w, ident, role))
    for w in state.worlds:
        if w.id in seen:
            for link in w.links:
                intel.setdefault(link, WorldIntel(link))
    own = tuple(OwnPosturedFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp, f.peaceful)
                for f in state.fleets if f.owner == ident)
    view = Knowledge(state.game, ident, state.turn - 1, 3, tuple(intel[k] for k in sorted(intel)), own)
    foreign = tuple(DetailedFleet(f.id, f.owner, f.world, f.vc, f.vt)
                    for f in state.fleets if f.owner != ident and f.world in seen)
    return view, foreign


def reprise_differe(state, lots, seed, open_game=None):
    """Cycle réel à plusieurs joueurs (dépôts, clôture, résolution, publication), puis point de reprise : rend None
    si la reprise redonne le même instantané, sinon le motif."""
    from tests.regles.test_cargaison_declarations import open_game as default_game
    from tests.partie.test_turns import H, TICK
    now = [H - TICK]
    app = (open_game or default_game)(state, clock=lambda: now[0])
    for pid, orders in lots:
        if app.submit("compte-" + pid.lower(), state.turn, orders).receipt is None:
            return "depot_refuse_au_cycle"
    now[0] = H
    batch = app.close(state.turn)
    app.resolve(state.turn, tirages(seed))
    result = app._publication._resolved[state.turn].result
    plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
        PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
    app.publish(state.turn)
    payload = capture(app, {state.turn: plan})
    try:
        app2, plans2 = restore(payload, lambda: H)
    except ValueError as error:
        return str(error)[:40]
    if capture(app2, plans2) != payload:
        return "reprise_differente"
    return None


def partie(state, clock, reports=None):
    """Partie ouverte sur cet état, prête à recevoir les ordres des comptes `compte-<joueur>`."""
    from nebula.partie.turn_records import Mode
    from nebula.partie.turns import GameTurns
    from tests.regles.test_cargaison_declarations import report
    from tests.partie.test_turns import H
    reports = tuple(report(p.id, state) for p in state.players) if reports is None else reports
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players}, seed_treasure_reports(state, reports),
                    clock=clock, mode=Mode.AUTOMATED)
    app.open(state, H)
    return app
