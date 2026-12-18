"""T11, R02 et D14. Une traversée n'est pas une liaison publiée."""

from collections import Counter
from dataclasses import replace
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, FrozenOrders, Order, Profile, RouteOrder, UnsupportedScenario, resolve_turn
from nebula.durable import DurableGame
from nebula.knowledge import BlackHoleIntel, WorldIntel, preview, project_report
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_black_hole_emigration import A as PRIOR_A, B, STATE as BASE, change
from test_pilot_end_to_end import get_form, request
from test_research_turn import MEMBERS, record
from test_turns import H, TICK
from parite_fuzz import before_l


PROFILE = Profile(slice="traversee-trou-noir/1")
STATE = replace(BASE, profile=PROFILE,
                players=tuple(replace(p, car=2) if p.id == "A" else p for p in BASE.players),
                fleets=tuple(replace(f, vc=2, vt=3, cargo_mp=6) if f.id == "SONDE" else f for f in BASE.fleets))
A = replace(PRIOR_A, own_fleets=(replace(PRIOR_A.own_fleets[0], vc=2, vt=3, cargo_mp=6),))
JUMP = Order("saut-a", "A", Action.MOVE, "SONDE", "BH")
ROUTE = RouteOrder("route-b", "B", Action.ROUTE, "FB", path=("B0", "T"))
ORDINARY = ("A0", "B0", "N", "RX", "S", "T", "X")


def draw_key(kind, index=0):
    return (STATE.game, 4, "14", f"{kind}_trou_noir_d14", "SONDE", index)


def draws(world="T", lost=2, indices=(0, 1)):
    pairs = {
        draw_key("sortie"): (len(ORDINARY), ORDINARY.index(world)),
        draw_key("nombre_pertes"): (6, lost),
    }
    for index, value in enumerate(indices):
        pairs[draw_key("coque_perdue", index)] = (5 - index, value)
    return pairs


def run(*orders, state=STATE, plan=None, observer=None):
    plan = {} if plan is None else plan

    def draw(key, bound):
        if observer is not None:
            observer.append((key, bound))
        limit, value = plan[key]
        if limit != bound:
            raise AssertionError((key, limit, bound))
        return value

    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)


class BlackHoleTraversalTests(unittest.TestCase):
    def test_partial_losses_with_mixed_hulls_and_cargo(self):
        plan = draws()
        result = run(JUMP, plan=plan)
        self.assertEqual(tuple((d.key, d.bound, d.value) for d in result.draws),
                         tuple((k, *v) for k, v in plan.items()))
        initial, arrived = (record(result.phase(p).fleets, "SONDE") for p in ("13", "14"))
        self.assertEqual((initial.world, initial.vc, initial.vt, initial.cargo_mp), ("A0", 2, 3, 6))
        self.assertEqual((arrived.world, arrived.vc, arrived.vt, arrived.cargo_mp), ("T", 1, 2, 5))
        self.assertEqual(arrived, record(result.final.fleets, "SONDE"))
        self.assertEqual(result, run(JUMP, state=replace(STATE, worlds=tuple(reversed(STATE.worlds))), plan=plan))
        actor = project_report(result, A)
        self.assertEqual(record(actor.knowledge.worlds, "BH"), BlackHoleIntel("BH", 4))
        self.assertEqual(record(actor.knowledge.worlds, "T").links, ("B0",))
        self.assertEqual((actor.orders[0].passage.exit, actor.orders[0].passage.mp_lost), ("T", 1))
        self.assertNotIn("RX", {w.id for w in actor.knowledge.worlds})
        self.assertEqual(project_report(result, B), project_report(run(), B))
        self.assertFalse(actor.knowledge.encounters)

    def test_all_ordinary_destinations_and_both_endpoints_of_loss_count(self):
        for destination in ORDINARY:
            with self.subTest(destination=destination):
                result = run(JUMP, plan=draws(destination, 0, ()))
                landed = record(result.final.fleets, "SONDE")
                self.assertEqual((landed.world, landed.vc, landed.vt, landed.cargo_mp), (destination, 2, 3, 6))
        all_lost = run(JUMP, plan=draws("T", 5, ()))
        before_capture, neutral = (record(all_lost.phase(p).fleets, "SONDE") for p in ("14", "capture"))
        self.assertEqual((before_capture.owner, before_capture.world), ("A", "T"))
        self.assertEqual((neutral.owner, neutral.world, neutral.vc, neutral.vt, neutral.cargo_mp), (None, "T", 0, 0, 0))
        actor = project_report(all_lost, A)
        self.assertEqual(record(actor.knowledge.worlds, "T"), WorldIntel("T"))
        self.assertFalse(actor.knowledge.own_fleets)
        self.assertFalse(actor.knowledge.encounters)
        self.assertEqual(project_report(all_lost, B), project_report(run(), B))

    def test_mixed_loss_law_has_no_priority_and_empty_departure_draws_nothing(self):
        observed = Counter()
        for indices in product(range(5), range(4)):
            result = run(JUMP, plan=draws(indices=indices))
            passage = result.outcomes[0].passage
            observed[passage.vc_lost, passage.vt_lost] += 1
        self.assertEqual(observed, {(2, 0): 2, (1, 1): 12, (0, 2): 6})

        empty = replace(STATE, fleets=tuple(replace(f, vc=0, vt=0, cargo_mp=0) if f.id == "SONDE" else f
                                           for f in STATE.fleets))
        failed = run(JUMP, state=empty)
        self.assertFalse(failed.draws)
        self.assertEqual(failed.outcomes[0].reason, "flotte_vide")
        self.assertEqual(record(failed.final.fleets, "SONDE").world, "A0")

    def test_empty_envelope_retained_by_own_defences_does_not_make_contact(self):
        sheltered = change(STATE, "S", owner="A", vp=1, population=1, cap=1)
        sheltered = replace(sheltered, fleets=tuple(replace(f, world="S") if f.id == "FB" else f
                                                    for f in sheltered.fleets))
        result = run(JUMP, state=sheltered, plan=draws("S", 5, ()))
        empty = record(result.final.fleets, "SONDE")
        self.assertEqual((empty.owner, empty.world, empty.vc, empty.vt), ("A", "S", 0, 0))
        for view in (A, B):
            self.assertFalse(project_report(result, view).knowledge.encounters)

    def test_occupied_exit_uses_existing_contacts_and_non_supported_exit_is_not_redrawn(self):
        result = run(JUMP, plan=draws("N", 0, ()))
        a, b = (project_report(result, view) for view in (A, B))
        self.assertEqual((a.knowledge.encounters, b.knowledge.encounters), (("B",), ("A",)))
        self.assertFalse(b.orders)
        self.assertEqual(record(b.foreign_fleets, "SONDE").total, 5)
        landed = record(result.final.fleets, "SONDE")
        self.assertEqual((landed.owner, landed.world), ("A", "N"))

        hostile = replace(STATE, fleets=tuple(replace(f, peaceful=False) if f.id == "SONDE" else f
                                             for f in STATE.fleets))
        used = []
        # NBL-D55 relève la mine N au poids 1 : la sonde en guerre qui y arrive change le relevé, que
        # NBL-D103 reprend ; elle prend la mine de B (D09, compteur 1), sans nouveau tirage.
        seized = run(JUMP, state=hostile, plan=draws("N", 0, ()), observer=used)
        self.assertEqual(tuple(k for k, _ in used), (draw_key("sortie"), draw_key("nombre_pertes")))
        mine = record(seized.final.worlds, "N")
        self.assertEqual((mine.owner, mine.possession_turns, mine.active), ("A", 1, 1))
        with before_l(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(JUMP, ROUTE, plan=draws("B0", 0, ()))
        # Lot L (NBL-D208) : la sortie du trou noir sur le monde traversé n'est pas une interaction ; chaque
        # mouvement se résout comme seul.
        crossed = run(JUMP, ROUTE, plan=draws("B0", 0, ()))
        self.assertEqual((record(crossed.final.fleets, "SONDE").world, record(crossed.final.fleets, "FB").world),
                         ("B0", "T"))
        self.assertEqual(tuple(e.target for e in crossed.events if e.kind == "saut_trajet"), ROUTE.path)
        self.assertEqual(record(run(JUMP, ROUTE, plan=draws("T", 0, ())).final.fleets, "FB").world, "T")

    def test_preview_uses_only_public_graph_and_old_and_route_guards_remain(self):
        # Aucun appel au moteur ni tirage pour cette comparaison : le même rapport
        # est utilisable par deux services dont seul le type réel du voisin change.
        observed = []
        for initial in (STATE, change(STATE, "BH", kind="ordinaire", cap=9)):
            with TemporaryDirectory() as folder:
                with DurableGame.create(Path(folder) / "db", MEMBERS, (PublishedReport(A), PublishedReport(B)),
                                        clock=lambda: H - TICK, mode=Mode.AUTOMATED, first_turn=(initial, H)) as db:
                    context = db.player_turn("compte-A")
                    observed.append(preview(context.knowledge, context.profile, (JUMP,)))
        self.assertEqual(observed[0], observed[1])
        self.assertTrue(observed[0].review.accepted)
        self.assertFalse(observed[0].certain)
        known = replace(A, worlds=tuple(BlackHoleIntel("BH", 3) if w.id == "BH" else w for w in A.worlds))
        self.assertTrue(preview(known, PROFILE, (JUMP,)).review.accepted)
        through = RouteOrder("route-a", "A", Action.ROUTE, "SONDE", path=("BH", "RX"))
        with self.assertRaisesRegex(UnsupportedScenario, "traversee_trou_noir_hors_tranche"):
            run(through)
        self.assertFalse(preview(known, BASE.profile, (JUMP,)).review.accepted)
        with self.assertRaisesRegex(UnsupportedScenario, "traversee_trou_noir_hors_tranche"):
            run(JUMP, state=replace(STATE, profile=BASE.profile))

    def test_sqlite_report_only_after_publication_and_replay_without_db(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(PublishedReport(view) for view in (A, B))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "tour.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                app = create_app(db, clock=clock, enable_submissions=True)
                address = "/ordres?monde=A0"
                form, _ = get_form(request(app, address, "compte-A")[2],
                                   operation="ajouter", action=Action.MOVE.value)
                self.assertEqual(request(app, "/ordres", "compte-A", dict(form, cible="BH"))[0], "303 See Other")
                form, _ = get_form(request(app, address, "compte-A")[2], operation="apercu")
                self.assertEqual(request(app, "/ordres", "compte-A", form)[0], "303 See Other")
                preview_page = request(app, address, "compte-A")[2]
                self.assertIn("Aucune sortie ni perte n’est annoncée par l’aperçu.", preview_page)
                self.assertNotIn("Passage par le trou noir", preview_page)
                self.assertIsNone(db.receipt("compte-A", 4))
                self.assertEqual(db.submit("compte-A", 4, (JUMP,)).receipt.order_count, 1)
                now = H
                db.close(4)
                db.prepare_draws(4, draws())
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
                self.assertEqual(db.report("compte-A"), reports[0])
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("compte-A", 3), reports[0])
                self.assertEqual(db.report("compte-A", 4).orders[0].id, JUMP.id)
                self.assertFalse(db.report("compte-B", 4).orders)
                app = create_app(db, clock=clock)
                a, b = (request(app, "/rapport", account)[2] for account in ("compte-A", "compte-B"))
                self.assertIn("Passage par le trou noir", a)
                self.assertNotIn("Passage par le trou noir", b)
                package = capture_replay(db, 4)
                expected = db._read()[0]._publication._resolved[4].result
            path.unlink()
            self.assertEqual(replay(package), expected)
