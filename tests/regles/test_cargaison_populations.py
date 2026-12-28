"""Charger, transporter et décharger des non-convertis, et le combat d'une flotte chargée (NBL-D108 à NBL-D118).

R02 § V.3 pp. 23–24 (cargaison mixte `[2,7N,3C,2R]`, ordres « F_f C (x) N » et « F_f D (x) N », propriétaire du
monde), § IV.3.5 p. 18 (place : 1 par VC, CAR par VT), § IV.6 p. 21 (au plus 10 au-delà de la limite), § VIII.1 pp.
46–47 (déchargement au poids 5 compté comme émigration ; chargement au poids 13, MP d'abord). NBL-D108 à NBL-D113. §
VII.1.2 pp. 36–38 (la cargaison, « nombre de MP et de pop transportes », entre dans la défense ; exemple de Miria et
GASKOR), § VI.1, § VI.3, § VI.5 (points des populations détruites), § VII.4 p. 44 (seules les flottes vides sont
capturées). NBL-D114 à NBL-D118.
"""

from dataclasses import asdict, replace
from datetime import timedelta
import unittest

from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.partie.known_fleets import OwnPopulationFleet, carried_population
from nebula.partie.report_matches import population_cargo_report_matches
from nebula.partie.turn_records import TurnFlowError
from nebula.regles.orders import COMBAT_ACTIONS, COMPLETE_PROFILE, Action, Order
from nebula.regles.state import BombLedger, Fleet, PopulationCargo
from tests.aides.parties import avec, resoudre
from tests.partie.test_turns import H, TICK
from tests.regles import test_robotron_bombe as robotron_bombe, test_robotron_combat as robotron_combat, test_robotron_robots as robotron_robots
from tests.regles.test_missionnaire_conversion import seeded_draws, war


PROFILE = COMPLETE_PROFILE
LOAD, UNLOAD = Action.LOAD_POPULATION, Action.UNLOAD_POPULATION
# Carte de `test_robotron_bombe` : M0 (Robotron M) et P0 (Empereur P) robotisés ; E0 (Empereur E), J0 et K0 (Robotrons J
# et K) humains, 10 habitants, plafond 20 ; N neutre (8 humains). CAR 1 pour tous. Liaisons : M0–E0, M0–J0, M0–N, E0–N,
# E0–P0, N–K0.
STATE = replace(robotron_bombe.STATE, game="cargaison-populations", profile=PROFILE, population_cargo=())


def setup(*fleets, cargo=(), bombs=(), state=STATE, **worlds):
    state = robotron_robots.setup(*fleets, state=state, **worlds)
    return replace(state, bombs=BombLedger(tuple(sorted(bombs)), ()),
                   population_cargo=tuple(PopulationCargo(f, n) for f, n in sorted(cargo)))


def with_car(state, ident, car):
    return avec(state, players=tuple(replace(p, car=car) if p.id == ident else p for p in state.players))


def finish(*orders, state=STATE, draws=None):
    return robotron_combat.finish(*orders, state=state, draws=draws)


def refusal(state, *orders):
    return robotron_combat.refusal(state, *orders)


def load(ident, player, fleet, amount=None):
    return Order(ident, player, LOAD, fleet, None, amount)


def unload(ident, player, fleet, amount=None):
    return Order(ident, player, UNLOAD, fleet, None, amount)


def cargo(result):
    return {e.fleet: e.count for e in result.population_cargo}


def population(result, phase, ident):
    return next(w.population for w in result.phase(phase).worlds if w.id == ident)


def kinds(result, kind):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == kind]


def reason(result, ident):
    return next(o.reason for o in result.outcomes if o.id == ident)


# --- Tirage : cargaison ajoutée aux générateurs de `test_robotron_combat` à `test_robotron_bombe`


def foreign_fire(report, orders):
    """Tirs sur une flotte d'autrui : sa cargaison n'est pas publiée (p. 52, `[?]`, NBL-D112)."""
    foreign = {f.id for f in report.foreign_fleets}
    return {o.id for o in orders if o.action in COMBAT_ACTIONS and o.target in foreign}


# --- Profil et instantané ----------------------------------------------------------------------------------


# --- Règles chiffrées --------------------------------------------------------------------------------------


class RulesTests(unittest.TestCase):
    def test_load_fills_the_hold_at_phase_13(self):
        # § IV.3.5 : 3 VC + 2 VT à CAR 1 portent 5 ; E0 passe de 10 à 5 au poids 13.
        state = setup(war("FE", "E", "E0", 3, 2, True))
        result = finish(load("c", "E", "FE"), state=state)
        self.assertEqual(cargo(result), {"FE": 5})
        self.assertEqual((population(result, "11", "E0"), population(result, "13", "E0")), (10, 5))
        self.assertEqual(kinds(result, "chargement_populations"), [("FE", "E", "E0", 5)])
        # La croissance de fin de tour vaut pour la seule population du monde : même fin qu'un monde de 5
        # habitants sans chargement ; la cargaison ne travaille ni ne croît (NBL-D111).
        five = finish(state=setup(war("FE", "E", "E0", 3, 2, True), E0={"population": 5}))
        self.assertEqual(population(result, "mise_au_point", "E0"), population(five, "mise_au_point", "E0"))


# --- Visibilité, brouillons, déroulé -----------------------------------------------------------------------


def laden(ident, owner, at, vc, vt=0, mp=0, peaceful=False):
    return Fleet(ident, owner, at, vc, vt, mp, peaceful)


def gaskor(shooter="K", att=4, people=7, mp=5):
    """Exemple de R02 p. 38 : F_258 de GASKOR [12]=4+13T à CAR 2, visée par les 18 VC de Miria (CAtt 67).

    Ici FE d'E (DEF 1, CAR 2) porte `mp` MP et `people` non-convertis ; FX, 18 VC de `shooter` (ATT 4, CAtt 67).
    """
    state = setup(laden("FE", "E", "E0", 4, 13, mp), war("FX", shooter, "E0", 18),
                  cargo=(("FE", people),) if people else ())
    state = with_car(state, "E", 2)
    return avec(state, players=tuple(replace(p, att=att) if p.id == shooter else p for p in state.players))


class CombatTests(unittest.TestCase):
    """Combat d'une flotte chargée de populations (NBL-D115, NBL-D116)."""


    def test_fleeing_loaded_fleet(self):
        # VII.1.6 : la défense d'une flotte qui fuit est divisée par deux, après la cargaison. FE (3 VC + 2 VT,
        # 5 non-convertis) fuit vers N : CD = 0,88 ; n = 1, 1 VC détruit ; place 4, un non-converti perdu.
        state = setup(war("FE", "E", "E0", 3, 2), war("FK", "K", "E0", 2), cargo=(("FE", 5),))
        result = finish(Order("m", "E", Action.MOVE, "FE", "N"), Order("t", "K", Action.FIRE, "FK", "FE"),
                        state=state)
        fe = next(f for f in result.final.fleets if f.id == "FE")
        self.assertEqual((fe.world, fe.vc, fe.vt), ("N", 2, 2))
        self.assertEqual(cargo(result), {"FE": 4})


class VisibilityTests(unittest.TestCase):
    def test_only_the_owner_sees_the_cargo(self):
        # `F_8 [4N]=3T` pour soi ; `[?]=3` pour les autres, ici sans cargaison publiée (NBL-D112).
        state = setup(war("FE", "E", "E0", 3, 2, True), war("FK", "K", "E0", 1, 0, True))
        result = finish(load("c", "E", "FE"), state=state)
        own = robotron_robots.report_of(state, result, "E")
        fe = next(f for f in own.knowledge.own_fleets if f.id == "FE")
        self.assertIsInstance(fe, OwnPopulationFleet)
        self.assertEqual(carried_population(fe), 5)
        self.assertTrue(population_cargo_report_matches(own.knowledge, result.population_cargo))
        foreign = robotron_robots.report_of(state, result, "K")
        published = repr(asdict(foreign))
        self.assertNotIn("population=5", published)
        self.assertNotIn("chargement_populations", published)
        self.assertFalse(any(isinstance(f, OwnPopulationFleet) for f in foreign.foreign_fleets))
        self.assertTrue(population_cargo_report_matches(foreign.knowledge, ()))
        with self.assertRaisesRegex(ValueError, "cargaison_populations_publiee_invalide"):
            OwnPopulationFleet(*(getattr(fe, n) for n in ("id", "world", "vc", "vt", "cargo_mp", "peaceful")), 0)


class FlowTests(unittest.TestCase):
    def test_checkpoint_and_next_turn(self):
        state = setup(war("FE", "E", "E0", 3, 2, True))
        now = [H - TICK]
        app = robotron_combat.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-e", 4, (load("c", "E", "FE"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual(result.population_cargo, (PopulationCargo("FE", 5),))
        plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
            PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = capture(app, {4: plan})
        restored, plans = restore(payload, lambda: H)
        self.assertEqual(capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(resoudre(state, batch.engine_batch, seeded_draws(4)), result)
        text = payload if isinstance(payload, str) else payload.decode()
        original = '"population_cargo":[{"count":5,"fleet":"FE"}]'
        self.assertIn(original, text)
        nxt = robotron_combat.following(state, result, "v5")
        with self.assertRaisesRegex(TurnFlowError, "cargaison_populations_differente_du_resultat"):
            restored.open(replace(nxt, population_cargo=()), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))
        fe = next(f for f in restored.report("compte-e").knowledge.own_fleets if f.id == "FE")
        self.assertEqual(carried_population(fe), 5)
        # Tour suivant : 2 déchargés depuis le rapport publié.
        self.assertIsNotNone(restored.submit("compte-e", 5, (unload("d", "E", "FE", 2),)).receipt)


if __name__ == "__main__":
    unittest.main()
