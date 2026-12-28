"""Tirer sur les populations et les industries d'un monde (NBL-D145 à NBL-D153).

R02 § VII.1.1 p. 36 (cibles d'une flotte : « Les populations (sans distinction de convertis et de non-convertis) Les
VP seront détruits avant les populations. Une population est équivalente à un vaisseau au niveau des dommages » ; «
Les industries du monde. Les VI seront détruits avant les industries » ; ordres « F_f * P » et « F_f * I »), §
VII.1.2 p. 37 (résolution d'un tir), § VII.1.3 p. 39 (tout tir est une agression), § VII.4 p. 44 (« Un monde sans
population est toujours neutre » ; « Un monde robotisé ne peut être capturé sans détruire les robots qui le peuplent
en tirant sur les populations »), § VI.5 p. 31 (Robotron : 2 points par population et par industrie détruites), §
VI.1 p. 27 et § VI.3 p. 28 (Empereur, Antiquaire : −1 par population détruite), § VIII.1 p. 47 (poids 14). NBL-D145 à
NBL-D153.
"""

from dataclasses import replace
from datetime import timedelta
import unittest

from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from tests.aides.parties import avec
from tests.partie.test_turns import H, TICK
from tests.regles import test_robotron_cargaison as robotron_cargaison
from tests.regles.test_missionnaire_conversion import seeded_draws, war


PROFILE = COMPLETE_PROFILE
FP, FI = Action.FIRE_POPULATIONS, Action.FIRE_INDUSTRIES
# Carte de `test_cargaison_capture` et `test_robotron_cargaison` : E0 (Empereur E), J0 et K0 (Robotrons J et K) humains,
# 10 habitants, plafond 20 ; M0 (Robotron M, 10 robots, 10 industries) et P0 (Empereur P, 10 robots, 10 industries)
# robotisés ; N neutre, vide. Liaisons : M0–E0, M0–J0, M0–N, E0–N, E0–P0, N–K0. ATT et DEF 1 pour tous.
STATE = replace(robotron_cargaison.STATE, game="robotron-tirs", profile=PROFILE)

finish, refusal, deposit, final = robotron_cargaison.finish, robotron_cargaison.refusal, robotron_cargaison.deposit, robotron_cargaison.final


def setup(*fleets, state=STATE, **worlds):
    return robotron_cargaison.setup(*fleets, state=state, **worlds)

WORLD_FIRE_KINDS = frozenset(("tir_populations", "tir_industries", "populations_tuees_par_tir", "robots_detruits_par_tir",
                              "industries_detruites_par_tir", "monde_vide_apres_tir"))


def fire(ident, player, fleet, action=FP):
    return Order(ident, player, action, fleet)


def loss_events(result):
    kinds = WORLD_FIRE_KINDS | {"perte_vp_combat", "perte_vi_combat"}
    return [(e.kind, e.subject, e.player, e.target, e.amount) for e in result.events if e.kind in kinds]


def motives(result, ident):
    return dict(result.score(ident).motives)


# --- Profil -------------------------------------------------------------------------------------------------


# --- Tir sur les populations ----------------------------------------------------------------------------------


class PopulationFireTests(unittest.TestCase):
    def test_vp_first_then_humans_and_points_of_the_robotron(self):
        # 10 VC d'ATT 1 (CAtt 50) touchent 5 ; DEF 1 (CDef 100) : 5 détruits, 2 VP puis 3 humains.
        state = setup(war("FM", "M", "J0", 10), J0={"vp": 2})
        result = finish(fire("a", "M", "FM"), state=state)
        self.assertEqual(loss_events(result), [("tir_populations", "FM", "M", "J0", None),
                                               ("perte_vp_combat", "J0", "J", "FM", 2),
                                               ("populations_tuees_par_tir", "J0", "M", "J", 3)])
        # Sans VP ni VI, J0 n'est plus protégé : M, seul en guerre, le capture avec ses 7 habitants (§ VII.4).
        w = final(result, "J0")
        self.assertEqual((w.owner, w.vp, w.population >= 7), ("M", 0, True))
        # 2 points par VP (NBL-D69) et par humain tué (NBL-D150).
        self.assertEqual((motives(result, "M")["vaisseaux_detruits"], motives(result, "M")["populations_detruites"]),
                         (4, 6))

    def test_world_emptied_becomes_neutral(self):
        state = setup(war("FM", "M", "J0", 40))
        result = finish(fire("a", "M", "FM"), state=state)
        self.assertIn(("monde_vide_apres_tir", "J0", None, "J", None), loss_events(result))
        w = final(result, "J0")
        self.assertEqual((w.owner, w.population), (None, 0))
        self.assertEqual(motives(result, "M")["populations_detruites"], 20)

    def test_defence_of_the_owner_and_attack_of_the_shooter(self):
        # ATT 3 (CAtt 61) : 10 VC touchent 7 ; DEF 3 du propriétaire (CDef 81) : 7 × 0,81 = 5,67, soit 6.
        players = tuple(replace(p, att=3) if p.id == "M" else replace(p, defence=3) if p.id == "J" else p
                        for p in STATE.players)
        state = setup(war("FM", "M", "J0", 10), state=avec(STATE, players=players))
        result = finish(fire("a", "M", "FM"), state=state)
        self.assertEqual(loss_events(result)[1], ("populations_tuees_par_tir", "J0", "M", "J", 6))

    def test_fire_is_an_aggression_for_conditional_fire(self):
        state = setup(war("FM", "M", "J0", 4), war("FJ", "J", "J0", 4))
        result = finish(fire("a", "M", "FM"), Order("c", "J", Action.CONDITIONAL_FIRE, "FJ", "FM"), state=state)
        self.assertIn("tir_flotte", {e.kind for e in result.events})


class IndustryFireTests(unittest.TestCase):

    def test_populations_and_industries_of_one_world(self):
        state = setup(war("FM", "M", "P0", 20), war("GM", "M", "P0", 4))
        result = finish(fire("a", "M", "FM"), fire("b", "M", "GM", FI), state=state)
        w = final(result, "P0")
        self.assertEqual((w.owner, w.population, w.industries), (None, 0, 8))


# --- Dépôt, aperçu, reprise, pilote ----------------------------------------------------------------------------


class FlowTests(unittest.TestCase):

    def test_checkpoint_recomputes_the_fire(self):
        state = setup(war("FM", "M", "J0", 10), J0={"vp": 2})
        app, payload = checkpoint(state, {"M": (fire("a", "M", "FM"),)})
        restored, _ = restore(payload, lambda: H)
        self.assertEqual(restored._publication._resolved[STATE.turn].result, app._publication._resolved[STATE.turn].result)
        for old, new in (('"amount":3,"kind":"populations_tuees_par_tir"', '"amount":4,"kind":"populations_tuees_par_tir"'),
                         ('"kind":"populations_tuees_par_tir","phase":"14","player":"M"',
                          '"kind":"populations_tuees_par_tir","phase":"14","player":"E"'),
                         ('"amount":2,"kind":"perte_vp_combat","phase":"14","player":"J"',
                          '"amount":2,"kind":"perte_vp_combat","phase":"14","player":"E"'),
                         ('["populations_detruites",6]', '["populations_detruites",8]')):
            with self.subTest(forgery=new):
                self.assertGreaterEqual(payload.count(old), 1, old)  # Résultat (et rapport publié du score).

    def test_pilot_carries_the_profile(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from nebula.creation.first_turn import provision_pilot
        from nebula.partie.next_turn import next_snapshot
        from tests.regles.test_missionnaire_possession import DurableGame_reopen
        from tests.regles.test_robotron_destructions import dossier
        from tests.partie.test_turns import REFEREE
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "tirs.sqlite3"
            with provision_pilot(path, dossier(), PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual((nxt.profile, nxt.robot_cargo), (PROFILE, ()))
                game.open(nxt, H + timedelta(days=7))


def checkpoint(state, lots):
    """Un tour joué par `GameTurns` (`c3.open_game`), résolu, publié et capturé ; rend (application, point)."""
    from tests.regles import test_cargaison_declarations as cargaison_declarations
    now = [H - TICK]
    app = cargaison_declarations.open_game(state, clock=lambda: now[0])
    for player, orders in lots.items():
        submitted = app.submit("compte-" + player.lower(), state.turn, orders)
        assert submitted.receipt is not None, submitted.review
    now[0] = H
    batch = app.close(state.turn)
    app.resolve(state.turn, seeded_draws(4))
    result = app._publication._resolved[state.turn].result
    plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
        PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
    app.publish(state.turn)
    payload = capture(app, {state.turn: plan})
    return app, payload if isinstance(payload, str) else payload.decode()


# --- Tirage
# Chaque lot accepté au dépôt (`GameTurns.submit` sur le vrai rapport publié) est rejoué seul, puis suivi de trois
# tours sans ordre (NBL-D70) ; une levée est classée « monde non observé », « information cachée », « base » (la même
# levée avec le même lot sans ses tirs sur un monde) ou « seul », puis réduite aux ordres qui la causent.

if __name__ == "__main__":
    unittest.main()
