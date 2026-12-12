"""T09z : découvertes et PE de l'Explorateur dans un profil résolu.

R02 § VI.6 et VI.6.1 pp. 32–33, § VIII.1 p. 47 ; NBL-D30, D32 à D34, D36.
"""

from dataclasses import asdict, replace
import json
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.coloniser import (
    EXPLORER_DISCOVERY_PROFILE, ROUTE_PROFILE, Action, CombatPlayer, Fleet, FrozenOrders, InvalidTurn, Order,
    UnsupportedScenario, World, resolve_turn,
)
from nebula.coloniser import Snapshot
from nebula.durable import DurableGame
from nebula.exploration import ExplorationLedger, ExplorerLedgerEntry, StartPotential
from nebula.knowledge import Knowledge, OwnFleet, WorldIntel, project_report
from nebula.local_pilot import next_snapshot
from nebula.publication import PublishedReport
from nebula.report_mentions import report_mentions
from nebula.turns import GameTurns, Mode, TurnFlowError
from test_turns import H, TICK


def world(ident, links, owner=None, *, hole=False):
    population = 0 if hole else 10
    return World(ident, links, (1, 2), owner, population, population, 0, 0, 0, 0,
                 kind="trou_noir" if hole else "ordinaire")


# A et C sont Explorateurs, B est Empereur. H est un trou noir voisin de W1.
WORLDS = (
    world("A0", ("W1",), "A"), world("W1", ("A0", "H", "W2")), world("W2", ("B0", "W1")),
    world("B0", ("W2",), "B"), world("H", ("W1", "Y"), hole=True), world("Y", ("H",)),
)
LEDGER = ExplorationLedger(
    (ExplorerLedgerEntry("A", ("A0", "W1"), ("A0",)), ExplorerLedgerEntry("C", ("B0", "W1", "W2"), ("W2",))),
    (("A0", 1), ("B0", 0), ("W1", 0), ("W2", 1), ("Y", 0)),
    (StartPotential("A0", "A", 300), StartPotential("B0", "B", 300)),
)
STATE = Snapshot(
    "exploration", 4, "t09z", EXPLORER_DISCOVERY_PROFILE, 12,
    (CombatPlayer("A", "explorateur", 1, 1, 3, 1), CombatPlayer("B", "empereur", 0, 1, 3, 1),
     CombatPlayer("C", "explorateur", 1, 1, 3, 1)),
    WORLDS,
    (Fleet("FA", "A", "A0", 2, 0, 0), Fleet("FB", "B", "B0", 2, 0, 0), Fleet("FC", "C", "W2", 1, 0, 0)),
    exploration=LEDGER,
)
A_TO_W1 = Order("a-avance", "A", Action.MOVE, "FA", "W1")
C_TO_B0 = Order("c-visite", "C", Action.MOVE, "FC", "B0")
C_TO_W1 = Order("c-rejoint", "C", Action.MOVE, "FC", "W1")

A = Knowledge(STATE.game, "A", 3, 3, (WorldIntel("A0", 3, ("W1",)), WorldIntel("W1")), (OwnFleet("FA", "A0", 2, 0, 0),))
B = Knowledge(STATE.game, "B", 3, 3, (WorldIntel("B0", 3, ("W2",)), WorldIntel("W2")), (OwnFleet("FB", "B0", 2, 0, 0),))
C = Knowledge(STATE.game, "C", 3, 3, (WorldIntel("W2", 3, ("B0", "W1")), WorldIntel("B0"), WorldIntel("W1")),
              (OwnFleet("FC", "W2", 1, 0, 0),))
MEMBERS = {"compte-A": "A", "compte-B": "B", "compte-C": "C"}


def no_draw(*_):
    raise AssertionError("aucun tirage dans ce profil")


def finish(*orders, state=STATE):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), no_draw)


def motives(result, player):
    return dict(result.score(player).motives)


class ExplorerDiscoveryTurnTests(unittest.TestCase):
    def test_localisations_observations_and_starting_potential_are_scored(self):
        result = finish(A_TO_W1, C_TO_B0)
        # D36 : A voit A0 et W1, et signale W2 et H. W2 et H sont nouveaux.
        self.assertEqual(report_mentions(result, "A").all, frozenset({"A0", "H", "W1", "W2"}))
        self.assertEqual(motives(result, "A"), {"localisations": 40, "observations": 40, "potentiel_exploration": 0})
        # C connaissait déjà B0. Il l'observe (E=0) et marque le PE seul : 300 sur 400.
        self.assertEqual(motives(result, "C"), {"localisations": 0, "observations": 40, "potentiel_exploration": 300})
        self.assertEqual((result.score("A").total, result.score("C").total), (80, 340))
        self.assertNotIn("localisations", motives(result, "B"))
        self.assertEqual(result.exploration, ExplorationLedger(
            (ExplorerLedgerEntry("A", ("A0", "H", "W1", "W2"), ("A0", "W1")),
             ExplorerLedgerEntry("C", ("B0", "W1", "W2"), ("B0", "W2"))),
            (("A0", 1), ("B0", 1), ("W1", 1), ("W2", 1), ("Y", 0)),
            # A0 : 300 + 100 sans visite admissible. B0 : 400 − 300.
            (StartPotential("A0", "A", 400), StartPotential("B0", "B", 100)),
        ))
        self.assertEqual(result.draws, ())

    def test_d30_two_explorers_share_the_previous_counter(self):
        result = finish(A_TO_W1, C_TO_W1)
        self.assertEqual(motives(result, "A")["observations"], 40)
        self.assertEqual(motives(result, "C")["observations"], 40)
        self.assertEqual(dict(result.exploration.counts)["W1"], 2)
        # C connaissait W1 et ses voisins sauf A0 et H : 40 points.
        self.assertEqual(motives(result, "C")["localisations"], 40)

    def test_memory_prevents_a_second_reward_and_counter_lowers_observation(self):
        first = finish(A_TO_W1, C_TO_B0)
        second_state = replace(STATE, turn=5, revision="t09z-5", worlds=first.final.worlds, fleets=first.final.fleets,
                               exploration=first.exploration,
                               players=tuple(replace(p, score=first.score(p.id).total) for p in first.players))
        back = Order("a-revient", "A", Action.MOVE, "FA", "W2")
        second = finish(back, state=second_state)
        # W2 a déjà été localisé ; E(W2) = 1 donne 30 points. C reste sur B0 : 100 + 100.
        self.assertEqual(motives(second, "A"), {"localisations": 20, "observations": 30, "potentiel_exploration": 0})
        self.assertEqual(motives(second, "C"), {"localisations": 0, "observations": 0, "potentiel_exploration": 200})
        self.assertEqual(second.exploration.explorers[0].localized, ("A0", "B0", "H", "W1", "W2"))

    def test_owner_of_start_never_scores_its_own_potential(self):
        state = replace(STATE, exploration=replace(LEDGER, starts=(StartPotential("W2", "C", 0),)))
        result = finish(state=state)
        self.assertEqual(motives(result, "C")["potentiel_exploration"], 0)
        self.assertEqual(result.exploration.starts, (StartPotential("W2", "C", 100),))

    def test_ledger_is_required_and_checked(self):
        for ledger, error in (
            (None, "registre_exploration_invalide"),
            (replace(LEDGER, explorers=LEDGER.explorers[:1]), "memoire_exploration_invalide"),
            (replace(LEDGER, explorers=(replace(LEDGER.explorers[0], observed=("Y",)), LEDGER.explorers[1])),
             "memoire_exploration_invalide"),
            (replace(LEDGER, counts=LEDGER.counts[:-1]), "compteurs_exploration_invalides"),
            (replace(LEDGER, counts=(*LEDGER.counts[:-1], ("Y", -1))), "compteurs_exploration_invalides"),
            (replace(LEDGER, starts=(StartPotential("H", "A", 0),)), "departs_exploration_invalides"),
        ):
            with self.subTest(error=error), self.assertRaisesRegex(InvalidTurn, error):
                finish(state=replace(STATE, exploration=ledger))
        with self.assertRaisesRegex(UnsupportedScenario, "registre_exploration_hors_tranche"):
            finish(state=replace(STATE, profile=ROUTE_PROFILE, players=tuple(
                replace(p, role="empereur") for p in STATE.players)))
        with self.assertRaisesRegex(UnsupportedScenario, "classe_hors_tranche"):
            finish(state=replace(STATE, profile=ROUTE_PROFILE, exploration=None))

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
                for hidden in ("ExplorationLedger", "StartPotential", "counts", "initial_owner"):
                    self.assertNotIn(hidden, text)

    def test_two_explorers_share_an_adverse_start_equally(self):
        both = finish(A_TO_W1, C_TO_B0, state=replace(STATE, fleets=(
            *STATE.fleets, Fleet("FA2", "A", "B0", 0, 1, 0))))
        # D32 : 400 disponibles, 200 chacun, PE à 0.
        self.assertEqual((motives(both, "A")["potentiel_exploration"], motives(both, "C")["potentiel_exploration"]),
                         (200, 200))
        self.assertEqual(both.exploration.starts[1], StartPotential("B0", "B", 0))

    def test_protection_on_an_owned_world_is_a_presence(self):
        # R02 § VI.6.1 : un monde possédé avec un VI ou un VP est observé.
        state = replace(STATE, worlds=tuple(replace(w, owner="C", vi=1) if w.id == "Y" else w for w in WORLDS))
        result = finish(state=state)
        self.assertEqual(motives(result, "C")["observations"], 40)
        self.assertEqual(motives(result, "C")["localisations"], 40)  # Y et le trou noir H
        self.assertEqual(dict(result.exploration.counts)["Y"], 1)

    def test_explorer_combat_levels_follow_r02_maxima(self):
        # R02 § IV.3.2–3 pp. 16–17 : ATT et DEF plafonnés à 9 pour l'Explorateur.
        for field in ("att", "defence"):
            with self.subTest(field=field):
                at_max = replace(STATE, players=tuple(replace(p, **{field: 9}) if p.id == "A" else p
                                                      for p in STATE.players))
                finish(state=at_max)
                over = replace(STATE, players=tuple(replace(p, **{field: 10}) if p.id == "A" else p
                                                    for p in STATE.players))
                with self.assertRaises(InvalidTurn):
                    finish(state=over)

    def test_private_report_labels_the_three_motives(self):
        from nebula._report_html import _report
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
        reports = tuple(PublishedReport(view) for view in (A, B, C))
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
                _, _, payload = game._read()
                # Un départ dont le titulaire change dans le point de reprise est refusé.
                parsed = json.loads(payload)
                parsed["turns"][0]["result"]["exploration"]["starts"][1]["initial_owner"] = "C"
                with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                    _checkpoint.restore(json.dumps(parsed), clock)
                parsed = json.loads(payload)
                del parsed["turns"][0]["result"]["exploration"]
                with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                    _checkpoint.restore(json.dumps(parsed), clock)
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
