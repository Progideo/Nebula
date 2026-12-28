"""Le Missionnaire transporte ses convertis (NBL-D130 à NBL-D135).

R02 § V.3 pp. 23–24 (cargaison mixte `[2,7N,3C,2R]` ; « Un missionnaire est le seul à pouvoir charger ses convertis »
; propriétaire du monde ; « C x P » et « D x P » « en conservant le rapport avec lequel ils sont présents »), § VI.4
p. 29 (« 2 points par martyr », « Un martyr est une population convertie tuée par un autre joueur », « Sauf si la
personne tuant le converti est celle à qui le missionnaire a déclaré le Jihad » ; −1 par population détruite, +2 en
Jihad), § VI.4.2 p. 30 (« ce qu'une flotte ne peut pas faire » : tirer sélectivement), § VII.1.2 pp. 36–38 (cargaison
de la défense), § VIII.1 pp. 46–47 (poids 5 et 13). NBL-D130 à NBL-D135.
"""

from collections import Counter
from dataclasses import asdict, fields, replace
import unittest

from nebula.partie.known_fleets import (
    OwnConvertFleet, OwnPopulationFleet, TotalFleet, carried_converts, carried_population,
)
from nebula.partie.known_worlds import WorldIntel
from nebula.partie.projection import project_report
from nebula.partie.report_matches import convert_cargo_report_matches, population_cargo_report_matches
from nebula.partie.turn_records import Mode
from nebula.partie.turns import GameTurns
from nebula.regles.combat_turn import split_cargo_loss
from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.jihad_turn import Jihad
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from nebula.regles.result import following_snapshot
from nebula.regles.state import ConvertCargo, Converts, FrozenOrders, MiningWorld, PopulationCargo, World
from tests.aides.parties import avec, rapport, resoudre
from tests.partie.test_turns import H, TICK
from tests.regles import test_missionnaire_jihad as jihad_essais
from tests.regles.test_missionnaire_conversion import Draws, seeded_draws, war
from tests.regles.test_missionnaire_deconversion import deconversion_orders
from tests.regles.test_missionnaire_martyrs import fire_orders


PROFILE = COMPLETE_PROFILE
BASE = COMPLETE_PROFILE
LN, LC, LP = Action.LOAD_POPULATION, Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS
UN, UC, UP = Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS
FIRE, CFIRE = Action.FIRE, Action.CONDITIONAL_FIRE
# Carte de `test_missionnaire_conversion` avec les règles de `test_missionnaire_jihad` : E0 (E), J0 (J), K0 (K), M0 (M),
# P0 (P), 10 habitants, plafond 20 ; N neutre (8). M, J, K Missionnaires ; E, P Empereurs ; ATT, DEF et CAR 1. Liaisons
# : M0–E0, M0–J0, M0–N, E0–N, E0–P0, N–K0.
STATE = replace(jihad_essais.STATE, game="missionnaire-cargaison", profile=PROFILE, population_cargo=(), convert_cargo=())


def scene(*fleets, converts=(), n=(), c=(), jihads=(), state=STATE, players=None, **worlds):
    """Instantané de la carte de `test_missionnaire_jihad` sous `test_missionnaire_cargaison` ; `n` : (flotte,
    non-convertis) ; `c` : (flotte, convertis)."""
    base = jihad_essais.scene(*fleets, converts=converts, jihads=jihads, state=state, players=players, **worlds)
    owners = {f.id: f.owner for f in base.fleets}
    return replace(base, population_cargo=tuple(PopulationCargo(f, k) for f, k in sorted(n)),
                   convert_cargo=tuple(ConvertCargo(f, owners[f], k) for f, k in sorted(c)))


def finish(*orders, state=STATE, draws=None):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders),
                        draws if draws is not None else Draws(arrondi_conversion=3))


def refusal(state, *orders):
    try:
        finish(*orders, state=state)
    except (InvalidTurn, UnsupportedScenario) as error:
        return str(error)
    return None


def order(ident, player, action, fleet, amount=None):
    return Order(ident, player, action, fleet, None, amount)


def aboard(result):
    return ({e.fleet: e.count for e in result.population_cargo}, {e.fleet: e.count for e in result.convert_cargo})


def faiths(result):
    return {c.world: (c.faith, c.count) for c in result.converts}


def world(result, ident, phase=None):
    frame = result.final if phase is None else result.phase(phase)
    return next(w for w in frame.worlds if w.id == ident)


def reason(result, ident):
    return next(o.reason for o in result.outcomes if o.id == ident)


def kinds(result, kind):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == kind]


def motives(result, ident):
    return dict(result.score(ident).motives)


def following(state, result, revision):
    return following_snapshot(state, result, revision)


def own_fleets(knowledge, state, ident):
    """Flottes propres publiées comme `project_report` les publie (NBL-D112, NBL-D130)."""
    people = {e.fleet: e.count for e in state.population_cargo or ()}
    converted = {e.fleet: e.count for e in state.convert_cargo or ()}
    out = []
    for f in knowledge.own_fleets:
        base = tuple(getattr(f, n.name) for n in fields(f))
        if f.id in converted:
            out.append(OwnConvertFleet(*base, people.get(f.id, 0), converted[f.id]))
        elif f.id in people:
            out.append(OwnPopulationFleet(*base, people[f.id]))
        else:
            out.append(f)
    return tuple(out)


def view(ident, state):
    """Rapport publié du tour précédent (rencontres : tous), cargaison propre comprise ; voisins signalés."""
    knowledge = jihad_essais.met_view(ident, state)
    seen = {w.id for w in knowledge.worlds}
    near = sorted({link for w in state.worlds if w.id in seen for link in w.links} - seen)
    knowledge = avec(knowledge, worlds=tuple(sorted(knowledge.worlds + tuple(WorldIntel(i) for i in near),
                                                       key=lambda w: w.id)),
                        own_fleets=own_fleets(knowledge, state, ident))
    return rapport(knowledge, tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt)
                                            for f in state.fleets if f.owner != ident and f.world in seen))


def open_game(state, clock=None):
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players},
                    tuple(view(p.id, state) for p in state.players),
                    clock=clock or (lambda: H - TICK), mode=Mode.AUTOMATED)
    app.open(state, H)
    return app


def deposit(state, player, *orders):
    review = open_game(state).submit("compte-" + player.lower(), state.turn, orders).review
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


# --- Profil et instantané -----------------------------------------------------------------------------------


# --- Chargement et déchargement -----------------------------------------------------------------------------


class LoadTests(unittest.TestCase):
    def test_load_converts_of_ones_faith(self):
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "M", 4),))
        result = finish(order("c", "M", LC, "FM", 3), state=state)
        self.assertEqual(aboard(result), ({}, {"FM": 3}))
        self.assertEqual(kinds(result, "chargement_convertis"), [("FM", "M", "M0", 3)])
        self.assertEqual(world(result, "M0", "13").population, 7)
        # Sans quantité : autant que la place, ici bornée par les convertis présents (NBL-D109).
        result = finish(order("c", "M", LC, "FM"), state=state)
        self.assertEqual(aboard(result)[1], {"FM": 4})
        self.assertNotIn("M0", faiths(result))

    def test_only_a_missionary_loads_converts(self):
        # « Un missionnaire est le seul à pouvoir charger ses convertis » (§ V.3 p. 24).
        state = scene(war("FE", "E", "E0", 3, 2, True), converts=(Converts("E0", "M", 4),))
        result = finish(order("c", "E", LC, "FE"), state=state)
        self.assertEqual(reason(result, "c"), "convertis_reserves_au_missionnaire")
        self.assertEqual(deposit(state, "E", order("c", "E", LC, "FE")), {"convertis_reserves_au_missionnaire"})
        # Une autre Foi : rien à charger, refus motivé (la conversion peut changer la Foi avant le tour).
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "J", 4),))
        result = finish(order("c", "M", LC, "FM"), state=state)
        self.assertEqual(reason(result, "c"), "aucun_converti_chargeable")
        self.assertEqual(faiths(result).get("M0", ("J", 0))[0], "J")

    def test_load_populations_never_takes_another_faith(self):
        # Un Empereur sur un monde de convertis de M : « C x P » n'emporte que des non-convertis.
        state = scene(war("FE", "E", "E0", 4, 0, True), converts=(Converts("E0", "M", 5),))
        result = finish(order("c", "E", LP, "FE"), state=state)
        self.assertEqual(aboard(result), ({"FE": 4}, {}))
        self.assertEqual(faiths(result)["E0"][0], "M")
        # Le monde ne garde que des convertis : il passe à leur Foi à l'étape de capture (NBL-D48), comme en M2.
        state = scene(war("FE", "E", "E0", 6, 0, True), converts=(Converts("E0", "M", 5),))
        result = finish(order("c", "E", LN, "FE"), state=state)
        self.assertEqual(aboard(result)[0], {"FE": 5})
        self.assertEqual(world(result, "E0").owner, "M")
        self.assertEqual(kinds(result, "capture_conversion"), [("E0", "M", "E", None)])

    def test_mp_first_and_shared_hold(self):
        # MP d'abord (§ VIII.1 p. 47), puis la place restante ; MP + N + C dans la place (§ IV.3.5).
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "M", 6),), n=(("FM", 1),))
        result = finish(Order("mp", "M", Action.LOAD_MP, "FM", None, 2), order("c", "M", LC, "FM"), state=state)
        self.assertEqual(aboard(result), ({"FM": 1}, {"FM": 2}))
        self.assertEqual(reason(finish(order("c", "M", LC, "FM"), state=scene(
            war("FM", "M", "M0", 2, 0, True), converts=(Converts("M0", "M", 6),), n=(("FM", 2),))), "c"),
            "aucun_converti_chargeable")


class UnloadTests(unittest.TestCase):
    def test_unload_converts_joins_the_faith(self):
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "M", 2),), c=(("FM", 3),))
        result = finish(order("d", "M", UC, "FM"), state=state, draws=Draws(arrondi_conversion=3))
        self.assertEqual(aboard(result), ({}, {}))
        self.assertEqual(kinds(result, "dechargement_convertis"), [("FM", "M", "M0", 3)])
        self.assertEqual(world(result, "M0", "5").population, 13)
        # Convertis du poids 5 : 2 + 3 ; la conversion ajoute ⌊5/4⌋ = 1 (arrondi tiré à 3 : sans le quart).
        self.assertEqual(faiths(result)["M0"], ("M", 6))

    def test_unload_on_a_world_of_another_faith_is_a_faith_conflict(self):
        # M a pris J0 sans en convertir toute la population ; des convertis de J y restent (NBL-D54).
        state = scene(war("FM", "M", "J0", 3, 2, True), converts=(Converts("J0", "J", 3),), c=(("FM", 4),),
                      J0={"owner": "M"})
        draws = Draws(arrondi_conversion=3, conflit_de_foi=0)
        result = finish(order("d", "M", UC, "FM"), state=state, draws=draws)
        self.assertEqual(kinds(result, "conflit_de_foi")[0][0], "J0")
        self.assertIn(faiths(result)["J0"][0], ("M", "J"))
        self.assertTrue(any(key[3] == "conflit_de_foi" for key, _ in draws.keys))

    def test_unload_populations_keeps_the_ratio(self):
        # 4 N et 3 C à bord ; « D 5 P » : 5 × 3 / 7 = 2,14 → 2 C, 3 N (NBL-D132).
        state = scene(war("FM", "M", "M0", 3, 4, True), n=(("FM", 4),), c=(("FM", 3),))
        result = finish(order("d", "M", UP, "FM", 5), state=state)
        self.assertEqual(aboard(result), ({"FM": 1}, {"FM": 1}))
        self.assertEqual(kinds(result, "dechargement_populations"), [("FM", "M", "M0", 3)])
        self.assertEqual(kinds(result, "dechargement_convertis"), [("FM", "M", "M0", 2)])
        # Sans quantité : tout.
        self.assertEqual(aboard(finish(order("d", "M", UP, "FM"), state=state)), ({}, {}))


class AboardTests(unittest.TestCase):
    """Les convertis à bord ne convertissent pas, ne comptent pas et ne sont pas déconvertis (NBL-D133)."""

    def test_pc_do_not_deconvert_the_cargo(self):
        fleet = replace(war("FM", "M", "E0", 4, 6), cargo_mp=4)
        state = scene(fleet, war("FE", "E", "E0", 2, 0, True), converts=(Converts("E0", "M", 2),), c=(("FM", 4),))
        result = finish(Order("pc", "M", Action.UNLOAD_PC, "FM", None, 4), state=state, draws=Draws(0))
        self.assertEqual(aboard(result)[1], {"FM": 4})


# --- Combat ------------------------------------------------------------------------------------------------


def target_fleet():
    # 2 VC et 6 VT à CAR 1, 4 N et 2 C : touché par 5 VC, il garde 3 vaisseaux.
    return war("FM", "M", "E0", 2, 6)


class CombatTests(unittest.TestCase):

    def test_no_martyr_when_killed_by_the_target_of_the_jihad(self):
        state = scene(target_fleet(), war("FS", "E", "E0", 5), n=(("FM", 4),), c=(("FM", 2),), E0={"vp": 1},
                      jihads=(Jihad("M", "E", 1),))
        result = finish(Order("t", "E", FIRE, "FS", "FM"), state=state)
        self.assertEqual(kinds(result, "perte_c_combat"), [("FM", "M", "FS", 1)])
        self.assertNotIn("martyrs", motives(result, "M"))

    def test_any_shot_that_may_empty_a_fleet_is_accepted_since_lot_g(self):
        # Un Empereur (1 VC) tire sur 2 VT de M : vide sans cargaison, la flotte survit ; chargée de 2
        # non-convertis, sa défense est doublée au plus et la base refuse la flotte vidée. La cargaison
        # d'autrui n'est pas publiée : le dépôt la prend pleine (NBL-D134), DEF publié sinon 1.
        shot = Order("t", "E", FIRE, "FS", "FM")
        loaded = scene(war("FM", "M", "E0", 0, 2), war("FS", "E", "E0", 1), n=(("FM", 2),), E0={"vp": 1})
        empty = scene(war("FM", "M", "E0", 0, 2), war("FS", "E", "E0", 1), E0={"vp": 1})
        self.assertIsNone(refusal(loaded, shot))  # La base vide la flotte chargée (NBL-D163).
        self.assertIsNone(refusal(empty, shot))
        # La garde de `test_missionnaire_cargaison` (NBL-D134) ne refuse plus ces tirs, que la base résout (NBL-D191).
        for state in (loaded, empty):
            self.assertEqual(deposit(state, "E", shot), set())
            self.assertEqual(deposit(state, "E", replace(shot, action=CFIRE)), set())
        # M7 ne change pas : le même tir d'un Empereur y reste admis au dépôt.
        self.assertEqual(deposit(replace(empty, profile=BASE, population_cargo=(), convert_cargo=()), "E", shot),
                         set())
        # Une flotte assez grosse : le tir reste admis.
        big = scene(war("FM", "M", "E0", 0, 8), war("FS", "E", "E0", 1), n=(("FM", 8),), E0={"vp": 1})
        self.assertEqual(deposit(big, "E", shot), set())

    def test_loss_split_primitive(self):
        self.assertEqual(split_cargo_loss(3, 4, 2), (2, 1))
        self.assertEqual(split_cargo_loss(1, 1, 1), (1, 0))  # Demi-unité aux non-convertis.
        self.assertEqual(split_cargo_loss(4, 1, 3), (1, 3))
        self.assertEqual(split_cargo_loss(0, 4, 2), (0, 0))
        for lost in range(0, 8):
            for n in range(0, 5):
                for c in range(0, 5):
                    if lost <= n + c:
                        ln, lc = split_cargo_loss(lost, n, c)
                        self.assertTrue(0 <= ln <= n and 0 <= lc <= c and ln + lc == lost, (lost, n, c))


# --- Publication, reprise et rejeu -------------------------------------------------------------------------


class VisibilityTests(unittest.TestCase):
    def test_only_the_owner_sees_the_converts_aboard(self):
        state = scene(war("FM", "M", "M0", 3, 2, True), war("FE", "E", "M0", 1, 0, True),
                      converts=(Converts("M0", "M", 4),))
        result = finish(order("c", "M", LP, "FM"), state=state)
        own = project_report(result, jihad_essais.met_view("M", state))
        fm = next(f for f in own.knowledge.own_fleets if f.id == "FM")
        self.assertIsInstance(fm, OwnConvertFleet)
        self.assertEqual((carried_population(fm), carried_converts(fm)), (3, 2))
        self.assertTrue(convert_cargo_report_matches(own.knowledge, result.convert_cargo))
        self.assertTrue(population_cargo_report_matches(own.knowledge, result.population_cargo))
        foreign = project_report(result, jihad_essais.met_view("E", state))
        published = repr(asdict(foreign))
        for word in ("converts=2", "chargement_convertis", "OwnConvertFleet", "martyrs"):
            self.assertNotIn(word, published)
        with self.assertRaisesRegex(ValueError, "cargaison_convertis_publiee_invalide"):
            OwnConvertFleet("FM", "M0", 3, 2, 0, True, 3, 0)


class FlowTests(unittest.TestCase):

    def test_replay_and_input_order(self):
        state = scene(war("FM", "M", "E0", 2, 6), war("FS", "E", "E0", 5), war("GM", "M", "M0", 3, 2, True),
                      n=(("FM", 4),), c=(("FM", 2),), converts=(Converts("M0", "M", 4),), E0={"vp": 1})
        orders = (Order("t", "E", FIRE, "FS", "FM"), order("c", "M", LP, "GM"))
        a = finish(*orders, state=state, draws=seeded_draws(3))
        b = finish(*reversed(orders), state=state, draws=seeded_draws(3))
        self.assertEqual(a, b)

    def test_pilot_provision_and_next_snapshot(self):
        """Pilote durable : amorce vide, « C 2 P » au monde de départ, puis copie vers le tour suivant."""
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from tests.aides.galaxie_simple import generate_galaxy
        from nebula.creation.galaxy import GalaxySpec
        from nebula.creation.first_turn import provision_pilot
        from nebula.partie.next_turn import next_snapshot
        from nebula.creation.start_setup import ChosenEntry, EntryChoice, freeze_start, Resources, StartSettings
        from tests.partie.test_turns import REFEREE
        draft = generate_galaxy(GalaxySpec(6, 6, 12, 2), 0)
        roles = {"A": "missionnaire", "B": "empereur"}
        entries = tuple(ChosenEntry("compte-" + n.lower(), (EntryChoice(roles[n], n, v),), 0)
                        for n, v in zip(roles, (11, 12)))
        settings = StartSettings("convertis", Resources(20, 20, 3, 9, 0), Resources(0, 0, 0, 0, 0),
                                 initial_rad=1, fleet_vc=2)
        start = freeze_start(draft, settings, entries, (("A", "3"), ("B", "9")))
        now = [H - TICK]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "convertis.sqlite3"
            with provision_pilot(path, start, PROFILE, H, "p1", clock=lambda: now[0], referee=REFEREE) as game:
                first = game._read()[0]._turn(1).initial
                self.assertEqual((first.population_cargo, first.convert_cargo), ((), ()))
                receipt = game.submit("compte-a", 1, (order("c", "A", LP, "3-1", 2),))
                self.assertIsNotNone(receipt.receipt, receipt.review)
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "41" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
                game.publish(1)
                nxt = next_snapshot(game, 1, "p2")
        # Aucun converti au départ : « C x P » ne prend que des non-convertis (NBL-D132).
        self.assertEqual((nxt.population_cargo, nxt.convert_cargo), ((PopulationCargo("3-1", 2),), ()))


# --- Tirage : NBL-D70 sur de vrais rapports publiés ---------------------------------------------------------


def cargo_state(rng, seed):
    """`jihad_state` de `test_missionnaire_jihad` sous `test_missionnaire_cargaison` : non-convertis à bord d'une
    flotte possédée sur trois, convertis de sa Foi à bord d'une flotte de Missionnaire sur trois, dans la place
    restante après les MP (CAR 1)."""
    state = jihad_essais.jihad_state(rng, seed, profile=PROFILE)
    roles = {p.id: p.role for p in state.players}
    people, converted = [], []
    for f in state.fleets:
        room = f.vc + f.vt - f.cargo_mp
        if f.owner in roles and room > 0 and rng.random() < 0.35:
            n = rng.randint(1, room)
            people.append(PopulationCargo(f.id, n))
            room -= n
        if f.owner in roles and roles[f.owner] == "missionnaire" and room > 0 and rng.random() < 0.4:
            converted.append(ConvertCargo(f.id, f.owner, rng.randint(1, room)))
    # Les mines restent hors tranche (NBL-D127) : la plupart des mondes possédés n'en ont pas ici.
    worlds = tuple(World(*(getattr(w, f.name) for f in fields(World)))
                   if type(w) is MiningWorld and rng.random() < 0.75 else w for w in state.worlds)
    worlds = tuple(replace(w, mining_capacity=0) if type(w) is World else w for w in worlds)
    return avec(state, game=f"c5-{seed}", worlds=worlds, population_cargo=tuple(people),
                   convert_cargo=tuple(converted))


def cargo_orders(rng, state, ident):
    """Lot de `test_missionnaire_jihad` (postures, sondages, PC, tirs, « J:j ») puis ordres de populations tirés de
    l'instantané, sans filtre de tranche : chargements N, C, P surtout chez soi mais aussi ailleurs, déchargements des
    flottes chargées, quantités parfois au-delà ; tirs sur les flottes chargées d'autrui ; sondages et cessions de ses
    flottes chargées."""
    roles = {p.id: p.role for p in state.players}
    orders = tuple(o for o in deconversion_orders(rng, state, ident)
                   if o.action in (Action.SET_WAR, Action.SET_PEACE, Action.PROBE_VC, Action.UNLOAD_PC,
                                   Action.EMIGRATE, Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS))
    orders += jihad_essais.jihad_orders(rng, state, ident) + fire_orders(rng, state, ident, orders)
    orders = list(orders)
    people = {e.fleet: e.count for e in state.population_cargo}
    converted = {e.fleet: e.count for e in state.convert_cargo}
    busy = {o.subject for o in orders if CATALOGUE[o.action].exclusive}
    owners = {w.id: w.owner for w in state.worlds}

    def new(action, subject, target=None, amount=None):
        orders.append(Order(f"{ident.lower()}-c{len(orders)}", ident, action, subject, target, amount))

    for f in state.fleets:
        if f.owner != ident:
            continue
        carried = people.get(f.id, 0) + converted.get(f.id, 0)
        home = owners.get(f.world) == ident  # Surtout chez soi, parfois ailleurs (refus de NBL-D135).
        if rng.random() < (0.7 if home else 0.12):
            action = rng.choice((LN, LC, LP, LC, LP)) if roles[ident] == "missionnaire" else rng.choice((LN, LP, LC))
            new(action, f.id, amount=None if rng.random() < 0.5 else rng.randint(1, 8))
        if (carried or rng.random() < 0.05) and rng.random() < (0.7 if home else 0.12):
            action = rng.choice((UN, UC, UP))
            pool = {UN: people.get(f.id, 0), UC: converted.get(f.id, 0), UP: carried}[action]
            new(action, f.id, amount=None if rng.random() < 0.5 else rng.randint(1, pool + 2))
        if carried and f.id not in busy and rng.random() < 0.3:
            mates = [g for g in state.fleets if g.owner == ident and g.world == f.world and g.id != f.id]
            if mates and rng.random() < 0.5:
                ship = Action.TRANSFER_VC if f.vc and (not f.vt or rng.random() < 0.5) else Action.TRANSFER_VT
                most = f.vc if ship is Action.TRANSFER_VC else f.vt
                if most:
                    new(ship, f.id, rng.choice(mates).id, rng.randint(1, most))
        targets = [g for g in state.fleets if g.world == f.world and g.owner not in (None, ident)
                   and (people.get(g.id) or converted.get(g.id)) and g.vc + g.vt > 2]
        if targets and f.id not in busy and f.vc + f.vt and rng.random() < 0.25:
            if not any(o.subject == f.id and o.action in (FIRE, CFIRE, Action.FIRE_PROTECTIONS) for o in orders):
                new(FIRE if rng.random() < 0.7 else CFIRE, f.id, rng.choice(targets).id)
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def chain(state, orders, seed, idle):
    """Résout `orders` puis `idle` tours sans ordre ; rend (rang, code) au premier refus, sinon None."""
    for k in range(1 + idle):
        try:
            result = finish(*(orders if k == 0 else ()), state=state, draws=seeded_draws(seed + k))
        except (InvalidTurn, UnsupportedScenario) as error:
            return k, str(error)
        state = following(state, result, f"v{state.turn + 1}")
    return None


def check_turn(stats, state, result, app):
    """Contrôles de `test_missionnaire_cargaison` sur un tour publié : cargaison N et C cohérente et dans la place,
    Foi du propriétaire, partage des pertes au prorata (NBL-D134), martyrs et points, visibilité (NBL-D112, NBL-D130).
    """
    opening_n = Counter({e.fleet: e.count for e in state.population_cargo})
    opening_c = Counter({e.fleet: e.count for e in state.convert_cargo})
    n, c = Counter(opening_n), Counter(opening_c)
    at_14_n, at_14_c = Counter(opening_n), Counter(opening_c)
    lost_n, lost_c, killed, martyred = Counter(), Counter(), Counter(), Counter()
    for e in result.events:
        delta = {"dechargement_populations": (-1, 0), "chargement_populations": (1, 0),
                 "dechargement_convertis": (0, -1), "chargement_convertis": (0, 1)}.get(e.kind)
        if delta is not None:
            n[e.subject] += delta[0] * e.amount
            c[e.subject] += delta[1] * e.amount
            at_14_n[e.subject] += delta[0] * e.amount
            at_14_c[e.subject] += delta[1] * e.amount
            stats[e.kind] += 1
            if e.kind.startswith("chargement"):
                stats["monde_vide_par_chargement"] += world(result, e.target, "13").population < 1
        elif e.kind == "perte_n_combat":
            n[e.subject] -= e.amount
            lost_n[e.subject] += e.amount
        elif e.kind == "perte_c_combat":
            c[e.subject] -= e.amount
            lost_c[e.subject] += e.amount
        elif e.kind == "populations_detruites_en_cargaison":
            killed[e.player] += e.amount
        elif e.kind == "martyrs_en_cargaison":
            martyred[e.player] += e.amount
    final_n, final_c = aboard(result)
    stats["cargaison_incoherente"] += (final_n != {k: v for k, v in n.items() if v}
                                       or final_c != {k: v for k, v in c.items() if v})
    fleets = {f.id: f for f in result.final.fleets}
    for ident in set(final_n) | set(final_c):
        f = fleets.get(ident)
        stats["cargaison_au_dela_de_la_place"] += (
            f is None or f.cargo_mp + final_n.get(ident, 0) + final_c.get(ident, 0) > f.vc + f.vt)
    stats["foi_incoherente"] += any(e.faith != fleets[e.fleet].owner for e in result.convert_cargo)
    for ident in set(lost_n) | set(lost_c):
        expected = split_cargo_loss(lost_n[ident] + lost_c[ident], at_14_n[ident], at_14_c[ident])
        stats["partage_incoherent"] += expected != (lost_n[ident], lost_c[ident])
    stats["pertes_populations_incoherentes"] += sum(lost_n.values()) + sum(lost_c.values()) != sum(killed.values())
    stats["populations_perdues_en_combat"] += sum(lost_n.values()) + sum(lost_c.values())
    stats["convertis_perdus_en_combat"] += sum(lost_c.values())
    stats["martyrs"] += sum(martyred.values())
    roles = {p.id: p.role for p in state.players}
    for p in state.players:
        got = motives(result, p.id)
        stats["points_martyrs_incoherents"] += got.get("martyrs", 0) != 2 * martyred[p.id]
        if roles[p.id] != "missionnaire":
            stats["points_cargaison_incoherents"] += got.get("populations_detruites", 0) != -killed[p.id]
        report = app.report("compte-" + p.id.lower())
        mine = {f.id for f in result.final.fleets if f.owner == p.id}
        stats["cargaison_publiee_incoherente"] += not (
            convert_cargo_report_matches(report.knowledge, tuple(e for e in result.convert_cargo if e.fleet in mine))
            and population_cargo_report_matches(report.knowledge,
                                                tuple(e for e in result.population_cargo if e.fleet in mine)))
        published = repr(asdict(report))
        stats["fuite_cargaison"] += any(kind in published for kind in (
            "chargement_populations", "dechargement_populations", "chargement_convertis", "dechargement_convertis",
            "perte_n_combat", "perte_c_combat", "martyrs_en_cargaison", "populations_detruites_en_cargaison"))
        stats["fuite_cargaison"] += any(isinstance(f, (OwnPopulationFleet, OwnConvertFleet))
                                        for f in report.foreign_fleets)


if __name__ == "__main__":
    unittest.main()
