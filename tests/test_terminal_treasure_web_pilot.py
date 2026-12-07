"""Finale privée T09i, R02 III.6, VI.3, VIII.1 et décisions D22 à D26."""

from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from nebula.arbitration_replay import ReplayError, capture_replay, replay
from nebula.coloniser import Action
from nebula.durable import DurabilityError, DurableGame
from nebula.local_pilot import next_snapshot
from nebula.publication import OwnArchive, PublishedTreasureReport
from nebula.treasure_inventory import OrdinaryTreasure
from nebula.turns import TurnFlowError
from nebula.web import create_app
from test_own_treasure_publication import DIAMOND, FOREIGN, GROUND, NEUTRAL, STATE as WEB_STATE, create_game
from test_pilot_end_to_end import get_form, request
from test_treasure_web_pilot import order_form
from test_turns import H, TICK


A, B, C = "compte-A", "compte-B", "compte-C"
ACCOUNTS = (A, B, C)
PRIOR, FINAL = 4, 5

# Les douze pièces au sol ne constituent aucune famille. La Couronne royale
# appartient aux deux catégories recherchées d'A (deux couronnes et un
# seul trésor royal dans le catalogue). La Statue ancienne neutre interdit
# à B de compléter ses deux catégories, quelle que soit l'issue du transfert.
ROYAL_CROWN = replace(GROUND[0], id="couronne-royale-a-transferer", noun="couronne", adjective="royal")
ANCIENT_CROWN = replace(FOREIGN, id="couronne-ancienne-secrete", noun="couronne", adjective="ancien")
NEUTRAL_STATUE = replace(NEUTRAL, noun="statue", adjective="ancien")
MUSEUM = (
    ROYAL_CROWN,
    *(replace(t, adjective=f"adjectif-{index:02}") for index, t in enumerate(GROUND[1:], 1) if t.noun != "couronne"),
    OrdinaryTreasure("bouclier-prive", ROYAL_CROWN.location, "N", "bouclier", "vert"),
)
STATE = replace(WEB_STATE, final_turn=FINAL, treasures=tuple(sorted(
    (*MUSEUM, ANCIENT_CROWN, NEUTRAL_STATUE, DIAMOND), key=lambda t: t.id,
)))

# R02 VI.1, III.6, VI.3 et D22–D24, sans faire appel au calcul du moteur.
# A contrôle P (35 hab., 35 industries actives et non minières) : 3+35+35.
# C ne contrôle que H (10 hab., sans industrie) : 1. B n'a pas de barème
# territorial. Au tour 4 : A=73+5, B=12×15+30+100. Le dernier tour
# donne à A 73+5+15+500+500 et à B 11×15+30. B perd les deux motifs
# du musée, mais conserve ses points déjà acquis au tour précédent.
PRIOR_TOTAL = {A: 78, B: 310, C: 1}
FINAL_DELTA = {A: 1093, B: 195, C: 1}
FINAL_TOTAL = {A: 1171, B: 505, C: 2}
FINAL_RANK = {A: 1, B: 2, C: 3}
PRIOR_N = "/rapport?tour=4&monde=N"
FINAL_N = "/rapport?tour=5&monde=N"


class TerminalTreasureWebPilot(TestCase):
    def test_transfert_terminal_classement_prive_et_rejeu_hors_base(self):
        now = H - TICK
        clock = lambda: now

        def web(game):
            return create_app(game, enable_submissions=True, enable_archive=True, clock=clock)

        self.assertEqual(len(MUSEUM), 12)
        with TemporaryDirectory() as folder:
            db = Path(folder) / "finale-web.sqlite"
            with create_game(db, clock, STATE) as game:
                now = H
                game.close(PRIOR)
                game.prepare_draws(PRIOR, {})
                game.resolve(PRIOR)
                game.publish(PRIOR)
                prior = {account: game.report(account, PRIOR) for account in ACCOUNTS}
                self.assertEqual({account: report.score.total for account, report in prior.items()}, PRIOR_TOTAL)
                self.assertEqual(prior[B].museum_worlds, ("N",))
                self.assertEqual(dict(prior[B].score.motives), {
                    "tresors_ordinaires": 180, "tresors_speciaux": 30, "tresors_musees": 100,
                })
                self.assertGreater(prior[B].score.total, prior[A].score.total)

                initial = next_snapshot(game, PRIOR, "finale-web-5")
                self.assertEqual(initial.treasures, STATE.treasures)
                game.open(initial, H + TICK)
                app = web(game)
                pending_museum = self.page(app, PRIOR_N, B)
                self.assertIn("Couronne royale", pending_museum)
                self.assertIn("<strong>Musée</strong>", pending_museum)
                self.assertNotIn("Couronne ancienne", pending_museum)
                self.assertNotIn("Couronne royale", self.page(app, PRIOR_N, A))
                self.assert_unpublished(app)
                confirmation, load = self.deposit_terminal_transfer(app, game)
                self.assertEqual(self.page(app, PRIOR_N, B), pending_museum)

                now = H + TICK
                game.close(FINAL)
                game.prepare_draws(FINAL, {})
                game.resolve(FINAL)
                self.assert_unpublished(app)
                historical_body = self.page(app, PRIOR_N, B)
                self.assertIn("Couronne royale", historical_body)
                self.assertIn("<strong>Musée</strong>", historical_body)
                self.assertNotIn("Charger sur une flotte", historical_body)
                expected = game._read()[0]._publication._resolved[FINAL].result
                self.assertFalse(expected.draws)
                with self.assertRaisesRegex(ReplayError, "tour_non_publie"):
                    capture_replay(game, FINAL)
                with patch.object(DurableGame, "_write_row", side_effect=sqlite3.OperationalError("panne fictive")):
                    with self.assertRaisesRegex(DurabilityError, "ecriture_impossible"):
                        game.publish(FINAL)
                self.assert_unpublished(app)

            with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                with DurableGame.reopen(db, clock=clock) as game:
                    app = web(game)
                    self.assert_unpublished(app)
                    game.resolve(FINAL)
                    game.publish(FINAL)
                    with patch("nebula.publication.project_report", side_effect=AssertionError("rapport recalculé")):
                        game.publish(FINAL)
                    self.assert_final_reports(app, game, prior)
                    for account in ACCOUNTS:
                        self.page(app, "/ordres", account, "404 Not Found")
                        self.page(app, "/ordres?rapport=4", account, "404 Not Found")
                        self.page(app, "/depot", account, "404 Not Found")
                    self.assertEqual(request(app, "/ordres", B, load)[0], "404 Not Found")
                    self.assertEqual(request(app, "/depot", B, confirmation)[0], "404 Not Found")
                    archived_receipt = self.page(app, "/depot?rapport=4&tour=5", B)
                    self.assertIn("Nombre d’ordres</dt><dd>1", archived_receipt)
                    self.assertNotIn("Confirmer l’envoi", archived_receipt)
                    for stranger in ("compte-intrus", "B", None):
                        self.page(app, FINAL_N, stranger, "404 Not Found")
                        self.page(app, "/archive", stranger, "404 Not Found")
                    self.page(app, "/archive?joueur=B", A, "404 Not Found")
                    self.page(app, "/rejeu", B, "404 Not Found")
                    with self.assertRaisesRegex(TurnFlowError, "tour_final_hors_tranche"):
                        next_snapshot(game, FINAL, "hors-finale")
                    dossier = capture_replay(game, FINAL)
                with DurableGame.reopen(db, clock=clock) as game:
                    self.assertEqual(game.own_archive(A), OwnArchive(FINAL, "A", 1, 1171, False, (5, 4, 3)))
                    self.assertEqual(game.report(B, PRIOR), prior[B])

            db.unlink()
            self.assertFalse(db.exists())
            self.assertEqual(replay(dossier), expected)

    def page(self, app, route, account, expected="200 OK"):
        status, _, html = request(app, route, account)
        self.assertEqual(status, expected, route)
        for account_id in (*ACCOUNTS, "compte-intrus"):
            self.assertNotIn(account_id, html)
        self.assertNotIn(NEUTRAL_STATUE.id, html)
        self.assertNotIn("Statue ancienne", html)
        return html

    def assert_unpublished(self, app):
        for account in ACCOUNTS:
            self.page(app, FINAL_N, account, "404 Not Found")
            self.page(app, "/archive", account, "404 Not Found")
            current = self.page(app, "/rapport", account)
            self.assertIn("Rapport du tour 04", current)
            self.assertIn(f"{PRIOR_TOTAL[account]} points", current)
            self.assertNotIn("Bonus final", current)

    def deposit_terminal_transfer(self, app, game):
        entry = f"/ordres?rapport=4&monde=N&tresor={ROYAL_CROWN.id}"
        partial = self.page(app, entry, B)
        self.assertNotIn("Envoyer mes ordres", partial)
        load = dict(order_form(partial, Action.LOAD_TREASURE, ROYAL_CROWN.id), cible="FA")
        self.assertEqual(request(app, "/ordres", B, load)[0], "303 See Other")
        orders = self.page(app, "/ordres?rapport=4", B)
        self.assertIn("Charger Couronne royale sur la flotte FA", orders)
        verification, _ = get_form(orders, field="verifier")
        status, _, check = request(app, "/depot", B, verification)
        self.assertEqual(status, "200 OK")
        self.assertIn("1 ordre pour le tour 05", check)
        self.assertIsNone(game.receipt(B, FINAL))
        confirmation, _ = get_form(check, field="confirmation_envoi")
        self.assertEqual(request(app, "/depot", "compte-intrus", confirmation)[0], "404 Not Found")
        self.assertEqual(request(app, "/depot", B, confirmation)[0], "303 See Other")
        self.assertEqual(game.receipt(B, FINAL).order_count, 1)
        return confirmation, load

    def assert_final_reports(self, app, game, prior):
        reports = {account: game.report(account, FINAL) for account in ACCOUNTS}
        for account, report in reports.items():
            self.assertIs(type(report), PublishedTreasureReport)
            self.assertEqual((report.score.total, report.score.delta), (FINAL_TOTAL[account], FINAL_DELTA[account]))
            self.assertEqual(game.report(account, PRIOR), prior[account])
            self.assertEqual(
                game.own_archive(account),
                OwnArchive(FINAL, report.knowledge.player, FINAL_RANK[account], FINAL_TOTAL[account], False, (5, 4, 3)),
            )
            archive = self.page(app, "/archive", account)
            self.assertIn(f"<dd>Place {FINAL_RANK[account]}</dd>", archive)
            self.assertIn(f"<dt>Points</dt><dd>{FINAL_TOTAL[account]}</dd>", archive)
            self.assertIn('href="/rapport?tour=4">Tour 04', archive)
            self.assertNotIn("<form", archive)
            for other in ACCOUNTS:
                if other != account:
                    self.assertNotIn(f"<dt>Points</dt><dd>{FINAL_TOTAL[other]}</dd>", archive)
                    self.assertNotIn(f"<dt>Mon pseudonyme</dt><dd>{reports[other].knowledge.player}</dd>", archive)
            for private in (ROYAL_CROWN.id, ANCIENT_CROWN.id, "Couronne royale", "Petit diamant"):
                self.assertNotIn(private, archive)

        a_report, b_report = (reports[account] for account in (A, B))
        self.assertEqual(dict(a_report.score.motives), {
            "populations": 3, "industries": 35, "industries_actives": 35, "capacite_miniere": 0,
            "tresors_ordinaires": 20, "bonus_final_collections": 1000,
        })
        self.assertEqual(dict(b_report.score.motives), {"tresors_ordinaires": 165, "tresors_speciaux": 30})
        self.assertEqual(b_report.museum_worlds, ())
        received = next(piece for piece in a_report.own_treasures if piece.id == ROYAL_CROWN.id)
        self.assertEqual((received.holder, received.world, received.location), ("FA", "N", ANCIENT_CROWN.location))
        self.assertEqual({piece.id for piece in b_report.own_treasures}, {DIAMOND.id, *(x.id for x in MUSEUM[1:])})
        self.assertFalse(a_report.orders)
        self.assertFalse(reports[C].orders)
        self.assertEqual([(order.phase, order.applied) for order in b_report.orders], [("12", True)])

        a_view, b_view, c_view = (self.page(app, FINAL_N, account) for account in ACCOUNTS)
        self.assertIn("<h5>Flotte FA</h5><ul><li>Couronne ancienne</li><li>Couronne royale</li>", a_view)
        self.assertIn("Bonus final des collections · +1000", a_view)
        self.assertNotIn("Petit diamant", a_view)
        self.assertNotIn("Résultats de vos ordres", a_view)
        self.assertIn("Trésors ordinaires · +165", b_view)
        self.assertIn("Petit diamant", b_view)
        self.assertIn("phase 12 · appliqué", b_view)
        self.assertNotIn("Couronne royale", b_view)
        self.assertNotIn("Couronne ancienne", b_view)
        self.assertNotIn("Musée", b_view)
        self.assertNotIn("Bonus final", b_view)
        self.assertNotIn("Couronne", c_view)
        self.assertNotIn("Petit diamant", c_view)
        self.assertNotIn("Résultats de vos ordres", c_view)
        for account, html in zip(ACCOUNTS, (a_view, b_view, c_view)):
            self.assertIn(f"<p>{FINAL_TOTAL[account]} points · +{FINAL_DELTA[account]} ce tour</p>", html)
            for other in ACCOUNTS:
                if other != account:
                    self.assertNotIn(f"<p>{FINAL_TOTAL[other]} points · ", html)
            self.assertNotIn('href="/ordres', html)
            self.assertNotIn("<form", html)

        historic_a, historic_b = (self.page(app, PRIOR_N, account) for account in (A, B))
        self.assertNotIn("Couronne royale", historic_a)
        self.assertIn("Couronne royale", historic_b)
        self.assertIn("<strong>Musée</strong>", historic_b)
        self.assertIn("Musées · +100", historic_b)
        self.assertNotIn("phase 12 · appliqué", historic_b)
        for html in (historic_a, historic_b):
            self.assertNotIn("Bonus final", html)
            self.assertNotIn('href="/ordres', html)
