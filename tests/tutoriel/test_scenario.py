"""Les ordres conseillés donnent les résultats et les quantités expliqués dans le guide."""

from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.regles.orders import Action, Order
from nebula.site.game_source import GameSource
from nebula.tutoriel.games import Games
from nebula.tutoriel.scenario import ACCOUNT, OPPONENT
from nebula.tutoriel.scenarios import general


class GeneralTests(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory())) / "tutoriels"
        games = Games(folder, GameSource, lambda: datetime(2027, 1, 1, tzinfo=timezone.utc), "")
        self.game = self.enterContext(games.session("lecteur", general)).open()
        self.source = self.game.source

    def _steps(self):
        report = self.source.report(ACCOUNT)
        account = self.source.turn_account(ACCOUNT, report.knowledge.turn)
        return general.steps(report, account, self.source.player_turn(ACCOUNT))

    def _play(self, number, orders):
        if orders:
            result = self.source.submit(ACCOUNT, number, orders)
            self.assertIsNotNone(result.receipt, result.review)
        self.game.play(number)
        return self.source.report(ACCOUNT), self.source.turn_account(ACCOUNT, number)

    def _guided_turn(self, number):
        steps = self._steps()
        self.assertTrue(all(step.why and step.hint and step.solution for step in steps))
        orders = tuple(step.order for step in steps if step.order)
        self.assertEqual(orders, general.advice(number))
        report, account = self._play(number, orders)
        self.assertEqual(tuple(o.order for o in account.orders if o.applied), orders)
        self.assertEqual(report.score.total, (92, 187, 293, 402, 515, 637)[number - 1])
        return report, account

    def _world(self, ident):
        view = self.source.report(ACCOUNT).knowledge
        return next(w.details for w in view.worlds if w.id == ident and w.seen_turn == view.turn)

    def _fleet(self):
        return next(f for f in self.source.report(ACCOUNT).knowledge.own_fleets if f.id == "101")

    def _orders(self):
        return tuple(step.order for step in self._steps() if step.order)

    def _instruction(self, action):
        return next(step for step in self._steps() if step.order and step.order.action == action)

    def test_les_six_tours_du_monde_de_depart_au_classement(self):
        self.assertEqual(self._world("1").active, 30)
        self.assertIn("30 industries actives", self._steps()[0].why)
        report, account = self._guided_turn(1)
        self.assertEqual(report.captures, ("2", "3", "8"))
        self.assertEqual([f.world for f in account.facts if f.kind == "capture_emigration"], ["2", "3", "8"])
        self.assertEqual((self._fleet().world, self._fleet().vc), ("2", 8))
        self.assertEqual((self._world("1").mp, self._world("1").active), (21, 21))
        self.assertEqual((self._world("2").mining_capacity, self._world("2").mp), (8, 6))
        self.assertEqual(dict(report.score.motives),
                         {"populations": 11, "industries": 39, "industries_actives": 30, "capacite_miniere": 12})
        self.assertIn("92 points, dont 30", self._steps()[0].why)
        self.assertFalse(report.foreign_fleets)
        self.assertNotIn("2", self.source.report(OPPONENT).captures)
        self.assertIn("Chargez 6 MP", self._instruction(Action.LOAD_MP).title)
        self._guided_turn(2)
        self.assertEqual((self._fleet().world, self._fleet().cargo_mp), ("1", 6))
        self.assertEqual((self._world("1").active, self._world("2").mp, self._world("3").vi), (23, 8, 1))
        self.assertIn("Déchargez 6 MP", self._instruction(Action.UNLOAD_MP).title)
        self._guided_turn(3)
        self.assertEqual((self._fleet().cargo_mp, self._world("1").mp, self._world("1").active), (0, 31, 30))
        self.assertEqual((self._world("2").industries, self._world("3").vp), (6, 1))
        report, _ = self._guided_turn(4)
        self.assertEqual((self._world("2").industries, self._world("2").active), (7, 7))
        self.assertTrue(self._fleet().peaceful)
        self.assertEqual(self._world("3").owner, "Astre")
        self.assertNotIn("3", self.source.report(OPPONENT).captures)
        self.assertEqual([(f.id, f.world) for f in report.foreign_fleets], [("111", "3")])
        self.assertFalse(report.knowledge.encounters)
        self.assertFalse(self.source.report(OPPONENT).knowledge.encounters)
        self.assertNotIn("112", str(self._steps()))
        report, account = self._guided_turn(5)
        self.assertEqual((self._world("1").industries, self.source.own_fiche(ACCOUNT).player.att), (31, 1))
        self.assertEqual([(f.world, f.amount) for f in account.facts if f.kind == "perte_vc_embuscade"], [("3", 2)])
        self.assertIn("perdu 2 VC", self._steps()[0].why)
        self.assertEqual((self._fleet().world, self._fleet().vc, self._fleet().peaceful), ("4", 6, True))
        self.assertEqual(report.knowledge.encounters, ("Éclipse",))
        self.assertEqual(self.source.report(OPPONENT).knowledge.encounters, ("Astre",))
        self.assertEqual(self._world("4").owner, "Éclipse")
        research = self._instruction(Action.RESEARCH_ATT)
        self.assertIn("Investissez 5 UP", research.title)
        self.assertIn("3 à 4 touches", research.why)
        report, account = self._guided_turn(6)
        self.assertFalse(self._fleet().peaceful)
        self.assertEqual({f.subject: f.amount for f in account.facts if f.kind == "perte_vc_combat"},
                         {"101": 2, "112": 4})
        self.assertEqual((self._fleet().vc, self._world("4").owner, report.captures), (4, "Astre", ("4",)))
        self.assertEqual([(s.player, s.total) for s in self.source.final_standings(ACCOUNT)],
                         [("Astre", 637), ("Éclipse", 403)])
        self.assertIn("pris le monde 4", general.finish(report, account))
        self.assertIn("637 points", general.finish(report, account))
        self.assertIsNotNone(self.source.replay(ACCOUNT, 5))

    def test_tout_depenser_en_vaisseaux_freine_la_production_du_tour_suivant(self):
        *settlers, build, move = general.advice(1)
        report, _ = self._play(1, (*settlers, replace(build, amount=27), move))
        self.assertEqual((self._world("1").mp, self._world("1").active), (2, 2))
        self.assertEqual(report.score.delta, 73)
        self.assertIn("73 points, dont 11", self._steps()[0].why)

    def test_sans_protection_la_flotte_adverse_prend_le_monde_3(self):
        self._guided_turn(1)
        for number in (2, 3):
            orders = tuple(o for o in general.advice(number) if o.action not in (Action.BUILD_VI, Action.BUILD_VP))
            self._play(number, orders)
        report, _ = self._play(4, general.advice(4))
        self.assertIn("3", self.source.report(OPPONENT).captures)
        # Astre n'a plus de vaisseau sur ce monde. Son dernier renseignement précède la prise.
        frontier = next(w for w in report.knowledge.worlds if w.id == "3")
        self.assertEqual((frontier.seen_turn, frontier.details.owner), (3, "Astre"))
        self.assertNotIn("Éclipse", str(self._steps()))

    def test_sans_recherche_un_vaisseau_survit_et_le_monde_reste_dispute(self):
        for number in range(1, 6):
            self._guided_turn(number)
        _, war, fire = general.advice(6)
        report, account = self._play(6, (war, fire))
        self.assertEqual([f.amount for f in account.facts if f.kind == "perte_vc_combat" and f.subject == "112"], [3])
        # Une flotte en guerre dans chaque camp rend le monde neutre.
        self.assertIsNone(self._world("4").owner)
        self.assertNotIn("4", report.captures)
        self.assertNotIn("pris le monde 4", general.finish(report, account))

    def test_un_niveau_attaque_deja_acquis_ne_se_paie_pas_deux_fois(self):
        for number in range(1, 5):
            self._guided_turn(number)
        research, war, fire = general.advice(6)
        self._play(5, (*general.advice(5), replace(research, id="o003")))
        self.assertEqual(self.source.own_fiche(ACCOUNT).player.att, 2)
        orders = self._orders()
        self.assertEqual(orders, (war, fire))
        report, _ = self._play(6, orders)
        self.assertIn("4", report.captures)

    def test_un_transport_profite_de_la_recherche_en_cargaison(self):
        *settlers, build, move = general.advice(1)
        transport = replace(build, action=Action.BUILD_VT, amount=1)
        research = Order("o005", "Astre", Action.RESEARCH_CAR, "1", amount=10)
        self._play(1, (*settlers, transport, research, replace(move, id="o006")))
        self.assertEqual(self.source.player_turn(ACCOUNT).own_car, 2)
        self.assertIn("2 MP", self._instruction(Action.LOAD_MP).title)
        self.assertIn("Chaque VT porte 2 MP", self._instruction(Action.LOAD_MP).why)
        self._play(2, self._orders())
        self.assertEqual(self._fleet().cargo_mp, 2)

    def test_un_seul_vaisseau_ne_recoit_pas_une_consigne_impossible(self):
        *settlers, build, move = general.advice(1)
        self._play(1, (*settlers, replace(build, amount=1), move))
        for number, action in ((2, Action.LOAD_MP), (3, Action.UNLOAD_MP)):
            step = self._instruction(action)
            self.assertEqual(step.order.amount, 1)
            self.assertIn("1 MP", step.title)
            self._play(number, self._orders())
        self._play(4, self._orders())
        # La flotte adverse est visible au monde 3, mais son ordre reste inconnu.
        report, account = self._play(5, self._orders())
        self.assertTrue(any(f.kind == "perte_vc_embuscade" and f.amount == 1 for f in account.facts))
        self.assertFalse(account.orders[-1].applied)
        self.assertIn("perdu 1 VC", self._steps()[0].why)
        self.assertNotIn("112", {f.id for f in report.foreign_fleets})
        self.assertNotIn("112", str(self._steps()))
        self.assertTrue(all(step.order is None for step in self._steps()))
        self._play(6, ())
        self.assertIsNotNone(self.source.final_standings(ACCOUNT))

    def test_la_flotte_partie_ailleurs_peut_rejoindre_la_mine_avant_de_charger(self):
        *orders, move = general.advice(1)
        self._play(1, (*orders, replace(move, target="3")))
        self.assertFalse(any(s.order and s.order.action == Action.LOAD_MP for s in self._steps()))
        route = self._instruction(Action.MOVE).order
        self.assertEqual((route.subject, route.target), ("101", "2"))
        self._play(2, (route,))
        self.assertEqual(self._fleet().world, "2")
        self.assertEqual(self._instruction(Action.LOAD_MP).order.amount, 6)
        self._play(3, self._orders())
        self.assertEqual((self._fleet().world, self._fleet().cargo_mp), ("1", 6))
        self.assertEqual(self._instruction(Action.UNLOAD_MP).order.amount, 6)
        self._play(4, self._orders())
        self.assertEqual(self._fleet().cargo_mp, 0)

    def test_une_livraison_oubliee_reste_proposee_au_tour_suivant(self):
        self._guided_turn(1)
        self._guided_turn(2)
        _, industry, guard = general.advice(3)
        self._play(3, (industry, guard))
        self.assertEqual((self._fleet().cargo_mp, self._world("1").active), (6, 25))
        self.assertEqual(self._instruction(Action.UNLOAD_MP).order.amount, 6)
        self._play(4, self._orders())
        self.assertEqual((self._fleet().cargo_mp, self._world("1").active), (0, 30))

    def test_une_flotte_revenue_vide_ne_recoit_pas_de_consigne_de_livraison(self):
        self._guided_turn(1)
        _, move, guard = general.advice(2)
        self._play(2, (move, guard))
        self.assertEqual(self._fleet().world, "1")
        self.assertTrue(all(step.order is None for step in self._steps()))
        self.assertIn("refaire le tour précédent", self._steps()[0].solution)

    def test_les_tours_libres_et_les_absences_finissent_aussi(self):
        # L'adversaire ne peut pas viser une flotte qui n'a jamais quitté le monde de départ.
        self._play(1, (Order("libre", "Astre", Action.BUILD_VP, "1", amount=3),))
        self.assertEqual(self._world("1").vp, 4)
        for number in range(2, general.TURNS + 1):
            self.assertNotIn("112", str(self._steps()))
            self.assertNotIn("Éclipse", str(self._steps()))
            report, account = self._play(number, ())
            self.assertIsNone(account.receipt)
        self.assertIsNotNone(self.source.final_standings(ACCOUNT))
        self.assertNotIn("tiré", general.finish(report, account))
        self.assertIsNone(self.source.receipt(OPPONENT, 6))
