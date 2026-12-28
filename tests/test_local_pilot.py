"""Pilote synthétique de plusieurs tours, sans transport ni vrai déploiement."""

from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from nebula.durable import DurableGame, DurabilityError
from galaxie_simple import generate_galaxy
from nebula.galaxy import GalaxySpec
from nebula.local_pilot import next_snapshot, open_next, provision_pilot
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.coloniser import (
    ALI_INTELLIGENCE_PROFILE, CONSTRUCTION_PROFILE, MP_LOADING_RIGHTS_PROFILE, PUBLISHED_NAMES_PROFILE,
    ROUTE_PROFILE, Action, Order, Snapshot, UnsupportedScenario,
)
from nebula.publication import PlayerAccessDenied
from nebula.published_names import PublishedNames
from nebula.runner import Progress, run_due
from nebula.turns import AuthorizationDenied, Mode, TurnFlowError
from test_turns import H, REFEREE, TICK


class LocalPilot(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "synthese.sqlite"
        self.now = H - TICK
        self.clock = lambda: self.now
        self.draft = generate_galaxy(GalaxySpec(18, 10, 50, 3), 99)
        names = ("A", "B", "C")
        entries = tuple(ChosenEntry("compte-" + name.lower(), (EntryChoice(
            "antiquaire" if name == "B" else "empereur", name, value),), 0)
                        for name, value in zip(names, (11, 12, 13)))
        settings = StartSettings("pilote-local", Resources(20, 20, 3, 9, 0),
                                 Resources(0, 0, 0, 0, 0), initial_rad=1, fleet_vc=1)
        self.start = freeze_start(self.draft, settings, entries, tuple(zip(names, self.draft.starts)))
        self.initial = Snapshot(settings.game, 1, "p1", CONSTRUCTION_PROFILE, self.start.final_turn,
                                self.start.players, self.start.worlds, self.start.fleets)

    def create(self, mode=Mode.REFEREED):
        game = DurableGame.create(self.db, dict(self.start.bindings), self.start.reports,
                                  clock=self.clock, mode=mode, referee=REFEREE)
        game.open(self.initial, H)
        return game

    def test_trois_tours_isoles_de_la_vue_zero_a_la_reprise_sans_doublon(self):
        with self.create() as game:
            for number in range(1, 4):
                deadline = H + timedelta(days=7*(number-1))
                self.now = deadline - TICK
                self.assertEqual(game.report("compte-a").knowledge.turn, number-1)
                game.submit("compte-a", number, ())
                game.submit("compte-b", number, ())
                if number != 2:
                    game.submit("compte-c", number, ())
                self.assertEqual(run_due(game, number, {}), Progress.WAIT_DEADLINE)
                self.now = deadline
                self.assertEqual(run_due(game, number, {}), Progress.WAIT_APPROVAL)
                batch = game.close(number)
                self.assertEqual(batch.onr, ("C",) if number == 2 else ())
                with self.assertRaises(AuthorizationDenied):
                    game.authorize("compte-a", batch.reference, "Interdit")
                game.authorize(REFEREE, batch.reference, "Pilote fictif")
                self.assertEqual(run_due(game, number, {}), Progress.PUBLISHED)
                self.assertEqual(run_due(game, number), Progress.PUBLISHED)
                self.assertEqual(game.report("compte-b").knowledge.turn, number)
                with self.assertRaises(PlayerAccessDenied):
                    game.report("intrus", number)
                if number != 3:
                    state = open_next(game, number, deadline + timedelta(days=7), f"p{number+1}")
                    prior = game.report("compte-a", number)
                    self.assertEqual(prior.score.total, state.players[0].score)
                    self.assertEqual(open_next(game, number, deadline + timedelta(days=7), f"p{number+1}"), state)
        with DurableGame.reopen(self.db, clock=self.clock) as game:
            self.assertEqual(game.report("compte-a").knowledge.turn, 3)
            self.assertEqual(game.report("compte-a", 0), self.start.report("compte-a"))

    def test_pas_de_tour_suivant_avant_publication_ni_si_fin_hors_tranche(self):
        self.initial = replace(self.initial, final_turn=2)
        with self.create(Mode.AUTOMATED) as game:
            with self.assertRaisesRegex(TurnFlowError, "non_publi"):
                next_snapshot(game, 1, "p2")
            self.now = H
            self.assertEqual(run_due(game, 1, {}), Progress.PUBLISHED)
            with self.assertRaisesRegex(TurnFlowError, "final"):
                open_next(game, 1, H + timedelta(days=7), "p2")
            self.assertIsNone(game.player_turn("compte-a"))

    def test_tour_final_fixe_et_absent_de_la_vue_apres_reprise_sqlite(self):
        with self.create(Mode.AUTOMATED) as game:
            self.assertNotIn("final_turn", repr(asdict(game.player_turn("compte-a"))))
            self.now = H
            self.assertEqual(run_due(game, 1, {}), Progress.PUBLISHED)
            next_turn = next_snapshot(game, 1, "p2")
        with DurableGame.reopen(self.db, clock=self.clock) as game:
            self.assertEqual(next_turn.final_turn, self.start.final_turn)
            deadline = H + timedelta(days=7)
            for wrong in (next_turn.final_turn - 1, next_turn.final_turn + 1):
                with self.assertRaisesRegex(TurnFlowError, "tour_final_inchangeable"):
                    game.open(replace(next_turn, final_turn=wrong), deadline)
                self.assertIsNone(game.player_turn("compte-a"))
            game.open(next_turn, deadline)
            for account in ("compte-a", "compte-b"):
                self.assertNotIn("final_turn", repr(asdict(game.player_turn(account))))
                self.assertNotIn("final_turn", repr(asdict(game.report(account))))

    def provision(self, start=None, profile=CONSTRUCTION_PROFILE, referee=REFEREE):
        return provision_pilot(self.db, self.start if start is None else start, profile,
                               H, "rev-init", clock=self.clock, referee=referee)

    def test_gel_seul_sans_effet_et_publication_initiale_atomique(self):
        self.assertFalse(self.db.exists())
        with self.provision(profile=ROUTE_PROFILE) as game:
            self.assertEqual(game.report("compte-a"), self.start.report("compte-a"))
            self.assertEqual(game.report("compte-b"), self.start.report("compte-b"))
            self.assertNotEqual(game.report("compte-a"), game.report("compte-b"))
            with self.assertRaises(PlayerAccessDenied):
                game.report("A")
            window = game.player_turn("compte-a")
            self.assertEqual((window.number, window.deadline, window.profile), (1, H, ROUTE_PROFILE))
            self.assertNotIn("final_turn", repr(asdict(window)))
            self.assertNotIn("compte-b", repr(asdict(game.report("compte-a"))))
            self.assertIsNone(window.receipt)
            self.assertEqual(game.submit("compte-a", 1, ()).receipt.order_count, 0)
        with self.assertRaisesRegex(DurabilityError, "stockage_existant"):
            self.provision(profile=ROUTE_PROFILE)
        with DurableGame.reopen(self.db, clock=self.clock) as game:
            self.assertEqual(game.receipt("compte-a", 1).revision, 1)
            self.now = H
            self.assertEqual(run_due(game, 1, {}), Progress.WAIT_APPROVAL)
            batch = game.close(1)
            self.assertEqual(batch.onr, ("B", "C"))
            game.authorize(REFEREE, batch.reference, "Recette fictive")
            self.assertEqual(run_due(game, 1, {}), Progress.PUBLISHED)
            self.assertEqual(game.report("compte-a", 0), self.start.report("compte-a"))

    def test_amorce_les_profils_de_noms_et_les_droits_sans_reveler_d_annuaire(self):
        players = (("compte-a", "A"), ("compte-b", "B"), ("compte-c", "C"))
        profiles = (
            (PUBLISHED_NAMES_PROFILE, None, None),
            (MP_LOADING_RIGHTS_PROFILE, (), ()),
            (ALI_INTELLIGENCE_PROFILE, (), ()),
        )
        for pos, (profile, plunder, loading) in enumerate(profiles):
            with self.subTest(profile=profile):
                self.db = self.db.with_name(f"amorce-{pos}.sqlite")
                self.now = H - TICK
                with self.provision(profile=profile) as game:
                    for account, name in players:
                        report = game.report(account, 0)
                        self.assertEqual(report.known_names, PublishedNames(self.start.settings.game, 0, name, ()))
                        self.assertEqual(report.known_military, ())
                        self.assertEqual(report.knowledge, self.start.report(account).knowledge)
                        self.assertIsNone(self.start.report(account).known_names)
                    if loading == ():
                        order = Order("avant-rencontre", "A", Action.GRANT_LOAD_MP, "A", "B")
                        refused = game.submit("compte-a", 1, (order,))
                        self.assertIsNone(refused.receipt)
                        self.assertEqual({diag.code for diag in refused.review.diagnostics},
                                         {"destinataire_non_autorise"})
                    for account, _ in players:
                        self.assertIsNotNone(game.submit(account, 1, ()).receipt)
                    self.now = H
                    batch = game.close(1)
                    self.assertEqual(batch.onr, ())
                    game.authorize(REFEREE, batch.reference, "Recette fictive")
                    self.assertEqual(run_due(game, 1, {}), Progress.PUBLISHED)
                    following = next_snapshot(game, 1, "rev-suivante")
                    self.assertEqual((following.plunder_grants, following.mp_loading_grants), (plunder, loading))
                with DurableGame.reopen(self.db, clock=self.clock) as game:
                    for account, name in players:
                        report = game.report(account, 1)
                        self.assertEqual(report.known_names.names, ())
                        self.assertEqual(report.known_names.player, name)
                        self.assertEqual(report.known_military, ())

    def test_refuse_une_rubrique_de_noms_preexistante_au_depart(self):
        report, *other = self.start.reports
        forged = replace(report, known_names=PublishedNames(
            report.knowledge.game, 0, report.knowledge.player, ("B",),
        ))
        for wrong in (forged, None):
            with self.subTest(report=wrong):
                with self.assertRaisesRegex(TurnFlowError, "rapport_initial_de_noms_incompatible"):
                    self.provision(start=replace(self.start, reports=(wrong, *other)), profile=ALI_INTELLIGENCE_PROFILE)
                self.assertFalse(self.db.exists())

    def test_aucun_fichier_si_preparation_incompatible_ou_non_restaurable(self):
        with self.assertRaisesRegex(TurnFlowError, "dossier_et_profil_incompatibles"):
            self.provision(profile=replace(CONSTRUCTION_PROFILE, rules="inconnues"))
        with self.assertRaisesRegex(TurnFlowError, "arbitre_designe_requis"):
            self.provision(referee=None)
        wrong_class = replace(self.start.players[0], role="explorateur")
        with self.assertRaisesRegex(UnsupportedScenario, "classe_hors_tranche"):
            self.provision(start=replace(self.start, players=(wrong_class, *self.start.players[1:])))
        with patch("nebula.durable._checkpoint.capture", side_effect=ValueError):
            with self.assertRaisesRegex(DurabilityError, "etat_invalide"):
                self.provision()
        self.assertFalse(self.db.exists())
        with self.provision() as game:
            self.assertEqual(game.player_turn("compte-a").number, 1)
