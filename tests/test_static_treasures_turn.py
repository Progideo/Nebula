"""Oracles R02 III.6 pp. 11–13, VI.3.1 p. 29 et VIII.1 p. 48."""

from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula import _checkpoint
from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    ALI_INTELLIGENCE_PROFILE, STATIC_TREASURES_PROFILE, Action, Fleet, InvalidTurn, Order, RouteOrder,
    UnsupportedScenario, World,
)
from nebula.durable import DurableGame
from nebula.knowledge import OwnScore, preview
from nebula.local_pilot import next_snapshot, open_next
from nebula.publication import PlayerAccessDenied
from nebula.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from nebula.treasure_scores import SpecialTreasure
from nebula.turns import GameTurns, Mode, TurnFlowError
from nebula.web import create_app
from test_ali_intelligence_turn import A_ALI, MEMBERS, STATE as ALI_STATE, resolve, seeds
from test_turns import H, TICK
from test_web import request
from test_world_gift_turn import CAPTURE, BASE as GIFT_STATE, published as gift_seeds, run as resolve_gift


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
CURSED = OrdinaryTreasure("c-maudite", WORLD, "P", "couronne", "maudit")
ROYAL = OrdinaryTreasure("c-royale", WORLD, "P", "couronne", "royal")
DIAMOND = SpecialTreasurePiece("diamant-petit", WORLD, "P", SpecialTreasure.SMALL_DIAMOND)
NEUTRAL = SpecialTreasurePiece("neutre", WORLD, "Z", SpecialTreasure.GIANT_DIAMOND)
STATUE = OrdinaryTreasure("statue-ancienne", FLEET, "P", "statue", "ancien")
TOME = SpecialTreasurePiece("tome-no1", WORLD, "N", SpecialTreasure.TOME)
PIECES = (CURSED, ROYAL, DIAMOND, NEUTRAL, STATUE, TOME)
STATE = replace(
    ALI_STATE, profile=STATIC_TREASURES_PROFILE, treasures=PIECES,
    worlds=(*ALI_STATE.worlds[:2], replace(ALI_STATE.worlds[2], links=("N", "Z")),
            World("Z", ("H",), (4, 5), None, 0, 0, 0, 0, 0, 0)),
    fleets=(ALI_STATE.fleets[0], replace(ALI_STATE.fleets[1], id="P"),
            ALI_STATE.fleets[2], Fleet("reserve", "B", "N", 3, 0, 0, peaceful=True)),
)


def plain(state):
    return replace(state, profile=ALI_INTELLIGENCE_PROFILE, treasures=None)


class StaticTreasureTests(unittest.TestCase):
    def test_scores_per_role_with_shared_world_and_fleet_id_and_neutral_piece(self):
        outcome = resolve(STATE)
        self.assertEqual(outcome.treasures, PIECES)
        # A: 3 population + 35 industries + 35 actives, plus (+15−5)+10.
        self.assertEqual(outcome.score("A").total, 93)
        self.assertEqual(outcome.score("A").motives[-2:], (("tresors_ordinaires", 10), ("tresors_speciaux", 10)))
        # B: la flotte P n'est pas sur le monde P et n'a pas son propriétaire.
        self.assertEqual(outcome.score("B").total, 120)
        self.assertEqual(outcome.score("B").motives, (("tresors_ordinaires", 90), ("tresors_speciaux", 30)))
        self.assertEqual(outcome.score("C"), resolve(plain(STATE)).score("C"))
        self.assertEqual(outcome.draws, ())

    def test_negative_motives_do_not_disappear(self):
        eater = SpecialTreasurePiece("mangeur", WORLD, "P", SpecialTreasure.SMALL_EATER)
        output = resolve(replace(STATE, treasures=(CURSED, eater)))
        self.assertEqual(output.score("A").total, 53)
        self.assertEqual(output.score("A").motives[-2:], (("tresors_ordinaires", -5), ("tresors_speciaux", -15)))

    def test_inventory_shape_identity_and_scope_are_checked(self):
        self.assertEqual(resolve(replace(STATE, treasures=())).treasures, ())
        for pieces in (None, [], (ROYAL, CURSED), (CURSED, CURSED),
                       (CURSED, replace(CURSED, id="other")), (replace(CURSED, noun="Couronne"),),
                       (replace(CURSED, id=" e"),), (replace(CURSED, location="monde"),),
                       (replace(CURSED, noun="e\u0301pe\u0301e"),), (replace(DIAMOND, kind="la_chose"),),
                       (DIAMOND, replace(DIAMOND, id="second")),
                       tuple(replace(TOME, id=f"tome-{i}") for i in range(10))):
            with self.subTest(pieces=pieces), self.assertRaisesRegex(InvalidTurn, "inventaire_de_tresors_invalide"):
                resolve(replace(STATE, treasures=pieces))
        with self.assertRaisesRegex(InvalidTurn, "inventaire_de_tresors_invalide"):
            resolve(replace(STATE, profile=ALI_INTELLIGENCE_PROFILE))
        with self.assertRaisesRegex(InvalidTurn, "contenant_de_tresor_inconnu"):
            resolve(replace(STATE, treasures=(replace(CURSED, location=FLEET, holder="N"),)))
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            resolve(replace(STATE, final_turn=STATE.turn))

    def test_empty_fleet_alone_is_not_a_loss_but_neutralisation_is_outside_slice(self):
        empty = Fleet("vide", None, "Z", 0, 0, 0, peaceful=False)
        treasures = (replace(TOME, location=FLEET, holder="vide"),)
        state = replace(STATE, fleets=(*STATE.fleets, empty), treasures=treasures)
        self.assertEqual(resolve(state).treasures, treasures)
        with self.assertRaisesRegex(UnsupportedScenario, "contenant_de_tresor_non_statique"):
            resolve(replace(state, fleets=(*STATE.fleets, replace(empty, owner="B", peaceful=True))))

    def test_rejects_collections_only_where_they_would_score(self):
        adjectives = ("ancien", "brillant", "doré", "perdu", "royal")
        family = tuple(OrdinaryTreasure(f"f-{i}", WORLD, "N", "statue", adjective)
                       for i, adjective in enumerate(adjectives))
        family_by_adj = tuple(OrdinaryTreasure(f"a-{i}", WORLD, "N", noun, "royal")
                              for i, noun in enumerate(("arche", "couronne", "croix", "machine", "statue")))
        museum = tuple(OrdinaryTreasure(f"m-{i:02}", WORLD, "N", noun, adjective)
                       for i, (noun, adjective) in enumerate(
                           (n, a) for n in ("arche", "couronne", "croix", "machine") for a in adjectives[:3]
                       ))
        for pieces in (family, family_by_adj, museum):
            with self.subTest(pieces=pieces), self.assertRaisesRegex(UnsupportedScenario, "collection_de_tresors_hors_tranche"):
                resolve(replace(STATE, treasures=pieces))
        # 11 objets d'un musée, ou 4 de même nom, ne déclenchent pas la garde.
        resolve(replace(STATE, treasures=museum[:11]))
        resolve(replace(STATE, treasures=family[:4]))
        # R02 VI.3.1 : aucun bonus de famille ou musée à bord d'une flotte.
        self.assertEqual(resolve(replace(STATE, treasures=tuple(
            replace(item, location=FLEET, holder="P") for item in family
        ))).score("B").total, 210)  # +90 et quatre fois +30

    def test_at_rest_guard_catches_travel_that_returns_to_origin_and_vessel_transfers(self):
        route = RouteOrder("aller-retour", "B", Action.ROUTE, "P", path=("P", "N"))
        before = next(f for f in STATE.fleets if f.id == "P")
        old = resolve(plain(STATE), (route,))
        self.assertEqual(next(f for f in old.final.fleets if f.id == "P"), before)
        self.assertEqual([event.target for event in old.events if event.kind == "saut_trajet"], ["P", "N"])
        transfer = Order("coque", "B", Action.TRANSFER_VC, "reserve", "P", 1)
        other_way = Order("autre-sens", "B", Action.TRANSFER_VC, "P", "reserve", 1)
        for order in (route, transfer, other_way):
            with self.subTest(order=order), self.assertRaisesRegex(UnsupportedScenario, "contenant_de_tresor_non_statique"):
                resolve(STATE, (order,))
        # Le monde P porteur ne protège pas la flotte P homonyme.
        resolve(replace(STATE, treasures=(ROYAL,)), (route,))

    def test_capture_then_gift_back_is_not_static_even_if_the_final_owner_matches(self):
        state = replace(GIFT_STATE, profile=ALI_INTELLIGENCE_PROFILE, mp_loading_grants=())
        reports = gift_seeds(state)
        gift = Order("retour", "B", Action.GIFT_WORLD, "P", "A")
        control = resolve_gift(gift, CAPTURE, state=state, reports=reports)
        owners = [next(w.owner for w in control.phase(phase).worlds if w.id == "P")
                  for phase in ("initialisation", "capture", "17")]
        self.assertEqual(owners, ["A", "B", "A"])
        with self.assertRaisesRegex(UnsupportedScenario, "contenant_de_tresor_non_statique"):
            resolve_gift(gift, CAPTURE, state=replace(state, profile=STATIC_TREASURES_PROFILE, treasures=(ROYAL,)),
                         reports=reports)

    def test_checkpoint_publication_replay_next_turn_and_no_private_inventory_projection(self):
        now = H - TICK
        clock = lambda: now
        reports = seeds(STATE)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "tresors.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as game:
                self.assertTrue(game.submit("compte-A", 4, ()).review.accepted)
                now = H
                closed = game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                self.assertEqual(game.report("compte-A"), reports[0])
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-A", 4)
                with self.assertRaisesRegex(TurnFlowError, "non_publie"):
                    next_snapshot(game, 4, "suite")

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), closed)
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(4)
                game.publish(4)
                with patch("nebula.publication.project_report", side_effect=AssertionError("rapport recalculé")):
                    game.publish(4)
                report_a, report_b, report_c = (game.report(f"compte-{p}") for p in "ABC")
                self.assertEqual(report_a.score, OwnScore(93, 93, (
                    ("populations", 3), ("industries", 35), ("industries_actives", 35), ("capacite_miniere", 0),
                    ("tresors_ordinaires", 10), ("tresors_speciaux", 10),
                )))
                self.assertEqual(report_b.score, OwnScore(120, 120, (
                    ("tresors_ordinaires", 90), ("tresors_speciaux", 30),
                )))
                self.assertNotIn("tresors", str(asdict(report_c)))
                self.assertEqual(preview(report_a.knowledge, STATE.profile, ()),
                                 preview(report_a.knowledge, ALI_INTELLIGENCE_PROFILE, ()))
                admin_result = game._read()[0]._publication._resolved[4].result
                dossier = capture_replay(game, 4)
                self.assertIn('"statue-ancienne"', dossier)  # Dossier interne, pas un export joueur.
                self.assertNotIn("compte-A", dossier)
                app = create_app(game)
                a = request(app, "tour=4&monde=N", account="compte-A")["body"]
                b = request(app, "tour=4&monde=N", account="compte-B")["body"]
                c = request(app, "tour=4", account="compte-C")["body"]
                self.assertIn("Trésors ordinaires · +10", a)
                self.assertIn("Trésors spéciaux · +30", b)
                for html in (a, b, c):
                    for secret in ("c-maudite", "statue-ancienne", "tome-no1", "diamant-petit"):
                        self.assertNotIn(secret, html)
                self.assertNotIn("+90", a)
                self.assertNotIn("Trésors ordinaires", c)

                future = next_snapshot(game, 4, "suite")
                self.assertEqual(future.treasures, PIECES)
                with self.assertRaisesRegex(TurnFlowError, "inventaire_de_tresors_different"):
                    game.open(replace(future, treasures=future.treasures[1:]), H + TICK)
                swapped = replace(future, worlds=tuple(replace(w, owner="B") if w.id == "P" else w
                                                      for w in future.worlds))
                with self.assertRaisesRegex(TurnFlowError, "contenants_de_tresors_differents"):
                    game.open(swapped, H + TICK)
                self.assertEqual(open_next(game, 4, H + TICK, "suite"), future)
                now = H + TICK
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                game.publish(5)
                self.assertEqual((game.report("compte-A").score.total, game.report("compte-B").score.total), (186, 240))
            path.unlink()
            self.assertEqual(replay(dossier), admin_result)

    def test_frozen_digest_includes_inventory_and_old_ali_checkpoint_is_byte_identical(self):
        now = H - TICK

        def close(state):
            nonlocal now
            now = H - TICK
            game = GameTurns(MEMBERS, seeds(state), clock=lambda: now, mode=Mode.AUTOMATED)
            game.open(state, H)
            self.assertIsNotNone(game.submit("compte-A", 4, (A_ALI,)).receipt)
            now = H
            lot = game.close(4)
            return lot.reference.digest, _checkpoint.capture(game, {})

        first, stored = close(STATE)
        self.assertNotEqual(first, close(replace(STATE, treasures=PIECES[1:]))[0])
        self.assertNotEqual(first, close(replace(STATE, treasures=(CURSED, ROYAL, DIAMOND, NEUTRAL,
                                                                 replace(STATUE, holder="reserve"), TOME)))[0])
        self.assertEqual(first, close(STATE)[0])
        decoded = json.loads(stored)
        self.assertEqual(decoded["turns"][0]["initial"]["treasures"][4]["location"], "flotte")
        record = asdict(STATE)
        record["treasures"] = [{**asdict(CURSED), "location": WORLD.value, "kind": "unexpected"}]
        with self.assertRaises(ValueError):
            _checkpoint._decode(type(STATE), json.loads(json.dumps(record)))

        old, old_payload = close(ALI_STATE)
        self.assertEqual(old, "3299312e063a8bcb67c1431ff824f79ddee74150e1ab3d351783787c88a83870")
        self.assertEqual(sha256(old_payload.encode()).hexdigest(),
                         "cef6383403315fe9565ce2202f3272eecad9c13969b17579296efd74b4af6590")
