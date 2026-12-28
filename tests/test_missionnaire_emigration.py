"""Quatrième lot du Missionnaire : profil `missionnaire-emigration/1`.

R02 § IV.2 pp. 14–15 (ordres « E x N », « E x C », « E x P » ; « c'est le
propriétaire des convertis émigrés qui capture le monde s'il est neutre »),
§ V.3 pp. 23–24 (« en conservant le rapport avec lequel ils sont présents »),
§ VI.4.2 pp. 30–31 (conflit de Foi), § VIII.1 pp. 46–47 (poids 5, puis
« Conversion » et « Capture ») ; NBL-D45 à NBL-D54. Base `missionnaire-conversion/1`.
"""

from collections import Counter
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import random
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula.coloniser import (
    CATALOGUE, EMIGRATIONS, MISSIONARY_CONVERSION_PROFILE, MISSIONARY_EMIGRATION_PROFILE, Action, Converts, Event,
    Fleet, FrozenOrders, InvalidTurn, MiningWorld, Order, Profile, UnsupportedScenario, action_supported, resolve_turn,
)
from nebula.knowledge import (
    BlackHoleIntel, ConvertedIndustryWorldDetails, ConvertedWorldDetails, WorldIntel, preview, project_report,
    validate,
)
from nebula.local_pilot import next_snapshot, provision_pilot
from nebula.publication import PublishedReport
from nebula.report_mentions import report_scope
from nebula.turns import GameTurns, Mode
from test_missionnaire_conversion import (
    BASE_CAPTURE_STEP, MISSIONARY_CODES, STATE as M3_STATE, Draws, base_of, converts,
    envelope_orders, faith_state, final, following, motives, open_game, prior_view, refusal_code, report_worlds,
    seeded_draws, setup as m3_setup, war,
)
from test_missionnaire_possession import DurableGame_reopen, dossier
from test_turns import H, REFEREE, TICK


PROFILE = MISSIONARY_EMIGRATION_PROFILE
STATE = replace(M3_STATE, profile=PROFILE)
EN, EC, EP = Action.EMIGRATE, Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS
# Relevé de blocage qui change à l'étape de capture : limite de la base (P2).
CAPTURE_STEP_SURVEY = frozenset(("blocage_industriel_variable_hors_tranche",))
# Refus propres au lot M4 : jamais levés à la résolution d'un lot accepté.
M4_CODES = frozenset(("emigration_non_convertis_insuffisants", "emigration_convertis_insuffisants",
                      "emigration_populations_insuffisantes"))


def setup(*fleets, converts=(), **worlds):
    """Carte de M3 (E0, J0, K0, M0, N, P0) sous le profil M4."""
    return m3_setup(*fleets, converts=converts, state=STATE, **worlds)


def finish(*orders, state=STATE, draws=None):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders),
                        draws if draws is not None else Draws())


def phase_events(result, *phases):
    return [e for e in result.events if e.phase in phases]


# E0, monde de Maxtor (E) : 10 habitants dont 4 convertis de Miria (M), 10 industries.
INDUSTRIAL = {"industries": 10, "vp": 1}


class ProfileTests(unittest.TestCase):
    def test_profile_is_m3_plus_the_emigration_of_converts(self):
        def enabled(profile):
            return {name for name in dir(engine) if name.endswith("_supported")
                    and name not in ("action_supported", "probe_cargo_supported")
                    and getattr(engine, name)(profile)}
        self.assertEqual(enabled(PROFILE), enabled(MISSIONARY_CONVERSION_PROFILE) | {"missionary_emigration_supported"})
        actions = {a for a in Action if action_supported(PROFILE, a)}
        self.assertEqual(actions, {a for a in Action if action_supported(MISSIONARY_CONVERSION_PROFILE, a)} | {EC, EP})
        # Codes historiques conservés en correspondance, au poids 5.
        self.assertEqual((CATALOGUE[EN].historical, CATALOGUE[EC].historical, CATALOGUE[EP].historical),
                         ("M_m E x N M_n", "M_m E x C M_n", "M_m E x P M_n"))
        self.assertEqual({CATALOGUE[a].phase for a in (EN, EC, EP)}, {"5"})
        # Aucun autre profil n’accepte « E x C » ou « E x P », hormis M5, M6 et M7, qui reprennent M4.
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n not in ("COMPLETE_PROFILE", "CRUEL_PROFILE")] + [Profile()]
        for profile in profiles:
            if profile not in (PROFILE, engine.MISSIONARY_DECONVERSION_PROFILE, engine.MISSIONARY_PENALTIES_PROFILE,
                               engine.MISSIONARY_JIHAD_PROFILE, engine.MISSIONARY_CARGO_PROFILE,
                               engine.MISSIONARY_WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(action_supported(profile, EC) or action_supported(profile, EP))
                    self.assertFalse(engine.missionary_emigration_supported(profile))
        # Le chargement de populations n'existe dans aucune base de M4 : hors tranche (docs/archives/missionnaire.md) ; il
        # n'arrive dans la chaîne du Missionnaire qu'avec le lot C5 (`missionnaire-cargaison/1`).
        self.assertFalse(any(action_supported(PROFILE, a) for a in engine.POPULATION_CARGO_ACTIONS))

    def test_m3_profile_refuses_the_new_orders_on_both_sides(self):
        state = replace(setup(converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL), profile=MISSIONARY_CONVERSION_PROFILE)
        app = open_game(state)
        for action in (EC, EP):
            order = Order("e", "E", action, "E0", "N", 2)
            with self.subTest(action=action):
                review = app.submit("compte-e", 4, (order,)).review
                self.assertIn("ordre_hors_tranche", {d.code for d in review.diagnostics})
                with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
                    finish(order, state=state)


class R02ExamplesTests(unittest.TestCase):
    """§ IV.2 : la Foi des convertis émigrés est réputée avoir émigré."""

    def test_converts_of_another_player_capture_a_neutral_world_for_their_faith(self):
        # Maxtor (E) émigre 3 convertis de Miria (M) de E0 vers N, neutre et vide.
        state = setup(converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL, N={"population": 0})
        order = Order("e-c", "E", EC, "E0", "N", 3)
        self.assertIsNotNone(open_game(state).submit("compte-e", 4, (order,)).receipt)
        result = finish(order, state=state)
        self.assertEqual(phase_events(result, "5"), [
            Event("5", "emigration", "E0", "E", "N", 3),
            Event("5", "emigration_convertis", "E0", "M", "N", 3),
            Event("5", "capture_emigration", "N", "M"),
        ])
        weight_five = {w.id: w for w in result.phase("5").worlds}
        # L'émigration coûte 1 UP par population à Maxtor (§ IV.2).
        self.assertEqual((weight_five["E0"].population, weight_five["E0"].mp), (7, 17))
        self.assertEqual((weight_five["N"].owner, weight_five["N"].population), ("M", 3))
        # N, entièrement converti, reste à Miria ; E0 garde 1 converti (plus sa conversion).
        self.assertEqual((final(result, "N").owner, converts(result)["N"]), ("M", ("M", 3)))
        self.assertEqual(converts(result)["E0"][0], "M")
        self.assertEqual(final(result, "E0").owner, "E")
        # D45 et D47 : N rapporte à Miria dès ce tour, 20 points de plus car entièrement converti.
        self.assertEqual(motives(result, "M")["mondes_possedes"], 10)
        self.assertEqual(motives(result, "M")["mondes_convertis"], 20)
        self.assertNotIn("N", {w.id for w in result.final.worlds if w.owner == "E"})

    def test_majority_and_tie_count_converts_for_their_faith(self):
        state = setup(converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL, N={"population": 0},
                      K0={"industries": 10})
        cases = {
            # 2 N pour Maxtor, 3 C pour Miria : Miria l'emporte avec les ordres de Maxtor.
            "majorite_de_la_foi": ((Order("e-n", "E", EN, "E0", "N", 2), Order("e-c", "E", EC, "E0", "N", 3)), "M"),
            # 3 contre 3 : égalité, le monde reste neutre (§ IV.2, § VII.4).
            "egalite": ((Order("e-n", "E", EN, "E0", "N", 3), Order("e-c", "E", EC, "E0", "N", 3)), None),
            # K, propriétaire de K0, émigre 3 non-convertis : égalité entre K et la Foi de Miria, pas avec Maxtor.
            "autre_emigrant": ((Order("e-c", "E", EC, "E0", "N", 3), Order("k-n", "K", EN, "K0", "N", 3)), None),
            "autre_emigrant_minoritaire": ((Order("e-c", "E", EC, "E0", "N", 3),
                                            Order("k-n", "K", EN, "K0", "N", 2)), "M"),
        }
        for label, (orders, owner) in cases.items():
            with self.subTest(label):
                result = finish(*orders, state=state)
                self.assertEqual(result.phase("5").worlds[[w.id for w in result.phase("5").worlds].index("N")].owner,
                                 owner)
                self.assertEqual(Event("5", "capture_emigration", "N", owner) in result.events, owner is not None)

    def test_the_missionary_emigrating_his_own_converts_adds_both_parts(self):
        # Miria possède M0 avec 4 de ses convertis : « E 2 N » et « E 2 C » comptent 4 pour elle.
        state = setup(converts=(Converts("M0", "M", 4),), M0=INDUSTRIAL, N={"population": 0},
                      K0={"industries": 10})
        result = finish(Order("m-n", "M", EN, "M0", "N", 2), Order("m-c", "M", EC, "M0", "N", 2),
                        Order("k-n", "K", EN, "K0", "N", 3), state=state)
        self.assertIn(Event("5", "capture_emigration", "N", "M"), result.events)
        self.assertEqual(converts(result)["N"][0], "M")


class ProRataTests(unittest.TestCase):
    """NBL-D53 : « E x P » au prorata, demi-unité aux non-convertis, cumul par identifiant."""

    M15 = {"population": 86, "cap": 100, "industries": 60, "mp": 60, "vp": 1}

    def test_d46_example_forty_three_populations(self):
        # M_15 (ici E0) : 86 habitants dont 12 convertis de Miria ; « E 43 P » → 37 N et 6 C.
        state = setup(converts=(Converts("E0", "M", 12),), E0=self.M15, N={"population": 0, "cap": 100})
        order = Order("e-p", "E", EP, "E0", "N", 43)
        self.assertIsNotNone(open_game(state).submit("compte-e", 4, (order,)).receipt)
        result = finish(order, state=state)
        self.assertEqual(phase_events(result, "5"), [
            Event("5", "emigration", "E0", "E", "N", 43),
            Event("5", "emigration_convertis", "E0", "M", "N", 6),
            Event("5", "capture_emigration", "N", "E"),  # 37 non-convertis contre 6 convertis
        ])
        weight_five = {w.id: w for w in result.phase("5").worlds}
        self.assertEqual((weight_five["E0"].population, weight_five["N"].population), (43, 43))

    def test_rounding_goes_half_to_non_converts_and_cumulates_by_identifier(self):
        # 4 habitants dont 2 convertis : rapport 1/2.
        state = setup(converts=(Converts("E0", "M", 2),), E0={"population": 4, "industries": 10, "vp": 1},
                      N={"population": 0}, P0={"population": 10})

        def parts(*orders):
            result = finish(*orders, state=state)
            return {e.target: e.amount for e in result.events if e.kind == "emigration_convertis"}
        self.assertEqual(parts(Order("a", "E", EP, "E0", "N", 1)), {})        # 0,5 → 0 C
        self.assertEqual(parts(Order("a", "E", EP, "E0", "N", 3)), {"N": 1})  # 1,5 → 1 C
        # Deux ordres d'une population : cumul 0,5 → 0 puis 1 → 1. Le second (par identifiant) emporte le converti.
        self.assertEqual(parts(Order("a", "E", EP, "E0", "N", 1), Order("b", "E", EP, "E0", "P0", 1)), {"P0": 1})
        self.assertEqual(parts(Order("b", "E", EP, "E0", "N", 1), Order("a", "E", EP, "E0", "P0", 1)), {"N": 1})

    def test_pro_rata_applies_to_what_explicit_orders_leave(self):
        # 10 habitants, 4 convertis. « E 2 C » laisse 6 N et 2 C ; « E 4 P » → 3 N et 1 C.
        state = setup(converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL, N={"population": 0}, P0={"population": 10})
        result = finish(Order("a", "E", EC, "E0", "P0", 2), Order("b", "E", EP, "E0", "N", 4), state=state)
        self.assertEqual([(e.target, e.amount) for e in result.events if e.kind == "emigration_convertis"],
                         [("P0", 2), ("N", 1)])
        self.assertIn(Event("5", "capture_emigration", "N", "E"), result.events)  # 3 N contre 1 C
        # Sans convertis, « E x P » vaut « E x N » : mêmes événements et même état.
        plain = setup(E0=INDUSTRIAL, N={"population": 0})
        self.assertEqual(finish(Order("b", "E", EP, "E0", "N", 4), state=plain).phases,
                         finish(Order("b", "E", EN, "E0", "N", 4), state=plain).phases)


class ArrivalTests(unittest.TestCase):
    """NBL-D54 : fusion avec la même Foi, conflit A3 à l'étape « Conversion » sinon."""

    def test_arrivals_join_the_converts_of_their_faith(self):
        state = setup(converts=(Converts("E0", "M", 4), Converts("P0", "M", 2)), E0=INDUSTRIAL)
        draws = Draws(arrondi_conversion=3)
        result = finish(Order("e-c", "E", EC, "E0", "P0", 3), state=state, draws=draws)
        # 2 + 3 = 5 convertis de Miria avant la conversion : 1,25 → 6 avec un tirage défavorable.
        self.assertEqual(converts(result)["P0"], ("M", 6))
        self.assertFalse(any(e.kind == "conflit_de_foi" for e in result.events))
        self.assertEqual(final(result, "P0").owner, "P")  # un monde possédé n'est pas capturé (§ IV.2)

    def test_arrivals_of_another_faith_meet_in_the_faith_conflict(self):
        # P0 (P) porte 5 convertis de Jason (J) ; Maxtor y émigre 3 convertis de Miria.
        state = setup(converts=(Converts("E0", "M", 4), Converts("P0", "J", 5)), E0=INDUSTRIAL)
        order = Order("e-c", "E", EC, "E0", "P0", 3)
        # Arrondis défavorables : J 5 + 1 = 6, M 3 + 0 = 3. A3 : J 5/6, M 1/6 (J sur [0, 5)).
        for value, winner, loser in ((0, ("J", 6), ("M", 3)), (5, ("M", 3), ("J", 5))):
            with self.subTest(value=value):
                draws = Draws(arrondi_conversion=3, conflit_de_foi=value)
                result = finish(order, state=state, draws=draws)
                weight_five = {w.id: w for w in result.phase("5").worlds}
                self.assertEqual(weight_five["P0"].population, 13)
                self.assertEqual(converts(result)["P0"], winner)
                self.assertIn(Event("conversion", "conflit_de_foi", "P0", winner[0], amount=winner[1]), result.events)
                self.assertIn(Event("conversion", "convertis_perdus", "P0", loser[0], winner[0], loser[1]),
                              result.events)
                self.assertEqual([(k[3], k[4], b) for k, b in draws.keys if k[2] == "conversion"],
                                 [("arrondi_conversion", "E0:M", 4), ("arrondi_conversion", "P0:J", 4),
                                  ("arrondi_conversion", "P0:M", 4), ("conflit_de_foi", "P0", 6)])
                # D49 : la Foi perdante voit P0 ; Maxtor le voit comme toute émigration.
                self.assertIsNotNone(report_worlds(result, loser[0], state)["P0"].details)
                self.assertEqual(final(result, "P0").owner, "P")

    def test_two_faiths_arriving_on_a_neutral_world(self):
        # E émigre 3 convertis de Miria, K (Missionnaire) 2 convertis de Jason : Miria prend N
        # au poids 5 (3 contre 2), puis le conflit de Foi départage les convertis.
        state = setup(converts=(Converts("E0", "M", 4), Converts("K0", "J", 3)), E0=INDUSTRIAL,
                      K0={"industries": 10}, N={"population": 0})
        orders = (Order("e-c", "E", EC, "E0", "N", 3), Order("k-c", "K", EC, "K0", "N", 2))
        app = open_game(state)
        for p, mine in (("e", orders[:1]), ("k", orders[1:])):
            self.assertIsNotNone(app.submit("compte-" + p, 4, mine).receipt)
        # A3 sur {M: 3, J: 2} : M 7/10, J 3/10 (J sur [0, 3)).
        for value, expected in ((3, ("M", 3)), (0, ("J", 2))):
            with self.subTest(value=value):
                result = finish(*orders, state=state, draws=Draws(arrondi_conversion=3, conflit_de_foi=value))
                self.assertIn(Event("5", "capture_emigration", "N", "M"), result.events)
                self.assertEqual(converts(result)["N"], expected)
                self.assertEqual(final(result, "N").owner, "M")
                self.assertEqual(motives(result, "K"), {"mondes_possedes": 5, "mondes_convertis": 0, "convertis": 0})


class VisibilityTests(unittest.TestCase):
    """D49 inchangée : l'émigrant de convertis d'une autre Foi ne voit rien de plus qu'avec « E x N »."""

    def test_order_giver_sees_the_same_worlds_as_with_non_converts(self):
        state = setup(converts=(Converts("E0", "M", 4), Converts("J0", "J", 2)), E0=INDUSTRIAL)
        with_converts = finish(Order("e", "E", EC, "E0", "P0", 3), state=state)
        with_non_converts = finish(Order("e", "E", EN, "E0", "P0", 3), state=state)
        self.assertEqual(report_scope(with_converts, "E").visible, report_scope(with_non_converts, "E").visible)
        self.assertEqual(report_scope(with_converts, "E").mentions, report_scope(with_non_converts, "E").mentions)
        # Miria apprend P0 par ses convertis (D49) ; sans eux, elle ne le voit pas.
        self.assertIn("P0", report_scope(with_converts, "M").visible)
        self.assertNotIn("P0", report_scope(with_non_converts, "M").visible)
        # Les tiers n'apprennent rien.
        for ident in ("J", "K"):
            with self.subTest(player=ident):
                self.assertEqual(report_scope(with_converts, ident).visible,
                                 report_scope(with_non_converts, ident).visible)
                self.assertNotIn("P0", report_scope(with_converts, ident).visible)

    def test_converted_details_published_to_the_owner_and_the_faith(self):
        state = setup(converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL, N={"population": 0})
        result = finish(Order("e", "E", EC, "E0", "N", 3), state=state)
        self.assertEqual(report_worlds(result, "M", state)["N"].details,
                         ConvertedIndustryWorldDetails("M", 3, 20, 0, 20, 0, 0, 0, "missionnaire", 3, "M"))
        e_view = report_worlds(result, "E", state)["N"].details
        self.assertEqual((type(e_view), e_view.owner, e_view.converts, e_view.faith),
                         (ConvertedWorldDetails, "M", 3, "M"))
        self.assertIn("N", project_report(result, prior_view("M", state)).captures)


class RefusalTests(unittest.TestCase):
    """Parité dépôt / résolution, avec le pire cas de la surpopulation d'ouverture."""

    def test_worst_opening_losses_bound_each_category(self):
        # 14 habitants, plafond 10, 7 convertis : 4 excédentaires peuvent mourir dans l'une ou l'autre catégorie.
        state = setup(converts=(Converts("E0", "M", 7),), E0={"population": 14, "cap": 10, "industries": 10, "vp": 1})
        view = prior_view("E", state)
        worst = {  # tous les excédentaires tirés dans la catégorie visée, puis morts
            EC: Draws(surpopulation_categorie=lambda key, bound: bound - 1, surpopulation=0),
            EN: Draws(surpopulation_categorie=0, surpopulation=0),
        }
        codes = {EC: "emigration_convertis_insuffisants", EN: "emigration_non_convertis_insuffisants"}
        for action in (EC, EN):
            for amount in range(1, 8):
                order = Order("e", "E", action, "E0", "N", amount)
                review = validate(view, PROFILE, (order,))
                with self.subTest(action=action, amount=amount):
                    self.assertEqual(review.accepted, amount <= 3, [d.code for d in review.diagnostics])
                    if review.accepted:
                        finish(order, state=state, draws=worst[action])
                    else:
                        self.assertIn(codes[action], {d.code for d in review.diagnostics})
                        with self.assertRaisesRegex(UnsupportedScenario, codes[action]):
                            finish(order, state=state, draws=worst[action])
        # Le pire cas est celui d'une seule catégorie : 3 + 3 restent recevables ensemble.
        both = (Order("c", "E", EC, "E0", "N", 3), Order("n", "E", EN, "E0", "N", 3))
        self.assertTrue(validate(view, PROFILE, both).accepted)
        for draws in worst.values():
            finish(*both, state=state, draws=draws)

    def test_few_converts_on_an_overpopulated_world_refuse_only_present_orders(self):
        # 14 habitants, plafond 10, 2 convertis : l'excédent (4) dépasse les convertis.
        # Sans « E x C », rien n'est refusé ; « E 1 N » et « C 1 VP » restent recevables.
        state = setup(converts=(Converts("E0", "M", 2),), E0={"population": 14, "cap": 10, "industries": 10, "vp": 1})
        view = prior_view("E", state)
        for order in (Order("n", "E", EN, "E0", "N", 1), Order("vp", "E", Action.BUILD_VP, "E0", amount=1)):
            with self.subTest(order=order.action):
                review = validate(view, PROFILE, (order,))
                self.assertFalse({d.code for d in review.diagnostics} & M4_CODES, review.diagnostics)
                self.assertTrue(review.accepted, review.diagnostics)
                for draws in (Draws(surpopulation_categorie=0, surpopulation=0),
                              Draws(surpopulation_categorie=lambda key, bound: bound - 1, surpopulation=0)):
                    finish(order, state=state, draws=draws)
        # Plus de convertis que le plafond : un ordre sans émigration n'est pas refusé.
        crowded = setup(converts=(Converts("E0", "M", 12),), E0={"population": 14, "cap": 10, "industries": 10,
                                                                   "vp": 1})
        review = validate(prior_view("E", crowded), PROFILE, (Order("vp", "E", Action.BUILD_VP, "E0", amount=1),))
        self.assertFalse({d.code for d in review.diagnostics} & M4_CODES, review.diagnostics)

    def test_converts_are_summed_over_the_orders_of_a_world(self):
        state = setup(converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL)
        app = open_game(state)
        two = (Order("a", "E", EC, "E0", "N", 3), Order("b", "E", EC, "E0", "P0", 2))
        review = app.submit("compte-e", 4, two).review
        self.assertIn("emigration_convertis_insuffisants", {d.code for d in review.diagnostics})
        with self.assertRaisesRegex(UnsupportedScenario, "emigration_convertis_insuffisants"):
            finish(*two, state=state)
        self.assertIsNotNone(app.submit("compte-e", 4, (two[0], replace(two[1], amount=1))).receipt)

    def test_no_converts_no_emigration_of_converts(self):
        state = setup(E0=INDUSTRIAL)
        order = Order("e", "E", EC, "E0", "N", 1)
        self.assertIn("emigration_convertis_insuffisants",
                      {d.code for d in open_game(state).submit("compte-e", 4, (order,)).review.diagnostics})
        with self.assertRaisesRegex(UnsupportedScenario, "emigration_convertis_insuffisants"):
            finish(order, state=state)
        # « E x P » reste recevable : il n'emmène que des non-convertis.
        self.assertIsNotNone(open_game(state).submit("compte-e", 4, (replace(order, action=EP),)).receipt)

    def test_only_the_owner_of_the_world_gives_the_order(self):
        # R02 § IV.2 : « en tant que propriétaire du monde ». Miria ne peut pas émigrer ses convertis de E0.
        state = setup(converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL)
        order = Order("m", "M", EC, "E0", "N", 2)
        self.assertIn("source_ou_liaison_non_autorisee",
                      {d.code for d in open_game(state).submit("compte-m", 4, (order,)).review.diagnostics})
        with self.assertRaisesRegex(InvalidTurn, "emigration_source_ou_liaison_invalide"):
            finish(order, state=state)

    def test_emptying_the_world_stays_refused(self):
        state = setup(converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL)
        orders = (Order("a", "E", EC, "E0", "N", 4), Order("b", "E", EN, "E0", "N", 6))
        self.assertIn("emigration_videant_le_monde_hors_tranche",
                      {d.code for d in open_game(state).submit("compte-e", 4, orders).review.diagnostics})
        with self.assertRaisesRegex(UnsupportedScenario, "monde_vide_apres_emigration"):
            finish(*orders, state=state)

    def test_preview_names_the_conditions(self):
        state = setup(converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL)
        effects = preview(prior_view("E", state), PROFILE,
                          (Order("a", "E", EC, "E0", "N", 1), Order("b", "E", EP, "E0", "N", 2))).conditional
        self.assertIn("capture_par_la_foi_des_convertis", effects[0].conditions)
        self.assertIn("repartition_au_prorata_au_poids_5", effects[1].conditions)


class EqualityWithM3Tests(unittest.TestCase):
    """Sans ordre M4, le profil donne exactement le résultat de M3."""

    def test_same_result_without_m4_orders(self):
        rng = random.Random(20261214)
        compared = Counter()
        for seed in range(150):
            m3 = faith_state(rng, seed)
            m4 = replace(m3, profile=PROFILE)
            app3, app4 = open_game(m3), open_game(m4)
            batch = []
            for p in m3.players:
                orders = envelope_orders(rng, m3, p.id)
                account = "compte-" + p.id.lower()
                r3, r4 = app3.submit(account, 4, orders), app4.submit(account, 4, orders)
                rename = {"emigration_de_convertis_hors_tranche": "emigration_non_convertis_insuffisants"}
                self.assertEqual([(d.severity, rename.get(d.code, d.code), d.orders) for d in r3.review.diagnostics],
                                 [(d.severity, d.code, d.orders) for d in r4.review.diagnostics])
                if r4.receipt is not None:
                    batch.extend(orders)
            try:
                expected = replace(finish(*batch, state=m3, draws=seeded_draws(seed)), profile=PROFILE)
            except (UnsupportedScenario, InvalidTurn) as error:
                expected = (type(error), str(error))
            try:
                actual = finish(*batch, state=m4, draws=seeded_draws(seed))
            except (UnsupportedScenario, InvalidTurn) as error:
                actual = (type(error), str(error))
            with self.subTest(seed=seed):
                self.assertEqual(actual, expected)
            compared["refus" if isinstance(actual, tuple) else "resolus"] += 1
            compared["emigrations"] += sum(o.action is EN for o in batch)
        self.assertGreater(compared["resolus"], 30, compared)
        self.assertGreater(compared["emigrations"], 20, compared)


class ReplayTests(unittest.TestCase):
    def test_replay_and_input_order(self):
        state = setup(war("FJ", "J", "P0", 9), converts=(Converts("E0", "M", 4), Converts("P0", "J", 2)),
                      E0=INDUSTRIAL, N={"population": 0})
        orders = (Order("e-1", "E", EP, "E0", "N", 3), Order("e-2", "E", EC, "E0", "P0", 2),
                  Order("e-3", "E", EP, "E0", "P0", 2), Order("j-paix", "J", Action.SET_PEACE, "FJ"))
        draws = lambda: Draws(arrondi_conversion=1, conflit_de_foi=lambda key, bound: bound - 1)
        first = finish(*orders, state=state, draws=draws())
        self.assertEqual(first, finish(*orders, state=state, draws=draws()))
        self.assertEqual(first, finish(*reversed(orders), state=state, draws=draws()))
        self.assertEqual(first, finish(*orders[2:], *orders[:2], state=state, draws=draws()))
        # Reste 6 N et 2 C après « E 2 C » : 3 P → 0,75 cumulé → 1 C ; 5 P → 1,25 → 1 C, rien de plus.
        self.assertEqual([(e.target, e.amount) for e in first.events if e.kind == "emigration_convertis"],
                         [("N", 1), ("P0", 2)])


class OwnLotCaptureTests(unittest.TestCase):
    """NBL-D54, dépôt : la cible n'est une capture potentielle du donneur que s'il gagne avec son propre lot."""

    def scene(self, **e0):
        # E0 (Maxtor) : 10 habitants dont 4 convertis de Miria ; FE, 3 VC d'E, en orbite de N neutre et vide.
        return setup(war("FE", "E", "N", 3), converts=(Converts("E0", "M", 4),),
                     E0={**INDUSTRIAL, **e0}, N={"population": 0})

    def check(self, state, emigrations, owner, draws=None):
        """Les transferts vers protections suivent la capture potentielle, au dépôt comme à la résolution."""
        for action in (Action.TRANSFER_VC_TO_VI, Action.TRANSFER_VC_TO_VP):
            transfer = Order("t", "E", action, "FE", None, 1)
            with self.subTest(action=action):
                review = open_game(state).submit("compte-e", 4, (*emigrations, transfer)).review
                self.assertIsNotNone(open_game(state).submit("compte-e", 4, emigrations).receipt)
                if owner == "E":
                    self.assertTrue(review.accepted, [d.code for d in review.diagnostics])
                    result = finish(*emigrations, transfer, state=state, draws=draws)
                    ship = "vi" if action is Action.TRANSFER_VC_TO_VI else "vp"
                    self.assertEqual((final(result, "N").owner, getattr(final(result, "N"), ship)), ("E", 1))
                    continue
                self.assertEqual([(d.severity, d.code, d.orders) for d in review.diagnostics],
                                 [("erreur", "protection_de_monde_neutre_hors_tranche", ("t",))])
                if owner is None:
                    # Ce que le dépôt évite : le monde reste neutre et la résolution lève.
                    with self.assertRaisesRegex(UnsupportedScenario, "protection_de_monde_neutre_hors_tranche"):
                        finish(*emigrations, transfer, state=state, draws=draws)
                else:
                    # I1 : sans le refus, les VC de Maxtor deviendraient les protections du monde de Miria.
                    result = finish(*emigrations, transfer, state=state, draws=draws)
                    self.assertEqual(final(result, "N").owner, owner)

    def test_tie_from_the_order_givers_own_lot(self):
        state = self.scene()
        for label, emigrations in {
            "e_4_p": (Order("a", "E", EP, "E0", "N", 4),),  # D53 : 2 N et 2 C
            "e_2_n_e_2_c": (Order("a", "E", EN, "E0", "N", 2), Order("b", "E", EC, "E0", "N", 2)),
        }.items():
            with self.subTest(label):
                self.assertEqual([e for e in finish(*emigrations, state=state).events
                                  if e.kind == "capture_emigration"], [])
                self.check(state, emigrations, None)

    def test_faith_wins_with_the_order_givers_converts(self):
        # I1 : « E 3 C » seul, N passe à Miria au poids 5.
        self.check(self.scene(), (Order("a", "E", EC, "E0", "N", 3),), "M")
        self.check(self.scene(), (Order("a", "E", EN, "E0", "N", 1), Order("b", "E", EC, "E0", "N", 2)), "M")

    def test_order_giver_strictly_ahead_keeps_the_potential_capture(self):
        state = self.scene()
        for emigrations in ((Order("a", "E", EN, "E0", "N", 3), Order("b", "E", EC, "E0", "N", 2)),
                            (Order("a", "E", EN, "E0", "N", 3),),
                            (Order("a", "E", EP, "E0", "N", 5),)):  # 5 × 4 / 10 = 2 C, 3 N
            with self.subTest(orders=emigrations):
                self.check(state, emigrations, "E")

    def test_several_departure_worlds_are_summed(self):
        # P0 envoie 1 non-converti de plus à Maxtor : E0 « E 2 N » + « E 2 C » ne fait plus égalité.
        state = setup(war("FE", "E", "N", 3), converts=(Converts("E0", "M", 4),),
                      E0=INDUSTRIAL, M0={"owner": "E", "industries": 10}, N={"population": 0})
        tie = (Order("a", "E", EN, "E0", "N", 2), Order("b", "E", EC, "E0", "N", 2))
        self.check(state, tie + (Order("c", "E", EN, "M0", "N", 1),), "E")
        self.check(state, tie, None)

    def test_missionary_emigrating_his_own_converts_counts_them(self):
        # Miria possède M0 avec 4 de ses convertis : « E 2 N » + « E 2 C » comptent 4 pour elle.
        state = setup(war("FM", "M", "N", 3), converts=(Converts("M0", "M", 4),), M0=INDUSTRIAL, N={"population": 0})
        transfer = Order("t", "M", Action.TRANSFER_VC_TO_VI, "FM", None, 1)
        emigrations = (Order("a", "M", EN, "M0", "N", 2), Order("b", "M", EC, "M0", "N", 2))
        self.assertTrue(open_game(state).submit("compte-m", 4, (*emigrations, transfer)).review.accepted)
        self.assertEqual(final(finish(*emigrations, transfer, state=state), "N").vi, 1)

    def test_worst_opening_losses_decide(self):
        # 14 habitants, plafond 10, 5 convertis : « E 6 P » donne 4 N et 2 C sans mort, mais
        # 3 N et 3 C si les 4 excédentaires sont des non-convertis morts (égalité).
        state = self.scene(population=14, cap=10)
        state = replace(state, converts=(Converts("E0", "M", 5),))
        emigrations = (Order("a", "E", EP, "E0", "N", 6),)
        worst = Draws(surpopulation_categorie=0, surpopulation=0)
        self.check(state, emigrations, None, draws=worst)
        # Sans le pire cas, Maxtor l'aurait emporté : la résolution donnerait N à E.
        spared = Draws(surpopulation=1)
        self.assertIn(Event("5", "capture_emigration", "N", "E"), finish(*emigrations, state=state, draws=spared).events)

    def test_other_uses_of_the_potential_capture(self):
        # Chargement de MP et transfert depuis le monde : possibles seulement si le lot du donneur gagne.
        state = setup(war("FE", "E", "N", 3), converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL,
                      N={"population": 0, "vp": 1})
        uses = {Order("u", "E", Action.LOAD_MP, "FE", None, 1): "possession_monde_de_charge_non_etablie",
                Order("u", "E", Action.VP_TO_VI, "N", None, 1): "transfert_vaisseaux_ou_orbite_non_autorise",
                Order("u", "E", Action.TRANSFER_VP_TO_FLEET, "N", "FE", 1): "transfert_vaisseaux_ou_orbite_non_autorise"}
        tie = (Order("a", "E", EP, "E0", "N", 4),)
        ahead = (Order("a", "E", EN, "E0", "N", 3),)
        for use, code in uses.items():
            with self.subTest(use=use.action):
                refused = validate(prior_view("E", state), PROFILE, (*tie, use))
                self.assertIn(("erreur", code), {(d.severity, d.code) for d in refused.diagnostics})
                accepted = validate(prior_view("E", state), PROFILE, (*ahead, use))
                self.assertTrue(accepted.accepted, [d.code for d in accepted.diagnostics])
                finish(*ahead, use, state=state)

    def test_m3_and_other_players_are_unchanged(self):
        # Sans ordre M4, la cible d'un « E x N » reste une capture potentielle, comme dans M3.
        state = self.scene()
        transfer = Order("t", "E", Action.TRANSFER_VC_TO_VI, "FE", None, 1)
        order = Order("a", "E", EN, "E0", "N", 2)
        m3 = replace(state, profile=MISSIONARY_CONVERSION_PROFILE)
        self.assertEqual(validate(prior_view("E", m3), MISSIONARY_CONVERSION_PROFILE, (order, transfer)),
                         validate(prior_view("E", state), PROFILE, (order, transfer)))
        # Sans émigration, M4 refuse au dépôt ce que la résolution refuse ; M3 garde sa limite.
        self.assertEqual([d.code for d in validate(prior_view("E", state), PROFILE, (transfer,)).diagnostics],
                         ["protection_de_monde_neutre_hors_tranche"])
        self.assertTrue(validate(prior_view("E", m3), MISSIONARY_CONVERSION_PROFILE, (transfer,)).accepted)
        for profile_state in (state, m3):
            with self.assertRaisesRegex(UnsupportedScenario, "protection_de_monde_neutre_hors_tranche"):
                finish(transfer, state=profile_state)


class MissionaryIndustryCostTests(unittest.TestCase):
    """I2 : le coût d'une industrie du Missionnaire (R02 § IV.5 p. 20 : 5 UP, 5 VI) est publié."""

    def test_budget_counts_five_units_per_industry(self):
        # A (ici Miria) : 8 habitants, 40 industries, 29 MP ; budget de 8 UP.
        for profile in (MISSIONARY_CONVERSION_PROFILE, PROFILE):
            state = replace(setup(M0={"population": 8, "industries": 40, "mp": 29}), profile=profile)
            too_much = (Order("i", "M", Action.BUILD_INDUSTRY, "M0", None, 1),
                        Order("v", "M", Action.BUILD_VP, "M0", None, 4))
            with self.subTest(profile=profile.slice):
                review = open_game(state).submit("compte-m", 4, too_much).review
                self.assertEqual([(d.severity, d.code) for d in review.diagnostics],
                                 [("erreur", "budget_connu_insuffisant")])
                with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
                    finish(*too_much, state=state)
                enough = (too_much[0], replace(too_much[1], amount=3))
                self.assertTrue(open_game(state).submit("compte-m", 4, enough).review.accepted)
                self.assertEqual(final(finish(*enough, state=state), "M0").industries, 41)
                effect = preview(prior_view("M", state), profile, enough[:1]).conditional[0]
                self.assertEqual((effect.resource, effect.cost), ("UP", 5))


class RobustnessAndDraftTests(unittest.TestCase):
    def test_faith_conflict_on_an_empty_world_is_guarded(self):
        state = setup(converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL, N={"population": 0})
        worlds = {w.id: w for w in state.worlds}
        players = {p.id: p for p in state.players}
        contested = {"N": Counter({"M": 2, "J": 1})}
        with self.assertRaisesRegex(UnsupportedScenario, "conflit_de_foi_sans_population_hors_tranche"):
            engine._apply_conversion(state, worlds, {}, players, {}, [], Draws(), contested)

    def test_draft_labels_for_m4_orders_and_refusals(self):
        from nebula._draft_html import _DIAGNOSTICS, _label
        view = prior_view("E", setup(converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL))
        self.assertEqual(_label(view, Order("a", "E", EC, "E0", "N", 2)), "Émigrer des convertis de E0 vers N")
        self.assertEqual(_label(view, Order("a", "E", EP, "E0", "N", 2)), "Émigrer des populations de E0 vers N")
        for code in ("emigration_non_convertis_insuffisants", "emigration_convertis_insuffisants",
                     "protection_de_monde_neutre_hors_tranche"):
            self.assertIn(code, _DIAGNOSTICS)


def deposit_game(state):
    reports = tuple(PublishedReport(prior_view(p.id, state)) for p in state.players)
    members = {"compte-" + p.id.lower(): p.id for p in state.players}
    now = [H - TICK]
    app = GameTurns(members, reports, clock=lambda: now[0], mode=Mode.AUTOMATED)
    app.open(state, H)
    return app, now


class DurableTests(unittest.TestCase):
    def test_checkpoint_round_trip_and_next_turn(self):
        state = setup(converts=(Converts("E0", "M", 4),), E0=INDUSTRIAL, N={"population": 0})
        app, now = deposit_game(state)
        self.assertIsNotNone(app.submit("compte-e", 4, (Order("e-c", "E", EC, "E0", "N", 3),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, Draws())
        result = app._publication._resolved[4].result
        self.assertEqual((final(result, "N").owner, converts(result)["N"]), ("M", ("M", 3)))
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(restored._publication._resolved[4].result.profile, PROFILE)
        self.assertIn("N", restored.report("compte-m", 4).captures)
        restored.open(following(state, result, "v5"), H + timedelta(days=7))


class PilotTests(unittest.TestCase):
    def test_pilot_emigrates_its_converts_on_the_second_turn(self):
        start = dossier()
        now = [H - TICK]
        clock = lambda: now[0]
        to_war = tuple(Order(f"guerre-{i}", "A", Action.SET_WAR, f"48-{i}") for i in range(1, 5))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "emigration.sqlite3"
            with provision_pilot(path, start, PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                self.assertIsNotNone(game.submit("compte-a", 1, to_war).receipt)
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                view = game.report("compte-a").knowledge
                worlds = {w.id: w for w in view.worlds}
                self.assertEqual(worlds["48"].details.converts, 1)
                target = next(n for n in sorted(worlds["48"].links)
                              if not isinstance(worlds.get(n), BlackHoleIntel)
                              and (worlds.get(n) is None or worlds[n].details is None or worlds[n].details.owner is None))
                nxt = next_snapshot(game, 1, "p2")
                now[0] = H + timedelta(days=7) - TICK
                game.open(nxt, H + timedelta(days=7))
                too_many = game.submit("compte-a", 2, (Order("a-c", "A", EC, "48", target, 2),))
                self.assertIn("emigration_convertis_insuffisants", {d.code for d in too_many.review.diagnostics})
                self.assertIsNotNone(game.submit("compte-a", 2, (Order("a-c", "A", EC, "48", target, 1),)).receipt)
                now[0] = H + timedelta(days=7)
                batch = game.close(2)
                game.prepare_seed(2, "43" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(2)
            with DurableGame_reopen(path, clock) as game:
                game.publish(2)
                report = game.report("compte-a")
                self.assertIn(target, report.captures)
                self.assertEqual(dict(report.score.motives)["mondes_possedes"], 10)
                final_turn = next_snapshot(game, 2, "p3")
                self.assertEqual(next(c.faith for c in final_turn.converts if c.world == target), "A")
                self.assertEqual(next(w.owner for w in final_turn.worlds if w.id == target), "A")


def emigration_state(rng, seed):
    """`faith_state` de M3 sous le profil M4, avec des mondes possédés capables d'émigrer."""
    state = faith_state(rng, seed)
    worlds = []
    for w in state.worlds:
        if w.owner and rng.random() < 0.8:
            w = replace(w, industries=max(w.industries, rng.choice((3, 10, 15))), mp=max(w.mp, 10))
        worlds.append(w)
    return replace(state, profile=PROFILE, worlds=tuple(worlds))


def emigration_orders(rng, state, ident):
    """« E x N », « E x C » et « E x P », plus des postures du poids 1.

    Les déplacements, tirs et transferts de M3 font surtout lever les limites de la
    base (blocage variable) : M3 les recette déjà ; ici, le tour 4 vise l'émigration.
    """
    orders = []
    for f in state.fleets:
        if f.owner == ident and rng.random() < 0.3:
            orders.append(Order(f"{ident.lower()}-p{len(orders)}", ident,
                                Action.SET_PEACE if not f.peaceful else Action.SET_WAR, f.id))
    counts = {c.world: c.count for c in state.converts}
    # Évitait la limite de la base `emigration_et_blocage_hors_tranche` (non contrôlée au dépôt,
    # « M09d »), levée depuis NBL-D103 ; le tirage est gardé pour les mesures de M4 : ni départ ni
    # arrivée sur un monde où un autre joueur a des VC en guerre.
    # Une flotte en paix peut passer en guerre au poids 1 : toute flotte étrangère armée compte.
    sieged = {f.world for f in state.fleets if f.owner not in (None, ident) and f.vc}
    for w in state.worlds:
        if w.owner != ident or w.id in sieged:
            continue
        links = [n for n in w.links if n not in sieged]
        if not links:
            continue
        chances = {EC: 0.8 if w.id in counts else 0.1, EP: 0.5, EN: 0.3}
        for action in (EC, EP, EN):
            if rng.random() < chances[action]:
                # Parfois une unité de trop : le dépôt doit la refuser (parité).
                amount = {EC: rng.randint(1, max(1, counts.get(w.id, 0) // 2) + (rng.random() < 0.2)),
                          EP: rng.randint(1, max(1, w.population // 2)), EN: rng.randint(1, 3)}[action]
                orders.append(Order(f"{ident.lower()}-m{len(orders)}", ident, action, w.id, rng.choice(links), amount))
    return tuple(orders)


def submit_with_retry(app, ident, orders):
    """Dépôt ; s'il est refusé, un second essai sans les ordres en erreur. Rend aussi les refus M4."""
    account = "compte-" + ident.lower()
    first = app.submit(account, 4, orders)
    if first.receipt is not None:
        return orders, 0, 0
    errors = [d for d in first.review.diagnostics if d.severity == "erreur"]
    m4_refusals = sum(d.code in M4_CODES for d in errors)
    flagged = {i for d in errors for i in d.orders}
    kept = tuple(o for o in orders if o.id not in flagged)
    if kept and app.submit(account, 4, kept).receipt is not None:
        return kept, 1, m4_refusals
    return (), 1, m4_refusals


def outcome(state, orders, seed):
    try:
        return finish(*orders, state=state, draws=seeded_draws(seed)), None
    except (UnsupportedScenario, InvalidTurn) as error:
        return None, f"{type(error).__name__}:{error}"


class ThreeTurnFuzzTests(unittest.TestCase):
    """Critère du lot : aucun refus à la résolution imputable à M4, et aucun refus aux tours sans ordre."""

    def test_three_turns_the_last_two_without_orders(self):
        rng = random.Random(20261215)
        stats = Counter()
        for seed in range(1200):
            state = emigration_state(rng, seed)
            app = open_game(state)
            batch = []
            for p in state.players:
                orders, retried, m4_refusals = submit_with_retry(app, p.id, emigration_orders(rng, state, p.id))
                stats["depots_repris"] += retried
                stats["refus_m4_au_depot"] += m4_refusals
                batch.extend(orders)
            stats["ordres_e_x_c"] += sum(o.action is EC for o in batch)
            stats["ordres_e_x_p"] += sum(o.action is EP for o in batch)
            result, refusal = outcome(state, tuple(batch), seed)
            # Base `mines-conventions/1` : mêmes quantités, toutes en « E x N », sans convertis.
            base_batch = tuple(replace(o, action=EN) if o.action in (EC, EP) else o for o in batch)
            _, base_refusal = outcome(base_of(state), base_batch, seed)
            with self.subTest(seed=seed, turn=4, refusal=refusal, base=base_refusal):
                if refusal is not None:
                    code, base_code = refusal_code(refusal), refusal_code(base_refusal)
                    self.assertNotIn(code, M4_CODES | MISSIONARY_CODES)
                    self.assertIsNotNone(base_refusal)
                    # La base s'arrête plus tôt à l'étape de capture (enveloppes), là où
                    # D48/D52 laissent M4 aller jusqu'à la reprise du relevé (NBL-D55).
                    self.assertTrue(code == base_code
                                    or {code, base_code} <= BASE_CAPTURE_STEP | CAPTURE_STEP_SURVEY)
                    stats["tour_4_refus_de_la_base"] += 1
            if refusal is not None:
                continue
            stats["tour_4_resolus"] += 1
            arrivals = {(e.target, e.player) for e in result.events if e.kind == "emigration_convertis"}
            stats["emigrations_de_convertis"] += len(arrivals)
            stats["captures_par_la_foi"] += sum(e.kind == "capture_emigration" and (e.subject, e.player) in arrivals
                                                for e in result.events)
            stats["conflits_a_l_arrivee"] += sum(e.kind == "conflit_de_foi" and e.subject in {t for t, _ in arrivals}
                                                 for e in result.events)
            current = state
            for turn, revision in ((5, "v5"), (6, "v6")):
                current = following(current, result, revision)
                result, refusal = outcome(current, (), seed)
                with self.subTest(seed=seed, turn=turn, refusal=refusal):
                    self.assertIsNone(refusal)
                if refusal is not None:
                    break
                stats[f"tour_{turn}_resolus"] += 1
                stats["conflits_de_foi"] += sum(e.kind == "conflit_de_foi" for e in result.events)
                stats["prises_par_conversion"] += sum(e.kind == "capture_conversion" for e in result.events)
        self.assertGreater(stats["tour_4_resolus"], 400, stats)
        self.assertEqual(stats["tour_6_resolus"], stats["tour_4_resolus"], stats)
        for key in ("ordres_e_x_c", "ordres_e_x_p", "emigrations_de_convertis", "captures_par_la_foi",
                    "conflits_a_l_arrivee", "conflits_de_foi", "prises_par_conversion", "depots_repris",
                    "refus_m4_au_depot"):
            self.assertGreater(stats[key], 0, (key, stats))



def transfer_state(rng, seed):
    """`emigration_state` plus, pour certains joueurs, une flotte en orbite d'un voisin de leurs mondes."""
    state = emigration_state(rng, seed)
    fleets = list(state.fleets)
    for p in state.players:
        own = [w for w in state.worlds if w.owner == p.id]
        if own and rng.random() < 0.6:
            site = rng.choice(rng.choice(own).links)
            fleets.append(Fleet(f"T{p.id}", p.id, site, rng.randint(1, 4), rng.randint(0, 1), 0, rng.random() < 0.3))
    return replace(state, fleets=tuple(sorted(fleets, key=lambda f: f.id)))


def fleet_orders(rng, state, ident):
    """Émigrations M4 (`emigration_orders`) plus déplacements, postures et transferts du poids 11.

    Les transferts visent le monde d'orbite (VC vers VI ou VP), quel qu'il soit, ou une
    autre flotte non neutre en orbite ; le dépôt trie ce qui est recevable.
    """
    orders = list(emigration_orders(rng, state, ident))
    worlds = {w.id: w for w in state.worlds}
    # Limite de la base `blocage_industriel_variable_hors_tranche` (relevé du poids 1 figé
    # pour le tour, levée depuis NBL-D103 ; tirage gardé pour les mesures de M4) : ni déplacement
    # ni transfert sur un monde industriel où un autre joueur a des VC, ni arrivée sur un monde
    # industriel d'un autre joueur.
    sieged = {w.id for w in state.worlds if w.owner and w.industries
              and any(g.world == w.id and g.owner != w.owner and g.vc for g in state.fleets)}
    counts = {c.world: c.count for c in state.converts}
    for f in state.fleets:
        if f.owner != ident or f.world in sieged:
            continue
        sources = [w for w in state.worlds if w.owner == ident and f.world in w.links and w.id not in sieged
                   and not any(g.world == w.id and g.owner != ident and g.vc for g in state.fleets)]
        if worlds[f.world].owner is None and sources and rng.random() < 0.7:
            # Le cas de la revue : émigrer vers le monde neutre où la flotte renforcera les protections.
            source = rng.choice(sources)
            action = rng.choice((EN, EC, EP) if counts.get(source.id) else (EN, EP))
            orders.append(Order(f"{ident.lower()}-e{len(orders)}", ident, action, source.id, f.world,
                                rng.randint(1, max(1, min(3, counts.get(source.id, 3) if action is EC else 3)))))
        roll = rng.random()
        mates = [g.id for g in state.fleets if g.world == f.world and g.owner is not None and g.id != f.id]
        exits = [n for n in worlds[f.world].links if n not in sieged
                 and not (worlds[n].owner not in (None, ident) and worlds[n].industries)]
        if roll < 0.2 and exits:
            orders.append(Order(f"{ident.lower()}-d{len(orders)}", ident, Action.MOVE, f.id, rng.choice(exits)))
        elif roll < 0.65 and f.vc:
            action = rng.choice((Action.TRANSFER_VC_TO_VI, Action.TRANSFER_VC_TO_VP))
            orders.append(Order(f"{ident.lower()}-t{len(orders)}", ident, action, f.id, amount=rng.randint(1, f.vc)))
        elif roll < 0.85 and f.vc and mates:
            orders.append(Order(f"{ident.lower()}-t{len(orders)}", ident, Action.TRANSFER_VC, f.id,
                                rng.choice(mates), rng.randint(1, f.vc)))
        if rng.random() < 0.3 and not any(o.subject == f.id and o.action in (Action.SET_PEACE, Action.SET_WAR)
                                          for o in orders):
            orders.append(Order(f"{ident.lower()}-g{len(orders)}", ident,
                                Action.SET_WAR if f.peaceful else Action.SET_PEACE, f.id))
    return tuple(orders)


PROTECTIONS = (Action.TRANSFER_VC_TO_VI, Action.TRANSFER_VC_TO_VP)


def neutral_protection_explained(state, batch):
    """La base lève `protection_de_monde_neutre_hors_tranche` sans M4 : un autre joueur émigre aussi
    vers le monde d'orbite d'un transfert (égalité possible au poids 5), ou ce monde est déjà possédé
    au dépôt mais peut se vider à l'ouverture."""
    fleets = {f.id: f for f in state.fleets}
    for o in batch:
        if o.action in PROTECTIONS:
            site = fleets[o.subject].world
            if {e.player for e in batch if e.action in EMIGRATIONS and e.target == site} - {o.player}:
                return True
    return False


class FleetFuzzTests(unittest.TestCase):
    """M4 avec déplacements, transferts (VC vers VI ou VP, entre flottes) et flottes en guerre."""

    def test_two_turns_the_second_without_orders(self):
        rng = random.Random(20261216)
        stats = Counter()
        for seed in range(1200):
            state = transfer_state(rng, seed)
            app = open_game(state)
            batch = []
            for p in state.players:
                proposed = fleet_orders(rng, state, p.id)
                review = app.submit("compte-" + p.id.lower(), 4, proposed).review
                stats["refus_protection_neutre_au_depot"] += sum(
                    d.code == "protection_de_monde_neutre_hors_tranche" for d in review.diagnostics)
                orders, retried, m4_refusals = submit_with_retry(app, p.id, proposed)
                stats["refus_m4_au_depot"] += m4_refusals
                batch.extend(orders)
            batch = tuple(batch)
            for key, actions in (("deplacements", (Action.MOVE,)), ("transferts_protections", PROTECTIONS),
                                 ("transferts_entre_flottes", (Action.TRANSFER_VC,)), ("ordres_m4", (EC, EP))):
                stats[key] += sum(o.action in actions for o in batch)
            result, refusal = outcome(state, batch, seed)
            with self.subTest(seed=seed, turn=4, refusal=refusal):
                if refusal is not None:
                    code = refusal_code(refusal)
                    self.assertNotIn(code, M4_CODES | MISSIONARY_CODES | {"conflit_de_foi_sans_population_hors_tranche"})
                    if code == "protection_de_monde_neutre_hors_tranche":
                        self.assertTrue(neutral_protection_explained(state, batch))
                        stats["tour_4_egalite_avec_un_autre_emigrant"] += 1
                    else:
                        base_batch = tuple(replace(o, action=EN) if o.action in (EC, EP) else o for o in batch)
                        self.assertIsNotNone(outcome(base_of(state), base_batch, seed)[1])
                    stats["tour_4_refus_de_la_base"] += 1
            if refusal is not None:
                continue
            stats["tour_4_resolus"] += 1
            fleets = {f.id: f for f in state.fleets}
            sites = {fleets[o.subject].world for o in batch if o.action in PROTECTIONS}
            stats["protections_sur_monde_pris_au_poids_5"] += sum(
                e.kind == "capture_emigration" and e.subject in sites for e in result.events)
            stats["captures_par_la_foi"] += sum(
                e.kind == "capture_emigration" and (e.subject, e.player) in
                {(x.target, x.player) for x in result.events if x.kind == "emigration_convertis"}
                for e in result.events)
            following_result, refusal = outcome(following(state, result, "v5"), (), seed)
            with self.subTest(seed=seed, turn=5, refusal=refusal):
                self.assertIsNone(refusal)
            stats["tour_5_resolus"] += refusal is None
        self.assertGreater(stats["tour_4_resolus"], 200, stats)
        self.assertEqual(stats["tour_5_resolus"], stats["tour_4_resolus"], stats)
        for key in ("deplacements", "transferts_protections", "transferts_entre_flottes", "ordres_m4",
                    "refus_protection_neutre_au_depot", "protections_sur_monde_pris_au_poids_5",
                    "captures_par_la_foi", "refus_m4_au_depot"):
            self.assertGreater(stats[key], 0, (key, stats))

if __name__ == "__main__":
    unittest.main()
