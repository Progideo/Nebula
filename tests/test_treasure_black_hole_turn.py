"""R02 III.3–4 p. 9 et V.3 p. 24 : un trésor reste dans l'enveloppe (D14, D15)."""

from dataclasses import replace
from unittest import TestCase

from nebula.coloniser import (
    Action, BlackHoleOutcome, Draw, Event, FrozenOrdersWithNames, MERCHANT_RELOAD_PROFILE, Order, RouteOrder,
    TREASURE_BLACK_HOLE_PROFILE, UnsupportedScenario, resolve_turn,
)
from nebula.knowledge import BlackHoleIntel, WorldIntel, project_report
from nebula.published_names import NamesFreeze, PublishedNames
from nebula.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation, same_treasure_catalogue
from nebula.treasure_scores import SpecialTreasure
from test_black_hole_traversal import JUMP, STATE as D14_STATE, draws
from test_piracy_turn import report_seed
from test_research_turn import MEMBERS, record


A, B = "compte-A", "compte-B"
FLEET, WORLD = TreasureLocation.FLEET, TreasureLocation.WORLD
DIAMOND = SpecialTreasurePiece("diamant-trou-noir-prive", FLEET, "SONDE", SpecialTreasure.SMALL_DIAMOND)
CROWN = OrdinaryTreasure("couronne-trou-noir-privee", FLEET, "SONDE", "couronne", "royal")
STOCK = (CROWN, DIAMOND)
STATE = replace(D14_STATE, profile=TREASURE_BLACK_HOLE_PROFILE, treasures=STOCK,
                plunder_grants=(), mp_loading_grants=())
SONDE = record(STATE.fleets, "SONDE")
ESCORT = replace(record(STATE.fleets, "FB"), world="T", peaceful=False)
LANDING_EMPTY = replace(SONDE, world="T", vc=0, vt=0, cargo_mp=0)


def published(state, *, known_hole=False):
    result = []
    for player in state.players:
        report = report_seed(state, player.id)
        if player.id == "A" and known_hole:
            worlds = tuple(BlackHoleIntel("BH", state.turn - 1) if item.id == "BH" else item
                           for item in report.knowledge.worlds)
            report = replace(report, knowledge=replace(report.knowledge, worlds=worlds))
        result.append(replace(report, known_names=PublishedNames(state.game, state.turn - 1, player.id, ())))
    return tuple(result)


def run(state, *orders, plan, observed=None):
    names = NamesFreeze.bind("a" * 64, tuple(report.known_names for report in published(state)),
                             MEMBERS.values(), game=state.game, turn=state.turn)
    batch = FrozenOrdersWithNames(state.game, state.turn, state.revision, orders, names)

    def draw(key, bound):
        if observed is not None:
            observed.append((key, bound))
        limit, value = plan[key]
        if bound != limit:
            raise AssertionError((key, limit, bound))
        return value

    return resolve_turn(state, batch, draw)


class TreasureBlackHoleTurn(TestCase):
    def test_traversee_ne_perd_que_les_coques_d14_et_les_mp_excedentaires(self):
        # CAR 2 : six MP tiennent encore si seule une coque VC est perdue.
        for losses, indices, remaining, removed in (
            (0, (), (2, 3, 6), (0, 0, 0)),
            (1, (0,), (1, 3, 6), (1, 0, 0)),
            (2, (0, 1), (1, 2, 5), (1, 1, 1)),
        ):
            with self.subTest(losses=losses):
                plan = draws("T", losses, indices)
                result = run(STATE, JUMP, plan=plan)
                self.assertEqual(record(result.phase("13").fleets, SONDE.id), SONDE)
                vc, vt, mp = remaining
                arrived = replace(SONDE, world="T", vc=vc, vt=vt, cargo_mp=mp)
                self.assertEqual(record(result.phase("14").fleets, SONDE.id), arrived)
                self.assertEqual(record(result.final.fleets, SONDE.id), arrived)
                self.assertEqual(result.treasures, STOCK)
                self.assertTrue(same_treasure_catalogue(STATE.treasures, result.treasures))
                self.assertEqual(result.draws, tuple(Draw(key, *value) for key, value in plan.items()))
                self.assertEqual(record(result.phase("14").worlds, "T").mp, 0)
                self.assertEqual({w.id: w.links for w in result.final.worlds}, {w.id: w.links for w in STATE.worlds})
                self.assertIs(type(result.outcomes[0]), BlackHoleOutcome)
                passage = result.outcomes[0].passage
                self.assertEqual((passage.fleet, passage.entrance, passage.exit), (SONDE.id, "BH", "T"))
                self.assertEqual((passage.vc_lost, passage.vt_lost, passage.mp_lost), removed)
                self.assertEqual(dict(result.score("A").motives)["tresors_speciaux"], 10)
                self.assertEqual(dict(result.score("A").motives)["tresors_ordinaires"], 15)

                a_prior, b_prior = published(STATE)
                a = project_report(result, a_prior.knowledge, prior_names=a_prior.known_names)
                b = project_report(result, b_prior.knowledge, prior_names=b_prior.known_names)
                self.assertEqual(tuple((item.id, item.holder, item.world) for item in a.own_treasures),
                                 ((CROWN.id, "SONDE", "T"), (DIAMOND.id, "SONDE", "T")))
                self.assertEqual(record(a.knowledge.worlds, "BH"), BlackHoleIntel("BH", 4))
                self.assertEqual(record(a.knowledge.worlds, "T").links, ("B0",))
                self.assertFalse(b.own_treasures)
                self.assertFalse(b.orders)

    def test_perte_totale_garde_une_enveloppe_neutre_sans_points_ni_observation_en_plus(self):
        plan = draws("T", 5, ())
        result = run(STATE, JUMP, plan=plan)
        self.assertEqual(record(result.phase("14").fleets, SONDE.id), LANDING_EMPTY)
        neutral = replace(LANDING_EMPTY, owner=None, peaceful=False)
        self.assertEqual(record(result.phase("capture").fleets, SONDE.id), neutral)
        self.assertEqual(record(result.final.fleets, SONDE.id), neutral)
        self.assertEqual(result.treasures, STOCK)
        self.assertEqual(result.draws, tuple(Draw(key, *value) for key, value in plan.items()))
        self.assertIn(Event("capture", "neutralisation_flotte_vide", "SONDE", "A", "T"), result.events)
        self.assertTrue(all(not any(label.startswith("tresors_") for label, _ in score.motives)
                            for score in result.scores))

        a, b = (project_report(result, prior.knowledge, prior_names=prior.known_names) for prior in published(STATE))
        self.assertFalse(a.own_treasures)
        self.assertFalse(b.own_treasures)
        self.assertFalse(a.knowledge.own_fleets)
        self.assertEqual(record(a.knowledge.worlds, "T"), WorldIntel("T"))
        self.assertEqual(a.orders[0].passage.exit, "T")  # Sa sortie privée, pas une observation ni une liaison.
        self.assertFalse(b.orders)

    def test_chargement_au_poids_12_avant_le_saut_et_gardes_historiques(self):
        grounded = replace(DIAMOND, location=WORLD, holder="A0")
        state = replace(STATE, treasures=(grounded,))
        load = Order("embarquer-avant-le-saut", "A", Action.LOAD_TREASURE, DIAMOND.id, SONDE.id)
        plan = draws("A0", 0, ())
        result = run(state, JUMP, load, plan=plan)
        self.assertEqual(run(state, load, JUMP, plan=plan), result)
        self.assertEqual(result.treasures, (DIAMOND,))
        self.assertEqual(result.outcomes[0].id, load.id)
        self.assertEqual(record(result.final.fleets, SONDE.id), SONDE)
        self.assertIn(Event("12", "chargement_tresor", DIAMOND.id, "A", SONDE.id), result.events)
        self.assertIn(Event("14", "sortie_trou_noir", SONDE.id, "A", "A0"), result.events)
        self.assertEqual(result.draws, tuple(Draw(key, *value) for key, value in plan.items()))

        for older, attempted in ((replace(STATE, profile=MERCHANT_RELOAD_PROFILE), (JUMP,)),
                                 (replace(state, profile=MERCHANT_RELOAD_PROFILE), (load, JUMP))):
            taken = []
            with self.subTest(attempted=attempted), self.assertRaisesRegex(
                    UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
                run(older, *attempted, plan=plan, observed=taken)
            self.assertFalse(taken)

        route = RouteOrder("itineraire-avec-trou-noir", "A", Action.ROUTE, SONDE.id, path=("BH", "RX"))
        taken = []
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(STATE, route, plan=plan, observed=taken)
        self.assertFalse(taken)

    def test_sortie_hors_tranche_ne_relance_pas_le_tirage(self):
        hostile = replace(STATE, fleets=(replace(SONDE, peaceful=False), record(STATE.fleets, "FB")))
        plan = draws("N", 0, ())
        taken = []
        # NBL-D55 relève la mine de sortie : l'arrivée en guerre change le relevé, que NBL-D103
        # reprend. Le tour se résout avec un seul tirage par clé.
        seized = run(hostile, JUMP, plan=plan, observed=taken)
        self.assertEqual(taken, [(key, limit) for key, (limit, _) in plan.items()])
        self.assertEqual(record(seized.final.worlds, "N").owner, "A")
