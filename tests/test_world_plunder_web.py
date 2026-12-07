"""Le pillage suit le brouillon, le dépôt et la publication existants."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from nebula.coloniser import Action, PIRACY_PROFILE, PIRATE_PLUNDER_PROFILE, WORLD_NAMING_PROFILE
from nebula.durable import DurableGame
from nebula.durable_drafts import DurableDraftStore
from nebula.local_pilot import open_next
from nebula.publication import PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_observation_research_turn import A_REPORT, B_REPORT, prior_view
from test_pilot_end_to_end import get_form, request
from test_radar_projection import change
from test_research_turn import MEMBERS
from test_turns import H, TICK
from test_world_plunder_turn import MINE


ACCOUNT = "compte-A"
ACTION = Action.PLUNDER_WORLD.value
PATH = "/ordres?monde=A0"
REPORT = "/rapport?monde=A0"


def reports(state):
    return tuple(PublishedReport(prior_view(prior, state, player.role))
                 for prior, player in zip((A_REPORT, B_REPORT), state.players))


class WorldPlunderWebTests(TestCase):
    def status(self, app, path, fields=None, *, expected="200 OK", account=ACCOUNT):
        status, _, page = request(app, path, account, fields)
        self.assertEqual(status, expected)
        return page

    def test_visible_private_form_preview_and_result_then_recovery_blocks_next_deposit(self):
        now = H - TICK
        clock = lambda: now
        turn = MINE.turn
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            store = DurableDraftStore.create(root / "brouillons.sqlite")
            with DurableGame.create(root / "jeu.sqlite", MEMBERS, reports(MINE), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(MINE, H)) as game:
                app = create_app(game, drafts=store, clock=clock, enable_submissions=True)
                page = self.status(app, PATH)
                form, html = get_form(page, operation="ajouter", action=ACTION)
                self.assertIn("Piller le monde", html)
                self.assertIn("coûte 40 points", html)
                for invalid in (dict(form, sujet="monde inconnu"), dict(form, cible="A0"), dict(form, quantite=1)):
                    self.status(app, "/ordres", invalid, expected="404 Not Found")

                self.status(app, "/ordres", form, expected="303 See Other")
                page = self.status(app, PATH)
                self.assertIn('<div class="order-group" data-monde="A0">', page)
                self.assertIn("Piller A0", page)
                self.assertNotIn("Piller A0", self.status(app, "/ordres", account="compte-B"))
                overview, _ = get_form(page, operation="apercu")
                self.status(app, "/ordres", overview, expected="303 See Other")
                page = self.status(app, PATH)
                self.assertIn("Le monde doit aussi avoir récupéré", page)
                self.assertIsNone(game.receipt(ACCOUNT, turn))
                self.assertNotIn("Pillages observés", self.status(app, REPORT))

                deposit, _ = get_form(self.status(app, "/depot"))
                self.status(app, "/depot", deposit, expected="303 See Other")
                self.assertEqual(game.receipt(ACCOUNT, turn).order_count, 1)
                now = H
                game.close(turn)
                game.prepare_draws(turn, {})
                game.resolve(turn)
                self.assertNotIn("Pillages observés", self.status(app, REPORT))
                game.publish(turn)
                published = self.status(app, REPORT)
                self.assertIn("<dt>Population</dt><dd>21</dd>", published)
                self.assertIn("<dt>Pillages observés</dt><dd>1</dd>", published)
                self.assertIn("lors de l’observation</dt><dd>4</dd>", published)
                self.assertIn("Pillages · -40", published)
                self.assertNotIn("Pillages observés", self.status(app, REPORT, account="compte-B"))
                self.assertNotIn("Pillages observés", self.status(app, "/rapport?tour=3&monde=A0"))

                open_next(game, turn, H + timedelta(hours=1), "tour-suivant")
                form, _ = get_form(self.status(app, PATH), operation="ajouter", action=ACTION)
                self.status(app, "/ordres", form, expected="303 See Other")
                page = self.status(app, PATH)
                self.assertIn("Le dernier rapport indique que ce monde ne sera pas rétabli", page)
                deposit, _ = get_form(self.status(app, "/depot"))
                refused = self.status(app, "/depot", deposit, expected="422 Unprocessable Entity")
                self.assertIn("Le dernier rapport indique que ce monde ne sera pas rétabli", refused)
                self.assertIsNone(game.receipt(ACCOUNT, turn + 1))

    def test_previous_profile_accepts_neither_form_nor_direct_request(self):
        state = replace(MINE, profile=WORLD_NAMING_PROFILE, players=(
            replace(MINE.players[0], role="empereur"), MINE.players[1],
        ))
        clock = lambda: H - TICK
        with TemporaryDirectory() as temporary:
            with DurableGame.create(Path(temporary) / "jeu.sqlite", MEMBERS, reports(state), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(state, H)) as game:
                app = create_app(game, clock=clock, enable_submissions=True)
                page = self.status(app, PATH)
                self.assertNotIn(f'value="{ACTION}"', page)
                overview, _ = get_form(page, operation="apercu")
                self.status(app, "/ordres", dict(overview, operation="ajouter", action=ACTION, sujet="A0"),
                            expected="404 Not Found")

    def test_pirate_uses_the_same_form_but_brand_new_profile_only_can_deposit(self):
        pirate = replace(MINE.players[0], role="pirate")
        for profile in (PIRATE_PLUNDER_PROFILE, PIRACY_PROFILE):
            with self.subTest(profile=profile), TemporaryDirectory() as temporary:
                state = replace(MINE, profile=profile, players=(pirate, MINE.players[1]))
                now = H - TICK
                clock = lambda: now
                with DurableGame.create(Path(temporary) / "jeu.sqlite", MEMBERS, reports(state), clock=clock,
                                        mode=Mode.AUTOMATED, first_turn=(state, H)) as game:
                    app = create_app(game, clock=clock, enable_submissions=True)
                    form, html = get_form(self.status(app, PATH), operation="ajouter", action=ACTION)
                    self.assertEqual("Le Pirate marque des points" in html, profile == PIRATE_PLUNDER_PROFILE)
                    self.status(app, "/ordres", form, expected="303 See Other")
                    deposit, _ = get_form(self.status(app, "/depot"))
                    self.assertIsNone(game.receipt(ACCOUNT, state.turn))
                    if profile == PIRACY_PROFILE:
                        refused = self.status(app, "/depot", deposit, expected="422 Unprocessable Entity")
                        self.assertIn("Le pillage de monde par le Pirate n’est pas activé", refused)
                        self.assertIsNone(game.receipt(ACCOUNT, state.turn))
                        continue

                    self.status(app, "/depot", deposit, expected="303 See Other")
                    self.assertEqual(game.receipt(ACCOUNT, state.turn).order_count, 1)
                    now = H
                    game.close(state.turn)
                    game.prepare_draws(state.turn, {})
                    game.resolve(state.turn)
                    self.assertNotIn("Pillages · +80", self.status(app, REPORT))
                    game.publish(state.turn)
                    page = self.status(app, REPORT)
                    self.assertIn("Pillages · +80", page)
                    self.assertIn("Flottes possédées · +", page)
                    self.assertIn("<dt>Population</dt><dd>21</dd>", page)
                    self.assertIn("<dt>Matières premières</dt><dd>7</dd>", page)
                    self.assertIn("Suspendue par le pillage", page)
                    self.assertNotIn("Pillages · +80", self.status(app, REPORT, account="compte-B"))

    def test_emperor_draft_can_be_submitted_and_published_mine_distinguishes_capacity_from_score(self):
        empire = replace(MINE, players=(replace(MINE.players[0], role="empereur"), MINE.players[1]))
        state = change(empire, "A0", possession_turns=3)
        now = H - TICK
        clock = lambda: now
        period = timedelta(hours=1)
        with TemporaryDirectory() as temporary:
            with DurableGame.create(Path(temporary) / "jeu.sqlite", MEMBERS, reports(state), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(state, H)) as game:
                app = create_app(game, clock=clock, enable_submissions=True)
                before = self.status(app, REPORT)
                self.assertIn("<dt>Capacité minière</dt><dd>3</dd>", before)
                self.assertNotIn("Suspendue par le pillage", before)
                form, html = get_form(self.status(app, PATH), operation="ajouter", action=ACTION)
                self.assertIn("aucun point de capacité à l’Empereur", html)
                self.status(app, "/ordres", form, expected="303 See Other")
                deposit, _ = get_form(self.status(app, "/depot"))
                self.status(app, "/depot", deposit, expected="303 See Other")
                self.assertEqual(game.receipt(ACCOUNT, state.turn).order_count, 1)

                for offset in range(5):
                    turn = state.turn + offset
                    now = H + offset * period
                    game.close(turn)
                    game.prepare_seed(turn, "98" * 32)
                    game.resolve(turn)
                    game.publish(turn)
                    page = self.status(app, REPORT)
                    if offset < 4:
                        capacity = 3 if offset < 3 else 4
                        self.assertIn(f"<dt>Capacité minière acquise</dt><dd>{capacity}</dd>", page)
                        self.assertIn("Suspendue par le pillage", page)
                        self.assertIn("<dt>Matières premières</dt><dd>7</dd>", page)
                        self.assertIn("Capacité minière · +0", page)
                        earlier = self.status(app, REPORT, account="compte-B")
                        self.assertNotIn("Suspendue par le pillage", earlier)
                        open_next(game, turn, now + period, f"suite-{turn}")
                    else:
                        self.assertIn("<dt>Capacité minière</dt><dd>4</dd>", page)
                        self.assertIn("<dt>Matières premières</dt><dd>11</dd>", page)
                        self.assertIn("Capacité minière · +4", page)
                        self.assertNotIn("Suspendue par le pillage", page)
                archive = self.status(app, f"/rapport?tour={state.turn}&monde=A0")
                self.assertIn("<dt>Capacité minière acquise</dt><dd>3</dd>", archive)
                self.assertIn("Capacité minière · +0", archive)
