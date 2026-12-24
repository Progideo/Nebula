from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, INDUSTRY_PROFILE, RESEARCH_PROFILE, InvalidTurn, MiningWorld, Order, UnsupportedScenario
from nebula.durable import DurableGame
from nebula.knowledge import Diagnostic, IndustryMineDetails, IndustryWorldDetails, WorldDetails, preview, project_report
from nebula.publication import PublishedReport
from nebula.turns import Mode
from test_research_turn import A, B, DEP, MEMBERS, STATE as BASE, known, record
from test_route_turn import finish, replace_world
from test_turns import H, TICK


STATE = replace(replace_world(replace_world(BASE, "A0", vi=2), "B0", vi=7), profile=INDUSTRY_PROFILE)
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
    return replace(view, worlds=tuple(world_intel(w) for w in state.worlds if w.id in known_worlds))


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

    def test_budget_is_shared_with_research_ships_and_emigration(self):
        research = replace(DEP, amount=2)
        depart = Order("a-émigrer", "A", Action.EMIGRATE, "A0", "W1", amount=1)
        orders = (BUILD, research, depart, BUILD_VI)
        budget = 8  # 4 + 2 + 1 + 2 = 9 UP
        for resource in ("mp", "population", "industries"):
            state = replace_world(STATE, "A0", **{resource: budget})
            view = revise_view(A, state, "empereur")
            with self.subTest(resource=resource):
                with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
                    run(*orders, state=state)
                diagnostics = preview(view, INDUSTRY_PROFILE, orders).review.diagnostics
                self.assertIn(Diagnostic("erreur", "budget_connu_insuffisant",
                                         tuple(sorted(order.id for order in orders))), diagnostics)
        base = replace_world(STATE, "A0", industries=7, vi=4)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(CONVERT, BUILD, replace(BUILD, id="b-industrie2"), state=base)

    def test_vi_late_receipt_cannot_feed_weight_seven_and_outbound_sees_debit(self):
        late = Order("transfert-tardif", "A", Action.TRANSFER_VC_TO_VI, "FA", amount=2)
        with self.assertRaisesRegex(InvalidTurn, "vi_de_conversion_insuffisants"):
            run(CONVERT, late)
        view = revise_view(A, STATE, "empereur")
        self.assertFalse(preview(view, INDUSTRY_PROFILE, (CONVERT, late)).review.accepted)
        outbound = Order("transfert-apres-conversion", "A", Action.VI_TO_VP, "A0", amount=1)
        before = replace_world(STATE, "A0", vi=4)
        result = run(CONVERT, outbound, state=before)
        self.assertFalse(record(result.phase("11").worlds, "A0").vp)
        self.assertEqual(next(o for o in result.outcomes if o.id == outbound.id).reason, "vi_insuffisants")
        review = preview(revise_view(A, before, "empereur"), INDUSTRY_PROFILE, (CONVERT, outbound)).review
        self.assertIn(Diagnostic("erreur", "vi_connus_insuffisants", (outbound.id,)), review.diagnostics)

    def test_reject_later_capture_or_duplicate_claims_without_priority(self):
        capture = Order("capturer", "A", Action.EMIGRATE, "A0", "W1", amount=2)
        world = replace_world(STATE, "W1", population=0, cap=12, vi=6)
        with self.assertRaisesRegex(UnsupportedScenario, "capture_et_industrie_hors_tranche"):
            run(capture, replace(CONVERT, subject="W1"), state=world)
        with self.assertRaisesRegex(InvalidTurn, "industrie_monde_non_possede"):
            run(replace(BUILD, subject="B0"))
        existing = replace_world(STATE, "A0", vi=7)
        competing = (CONVERT, replace(CONVERT, id="autre-conversion"))
        for orders in (competing, tuple(reversed(competing))):
            with self.assertRaisesRegex(InvalidTurn, "vi_de_conversion_insuffisants"):
                run(*orders, state=existing)
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(BUILD, state=replace(STATE, profile=RESEARCH_PROFILE))
        for invalid in (replace(BUILD, amount=None), replace(CONVERT, amount=True), replace(CONVERT, target="A0")):
            with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                run(invalid)

    def test_weight_six_workers_reduce_mine_extraction_without_consuming_population(self):
        p = record(STATE.worlds, "A0")
        mine = MiningWorld(**{**asdict(p), "population": 4, "cap": 4, "industries": 4, "mp": 4,
                             "mining_capacity": 2}, possession_turns=3)
        state = replace(STATE, worlds=tuple(mine if w.id == mine.id else w for w in STATE.worlds))
        result = run(BUILD, state=state)
        after = record(result.final.worlds, "A0")
        self.assertEqual((after.population, after.industries, after.mp, after.possession_turns), (4, 5, 0, 4))
        self.assertNotIn("extraction_mp", {event.kind for event in result.events})
        details = record(project_report(result, A).knowledge.worlds, "A0").details
        self.assertIs(type(details), IndustryMineDetails)
        self.assertEqual((details.own_role, details.possession_turns), ("empereur", 4))

    def test_class_from_own_published_details_or_conditional_bound_and_v07(self):
        view = revise_view(A, replace_world(STATE, "A0", vi=4))
        unknown = preview(view, INDUSTRY_PROFILE, (CONVERT,))
        self.assertTrue(unknown.review.accepted)
        self.assertEqual((unknown.conditional[0].resource, unknown.conditional[0].cost), ("VI", None))
        self.assertIn(Diagnostic("condition", "cout_classe_non_publie", (CONVERT.id,)), unknown.review.diagnostics)
        for role, permitted in (("empereur", True), ("antiquaire", False)):
            state = replace_world(STATE, "A0", vi=4)
            with self.subTest(role=role):
                disclosed = preview(revise_view(A, state, role), INDUSTRY_PROFILE, (CONVERT,))
                self.assertEqual(disclosed.review.accepted, permitted)
                self.assertNotIn("cout_classe_non_publie", {d.code for d in disclosed.review.diagnostics})
                if permitted:
                    self.assertEqual((disclosed.conditional[0].resource, disclosed.conditional[0].cost), ("VI", 4))
        own_b = revise_view(B, STATE, "antiquaire")
        b_build = replace(BUILD, player="B", subject="B0")
        known_b = preview(own_b, INDUSTRY_PROFILE, (b_build,)).conditional[0]
        self.assertEqual((known_b.resource, known_b.cost), ("UP", 5))
        left = run(BUILD)
        secret = replace_world(STATE, "B0", mp=430255, vi=14)
        secret = replace(secret, players=(STATE.players[0], replace(STATE.players[1], role="empereur", car_credit=5)))
        enemy = replace(BUILD, id="ordre-secret", player="B", subject="B0")
        right = run(enemy, BUILD, state=secret)
        reports = tuple(PublishedReport._from_candidate(project_report(r, A)) for r in (left, right))
        self.assertEqual(reports[0], reports[1])
        previews = tuple(preview(p.knowledge, INDUSTRY_PROFILE, (BUILD,)) for p in reports)
        self.assertEqual(previews[0], previews[1])
        self.assertTrue(previews[0].review.accepted)
        self.assertEqual(record(reports[0].knowledge.worlds, "A0").details.own_role, "empereur")
        self.assertNotIn("ordre-secret", repr(asdict(reports[1])))
        report_b = project_report(left, B)
        self.assertEqual(record(report_b.knowledge.worlds, "B0").details.own_role, "antiquaire")
        self.assertNotIn("A0", repr(asdict(report_b)))

    def test_deposit_uses_the_players_own_class_when_the_report_does_not_publish_it(self):
        """NBL-D104 : `own_role` (fiche du joueur, au dépôt) fixe le coût, sans rien changer à l'aperçu."""
        from nebula.knowledge import validate
        # A0 a 2 VI et en construit 2 : 4 VI au poids 7 (R02 § IV.5 p. 20 : 4 VI pour l'Empereur,
        # 5 pour le Missionnaire, 6 pour les autres classes).
        lot = (BUILD_VI, CONVERT)
        unknown = revise_view(A, STATE)  # rapport sans classe, comme celui du tour zéro
        pirate = revise_view(A, STATE, "pirate")  # classe publiée, hors des coûts lus dans le rapport
        for view in (unknown, pirate):
            self.assertTrue(validate(view, INDUSTRY_PROFILE, lot).accepted)
            for role, accepted in (("empereur", True), ("missionnaire", False), ("antiquaire", False),
                                   ("marchand", False), ("pirate", False), ("explorateur", False),
                                   ("robotron", False)):
                with self.subTest(view=view is pirate, role=role):
                    review = validate(view, INDUSTRY_PROFILE, lot, own_role=role)
                    self.assertEqual(review.accepted, accepted)
                    if not accepted:
                        self.assertIn(Diagnostic("erreur", "vi_de_conversion_insuffisants", (CONVERT.id,)),
                                      review.diagnostics)
        # Une classe publiée garde la priorité ; sans `own_role`, le contrôle est celui d'avant NBL-D104.
        self.assertTrue(validate(revise_view(A, STATE, "empereur"), INDUSTRY_PROFILE, lot,
                                 own_role="empereur").accepted)
        # NBL-D378 : la classe de la fiche suffit, l'avertissement ne reste que sans elle.
        for role, shown in ((None, True), ("robotron", False)):
            self.assertEqual("cout_classe_non_publie" in {
                d.code for d in validate(unknown, INDUSTRY_PROFILE, lot, own_role=role).diagnostics}, shown)
        # Budget de A0 : 2 industries coûtent 8 UP à l'Empereur, 10 aux autres classes.
        budget = min(record(STATE.worlds, "A0").industries, record(STATE.worlds, "A0").population,
                     record(STATE.worlds, "A0").mp)
        spend = (replace(BUILD, amount=2), replace(DEP, amount=budget - 8))
        for role, accepted in (("empereur", True), ("pirate", False), ("missionnaire", False)):
            with self.subTest(budget=role):
                self.assertEqual(validate(unknown, INDUSTRY_PROFILE, spend, own_role=role).accepted, accepted)
        self.assertTrue(validate(unknown, INDUSTRY_PROFILE, spend).accepted)

    def test_deposit_uses_the_players_own_class_for_the_dep_ceiling(self):
        """NBL-D104 : sans classe publiée, le plafond DEP du dépôt est celui de la classe propre.

        DEP 5 : 2 niveaux restants, 10 UP par niveau pour l'Empereur (20), 9 pour le
        Pirate (18), 8 pour le Marchand (16) ; 19 UP faisaient lever `up_au_dela_du_plafond` au tour gelé.
        """
        from nebula.knowledge import validate
        view = replace(revise_view(A, STATE), dep=5)
        lot = (replace(DEP, amount=19),)
        self.assertTrue(validate(view, INDUSTRY_PROFILE, lot).accepted)
        for role, accepted in (("empereur", True), ("pirate", False), ("marchand", False)):
            with self.subTest(role=role):
                review = validate(view, INDUSTRY_PROFILE, lot, own_role=role)
                self.assertEqual(review.accepted, accepted)
                if not accepted:
                    self.assertIn(Diagnostic("erreur", "up_au_dela_du_plafond", (DEP.id,)), review.diagnostics)

    def test_a_visible_foreign_world_does_not_publish_its_owners_class(self):
        visiting = replace(STATE, fleets=tuple(replace(f, world="B0") if f.id == "FA" else f
                                               for f in STATE.fleets))
        opponent = replace(visiting, players=(STATE.players[0], replace(STATE.players[1], role="empereur")))
        a_left, a_right = (project_report(run(state=s), A) for s in (visiting, opponent))
        self.assertEqual(a_left, a_right)
        self.assertIs(type(record(a_left.knowledge.worlds, "B0").details), WorldDetails)
        self.assertEqual(record(a_left.knowledge.worlds, "A0").details.own_role, "empereur")

    def test_reopen_replays_an_industry_ref_and_keeps_own_known_role(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(PublishedReport(revise_view(view, STATE)) for view in (A, B))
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
