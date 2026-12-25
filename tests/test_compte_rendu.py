"""NBL-D409 à NBL-D413 : compte rendu détaillé d'un tour, ce qu'il montre à chacun, et portée sur la carte."""

from dataclasses import replace
import unittest
from unittest.mock import patch

import partie_complete_mesure as pm
import parties_entieres_mesure as whole
from nebula import turn_account as accounts
from nebula._account_html import REASONS, OTHER_REASON, _losses, order_text, reason_text, sentence
from nebula._board_paths import distances
from nebula._draft_route import graph_of
from nebula.coloniser import COMPLETE_PROFILE, Action, Event, Order, Outcome, RouteOrder
from nebula.fallback import UNFORESEEN
from nebula.knowledge import BlackHoleIntel, Knowledge, OwnPosturedFleet, WorldIntel, published_links, validate
from nebula.publication import PlayerAccessDenied
from nebula.report_mentions import report_scope
from nebula.turn_account import OrderAccount, turn_account


class PlayedGameTests(unittest.TestCase):
    """Une partie jouée par le générateur : chaque ordre envoyé a son compte rendu, et rien de caché ne sort."""

    @classmethod
    def setUpClass(cls):
        cls.games, played = [], pm.Game.advance

        def advance(game, seed):
            if game not in cls.games:
                cls.games.append(game)
            return played(game, seed)

        with patch.object(pm.Game, "advance", advance):
            stats, _, stops = whole.play(2, 1, turns=11)
        assert stats["completes"] == 1, stops
        cls.app = cls.games[0].app
        cls.players = sorted(p.id for p in cls.games[0].state.players)
        cls.turns = sorted(cls.app._publication._resolved)

    def result(self, turn):
        return self.app._publication._resolved[turn].result

    def each(self):
        for turn in self.turns:
            for player in self.players:
                yield turn, player, self.app.turn_account("c-" + player, turn)

    def test_chaque_ordre_envoye_a_son_resultat(self):
        failed = 0
        for turn, player, account in self.each():
            sent = self.app._turns[turn].submissions.get(player)
            self.assertEqual([i.order for i in account.orders], list(sent.orders if sent else ()))
            self.assertEqual(account.receipt, sent and sent.receipt)
            before = self.app.report("c-" + player, turn - 1)
            for item in account.orders:
                self.assertEqual(item.applied, item.reason is None)
                self.assertIn(item.reason, {None, *REASONS})
                self.assertNotIn(OTHER_REASON, order_text(item, before))
                failed += not item.applied
                if item.applied and item.order.action in accounts._DONE:
                    self.assertGreaterEqual(item.done, 0)
                    self.assertLessEqual(item.done, item.done if item.order.amount is None else item.order.amount)
                if item.applied and item.order.action in (Action.MOVE, Action.ROUTE):
                    self.assertIsNotNone(item.reached)
        self.assertGreater(failed, 20)

    def test_les_quantites_sont_celles_du_moteur(self):
        """Le total des MP chargées par un joueur est celui des évènements du moteur."""
        moved = 0
        for turn, player, account in self.each():
            for action, kind in ((Action.LOAD_MP, "chargement_mp"), (Action.UNLOAD_MP, "dechargement_mp"),
                                 (Action.LOAD_ROBOTS, "chargement_robots"), (Action.PLUNDER_WORLD, "pillage_monde")):
                told = sum(i.done or 0 for i in account.orders if i.order.action is action)
                self.assertEqual(told, sum(e.amount for e in self.result(turn).events if (e.kind, e.player) == (kind, player)))
                moved += told
        self.assertGreater(moved, 0)

    def test_rien_hors_des_mondes_decrits(self):
        shots = 0
        for turn, player, account in self.each():
            described = report_scope(self.result(turn), player).mentions.described
            for fact in account.facts:
                shots += fact.kind.startswith("tir_")
                self.assertFalse(fact.kind.startswith(("bareme", "destruction_")), fact)
                if fact.kind in accounts.LOSSES:
                    alone = fact.target is None and any((f.kind, f.player, f.target) == ("tir_flotte", player, fact.subject)
                                                        for f in account.facts)
                    self.assertTrue(player in (fact.player, fact.other) or alone, fact)
                elif fact.kind in accounts.OWN:
                    self.assertEqual(fact.player, player)
                elif fact.kind in accounts.ON_WORLD | accounts.ON_FLEET and fact.world not in described:
                    self.assertIn(fact.player, (player, None))
                    self.assertTrue(player in (fact.player, fact.other), fact)
                    if fact.player is None and fact.kind != "monde_vide_apres_tir":
                        self.assertIsNone(fact.target)
        self.assertGreater(shots, 0)

    def test_un_combat_vu_de_chaque_cote(self):
        """Mêmes faits, trois droits : la victime, l'auteur et un tiers présent ou absent."""
        turn = self.turns[-1]
        result = self.result(turn)
        before = result.phase("13")
        owned = [f for f in before.fleets if f.owner is not None and f.vc]
        shooter, victim = next((a, b) for a in owned for b in owned if a.owner != b.owner)
        crafted = replace(result, events=(
            Event("14", "tir_flotte", shooter.id, shooter.owner, victim.id),
            Event("14", "perte_vc_combat", victim.id, victim.owner, shooter.id, 3),
            Event("14", "bareme:tir:vaisseaux", shooter.id, shooter.owner, victim.owner, 3)))
        for player in self.players:
            facts = turn_account(crafted, player, None).facts
            kinds = [f.kind for f in facts]
            if player in (shooter.owner, victim.owner):
                self.assertEqual(kinds, ["tir_flotte", "perte_vc_combat"])
                text = _losses([facts[1]], player)[0]
                self.assertIn(f"{victim.id} ({'vous' if player == victim.owner else victim.owner}) perd 3 VC sous le feu", text)
            else:
                here = victim.world in report_scope(crafted, player).mentions.described
                self.assertEqual(kinds, ["tir_flotte"] if here else [])

    def test_un_monde_perdu_hors_de_vue_ne_nomme_personne(self):
        result = self.result(self.turns[-1])
        for player in self.players:
            described = report_scope(result, player).mentions.described
            hidden = next(w for w in result.final.worlds if w.id not in described and w.kind == "ordinaire")
            crafted = replace(result, events=(Event("capture", "capture_ordinaire", hidden.id, "Secret", player),
                                              Event("16", "pillage_monde", hidden.id, "Secret", None, 4),
                                              Event("14", "embuscade", result.final.fleets[0].id, "Secret", hidden.id)))
            fact, = turn_account(crafted, player, None).facts
            self.assertEqual((fact.player, fact.target), (None, None))
            self.assertEqual(sentence(fact, player), "Le monde n’est plus à vous.")

    def test_le_code_d_un_cas_non_prevu_ne_sort_pas(self):
        turn = next(t for t, _, a in self.each() if a.orders)
        entry = next(iter(self.app._turns[turn].submissions.values()))
        order, player = entry.orders[0], entry.player
        result = replace(self.result(turn), outcomes=(
            Outcome(f"{len(player)}:{player}{order.id}", player, "3", False, f"{UNFORESEEN}:element_cache"),))
        item, = turn_account(result, player, entry).orders
        self.assertEqual(item.reason, UNFORESEEN)
        self.assertNotIn("element_cache", repr(item) + reason_text(item))

    def test_droits_de_lecture(self):
        player, last = "c-" + self.players[0], self.turns[-1]
        self.assertIsNone(self.app.turn_account(player, self.turns[0] - 1))  # Position de départ.
        for account, turn in ((player, last + 1), (player, -1), ("inconnu", last)):
            with self.assertRaises(PlayerAccessDenied):
                self.app.turn_account(account, turn)

    def test_tout_evenement_affiche_a_une_phrase(self):
        elsewhere = {"monde_bombe", "croissance", "extraction_mp", "augmentation_capacite_miniere", "mortalite_surpopulation",
                     "mortalite_convertis", "conversion", "convertis_perdus", "deconversion"}
        for kind in sorted((accounts.ON_WORLD | accounts.ON_FLEET | accounts.OWN) - elsewhere):
            if kind.startswith("perte_"):
                continue
            for amount in (1, 2):
                text = sentence(accounts.Fact("4", kind, "7", "Ève", "9", amount, "Noé"), "Noé")
                self.assertRegex(text, r"^[A-Z0-9].*\.$", kind)
                self.assertNotIn("None", text)


class TextTests(unittest.TestCase):
    def test_flotte_arretee_par_une_embuscade(self):
        order = Order("o1", "Noé", Action.MOVE, "7", "9")
        text = lambda reached: reason_text(OrderAccount(order, "14", False, "flotte_vide", reached=reached))
        self.assertIn("arrêtée sur le monde 9 : une embuscade", text("9"))
        self.assertIn("Il ne restait aucun vaisseau", text(None))

    def test_quantite_partielle(self):
        view = Knowledge("p", "Noé", 1, 3, (WorldIntel("4", 1, (), None, None),), (OwnPosturedFleet("7", "4", 9, 0, 0, True),), ())
        before = type("Rapport", (), {"knowledge": view})
        order = Order("o1", "Noé", Action.LOAD_MP, "7", None, 6)
        text = lambda done, amount=6: order_text(OrderAccount(replace(order, amount=amount), "13", True, done=done), before)
        self.assertIn("4 seulement sur 6 demandés", text(4))
        self.assertNotIn("<small>", text(6))
        self.assertIn("4 au total", text(4, None))


class ReachTests(unittest.TestCase):
    """A et C observés, B seulement signalé entre eux : les deux liaisons sont dessinées, la portée doit les suivre."""

    def setUp(self):
        self.worlds = (WorldIntel("A", 4, ("B",), None, None), WorldIntel("B", None, (), None, None),
                       WorldIntel("C", 4, ("B", "T"), None, None), BlackHoleIntel("T", 3), WorldIntel("D", 4, ("T",), None, None))

    def test_les_liaisons_valent_dans_les_deux_sens(self):
        links = published_links(self.worlds)
        self.assertEqual(links, {"A": ("B",), "B": ("A", "C"), "C": ("B", "T"), "T": (), "D": ("T",)})
        self.assertEqual(distances(links, "A", 5), {"B": 1, "C": 2, "T": 3})
        self.assertEqual(distances(links, "B", 5), {"A": 1, "C": 1, "T": 2})

    def test_le_depot_accepte_le_trajet_propose(self):
        view = Knowledge("p", "Noé", 4, 3, self.worlds, (OwnPosturedFleet("7", "A", 9, 0, 0, True),), ())
        self.assertEqual(graph_of(view, COMPLETE_PROFILE), published_links(self.worlds))
        codes = lambda *path: [d.code for d in validate(view, COMPLETE_PROFILE, (
            RouteOrder("o1", "Noé", Action.ROUTE, "7", path=path),)).diagnostics if d.severity == "erreur"]
        self.assertEqual(codes("B", "C"), [])
        self.assertEqual(codes("B", "C", "T"), [])
        self.assertEqual(codes("B", "D"), ["trajet_non_autorise"])


if __name__ == "__main__":
    unittest.main()
