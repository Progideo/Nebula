"""Les découvertes de l'Explorateur et ses points dans un tour entier (R02 § VI.6 et VI.6.1 pp. 32–33 ; NBL-D30,
NBL-D32 à NBL-D34, NBL-D36)."""

from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.durable import DurableGame
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnFleet
from nebula.partie.known_worlds import WorldIntel
from nebula.partie.next_turn import next_snapshot
from nebula.partie.projection import project_report
from nebula.partie.publication import PublishedReport
from nebula.partie.turn_records import Mode, TurnFlowError
from nebula.regles.errors import InvalidTurn
from nebula.regles.exploration import ExplorerLedgerEntry, MevaMinesLedger, StartPotential
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import avec, etat, rapport, resoudre
from tests.partie.test_turns import H, TICK


def world(ident, links, owner=None, *, hole=False):
    population = 0 if hole else 10
    return World(ident, links, (1, 2), owner, population, population, 0, 0, 0, 0,
                 kind="trou_noir" if hole else "ordinaire")


# A et C sont Explorateurs, B est Empereur. H est un trou noir voisin de W1.
WORLDS = (
    world("A0", ("W1",), "A"), world("W1", ("A0", "H", "W2")), world("W2", ("B0", "W1")),
    world("B0", ("W2",), "B"), world("H", ("W1", "Y"), hole=True), world("Y", ("H",)),
)
LEDGER = MevaMinesLedger(
    (ExplorerLedgerEntry("A", ("A0", "W1"), ("A0",)), ExplorerLedgerEntry("C", ("B0", "W1", "W2"), ("W2",))),
    (("A0", 1), ("B0", 0), ("W1", 0), ("W2", 1), ("Y", 0)),
    (StartPotential("A0", "A", 300), StartPotential("B0", "B", 300)),
)
STATE = etat(
    "exploration", 4, "t09z", COMPLETE_PROFILE, 12,
    (ObservationResearchPlayer("A", "explorateur", 1, 1, 3, 1), ObservationResearchPlayer("B", "empereur", 0, 1, 3, 1),
     ObservationResearchPlayer("C", "explorateur", 1, 1, 3, 1)),
    WORLDS,
    (Fleet("FA", "A", "A0", 2, 0, 0), Fleet("FB", "B", "B0", 2, 0, 0), Fleet("FC", "C", "W2", 1, 0, 0)),
    exploration=LEDGER,
)
A_TO_W1 = Order("a-avance", "A", Action.MOVE, "FA", "W1")
C_TO_B0 = Order("c-visite", "C", Action.MOVE, "FC", "B0")

A = Knowledge(STATE.game, "A", 3, 3, (WorldIntel("A0", 3, ("W1",)), WorldIntel("W1")), (OwnFleet("FA", "A0", 2, 0, 0),))
B = Knowledge(STATE.game, "B", 3, 3, (WorldIntel("B0", 3, ("W2",)), WorldIntel("W2")), (OwnFleet("FB", "B0", 2, 0, 0),))
C = Knowledge(STATE.game, "C", 3, 3, (WorldIntel("W2", 3, ("B0", "W1")), WorldIntel("B0"), WorldIntel("W1")),
              (OwnFleet("FC", "W2", 1, 0, 0),))
MEMBERS = {"compte-A": "A", "compte-B": "B", "compte-C": "C"}


def no_draw(*_):
    raise AssertionError("aucun tirage dans ce profil")


def finish(*orders, state=STATE):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), no_draw)


def motives(result, player):
    return dict(result.score(player).motives)


class ExplorerDiscoveryTurnTests(unittest.TestCase):

    def test_owner_of_start_never_scores_its_own_potential(self):
        state = replace(STATE, exploration=replace(LEDGER, starts=(StartPotential("W2", "C", 0),)))
        result = finish(state=state)
        self.assertEqual(motives(result, "C")["potentiel_exploration"], 0)
        self.assertEqual(result.exploration.starts, (StartPotential("W2", "C", 100),))

    def test_private_ledger_never_changes_other_reports(self):
        base = finish(A_TO_W1, C_TO_B0)
        other_memory = replace(LEDGER, explorers=(LEDGER.explorers[0], ExplorerLedgerEntry("C", ("W2",), ("W2",))))
        changed = finish(A_TO_W1, C_TO_B0, state=replace(STATE, exploration=other_memory))
        self.assertNotEqual(base.score("C"), changed.score("C"))
        self.assertEqual(project_report(base, A), project_report(changed, A))
        self.assertEqual(project_report(base, B), project_report(changed, B))
        self.assertNotIn("potentiel_exploration", repr(asdict(project_report(base, B))))
        for prior in (A, B, C):
            with self.subTest(player=prior.player):
                # Ni registre, ni compteur E, ni PE d'un départ ne sont projetés.
                text = repr(asdict(project_report(base, prior)))
                for hidden in ("MevaMinesLedger", "StartPotential", "counts", "initial_owner"):
                    self.assertNotIn(hidden, text)

    def test_two_explorers_share_an_adverse_start_equally(self):
        both = finish(A_TO_W1, C_TO_B0, state=avec(STATE, fleets=(
            *STATE.fleets, Fleet("FA2", "A", "B0", 0, 1, 0))))
        # 400 disponibles, 200 chacun, PE à 0 (NBL-D32).
        self.assertEqual((motives(both, "A")["potentiel_exploration"], motives(both, "C")["potentiel_exploration"]),
                         (200, 200))
        self.assertEqual(both.exploration.starts[1], StartPotential("B0", "B", 0))

    def test_explorer_combat_levels_follow_r02_maxima(self):
        # R02 § IV.3.2–3 pp. 16–17 : ATT et DEF plafonnés à 9 pour l'Explorateur.
        for field in ("att", "defence"):
            with self.subTest(field=field):
                at_max = avec(STATE, players=tuple(replace(p, **{field: 9}) if p.id == "A" else p
                                                      for p in STATE.players))
                finish(state=at_max)
                over = avec(STATE, players=tuple(replace(p, **{field: 10}) if p.id == "A" else p
                                                    for p in STATE.players))
                with self.assertRaises(InvalidTurn):
                    finish(state=over)

    def test_private_report_labels_the_three_motives(self):
        from nebula.ecrans.report_html import _report
        report = PublishedReport._from_candidate(project_report(finish(A_TO_W1, C_TO_B0), C))
        html = _report(report, lambda ident: "#" + ident)
        for label in ("Mondes localisés · +0", "Mondes observés · +40",
                      "Potentiel d’exploration des mondes de départ · +300"):
            self.assertIn(label, html)

    def test_replay_and_input_order_give_the_same_result(self):
        self.assertEqual(finish(A_TO_W1, C_TO_B0), finish(C_TO_B0, A_TO_W1))


class ExplorerDiscoveryDurableTests(unittest.TestCase):
    def test_ledger_survives_reopen_and_carries_to_the_next_turn(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(rapport(view) for view in (A, B, C))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "explorateur.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED) as game:
                with self.assertRaisesRegex(TurnFlowError, "registre_exploration_absent_ou_hors_tranche"):
                    game.open(replace(STATE, exploration=None), H)
                game.open(STATE, H)
                self.assertIsNotNone(game.submit("compte-A", 4, (A_TO_W1,)).receipt)
                self.assertIsNotNone(game.submit("compte-C", 4, (C_TO_B0,)).receipt)
                now = H
                game.close(4)
                game.prepare_seed(4, "42" * 32)
                game.resolve(4)
            with DurableGame.reopen(path, clock=clock) as game:
                game.publish(4)
                own = game.report("compte-C").score
                self.assertEqual(dict(own.motives)["potentiel_exploration"], 300)
                self.assertNotIn("potentiel_exploration", repr(asdict(game.report("compte-B"))))
                following = next_snapshot(game, 4, "t09z-5")
                self.assertEqual(following.exploration.starts,
                                 (StartPotential("A0", "A", 400), StartPotential("B0", "B", 100)))
                forged = replace(following, exploration=replace(following.exploration, counts=tuple(
                    (ident, 0) for ident, _ in following.exploration.counts)))
                with self.assertRaisesRegex(TurnFlowError, "registre_exploration_different_du_resultat"):
                    game.open(forged, H + timedelta(days=7))
                game.open(following, H + timedelta(days=7))
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game._read()[0]._turn(5).initial.exploration, following.exploration)


if __name__ == "__main__":
    unittest.main()
