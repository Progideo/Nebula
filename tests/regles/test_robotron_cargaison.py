"""Charger, transporter et décharger des robots (NBL-D136 à NBL-D141).

R02 § V.3 pp. 23–24 (cargaison mixte `[2,7N,3C,2R]` ; « F_f C (x) R » et « F_f D (x) R » ; il faut être propriétaire
du monde, déchargeur déclaré ou devant un monde sans population « (ni même un robot) », alors capturé ; « Le
déchargement ne peut donc pas servir d'arme pour envahir quelqu'un »), § VI.5 et § VI.5.1 pp. 31–32 (1 robot tue 4
populations et réciproquement ; robots contre robots : le plus nombreux l'emporte ; points du Robotron), § IV.2 p. 15
(robots émigrés « traités comme une attaque de robots »), § VII.1.2 (défense : « nombre de MP et de pop transportes
»), § VIII.1 pp. 46–47 (poids 5 : « Les populations et robots déchargés par les flottes sont comptées comme des
populations émigrées » ; poids 13 : chargements). NBL-D136 à NBL-D141.
"""

from dataclasses import replace
from datetime import timedelta
import json
import unittest

from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import RobotCargo
from tests.aides.parties import avec, resoudre
from tests.partie.test_turns import H, TICK
from tests.regles import (
    test_cargaison_capture as c4, test_cargaison_declarations as cargaison_declarations, test_cargaison_populations as cargaison_populations,
)
from tests.regles.test_missionnaire_conversion import seeded_draws, war


PROFILE = COMPLETE_PROFILE
LR, UR = Action.LOAD_ROBOTS, Action.UNLOAD_ROBOTS
LOAD, UNLOAD = Action.LOAD_POPULATION, Action.UNLOAD_POPULATION
# Carte de `test_cargaison_capture` : E0 (Empereur E), J0 et K0 (Robotrons J et K) humains, 10 habitants, plafond 20 ;
# M0 (Robotron M, 10 robots) et P0 (Empereur P, 10 robots) robotisés ; N neutre, vide. Liaisons : M0–E0, M0–J0, M0–N,
# E0–N, E0–P0, N–K0. CAR 1 pour tous.
STATE = replace(c4.STATE, game="robotron-cargaison", profile=PROFILE, robot_cargo=())


def setup(*fleets, robots=(), cargo=(), cp=(), dp=(), state=STATE, **worlds):
    state = c4.setup(*fleets, cargo=cargo, cp=cp, dp=dp, state=state, **worlds)
    return replace(state, robot_cargo=tuple(RobotCargo(f, n) for f, n in sorted(robots)))


def load_r(ident, player, fleet, amount=None):
    return Order(ident, player, LR, fleet, None, amount)


def unload_r(ident, player, fleet, amount=None):
    return Order(ident, player, UR, fleet, None, amount)


finish, refusal, load, unload, cargo, population, kinds, reason = (
    cargaison_populations.finish, cargaison_populations.refusal, cargaison_populations.load, cargaison_populations.unload, cargaison_populations.cargo, cargaison_populations.population, cargaison_populations.kinds, cargaison_populations.reason)
deposit, conditions, report, world, final = cargaison_declarations.deposit, cargaison_declarations.conditions, cargaison_declarations.report, c4.world, c4.final


def robots(result):
    return {e.fleet: e.count for e in result.robot_cargo}


def owner_pop(result, ident):
    w = final(result, ident)
    return w.owner, w.population, ident in result.robots


# --- Profil -------------------------------------------------------------------------------------------------


# --- « F_f C (x) R » (poids 13) -------------------------------------------------------------------------------


# --- « F_f D (x) R » (poids 5) -------------------------------------------------------------------------------


class UnloadTests(unittest.TestCase):

    def test_capture_of_an_empty_neutral_world(self):
        # § V.3 p. 24 : « aucune population (ni même un robot) » : le monde est capturé, robotisé, avec ses VI.
        fm = replace(war("FM", "M", "N", 4), peaceful=True)
        state = setup(fm, robots=(("FM", 3),), N={"population": 0, "vi": 2})
        result = finish(unload_r("d", "M", "FM"), state=state)
        self.assertEqual(owner_pop(result, "N"), ("M", 3, True))
        self.assertEqual(world(result, "5", "N").vi, 2)
        self.assertEqual(kinds(result, "capture_robots"), [("N", "M", None, None)])
        self.assertEqual(deposit(state, "M", unload_r("d", "M", "FM")), set())
        self.assertIn("prise_par_dechargement_a_verifier", conditions(state, "M", unload_r("d", "M", "FM")))
        # Un monde neutre peuplé refuse le déchargement (refus motivé, puis au dépôt).
        peopled = setup(fm, robots=(("FM", 3),), N={"population": 5})
        result = finish(unload_r("d", "M", "FM"), state=peopled)
        self.assertEqual((reason(result, "d"), robots(result), final(result, "N").owner),
                         ("dechargement_sur_monde_neutre_peuple", {"FM": 3}, None))
        self.assertEqual(deposit(peopled, "M", unload_r("d", "M", "FM")), {"dechargement_sur_monde_neutre_peuple"})


class ConcurrencyTests(unittest.TestCase):

    def test_robots_of_two_players_on_one_world_stay_outside(self):
        fm = replace(war("FM", "M", "N", 4), peaceful=True)
        fp = replace(war("FP", "P", "N", 4), peaceful=True)
        state = setup(fm, fp, robots=(("FM", 2), ("FP", 3)))
        # Sur N, neutre et vide, les forces s'affrontent (A4) : P garde 3 − 2 = 1 robot et prend N (NBL-D203).
        both = (unload_r("a", "M", "FM"), unload_r("b", "P", "FP"))
        self.assertIsNone(refusal(state, *both))
        n = next(w for w in finish(*both, state=state).final.worlds if w.id == "N")
        self.assertEqual((n.owner, n.population), ("P", 1))
        # Sur un monde possédé (M0, robotisé de M, déchargeur P déclaré) : les robots de M0 comptent avec
        # ceux de M (NBL-D234).
        owned = setup(replace(war("FM", "M", "M0", 4), peaceful=True), replace(war("FP", "P", "M0", 4), peaceful=True),
                      robots=(("FM", 2), ("FP", 3)), dp=(("M", "P"),))
        self.assertIsNone(refusal(owned, unload_r("a", "M", "FM"), unload_r("b", "P", "FP")))
        # Chacun seul passe : l'autre déchargement est une information cachée (cargaison d'autrui).
        self.assertIsNone(refusal(state, unload_r("a", "M", "FM")))
        self.assertIsNone(refusal(state, unload_r("b", "P", "FP")))


# --- Combat (poids 14)-------------------------------------------------------------------------------------


# --- Visibilité, brouillon, reprise ------------------------------------------------------------------------


class FlowTests(unittest.TestCase):
    def cycle(self, state, player, orders, draws=4):
        now = [H - TICK]
        app = cargaison_declarations.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-" + player.lower(), state.turn, orders).receipt)
        now[0] = H
        batch = app.close(state.turn)
        app.resolve(state.turn, seeded_draws(draws))
        result = app._publication._resolved[state.turn].result
        self.assertEqual(resoudre(state, batch.engine_batch, seeded_draws(draws)), result)
        plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
            PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(state.turn)
        return app, result, plan

    def test_checkpoint_checks_the_rights_and_the_kills(self):
        # Droits de « C x R » et « D x R » et populations tuées recalculés, comme `test_cargaison_declarations` et
        # `test_cargaison_capture` pour les non-convertis (NBL-D143). FM (M) décharge 4 robots sur J0 (« DP : M ») ; HM
        # (M, vide) et IM (M, 2 robots) sont sur K0, monde humain de K, qui n'a rien déclaré.
        state = setup(replace(war("FM", "M", "J0", 4), peaceful=True), replace(war("HM", "M", "K0", 4), peaceful=True),
                      replace(war("IM", "M", "K0", 4), peaceful=True), robots=(("FM", 4), ("IM", 2)),
                      dp=(("J", "M"),))
        app, result, plan = self.cycle(state, "M", (unload_r("d", "M", "FM"),))
        payload = capture(app, {4: plan})
        base = json.loads(payload)
        self.assertEqual(capture(*restore(payload, lambda: H)), payload)


        self.assertEqual(base["turns"][-1]["result"]["robot_cargo"], [{"count": 2, "fleet": "IM"}])

    def test_combat_losses_are_checked_at_restore(self):
        # 3 VC d'ATT 4 sur FM (4 VC + 5 VT, CAR 2, 6 N et 6 R) : la garde accepte (la flotte survit au pire cas) ;
        # 4 populations perdues, 2 N et 2 R.
        state = setup(cargaison_populations.laden("FM", "M", "E0", 4, 5), war("FX", "K", "E0", 3), cargo=(("FM", 6),),
                      robots=(("FM", 6),))
        state = cargaison_populations.with_car(state, "M", 2)
        state = avec(state, players=tuple(replace(p, att=4) if p.id == "K" else p for p in state.players))
        app, result, plan = self.cycle(state, "K", (Order("t", "K", Action.FIRE, "FX", "FM"),))
        self.assertEqual(kinds(result, "perte_r_combat"), [("FM", "M", "FX", 2)])
        payload = capture(app, {4: plan})
        text = payload if isinstance(payload, str) else payload.decode()
        old = '"amount":2,"kind":"perte_r_combat","phase":"14","player":"M"'
        self.assertEqual(text.count(old), 1)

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
            path = Path(folder) / "robots.sqlite3"
            with provision_pilot(path, dossier(), PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual((nxt.profile, nxt.robot_cargo, nxt.population_cargo), (PROFILE, (), ()))
                game.open(nxt, H + timedelta(days=7))


# --- Tirage : générateurs de `test_cargaison_populations` à `test_cargaison_capture` étendus aux robots transportés


def foreign_info(report, orders):
    """Ordres qui dépendent d'une cargaison d'autrui non publiée : tirs (`test_cargaison_populations`), et ses
    déchargements de robots ou de populations sur un monde où un autre joueur a une flotte (robots déchargés
    concurrents, NBL-D140)."""
    secret = set(cargaison_populations.foreign_fire(report, orders))
    crowded = {f.world for f in report.foreign_fleets if f.owner is not None}
    own = {f.id: f.world for f in report.knowledge.own_fleets}
    secret |= {o.id for o in orders if o.action in (UR, UNLOAD) and own.get(o.subject) in crowded}
    secret |= {o.id for o in orders if o.action in (Action.EMIGRATE_ROBOTS, Action.EMIGRATE) and o.target in crowded}
    return secret


if __name__ == "__main__":
    unittest.main()
