import unittest
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from nebula import _checkpoint
from nebula.coloniser import (
    CATALOGUE, LOGISTICS_PROFILE, WORLD_TRANSFERS_PROFILE, Action, CombatPlayer, Fleet, FrozenOrders,
    InvalidTurn, Order, Snapshot, UnsupportedScenario, World, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet, Knowledge, OwnFleet, WorldDetails, WorldIntel, preview, project_report
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from test_turns import H, TICK


WA = World("WA", ("WB", "N"), (0, 0), "A", 10, 10, 2, 7, 0, 2, 3)
WB = World("WB", ("WA", "N"), (1, 0), "B", 10, 10, 0, 0, 0, 1, 1)
N = World("N", ("WA", "WB"), (2, 0), None, 0, 3, 0, 0, 0, 0)
FA = Fleet("FA", "A", "WA", 2, 1, 1)
FB = Fleet("FB", "B", "WA", 1, 1, 1)
STATE = Snapshot("echanges", 4, "r02", WORLD_TRANSFERS_PROFILE, 12,
                 (CombatPlayer("A", "empereur", 1, 1, 3, 1), CombatPlayer("B", "antiquaire", 0, 1, 3, 1)),
                 (WA, WB, N), (FA, FB))


def known(world):
    return WorldIntel(world.id, 3, world.links, None, WorldDetails(
        world.owner, world.population, world.cap, world.industries, world.mp, world.mining_capacity, world.vp, world.vi,
    ))


A = Knowledge(STATE.game, "A", 3, 3, (known(WA), WorldIntel("WB"), WorldIntel("N")),
              (OwnFleet("FA", "WA", 2, 1, 1),))
B = Knowledge(STATE.game, "B", 3, 3, (known(WA), known(WB), WorldIntel("N")),
              (OwnFleet("FB", "WA", 1, 1, 1),))
SEEN_B = (DetailedFleet("FB", "B", "WA", 1, 1),)


def draw(key, bound):
    if key[2:4] != ("mise_au_point", "croissance") or bound != 10:
        raise AssertionError("tirage inattendu")
    return 9


def run(*orders, state=STATE):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)


def at(result, ident, *, phase="11", kind="worlds"):
    return next(item for item in getattr(result.phase(phase), kind) if item.id == ident)


class OrdinaryTransfersTests(unittest.TestCase):
    def test_five_exact_historical_forms_and_transfers_to_other_players(self):
        cases = ((Action.VI_TO_VP, "A", "WA", None, "M_m T x VI VP", (2, 3, 2, 1)),
                 (Action.TRANSFER_VI_TO_FLEET, "A", "WA", "FB", "M_m T x VI F_f", (2, 2, 2, 2)),
                 (Action.TRANSFER_VP_TO_FLEET, "A", "WA", "FB", "M_m T x VP F_f", (3, 1, 2, 2)),
                 (Action.TRANSFER_VC_TO_VI, "B", "FB", None, "F_f T x VC VI", (4, 2, 2, 0)),
                 (Action.TRANSFER_VC_TO_VP, "B", "FB", None, "F_f T x VC VP", (3, 3, 2, 0)))
        for action, player, source, target, historical, expected in cases:
            with self.subTest(action=action):
                order = Order("ordre", player, action, source, target, 1)
                self.assertEqual(CATALOGUE[action].historical, historical)
                result = run(order)
                world = at(result, "WA")
                a = at(result, "FA", kind="fleets")
                b = at(result, "FB", kind="fleets")
                self.assertEqual((world.vi, world.vp, a.vc, b.vc), expected)
                self.assertEqual((world.owner, a.owner, b.owner, b.cargo_mp), ("A", "A", "B", 1))
                self.assertEqual(result.outcomes[0].phase, "11")
                self.assertTrue(result.outcomes[0].applied)

    def test_combined_transfers_are_simultaneous_and_conserve_ships(self):
        orders = (
            Order("vi-vp", "A", Action.VI_TO_VP, "WA", amount=1),
            Order("vp-vi", "A", Action.VP_TO_VI, "WA", amount=2),
            Order("vice-vers-b", "A", Action.TRANSFER_VI_TO_FLEET, "WA", "FB", 2),
            Order("vc-vers-protection", "B", Action.TRANSFER_VC_TO_VP, "FB", amount=1),
            Order("vt-vers-a", "B", Action.TRANSFER_VT, "FB", "FA", 1),
            Order("vc-vers-b", "A", Action.TRANSFER_VC, "FA", "FB", 1),
        )
        # FB ne garde aucune place avant les réceptions. Sa cargaison est vide dans ce cas.
        state = replace(STATE, fleets=(FA, replace(FB, cargo_mp=0)))
        result = run(*orders, state=state)
        self.assertEqual(result, run(*reversed(orders), state=state))
        self.assertEqual((at(result, "WA").vi, at(result, "WA").vp), (2, 2))
        self.assertEqual((at(result, "FB", kind="fleets").vc, at(result, "FB", kind="fleets").vt), (3, 0))
        self.assertEqual((at(result, "FA", kind="fleets").vc, at(result, "FA", kind="fleets").vt), (1, 2))
        for frame in result.phases:
            self.assertEqual(sum(w.vi + w.vp for w in frame.worlds) + sum(f.vc + f.vt for f in frame.fleets), 12)

    def test_receipts_do_not_fund_other_orders_of_the_same_phase(self):
        into_b = Order("premier", "A", Action.TRANSFER_VI_TO_FLEET, "WA", "FB", 2)
        out_b = Order("second", "B", Action.TRANSFER_VC_TO_VI, "FB", amount=2)
        into_protection = Order("vers-vp", "A", Action.VI_TO_VP, "WA", amount=1)
        reinvest = Order("depuis-vp", "A", Action.TRANSFER_VP_TO_FLEET, "WA", "FA", 3)
        result = run(into_b, out_b, into_protection, reinvest)
        status = {o.id: o.reason for o in result.outcomes}
        self.assertEqual(status, {"premier": None, "second": "vc_insuffisants", "vers-vp": None,
                                  "depuis-vp": "vp_insuffisants"})
        self.assertEqual((at(result, "WA").vi, at(result, "WA").vp), (0, 3))
        self.assertEqual(at(result, "FB", kind="fleets").vc, 3)

    def test_competing_withdrawals_from_one_stock_do_not_pick_winner(self):
        orders = (Order("conversion", "A", Action.VI_TO_VP, "WA", amount=2),
                  Order("flotte", "A", Action.TRANSFER_VI_TO_FLEET, "WA", "FA", 2))
        for sequence in (orders, orders[::-1]):
            with self.assertRaisesRegex(UnsupportedScenario, "conflit_de_ressource_transfert"):
                run(*sequence)
        self.assertFalse(preview(A, WORLD_TRANSFERS_PROFILE, orders).review.accepted)
        fleet_claims = (Order("protections", "A", Action.TRANSFER_VC_TO_VI, "FA", amount=2),
                        Order("a-b", "A", Action.TRANSFER_VC, "FA", "FB", 1))
        with self.assertRaisesRegex(UnsupportedScenario, "conflit_de_ressource_transfert_flotte"):
            run(*fleet_claims)
        self.assertFalse(preview(A, WORLD_TRANSFERS_PROFILE, fleet_claims, foreign_fleets=SEEN_B).review.accepted)

    def test_possession_and_stock_are_read_after_capture_and_construction(self):
        capture = Order("z-emigration", "A", Action.EMIGRATE, "WA", "N", 1)
        use = Order("a-vi", "A", Action.TRANSFER_VI_TO_FLEET, "N", "FA", 1)
        state = replace(STATE, worlds=(WA, WB, replace(N, vi=1)), fleets=(replace(FA, world="N"), FB))
        with_capture = run(capture, use, state=state)
        self.assertEqual((at(with_capture, "N").owner, at(with_capture, "N").vi), ("A", 0))
        self.assertEqual(at(with_capture, "FA", kind="fleets").vc, 3)
        without = run(use, state=state)
        self.assertEqual(without.outcomes[0].reason, "possession_requise")
        view = replace(A, own_fleets=(replace(A.own_fleets[0], world="N"),))
        self.assertTrue(preview(view, WORLD_TRANSFERS_PROFILE, (use, capture)).review.accepted)

        build = Order("construction", "A", Action.BUILD_VI, "WA", amount=1)
        transfer = Order("transfer", "A", Action.VI_TO_VP, "WA", amount=4)
        self.assertEqual(at(run(transfer, build), "WA").vp, 6)
        self.assertTrue(preview(A, WORLD_TRANSFERS_PROFILE, (transfer, build)).review.accepted)

    def test_invalid_orbits_neutral_recipients_empty_capture_and_excess_cargo(self):
        use = Order("vers-flotte", "A", Action.TRANSFER_VI_TO_FLEET, "WA", "FB", 1)
        for target in (replace(FB, world="WB"), replace(FB, owner=None, vc=0, vt=0, cargo_mp=0, peaceful=False)):
            with self.assertRaisesRegex(InvalidTurn, "transfert_vaisseaux_ou_orbite_invalide"):
                run(use, state=replace(STATE, fleets=(FA, target)))
        to_world = Order("protections", "A", Action.TRANSFER_VC_TO_VI, "FA", amount=1)
        with self.assertRaisesRegex(UnsupportedScenario, "protection_de_monde_neutre_hors_tranche"):
            run(to_world, state=replace(STATE, fleets=(replace(FA, world="N"), FB)))
        emptied = replace(STATE, fleets=(replace(FA, vc=1, vt=0, cargo_mp=0), FB))
        from parite_fuzz import before_p5
        with before_p5(STATE.profile), self.assertRaisesRegex(UnsupportedScenario,
                                                              "capture_de_flotte_vide_sur_monde_protege"):
            run(to_world, state=emptied)
        # NBL-D107 (lot P5) : D15 ; le monde d'A, protégé, est le seul camp en guerre : l'enveloppe reste à A.
        kept = next(f for f in run(to_world, state=emptied).final.fleets if f.id == FA.id)
        self.assertEqual((kept.owner, kept.vc, kept.peaceful), ("A", 0, True))
        with self.assertRaisesRegex(UnsupportedScenario, "cargaison_transfert_hors_tranche"):
            run(to_world, replace(use, target="FA"), state=replace(STATE, fleets=(replace(FA, vc=1, vt=0), FB)))
        for bad in (replace(use, target=None), replace(use, amount=0), replace(to_world, target="WB")):
            with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                run(bad)

    def test_empty_fleet_can_move_conditionally_after_world_owner_sends_protection(self):
        empty = replace(FA, world="WB", vc=0, vt=0, cargo_mp=0)
        state = replace(STATE, fleets=(empty, FB))
        donate = Order("montage-sur-flotte", "B", Action.TRANSFER_VI_TO_FLEET, "WB", "FA", 1)
        move = Order("partir", "A", Action.MOVE, "FA", "N")
        knowledge = replace(A, worlds=(known(WA), known(WB), WorldIntel("N")),
                            own_fleets=(OwnFleet("FA", "WB", 0, 0, 0),))
        estimate = preview(knowledge, WORLD_TRANSFERS_PROFILE, (move,))
        self.assertTrue(estimate.review.accepted)
        self.assertEqual(estimate.certain, ())
        self.assertEqual(estimate.review.diagnostics[0].code, "flotte_non_vide_apres_transferts")
        result = run(move, donate, state=state)
        self.assertEqual(at(result, "FA", kind="fleets", phase="14"), replace(empty, world="N", vc=1))

    def test_known_orbital_positions_only_and_privacy_of_enemy_fleet_and_order(self):
        transfer = Order("prive-a", "A", Action.TRANSFER_VP_TO_FLEET, "WA", "FB", 1)
        enemy = Order("prive-b", "B", Action.TRANSFER_VC_TO_VI, "FB", amount=1)
        self.assertTrue(preview(A, WORLD_TRANSFERS_PROFILE, (transfer,), foreign_fleets=SEEN_B).review.accepted)
        hidden = preview(A, WORLD_TRANSFERS_PROFILE, (transfer,))
        self.assertFalse(hidden.review.accepted)
        self.assertEqual(hidden, preview(A, WORLD_TRANSFERS_PROFILE, (replace(transfer, target="inconnu"),)))
        alternate = (replace(SEEN_B[0], vc=91, vt=3),)
        self.assertEqual(preview(A, WORLD_TRANSFERS_PROFILE, (transfer,), foreign_fleets=SEEN_B),
                         preview(A, WORLD_TRANSFERS_PROFILE, (transfer,), foreign_fleets=alternate))
        result = run(transfer, enemy)
        view_a, view_b = (project_report(result, own) for own in (A, B))
        self.assertEqual(tuple(o.id for o in view_a.orders), (transfer.id,))
        self.assertEqual(tuple(o.id for o in view_b.orders), (enemy.id,))
        self.assertNotIn("prive-b", repr(asdict(view_a)))
        self.assertNotIn("prive-a", repr(asdict(view_b)))
        self.assertTrue(all("cargo_mp" not in asdict(x) for x in view_a.foreign_fleets))
        self.assertEqual(view_b.knowledge.own_fleets[0].cargo_mp, FB.cargo_mp)

    def test_new_profile_roundtrips_sqlite_and_legacy_checkpoint_hash_remains(self):
        conversion = Order("conversion", "A", Action.VI_TO_VP, "WA", amount=1)
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(conversion, state=replace(STATE, profile=LOGISTICS_PROFILE))
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "transferts.sqlite"
            with DurableGame.create(path, {"privA": "A", "privB": "B"},
                                    (PublishedReport(A), PublishedReport(B)), clock=clock, mode=Mode.AUTOMATED) as game:
                game.open(STATE, H)
                self.assertIsNotNone(game.submit("privA", 4, (conversion,)).receipt)
                now = H
                batch = game.close(4)
                game.prepare_seed(4, "42" * 32)
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), batch)
                game.resolve(4)
                game.publish(4)
                self.assertEqual(game.report("privA").orders[0].id, conversion.id)

        from test_coloniser_n import VIEW_A, VIEW_B
        from test_publication import ACCOUNT_A, MEMBERS, STATE as OLD, VIEW_C
        from test_turns import A_MOVE
        now = H - TICK
        app = GameTurns(MEMBERS, tuple(PublishedReport(v) for v in (VIEW_A, VIEW_B, VIEW_C)),
                        clock=clock, mode=Mode.AUTOMATED)
        app.open(OLD, H)
        self.assertIsNotNone(app.submit(ACCOUNT_A, 4, (A_MOVE,)).receipt)
        now = H
        self.assertEqual(app.close(4).reference.digest, "fcde310d1a8df771cbaf60a1f44850da15499bfc17223ba2439adaf7b161cb5a")
        original = _checkpoint.capture(app, {})
        self.assertEqual(sha256(original.encode()).hexdigest(), "f95451666960794fcfca86ade1bb65265e41233aa1568dfc5cd0a71213467810")
        reopened, plans = _checkpoint.restore(original, clock)
        self.assertEqual(_checkpoint.capture(reopened, plans), original)


if __name__ == "__main__":
    unittest.main()
