"""T09z-c : ordre MEVA de l'Explorateur dans un profil résolu.

R02 § VI.6 p. 32, § VI.6.2 pp. 33–35, § III.1.5 p. 7, § VIII.1 p. 47 ;
NBL-D05, D31, D35.
"""

from dataclasses import replace
import json
import unittest

from nebula.partie.checkpoint_format import encode_record, read_value
from nebula.regles.exploration import ExplorerLedgerEntry, MevaMinesLedger, StartPotential
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, Snapshot, World
from tests.aides.parties import etat, resoudre


def world(ident, links, owner=None, *, population=10, cap=10):
    return World(ident, links, (1, 2), owner, population, cap, 0, 0, 0, 0)


# A et C sont Explorateurs, B est Empereur. Toutes les flottes sont en W1.
WORLDS = (
    world("A0", ("W1",), "A"), world("W1", ("A0", "B0")), world("B0", ("W1",), "B"),
)
LEDGER = MevaMinesLedger(
    (ExplorerLedgerEntry("A", ("A0", "B0", "W1"), ("A0", "W1")),
     ExplorerLedgerEntry("C", ("A0", "B0", "W1"), ())),
    (("A0", 0), ("B0", 0), ("W1", 0)),
    (StartPotential("A0", "A", 0), StartPotential("B0", "B", 0)),
)
STATE = etat(
    "meva", 4, "t09z-c", COMPLETE_PROFILE, 12,
    (ObservationResearchPlayer("A", "explorateur", 1, 1, 3, 1), ObservationResearchPlayer("B", "empereur", 0, 1, 3, 1),
     ObservationResearchPlayer("C", "explorateur", 1, 1, 3, 1)),
    WORLDS,
    (Fleet("FA", "A", "W1", 3, 0, 0), Fleet("FB", "B", "W1", 2, 0, 0), Fleet("FC", "C", "W1", 2, 0, 0)),
    exploration=LEDGER,
)
GROWTH_W1 = ("meva", 4, "mise_au_point", "croissance_meva", "W1", 0)


def meva(ident, player, fleet, vc, effect="P"):
    return Order(ident, player, Action.MEVA, fleet, effect, vc)


def finish(*orders, state=STATE, draws=None):
    draws = {} if draws is None else draws

    def source(key, bound):
        return draws[key]
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), source)


def motives(result, player):
    return dict(result.score(player).motives)


def final_world(result, ident):
    return next(w for w in result.final.worlds if w.id == ident)


class ExplorerMevaTurnTests(unittest.TestCase):

    def test_checkpoint_keeps_the_ledger_type(self):
        result = finish(meva("m", "A", "FA", 2), draws={GROWTH_W1: 19})
        for value, kind in ((result, type(result)), (STATE, Snapshot)):
            payload = json.loads(json.dumps(value, default=encode_record))
            self.assertEqual(read_value(kind, payload), value)
        old = replace(STATE, profile=COMPLETE_PROFILE,
                      exploration=MevaMinesLedger(LEDGER.explorers, LEDGER.counts, LEDGER.starts))
        decoded = read_value(Snapshot, json.loads(json.dumps(old, default=encode_record)))
        self.assertIs(type(decoded.exploration), MevaMinesLedger)

    def test_private_report_labels_the_meva_motive(self):
        from nebula.ecrans.report_html import _report
        from nebula.partie.knowledge import Knowledge
        from nebula.partie.known_fleets import OwnFleet
        from nebula.partie.known_worlds import WorldIntel
        from nebula.partie.projection import project_report
        from nebula.partie.publication import PublishedReport
        prior = Knowledge(STATE.game, "A", 3, 3, (WorldIntel("W1", 3, ("A0", "B0")),), (OwnFleet("FA", "W1", 3, 0, 0),))
        report = PublishedReport._from_candidate(project_report(finish(meva("m", "A", "FA", 2),
                                                                       draws={GROWTH_W1: 19}), prior))
        self.assertIn("Mises en valeur · +40", _report(report, lambda ident: "#" + ident))

    def test_replay_and_input_order_give_the_same_result(self):
        state = replace(STATE, exploration=replace(LEDGER, counts=(("A0", 0), ("B0", 0), ("W1", 7))))
        orders = (meva("a", "A", "FA", 2), meva("c", "C", "FC", 1))
        draws = {GROWTH_W1: 3}
        self.assertEqual(finish(*orders, state=state, draws=draws),
                         finish(*reversed(orders), state=state, draws=draws))


if __name__ == "__main__":
    unittest.main()
