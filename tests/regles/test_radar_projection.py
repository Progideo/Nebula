"""Ce que le radar montre d'un monde éloigné."""

import unittest
from dataclasses import replace

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet, OwnFleet, TotalFleet
from nebula.partie.known_worlds import BlackHoleIntel, WorldDetails, WorldIntel
from nebula.partie.projection import project_report
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import avec, etat, resoudre


def world(ident, links, pos, owner=None, *, hole=False):
    population = 10 if owner else 0
    return World(ident, links, pos, owner, population, population, 0, 0, 0, 0,
                 kind="trou_noir" if hole else "ordinaire")


STATE = etat(
    "radar", 4, "r02-rad", COMPLETE_PROFILE, 12,
    (ObservationResearchPlayer("A", "empereur", 1, 1, 3, 1), ObservationResearchPlayer("B", "antiquaire", 0, 3, 3, 1)),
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
    return avec(state, worlds=tuple(replace(w, **values) if w.id == ident else w for w in state.worlds))


def at_radar(level, *, state=STATE, actor="A"):
    return avec(state, players=tuple(replace(p, rad=level) if p.id == actor else p for p in state.players))


def finish(*orders, state=STATE):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), no_draw)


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
        memory = avec(A, worlds=(A.worlds[0], old_n, old_s, old_t, WorldIntel("H")))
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


    def test_regular_probe_can_localize_but_does_not_create_contact_or_change_ali(self):
        away = avec(STATE, fleets=tuple(replace(f, world="A0") if f.id == "FA" else
                                           replace(f, world="N") if f.id == "FB" else f for f in STATE.fleets))
        result = finish(replace(PROBE, target="N"), state=at_radar(2, state=away))
        own_report = project_report(result, A)
        other_report = project_report(result, B)
        self.assertEqual(report_worlds(result)["N"].coordinates, (1, 2))
        self.assertEqual(own_report.foreign_fleets[0], DetailedFleet("FB", "B", "N", 2, 1))
        self.assertEqual(own_report.knowledge.encounters, ())
        self.assertEqual(other_report.knowledge.encounters, ())

        together = avec(away, fleets=tuple(replace(f, world="N") if f.id == "FA" else f
                                              for f in away.fleets))
        both_at_end = finish(state=at_radar(3, state=together))
        b = project_report(both_at_end, B)
        self.assertEqual(b.foreign_fleets, (TotalFleet("FA", "A", "N", 2),))
        self.assertEqual(b.knowledge.encounters, ("A",))
        self.assertEqual(project_report(both_at_end, A).knowledge.encounters, ("B",))


if __name__ == "__main__":
    unittest.main()
