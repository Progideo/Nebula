"""Postures de flotte propres dans le rapport et dans le brouillon existant."""

from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, COMBAT_CHAINS_PROFILE
from nebula.drafts import DraftStore
from nebula.durable import DurableGame
from nebula.knowledge import OwnFleet, OwnPosturedFleet
from nebula.local_pilot import open_next
from nebula.publication import PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_capture_turn import A_REPORT, B_REPORT, STATE, prior_view, record
from test_pilot_end_to_end import get_form, request
from test_research_turn import MEMBERS
from test_turns import H, TICK


class PostureFormsWebTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "jeu.sqlite3"
        self.now = H - TICK
        self.clock = lambda: self.now

    def start(self, state=STATE):
        a = replace(prior_view(A_REPORT, state, "empereur"), own_fleets=(OwnFleet("FA", "N", 3, 1, 0),))
        b = prior_view(B_REPORT, state, "antiquaire")
        reports = tuple(PublishedReport(v) for v in (a, b))
        game = DurableGame.create(self.db, MEMBERS, reports, clock=self.clock, mode=Mode.AUTOMATED,
                                  first_turn=(state, H))
        self.addCleanup(game.close_connection)
        return game, create_app(game, clock=self.clock, enable_submissions=True, drafts=DraftStore())

    def page(self, app, path="/ordres?monde=N", account="compte-A"):
        status, _, page = request(app, path, account)
        self.assertEqual(status, "200 OK")
        return page

    def fields(self, app, action, path="/ordres?monde=N"):
        fields, html = get_form(self.page(app, path), action=action.value, operation="ajouter")
        self.assertEqual(fields["sujet"], "FA")
        return fields, html

    def post(self, app, fields, route="/ordres", account="compte-A", status="303 See Other"):
        actual, headers, page = request(app, route, account, fields)
        self.assertEqual(actual, status, page)
        return headers, page

    def publish(self, game, number, cutoff):
        self.now = cutoff
        game.close(number)
        game.prepare_seed(number, "ab" * 32)
        game.resolve(number)
        game.publish(number)

    def test_posture_deposited_with_move_then_published_only_to_own_fleet(self):
        game, app = self.start()
        war, html = self.fields(app, Action.SET_WAR)
        self.assertIn("Posture non publiée dans ce rapport.", html)
        self.assertIn("Phase 1", html)
        self.assertNotIn('name="cible"', html)
        self.assertNotIn('name="quantite"', html)
        self.post(app, war)
        move, _ = self.fields(app, Action.MOVE)
        self.post(app, dict(move, cible="B0"))
        self.assertIsNone(game.receipt("compte-A", 4))
        first = self.page(app)
        self.assertIn("Mettre en guerre · flotte FA", first)
        self.assertIn('data-monde="N"', first)
        form, _ = get_form(first, operation="apercu")
        self.post(app, form)
        preview = self.page(app, "/ordres?monde=N#apercu")
        self.assertIn("La posture sera appliquée à la phase 1.", preview)
        self.assertIn("Aucune capture garantie.", preview)
        form, _ = get_form(self.page(app, "/depot"))
        self.post(app, form, "/depot")
        self.assertEqual(game.receipt("compte-A", 4).order_count, 2)
        self.assertNotIn(" · En guerre", self.page(app, "/rapport?monde=N"))
        self.publish(game, 4, H)
        a = game.report("compte-A")
        b = game.report("compte-B")
        self.assertEqual(a.knowledge.own_fleets, (OwnPosturedFleet("FA", "B0", 3, 1, 0, False),))
        self.assertFalse(any("peaceful" in asdict(f) for f in b.foreign_fleets))
        self.assertIn("B0", a.captures)
        own = self.page(app, "/rapport?monde=B0")
        foreign = self.page(app, "/rapport?monde=B0", "compte-B")
        self.assertIn("FA · 3 VC + 1 VT · 0 MP en cargaison · En guerre", own)
        self.assertIn("FA · A · 4 vaisseaux au total", foreign)
        self.assertNotIn(" · En guerre", foreign)
        self.assertNotIn(" · En guerre", self.page(app, "/rapport?tour=3&monde=N"))
        with DurableGame.reopen(self.db, clock=self.clock) as reopened:
            self.assertEqual(reopened.report("compte-A"), a)
            next_deadline = H + timedelta(days=1)
            open_next(reopened, 4, next_deadline, "capture-p4")
            continued = create_app(reopened, clock=self.clock, enable_submissions=True)
            peace, html = self.fields(continued, Action.SET_PEACE, "/ordres?monde=B0")
            self.assertIn("Dernière posture publiée · en guerre.", html)
            self.post(continued, peace)
            form, _ = get_form(self.page(continued, "/depot"))
            self.post(continued, form, "/depot")
            self.publish(reopened, 5, next_deadline)
            self.assertTrue(reopened.report("compte-A").knowledge.own_fleets[0].peaceful)
            self.assertEqual(record(reopened.report("compte-A").knowledge.worlds, "B0").details.owner, "A")

    def test_invalid_posture_and_old_report_are_not_a_target_lookup(self):
        game, app = self.start()
        form, _ = self.fields(app, Action.SET_WAR)
        for fields in ({"sujet": "FB"}, {"sujet": "inconnue"}, {"cible": "FA"},
                       {"quantite": ""}, {"rapport": "2"}):
            self.post(app, dict(form, **fields), status="404 Not Found")
        self.post(app, form, account="compte-B", status="404 Not Found")
        self.assertIsNone(game.receipt("compte-A", 4))

    def test_opposite_postures_are_blocking_and_do_not_get_deposited(self):
        game, app = self.start()
        form, _ = self.fields(app, Action.SET_WAR)
        self.post(app, form)
        form, _ = self.fields(app, Action.SET_PEACE)
        self.post(app, form)
        self.assertIn("Choisissez une seule posture pour cette flotte.", self.page(app))
        form, _ = get_form(self.page(app, "/depot"))
        self.post(app, form, "/depot", status="422 Unprocessable Entity")
        self.assertIsNone(game.receipt("compte-A", 4))

    def test_legacy_profile_keeps_forms_and_dto_out(self):
        game, app = self.start(replace(STATE, profile=COMBAT_CHAINS_PROFILE))
        self.assertNotIn('value="mettre_flotte_en_guerre"', self.page(app))
        self.publish(game, 4, H)
        self.assertEqual(type(game.report("compte-A").knowledge.own_fleets[0]), OwnFleet)
