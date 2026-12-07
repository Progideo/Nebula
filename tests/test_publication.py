"""Recette applicative V09, à partir de l'instantané vérifié du lot 5."""

import unittest
from dataclasses import asdict, replace
from unittest.mock import Mock, patch

from nebula.coloniser import Fleet, FrozenOrders, InvalidTurn, Player, World, resolve_turn
from nebula.knowledge import Knowledge, OwnFleet, WorldDetails, WorldIntel, preview, project_report
from nebula.publication import (
    GamePublication, PlayerAccessDenied, PublicationError, PublishedReport,
)
from test_coloniser_n import DRAWS, INITIAL, ORDERS, PROFILE, VIEW_A, VIEW_B, report_world


ACCOUNT_A, ACCOUNT_B, ACCOUNT_C = ("compte-prive-a", "compte-prive-b", "compte-prive-c")
MEMBERS = {ACCOUNT_A: "A", ACCOUNT_B: "B", ACCOUNT_C: "C"}
C_HOME = "MONDE_SECRET_C"
C_FLEET = "FLOTTE_SECRETE_C"
STATE = replace(
    INITIAL,
    players=(*INITIAL.players, Player("C", "empereur", ali=1, rad=1, dep=3, car=1)),
    worlds=(
        *(replace(w, links=(*w.links, C_HOME)) if w.id == "X" else w for w in INITIAL.worlds),
        World(C_HOME, ("X",), (91, 92), "C", 5, 5, 0, 0, 0, 0),
    ),
    fleets=(*INITIAL.fleets, Fleet(C_FLEET, "C", C_HOME, 1, 1, 0)),
)
BATCH = FrozenOrders(STATE.game, STATE.turn, STATE.revision, ORDERS)
VIEW_C = Knowledge(
    STATE.game, "C", 3, 3,
    (WorldIntel(C_HOME, 3, ("X",), (91, 92), WorldDetails("C", 5, 5, 0, 0, 0, 0, 0)),
     WorldIntel("X")),
    (OwnFleet(C_FLEET, C_HOME, 1, 1, 0),),
)


class PublicationV09(unittest.TestCase):
    def setUp(self):
        self.initial_reports = tuple(PublishedReport(view) for view in (VIEW_A, VIEW_B, VIEW_C))
        self.game = GamePublication(MEMBERS, self.initial_reports)
        self.draw = Mock(side_effect=lambda key, bound: DRAWS[key])

    def assert_denied(self, call, *args):
        with self.assertRaises(PlayerAccessDenied) as error:
            call(*args)
        self.assertEqual(error.exception.args, ("acces_indisponible",))

    def assert_unpublished(self):
        for account, report in zip(MEMBERS, self.initial_reports):
            self.assertIs(self.game.report(account), report)
            self.assert_denied(self.game.report, account, STATE.turn)
        self.assert_denied(self.game.authorize_exchange, ACCOUNT_A, ("B",))
        self.assert_denied(self.game.authorize_exchange, ACCOUNT_B, ("A",))

    def test_V09_une_projection_ne_publie_ni_rapport_ni_relation(self):
        self.assert_unpublished()
        with self.assertRaises(PublicationError):
            self.game.publish(STATE.turn)
        with patch("nebula.publication.project_report", wraps=project_report) as projector:
            self.assertIsNone(self.game._resolve(STATE, BATCH, self.draw))
            projector.assert_not_called()
        self.assert_unpublished()

    def test_V09_rapports_individuels_et_droits_apres_publication(self):
        self.game._resolve(STATE, BATCH, self.draw)
        self.assertIsNone(self.game.publish(STATE.turn))
        a, b, c = (self.game.report(account) for account in MEMBERS)
        self.assertEqual(tuple(r.knowledge.turn for r in (a, b, c)), (4, 4, 4))
        self.assertEqual(tuple(r.knowledge.player for r in (a, b, c)), ("A", "B", "C"))
        self.assertEqual(tuple(r.knowledge.encounters for r in (a, b, c)),
                         (("B",), ("A",), ()))
        self.assertEqual((a.captures, b.captures, c.captures), (("N",), ("N",), ()))
        self.assertEqual((a.score.delta, b.score.delta), (15, 0))
        self.assertEqual((report_world(a, "N").coordinates, report_world(b, "N").coordinates),
                         ((1, 0), None))
        for report in (a, b):
            payload = repr(asdict(report))
            for secret in (*MEMBERS, C_HOME, C_FLEET, "'C'", "draws", "final_turn"):
                self.assertNotIn(secret, payload)
            self.assertTrue(preview(report.knowledge, PROFILE, ()).review.accepted)
            self.assertNotIn("cargo_mp", asdict(report.foreign_fleets[0]))
        self.assertEqual(tuple((r.id, r.phase) for r in a.orders),
                         (("a-emig", "5"), ("a-transfert", "11"), ("a-mouvement", "14")))
        self.assertEqual(tuple(r.id for r in b.orders), ("b-emig", "b-mouvement"))
        for account, old in zip(MEMBERS, self.initial_reports):
            self.assertIs(self.game.report(account, 3), old)
            self.assertIs(self.game.report(account, 4), self.game.report(account))
        for outsider in ("A", "aucun-compte"):
            self.assert_denied(self.game.report, outsider, 4)
            self.assert_denied(self.game.authorize_exchange, outsider, ("B",))
        self.assert_denied(self.game.report, ACCOUNT_A, "B")
        self.assertIsNone(self.game.authorize_exchange(ACCOUNT_A, ("B",)))
        self.assertIsNone(self.game.authorize_exchange(ACCOUNT_B, ("A",)))
        for targets in (("C",), ("B", "C"), ("C", "B"), ("inconnu",), ("B", "inconnu"),
                        (ACCOUNT_C,), (), ("A",), ("B", "B")):
            with self.subTest(targets=targets):
                self.assert_denied(self.game.authorize_exchange, ACCOUNT_A, targets)

    def test_V09_groupe_exige_une_rencontre_publiee_pour_chaque_paire(self):
        def from_encounters(encounters):
            reports = tuple(replace(r, knowledge=replace(r.knowledge, encounters=peers))
                            for r, peers in zip(self.initial_reports, encounters))
            return GamePublication(MEMBERS, reports)

        game = from_encounters((("B", "C"), ("A",), ("A",)))
        game.authorize_exchange(ACCOUNT_A, ("B",))
        game.authorize_exchange(ACCOUNT_A, ("C",))
        self.assert_denied(game.authorize_exchange, ACCOUNT_A, ("B", "C"))
        asymmetric = from_encounters((("B", "C"), ("A", "C"), ("A",)))
        self.assert_denied(asymmetric.authorize_exchange, ACCOUNT_A, ("B", "C"))
        complete = from_encounters((("B", "C"), ("A", "C"), ("A", "B")))
        self.assertIsNone(complete.authorize_exchange(ACCOUNT_A, ("B", "C")))

    def test_reprise_apres_echec_de_projection_sans_resoudre_ni_publier_deux_fois(self):
        attempted = []

        def fail_on_last(result, prior):
            attempted.append((result, prior.player))
            if prior.player == "C" and len(attempted) == 3:
                raise RuntimeError("panne simulee")
            return project_report(result, prior)

        with patch("nebula.publication.resolve_turn", wraps=resolve_turn) as engine:
            self.game._resolve(STATE, BATCH, self.draw)
            with patch("nebula.publication.project_report", side_effect=fail_on_last) as projector:
                with self.assertRaisesRegex(RuntimeError, "panne simulee"):
                    self.game.publish(4)
                self.assertEqual([player for _, player in attempted], ["A", "B", "C"])
                self.assert_unpublished()
                self.game._resolve(STATE, BATCH, self.draw)
                self.game.publish(4)
                published = tuple(self.game.report(account) for account in MEMBERS)
                self.game.publish(4)
                self.game._resolve(STATE, BATCH, self.draw)
                self.assertTrue(all(self.game.report(account) is item
                                    for account, item in zip(MEMBERS, published)))
                self.assertEqual(projector.call_count, 6)
                self.assertTrue(all(result is attempted[0][0] for result, _ in attempted))
            engine.assert_called_once_with(STATE, BATCH, self.draw)
        self.draw.assert_called_once()
        self.game.authorize_exchange(ACCOUNT_A, ("B",))

    def test_panne_du_moteur_ne_produit_aucun_resultat_publiable(self):
        with self.assertRaises(InvalidTurn):
            self.game._resolve(STATE, replace(BATCH, revision="autre-revision"), self.draw)
        with self.assertRaises(PublicationError):
            self.game.publish(4)
        self.draw.assert_not_called()
        self.assert_unpublished()
        self.game._resolve(STATE, BATCH, self.draw)
        self.game.publish(4)
        self.assertEqual(self.game.report(ACCOUNT_A).knowledge.turn, 4)

    def test_resolve_refuse_une_autre_partie_un_autre_lot_ou_un_tour_saute(self):
        with self.assertRaises(PublicationError):
            self.game._resolve(replace(STATE, game="autre-partie"), BATCH, self.draw)
        with self.assertRaises(PublicationError):
            self.game._resolve(replace(STATE, turn=5), BATCH, self.draw)
        with self.assertRaises(PublicationError):
            self.game._resolve(replace(STATE, players=INITIAL.players), BATCH, self.draw)
        self.draw.assert_not_called()
        self.game._resolve(STATE, BATCH, self.draw)
        with self.assertRaises(PublicationError):
            self.game._resolve(STATE, replace(BATCH, orders=()), self.draw)
        with self.assertRaises(PublicationError):
            self.game._resolve(replace(STATE, final_turn=STATE.final_turn + 1), BATCH, self.draw)
        self.assert_unpublished()
        self.game.publish(4)
        self.draw.assert_called_once()

    def test_amorcage_refuse_projections_et_rapports_incomplets(self):
        candidate = project_report(resolve_turn(STATE, BATCH, self.draw), VIEW_A)
        with self.assertRaises(PublicationError):
            GamePublication(MEMBERS, self.initial_reports[:-1])
        with self.assertRaises(PublicationError):
            GamePublication(MEMBERS, (PublishedReport(candidate.knowledge),
                                      *self.initial_reports[1:]))

    def test_refuse_changement_du_tour_final_meme_sans_service_de_depot(self):
        self.game._resolve(STATE, BATCH, self.draw)
        self.game.publish(STATE.turn)
        changed = replace(STATE, turn=STATE.turn + 1, final_turn=STATE.final_turn + 1)
        batch = replace(BATCH, turn=changed.turn)
        with patch("nebula.publication.resolve_turn") as engine:
            with self.assertRaisesRegex(PublicationError, "tour_final_inchangeable"):
                self.game._resolve(changed, batch, self.draw)
            engine.assert_not_called()
        self.assert_denied(self.game.report, ACCOUNT_A, changed.turn)

    def test_refuse_une_projection_destinee_a_un_autre_joueur(self):
        self.game._resolve(STATE, BATCH, self.draw)

        def wrong_recipient(result, prior):
            return project_report(result, VIEW_A if prior.player == "B" else prior)

        with patch("nebula.publication.project_report", side_effect=wrong_recipient):
            with self.assertRaises(PublicationError):
                self.game.publish(4)
        self.assert_unpublished()
        self.game.publish(4)
        self.assertEqual(self.game.report(ACCOUNT_B).knowledge.player, "B")

    def test_contact_non_mutuel_ne_cree_pas_de_droit_et_ne_revoque_pas_un_droit_acquis(self):
        no_rendezvous = replace(BATCH, orders=tuple(o for o in ORDERS if o.id != "b-mouvement"))
        self.game._resolve(STATE, no_rendezvous, self.draw)
        self.game.publish(4)
        b = self.game.report(ACCOUNT_B)
        self.assertEqual(tuple(f.owner for f in b.foreign_fleets), ("A",))
        self.assertEqual(b.knowledge.encounters, ())
        self.assert_denied(self.game.authorize_exchange, ACCOUNT_A, ("B",))

        encountered = tuple(replace(report, knowledge=replace(report.knowledge, encounters=peers))
                            for report, peers in zip(self.initial_reports, (("B",), ("A",), ())))
        continuing = GamePublication(MEMBERS, encountered)
        continuing._resolve(STATE, no_rendezvous, self.draw)
        continuing.publish(4)
        self.assertEqual(continuing.report(ACCOUNT_B).knowledge.encounters, ("A",))
        self.assertIsNone(continuing.authorize_exchange(ACCOUNT_A, ("B",)))
