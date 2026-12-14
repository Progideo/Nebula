from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import (
    Action, Draw, HIDDEN_BUDGET_REFUSAL, INDUSTRY_PROFILE, InvalidTurn, MiningWorld, Order, POPULATION_PROFILE, UnsupportedScenario,
)
from nebula.durable import DurableGame
from nebula.knowledge import Diagnostic, preview, project_report
from nebula.local_pilot import open_next
from nebula.publication import PublishedReport
from nebula.turns import Mode
from test_industry_turn import BUILD, STATE as BASE, revise_view
from test_research_turn import A, B, DEP, MEMBERS, record
from test_route_turn import finish, no_draw, replace_world
from test_turns import H, TICK


STATE = replace_world(BASE, "A0", population=10, cap=10, industries=10, mp=11)
STATE = replace_world(STATE, "W1", population=8, cap=8, owner="A")
STATE = replace(STATE, profile=POPULATION_PROFILE)
RAISE = Order("x-agrandir", "A", Action.RAISE_POPULATION_CAP, "A0", amount=2)
ARRIVE = Order("a-immigrer", "A", Action.EMIGRATE, "W1", "A0", 1)
LEAVE = Order("b-émigrer", "A", Action.EMIGRATE, "A0", "W1", 2)
FLEET = Order("v-construire", "A", Action.BUILD_VC, "A0", "FA", 1)


def run(*orders, state=STATE, source=no_draw):
    return finish(state, orders, source)


class PopulationTurnTests(unittest.TestCase):
    def test_phase_four_cost_before_migration_and_same_weight_batch_permutation(self):
        state = replace_world(STATE, "A0", cap=10, population=10)
        state = replace_world(state, "W1", industries=2, mp=2)
        another = replace(RAISE, id="agrandir-aussi", amount=1)
        orders = (RAISE, FLEET, ARRIVE, another)
        result = run(*orders, state=state, source=lambda *args: 9)
        self.assertEqual(result, run(*reversed(orders), state=state, source=lambda *args: 9))
        world3, world4, world5 = (record(result.phase(p).worlds, "A0") for p in ("3", "4", "5"))
        self.assertEqual((world3.population, world3.cap, world3.mp), (10, 10, 10))
        self.assertEqual((world4.population, world4.cap, world4.mp), (10, 13, 7))
        self.assertEqual((world5.population, world5.cap, world5.mp), (11, 13, 7))
        self.assertEqual(tuple(o.phase for o in result.outcomes), ("3", "4", "4", "5"))
        self.assertFalse(any(d.key[2] == "initialisation" for d in result.draws))

    def test_up_shared_with_earlier_and_later_production_and_not_funded_by_immigration(self):
        research = replace(DEP, amount=2)
        orders = (RAISE, LEAVE, FLEET, BUILD, research)
        # 2 + 2 + 1 + 4 + 2 = 11 UP. A0 n’a que 10 populations.
        state = replace_world(STATE, "W1", industries=2, mp=2)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(*orders, ARRIVE, state=state)
        own = revise_view(A, state, "empereur")
        review = preview(own, POPULATION_PROFILE, orders).review
        self.assertIn(Diagnostic("erreur", "budget_connu_insuffisant",
                                 tuple(sorted(o.id for o in orders))), review.diagnostics)
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(RAISE, state=replace(STATE, profile=INDUSTRY_PROFILE))
        with self.assertRaisesRegex(InvalidTurn, "agrandissement_monde_non_possede"):
            run(replace(RAISE, subject="B0"))
        for malformed in (replace(RAISE, amount=None), replace(RAISE, amount=False), replace(RAISE, target="W1")):
            with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                run(malformed)

    def test_exact_ten_then_losses_next_turn_in_sqlite_replay(self):
        initial = replace_world(STATE, "A0", population=30, cap=30, industries=30, mp=30)
        initial = replace_world(initial, "W1", population=8, cap=8)
        migrate = replace(LEAVE, amount=10)
        # Croissance normale pour A0 seulement et aucune perte au tour d'arrivée.
        prior = run(migrate, state=initial)
        self.assertEqual(record(prior.final.worlds, "W1").population, 18)
        self.assertEqual(prior.draws, ())
        with self.assertRaisesRegex(UnsupportedScenario, "surpopulation_a_l_arrivee"):
            run(replace(migrate, amount=11), state=initial)
        with self.assertRaisesRegex(UnsupportedScenario, "surpopulation_initiale_hors_limite"):
            run(state=replace_world(initial, "W1", population=19))
        now = H - TICK
        clock = lambda: now
        reports = tuple(PublishedReport(revise_view(v, initial)) for v in (A, B))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "population.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED) as db:
                db.open(initial, H)
                self.assertIsNotNone(db.submit("compte-A", 4, (migrate,)).receipt)
                now = H
                db.close(4)
                db.prepare_seed(4, "73" * 32)
                db.resolve(4)
                db.publish(4)
                finish5 = H + timedelta(days=1)
                next_state = open_next(db, 4, finish5, "population-5")
                self.assertEqual(record(next_state.worlds, "W1").population, 18)
                self.assertEqual(record(db.report("compte-A").knowledge.worlds, "W1").details.population, 18)
                now = finish5
                ref = db.close(5)
                forced = {(initial.game, 5, "initialisation", "surpopulation", "W1", index): (2, index % 2)
                          for index in range(10)}
                forced[initial.game, 5, "mise_au_point", "croissance", "A0", 0] = (10, 9)
                db.prepare_draws(5, forced)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.close(5), ref)
                db.resolve(5)
                db.publish(5)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("compte-A", 4).knowledge.turn, 4)
                self.assertEqual(record(db.report("compte-A", 4).knowledge.worlds, "W1").details.population, 18)
                self.assertEqual(record(db.report("compte-A").knowledge.worlds, "W1").details.population, 13)
                app, _, _ = db._read()
                official = app._publication._resolved[5].result
                expected = run(state=next_state, source=lambda key, bound: forced[key][1])
                self.assertEqual(official, expected)
                self.assertEqual(official.draws, tuple(Draw(key, bound, val) for key, (bound, val) in forced.items()))
                self.assertEqual(record(official.phase("initialisation").worlds, "W1").population, 13)

    def test_survival_precedes_budget_and_raising_does_not_undo_opening_deaths(self):
        over = replace_world(STATE, "A0", population=10, cap=7, mp=15)
        large = replace(RAISE, amount=8)
        own = revise_view(A, over, "empereur")
        review = preview(own, POPULATION_PROFILE, (large,)).review
        self.assertIn(Diagnostic("condition", "budget_apres_surpopulation_a_verifier", (large.id,)), review.diagnostics)
        # NBL-D160 (lot P7) : les 8 UP tiennent dans le budget d'ouverture (10 habitants) ; les pertes tirées au
        # poids 1 le ramènent à 7 : l'ordre est refusé sans dépense, au lieu du tour entier.
        deaths = run(large, state=over, source=lambda *_: 0)
        self.assertEqual([(o.applied, o.reason) for o in deaths.outcomes], [(False, HIDDEN_BUDGET_REFUSAL)])
        self.assertEqual((record(deaths.phase("4").worlds, "A0").cap, record(deaths.phase("4").worlds, "A0").mp),
                         (7, 15))
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(replace(RAISE, amount=11), state=over, source=lambda *_: 0)
        result = run(RAISE, state=over, source=lambda key, bound: 0 if bound == 2 else 9)
        opening, raise4 = (record(result.phase(p).worlds, "A0") for p in ("initialisation", "4"))
        self.assertEqual((opening.population, opening.cap, raise4.population, raise4.cap), (7, 7, 7, 9))
        self.assertEqual(raise4.mp, 13)
        for bad in (True, -1, 2):
            with self.assertRaisesRegex(InvalidTurn, "tirage_hors_borne"):
                run(RAISE, state=over, source=lambda *_: bad)

    def test_preview_bounds_known_arrival_but_not_enemy_or_unseen_stock(self):
        state = replace_world(STATE, "A0", population=20, cap=20, industries=20, mp=20)
        destination = replace_world(state, "W1", population=8, cap=8, industries=1, mp=1)
        raise_target = replace(RAISE, subject="W1", amount=1)
        late = replace(LEAVE, amount=11)
        view = revise_view(A, destination, "empereur")
        impossible = preview(view, POPULATION_PROFILE, (late,)).review
        self.assertIn(Diagnostic("erreur", "surpopulation_a_l_arrivee", (late.id,)), impossible.diagnostics)
        self.assertTrue(preview(view, POPULATION_PROFILE, (late, raise_target)).review.accepted)
        result = run(raise_target, late, state=destination, source=lambda *args: 9)
        self.assertEqual(record(result.phase("5").worlds, "W1").population, 19)

        hidden = replace_world(destination, "B0", population=18, cap=12, mp=681037)
        normal, alternate = (run(state=s, source=lambda *args: 1) for s in (destination, hidden))
        self.assertNotEqual(normal.draws, alternate.draws)
        a_reports = tuple(PublishedReport._from_candidate(project_report(r, view)) for r in (normal, alternate))
        self.assertEqual(a_reports[0], a_reports[1])
        self.assertEqual(*(preview(r.knowledge, POPULATION_PROFILE, (late, raise_target)) for r in a_reports))
        b_report = project_report(alternate, revise_view(B, hidden))
        self.assertEqual(record(b_report.knowledge.worlds, "B0").details.population, 18)
        self.assertNotIn("681037", repr(asdict(a_reports[1])))

    def test_unknown_or_foreign_capacity_is_not_a_prediction_and_outbound_frees_room(self):
        state = replace_world(STATE, "A0", population=30, cap=30, industries=30, mp=30)
        state = replace_world(state, "W1", industries=8, mp=8, population=10, cap=8)
        send = replace(LEAVE, amount=10)
        own = revise_view(A, state, "empereur")
        review = preview(own, POPULATION_PROFILE, (send,)).review
        self.assertIn(Diagnostic("condition", "place_a_verifier_au_poids_5", (send.id,)), review.diagnostics)
        # Avec deux départs du monde cible, même zéro décès n'excède pas le maximum.
        outgoing = replace(ARRIVE, amount=2)
        review = preview(own, POPULATION_PROFILE, (send, outgoing)).review
        self.assertTrue(review.accepted)
        self.assertNotIn("place_a_verifier_au_poids_5", {d.code for d in review.diagnostics})
        result = run(send, outgoing, state=state, source=lambda key, bound: bound - 1)
        self.assertEqual(record(result.phase("5").worlds, "W1").population, 18)
        foreign = replace_world(state, "W1", owner="B")
        dormant = replace(own, worlds=tuple(replace(w, seen_turn=own.turn-1) if w.id == "W1" else w
                                            for w in own.worlds))
        for view in (revise_view(A, foreign, "empereur"), dormant):
            review = preview(view, POPULATION_PROFILE, (send,)).review
            self.assertTrue(review.accepted)
            self.assertIn(Diagnostic("condition", "place_a_verifier_au_poids_5", (send.id,)), review.diagnostics)

    def test_mortality_changes_population_score_but_has_no_extra_malus(self):
        state = replace_world(STATE, "A0", population=12)
        result = run(state=state, source=lambda *args: 0)
        self.assertEqual(record(result.final.worlds, "A0").population, 10)
        score = result.score("A")
        self.assertEqual(dict(score.motives)["populations"], 1)
        self.assertEqual(score.delta, 21)  # 1 population + 10 industries + 10 actives.
        self.assertEqual(tuple(e.kind for e in result.events), ("mortalite_surpopulation",))

    def test_zero_population_neutral_is_attested_but_mine_interaction_is_guarded(self):
        state = replace_world(STATE, "W1", population=2, cap=0, vi=1)
        result = run(state=state, source=lambda *_: 0)
        empty = record(result.phase("initialisation").worlds, "W1")
        self.assertEqual((empty.population, empty.owner, empty.vi), (0, None, 1))
        old = record(STATE.worlds, "W1")
        mine = MiningWorld(**{**asdict(old), "population": 9, "mining_capacity": 1}, possession_turns=1)
        mined = replace(STATE, worlds=tuple(mine if w.id == mine.id else w for w in STATE.worlds))
        with self.assertRaisesRegex(UnsupportedScenario, "surpopulation_et_mine_hors_tranche"):
            run(state=mined)

        at_cap = replace_world(mined, "W1", population=8)
        with self.assertRaisesRegex(UnsupportedScenario, "surpopulation_et_mine_hors_tranche"):
            run(LEAVE, state=at_cap)
