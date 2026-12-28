"""Construire des industries dans un tour entier : coûts, blocage et points."""

from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.durable import DurableGame
from nebula.partie.known_worlds import IndustryWorldDetails
from nebula.partie.order_review.diagnostic import Diagnostic
from nebula.partie.order_review.review import validate
from nebula.partie.turn_records import Mode
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_research_turn import A, B, DEP, MEMBERS, STATE as BASE, known, record
from tests.regles.test_route_turn import finish, replace_world


STATE = replace(replace_world(replace_world(BASE, "A0", vi=2), "B0", vi=7), profile=COMPLETE_PROFILE)
BUILD = Order("b-industrie", "A", Action.BUILD_INDUSTRY, "A0", amount=1)
CONVERT = Order("a-reconvertir", "A", Action.CONVERT_VI_TO_INDUSTRY, "A0", amount=1)
BUILD_VI = Order("d-vaisseaux", "A", Action.BUILD_VI, "A0", amount=2)


def run(*orders, state=STATE):
    return finish(state, orders)


def revise_view(view, state, role=None):
    def world_intel(world):
        intel = known(world)
        if role and world.owner == view.player:
            intel = replace(intel, details=IndustryWorldDetails(**asdict(intel.details), own_role=role))
        return intel
    known_worlds = {w.id for w in view.worlds}
    return avec(view, worlds=tuple(world_intel(w) for w in state.worlds if w.id in known_worlds))


class IndustryTurnTests(unittest.TestCase):
    def test_each_weight_debits_its_cost_and_opens_no_extra_budget(self):
        b_build = replace(BUILD, id="ab-base-b", player="B", subject="B0")
        b_convert = replace(CONVERT, id="db-vi-b", player="B", subject="B0")
        orders = (BUILD, b_build, b_convert, CONVERT, BUILD_VI)
        result = run(*orders)
        self.assertEqual(result, run(*reversed(orders)))
        expected = {
            "3": ((30, 28, 4), (12, 12, 7)),
            "6": ((31, 24, 4), (13, 7, 7)),
            "7": ((32, 24, 0), (14, 7, 1)),
        }
        for phase, expected_pair in expected.items():
            stocks = tuple(record(result.phase(phase).worlds, ident) for ident in ("A0", "B0"))
            self.assertEqual(tuple((w.industries, w.mp, w.vi) for w in stocks), expected_pair)
            self.assertEqual(tuple(w.population for w in stocks), (30, 12))
        self.assertEqual({o.id: o.phase for o in result.outcomes}, {
            BUILD.id: "6", b_build.id: "6", CONVERT.id: "7", b_convert.id: "7", BUILD_VI.id: "3"})
        self.assertEqual(result.score("A").motives[1], ("industries", 32))


    def test_deposit_uses_the_players_own_class_when_the_report_does_not_publish_it(self):
        """`own_role` (fiche du joueur, au dépôt) fixe le coût, sans rien changer à l'aperçu (NBL-D104)."""
        # A0 a 2 VI et en construit 2 : 4 VI au poids 7 (R02 § IV.5 p. 20 : 4 VI pour l'Empereur,
        # 5 pour le Missionnaire, 6 pour les autres classes).
        lot = (BUILD_VI, CONVERT)
        unknown = revise_view(A, STATE)  # rapport sans classe, comme celui du tour zéro
        pirate = revise_view(A, STATE, "pirate")  # classe publiée, hors des coûts lus dans le rapport
        for view in (unknown, pirate):
            self.assertTrue(validate(view, COMPLETE_PROFILE, lot).accepted)
            for role, accepted in (("empereur", True), ("missionnaire", False), ("antiquaire", False),
                                   ("marchand", False), ("pirate", False), ("explorateur", False),
                                   ("robotron", False)):
                with self.subTest(view=view is pirate, role=role):
                    review = validate(view, COMPLETE_PROFILE, lot, own_role=role)
                    self.assertEqual(review.accepted, accepted)
                    if not accepted:
                        self.assertIn(Diagnostic("erreur", "vi_de_conversion_insuffisants", (CONVERT.id,)),
                                      review.diagnostics)
        # Une classe publiée garde la priorité ; sans `own_role`, le contrôle est celui d'avant NBL-D104.
        self.assertTrue(validate(revise_view(A, STATE, "empereur"), COMPLETE_PROFILE, lot,
                                 own_role="empereur").accepted)
        # La classe de la fiche suffit, l'avertissement ne reste que sans elle (NBL-D378).
        for role, shown in ((None, True), ("robotron", False)):
            self.assertEqual("cout_classe_non_publie" in {
                d.code for d in validate(unknown, COMPLETE_PROFILE, lot, own_role=role).diagnostics}, shown)
        # Budget de A0 : 2 industries coûtent 8 UP à l'Empereur, 10 aux autres classes.
        budget = min(record(STATE.worlds, "A0").industries, record(STATE.worlds, "A0").population,
                     record(STATE.worlds, "A0").mp)
        spend = (replace(BUILD, amount=2), replace(DEP, amount=budget - 8))
        for role, accepted in (("empereur", True), ("pirate", False), ("missionnaire", False)):
            with self.subTest(budget=role):
                self.assertEqual(validate(unknown, COMPLETE_PROFILE, spend, own_role=role).accepted, accepted)
        self.assertTrue(validate(unknown, COMPLETE_PROFILE, spend).accepted)

    def test_deposit_uses_the_players_own_class_for_the_dep_ceiling(self):
        """Sans classe publiée, le plafond DEP du dépôt est celui de la classe propre (NBL-D104).

        DEP 5 : 2 niveaux restants, 10 UP par niveau pour l'Empereur (20), 9 pour le
        Pirate (18), 8 pour le Marchand (16) ; 19 UP faisaient lever `up_au_dela_du_plafond` au tour gelé.
        """
        view = replace(revise_view(A, STATE), dep=5)
        lot = (replace(DEP, amount=19),)
        self.assertTrue(validate(view, COMPLETE_PROFILE, lot).accepted)
        for role, accepted in (("empereur", True), ("pirate", False), ("marchand", False)):
            with self.subTest(role=role):
                review = validate(view, COMPLETE_PROFILE, lot, own_role=role)
                self.assertEqual(review.accepted, accepted)
                if not accepted:
                    self.assertIn(Diagnostic("erreur", "up_au_dela_du_plafond", (DEP.id,)), review.diagnostics)


    def test_reopen_replays_an_industry_ref_and_keeps_own_known_role(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(rapport(revise_view(view, STATE)) for view in (A, B))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "industries.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED) as db:
                db.open(STATE, H)
                receipt = db.submit("compte-A", 4, (BUILD, CONVERT, BUILD_VI)).receipt
                self.assertEqual(receipt.order_count, 3)
                now = H
                frozen = db.close(4)
                db.prepare_seed(4, "ab" * 32)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.close(4), frozen)
                db.resolve(4)
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                a = record(db.report("compte-A").knowledge.worlds, "A0").details
                self.assertEqual((a.industries, a.vi, a.own_role), (32, 0, "empereur"))
                b = record(db.report("compte-B").knowledge.worlds, "B0").details
                self.assertEqual((b.industries, b.vi, b.own_role), (12, 7, "antiquaire"))
