"""Un joueur virtuel donne des ordres recevables, sur ses seules connaissances, et toujours les mêmes (NBL-D515)."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.comptes.access import AccessStore
from nebula.creation.launch import CRUEL_PLAYERS, CRUEL_ROLE, Seat
from nebula.ia import player, traits
from nebula.ia.fleet_choices import fleet_choices
from nebula.ia.judgement import SETTINGS, Judgement, learned_judgement
from nebula.ia.seats import VIRTUAL, is_virtual, play_virtual_seats
from nebula.ia.situation import UNKNOWN_END, read_situation, remaining_turns
from nebula.partie.durable import DurabilityError, DurableGame
from nebula.regles.orders import COMPLETE_PROFILE, CRUEL_PROFILE, Action, Order
from nebula.regles.research import CLASSES
from nebula.site.game_folder import _GAME, Settings, advance, write_game

START = datetime(2030, 1, 1, tzinfo=timezone.utc)
SEVEN = (Seat("compte-1", "Alice", "empereur"),
         *(Seat(f"{VIRTUAL}{role}", f"IA {role}", role) for role in sorted(CLASSES - {"empereur"})))
EIGHT = (Seat("compte-1", "Alice", CRUEL_ROLE),
         *(Seat(f"{VIRTUAL}{rank}", f"IA {rank}", CRUEL_ROLE) for rank in range(1, CRUEL_PLAYERS)))


class PlayedGame(unittest.TestCase):
    """Une partie dont Alice est la seule personne, sur le chemin même du site."""

    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root, self.now = Path(temporary.name), START

    def create(self, seats=SEVEN, *, cruel=False) -> Path:
        folder = self.root / "partie"
        folder.mkdir()
        write_game(folder, Settings("essai", "http://localhost", 24), seats, START + timedelta(days=1),
                   clock=lambda: self.now, seed=7, cruel=cruel)
        return folder

    def turn(self, folder) -> int:
        self.now += timedelta(days=1)
        access = self.root / "comptes.sqlite3"
        accounts = AccessStore.reopen(access, clock=lambda: self.now) if access.exists() else AccessStore.create(access, clock=lambda: self.now)
        advance(folder, clock=lambda: self.now, access=accounts)
        with self.opened(folder) as game:
            return max(game._state()[0]._turns)

    def opened(self, folder) -> DurableGame:
        return DurableGame.reopen(folder / _GAME, clock=lambda: self.now)

    def orders(self, folder, turn) -> dict[str, tuple]:
        with self.opened(folder) as game:
            app = game._state()[0]
        sent = app._turns[turn].submissions
        return {account: sent[name].orders for account, name in app._members.items() if name in sent}


class SeatsTests(PlayedGame):
    def test_les_ordres_partent_des_l_ouverture_de_chaque_tour(self):
        for seats, cruel in ((SEVEN, False), (EIGHT, True)):
            with self.subTest(cruel=cruel):
                self.setUp()
                folder = self.create(seats, cruel=cruel)
                self.assertEqual(self.orders(folder, 1).keys(), {s.account for s in seats if is_virtual(s.account)})
                self.assertTrue(all(self.orders(folder, 1).values()))
                for turn in (2, 3):
                    self.assertEqual(self.turn(folder), turn)
                    self.assertEqual(len(self.orders(folder, turn)), len(seats) - 1)

    def test_une_place_deja_servie_ne_rejoue_pas(self):
        folder = self.create()
        with self.opened(folder) as game:
            before = game.mark()
            self.assertEqual(play_virtual_seats(game), 0)
            self.assertEqual(game.mark(), before)

    def test_une_panne_n_arrete_ni_le_tour_ni_les_autres_places(self):
        real = player.virtual_orders

        def broken(report, *others):
            if report.knowledge.player == "IA pirate":
                raise RuntimeError("essai")
            return real(report, *others)

        with patch("nebula.ia.seats.virtual_orders", broken), self.assertLogs("nebula", "ERROR"):
            folder = self.create()
            self.assertEqual(self.turn(folder), 2)
        self.assertEqual(self.orders(folder, 2).keys(), {s.account for s in SEVEN[1:]} - {f"{VIRTUAL}pirate"})

    def test_une_ecriture_impossible_n_arrete_ni_le_depart_ni_la_cloture(self):
        with patch("nebula.ia.seats._waiting", side_effect=DurabilityError("ecriture_impossible")), \
                self.assertLogs("nebula", "ERROR"):
            folder = self.create()
            self.assertEqual(self.turn(folder), 2)
        self.assertEqual(self.orders(folder, 2), {})

    def test_une_partie_commencee_sans_ia_les_recoit_au_tour_ouvert(self):
        with patch("nebula.site.game_folder.play_virtual_seats"):
            folder = self.create()
            self.assertEqual(self.turn(folder), 2)
        with self.opened(folder) as game:
            self.assertEqual(play_virtual_seats(game), 6)
        self.assertEqual((len(self.orders(folder, 1)), len(self.orders(folder, 2))), (0, 6))
        self.assertEqual(self.turn(folder), 3)

    def test_un_ordre_refuse_ne_fait_pas_perdre_les_autres(self):
        real = player.virtual_orders

        def with_a_mistake(*known):
            orders = real(*known)
            return (*orders, Order("faux", orders[0].player, Action.BUILD_VI, "monde-inconnu", None, 1))

        with patch("nebula.ia.seats.virtual_orders", with_a_mistake):
            sent = self.orders(self.create(), 1)
        self.assertEqual(len(sent), 6)
        self.assertTrue(all(orders and "faux" not in {o.id for o in orders} for orders in sent.values()))


class ChoiceTests(PlayedGame):
    def known(self, folder, account):
        with self.opened(folder) as game:
            app = game._state()[0]
        return app.report(account), app._profile(account), app.own_fiche(account)

    def test_memes_connaissances_memes_ordres(self):
        known = self.known(self.create(), f"{VIRTUAL}pirate")
        self.assertEqual(player.virtual_orders(*known), player.virtual_orders(*known))

    def test_des_vaisseaux_construits_partent_le_meme_tour(self):
        """Au tour 1, toutes les flottes sont vides : sans cela, l'IA ne prendrait aucun monde avant le tour 2."""
        folder = self.create()
        self.turn(folder)
        with self.opened(folder) as game:
            worlds = game._state()[0].report(f"{VIRTUAL}pirate").knowledge.worlds
        self.assertGreater(sum(w.details is not None and w.details.owner == "IA pirate" for w in worlds), 1)

    def orbit(self, folder, role, **ships):
        """La situation de cette classe, avec une première flotte garnie à la main."""
        situation = read_situation(*self.known(folder, f"{VIRTUAL}{role}"))
        first = replace(situation.fleets[0], **ships)
        situation.fleets = (first, *situation.fleets[1:])
        return situation, first, situation.worlds[first.world]

    def test_l_explorateur_met_en_valeur_puis_repart(self):
        situation, fleet, _ = self.orbit(self.create(), "explorateur", vc=3)
        kinds = {tuple(o.action for o in choice) for choice in fleet_choices(situation, fleet)}
        self.assertIn((Action.MEVA, Action.MOVE), kinds)

    def test_le_marchand_ne_livre_que_ce_qui_rapporte(self):
        situation, fleet, world = self.orbit(self.create(), "marchand", vt=10, cargo_mp=10)
        situation.worlds[world.id] = replace(world, owner=None, industries=2)
        amounts = {o.amount for choice in fleet_choices(situation, fleet) for o in choice
                   if o.action is Action.UNLOAD_MP}
        self.assertEqual(amounts, {None, 4})

    def test_le_marchand_repartit_ses_vaisseaux(self):
        situation, fleet, _ = self.orbit(self.create(), "marchand", vt=10)
        shared = next(choice for choice in fleet_choices(situation, fleet)
                      if choice and choice[0].action is Action.TRANSFER_VT)
        situation.launch(shared)
        self.assertEqual(sum(f.vt for f in situation.fleets), 10)
        self.assertGreater(sum(f.vt > 0 for f in situation.fleets), 1)

    def test_le_missionnaire_declare_un_seul_jihad(self):
        folder, account, found = self.create(), f"{VIRTUAL}missionnaire", []
        for _ in range(10):
            sent = self.orders(folder, self.turn(folder)).get(account, ())
            found += [order.target for order in sent if order.action is Action.DECLARE_JIHAD]
        met = self.known(folder, account)[0].knowledge.encounters
        self.assertEqual(len(found), 1)
        self.assertIn(found[0], met)

    def test_le_dernier_tour_secret_n_est_pas_devine(self):
        self.assertEqual([remaining_turns(CRUEL_PROFILE, turn) for turn in (1, 20)], [20, 1])
        self.assertEqual({remaining_turns(COMPLETE_PROFILE, turn) for turn in (1, 20, 40)}, {UNKNOWN_END})

    def test_chaque_trait_a_un_reglage(self):
        """Un trait ajouté sans nouvel entraînement serait ignoré en silence."""
        weights, unknown, folder = learned_judgement().weights, set(), self.create()
        rng = Random(3)

        def marks(shared, choices):
            unknown.update(name for described in (shared, *choices) for name in described if name not in weights)
            return [rng.random() for _ in choices]

        for _ in range(8):  # Combats, cargaisons et marchés ne paraissent qu'après quelques tours.
            for seat in SEVEN:
                player.virtual_orders(*self.known(folder, seat.account), marks)
            self.turn(folder)
        self.assertEqual(unknown, set())
        self.assertLessEqual({*traits._SIMPLE.values(), *traits._WORLD_SPENDING.values()}, weights.keys())


class JudgementTests(unittest.TestCase):
    def test_note_d_un_choix(self):
        judge = Judgement({"a": (1.0, 0.0), "b": (0.0, 2.0)}, (1.0, -1.0))
        marks = judge.marks({"a": 100}, [{}, {"b": 100}, {"inconnu": 5}])
        self.assertEqual([round(mark, 6) for mark in marks], [1, 0, 1])

    def test_les_gouts_d_une_classe_ne_valent_que_pour_elle(self):
        judge = Judgement({}, (), {"classe_pirate": {"pille": 2.0}})
        for role, marks in (("classe_pirate", [0, 2]), ("classe_marchand", [0, 0])):
            self.assertEqual(judge.marks({role: 1}, [{}, {"pille": 1}]), marks)

    def test_l_outil_d_entrainement_note_comme_le_site(self):
        try:
            from outils.entrainement_ia import Network
        except ImportError:  # numpy ne sert qu'à l'entraînement.
            self.skipTest("numpy absent")
        shared, choices = {"toujours": 1, "classe_pirate": 1}, [{"rien": 1}, {"pille": 1, "deja_pille": .5}]
        for ours, theirs in zip(learned_judgement().marks(shared, choices), Network.read(SETTINGS).marks(shared, choices)):
            self.assertAlmostEqual(ours, theirs, places=2)


if __name__ == "__main__":
    unittest.main()
