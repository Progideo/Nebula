import unittest
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from nebula import _checkpoint
from nebula.coloniser import (
    LOGISTICS_PROFILE, SHIPYARD_PROFILE, Action, CombatPlayer, Event, Fleet, FrozenOrders,
    InvalidTurn, MiningWorld, Order, Outcome, Snapshot, UnsupportedScenario, World, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet, Knowledge, OwnFleet, WorldDetails, WorldIntel, preview, project_report, validate
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from test_turns import H, TICK


def colony(ident, links, owner, mp, *, population=10, cap=10, industries=5):
    return World(ident, links, (0, 0), owner, population, cap, industries, mp, 0, 0)


A0 = colony("A0", ("B0", "N"), "A", 2)
B0 = colony("B0", ("A0", "N"), "B", 3)
N = colony("N", ("A0", "B0"), None, 5, population=0, cap=3, industries=0)
FA, FB, FC = Fleet("FA", "A", "B0", 2, 1, 4), Fleet("FB", "B", "B0", 1, 2, 1), Fleet("FC", "A", "A0", 1, 2, 2)
STATE = Snapshot("logistique", 4, "r02", LOGISTICS_PROFILE, 12,
                 (CombatPlayer("A", "empereur", 1, 1, 3, 3), CombatPlayer("B", "antiquaire", 0, 1, 3, 2)),
                 (A0, B0, N), (FA, FB, FC))
UNLOAD = Order("a-prive-decharge", "A", Action.UNLOAD_MP, "FA", amount=3)
LOAD = Order("b-prive-charge", "B", Action.LOAD_MP, "FB")
MOVE = Order("b-prive-mouvement", "B", Action.MOVE, "FB", "N")


def intel(world):
    detail = WorldDetails(world.owner, world.population, world.cap, world.industries, world.mp,
                          world.mining_capacity, world.vp, world.vi)
    return WorldIntel(world.id, 3, world.links, None, detail)


def own(fleet):
    return OwnFleet(fleet.id, fleet.world, fleet.vc, fleet.vt, fleet.cargo_mp)


VIEW_A = Knowledge(STATE.game, "A", 3, 3, (intel(A0), intel(B0), WorldIntel("N")), (own(FA), own(FC)))
VIEW_B = Knowledge(STATE.game, "B", 3, 3, (intel(B0), WorldIntel("A0"), WorldIntel("N")), (own(FB),))


def no_draw(*_):
    raise AssertionError("pas de tirage attendu")


def finish(*orders, state=STATE, draw=no_draw):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)


def from_phase(result, phase, ident, attr):
    return next(item for item in getattr(result.phase(phase), attr) if item.id == ident)


def change_world(state, world):
    return replace(state, worlds=tuple(world if w.id == world.id else w for w in state.worlds))


class LogisticsTests(unittest.TestCase):
    def test_unload_on_foreign_world_load_car_and_move_follow_phase_order(self):
        result = finish(UNLOAD, LOAD, MOVE)
        self.assertEqual(from_phase(result, "8", "B0", "worlds").mp, 6)
        self.assertEqual(from_phase(result, "8", "FA", "fleets").cargo_mp, 1)
        self.assertEqual(from_phase(result, "13", "B0", "worlds").mp, 2)
        self.assertEqual(from_phase(result, "13", "FB", "fleets"), replace(FB, cargo_mp=5))
        self.assertEqual(from_phase(result, "14", "FB", "fleets"), replace(FB, world="N", cargo_mp=5))
        self.assertEqual(from_phase(result, "14", "N", "worlds").mp, N.mp)
        self.assertEqual(result.outcomes, (Outcome(UNLOAD.id, "A", "8", True),
                                           Outcome(LOAD.id, "B", "13", True), Outcome(MOVE.id, "B", "14", True)))
        self.assertEqual(result.events, (Event("8", "dechargement_mp", "FA", "A", "B0", 3),
                                         Event("13", "chargement_mp", "FB", "B", "B0", 4),
                                         Event("14", "deplacement", "FB", "B", "N")))
        for frame in result.phases:
            self.assertEqual(sum(w.mp for w in frame.worlds) + sum(f.cargo_mp for f in frame.fleets), 17)
        self.assertEqual(result, finish(MOVE, LOAD, UNLOAD))

    def test_unload_all_on_neutral_world_and_repeated_actions_remain_distinct(self):
        state = replace(STATE, fleets=(replace(FA, world="N"), FB, FC))
        result = finish(replace(UNLOAD, amount=None), state=state)
        world = from_phase(result, "8", "N", "worlds")
        self.assertEqual((world.mp, world.owner), (9, None))
        self.assertEqual(from_phase(result, "8", "FA", "fleets").cargo_mp, 0)
        with self.assertRaisesRegex(UnsupportedScenario, "ordres_mp_multiples_hors_tranche"):
            finish(UNLOAD, replace(UNLOAD, id="deuxieme"))

    def test_regular_load_uses_capacity_after_transfer_and_stock_after_construction(self):
        escort = Fleet("FD", "A", "A0", 1, 1, 0)
        state = change_world(replace(STATE, fleets=(*STATE.fleets, escort)), replace(A0, mp=10))
        build = Order("construction", "A", Action.BUILD_VC, "A0", "FC", 1)
        transfers = Order("transfert", "A", Action.TRANSFER_VT, "FD", "FC", 1)
        load = Order("charger", "A", Action.LOAD_MP, "FC")
        result = finish(load, build, transfers, state=state)
        self.assertEqual(from_phase(result, "3", "A0", "worlds").mp, 9)
        self.assertEqual(from_phase(result, "13", "FC", "fleets"), replace(FC, vc=2, vt=3, cargo_mp=11))
        self.assertEqual(from_phase(result, "13", "A0", "worlds").mp, 0)

    def test_parallel_unloads_add_and_weight_eight_can_unblock_weight_eleven(self):
        deposit_a = replace(UNLOAD, amount=None)
        deposit_b = Order("decharger-aussi", "B", Action.UNLOAD_MP, "FB")
        transfers = Order("donner-vc", "A", Action.TRANSFER_VC, "FA", "FB", 1)
        result = finish(transfers, deposit_b, deposit_a)
        self.assertEqual(from_phase(result, "8", "B0", "worlds").mp, 8)
        self.assertEqual(from_phase(result, "11", "FA", "fleets").vc, 1)
        self.assertEqual(from_phase(result, "11", "FB", "fleets").vc, 2)
        self.assertEqual(result, finish(deposit_a, transfers, deposit_b))
        visible = (DetailedFleet("FB", "B", "B0", 1, 2),)
        self.assertTrue(preview(VIEW_A, LOGISTICS_PROFILE, (transfers, deposit_a), foreign_fleets=visible).review.accepted)

    def test_same_fleet_can_unload_then_load_then_leave_on_its_own_world(self):
        unload = Order("decharger", "A", Action.UNLOAD_MP, "FC", amount=1)
        load = Order("charger", "A", Action.LOAD_MP, "FC", amount=2)
        move = Order("partir", "A", Action.MOVE, "FC", "N")
        result = finish(load, move, unload)
        self.assertEqual(from_phase(result, "8", "FC", "fleets").cargo_mp, 1)
        self.assertEqual(from_phase(result, "13", "FC", "fleets").cargo_mp, 3)
        self.assertEqual(from_phase(result, "14", "FC", "fleets").world, "N")
        self.assertEqual(from_phase(result, "14", "A0", "worlds").mp, 1)
        self.assertEqual(from_phase(result, "14", "N", "worlds").mp, N.mp)

    def test_mine_cannot_supply_weight_thirteen_in_the_same_turn(self):
        mine = MiningWorld("A0", A0.links, A0.coordinates, "A", 10, 10, 5, 0, 2, 0, possession_turns=4)
        load = Order("charger", "A", Action.LOAD_MP, "FC")
        result = finish(load, state=change_world(STATE, mine))
        self.assertEqual(result.outcomes[0].reason, "aucune_mp_chargeable")
        self.assertEqual(from_phase(result, "13", "A0", "worlds").mp, 0)
        self.assertEqual(from_phase(result, "mise_au_point", "A0", "worlds").mp, 2)
        self.assertEqual(from_phase(result, "mise_au_point", "FC", "fleets").cargo_mp, FC.cargo_mp)

    def test_unloading_does_not_retroactively_fund_weight_three(self):
        own_unload = replace(UNLOAD, subject="FC", amount=None)
        build = Order("construction", "A", Action.BUILD_VC, "A0", "FC", 3)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            finish(own_unload, build)
        self.assertFalse(validate(VIEW_A, LOGISTICS_PROFILE, (own_unload, build)).accepted)

    def test_unavailable_explicit_amount_and_contention_no_truncation_or_priority(self):
        with self.assertRaisesRegex(UnsupportedScenario, "quantite_dechargement_mp_hors_tranche"):
            finish(replace(UNLOAD, amount=5))
        for stock, capacity in ((3, 5), (9, 5)):
            state = change_world(STATE, replace(B0, mp=stock))
            with self.subTest(stock=stock, capacity=capacity):
                with self.assertRaisesRegex(UnsupportedScenario, "quantite_chargement_mp_hors_tranche"):
                    finish(replace(LOAD, amount=5), state=state)
        receiving = Fleet("FB2", "B", "B0", 3, 0, 0)
        state = replace(STATE, fleets=(*STATE.fleets, receiving))
        second_load = Order("charger-aussi", "B", Action.LOAD_MP, "FB2", amount=2)
        for contested in ((replace(LOAD, amount=2), second_load), (second_load, replace(LOAD, amount=2))):
            with self.assertRaisesRegex(UnsupportedScenario, "conflit_chargement_mp_hors_tranche"):
                finish(*contested, state=state)
        valid = (replace(LOAD, amount=1), second_load)
        result = finish(*valid, state=state)
        self.assertEqual(result, finish(*reversed(valid), state=state))
        self.assertEqual(from_phase(result, "13", "B0", "worlds").mp, 0)

    def test_ownership_is_needed_at_weight_thirteen_not_implied_by_encounter(self):
        unauthorized = Order("inconnu", "A", Action.LOAD_MP, "FA")
        output = finish(unauthorized)
        self.assertEqual(output.outcomes[0].reason, "possession_requise")
        self.assertEqual(output.events, ())
        self.assertFalse(validate(replace(VIEW_A, encounters=("B",)), LOGISTICS_PROFILE, (unauthorized,)).accepted)
        at_neutral = replace(FA, world="N")
        state = replace(STATE, fleets=(at_neutral, FB, FC))
        emigrate = Order("z-emigrer", "A", Action.EMIGRATE, "A0", "N", 1)
        first = finish(unauthorized, emigrate, state=state, draw=lambda key, bound: 9)
        self.assertTrue(any(row.id == unauthorized.id and row.applied for row in first.outcomes))
        self.assertEqual(from_phase(first, "13", "FA", "fleets").cargo_mp, 5)
        knowledge = replace(VIEW_A, own_fleets=(own(at_neutral), own(FC)))
        self.assertTrue(preview(knowledge, LOGISTICS_PROFILE, (unauthorized, emigrate)).review.accepted)

    def test_empty_cargo_or_full_capacity_automatic_order_does_not_create_mp(self):
        state = replace(STATE, fleets=(replace(FA, cargo_mp=0), replace(FB, cargo_mp=5), FC))
        result = finish(replace(UNLOAD, amount=None), LOAD, state=state)
        self.assertEqual(result.events, ())
        self.assertEqual(tuple(o.applied for o in result.outcomes), (False, False))
        self.assertEqual(from_phase(result, "13", "B0", "worlds").mp, B0.mp)

    def test_orders_are_fleet_only_and_other_profiles_do_not_activate_them(self):
        for invalid in (replace(LOAD, target="N"), replace(LOAD, amount=0), replace(LOAD, amount=False)):
            with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                finish(invalid)
        with self.assertRaisesRegex(InvalidTurn, "logistique_flotte_non_possedee"):
            finish(replace(LOAD, subject="FA"))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            finish(LOAD, state=replace(STATE, profile=SHIPYARD_PROFILE))

    def test_a_and_b_see_world_stock_and_only_own_cargo_and_outcomes(self):
        result = finish(UNLOAD, LOAD)
        a, b = (project_report(result, prior) for prior in (VIEW_A, VIEW_B))
        self.assertEqual(a.knowledge.own_fleets[0].cargo_mp, 1)
        self.assertEqual(b.knowledge.own_fleets[0].cargo_mp, 5)
        for report, order, secret in ((a, UNLOAD, LOAD), (b, LOAD, UNLOAD)):
            self.assertEqual(tuple(o.id for o in report.orders), (order.id,))
            self.assertNotIn(secret.id, repr(asdict(report)))
            self.assertTrue(report.foreign_fleets)
            self.assertTrue(all("cargo_mp" not in asdict(f) for f in report.foreign_fleets))
            self.assertEqual(next(w.details.mp for w in report.knowledge.worlds if w.id == "B0"), 2)

    def test_preview_only_uses_own_knowledge_no_enemy_cargo_or_guaranteed_quantity(self):
        other = replace(STATE, fleets=(FA, replace(FB, cargo_mp=3), FC))
        prior = tuple(PublishedReport._from_candidate(project_report(finish(state=s), VIEW_A))
                      for s in (STATE, other))
        opt = Order("ouvrir-cargo", "A", Action.LOAD_MP, "FC")
        first, second = (preview(r.knowledge, LOGISTICS_PROFILE, (UNLOAD, opt), foreign_fleets=r.foreign_fleets)
                         for r in prior)
        self.assertEqual(first, second)
        self.assertTrue(first.review.accepted)
        self.assertEqual(first.certain, ())
        self.assertEqual(tuple(effect.amount for effect in first.conditional), (3, None))
        self.assertIn("stock_et_place_au_poids_13", first.conditional[-1].conditions)

    def test_sqlite_roundtrip_and_unchanged_legacy_checkpoint(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "logistique.sqlite"
            views = tuple(PublishedReport(view) for view in (VIEW_A, VIEW_B))
            with DurableGame.create(path, {"privA": "A", "privB": "B"}, views, clock=clock, mode=Mode.AUTOMATED) as game:
                game.open(STATE, H)
                self.assertIsNotNone(game.submit("privA", 4, (UNLOAD,)).receipt)
                self.assertIsNotNone(game.submit("privB", 4, (LOAD, MOVE)).receipt)
                now = H
                sealed = game.close(4)
                game.prepare_seed(4, "42" * 32)
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), sealed)
                game.resolve(4)
                game.publish(4)
                self.assertEqual(game.report("privB").knowledge.own_fleets[0].cargo_mp, 5)

        from test_coloniser_n import VIEW_A as OLD_A, VIEW_B as OLD_B
        from test_publication import ACCOUNT_A, MEMBERS, STATE as OLD, VIEW_C
        from test_turns import A_MOVE

        now = H - TICK
        previous = tuple(PublishedReport(v) for v in (OLD_A, OLD_B, VIEW_C))
        old = GameTurns(MEMBERS, previous, clock=clock, mode=Mode.AUTOMATED)
        old.open(OLD, H)
        self.assertIsNotNone(old.submit(ACCOUNT_A, 4, (A_MOVE,)).receipt)
        now = H
        legacy_digest = "fcde310d1a8df771cbaf60a1f44850da15499bfc17223ba2439adaf7b161cb5a"
        legacy_checkpoint = "f95451666960794fcfca86ade1bb65265e41233aa1568dfc5cd0a71213467810"
        self.assertEqual(old.close(4).reference.digest, legacy_digest)
        payload = _checkpoint.capture(old, {})
        self.assertEqual(sha256(payload.encode()).hexdigest(), legacy_checkpoint)
        reopened, plans = _checkpoint.restore(payload, clock)
        self.assertEqual(reopened.close(4).reference.digest, legacy_digest)
        self.assertEqual(_checkpoint.capture(reopened, plans), payload)


if __name__ == "__main__":
    unittest.main()
