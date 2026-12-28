import unittest
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from nebula import _checkpoint
from nebula.coloniser import (
    RADAR_PROFILE, WORLD_TRANSFERS_PROFILE, Action, CombatPlayer, Fleet, FrozenOrders,
    Order, Snapshot, UnsupportedScenario, World, resolve_turn,
)
from nebula.durable import DurableGame
from galaxie_simple import generate_galaxy
from nebula.galaxy import GalaxySpec
from nebula.knowledge import (
    BlackHoleIntel, DetailedFleet, Knowledge, OwnFleet, TotalFleet, WorldDetails, WorldIntel, preview, project_report,
)
from nebula.local_pilot import provision_pilot
from nebula.publication import PublishedReport
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.turns import GameTurns, Mode
from test_turns import H, TICK


def world(ident, links, pos, owner=None, *, hole=False):
    population = 10 if owner else 0
    return World(ident, links, pos, owner, population, population, 0, 0, 0, 0,
                 kind="trou_noir" if hole else "ordinaire")


STATE = Snapshot(
    "radar", 4, "r02-rad", RADAR_PROFILE, 12,
    (CombatPlayer("A", "empereur", 1, 1, 3, 1), CombatPlayer("B", "antiquaire", 0, 3, 3, 1)),
    (world("A0", ("N", "H"), (0, 0), "A"), world("N", ("A0", "B0", "S"), (1, 2)),
     world("B0", ("N", "T"), (9, 9), "B"), world("H", ("A0", "X"), (3, 7), hole=True),
     world("S", ("N", "X"), (2, 3)), world("X", ("H", "S"), (4, 5)), world("T", ("B0",), (10, 9))),
    (Fleet("FA", "A", "N", 2, 0, 0), Fleet("SONDE", "A", "A0", 2, 0, 0), Fleet("FB", "B", "B0", 2, 1, 2)),
)
A = Knowledge(STATE.game, "A", 3, 3,
              (WorldIntel("A0", 3, ("H", "N")), WorldIntel("N", 3, ("A0", "B0", "S")),
               WorldIntel("B0"), WorldIntel("S"), WorldIntel("H")),
              (OwnFleet("FA", "N", 2, 0, 0), OwnFleet("SONDE", "A0", 2, 0, 0)))
B = Knowledge(STATE.game, "B", 3, 3, (WorldIntel("B0", 3, ("N", "T")), WorldIntel("N"), WorldIntel("T")),
              (OwnFleet("FB", "B0", 2, 1, 2),))
PROBE = Order("sonde-privee", "A", Action.PROBE_VC, "SONDE", "H")


def no_draw(*_):
    raise AssertionError("pas de tirage dans cet état")


def change(state, ident, **values):
    return replace(state, worlds=tuple(replace(w, **values) if w.id == ident else w for w in state.worlds))


def at_radar(level, *, state=STATE, actor="A"):
    return replace(state, players=tuple(replace(p, rad=level) if p.id == actor else p for p in state.players))


def finish(*orders, state=STATE):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), no_draw)


def report_worlds(result, prior=A):
    return {w.id: w for w in project_report(result, prior).knowledge.worlds}


class RadarTests(unittest.TestCase):
    def test_exact_positions_differ_by_radar_but_other_fields_match(self):
        expected = (set(), {"A0"}, {"A0", "N"}, {"A0", "N", "S", "B0", "H"})
        baseline = None
        for level, locations in enumerate(expected):
            with self.subTest(level=level):
                result = finish(state=at_radar(level))
                a, b = report_worlds(result), report_worlds(result, B)
                self.assertEqual({ident for ident, w in a.items() if w.coordinates is not None}, locations)
                self.assertEqual({ident for ident, w in b.items() if w.coordinates is not None}, {"B0", "N", "T"})
                self.assertIsNone(b["N"].seen_turn)
                self.assertEqual(b["N"].links, ())
                self.assertIsNone(b["N"].details)
                self.assertNotIn("T", a)
                self.assertNotIn("X", a)
                self.assertNotIn("A0", b)
                self.assertEqual(project_report(result, A).knowledge.encounters, ())
                self.assertEqual(project_report(result, B).knowledge.encounters, ())
                self.assertEqual(project_report(result, A).foreign_fleets, ())
                self.assertEqual(project_report(result, B).foreign_fleets, ())
                neutralized = {ident: replace(w, coordinates=None) for ident, w in a.items()}
                baseline = neutralized if baseline is None else baseline
                self.assertEqual(neutralized, baseline)
                if level >= 1:
                    self.assertEqual(a["A0"].coordinates, (0, 0))
                if level == 3:
                    self.assertEqual(a["B0"], WorldIntel("B0", coordinates=(9, 9)))
                    self.assertEqual(a["H"], WorldIntel("H", coordinates=(3, 7)))

    def test_radar_does_not_classify_hidden_black_hole_or_observe_its_links(self):
        rad3 = at_radar(3)
        alternate = change(rad3, "H", kind="ordinaire")
        self.assertEqual(project_report(finish(state=rad3), A), project_report(finish(state=alternate), A))
        for level in (0, 1, 2, 3):
            with self.subTest(level=level):
                state = at_radar(level)
                result = finish(PROBE, state=state)
                a, b = report_worlds(result), report_worlds(result, B)
                self.assertIs(type(a["H"]), BlackHoleIntel)
                self.assertEqual(a["H"], BlackHoleIntel("H", 4, coordinates=(3, 7) if level == 3 else None))
                self.assertNotIn("X", a)
                self.assertNotIn("H", b)
                self.assertEqual(project_report(result, B), project_report(finish(state=state), B))

    def test_memories_not_reobserved_by_signalling_this_turn_and_rad_zero_has_none(self):
        details = WorldDetails(None, 1, 9, 2, 3, 1, 1, 2)
        old_n = WorldIntel("N", 2, ("A0", "B0", "S"), (31, 32), details)
        old_s = WorldIntel("S", 2, ("N", "X"), (21, 22), details)
        old_t = WorldIntel("T", 1, ("B0",), (14, 15), details)
        memory = replace(A, worlds=(A.worlds[0], old_n, old_s, old_t, WorldIntel("H")))
        state = change(change(STATE, "T", coordinates=(456, 7)), "S", coordinates=(99, 1))
        rad1 = report_worlds(finish(state=at_radar(1, state=state)), memory)
        self.assertEqual(rad1["N"].coordinates, (31, 32))  # Droit ancien, pas de coordonnée réelle rafraîchie au RAD 1.
        self.assertEqual(rad1["N"].seen_turn, 4)
        self.assertEqual(rad1["S"], old_s)
        self.assertEqual(rad1["T"], old_t)
        rad3 = report_worlds(finish(state=at_radar(3, state=state)), memory)
        self.assertEqual(rad3["N"].coordinates, (1, 2))
        self.assertEqual(rad3["S"], replace(old_s, coordinates=(99, 1)))
        self.assertEqual(rad3["T"], old_t)
        self.assertNotIn("X", rad3)  # On ne suit ni les souvenirs ni les localisations seules.
        rad0 = report_worlds(finish(state=at_radar(0, state=state)), memory)
        self.assertTrue(all(w.coordinates is None for w in rad0.values()))
        self.assertEqual(rad0["T"], replace(old_t, coordinates=None))

    def test_hidden_stock_fleet_and_secondary_coordinates_do_not_change_preview(self):
        rad3 = at_radar(3)
        secret = change(change(change(rad3, "B0", mp=1732), "X", coordinates=(908, 703)), "T", coordinates=(91, 1))
        hidden = replace(secret, fleets=tuple(replace(f, cargo_mp=1) if f.id == "FB" else f for f in secret.fleets))
        before, after = (PublishedReport._from_candidate(project_report(finish(state=state), A))
                         for state in (rad3, hidden))
        self.assertEqual(before, after)
        move = Order("trajet-connu", "A", Action.MOVE, "FA", "B0")
        one, two = (preview(report.knowledge, RADAR_PROFILE, (move,), foreign_fleets=report.foreign_fleets)
                    for report in (before, after))
        self.assertTrue(one.review.accepted)
        self.assertEqual(one, two)
        unexplored = replace(move, target="X")
        self.assertFalse(preview(before.knowledge, RADAR_PROFILE, (unexplored,)).review.accepted)

    def test_regular_probe_can_localize_but_does_not_create_contact_or_change_ali(self):
        away = replace(STATE, fleets=tuple(replace(f, world="A0") if f.id == "FA" else
                                           replace(f, world="N") if f.id == "FB" else f for f in STATE.fleets))
        result = finish(replace(PROBE, target="N"), state=at_radar(2, state=away))
        own_report = project_report(result, A)
        other_report = project_report(result, B)
        self.assertEqual(report_worlds(result)["N"].coordinates, (1, 2))
        self.assertEqual(own_report.foreign_fleets[0], DetailedFleet("FB", "B", "N", 2, 1))
        self.assertEqual(own_report.knowledge.encounters, ())
        self.assertEqual(other_report.knowledge.encounters, ())

        together = replace(away, fleets=tuple(replace(f, world="N") if f.id == "FA" else f
                                              for f in away.fleets))
        both_at_end = finish(state=at_radar(3, state=together))
        b = project_report(both_at_end, B)
        self.assertEqual(b.foreign_fleets, (TotalFleet("FA", "A", "N", 2),))
        self.assertEqual(b.knowledge.encounters, ("A",))
        self.assertEqual(project_report(both_at_end, A).knowledge.encounters, ("B",))

    def test_old_profile_level_one_and_new_profile_does_not_unlock_classes_or_ali(self):
        old = at_radar(1, state=replace(STATE, profile=WORLD_TRANSFERS_PROFILE), actor="B")
        self.assertEqual(report_worlds(finish(state=old)), report_worlds(finish()))
        for level in (0, 2, 3):
            with self.assertRaisesRegex(UnsupportedScenario, "niveau_rad_ou_ali_hors_tranche"):
                finish(state=at_radar(level, state=old))
        with self.assertRaisesRegex(UnsupportedScenario, "niveau_rad_ou_ali_hors_tranche"):
            finish(state=at_radar(4))
        for changes, reason in (({"ali": 2}, "niveau_rad_ou_ali_hors_tranche"),
                                ({"role": "explorateur"}, "classe_hors_tranche")):
            with self.assertRaisesRegex(UnsupportedScenario, reason):
                finish(state=replace(STATE, players=(replace(STATE.players[0], **changes), STATE.players[1])))

    def test_report_and_black_hole_roundtrip_sqlite_and_legacy_memento(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "radar.sqlite"
            with DurableGame.create(path, {"privA": "A", "privB": "B"},
                                    (PublishedReport(A), PublishedReport(B)), clock=clock, mode=Mode.AUTOMATED) as game:
                game.open(at_radar(3), H)
                self.assertIsNotNone(game.submit("privA", 4, (PROBE,)).receipt)
                now = H
                batch = game.close(4)
                game.prepare_seed(4, "42" * 32)
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), batch)
                game.resolve(4)
                game.publish(4)
            with DurableGame.reopen(path, clock=clock) as game:
                worlds = {w.id: w for w in game.report("privA").knowledge.worlds}
                self.assertEqual(worlds["H"], BlackHoleIntel("H", 4, coordinates=(3, 7)))
                self.assertNotIn("X", worlds)

        from test_coloniser_n import VIEW_A, VIEW_B
        from test_publication import ACCOUNT_A, MEMBERS, STATE as OLD, VIEW_C
        from test_turns import A_MOVE
        now = H - TICK
        old = GameTurns(MEMBERS, tuple(PublishedReport(v) for v in (VIEW_A, VIEW_B, VIEW_C)),
                        clock=clock, mode=Mode.AUTOMATED)
        old.open(OLD, H)
        self.assertIsNotNone(old.submit(ACCOUNT_A, 4, (A_MOVE,)).receipt)
        now = H
        self.assertEqual(old.close(4).reference.digest, "fcde310d1a8df771cbaf60a1f44850da15499bfc17223ba2439adaf7b161cb5a")
        payload = _checkpoint.capture(old, {})
        self.assertEqual(sha256(payload.encode()).hexdigest(), "f95451666960794fcfca86ade1bb65265e41233aa1568dfc5cd0a71213467810")
        reopened, plans = _checkpoint.restore(payload, clock)
        self.assertEqual(_checkpoint.capture(reopened, plans), payload)

    def test_single_view_has_same_radar_neighborhood_at_turn_zero_and_one(self):
        draft = generate_galaxy(GalaxySpec(10, 1, 10, 1, black_holes=1, density=0), 1229)
        config = StartSettings("radar-zero", Resources(5, 5, 2, 4, 0), Resources(0, 0, 0, 0, 0),
                               initial_rad=3, fleet_vc=1, duration_min=3, duration_max=3, mode=Mode.AUTOMATED)
        entry = ChosenEntry("privA", (EntryChoice("empereur", "A", 3),), 0)
        start = freeze_start(draft, config, (entry,), (("A", draft.starts[0]),))
        initial = start.report("privA").knowledge
        with TemporaryDirectory() as folder:
            path = Path(folder) / "depart.sqlite"
            with provision_pilot(path, start, RADAR_PROFILE, H, "r1", clock=lambda: H) as game:
                game.close(1)
                game.prepare_seed(1, "43" * 32)
                game.resolve(1)
                game.publish(1)
                published = game.report("privA").knowledge
        matching = lambda view: {w.id: (w.coordinates, w.links, w.details, type(w)) for w in view.worlds}
        self.assertEqual(matching(initial), matching(published))


if __name__ == "__main__":
    unittest.main()
