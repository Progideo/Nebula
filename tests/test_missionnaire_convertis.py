"""Deuxième lot du Missionnaire : profil `missionnaire-convertis/1`.

R02 § III.1.5 pp. 7–8 (population N / C, croissance), § IV.2 pp. 14–15
(« E x N »), § VI.4 p. 29 (points), § VI.4.2 p. 30 (une seule Foi, capture
d'un monde entièrement converti avec ses protections), § VIII.1 p. 47
(étape « Capture ») ; NBL-D45, NBL-D46 et NBL-D47.
"""

from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.coloniser import (
    MISSIONARY_CONVERTS_PROFILE, MISSIONARY_POSSESSION_PROFILE, Action, CombatPlayer, Converts, Event, Fleet,
    FrozenOrders, InvalidTurn, Order, Snapshot, UnsupportedScenario, World, resolve_turn,
)
from nebula.knowledge import (
    ConvertedWorldDetails, Knowledge, OwnFleet, WorldDetails, WorldIntel, project_report, validate,
)
from nebula.local_pilot import next_snapshot, provision_pilot
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode, TurnFlowError
from test_missionnaire_possession import DurableGame_reopen, dossier
from test_turns import H, REFEREE, TICK


def world(ident, links, owner=None, population=None, vp=0, vi=0):
    population = (10 if owner else 0) if population is None else population
    return World(ident, links, (1, 2), owner, population, 20, 10, 20, 0, vp, vi)


# M et J sont Missionnaires, E est Empereur. N est neutre.
WORLDS = (
    world("E0", ("M0", "M1", "N"), "E", vp=2, vi=1),
    world("J0", ("M1",), "J"),
    world("M0", ("E0", "M1", "N"), "M"),
    world("M1", ("E0", "J0", "M0"), "M"),
    world("N", ("E0", "M0")),
)
PLAYERS = (CombatPlayer("M", "missionnaire", 0, 1, 3, 1, 40), CombatPlayer("J", "missionnaire", 0, 1, 3, 1),
           CombatPlayer("E", "empereur", 0, 1, 3, 1, 7))
FLEETS = (Fleet("FE", "E", "E0", 2, 0, 0), Fleet("FJ", "J", "J0", 1, 0, 0), Fleet("FM", "M", "M0", 2, 0, 0))
# M0 est entièrement converti à la Foi de M ; E0 compte 7 convertis de M sur
# 10 ; M1, monde de M, abrite 8 convertis de J.
CONVERTS = (Converts("E0", "M", 7), Converts("M0", "M", 10), Converts("M1", "J", 8))
STATE = Snapshot("convertis", 4, "c4", MISSIONARY_CONVERTS_PROFILE, 12, PLAYERS, WORLDS, FLEETS,
                 converts=CONVERTS)

E_ALL_N = Order("e-tous-n", "E", Action.EMIGRATE, "E0", "N", 3)
E_TOO_MANY = Order("e-trop", "E", Action.EMIGRATE, "E0", "N", 4)
M_FROM_CONVERTED = Order("m-convertis", "M", Action.EMIGRATE, "M0", "N", 1)
E_TO_M1 = Order("e-chez-m", "E", Action.EMIGRATE, "E0", "M1", 2)


def fixed_draw(key, bound):
    return 0


def finish(*orders, state=STATE):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), fixed_draw)


def final(result, ident):
    return next(w for w in result.final.worlds if w.id == ident)


def converts(result):
    return {c.world: (c.faith, c.count) for c in result.converts}


def motives(result, player):
    return dict(result.score(player).motives)


def with_converts(*entries, state=STATE):
    return replace(state, converts=tuple(sorted(entries, key=lambda c: c.world)))


def following(state, result, revision):
    return replace(state, turn=state.turn + 1, revision=revision, worlds=result.final.worlds,
                   fleets=result.final.fleets, converts=result.converts,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players))


def prior_view(player, state=STATE):
    """Rapport publié du tour précédent, cohérent avec l'instantané."""
    index = {c.world: c for c in state.converts or ()}
    fleets = tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp) for f in state.fleets if f.owner == player)
    seen = {w.id for w in state.worlds if w.owner == player} | {f.world for f in state.fleets if f.owner == player}
    intel = []
    for w in state.worlds:
        if w.id not in seen:
            continue
        details = (w.owner, w.population, w.cap, w.industries, w.mp, w.mining_capacity, w.vp, w.vi)
        entry = index.get(w.id)
        observed = (ConvertedWorldDetails(*details, entry.count, entry.faith) if entry
                    else WorldDetails(*details))
        intel.append(WorldIntel(w.id, state.turn - 1, w.links,
                                w.coordinates if w.owner == player else None, observed))
    return Knowledge(state.game, player, state.turn - 1, 3, tuple(intel), fleets)


class ConvertsInvariantTests(unittest.TestCase):
    def test_converts_are_refused_outside_the_profile_and_required_inside(self):
        with self.assertRaisesRegex(UnsupportedScenario, "convertis_hors_tranche"):
            finish(state=replace(STATE, profile=MISSIONARY_POSSESSION_PROFILE))
        with self.assertRaisesRegex(UnsupportedScenario, "convertis_hors_tranche"):
            finish(state=replace(STATE, profile=MISSIONARY_POSSESSION_PROFILE, converts=()))
        with self.assertRaisesRegex(InvalidTurn, "convertis_invalides"):
            finish(state=replace(STATE, converts=None))
        self.assertEqual(finish(state=replace(STATE, converts=())).converts, ())

    def test_inconsistent_converts_are_refused(self):
        cases = {
            "convertis_non_tries_ou_plusieurs_fois": (
                replace(STATE, converts=tuple(reversed(CONVERTS))),
                # § VI.4.2 : une seule Foi reste sur un monde.
                with_converts(*CONVERTS, Converts("E0", "J", 1)),
            ),
            "convertis_monde_invalide": (with_converts(Converts("X", "M", 1)),),
            "convertis_foi_invalide": (with_converts(Converts("M1", "E", 2)), with_converts(Converts("M1", "Z", 2))),
            "convertis_nombre_invalide": (
                with_converts(Converts("M1", "J", 0)), with_converts(Converts("M1", "J", 11)),
                with_converts(Converts("N", "J", 1)), with_converts(Converts("M1", "J", True)),
            ),
            # Un monde entièrement converti a déjà été capturé par cette Foi.
            "monde_entierement_converti_non_capture": (
                with_converts(Converts("E0", "M", 10)), with_converts(Converts("M0", "J", 10)),
            ),
        }
        for reason, states in cases.items():
            for state in states:
                with self.subTest(reason=reason, converts=state.converts), self.assertRaisesRegex(InvalidTurn, reason):
                    finish(state=state)
        with self.assertRaisesRegex(InvalidTurn, "convertis_invalides"):
            finish(state=replace(STATE, converts=[*CONVERTS]))


class ConvertsProfileTests(unittest.TestCase):
    def test_profile_joins_only_the_m1_chain(self):
        import nebula.coloniser as engine
        def enabled(profile):
            return {name for name in dir(engine) if name.endswith("_supported")
                    and name not in ("action_supported", "probe_cargo_supported")
                    and getattr(engine, name)(profile)}
        self.assertEqual(enabled(MISSIONARY_CONVERTS_PROFILE),
                         enabled(MISSIONARY_POSSESSION_PROFILE) | {"missionary_converts_supported"})
        self.assertNotIn("population_supported", enabled(MISSIONARY_CONVERTS_PROFILE))


class ConvertsTurnTests(unittest.TestCase):
    def test_growth_goes_to_non_converts_except_on_a_fully_converted_world(self):
        result = finish()
        # R02 § III.1.5 : même tirage sur la population totale.
        self.assertEqual([final(result, w).population for w in ("E0", "M0", "M1")], [11, 11, 11])
        self.assertEqual(converts(result), {"E0": ("M", 7), "M0": ("M", 11), "M1": ("J", 8)})

    def test_d46_emigration_takes_non_converts_and_arrivals_are_non_converts(self):
        result = finish(E_TO_M1)
        self.assertEqual(final(result, "E0").population, 9)  # 8 + 1 de croissance
        self.assertEqual(final(result, "M1").owner, "M")
        self.assertEqual(converts(result)["E0"], ("M", 7))
        self.assertEqual(converts(result)["M1"], ("J", 8))

    def test_d46_emigrating_converts_is_refused_at_resolution(self):
        for order in (E_TOO_MANY, M_FROM_CONVERTED):
            with self.subTest(order=order.id), self.assertRaisesRegex(UnsupportedScenario,
                                                                      "emigration_de_convertis_hors_tranche"):
                finish(order)
        # Deux ordres du même monde se cumulent.
        with self.assertRaisesRegex(UnsupportedScenario, "emigration_de_convertis_hors_tranche"):
            finish(replace(E_ALL_N, amount=2), replace(E_TO_M1, amount=2))

    def test_a_fully_converted_world_is_captured_with_its_protections(self):
        result = finish(E_ALL_N)
        e0 = final(result, "E0")
        self.assertEqual((e0.owner, e0.population, e0.vp, e0.vi), ("M", 7, 2, 1))
        # Capturé : pas de croissance au tour de capture (§ III.1.5).
        self.assertFalse(any(e.kind == "croissance" and e.subject == "E0" for e in result.events))
        self.assertIn(Event("capture", "capture_conversion", "E0", "M", "E"), result.events)
        self.assertEqual(next(w for w in result.phase("capture").worlds if w.id == "E0").owner, "M")
        self.assertEqual(converts(result)["E0"], ("M", 7))
        self.assertEqual(final(result, "N").owner, "E")
        # D45 : le monde compte dès ce tour ; +20 pour M0 et E0.
        self.assertEqual(motives(result, "M"), {"mondes_possedes": 15, "mondes_convertis": 40, "convertis": 1})
        # Le tour suivant, la croissance d'un monde entièrement converti donne des convertis.
        nxt = finish(state=following(STATE, result, "c5"))
        self.assertEqual((final(nxt, "E0").population, converts(nxt)["E0"]), (8, ("M", 8)))
        self.assertFalse(any(e.kind == "capture_conversion" for e in nxt.events))

    def test_an_arrival_on_the_emptied_world_prevents_the_capture(self):
        # E vide E0 de ses non-convertis, mais M y émigre 1 non-converti de M1.
        result = finish(E_ALL_N, Order("m-vers-e0", "M", Action.EMIGRATE, "M1", "E0", 1))
        self.assertEqual((final(result, "E0").owner, converts(result)["E0"]), ("E", ("M", 7)))
        self.assertFalse(any(e.kind == "capture_conversion" for e in result.events))

    def test_arrivals_on_a_fully_converted_world_end_its_twenty_points(self):
        result = finish(Order("e-vers-m0", "E", Action.EMIGRATE, "E0", "M0", 2))
        self.assertEqual(final(result, "M0").owner, "M")
        self.assertEqual(converts(result)["M0"], ("M", 10))
        self.assertGreater(final(result, "M0").population, 10)
        self.assertEqual(motives(result, "M")["mondes_convertis"], 0)

    def test_a_missionary_emptying_his_own_world_loses_it_to_the_other_faith(self):
        # M1, monde de M, abrite 8 convertis de J : ses 2 non-convertis partent.
        result = finish(Order("m-vide-m1", "M", Action.EMIGRATE, "M1", "M0", 2))
        self.assertEqual((final(result, "M1").owner, converts(result)["M1"]), ("J", ("J", 8)))
        self.assertIn(Event("capture", "capture_conversion", "M1", "J", "M"), result.events)
        self.assertEqual(motives(result, "J"), {"mondes_possedes": 10, "mondes_convertis": 20, "convertis": 0})

    def test_capture_report_lists_the_conversion_for_an_observer(self):
        result = finish(E_ALL_N)
        for player in ("E", "M"):
            with self.subTest(player=player):
                self.assertIn("E0", project_report(result, prior_view(player)).captures)
        self.assertNotIn("E0", project_report(result, prior_view("J")).captures)

    def test_points_and_d47_total_rounding(self):
        result = finish()
        self.assertEqual(motives(result, "M"), {"mondes_possedes": 10, "mondes_convertis": 20, "convertis": 1})
        self.assertEqual(motives(result, "J"), {"mondes_possedes": 5, "mondes_convertis": 0, "convertis": 0})
        self.assertEqual(motives(result, "E"), motives(finish(state=replace(STATE, converts=())), "E"))
        # NBL-D47 : 7 + 8 + 5 convertis de J sur trois mondes, dont deux qui ne
        # sont pas à lui. Le total 20 donne 2 points ; un arrondi par monde
        # donnerait 0. Les mondes de J non entièrement convertis ne valent rien de plus.
        state = with_converts(Converts("E0", "J", 5), Converts("J0", "J", 7), Converts("M1", "J", 8))
        self.assertEqual(motives(finish(state=state), "J"),
                         {"mondes_possedes": 5, "mondes_convertis": 0, "convertis": 2})
        # Un monde entièrement converti à une autre Foi ne rapporte pas les 20 points.
        self.assertEqual(motives(finish(state=state), "M")["mondes_convertis"], 0)

    def test_without_converts_the_turn_matches_the_m1_profile(self):
        m2 = finish(E_TO_M1, state=replace(STATE, converts=()))
        m1 = finish(E_TO_M1, state=replace(STATE, profile=MISSIONARY_POSSESSION_PROFILE, converts=None))
        self.assertIsNone(m1.converts)
        self.assertEqual((m2.phases, m2.events, m2.draws, m2.outcomes), (m1.phases, m1.events, m1.draws, m1.outcomes))
        self.assertEqual(m2.score("E"), m1.score("E"))
        for player in ("M", "J"):
            self.assertEqual(m2.score(player).total, m1.score(player).total)
            self.assertEqual(motives(m2, player), {**motives(m1, player), "mondes_convertis": 0, "convertis": 0})

    def test_replay_and_input_order_give_the_same_result(self):
        move = Order("m-va", "M", Action.MOVE, "FM", "N")
        self.assertEqual(finish(E_TO_M1, move), finish(move, E_TO_M1))
        self.assertEqual(finish(E_ALL_N), finish(E_ALL_N))


class ConvertsPublicationTests(unittest.TestCase):
    def test_converts_are_published_with_the_population_and_only_there(self):
        result = finish()
        e = {w.id: w for w in project_report(result, prior_view("E")).knowledge.worlds}
        self.assertEqual(e["E0"].details, ConvertedWorldDetails("E", 11, 20, 10, 20, 0, 2, 1, 7, "M"))
        m = {w.id: w for w in project_report(result, prior_view("M")).knowledge.worlds}
        self.assertEqual((m["M1"].details.converts, m["M1"].details.faith), (8, "J"))
        self.assertEqual((m["M0"].details.converts, m["M0"].details.faith), (11, "M"))
        # M ne voit pas la population de E0 : ses convertis n'y donnent rien (espionnage hors tranche).
        self.assertIsNone(m.get("E0", WorldIntel("E0")).details)
        # J ne voit pas M1 ni E0, même avec des convertis de sa Foi sur M1.
        j = {w.id: w for w in project_report(result, prior_view("J")).knowledge.worlds}
        self.assertIsNone(j.get("M1", WorldIntel("M1")).details)
        self.assertIs(type(j["J0"].details), WorldDetails)

    def test_hidden_converts_do_not_change_another_players_report(self):
        base = project_report(finish(), prior_view("J"))
        hidden = with_converts(Converts("E0", "M", 3), Converts("M0", "M", 10), Converts("M1", "J", 8))
        self.assertEqual(project_report(finish(state=hidden), prior_view("J", hidden)), base)

    def test_private_report_labels(self):
        from nebula._report_html import _report, _world_details
        report = PublishedReport._from_candidate(project_report(finish(E_ALL_N), prior_view("M")))
        html = _report(report, lambda ident: "#" + ident)
        self.assertIn("Mondes convertis · +40", html)
        self.assertIn("Convertis · +1", html)
        intel = next(w for w in report.knowledge.worlds if w.id == "M1")
        self.assertIn("<dt>Convertis</dt><dd>8 · Foi de J</dd>", _world_details(report, intel, (), lambda i: "#" + i))


class ConvertsDepositTests(unittest.TestCase):
    def game(self, state=STATE, now=None):
        reports = tuple(PublishedReport(prior_view(p, state)) for p in ("E", "J", "M"))
        members = {"compte-e": "E", "compte-j": "J", "compte-m": "M"}
        clock_now = [H - TICK if now is None else now]
        app = GameTurns(members, reports, clock=lambda: clock_now[0], mode=Mode.AUTOMATED)
        app.open(state, H)
        return app, clock_now

    def test_d46_deposit_refuses_what_resolution_would_refuse(self):
        app, _ = self.game()
        for account, order in (("compte-e", E_TOO_MANY), ("compte-m", M_FROM_CONVERTED)):
            with self.subTest(order=order.id):
                refused = app.submit(account, 4, (order,))
                self.assertIsNone(refused.receipt)
                self.assertIn("emigration_de_convertis_hors_tranche", {d.code for d in refused.review.diagnostics})
        split = (replace(E_ALL_N, amount=2), replace(E_TO_M1, amount=2))
        self.assertIn("emigration_de_convertis_hors_tranche",
                      {d.code for d in app.submit("compte-e", 4, split).review.diagnostics})
        accepted = app.submit("compte-e", 4, (E_ALL_N,))
        self.assertIsNotNone(accepted.receipt, accepted.review.diagnostics)
        from nebula._draft_html import _DIAGNOSTICS
        self.assertIn("emigration_de_convertis_hors_tranche", _DIAGNOSTICS)

    def test_deposit_parity_on_every_amount(self):
        # Tout lot accepté au dépôt se résout ; tout lot refusé lèverait à la résolution.
        for source, player in (("E0", "E"), ("M0", "M"), ("M1", "M")):
            view = prior_view(player)
            for amount in range(1, 11):
                order = Order("e", player, Action.EMIGRATE, source, "N" if source != "M1" else "E0", amount)
                review = validate(view, STATE.profile, (order,))
                with self.subTest(source=source, amount=amount):
                    if review.accepted:
                        finish(order)
                    else:
                        with self.assertRaises((UnsupportedScenario, InvalidTurn)):
                            finish(order)

    def test_opening_requires_converts_consistent_with_reports(self):
        with self.assertRaisesRegex(TurnFlowError, "convertis_absents_ou_hors_tranche"):
            self.game(replace(STATE, converts=None))
        reports = tuple(PublishedReport(prior_view(p, replace(STATE, converts=()))) for p in ("E", "J", "M"))
        app = GameTurns({"compte-e": "E", "compte-j": "J", "compte-m": "M"}, reports,
                        clock=lambda: H - TICK, mode=Mode.AUTOMATED)
        with self.assertRaisesRegex(TurnFlowError, "convertis_publies_differents_de_l_instantane"):
            app.open(STATE, H)

    def test_checkpoint_round_trip_and_next_turn_consistency(self):
        app, now = self.game()
        self.assertIsNotNone(app.submit("compte-e", 4, (E_ALL_N,)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, fixed_draw)
        result = app._publication._resolved[4].result
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result.converts, result.converts)
        details = {w.id: w.details for w in restored.report("compte-e", 4).knowledge.worlds}
        self.assertEqual((details["E0"].owner, details["E0"].converts, details["E0"].faith), ("M", 7, "M"))
        nxt = following(STATE, result, "c5")
        with self.assertRaisesRegex(TurnFlowError, "convertis_differents_du_resultat"):
            restored.open(replace(nxt, converts=()), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))

    def test_old_payloads_and_digests_ignore_the_absent_field(self):
        m1 = replace(STATE, profile=MISSIONARY_POSSESSION_PROFILE, converts=None)
        self.assertNotIn("converts", _checkpoint._encode_extra(m1))
        self.assertIn("converts", _checkpoint._encode_extra(STATE))


class ConvertsPilotTests(unittest.TestCase):
    def test_pilot_seeds_empty_converts_and_carries_them_to_turn_two(self):
        start = dossier()
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "convertis.sqlite3"
            with provision_pilot(path, start, MISSIONARY_CONVERTS_PROFILE, H, "p1",
                                 clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                self.assertEqual(dict(game.report("compte-a").score.motives),
                                 {"mondes_possedes": 5, "mondes_convertis": 0, "convertis": 0})
                self.assertNotIn("mondes_convertis", repr(asdict(game.report("compte-b"))))
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual(nxt.converts, ())
                self.assertEqual(nxt.profile, MISSIONARY_CONVERTS_PROFILE)
                game.open(nxt, H + timedelta(days=7))
            with DurableGame_reopen(path, clock) as game:
                self.assertEqual(game.player_turn("compte-a").number, 2)


if __name__ == "__main__":
    unittest.main()
