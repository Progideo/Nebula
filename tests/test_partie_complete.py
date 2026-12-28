"""Lot S1-a : profil de partie complète `complet/1` (NBL-D268 à NBL-D281, `docs/archives/partie-complete.md`).

Profil et admission des sept classes, registres réunis, branches rendues cumulatives (projection du rapport, point de
reprise, cargaisons), classement des codes de levée, matrice des profils et échantillon du générateur
(`tests/partie_complete_mesure.py`).
"""
from collections import Counter
import contextlib
from dataclasses import replace
import gc
import inspect
import io
from pathlib import Path
import random
import tempfile
import unittest

import nebula.coloniser as C
from nebula.coloniser import (
    COMPLETE_PROFILE, Action, ConvertCargo, Order, RobotCargo, UnsupportedScenario, _check_snapshot, action_supported,
    complete_supported, resolve_turn,
)
from nebula.exploration import MevaMinesLedger
from nebula.knowledge import IndustryWorldDetails, MevaWorldDetails, ROBOT_DETAILS
from nebula.local_pilot import provision_pilot

import partie_complete_matrice
import partie_complete_mesure as M
from test_turns import H

CHAIN_HEADS = ("alliances_supported", "missionary_world_fire_supported", "robotron_world_fire_supported",
               "explorer_meva_mines_supported")


def predicates():
    return {name: f for name, f in vars(C).items()
            if name.endswith("_supported") and callable(f) and list(inspect.signature(f).parameters) == ["profile"]}


def existing_profiles():
    return [v for n, v in vars(C).items() if n.endswith("_PROFILE") and isinstance(v, C.Profile)
            and not C.complete_supported(v)] + [C.Profile()]


def start(seed=11, classes=M.CLASSES):
    """Départ réel du générateur : galaxie, dossier gelé, instantané `complet/1` et rapports du tour zéro."""
    return M.make_start(random.Random(seed), seed, classes)


def tearDownModule():
    gc.collect()


class ProfileTests(unittest.TestCase):
    """NBL-D268, NBL-D277 : `complete_supported` en tête des quatre chaînes, et dans `complet/1` seul."""

    def test_complete_only_in_its_profile(self):
        self.assertEqual(COMPLETE_PROFILE.slice, "complet/1")
        self.assertTrue(complete_supported(COMPLETE_PROFILE))
        for profile in existing_profiles():
            self.assertFalse(complete_supported(profile), profile.slice)

    def test_every_predicate_and_action_true(self):
        for name, f in predicates().items():
            self.assertTrue(f(COMPLETE_PROFILE), name)
        for action in Action:
            self.assertTrue(action_supported(COMPLETE_PROFILE, action), action)
        self.assertIs(C._combat_player_type(COMPLETE_PROFILE), C.ObservationResearchPlayer)
        self.assertEqual(C._blockade_rules(COMPLETE_PROFILE), COMPLETE_PROFILE)

    def test_chain_heads_read_complete(self):
        for head in CHAIN_HEADS:
            self.assertIn("complete_supported(profile)", inspect.getsource(getattr(C, head)), head)

    def test_native_rules(self):
        # PC3 (NBL-D270) : D13 natif, règles complètes du combat et de la capture, terminal.
        for name in ("local_mining_workforce_supported", "mining_workforce_supported", "combat_chains_supported",
                     "concentrated_fire_supported", "fleet_destruction_supported", "mixed_protection_fire_supported",
                     "empty_fleet_capture_supported", "neutral_protected_envelopes_supported",
                     "neutral_mines_supported", "crossed_routes_supported", "terminal_turn_supported",
                     "robotron_combat_supported"):
            self.assertTrue(getattr(C, name)(COMPLETE_PROFILE), name)

    def test_matrix_rows(self):
        rows = partie_complete_matrice.matrix()
        self.assertIn("COMPLETE_PROFILE", rows)
        self.assertTrue(all(v is True for k, v in rows["COMPLETE_PROFILE"].items()
                            if k not in ("slice", "_combat_player_type", "_blockade_rules")))
        self.assertTrue(all(row["complete_supported"] is False for name, row in rows.items()
                            if name not in ("COMPLETE_PROFILE", "CRUEL_PROFILE")))

    def test_matrix_compare(self):
        same = {"P": {"slice": "a", "x_supported": True}}
        grown = {"P": {"slice": "a", "x_supported": True, "y_supported": False}, "Q": {"slice": "q"}}
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(partie_complete_matrice.compare(same, grown))
            self.assertFalse(partie_complete_matrice.compare(same, {"P": {"slice": "a", "x_supported": False}}))
            self.assertFalse(partie_complete_matrice.compare(same, {"P": {"slice": "a", "x_supported": True,
                                                                         "y_supported": True}}))


class AdmissionTests(unittest.TestCase):
    """NBL-D277 : les sept classes admises, tous les registres amorcés, tour final admis."""

    def test_seven_classes_and_registers(self):
        state, reports, bindings = start()
        roles = Counter(p.role for p in state.players)
        self.assertEqual(set(roles), set(M.CLASSES))
        self.assertTrue(7 <= len(state.players) <= 10)
        for field in ("plunder_grants", "mp_loading_grants", "treasures", "exploration", "converts", "jihad",
                      "robots", "bombs", "population_cargo", "population_loading_grants",
                      "population_unloading_grants", "convert_cargo", "robot_cargo", "alliance_grants"):
            self.assertIsNotNone(getattr(state, field), field)
        self.assertIs(type(state.exploration), MevaMinesLedger)
        self.assertEqual(state.treasures, ())
        _check_snapshot(state)
        _check_snapshot(replace(state, turn=state.final_turn))
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            _check_snapshot(replace(state, turn=state.final_turn + 1))

    def test_provision_pilot(self):
        rng = random.Random(3)
        roles = M.draw_roles(rng)
        from galaxie_simple import generate_galaxy
        from nebula.galaxy import GalaxySpec
        from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
        from nebula.turns import Mode
        n = len(roles)
        for attempt in range(80):
            try:
                draft = generate_galaxy(GalaxySpec(10, 9, 40 + 7 * (n - 7) + 4, n, density=0), 300 + attempt)
                break
            except Exception:
                continue
        ids = [f"J{i}" for i in range(n)]
        settings = StartSettings("pc-pilote", Resources(20, 30, 5, 20, 0), Resources(0, 10, 0, 5, 0),
                                 duration_min=40, duration_max=40, mode=Mode.AUTOMATED)
        entries = tuple(ChosenEntry("c-" + i, (EntryChoice(r, i, 40),), 0) for i, r in zip(ids, roles))
        dossier = freeze_start(draft, settings, entries, tuple(zip(ids, draft.starts)))
        with tempfile.TemporaryDirectory() as folder:
            with provision_pilot(Path(folder) / "complet.sqlite3", dossier, COMPLETE_PROFILE, H, "c1",
                                 clock=lambda: H) as game:
                report = game.report("c-J0")
                self.assertEqual(report.knowledge.turn, 0)
                self.assertIsNotNone(report.known_names)
            del game
            gc.collect()


class CumulativeBranchTests(unittest.TestCase):
    """NBL-D278 à NBL-D280 : branches qui supposaient une seule chaîne, rendues cumulatives dans `complet/1`."""

    def game(self, seed=11):
        state, reports, bindings = start(seed)
        return M.Game(state, reports, bindings)

    def test_report_projection_after_a_turn(self):
        # NBL-D278 : l'indicateur E n'a de format que sur les détails de base ; le propriétaire voit ses détails
        # industriels, et un monde robotisé ses robots.
        g = self.game()
        err, info = g.advance(7)
        self.assertIsNone(err)
        self.assertTrue(info[0])
        for p in g.state.players:
            k = g.report(p.id).knowledge
            for w in k.worlds:
                d = w.details
                if d is None or w.seen_turn != k.turn:
                    continue
                if d.owner == p.id and not isinstance(d, ROBOT_DETAILS):
                    self.assertIsInstance(d, IndustryWorldDetails)
                    self.assertNotIsInstance(d, MevaWorldDetails)
                elif isinstance(d, MevaWorldDetails):
                    self.assertEqual(type(d), MevaWorldDetails)

    def robot_scene(self):
        """Un Robotron dont le départ est robotisé, avec une flotte en orbite (graines parcourues)."""
        for seed in range(1, 60):
            state, reports, bindings = start(seed)
            for w in state.worlds:
                if w.id in state.robots and w.population > 3:
                    fleet = next((f for f in state.fleets if f.owner == w.owner and f.world == w.id and f.vc), None)
                    if fleet is not None:
                        return state, fleet, w
        self.fail("aucune scène")

    def test_robot_load_and_unload_follow_r8(self):
        # NBL-D280 : « C x R » suit R8 (et non la règle du Missionnaire, qui en faisait un « C x P »).
        state, fleet, world = self.robot_scene()
        order = Order("r1", fleet.owner, Action.LOAD_ROBOTS, fleet.id, None, 2)
        result = resolve_turn(state, M.frozen(state, (order,)), M.rm.seeded_draws(5))
        loads = [e for e in result.events if e.subject == fleet.id and e.phase == "13"]
        self.assertEqual([e.kind for e in loads], ["chargement_robots"])
        self.assertTrue(1 <= loads[0].amount <= 2)
        self.assertEqual(dict((c.fleet, c.count) for c in result.robot_cargo), {fleet.id: loads[0].amount})
        self.assertEqual(result.population_cargo, ())
        after = M.nxt(state, result)
        unload = Order("r2", fleet.owner, Action.UNLOAD_ROBOTS, fleet.id, None, 1)
        again = resolve_turn(after, M.frozen(after, (unload,)), M.rm.seeded_draws(6))
        self.assertEqual([e.kind for e in again.events if e.subject == fleet.id and e.phase == "5"],
                         ["dechargement_robots"])

    def test_population_load_on_robotized_world_refused(self):
        # NBL-D280 : un monde robotisé n'a pas de non-convertis (refus motivé, comme R8).
        state, fleet, world = self.robot_scene()
        order = Order("n1", fleet.owner, Action.LOAD_POPULATION, fleet.id, None, 2)
        result = resolve_turn(state, M.frozen(state, (order,)), M.rm.seeded_draws(5))
        self.assertEqual([o.reason for o in result.outcomes if o.id == "n1"], ["aucun_non_converti_sur_monde_robotise"])
        self.assertEqual(result.population_cargo, ())

    def test_mixed_cargo_loss(self):
        # NBL-D342 (PC13) : partage aux plus forts restes entre non-convertis, convertis et robots.
        self.assertEqual([C.split_mixed_loss(k, (1, 3, 2)) for k in range(7)],
                         [(0, 0, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 2, 1), (1, 2, 2), (1, 3, 2)])
        self.assertEqual([C.split_mixed_loss(k, (2, 2, 2)) for k in (1, 2)], [(1, 0, 0), (1, 1, 0)])
        state, fleet, world = self.robot_scene()
        roles = {p.id: p.role for p in state.players}
        missionary = next(p for p, r in roles.items() if r == "missionnaire")
        shooter = next(p for p, r in roles.items() if r == "empereur")
        mf = next(f for f in state.fleets if f.owner == missionary)
        sf = next(f for f in state.fleets if f.owner == shooter)
        fleets = tuple(replace(f, vc=1, vt=0, cargo_mp=0, world=world.id) if f.id == mf.id
                       else replace(f, vc=30, world=world.id, peaceful=False) if f.id == sf.id else f
                       for f in state.fleets)
        fleets = tuple(replace(f, vt=3) if f.id == mf.id else f for f in fleets)
        scene = replace(state, fleets=fleets, convert_cargo=(ConvertCargo(mf.id, missionary, 1),),
                        robot_cargo=(RobotCargo(mf.id, 1),))
        _check_snapshot(scene)
        fire = Order("t1", shooter, Action.FIRE, sf.id, mf.id)
        result = resolve_turn(scene, M.frozen(scene, (fire,)), M.rm.seeded_draws(5))
        # Flotte détruite avec sa cargaison : 1 converti tué, 1 robot détruit, aucun martyr (NBL-D354).
        self.assertEqual((result.convert_cargo, result.robot_cargo), ((), ()))
        found = {e.kind: e.amount for e in result.events}
        self.assertEqual((found["perte_c_combat"], found["perte_r_combat"], found["populations_detruites_en_cargaison"]),
                         (1, 1, 1))
        self.assertNotIn("martyrs_en_cargaison", found)


class CodeTableTests(unittest.TestCase):
    """Bloc 4 : chaque code `UnsupportedScenario` du moteur est classé dans `docs/archives/partie-complete.md` § 5.8."""

    def test_every_code_classified(self):
        import ast
        import re
        root = Path(__file__).resolve().parents[1] / "src" / "nebula"
        consts, codes = {}, set()
        trees = [ast.parse(path.read_text(encoding="utf-8")) for path in sorted(root.glob("*.py"))]
        for tree in trees:
            for node in tree.body:
                if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                        and isinstance(node.value.value, str):
                    consts.update({t.id: node.value.value for t in node.targets if isinstance(t, ast.Name)})
        pattern = re.compile(r"^[a-z][a-z0-9_]*_[a-z0-9_]*$")
        for tree in trees:
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                f = node.func
                name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
                if (name == "UnsupportedScenario" or name.endswith("OutsideSlice")) and node.args:
                    for sub in ast.walk(node.args[0]):
                        value = (sub.value.rstrip(":") if isinstance(sub, ast.Constant) and isinstance(sub.value, str)
                                 else consts.get(sub.id) if isinstance(sub, ast.Name) else None)
                        if value and pattern.match(value):
                            codes.add(value)
        self.assertGreaterEqual(len(codes), 130)
        # L'inverse n'est pas vérifié : le tableau est une archive, qui cite aussi des codes retirés depuis.
        self.assertEqual(sorted(codes - set(M.CATEGORIES)), [])
        self.assertEqual(set(M.CATEGORIES.values()),
                         {"structurel", "interaction S2", "interaction S3", "information cachée"})


class GeneratorSampleTests(unittest.TestCase):
    """Échantillon du générateur (§ 5.7) : rejeu identique, reprises exactes, aucune fuite, levées classées."""

    def test_sample(self):
        from collections import Counter as Tally
        M.RESTORE = Tally()
        M.VERIFY.clear()
        try:
            out = M.play(41, 2, 3, 2)
            restore = dict(M.RESTORE)
        finally:
            M.RESTORE = None
        stats = out["stats"]
        self.assertEqual(stats["parties"], 2)
        self.assertGreater(stats["rejeu_identique"], 0)
        self.assertEqual(stats["REJEU_DIFFERENT"], 0)
        self.assertEqual(stats["FUITE"], 0)
        self.assertEqual([k for k in restore if k.startswith("REPRISE_")], [])
        # Lot S2 (NBL-D331) : chaque tour repris, puis chaque partie complète rouverte de SQLite, conformes au rejeu.
        self.assertEqual(M.VERIFY["tour:conforme"], restore["reprise_ok"])
        self.assertEqual(set(M.VERIFY), {"tour:conforme", "partie:conforme", "partie:non_resolu", "fichier_inchange"})
        for (label, _, code) in out["alone"]:
            self.assertNotEqual(M.category(code), "non classé", code)


if __name__ == "__main__":
    unittest.main()
