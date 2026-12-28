"""Le Missionnaire transporte ses convertis (NBL-D130 à NBL-D135).

R02 § V.3 pp. 23–24 (cargaison mixte `[2,7N,3C,2R]` ; « Un missionnaire est le seul à pouvoir charger ses convertis »
; propriétaire du monde ; « C x P » et « D x P » « en conservant le rapport avec lequel ils sont présents »), § VI.4
p. 29 (« 2 points par martyr », « Un martyr est une population convertie tuée par un autre joueur », « Sauf si la
personne tuant le converti est celle à qui le missionnaire a déclaré le Jihad » ; −1 par population détruite, +2 en
Jihad), § VI.4.2 p. 30 (« ce qu'une flotte ne peut pas faire » : tirer sélectivement), § VII.1.2 pp. 36–38 (cargaison
de la défense), § VIII.1 pp. 46–47 (poids 5 et 13). NBL-D130 à NBL-D135.
"""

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
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import ConvertCargo, Converts, FrozenOrders, PopulationCargo
from tests.aides.parties import avec, rapport, resoudre
from tests.partie.test_turns import H, TICK
from tests.regles import test_missionnaire_jihad as jihad_essais
from tests.regles.test_missionnaire_conversion import Draws, seeded_draws, war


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
    """Situation de départ : la carte de `test_missionnaire_jihad`, avec des populations à bord ; `n` : (flotte,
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
        # Le monde ne garde que des convertis : il passe à leur Foi à l'étape de capture (NBL-D48).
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
        # Le même tir d'un Empereur est admis au dépôt.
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


if __name__ == "__main__":
    unittest.main()
