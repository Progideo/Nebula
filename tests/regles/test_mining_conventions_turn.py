"""Une capture de mine interrompue par une panne d'écriture ne laisse aucune trace."""

from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.durable import DurableGame
from nebula.partie.order_review.review import validate
from nebula.partie.publication import PlayerAccessDenied, PublicationError
from nebula.partie.turn_records import Mode
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import MiningWorld
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_observation_research_turn import A_REPORT, B_REPORT, STATE as BASE, prior_view
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import MEMBERS, record
from tests.regles.test_route_turn import finish, no_draw


STATE = change(replace(BASE, profile=COMPLETE_PROFILE), "N", population=4, cap=8, mining_capacity=3, mp=9)
MIGRATE = Order("émigrer-vers-mine", "A", Action.EMIGRATE, "A0", "N", amount=1)
WAR = Order("en-guerre", "A", Action.SET_WAR, "FA")
MOVE = Order("arriver", "A", Action.MOVE, "FA", "B0")


def run(*orders, state=STATE, draw=no_draw):
    return finish(state, orders, draw)


def mine_at(state, ident, *, possession, **changes):
    w = record(state.worlds, ident)
    mine = MiningWorld(**{**asdict(w), **changes}, possession_turns=possession)
    return avec(state, worlds=tuple(mine if w.id == ident else w for w in state.worlds))


class MiningConventionsTurnTests(unittest.TestCase):


    def test_sqlite_failure_after_tentative_mine_capture_remains_atomic(self):
        # Depuis NBL-D89, `mines-conventions/1` résout l'émigration de la mine A0 (NBL-D13), et depuis NBL-D106
        # `capture-ordinaire/1` aussi : le refus après la prise provisoire de N est celui du moteur antérieur à P5
        # (`before_p5`), qui refusait la prise sans NBL-D09.
        source = replace(mine_at(STATE, "A0", possession=4, population=6, cap=6, industries=1, mp=5,
                                 mining_capacity=5), profile=COMPLETE_PROFILE)
        prior = prior_view(A_REPORT, source, "empereur")
        self.assertTrue(validate(prior, COMPLETE_PROFILE, (MIGRATE,)).accepted)
        now = H - TICK
        clock = lambda: now
        reports = (rapport(prior), rapport(B_REPORT))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "garde-mine.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(source, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (MIGRATE,)).receipt)
                now = H
                frozen = db.close(4)
                db.prepare_draws(4, {(STATE.game, 4, "mise_au_point", "croissance", "A0", 0): (10, 9)})
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.close(4), frozen)
                self.assertEqual(db.report("compte-A"), reports[0])
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
                with self.assertRaises(PublicationError):
                    db.publish(4)
