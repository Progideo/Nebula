"""Lot H — tours combinés (NBL-D198 à NBL-D200).

Des lots acceptés chacun au dépôt (et qui se résolvent seuls, NBL-D70) faisaient lever le tour combiné de plusieurs
joueurs. La base résout désormais les deux classes les plus fréquentes :

- NBL-D198 : l'attaque de robots (« F x R ») d'une flotte vidée par les tirs d'un autre joueur ne lance aucun robot,
  motif `flotte_vide`, au lieu de `attaque_robots_flotte_videe_hors_tranche` ;
- NBL-D199 : un tir sur les protections et un tir sur les populations ou les industries d'un même monde : les
  protections d'abord (R02 § VIII.1 p. 47, « phase 1 »), puis le tir sur le monde sur les VP ou VI restants, au lieu
  de `tir_monde_et_protections_hors_tranche`.

Chaque tour nouvellement résolu passe par le point de reprise.
"""

from collections import Counter
from dataclasses import replace
import unittest

from nebula import _checkpoint
from nebula.coloniser import Action, Order, ROBOTRON_ATTACK_PROFILE, WORLD_FIRE_PROFILE
import test_robotron_cargaison as r8
import test_robotron_combat as r2
import tours_combines_mesure as mesure
from test_missionnaire_conversion import war

ATTACK = Order("j1", "J", Action.ROBOT_ATTACK, "FJ", None, 2)
FIRE_FJ = Order("e1", "E", Action.FIRE, "FE", "FJ")
PROTECTIONS = Order("p00", "P", Action.FIRE_PROTECTIONS, "FP2")
POPULATIONS = Order("e00", "E", Action.FIRE_POPULATIONS, "FE0")
INDUSTRIES = Order("e00", "E", Action.FIRE_INDUSTRIES, "FE0")


def attack_states():
    for base in (replace(r2.STATE, profile=ROBOTRON_ATTACK_PROFILE, robots=()),
                 replace(r8.STATE, profile=WORLD_FIRE_PROFILE)):
        yield base.profile.slice, r2.setup(war("FJ", "J", "E0", 4), war("FE", "E", "E0", 20), state=base)


def fire_state(vp=3, vi=0, industries=1):
    # J0 (J, 5 habitants) ; E tire sur ses populations (3 VC), P sur ses protections (4 VC), en paix.
    return r8.setup(war("FE0", "E", "J0", 3), replace(war("FP2", "P", "J0", 4), peaceful=True),
                    state=replace(r8.STATE, profile=WORLD_FIRE_PROFILE),
                    J0=dict(population=5, vp=vp, vi=vi, industries=industries))


def fourteen(result):
    return [(e.kind, e.subject, e.player, e.target, e.amount) for e in result.events if e.phase == "14"]


def outcome(result, ident):
    return next(o for o in result.outcomes if o.id == ident)


class EmptiedAttackTests(unittest.TestCase):
    """NBL-D198."""

    def test_each_lot_is_accepted_and_resolves_alone(self):
        for name, state in attack_states():
            with self.subTest(name):
                self.assertEqual(r8.deposit(state, "J", ATTACK), set())
                self.assertEqual(r8.deposit(state, "E", FIRE_FJ), set())
                self.assertIsNone(r2.chain(state, (ATTACK,), 0, 3))
                self.assertIsNone(r2.chain(state, (FIRE_FJ,), 0, 3))

    def test_combined_turn_launches_no_robot(self):
        for name, state in attack_states():
            with self.subTest(name):
                result = r2.finish(ATTACK, FIRE_FJ, state=state)
                attack = outcome(result, "j1")
                self.assertFalse(attack.applied)
                self.assertEqual((attack.reason, attack.phase, attack.player), ("flotte_vide", "14", "J"))
                self.assertEqual(sum(o.id == "j1" for o in result.outcomes), 1)
                self.assertTrue(outcome(result, "e1").applied)
                kinds = {e.kind for e in result.events}
                self.assertNotIn("attaque_robots", kinds)
                self.assertNotIn("monde_vide_apres_attaque", kinds)
                self.assertIn(("perte_vc_combat", "FJ", "J", "FE", 4), fourteen(result))
                self.assertEqual(r2.finish(FIRE_FJ, state=state).final.worlds, result.final.worlds)
                self.assertEqual(set(result.robots or ()), set(state.robots or ()))

    def test_partial_fire_still_launches_the_robots(self):
        # Hors de la règle : 4 VC, attaque de 4 robots (2 VC), 1 VC perdu au feu ; 1 VC transformé (NBL-D85).
        for name, state in attack_states():
            with self.subTest(name):
                state = r2.setup(war("FJ", "J", "E0", 4), war("FE", "E", "E0", 1), state=state)
                result = r2.finish(Order("j1", "J", Action.ROBOT_ATTACK, "FJ", None, 4), FIRE_FJ, state=state)
                self.assertTrue(outcome(result, "j1").applied)
                self.assertIn("attaque_robots", {e.kind for e in result.events})

    def test_restore(self):
        for name, state in attack_states():
            with self.subTest(name):
                self.assertIsNone(mesure.cycle_restore(state, (("J", (ATTACK,)), ("E", (FIRE_FJ,))), 0))


PARTIAL = Order("j1", "J", Action.ROBOT_ATTACK, "FJ", None, 4)


def partial_state(state, vc=4, vt=0, fire=1):
    """Hors de la règle : FJ garde des vaisseaux (`fire` VC de FE sur FJ)."""
    return r2.setup(war("FJ", "J", "E0", vc, vt), war("FE", "E", "E0", fire), state=state)


def restore_forged(state, lots, forge):
    """Cycle réel puis point de reprise d'un résultat contrefait par `forge` : None si la reprise est acceptée, sinon
    le code de refus."""
    import test_cargaison_declarations as c3
    from test_missionnaire_conversion import seeded_draws
    from test_turns import H, TICK

    now = [H - TICK]
    app = c3.open_game(state, clock=lambda: now[0])
    for pid, orders in lots:
        assert app.submit("compte-" + pid.lower(), state.turn, orders).receipt is not None, pid
    now[0] = H
    batch = app.close(state.turn)
    app.resolve(state.turn, seeded_draws(0))
    record = app._publication._resolved[state.turn]
    plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
        _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(record.result.draws, key=lambda d: d.key)))
    app._publication._resolved[state.turn] = replace(record, result=forge(record.result))
    app.publish(state.turn)
    payload = _checkpoint.capture(app, {state.turn: plan})
    try:
        _checkpoint.restore(payload, lambda: H)
    except ValueError as exc:
        return str(exc)
    return None


def forge_attack(**changes):
    # Les ordres du lot gelé portent l'identifiant moteur (« 1:Jj1 »), non l'identifiant local.
    return lambda r: replace(r, outcomes=tuple(replace(o, **changes) if o.id.endswith("Jj1") else o
                                               for o in r.outcomes))


def drop_attack_events(forge=lambda r: r):
    return lambda r: replace(forge(r), events=tuple(e for e in forge(r).events if e.kind != "attaque_robots"))


class EmptiedAttackCheckpointTests(unittest.TestCase):
    """NBL-D198, NBL-D200 : le point de reprise recalcule l'issue de chaque attaque de robots."""

    def assert_refused(self, state, lots, forge):
        self.assertEqual(restore_forged(state, lots, forge), "point_de_reprise_incoherent")

    def test_exact_restores_are_accepted(self):
        for name, state in attack_states():
            with self.subTest(name):
                self.assertIsNone(restore_forged(state, (("J", (ATTACK,)), ("E", (FIRE_FJ,))), lambda r: r))
                self.assertIsNone(restore_forged(partial_state(state), (("J", (PARTIAL,)), ("E", (FIRE_FJ,))),
                                                 lambda r: r))
                self.assertIsNone(restore_forged(partial_state(state), (("J", (PARTIAL,)),), lambda r: r))

    def test_transformed_vc_all_lost_fleet_left_is_refused_with_a_reason(self):
        # Lot Q (NBL-D222), ancienne limite de NBL-D198 : FJ (2 VC, 4 VT) perd ses 2 VC ; aucun robot, la flotte garde
        # ses VT : issue non appliquée, motif `vc_d_attaque_insuffisants`, sans `attaque_robots`.
        for name, state in attack_states():
            with self.subTest(name):
                state = partial_state(state, vc=2, vt=4, fire=3)
                result = r2.finish(PARTIAL, FIRE_FJ, state=state)
                attack = outcome(result, "j1")
                self.assertEqual((attack.applied, attack.reason, attack.phase, attack.player),
                                 (False, "vc_d_attaque_insuffisants", "14", "J"))
                self.assertNotIn("attaque_robots", {e.kind for e in result.events})
                self.assertEqual(r2.finish(FIRE_FJ, state=state).final.worlds, result.final.worlds)
                self.assertTrue(_checkpoint._valid_result_robot_attacks(state, (PARTIAL, FIRE_FJ), result))
                lots = (("J", (PARTIAL,)), ("E", (FIRE_FJ,)))
                self.assertIsNone(restore_forged(state, lots, lambda r: r))
                # Contrefaçons : l'ancienne issue (appliquée, 0 robot), `flotte_vide`, motif retiré.
                def old_outcome(r):
                    forged = forge_attack(applied=True, reason=None)(r)
                    return replace(forged, events=forged.events + (
                        _checkpoint.Event("14", "attaque_robots", "FJ", "J", "E0", 0),))
                self.assert_refused(state, lots, old_outcome)
                self.assert_refused(state, lots, forge_attack(applied=False, reason="flotte_vide"))
                self.assert_refused(state, lots, forge_attack(applied=True, reason=None))

    def test_reason_removed(self):
        for name, state in attack_states():
            with self.subTest(name):
                self.assert_refused(state, (("J", (ATTACK,)), ("E", (FIRE_FJ,))),
                                    forge_attack(applied=True, reason=None))

    def test_reason_set_on_an_attack_that_launches_robots(self):
        for name, state in attack_states():
            with self.subTest(name):
                lots = (("J", (PARTIAL,)), ("E", (FIRE_FJ,)))
                self.assert_refused(partial_state(state), lots, forge_attack(applied=False, reason="flotte_vide"))
                self.assert_refused(partial_state(state), lots,
                                    drop_attack_events(forge_attack(applied=False, reason="flotte_vide")))
                self.assert_refused(partial_state(state), (("J", (PARTIAL,)),),
                                    forge_attack(applied=False, reason="flotte_vide"))

    def test_other_reason(self):
        for name, state in attack_states():
            with self.subTest(name):
                self.assert_refused(state, (("J", (ATTACK,)), ("E", (FIRE_FJ,))), forge_attack(reason="cible_vide"))

    def test_outcome_removed(self):
        def drop(r):
            return replace(r, outcomes=tuple(o for o in r.outcomes if not o.id.endswith("Jj1")))
        for name, state in attack_states():
            with self.subTest(name):
                self.assert_refused(state, (("J", (ATTACK,)), ("E", (FIRE_FJ,))), drop)
                self.assert_refused(partial_state(state), (("J", (PARTIAL,)), ("E", (FIRE_FJ,))), drop)

    def test_wrong_launched_amount(self):
        def bump(r):
            return replace(r, events=tuple(replace(e, amount=e.amount + 2) if e.kind == "attaque_robots" else e
                                           for e in r.events))
        for name, state in attack_states():
            with self.subTest(name):
                self.assert_refused(partial_state(state), (("J", (PARTIAL,)), ("E", (FIRE_FJ,))), bump)
                # Le montant d'avant les tirs (4 robots au lieu de 2), sur le résultat seul.
                state = partial_state(state)
                result = r2.finish(PARTIAL, FIRE_FJ, state=state)
                self.assertTrue(_checkpoint._valid_result_robot_attacks(state, (PARTIAL, FIRE_FJ), result))
                self.assertFalse(_checkpoint._valid_result_robot_attacks(state, (PARTIAL, FIRE_FJ), bump(result)))


class WorldAndProtectionFireTests(unittest.TestCase):
    """NBL-D199."""

    def test_each_lot_is_accepted_and_resolves_alone(self):
        state = fire_state()
        self.assertEqual(r8.deposit(state, "P", PROTECTIONS), set())
        self.assertEqual(r8.deposit(state, "E", POPULATIONS), set())
        self.assertIsNone(r2.chain(state, (PROTECTIONS,), 0, 3))
        self.assertIsNone(r2.chain(state, (POPULATIONS,), 0, 3))

    def test_protections_first_then_the_rest_on_populations(self):
        # 3 VP : P en détruit 2 ; les 2 pertes de E prennent le dernier VP puis 1 habitant.
        state = fire_state()
        alone = fourteen(r2.finish(POPULATIONS, state=state))
        self.assertIn(("perte_vp_combat", "J0", "J", "FE0", 2), alone)
        result = r2.finish(PROTECTIONS, POPULATIONS, state=state)
        self.assertEqual(fourteen(result)[:5], [
            ("tir_protections", "FP2", "P", "J0", None), ("perte_vp_combat", "J0", "J", "FP2", 2),
            ("tir_populations", "FE0", "E", "J0", None), ("perte_vp_combat", "J0", "J", "FE0", 1),
            ("populations_tuees_par_tir", "J0", "E", "J", 1)])
        world = r8.final(result, "J0")
        self.assertEqual((world.vp, world.population <= 4), (0, True))
        self.assertTrue(outcome(result, "p00").applied and outcome(result, "e00").applied)

    def test_protections_already_gone(self):
        # 1 VP, détruit par P : les 2 pertes de E tombent toutes sur les habitants.
        result = r2.finish(PROTECTIONS, POPULATIONS, state=fire_state(vp=1))
        self.assertIn(("perte_vp_combat", "J0", "J", "FP2", 1), fourteen(result))
        self.assertIn(("populations_tuees_par_tir", "J0", "E", "J", 2), fourteen(result))
        self.assertFalse(any(e[0] == "perte_vp_combat" and e[3] == "FE0" for e in fourteen(result)))

    def test_industries(self):
        result = r2.finish(PROTECTIONS, INDUSTRIES, state=fire_state(vp=0, vi=3, industries=2))
        self.assertIn(("perte_vi_combat", "J0", "J", "FP2", 2), fourteen(result))
        self.assertIn(("perte_vi_combat", "J0", "J", "FE0", 1), fourteen(result))

    def test_restore(self):
        for state, fire in ((fire_state(), POPULATIONS), (fire_state(vp=1), POPULATIONS),
                            (fire_state(vp=0, vi=3, industries=2), INDUSTRIES)):
            with self.subTest(fire=fire.action, vp=state.worlds):
                self.assertIsNone(mesure.cycle_restore(state, (("P", (PROTECTIONS,)), ("E", (fire,))), 0))

    def test_checkpoint_rejects_a_world_fire_read_before_the_protections(self):
        state = fire_state()
        orders = (PROTECTIONS, POPULATIONS)
        result = r2.finish(*orders, state=state)
        self.assertTrue(_checkpoint._valid_result_world_fire(state, orders, result))
        # Le même tir publié comme s'il avait été calculé sur les 3 VP d'avant les protections.
        forged = tuple(replace(e, amount=2) if (e.kind, e.target) == ("perte_vp_combat", "FE0") else e
                       for e in result.events if e.kind != "populations_tuees_par_tir")
        self.assertFalse(_checkpoint._valid_result_world_fire(state, orders, replace(result, events=forged)))


class MeasureSampleTests(unittest.TestCase):
    """Échantillon de `tours_combines_mesure.py` : plus aucune levée des classes du lot H, reprises exactes."""

    def test_sample(self):
        stats = mesure.scenes(31, 60)
        self.assertGreater(stats["paires"], 100)
        self.assertEqual(stats["lot_seul_leve"], 0)
        self.assertFalse({k for k in stats if k[len("combine:"):] in mesure.CODES_H | mesure.CODES_I})
        self.assertFalse({k for k in stats if k.startswith("REPRISE_")})

    def test_martyrs_sample(self):
        stats = mesure.martyrs(5, 20)
        self.assertGreater(stats["paires"], 10)
        self.assertEqual(stats["reprise_ok"], stats["paires"])
        self.assertEqual(stats["lot_seul_leve"], 0)

    def test_compare(self):
        ref = {"a": "x", "b": "leve:tir_monde_et_protections_hors_tranche", "c": "leve:autre"}
        counts, bad = mesure.compare(ref, {"a": "x", "b": "y", "c": "leve:autre"})
        self.assertEqual((counts["identiques"], counts["nouvellement_resolus"], bad), (2, 1, []))
        self.assertEqual(len(mesure.compare(ref, {"a": "z", "b": "y", "c": "w"})[1]), 2)
        # Lots I (NBL-D201), J (NBL-D203, NBL-D204) et K (NBL-D206, trajets croisés) : un tour qui levait une de
        # leurs classes peut changer ; pas un tour qui levait une classe non traitée.
        ref = {"a": "leve:attaques_robots_concurrentes_hors_tranche",
               "b": "leve:emigrations_robots_concurrentes_hors_tranche",
               "c": "leve:emigration_robots_et_populations_hors_tranche",
               "d": "leve:interaction_en_trajet_hors_tranche",
               "e": "leve:protections_absentes_hors_tranche",  # Lot Q, bloc D (Q23, NBL-D248).
               "f": "leve:surpopulation_a_l_arrivee"}
        counts, bad = mesure.compare(ref, {"a": "y", "b": "z", "c": "w", "d": "v", "e": "u", "f": "t"})
        self.assertEqual((counts["nouvellement_resolus"], len(bad)), (5, 1))


if __name__ == "__main__":
    unittest.main()
