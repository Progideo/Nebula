"""Compte rendu détaillé d'un tour, ce qu'il montre à chacun, et portée sur la carte (NBL-D409 à NBL-D413)."""

from dataclasses import replace
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from nebula.ecrans.account_html import OTHER_REASON, REASONS, _losses, order_text, reason_text, sentence
from nebula.ecrans.board_paths import distances
from nebula.ecrans.order_labels import order_words
from nebula.partie import turn_account as accounts
from nebula.partie.draft_route import graph_of
from nebula.partie.knowledge import Knowledge, published_links
from nebula.partie.known_fleets import OwnPosturedFleet
from nebula.partie.known_worlds import BlackHoleIntel, WorldIntel
from nebula.partie.order_review.review import validate
from nebula.partie.publication import PlayerAccessDenied
from nebula.partie.turn_account import OrderAccount, turn_account
from nebula.regles.fallback import UNFORESEEN
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order, RouteOrder
from nebula.regles.report_mentions import report_scope
from nebula.regles.result import Event, Outcome
from tests.aides import partie_complete_mesure as mesure, parties_entieres_mesure as whole
from tests.aides.parties import avec


class PlayedGameTests(unittest.TestCase):
    """Une partie jouée par le générateur : chaque ordre envoyé a son compte rendu, et rien de caché ne sort."""

    @classmethod
    def setUpClass(cls):
        cls.games, played = [], mesure.Game.advance

        def advance(game, seed):
            if game not in cls.games:
                cls.games.append(game)
            return played(game, seed)

        with patch.object(mesure.Game, "advance", advance):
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
                                 (Action.LOAD_ROBOTS, "chargement_robots")):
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
                    if fact.world not in described:
                        if fact.player == player:
                            self.assertEqual((fact.target, fact.other), (None, None))
                        elif fact.kind.endswith("_embuscade"):
                            self.assertEqual((fact.player, fact.subject), ("", ""))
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

    def renumbered(self, result, fleet, ident, world, **changes):
        """Même résultat, où une flotte porte un autre numéro et se trouve ailleurs avant les tirs."""
        phases = tuple(p if p.phase != "13" else avec(p, fleets=tuple(
            replace(f, id=ident, world=world, **changes) if f.id == fleet else f for f in p.fleets)) for p in result.phases)
        return replace(result, phases=phases)

    def lost_world(self):
        """(résultat, victime, monde perdu qu'elle ne voit plus, flotte agressive, son joueur)."""
        result = self.result(self.turns[-1])
        for player in self.players:
            described = report_scope(result, player).mentions.described
            for world in result.final.worlds:
                if world.id not in described and world.kind == "ordinaire":
                    foe = next(f for f in result.phase("13").fleets if f.owner not in (None, player))
                    phases = tuple(p if p.phase != "13" else avec(p, worlds=tuple(
                        replace(w, owner=player, vp=9) if w.id == world.id else w for w in p.worlds)) for p in result.phases)
                    return replace(result, phases=phases), player, world.id, foe

    def test_un_monde_pris_puis_perdu_de_vue_ne_dit_ni_la_flotte_ni_l_auteur(self):
        """En partie réelle, une flotte peut porter le numéro d'un monde : « 10 » ne dit pas si c'est l'un ou l'autre."""
        result, victim, world, foe = self.lost_world()
        number = next(w.id for w in result.final.worlds if w.id != world)
        result = self.renumbered(result, foe.id, number, world, vc=9)
        events = [Event("14", kind, number, foe.owner, world) for kind in (
            "tir_protections", "tir_populations", "tir_industries", "largage_bombe")]
        events += [Event("14", "attaque_robots", number, foe.owner, world, 4),
                   Event("14", "perte_vp_combat", world, victim, number, 3),
                   Event("capture", "capture_ordinaire", world, foe.owner, victim)]
        facts = turn_account(replace(result, events=tuple(events)), victim, None).facts
        self.assertEqual(len(facts), len(events))
        for fact in facts:
            self.assertEqual((fact.player if fact.player != victim else None, fact.target), (None, None))
            text = sentence(fact, victim) or _losses([fact], victim)[0]
            self.assertNotIn(foe.owner, text)
            self.assertNotRegex(text, rf"flotte {number}\b|neutre")
        self.assertIn("Une flotte inconnue tire sur les protections du monde.", [sentence(f, victim) for f in facts])

    def test_flotte_au_numero_du_monde(self):
        """La flotte 5 tire sur le monde 5 : elle n'est pas ses protections. En embuscade, un doute ne nomme personne."""
        result, victim, world, foe = self.lost_world()
        result = self.renumbered(result, foe.id, world, world, vc=9, peaceful=False)
        shot = replace(result, events=(Event("14", "perte_vp_combat", world, victim, world, 3),))
        fact, = turn_account(shot, foe.owner, None).facts
        self.assertEqual(_losses([fact], foe.owner), [f"Le monde ({victim}) perd 3 VP sous le feu de la flotte {world} (vous)."])
        prey = next(f for f in result.phase("13").fleets if f.owner not in (None, foe.owner, victim))
        ambush = replace(result, events=(Event("14", "embuscade", prey.id, prey.owner, world),
                                         Event("14", "perte_vc_embuscade", prey.id, prey.owner, world, 2)))
        self.assertNotIn("perte_vc_embuscade", [f.kind for f in turn_account(ambush, foe.owner, None).facts])
        calm = self.renumbered(ambush, world, world, world, peaceful=True)
        self.assertNotIn("perte_vc_embuscade", [f.kind for f in turn_account(calm, foe.owner, None).facts])
        fact = turn_account(calm, victim, None).facts[-1]
        self.assertIn("sous le feu des protections du monde (vous)", _losses([fact], victim)[0])

    def test_une_embuscade_hors_de_vue_ne_dit_pas_la_victime(self):
        """Le monde est bombardé après l'embuscade : nommer la flotte embusquée trahirait le largueur."""
        result, owner, world, foe = self.lost_world()
        events = (Event("14", "embuscade", foe.id, foe.owner, world),
                  Event("14", "perte_vc_embuscade", foe.id, foe.owner, world, 1))
        account = turn_account(replace(result, events=events), owner, None)
        losses = [f for f in account.facts if f.kind in accounts.LOSSES]
        self.assertEqual(_losses(losses, owner), [
            "Au moins une flotte inconnue perd 1 VC sous le feu des protections du monde (vous)."])
        self.assertNotIn(foe.owner, repr(account.facts))
        self.assertNotIn(repr(foe.id), repr(account.facts))

    def test_embuscade_au_meme_numero_sans_doute_sur_le_joueur(self):
        result, owner, world, foe = self.lost_world()
        prey = next(f for f in result.phase("13").fleets if f.owner not in (None, foe.owner, owner))
        def told(result, victim, reader):
            events = (Event("14", "embuscade", prey.id, victim, world), Event("14", "perte_vc_embuscade", prey.id, victim, world, 2))
            facts = turn_account(replace(result, events=events), reader, None).facts
            return _losses([f for f in facts if f.kind in accounts.LOSSES], reader)
        both = self.renumbered(result, foe.id, world, world, vc=9, peaceful=False, owner=owner)
        self.assertEqual(told(both, prey.owner, owner), ["Au moins une flotte inconnue perd 2 VC sous votre feu."])
        # La victime possède le monde : seule la flotte a pu tirer.
        fleet = self.renumbered(result, foe.id, world, world, vc=9, peaceful=False)
        self.assertEqual(told(fleet, owner, foe.owner),
                         [f"Au moins une flotte inconnue perd 2 VC sous le feu de la flotte {world} (vous)."])

    def test_un_monde_vide_par_un_tir_embusque_pour_son_proprietaire(self):
        """Vidé par un tir du même poids, le monde embusque encore avec ses VI (NBL-D436)."""
        result, owner, world, foe = self.lost_world()
        def told(result, victim, reader):
            events = (Event("14", "monde_vide_apres_tir", world, None, owner), Event("14", "embuscade", foe.id, victim, world),
                      Event("14", "perte_vc_embuscade", foe.id, victim, world, 2))
            facts = turn_account(replace(result, events=events), reader, None).facts
            return [(f.target, f.other) for f in facts if f.kind in accounts.LOSSES]
        with patch.object(accounts, "report_scope", lambda *_: SimpleNamespace(mentions=SimpleNamespace(described={world}))):
            self.assertEqual(told(result, foe.owner, foe.owner), [(f"monde {world}", owner)])
            same = next(p for p in self.players if p not in (owner, foe.owner))
            other = next(f for f in result.phase("13").fleets if f.owner not in (None, foe.owner) and f.id != foe.id)
            armed = self.renumbered(result, other.id, world, world, vc=9, peaceful=False, owner=same)
            self.assertEqual(told(armed, foe.owner, foe.owner), [(None, None)])
            # Une flotte du même joueur que la victime n'a pas pu l'embusquer : c'est le monde.
            mine = self.renumbered(result, other.id, world, world, vc=9, peaceful=False, owner=foe.owner)
            self.assertEqual(told(mine, foe.owner, foe.owner), [(f"monde {world}", owner)])

    def test_des_pertes_sous_deux_tireurs_tus_s_additionnent(self):
        facts = [accounts.Fact("4", "perte_vp_combat", "4", "Noé", None, n) for n in (3, 2)]
        self.assertEqual(_losses(facts, "Noé"), ["Le monde (vous) perd 5 VP."])

    def test_faits_rares_dits_a_leur_joueur(self):
        result, player = self.result(self.turns[-1]), self.players[0]
        fleet = next(f.id for f in result.phase("13").fleets if f.owner == player)
        world = next(iter(sorted(report_scope(result, player).mentions.described)))
        events = (Event("5", "perte_populations_changement_proprietaire", fleet, player, amount=3),
                  Event("5", "perte_robots_changement_proprietaire", fleet, player, amount=1),
                  Event("14", "tir_conditionnel_vp_convertis", world, player, world))
        facts = turn_account(replace(result, events=events), player, None).facts
        self.assertEqual([f.kind for f in facts], [e.kind for e in events])
        self.assertIn("Les VP", sentence(facts[-1], player))
        self.assertEqual(REASONS["autorisation_chargement_mp_requise"],
                         "Le monde n’était pas à vous, et personne ne vous autorisait à y charger des MP.")

    def test_une_emigration_perdue_ne_revele_pas_le_trou_noir(self):
        result, player = self.result(self.turns[-1]), self.players[0]
        crafted = replace(result, events=(Event("5", "emigration_perdue", "1", player, "2", 3),))
        self.assertEqual(turn_account(crafted, player, None).facts, ())

    def test_un_pillage_dit_la_population_perdue(self):
        fact = accounts.Fact("4", "pillage_monde", "4", "Noé", None, 3)
        self.assertEqual(sentence(fact, "Noé"), "Le monde est pillé par vous : 3 populations perdues.")
        self.assertEqual(sentence(fact, "Ève"), "Le monde est pillé par Noé.")
        self.assertEqual(sentence(replace(fact, amount=0), "Noé"), "Le monde est pillé par vous.")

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
        self.assertNotIn("seulement", text(6))
        self.assertIn("4 au total", text(4, None))

    def test_un_ordre_en_deux_lignes(self):
        """Ce qui est fait, puis où et combien : la même phrase au brouillon, à la simulation et au compte rendu (NBL-D502)."""
        view = Knowledge("p", "Noé", 1, 3, (WorldIntel("4", 1, (), None, None),), (OwnPosturedFleet("7", "4", 9, 0, 0, True),), ())
        for order, words in ((Order("o1", "Noé", Action.MOVE, "7", "9"), ("Déplacer la flotte 7", "Du monde 4 au monde 9")),
                             (RouteOrder("o1", "Noé", Action.ROUTE, "7", path=("5", "9")), ("Déplacer la flotte 7", "Du monde 4 au monde 9, par 5")),
                             (Order("o1", "Noé", Action.BUILD_VC, "4", "7", 3), ("Construire 3 VC", "Flotte 7 · monde 4")),
                             (RouteOrder("o1", "Noé", Action.ROUTE, "8", path=("9",)), ("Déplacer la flotte 8", "Départ inconnu, au monde 9")),
                             (Order("o1", "Noé", Action.BUILD_VP, "4", None, 1), ("Construire 1 VP", "Monde 4")),
                             (Order("o1", "Noé", Action.BUILD_INDUSTRY, "4", None, 1), ("Construire 1 industrie", "Monde 4"))):
            with self.subTest(words):
                self.assertEqual(order_words(view, order), words)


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
        self.assertEqual(graph_of(view), published_links(self.worlds))
        codes = lambda *path: [d.code for d in validate(view, COMPLETE_PROFILE, (
            RouteOrder("o1", "Noé", Action.ROUTE, "7", path=path),)).diagnostics if d.severity == "erreur"]
        self.assertEqual(codes("B", "C"), [])
        self.assertEqual(codes("B", "C", "T"), [])
        self.assertEqual(codes("B", "D"), ["trajet_non_autorise"])


if __name__ == "__main__":
    unittest.main()
