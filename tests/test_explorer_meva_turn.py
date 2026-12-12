"""T09z-c : ordre MEVA de l'Explorateur dans un profil résolu.

R02 § VI.6 p. 32, § VI.6.2 pp. 33–35, § III.1.5 p. 7, § VIII.1 p. 47 ;
NBL-D05, D31, D35.
"""

from dataclasses import replace
import json
import unittest

from nebula import _checkpoint
from nebula.coloniser import (
    EXPLORER_DISCOVERY_PROFILE, EXPLORER_MEVA_PROFILE, Action, CombatPlayer, Fleet, FrozenOrders, InvalidTurn,
    Order, Snapshot, UnsupportedScenario, World, action_supported, order_shape, resolve_turn,
)
from nebula.exploration import ExplorationLedger, ExplorerLedgerEntry, MevaLedger, StartPotential


def world(ident, links, owner=None, *, population=10, cap=10):
    return World(ident, links, (1, 2), owner, population, cap, 0, 0, 0, 0)


# A et C sont Explorateurs, B est Empereur. Toutes les flottes sont en W1.
WORLDS = (
    world("A0", ("W1",), "A"), world("W1", ("A0", "B0")), world("B0", ("W1",), "B"),
)
LEDGER = MevaLedger(
    (ExplorerLedgerEntry("A", ("A0", "B0", "W1"), ("A0", "W1")),
     ExplorerLedgerEntry("C", ("A0", "B0", "W1"), ())),
    (("A0", 0), ("B0", 0), ("W1", 0)),
    (StartPotential("A0", "A", 0), StartPotential("B0", "B", 0)),
)
STATE = Snapshot(
    "meva", 4, "t09z-c", EXPLORER_MEVA_PROFILE, 12,
    (CombatPlayer("A", "explorateur", 1, 1, 3, 1), CombatPlayer("B", "empereur", 0, 1, 3, 1),
     CombatPlayer("C", "explorateur", 1, 1, 3, 1)),
    WORLDS,
    (Fleet("FA", "A", "W1", 3, 0, 0), Fleet("FB", "B", "W1", 2, 0, 0), Fleet("FC", "C", "W1", 2, 0, 0)),
    exploration=LEDGER,
)
GROWTH_W1 = ("meva", 4, "mise_au_point", "croissance_meva", "W1", 0)


def meva(ident, player, fleet, vc, effect="P"):
    return Order(ident, player, Action.MEVA, fleet, effect, vc)


def finish(*orders, state=STATE, draws=None):
    draws = {} if draws is None else draws

    def source(key, bound):
        return draws[key]
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), source)


def motives(result, player):
    return dict(result.score(player).motives)


def final_world(result, ident):
    return next(w for w in result.final.worlds if w.id == ident)


def final_fleet(result, ident):
    return next(f for f in result.final.fleets if f.id == ident)


class ExplorerMevaTurnTests(unittest.TestCase):
    def test_order_is_reserved_to_the_meva_profile_and_well_formed(self):
        self.assertTrue(action_supported(EXPLORER_MEVA_PROFILE, Action.MEVA))
        self.assertFalse(action_supported(EXPLORER_DISCOVERY_PROFILE, Action.MEVA))
        self.assertTrue(order_shape(meva("m", "A", "FA", 2)))
        self.assertTrue(order_shape(meva("m", "A", "FA", 2, "CM")))
        for bad in (meva("m", "A", "FA", 0), meva("m", "A", "FA", 2, "X"), meva("m", "A", "FA", None)):
            with self.subTest(order=bad):
                self.assertFalse(order_shape(bad))
        old = replace(STATE, profile=EXPLORER_DISCOVERY_PROFILE, exploration=ExplorationLedger(
            LEDGER.explorers, LEDGER.counts, LEDGER.starts))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            finish(meva("m", "A", "FA", 1), state=old)

    def test_population_meva_costs_vc_scores_and_raises_cap_and_growth(self):
        # 2 VC P : W1 passe de 10(10) à un maximum de 20 et à 15 % de croissance.
        # 10 × 6 / 40 = 1 reste 20 : le tirage 19 < 20 donne une population de plus.
        result = finish(meva("m", "A", "FA", 2), draws={GROWTH_W1: 19})
        self.assertEqual(final_fleet(result, "FA").vc, 1)
        self.assertEqual((final_world(result, "W1").cap, final_world(result, "W1").population), (20, 12))
        self.assertEqual(motives(result, "A")["mises_en_valeur"], 40)
        self.assertEqual(motives(result, "C")["mises_en_valeur"], 0)
        self.assertNotIn("mises_en_valeur", motives(result, "B"))
        self.assertEqual(result.exploration.growth, (("W1", 2),))
        # D31 : E vaut 2 après le poids 12. C observe W1 pour la première fois : 40 − 20.
        self.assertEqual(motives(result, "C")["observations"], 20)
        self.assertEqual(dict(result.exploration.counts)["W1"], 3)
        self.assertEqual([(o.id, o.applied, o.phase) for o in result.outcomes], [("m", True, "12")])
        self.assertEqual(result.draws[-1].key, GROWTH_W1)
        # Sans tirage favorable, la croissance majorée donne 1 seule population.
        self.assertEqual(final_world(finish(meva("m", "A", "FA", 2), draws={GROWTH_W1: 20}), "W1").population, 11)

    def test_r02_growth_example_at_17_5_percent(self):
        # R02 § VI.6.2 : 3 VC P donnent +17,5 %. 63 × 7 / 40 = 11 reste 1, soit 2,5 % d'en avoir 12.
        state = replace(STATE, worlds=(WORLDS[0], world("W1", ("A0", "B0"), population=63, cap=200), WORLDS[2]))
        self.assertEqual(final_world(finish(meva("m", "A", "FA", 3), state=state, draws={GROWTH_W1: 0}),
                                     "W1").population, 75)
        self.assertEqual(final_world(finish(meva("m", "A", "FA", 3), state=state, draws={GROWTH_W1: 1}),
                                     "W1").population, 74)

    def test_growth_bonus_is_permanent_on_later_turns(self):
        first = finish(meva("m", "A", "FA", 2), draws={GROWTH_W1: 39})
        second_state = replace(
            STATE, turn=5, revision="t09z-c-5", worlds=first.final.worlds, fleets=first.final.fleets,
            exploration=first.exploration,
            players=tuple(replace(p, score=first.score(p.id).total) for p in first.players))
        key = ("meva", 5, "mise_au_point", "croissance_meva", "W1", 0)
        second = finish(state=second_state, draws={key: 0})
        # 11 × 6 / 40 = 1 reste 26 : le tirage 0 ajoute une population.
        self.assertEqual(final_world(second, "W1").population, 13)
        self.assertEqual(second.exploration.growth, (("W1", 2),))
        self.assertEqual(motives(second, "A")["mises_en_valeur"], 0)

    def test_d31_and_d35_two_explorers_share_the_last_place(self):
        state = replace(STATE, exploration=replace(LEDGER, counts=(("A0", 0), ("B0", 0), ("W1", 7))))
        key = ("meva", 4, "12", "effets-meva/1", "W1", 0)
        result = finish(meva("a", "A", "FA", 2), meva("c", "C", "FC", 1), state=state, draws={GROWTH_W1: 0})
        # Tous les VC engagés sont perdus. 20 points répartis 2/3 et 1/3 : 13 et 7 (D05, sans reste égal).
        self.assertEqual((final_fleet(result, "FA").vc, final_fleet(result, "FC").vc), (1, 1))
        self.assertEqual((motives(result, "A")["mises_en_valeur"], motives(result, "C")["mises_en_valeur"]), (13, 7))
        self.assertEqual(final_world(result, "W1").cap, 15)
        # E = 8 au sortir du poids 12, puis la première observation de C (0 point) : 9.
        self.assertEqual(dict(result.exploration.counts)["W1"], 9)
        self.assertEqual(motives(result, "C")["observations"], 0)
        self.assertNotIn(key, [d.key for d in result.draws])  # Un seul type : aucun tirage d'effet.

    def test_without_place_vc_are_lost_without_points_or_effect(self):
        state = replace(STATE, exploration=replace(LEDGER, counts=(("A0", 0), ("B0", 0), ("W1", 9))))
        result = finish(meva("a", "A", "FA", 2), state=state)
        self.assertEqual(final_fleet(result, "FA").vc, 1)
        self.assertEqual(motives(result, "A")["mises_en_valeur"], 0)
        self.assertEqual(final_world(result, "W1").cap, 10)
        self.assertEqual(result.exploration.growth, ())
        self.assertEqual(dict(result.exploration.counts)["W1"], 10)  # Observation de C seulement.

    def test_d40_orders_of_a_fleet_run_in_input_order(self):
        # FA a 3 VC. D40 : le premier ordre saisi passe, le suivant est refusé sans perte,
        # un troisième qui tient dans le reste passe encore.
        orders = (meva("z", "A", "FA", 2), meva("b", "A", "FA", 2), meva("a", "A", "FA", 1))
        result = finish(*orders, draws={GROWTH_W1: 0})
        self.assertEqual({(o.id, o.applied, o.reason) for o in result.outcomes},
                         {("z", True, None), ("b", False, "vc_meva_insuffisants_au_poids_12"), ("a", True, None)})
        self.assertEqual((final_fleet(result, "FA").vc, motives(result, "A")["mises_en_valeur"]), (0, 60))
        # Dans l'autre ordre de saisie, « b » passe à la place de « z ».
        swapped = finish(orders[1], orders[0], orders[2], draws={GROWTH_W1: 0})
        self.assertEqual({o.id for o in swapped.outcomes if not o.applied}, {"z"})

    def test_vc_are_counted_at_weight_twelve(self):
        # Après un transfert de 2 VC au poids 11, FA n'a plus qu'1 VC : 1 VC P passe, 2 VC P non.
        give = Order("a-don", "A", Action.TRANSFER_VC, "FA", "FC", 2)
        result = finish(give, meva("a1", "A", "FA", 2), meva("a2", "A", "FA", 1), draws={GROWTH_W1: 0})
        self.assertEqual({(o.id, o.applied) for o in result.outcomes if o.phase == "12"},
                         {("a1", False), ("a2", True)})
        self.assertEqual((final_fleet(result, "FA").vc, motives(result, "A")["mises_en_valeur"]), (0, 20))
        # Un transfert du poids 11 fournit les VC sacrifiés au poids 12.
        gift = Order("c-don", "C", Action.TRANSFER_VC, "FC", "FA", 2)
        result = finish(gift, meva("a1", "A", "FA", 2), meva("a2", "A", "FA", 2), draws={GROWTH_W1: 0})
        self.assertEqual((final_fleet(result, "FA").vc, motives(result, "A")["mises_en_valeur"]), (1, 80))

    def test_invalid_orders_are_refused_at_opening(self):
        cases = (
            (meva("b", "B", "FB", 1), InvalidTurn, "meva_reservee_a_l_explorateur"),
            (meva("a", "A", "FC", 1), InvalidTurn, "flotte_non_possedee"),
            (meva("a", "A", "FA", 1, "CM"), UnsupportedScenario, "meva_capacite_miniere_hors_tranche"),
        )
        for order, error, reason in cases:
            with self.subTest(reason=reason), self.assertRaisesRegex(error, reason):
                finish(order)

    def test_meva_ledger_is_required_and_checked(self):
        for ledger, error in (
            (ExplorationLedger(LEDGER.explorers, LEDGER.counts, LEDGER.starts), "registre_exploration_invalide"),
            (replace(LEDGER, growth=(("W1", 0),)), "croissance_meva_invalide"),
            (replace(LEDGER, growth=(("W1", 9),)), "croissance_meva_invalide"),
            (replace(LEDGER, growth=(("W1", 1), ("A0", 1))), "croissance_meva_invalide"),
            (replace(LEDGER, growth=(("Z", 1),)), "croissance_meva_invalide"),
        ):
            with self.subTest(error=error, ledger=ledger), self.assertRaisesRegex(InvalidTurn, error):
                finish(state=replace(STATE, exploration=ledger))
        with self.assertRaisesRegex(InvalidTurn, "registre_exploration_invalide"):
            finish(state=replace(STATE, profile=EXPLORER_DISCOVERY_PROFILE))

    def test_checkpoint_keeps_the_ledger_type(self):
        result = finish(meva("m", "A", "FA", 2), draws={GROWTH_W1: 19})
        for value, kind in ((result, type(result)), (STATE, Snapshot)):
            payload = json.loads(json.dumps(value, default=_checkpoint._encode_extra))
            self.assertEqual(_checkpoint._decode(kind, payload), value)
        old = replace(STATE, profile=EXPLORER_DISCOVERY_PROFILE,
                      exploration=ExplorationLedger(LEDGER.explorers, LEDGER.counts, LEDGER.starts))
        decoded = _checkpoint._decode(Snapshot, json.loads(json.dumps(old, default=_checkpoint._encode_extra)))
        self.assertIs(type(decoded.exploration), ExplorationLedger)

    def test_private_report_labels_the_meva_motive(self):
        from nebula._report_html import _report
        from nebula.knowledge import Knowledge, OwnFleet, WorldIntel, project_report
        from nebula.publication import PublishedReport
        prior = Knowledge(STATE.game, "A", 3, 3, (WorldIntel("W1", 3, ("A0", "B0")),), (OwnFleet("FA", "W1", 3, 0, 0),))
        report = PublishedReport._from_candidate(project_report(finish(meva("m", "A", "FA", 2),
                                                                       draws={GROWTH_W1: 19}), prior))
        self.assertIn("Mises en valeur · +40", _report(report, lambda ident: "#" + ident))

    def test_preview_marks_weight_twelve_conditions(self):
        from nebula.knowledge import BlackHoleIntel, Diagnostic, Knowledge, OwnFleet, WorldIntel, preview
        view = Knowledge(STATE.game, "A", 3, 3, (WorldIntel("W1", 3, ("A0", "H")), BlackHoleIntel("H", 3)),
                         (OwnFleet("FA", "W1", 3, 0, 0), OwnFleet("FH", "H", 1, 0, 0)))
        shown = preview(view, EXPLORER_MEVA_PROFILE, (meva("m", "A", "FA", 5),))
        self.assertTrue(shown.review.accepted)
        self.assertEqual(shown.conditional[0].conditions, ("vc_disponibles_au_poids_12", "places_au_poids_12_a_verifier"))
        # 5 VC demandés pour 3 connus : avertissement, pas refus (un transfert peut compléter).
        self.assertEqual(shown.review.diagnostics, (Diagnostic("condition", "vc_meva_au_dela_des_vc_connus", ("m",)),))
        self.assertEqual(preview(view, EXPLORER_MEVA_PROFILE, (meva("m", "A", "FA", 3),)).review.diagnostics, ())
        # Exemple D40 : 2 VC transférés hors de FA, puis 1 + 2 VC engagés.
        give = Order("t", "A", Action.TRANSFER_VC, "FA", "FX", 2)
        warned = preview(view, EXPLORER_MEVA_PROFILE, (give, meva("m1", "A", "FA", 1), meva("m2", "A", "FA", 2)))
        self.assertIn(Diagnostic("condition", "vc_meva_au_dela_des_vc_connus", ("m1", "m2")),
                      warned.review.diagnostics)
        for order, code in ((meva("m", "A", "FH", 1), "meva_flotte_ou_monde_non_autorise"),
                            (meva("m", "A", "FX", 1), "meva_flotte_ou_monde_non_autorise"),
                            (meva("m", "A", "FA", 1, "CM"), "meva_capacite_miniere_hors_tranche")):
            with self.subTest(code=code):
                self.assertEqual([d.code for d in preview(view, EXPLORER_MEVA_PROFILE, (order,)).review.diagnostics],
                                 [code])
        self.assertEqual([d.code for d in preview(view, EXPLORER_DISCOVERY_PROFILE,
                                                  (meva("m", "A", "FA", 1),)).review.diagnostics],
                         ["ordre_hors_tranche"])

    def test_replay_and_input_order_give_the_same_result(self):
        state = replace(STATE, exploration=replace(LEDGER, counts=(("A0", 0), ("B0", 0), ("W1", 7))))
        orders = (meva("a", "A", "FA", 2), meva("c", "C", "FC", 1))
        draws = {GROWTH_W1: 3}
        self.assertEqual(finish(*orders, state=state, draws=draws),
                         finish(*reversed(orders), state=state, draws=draws))


class ExplorerMevaDurableTests(unittest.TestCase):
    def test_pilot_seeds_a_meva_ledger_and_checkpoint_keeps_growth(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from nebula.local_pilot import next_snapshot, provision_pilot
        from test_explorer_turn_zero import dossier
        from test_turns import H, REFEREE, TICK

        _, start = dossier(fleet_vc=2)
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            game = provision_pilot(Path(folder) / "meva.sqlite3", start, EXPLORER_MEVA_PROFILE, H, "m1",
                                   clock=clock, referee=REFEREE)
            with game:
                initial = game._read()[0]._turn(1).initial
                self.assertIs(type(initial.exploration), MevaLedger)
                self.assertEqual(initial.exploration.growth, ())
                fleet = next(f for f in initial.fleets if f.owner == "A")
                # Le dépôt refuse ce que le moteur refuserait à l'ouverture.
                imperial = next(f for f in initial.fleets if f.owner == "B")
                for account, order, code in (
                    ("compte-b", meva("b", "B", imperial.id, 1), "meva_reservee_a_l_explorateur"),
                    ("compte-a", meva("m", "A", fleet.id, 1, "CM"), "meva_capacite_miniere_hors_tranche"),
                ):
                    with self.subTest(code=code):
                        refused = game.submit(account, 1, (order,))
                        self.assertIsNone(refused.receipt)
                        self.assertIn(code, {d.code for d in refused.review.diagnostics})
                self.assertIsNotNone(game.submit("compte-a", 1, (meva("m", "A", fleet.id, 1),)).receipt)
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
                _, _, payload = game._read()
                result = game._read()[0]._turn(1)
                parsed = json.loads(payload)
                self.assertEqual(parsed["turns"][0]["result"]["exploration"]["growth"], [[fleet.world, 1]])
                # Le registre MEVA du résultat est contrôlé à la reprise.
                for growth in ([[fleet.world, 0]], [[fleet.world, 9]]):
                    parsed["turns"][0]["result"]["exploration"]["growth"] = growth
                    with self.subTest(growth=growth), self.assertRaisesRegex(
                            ValueError, "point_de_reprise_incoherent"):
                        _checkpoint.restore(json.dumps(parsed), clock)
                del parsed["turns"][0]["result"]["exploration"]["growth"]
                with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                    _checkpoint.restore(json.dumps(parsed), clock)
                game.publish(1)
                self.assertEqual(dict(game.report("compte-a").score.motives)["mises_en_valeur"], 20)
                following = next_snapshot(game, 1, "m2")
                self.assertEqual(following.exploration.growth, ((fleet.world, 1),))
                self.assertIs(type(following.exploration), MevaLedger)


if __name__ == "__main__":
    unittest.main()
