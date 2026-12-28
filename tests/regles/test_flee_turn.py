from dataclasses import asdict, replace
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import capture_replay, replay
from nebula.partie.durable import DurableGame
from nebula.partie.known_fleets import DetailedFleet, TotalFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel
from nebula.partie.turn_records import Mode
from nebula.regles.duel import NavalForce, resolve_exchange
from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order, RouteOrder
from nebula.regles.state import Fleet, ObservationResearchPlayer, World
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_combat_tour import A, B, FIRE_A, FIRE_B, STATE as DUEL_STATE, resolve
from tests.regles.test_research_turn import MEMBERS, record


STATE = avec(
    DUEL_STATE, profile=COMPLETE_PROFILE,
    players=tuple(ObservationResearchPlayer(**asdict(p)) for p in DUEL_STATE.players),
    worlds=(*tuple(replace(w, links=(*w.links, "B0")) if w.id == "N" else w for w in DUEL_STATE.worlds),
            World("B0", ("N",), (9, 9), "B", 10, 10, 0, 0, 0, 0)),
)
MOVE = Order("a-fuite", "B", Action.MOVE, "FB", "B0")
A_VIEW = avec(A, worlds=tuple(replace(w, links=(*w.links, "B0")) if w.id == "N" else w
                                 for w in A.worlds) + (WorldIntel("B0"),))
B_VIEW = avec(B, worlds=tuple(replace(w, links=(*w.links, "B0")) if w.id == "N" else w
                                 for w in B.worlds) +
                           (WorldIntel("B0", 3, ("N",), (9, 9), WorldDetails("B", 10, 10, 0, 0, 0, 0, 0)),))


def run(*orders, state=STATE):
    return resolve(orders, state=state)


class FleeTurnTests(unittest.TestCase):

    def test_exact_defence_and_overloaded_cargo_keep_the_attested_calculation(self):
        a = NavalForce(18, 0, 0, 67, 90, 1)
        b = NavalForce(4, 13, 12, 55, 100, 2)
        waiting = resolve_exchange(a, b, b_fires=False)
        flight = resolve_exchange(a, b, b_fires=False, b_flees=True)
        self.assertEqual((waiting.at_b.hit, waiting.at_b.defence), (13, Fraction(917, 850)))
        self.assertEqual((flight.at_b.hit, flight.at_b.defence), (13, Fraction(917, 1700)))
        # Avec 29 MP de départ, 10 pertes laissent 7 VT et une capacité de 14.
        loaded = avec(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], cargo_mp=29)))
        r = run(FIRE_A, MOVE, state=loaded)
        self.assertEqual(record(r.final.fleets, "FB"), Fleet("FB", "B", "B0", 0, 7, 14))
        self.assertEqual(next(e.amount for e in r.events if e.kind == "perte_mp_combat"), 15)

    def test_older_profiles_still_reject_and_unchanged_duels_agree(self):
        baseline = run(FIRE_A, FIRE_B)
        self.assertEqual(record(baseline.final.fleets, "FA").vc, 11)
        self.assertEqual(record(baseline.final.fleets, "FB").vt, 2)
        for profile in (COMPLETE_PROFILE, COMPLETE_PROFILE):
            older = replace(STATE, profile=profile)
            # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
            run(FIRE_A, MOVE, state=older)
            self.assertEqual(run(FIRE_A, FIRE_B, state=older).final, baseline.final)

    def test_disputed_routes_concentrated_attacks_chains_and_destroyed_fugitives_stay_guarded(self):
        with self.assertRaisesRegex(InvalidTurn, "ordres_exclusifs"):
            run(FIRE_A, FIRE_B, MOVE)
        with self.assertRaisesRegex(UnsupportedScenario, "deplacement_hors_saut_direct"):
            run(FIRE_A, replace(MOVE, target="N"))
        route = RouteOrder("a-fuite", "B", Action.ROUTE, "FB", path=("B0", "N"))
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE_A, route)
        tiny = avec(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], vc=1, vt=0, cargo_mp=0)))
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE_A, MOVE, state=tiny)
        extra = avec(STATE, fleets=(*STATE.fleets, Fleet("FA2", "A", "N", 3, 0, 0),
                                      Fleet("FB2", "B", "N", 3, 0, 0)))
        concentrated = Order("tir-double", "A", Action.FIRE, "FA2", "FB")
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE_A, MOVE, concentrated, state=extra)
        chain = Order("tir-chaine", "B", Action.FIRE, "FB2", "FA")
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE_A, MOVE, chain, state=extra)

    def test_disjoint_combat_and_attested_capture_at_a_fugitives_destination(self):
        state = avec(STATE,
                        worlds=tuple(replace(w, owner="A") if w.id == "B0" else w for w in STATE.worlds),
                        fleets=(STATE.fleets[0], replace(STATE.fleets[1], peaceful=False),
                                Fleet("FA2", "A", "A0", 10, 0, 0), Fleet("FB2", "B", "A0", 10, 0, 0)))
        shot_a = Order("autre-tir-a", "A", Action.FIRE, "FA2", "FB2")
        shot_b = Order("autre-tir-b", "B", Action.FIRE, "FB2", "FA2")
        orders = (shot_a, FIRE_A, shot_b, MOVE)
        result = run(*orders, state=state)
        self.assertEqual(result, run(*reversed(orders), state=state))
        self.assertEqual(record(result.final.fleets, "FB"), Fleet("FB", "B", "B0", 0, 9, 12, False))
        self.assertEqual(record(result.final.fleets, "FA2").vc, 4)
        self.assertEqual(record(result.final.fleets, "FB2").vc, 3)
        self.assertEqual(record(result.phase("14").worlds, "B0").owner, "A")
        self.assertEqual(record(result.phase("capture").worlds, "B0").owner, "B")


    def test_flight_dossier_replays_after_sqlite_reopen(self):
        now = H - TICK
        clock = lambda: now
        reports = (rapport(A_VIEW, (DetailedFleet("FB", "B", "N", 4, 13),)),
                   rapport(B_VIEW, (TotalFleet("FA", "A", "N", 18),)))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "fuite.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (FIRE_A,)).receipt)
                self.assertIsNotNone(db.submit("compte-B", 4, (MOVE,)).receipt)
                now = H
                db.close(4)
                db.prepare_seed(4, "89" * 32)
                db.resolve(4)
                self.assertEqual(db.report("compte-B"), reports[1])
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("compte-B", 3), reports[1])
                self.assertEqual(record(db.report("compte-B").knowledge.own_fleets, "FB").world, "B0")
                payload = capture_replay(db, 4)
                resolved = db._read()[0]._publication._resolved[4].result
            path.unlink()
            self.assertEqual(replay(payload), resolved)
