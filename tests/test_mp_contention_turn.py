"""D29 au poids 13, avec les plus forts restes D05 et le score net D28."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, Draw, Event, Fleet, MERCHANT_RELOAD_PROFILE, MP_CONTENTION_PROFILE, Order, UnsupportedScenario
from nebula.durable import DurableGame
from nebula.knowledge import WorldDetails
from nebula.publication import PlayerAccessDenied
from nebula.turns import Mode
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS
from test_merchant_reload_turn import market, published, run
from test_merchant_trade_turn import RELOAD, TRADE_A, TRADE_C
from test_pilot_end_to_end import request
from test_radar_projection import change
from test_research_turn import record
from test_turns import H, TICK


OWNER = replace(RELOAD, id="demande-proprietaire", amount=6)
INVITED = Order("demande-invitee", "A", Action.LOAD_MP, "A-charge-1", amount=4)
INVITED_SECOND = Order("premier-id-seconde-flotte", "A", Action.LOAD_MP, "A-charge-2", amount=2)
FORBIDDEN = Order("demande-non-autorisee", "C", Action.LOAD_MP, "C-vente", amount=1)


def initial(stock, *, authorized=True):
    state = market(stock)
    return replace(state, profile=MP_CONTENTION_PROFILE, mp_loading_grants=(("B", "A"),) if authorized else (),
                   fleets=(*state.fleets, Fleet("A-charge-1", "A", "B0", 6, 0, 0),
                           Fleet("A-charge-2", "A", "B0", 2, 0, 0)))


def key(state, reason, *, phase="13", world="B0"):
    return state.game, state.turn, phase, f"prorata-plus-forts-restes/1/{reason}", world, 0


def cargo(result, fleet):
    return record(result.phase("13").fleets, fleet).cargo_mp


def stock_left(result, world="B0"):
    return record(result.phase("13").worlds, world).mp


def loads(result, world="B0"):
    return {e.subject: e.amount for e in result.events if e.kind == "chargement_mp" and e.target == world}


class MpContentionTurn(TestCase):
    def test_five_mp_are_shared_three_and_two_without_priority_for_owner(self):
        state = initial(5)
        result = run(state, OWNER, INVITED)
        self.assertEqual(result, run(state, INVITED, OWNER))
        self.assertEqual(record(result.phase("12").worlds, "B0").mp, 5)
        self.assertEqual((cargo(result, "B-orbite"), cargo(result, "A-charge-1"), stock_left(result)), (3, 2, 0))
        self.assertEqual(tuple(e for e in result.events if e.kind == "chargement_mp"), (
            Event("13", "chargement_mp", "A-charge-1", "A", "B0", 2),
            Event("13", "chargement_mp", "B-orbite", "B", "B0", 3),
        ))
        self.assertEqual({(o.id, o.phase, o.applied, o.reason) for o in result.outcomes}, {
            (INVITED.id, "13", True, None), (OWNER.id, "13", True, None),
        })
        self.assertEqual(result.draws, ())

    def test_single_demand_limited_by_stock_but_never_allowed_above_capacity(self):
        result = run(initial(5), OWNER)
        self.assertEqual(loads(result), {"B-orbite": 5})
        self.assertEqual(stock_left(result), 0)
        self.assertTrue(record(result.outcomes, OWNER.id).applied)
        for amount in (11, 20):
            with self.subTest(amount=amount), self.assertRaisesRegex(
                UnsupportedScenario, "^quantite_chargement_mp_hors_tranche$",
            ):
                run(initial(5), replace(OWNER, amount=amount))

    def test_full_free_capacity_forms_the_weight_of_an_implicit_order(self):
        state = initial(5)
        state = replace(state, fleets=tuple(replace(f, cargo_mp=2) if f.id == INVITED.subject else f
                                            for f in state.fleets))
        result = run(state, OWNER, replace(INVITED, amount=None))
        # La capacité libre d'A est de 4 (6 - 2). Le quota de B est 3,
        # celui d'A est 2, en plus des 2 déjà en soute.
        self.assertEqual(loads(result), {"A-charge-1": 2, "B-orbite": 3})
        self.assertEqual((cargo(result, "A-charge-1"), cargo(result, "B-orbite")), (4, 3))
        self.assertEqual(stock_left(result), 0)
        # Une deuxième flotte de grande capacité ne borne pas sa demande
        # implicite au stock avant le partage. 10:4 sur 5 donne 4:1.
        result = run(state, replace(OWNER, amount=None), replace(INVITED, amount=None))
        self.assertEqual(loads(result), {"A-charge-1": 1, "B-orbite": 4})

    def test_stock_empty_or_right_denied_never_emits_any_load_for_excluded_fleet(self):
        empty = run(initial(0), OWNER, INVITED)
        self.assertEqual(loads(empty), {})
        self.assertEqual(empty.draws, ())
        self.assertTrue(all(not o.applied and o.reason == "aucune_mp_chargeable" for o in empty.outcomes))
        denied = run(initial(5, authorized=False), OWNER, INVITED)
        self.assertEqual(loads(denied), {"B-orbite": 5})
        self.assertEqual(record(denied.outcomes, INVITED.id).reason, "autorisation_chargement_mp_requise")
        control = run(initial(5), OWNER, INVITED, FORBIDDEN)
        self.assertEqual(loads(control), {"A-charge-1": 2, "B-orbite": 3})
        self.assertEqual(record(control.outcomes, FORBIDDEN.id).reason, "autorisation_chargement_mp_requise")
        self.assertEqual(control.draws, ())

    def test_split_is_first_among_players_then_within_each_player_at_each_world(self):
        state = initial(5)
        elsewhere = Fleet("A-autre-monde", "A", "A0", 3, 0, 0)
        state = change(replace(state, fleets=(*state.fleets, elsewhere)), "A0", mp=2)
        first = replace(INVITED, amount=2)
        extra = Order("charger-autre-monde", "A", Action.LOAD_MP, elsewhere.id, amount=3)
        result = run(state, OWNER, first, INVITED_SECOND, extra)
        self.assertEqual(loads(result), {"A-charge-1": 1, "A-charge-2": 1, "B-orbite": 3})
        self.assertEqual(loads(result, world="A0"), {elsewhere.id: 2})
        self.assertEqual((stock_left(result), stock_left(result, "A0")), (0, 0))
        self.assertEqual(result.draws, ())
        self.assertEqual(sum(amount for fleet, amount in loads(result).items() if fleet.startswith("A-")),
                         loads(run(state, OWNER, INVITED))["A-charge-1"])

    def test_equal_remainders_draw_once_at_each_needed_level_not_per_order_id(self):
        state = initial(1)
        orders = (replace(OWNER, amount=2), replace(INVITED, amount=1), replace(INVITED_SECOND, amount=1))
        players_key = key(state, "chargements_mp_joueurs")
        fleet_key = key(state, "chargements_mp_flottes/A")
        for player_pick, fleet_pick, expected_fleet in ((0, 0, "A-charge-1"), (0, 1, "A-charge-2"), (1, None, "B-orbite")):
            with self.subTest(player_pick=player_pick, fleet_pick=fleet_pick):
                plan = {players_key: player_pick}
                if fleet_pick is not None:
                    plan[fleet_key] = fleet_pick

                def draw(address, bound):
                    self.assertEqual(bound, 2)
                    return plan[address]

                result = run(state, *orders, source=draw)
                self.assertEqual(loads(result), {expected_fleet: 1})
                self.assertEqual(result.draws, tuple(Draw(address, 2, pick) for address, pick in plan.items()))
                self.assertEqual(tuple(o.reason for o in result.outcomes if not o.applied), ("aucune_mp_chargeable",) * 2)
                self.assertEqual(run(state, *reversed(orders), source=draw), result)
                renamed = (orders[0], replace(orders[1], id="z-dernier"), replace(orders[2], id="a-premier"))
                self.assertEqual(loads(run(state, *renamed, source=draw)), {expected_fleet: 1})

    def test_concurrence_uses_delivered_stock_and_d28_reads_only_the_actual_loads(self):
        state = initial(4)
        result = run(state, TRADE_A, TRADE_C, replace(OWNER, amount=10), replace(INVITED, amount=6))
        self.assertEqual(record(result.phase("7").worlds, "B0").mp, 4)
        self.assertEqual(record(result.phase("8").worlds, "B0").mp, 14)
        self.assertEqual(loads(result), {"A-charge-1": 5, "B-orbite": 9})
        self.assertEqual(stock_left(result), 0)
        self.assertEqual(tuple(result.score(p).motives for p in "AC"), ((), ()))
        self.assertEqual(result.draws, ())
        with self.assertRaisesRegex(UnsupportedScenario, "^quantite_dechargement_mp_hors_tranche$"):
            run(state, replace(TRADE_A, amount=7))

    def test_d29_and_d28_draws_keep_their_own_phase_and_world_keys(self):
        state = initial(1)
        fleets = tuple(replace(f, world="A0", cargo_mp=5) if f.id == "C-vente" else f for f in state.fleets)
        state = change(replace(state, fleets=(*fleets, Fleet("A-apport", "A", "A0", 5, 0, 5),
                                             Fleet("A-recharge", "A", "A0", 1, 0, 0))), "A0", mp=0)
        own_unload = Order("decharger-chez-soi", "A", Action.UNLOAD_MP, "A-apport")
        own_reload = Order("recharger-chez-soi", "A", Action.LOAD_MP, "A-recharge")
        players_key = key(state, "chargements_mp_joueurs")
        releases_key = key(state, "reprises_livraisons_mp", phase="score", world="A0")
        values = {players_key: 0, releases_key: 1}
        result = run(state, replace(OWNER, amount=2), replace(INVITED, amount=2), TRADE_C, own_unload,
                     own_reload, source=lambda address, bound: values[address])
        self.assertEqual(loads(result), {"A-charge-1": 1})
        self.assertEqual(loads(result, world="A0"), {"A-recharge": 1})
        self.assertEqual(result.draws, (Draw(players_key, 2, 0), Draw(releases_key, 2, 1)))
        self.assertEqual(result.score("C").motives, (("livraisons_mp", 28),))
        self.assertEqual(result.score("A").motives, ())

    def test_old_profile_still_rejects_single_overstock_and_competing_loads(self):
        state = replace(initial(5), profile=MERCHANT_RELOAD_PROFILE)
        with self.assertRaisesRegex(UnsupportedScenario, "^quantite_chargement_mp_hors_tranche$"):
            run(state, OWNER)
        with self.assertRaisesRegex(UnsupportedScenario, "^conflit_chargement_mp_hors_tranche$"):
            run(state, replace(OWNER, amount=4), INVITED)

    def test_locked_draws_survive_sqlite_and_are_not_in_published_reports(self):
        state = initial(1)
        turn = state.turn
        player_key, fleet_key = key(state, "chargements_mp_joueurs"), key(state, "chargements_mp_flottes/A")
        a1, a2, owner = replace(INVITED, amount=1), replace(INVITED_SECOND, amount=1), replace(OWNER, amount=2)
        a_prior, b_prior, c_prior = published(state)
        market_intel = record(b_prior.knowledge.worlds, "B0")
        # A a observé l'orbite mais ne voit ni les permissions privées
        # réelles ni la demande du propriétaire.
        observed = replace(market_intel, details=WorldDetails(
            "B", 30, 30, 30, 1, 0, 0, 0,
        ))
        a_prior = replace(a_prior, knowledge=replace(a_prior.knowledge, worlds=tuple(
            observed if w.id == observed.id else w for w in a_prior.knowledge.worlds
        )))
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "partage-mp.sqlite"
            with DurableGame.create(path, MEMBERS, (a_prior, b_prior, c_prior), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(state, H)) as game:
                self.assertEqual(game.submit("compte-A", turn, (a2, a1)).receipt.order_count, 2)
                self.assertEqual(game.submit("compte-B", turn, (owner,)).receipt.order_count, 1)
                now = H
                batch = game.close(turn)
                game.prepare_draws(turn, {player_key: (2, 0), fleet_key: (2, 1)})
                game.resolve(turn)
                expected = game._read()[0]._publication._resolved[turn].result
                self.assertEqual(loads(expected), {"A-charge-2": 1})
                self.assertEqual(expected.draws, (Draw(player_key, 2, 0), Draw(fleet_key, 2, 1)))
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-A", turn)

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(turn), batch)
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(turn)
                    game.publish(turn)
                    game.publish(turn)
                a, b, c = (game.report(f"compte-{player}", turn) for player in "ABC")
                self.assertEqual(tuple((o.id, o.applied) for o in a.orders), ((a1.id, False), (a2.id, True)))
                self.assertEqual(tuple((o.id, o.applied) for o in b.orders), ((owner.id, False),))
                self.assertEqual(c.orders, ())
                self.assertEqual(record(a.knowledge.own_fleets, a2.subject).cargo_mp, 1)
                self.assertEqual(record(b.knowledge.own_fleets, owner.subject).cargo_mp, 0)
                web = create_app(game, clock=clock)
                for account, hidden in (("compte-A", (owner.id,)), ("compte-B", (a1.id, a2.id)),
                                        ("compte-C", (owner.id, a1.id, a2.id))):
                    status, _, html = request(web, f"/rapport?tour={turn}", account)
                    self.assertEqual(status, "200 OK")
                    self.assertTrue(all(token not in html for token in (*hidden, player_key[3], fleet_key[3], *MEMBERS)))
                dossier = capture_replay(game, turn)
            path.unlink()
            self.assertEqual(replay(dossier), expected)
