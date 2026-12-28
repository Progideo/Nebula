"""Charger et décharger des populations chez un autre joueur, avec son autorisation (NBL-D119 à NBL-D124).

R02 § V.3 pp. 23–24 (« Pour charger une cargaison, il faut être propriétaire du monde. Si le monde ne vous appartient
pas, il faut que le propriétaire du monde vous ait déclaré chargeur » ; pour décharger des populations, « être
propriétaire du monde, soit avoir été déclaré déchargeur de populations par le propriétaire du monde, soit être en
présence d'un monde n'ayant aucune population »), § VII.3.3 p. 42 (déclarations), § VIII.1 pp. 46–47 (déclarations «
immédiatement actives » au poids 1 ; déchargements au poids 5 « comptées comme des populations émigrées » ;
chargements au poids 13, puis « Résolution des conflits lors du chargement »). NBL-D119 à NBL-D124.
"""

from collections import Counter
from dataclasses import asdict, replace
from datetime import timedelta
import unittest

from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.partie.known_fleets import carried_population
from nebula.partie.turn_records import Mode, TurnFlowError
from nebula.partie.turns import GameTurns
from nebula.regles.errors import InvalidTurn
from nebula.regles.orders import COMPLETE_PROFILE, POPULATION_DECLARATIONS, Action, Order
from tests.aides.parties import resoudre
from tests.partie.test_turns import H, TICK
from tests.regles import test_cargaison_populations as cargaison_populations, test_robotron_combat as robotron_combat
from tests.regles.test_missionnaire_conversion import seeded_draws, war


PROFILE = COMPLETE_PROFILE
BASE = COMPLETE_PROFILE
LOAD, UNLOAD = Action.LOAD_POPULATION, Action.UNLOAD_POPULATION
CP, NCP = Action.GRANT_LOAD_POPULATION, Action.REVOKE_LOAD_POPULATION
DP, NDP = Action.GRANT_UNLOAD_POPULATION, Action.REVOKE_UNLOAD_POPULATION
# Carte de `test_robotron_bombe` (voir `test_cargaison_populations`) : E0 (Empereur E), J0 et K0 (Robotrons J et K)
# humains, 10 habitants, plafond 20 ; M0 (Robotron M) et P0 (Empereur P) robotisés ; N neutre (8 humains). CAR 1 pour
# tous.
STATE = replace(cargaison_populations.STATE, game="cargaison-declarations", profile=PROFILE, population_loading_grants=(),
                population_unloading_grants=())


def setup(*fleets, cargo=(), cp=(), dp=(), state=STATE, **worlds):
    state = cargaison_populations.setup(*fleets, cargo=cargo, state=state, **worlds)
    return replace(state, population_loading_grants=tuple(sorted(set(cp))),
                   population_unloading_grants=tuple(sorted(set(dp))))


def declare(ident, player, action, target):
    return Order(ident, player, action, player, target)


finish, refusal = cargaison_populations.finish, cargaison_populations.refusal
load, unload, cargo, population, kinds, reason = cargaison_populations.load, cargaison_populations.unload, cargaison_populations.cargo, cargaison_populations.population, cargaison_populations.kinds, cargaison_populations.reason


def met(state, ident):
    """Rencontres publiées : propriétaires des flottes étrangères sur les orbites de ses flottes (constat mutuel)."""
    orbits = {f.world for f in state.fleets if f.owner == ident and f.vc + f.vt}
    return tuple(sorted({f.owner for f in state.fleets
                         if f.owner not in (None, ident) and f.world in orbits and f.vc + f.vt}))


def report(ident, state):
    published = robotron_combat.view(ident, state)
    return replace(published, knowledge=replace(published.knowledge, encounters=met(state, ident)))


def open_game(state, clock=None):
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players},
                    tuple(report(p.id, state) for p in state.players),
                    clock=clock or (lambda: H - TICK), mode=Mode.AUTOMATED)
    app.open(state, H)
    return app


def submitted(state, player, *orders):
    return open_game(state).submit("compte-" + player.lower(), state.turn, orders).review


def deposit(state, player, *orders):
    return {d.code for d in submitted(state, player, *orders).diagnostics if d.severity == "erreur"}


def conditions(state, player, *orders):
    return {d.code for d in submitted(state, player, *orders).diagnostics if d.severity == "condition"}


def following(state, result):
    return robotron_combat.following(state, result, f"v{state.turn + 1}")


# --- Profil et instantané ----------------------------------------------------------------------------------


# --- Déclarations (poids 1) --------------------------------------------------------------------------------


class DeclarationTests(unittest.TestCase):
    def test_declarations_persist_until_revoked(self):
        # § VII.3.3 p. 42 : « CP : j », « DP : j », annulées par « NCP : j », « NDP : j ».
        state = setup(war("FE", "E", "E0", 3, 2, True))
        result = finish(declare("a", "E", CP, "J"), declare("b", "E", DP, "K"), declare("c", "J", DP, "E"),
                        state=state)
        self.assertEqual(result.population_loading_grants, (("E", "J"),))
        self.assertEqual(result.population_unloading_grants, (("E", "K"), ("J", "E")))
        # Persistance : le tour suivant sans ordre garde les droits.
        state = following(state, result)
        result = finish(state=state)
        self.assertEqual((result.population_loading_grants, result.population_unloading_grants),
                         ((("E", "J"),), (("E", "K"), ("J", "E"))))
        # Retirer la charge ne retire pas la décharge ; un retrait sans droit ne change rien.
        state = following(state, result)
        result = finish(declare("a", "E", NCP, "J"), declare("b", "J", NCP, "K"), state=state)
        self.assertEqual((result.population_loading_grants, result.population_unloading_grants),
                         ((), (("E", "K"), ("J", "E"))))
        self.assertEqual(kinds(result, "retirer_chargeur_population"), [("J", "E", None, None)])

    def test_targets_and_contradictions(self):
        state = setup(war("FE", "E", "E0", 3, 2, True))
        result = finish(declare("a", "E", CP, "E"), declare("b", "E", CP, "X"), state=state)
        self.assertEqual((reason(result, "a"), reason(result, "b")),
                         ("destinataire_non_autorise", "destinataire_non_autorise"))
        self.assertEqual(result.population_loading_grants, ())
        with self.assertRaisesRegex(InvalidTurn, "declarations_contradictoires"):
            finish(declare("a", "E", CP, "J"), declare("b", "E", NCP, "J"), state=state)
        # « CP : J » et « NDP : J » portent sur deux droits distincts.
        self.assertIsNone(refusal(state, declare("a", "E", CP, "J"), declare("b", "E", NDP, "J")))


# --- Monde d'autrui ----------------------------------------------------------------------------------------


class ForeignWorldTests(unittest.TestCase):
    def test_declared_loader_loads_on_the_world_of_another(self):
        # FJ (J, 4 VC) sur E0 (E, 10 habitants).
        fj = war("FJ", "J", "E0", 4)
        result = finish(load("c", "J", "FJ"), state=setup(fj))
        self.assertEqual((cargo(result), reason(result, "c")), ({}, "autorisation_chargement_populations_requise"))
        result = finish(load("c", "J", "FJ"), state=setup(fj, cp=(("E", "J"),)))
        self.assertEqual((cargo(result), population(result, "13", "E0")), ({"FJ": 4}, 6))
        self.assertEqual(kinds(result, "chargement_populations"), [("FJ", "J", "E0", 4)])
        # Le droit de décharger ne donne pas celui de charger ; un droit de K ne vaut pas chez E.
        for grants in ({"dp": (("E", "J"),)}, {"cp": (("K", "J"),)}, {"cp": (("J", "E"),)}):
            self.assertEqual(reason(finish(load("c", "J", "FJ"), state=setup(fj, **grants)), "c"),
                             "autorisation_chargement_populations_requise")
        # Déclarations « immédiatement actives » (§ VIII.1 p. 46) : le droit vaut dès le tour de la déclaration,
        # et le retrait aussi.
        result = finish(declare("g", "E", CP, "J"), load("c", "J", "FJ"), state=setup(fj))
        self.assertEqual(cargo(result), {"FJ": 4})
        result = finish(declare("g", "E", NCP, "J"), load("c", "J", "FJ"), state=setup(fj, cp=(("E", "J"),)))
        self.assertEqual(cargo(result), {})
        # Un monde neutre ne donne aucun droit.
        result = finish(load("c", "J", "FN"), state=setup(war("FN", "J", "N", 4), cp=(("E", "J"),)))
        self.assertEqual(reason(result, "c"), "possession_au_poids_13_requise")


# --- Chargements concurrents (poids 13) --------------------------------------------------------------------


class ContentionTests(unittest.TestCase):


    def test_mp_first_then_shared_populations(self):
        # § VIII.1 p. 47 : MP puis populations. FJ (J, 5 VC) charge 3 MP (droit de MP absent : refus motivé)
        # puis des populations dans la place restante.
        state = setup(war("FE", "E", "E0", 3, 2, True), war("FJ", "J", "E0", 5), cp=(("E", "J"),), E0={"mp": 20})
        result = finish(Order("m", "E", Action.LOAD_MP, "FE", None, 3), load("c", "E", "FE"),
                        load("d", "J", "FJ"), state=state)
        # Place après les MP : FE 2, FJ 5 ; 7 demandés pour 9 chargeables.
        self.assertEqual(cargo(result), {"FE": 2, "FJ": 5})


# --- Visibilité, reprise, rejeu ----------------------------------------------------------------------------


class FlowTests(unittest.TestCase):
    def test_registers_are_private_and_checkpointed(self):
        state = setup(war("FE", "E", "E0", 3, 2, True), war("FJ", "J", "E0", 4))
        now = [H - TICK]
        app = open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-e", 4, (declare("g", "E", CP, "J"),)).receipt)
        self.assertIsNotNone(app.submit("compte-j", 4, (load("c", "J", "FJ"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual((result.population_loading_grants, cargo(result)), ((("E", "J"),), {"FJ": 4}))
        plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
            PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        # Ni le registre ni la déclaration n'apparaissent dans un rapport ; J ne voit que sa cargaison (NBL-D123).
        for account in ("compte-e", "compte-j", "compte-k"):
            published = repr(asdict(app.report(account)))
            self.assertNotIn("chargeur_population", published)
            self.assertNotIn("population_loading_grants", published)
        own = {f.id: f for f in app.report("compte-j").knowledge.own_fleets}
        self.assertEqual(carried_population(own["FJ"]), 4)
        self.assertNotIn("'FJ', 4", repr(asdict(app.report("compte-e"))))
        payload = capture(app, {4: plan})
        restored, plans = restore(payload, lambda: H)
        self.assertEqual(capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(resoudre(state, batch.engine_batch, seeded_draws(4)), result)
        text = payload if isinstance(payload, str) else payload.decode()
        original = '"population_loading_grants":[["E","J"]]'
        self.assertEqual(text.count(original), 1)
        nxt = following(state, result)
        with self.assertRaisesRegex(TurnFlowError, "declarations_chargeurs_populations_differentes_du_resultat"):
            restored.open(replace(nxt, population_loading_grants=()), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))


# --- Tirage : générateurs `test_cargaison_populations` étendus aux droits et au monde d'autrui


def rights_state(rng, seed):
    """Départ de `cargo_state` (`test_cargaison_populations`) dans `cargaison-populations/2`, avec des droits tirés
    (un sens sur quatre)."""
    state = cargaison_populations.cargo_state(rng, seed)
    ids = sorted(p.id for p in state.players)
    pairs = [(a, b) for a in ids for b in ids if a != b]
    return replace(state, game=f"c3-{seed}", profile=PROFILE,
                   population_loading_grants=tuple(p for p in pairs if rng.random() < 0.25),
                   population_unloading_grants=tuple(p for p in pairs if rng.random() < 0.25))


def rights_orders(rng, state, ident):
    """Lot de `combat_orders` (`test_cargaison_populations`), plus des chargements et déchargements de ses flottes sur
    les mondes d'autrui (souvent avec droit), plusieurs flottes sur un même monde, et des déclarations « CP », « NCP
    », « DP », « NDP » vers d'autres joueurs, rencontrés ou non, parfois contradictoires (refus attendus au dépôt)."""
    orders = list(cargaison_populations.combat_orders(rng, state, ident))
    busy = {(o.action, o.subject) for o in orders}
    owners = {w.id: w.owner for w in state.worlds}
    carried = {e.fleet: e.count for e in state.population_cargo or ()}
    out = []
    for f in state.fleets:
        if f.owner != ident or owners.get(f.world) in (None, ident):
            continue
        if (LOAD, f.id) not in busy and rng.random() < 0.5:
            out.append(load(f"{ident.lower()}-e{len(out)}", ident, f.id,
                            None if rng.random() < 0.5 else rng.randint(1, 12)))
        if (UNLOAD, f.id) not in busy and carried.get(f.id) and rng.random() < 0.5:
            out.append(unload(f"{ident.lower()}-e{len(out)}", ident, f.id,
                              None if rng.random() < 0.6 else rng.randint(1, carried[f.id])))
    others = sorted(p.id for p in state.players if p.id != ident)
    for _ in range(rng.choice((0, 0, 1, 2, 3))):
        action = rng.choice((CP, CP, DP, DP, NCP, NDP))
        out.append(declare(f"{ident.lower()}-d{len(out)}", ident, action, rng.choice(others)))
    orders += out
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def check_turn(stats, state, result, app):
    """Contrôles de `test_cargaison_populations` (`test_cargaison_populations.check_turn`), puis ceux de
    `test_cargaison_declarations`.

    Chaque chargement (poids 13) et déchargement (poids 5) se fait sur un monde de l'auteur ou d'un joueur qui l'a
    déclaré ; registres = ouverture + déclarations du lot gelé ; partage : chaque flotte reçoit sa demande
    (min(x, place après les MP)) sauf si la population chargeable est épuisée (un habitant reste) ; aucun registre
    ni déclaration dans un rapport (NBL-D123).
    """
    cargaison_populations.check_turn(stats, state, result, app)
    resolved = app._publication._resolved[result.turn]
    orders = resolved.batch.orders
    frame13 = result.phase("13")
    worlds13 = {w.id: w for w in frame13.worlds}
    fleets13 = {f.id: f for f in frame13.fleets}
    cars = {p.id: p.car for p in result.players}
    events = {e.subject: e for e in result.events if e.kind == "chargement_populations"}
    unloads = Counter()
    for e in result.events:
        if e.kind == "dechargement_populations":
            unloads[e.subject] += e.amount
    opening = {e.fleet: e.count for e in state.population_cargo or ()}
    per_world = Counter()
    for o in orders:
        if o.action is not LOAD or o.subject not in events:
            continue
        e = events[o.subject]
        f = fleets13[o.subject]
        per_world[e.target] += 1
        before = opening.get(f.id, 0) - unloads[f.id]
        room = f.vc + f.vt * cars[f.owner] - f.cargo_mp - before
        request = min(room, o.amount if o.amount is not None else room)
        stats["partage_incoherent_c3"] += e.amount > request or (
            e.amount < request and worlds13[e.target].population != 1)
        if worlds13[e.target].owner != o.player:
            stats["chargements_chez_autrui"] += 1
    stats["mondes_charges_par_plusieurs_flottes"] += sum(n > 1 for n in per_world.values())
    stats["mondes_charges_par_plusieurs_joueurs"] += sum(
        len({e.player for e in events.values() if e.target == w}) > 1 for w in per_world)
    frame5 = {w.id: w.owner for w in result.phase("5").worlds}
    stats["dechargements_chez_autrui"] += sum(
        e.kind == "dechargement_populations" and frame5.get(e.target) != e.player for e in result.events)
    stats["declarations_appliquees"] += sum(e.kind in {a.value for a in POPULATION_DECLARATIONS}
                                            for e in result.events)
    for p in state.players:
        published = repr(asdict(app.report("c-" + p.id)))
        stats["fuite_declarations"] += any(word in published for word in (
            "chargeur_population", "dechargeur_population", "population_loading_grants",
            "population_unloading_grants"))


if __name__ == "__main__":
    unittest.main()
