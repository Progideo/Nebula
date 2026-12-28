"""Lot S1-c : garde du dépôt NBL-D70 sur tout `complet/1` et point de reprise des registres réunis.

Décisions NBL-D287 à NBL-D298 (`docs/decisions/README.md`), mesures au § 5.8.7 de `docs/archives/partie-complete.md`. Chaque refus est
vérifié deux fois : la garde refuse au dépôt (ou l'annonce dans l'aperçu), et le même lot, résolu sans la garde, lève
bien à la résolution (ce que NBL-D70 interdit).
"""
from collections import Counter
from dataclasses import replace
import random
from types import SimpleNamespace
import unittest

from nebula import _complete_guard as G
from nebula.coloniser import (
    COMPLETE_PROFILE, EXPLORER_MEVA_MINES_PROFILE, Action, Order, RouteOrder, UnsupportedScenario,
)
from nebula.knowledge import (
    ConvertedWorldDetails, IndustryWorldDetails, OwnPopulationFleet, OwnPosturedFleet, WorldDetails, WorldIntel,
    preview, validate,
)

import partie_complete_mesure as M
from test_robotron_combat import robot_details


def view(fleets, worlds, player="J0", turn=4):
    return SimpleNamespace(player=player, turn=turn, own_fleets=tuple(fleets),
                           worlds=tuple(WorldIntel(i, turn, (), None, d) for i, d in worlds.items()))


def order(ident, action, subject, target=None, amount=None, player="J0"):
    return Order(ident, player, action, subject, target, amount)


def codes(found, severity="erreur"):
    return {code: ids for s, code, ids in found if s == severity}


HOME = WorldDetails("J0", 10, 20, 2, 5, 0, 0, 0)


class CargoLossTests(unittest.TestCase):
    """NBL-D376 : sondages, cessions et MEVA d'une flotte chargée admis, avec une condition si l'excédent se perd."""

    def warned(self, fleet, *orders, details=HOME, **fiche):
        found = G.complete_diagnostics(view([fleet], {"A": details}), orders, **fiche)
        self.assertEqual(codes(found), {})
        return tuple(sorted(i for _, code, ids in found if code == G.CARGO_LOSS for i in ids))

    def test_room_after_meva(self):
        fleet = OwnPosturedFleet("F", "A", 4, 1, 5, False)
        meva = order("m", Action.MEVA, "F", "P", 2)
        # 2 VC + 1 VT à CAR 3 = 5 : tient ; un sondage de plus, ou une CAR 2, ne tient plus.
        self.assertEqual(self.warned(fleet, meva, own_car=3), ())
        self.assertEqual(self.warned(fleet, meva, own_car=2), ("m",))
        self.assertEqual(self.warned(fleet, meva, order("s", Action.PROBE_VC, "F", "B"), own_car=3), ("m",))
        # Une cession de VT au poids 11 compte aussi.
        self.assertEqual(self.warned(fleet, meva, order("t", Action.TRANSFER_VT, "F", "F2", 1), own_car=5), ("m", "t"))

    def test_population_cargo_counts(self):
        fleet = OwnPopulationFleet("F", "A", 3, 0, 0, False, 2)
        self.assertEqual(self.warned(fleet, order("m", Action.MEVA, "F", "CM", 2), own_car=9), ("m",))
        self.assertEqual(self.warned(fleet, order("m", Action.MEVA, "F", "CM", 1), own_car=9), ())

    def test_preview_without_fiche(self):
        fleet = OwnPosturedFleet("F", "A", 2, 2, 4, False)
        self.assertEqual(self.warned(fleet, order("m", Action.MEVA, "F", "P", 2)), ("m",))

    def test_empty_fleet_untouched(self):
        fleet = OwnPosturedFleet("F", "A", 2, 0, 0, False)
        self.assertEqual(self.warned(fleet, order("m", Action.MEVA, "F", "P", 2), own_car=1), ())

    def test_transfers(self):
        fleet = OwnPosturedFleet("F", "A", 7, 3, 9, True)
        market = IndustryWorldDetails("J0", 1, 26, 11, 0, 0, 2, 1, "marchand")
        vp = order("p", Action.TRANSFER_VC_TO_VP, "F", amount=2)
        vt = order("t", Action.CONVERT_VC_TO_VT, "F", amount=1)
        # 5 + 3 × 1 < 9 à CAR 1 ; 5 + 3 × 2 ≥ 9 à CAR 2 ; les VT transformés comptent : 4 + 4 × 1 < 9.
        self.assertEqual(self.warned(fleet, vp, details=market, own_car=1), ("p",))
        self.assertEqual(self.warned(fleet, vp, details=market, own_car=2), ())
        self.assertEqual(self.warned(fleet, vp, vt, details=market, own_car=1), ("p", "t"))
        self.assertEqual(self.warned(fleet, vp, vt, details=market, own_car=2), ())
        # Un déchargement compte.
        self.assertEqual(self.warned(fleet, vp, order("u", Action.UNLOAD_MP, "F", amount=2), details=market, own_car=1), ())
        # Les vaisseaux reçus du même lot aussi.
        got = order("g", Action.TRANSFER_VC, "F2", "F", 2)
        self.assertEqual(self.warned(fleet, vp, got, details=market, own_car=1), ())

    def test_unloading_after_a_probe_or_of_another_kind(self):
        probe = order("s", Action.PROBE_VC, "F", "B")
        full = OwnPosturedFleet("F", "A", 6, 0, 6, True)
        # NBL-D488 : l'excédent se perd au poids 11 ; un déchargement passe donc avant.
        for unload in (Action.UNLOAD_MP, Action.UNLOAD_PC):
            self.assertEqual(self.warned(full, probe, order("d", unload, "F"), own_car=1), ())
        self.assertEqual(self.warned(full, probe, own_car=1), ("s",))
        # Décharger les MP ne fait pas de place aux populations si tout part ensuite, et inversement.
        mixed = OwnPopulationFleet("F", "A", 6, 0, 2, True, 4)
        give = order("t", Action.TRANSFER_VC, "F", "F2", 4)
        self.assertEqual(self.warned(mixed, give, order("d", Action.UNLOAD_MP, "F"), own_car=1), ("t",))
        self.assertEqual(self.warned(mixed, give, order("d", Action.UNLOAD_POPULATION, "F"), own_car=1), ())


class OtherGuardTests(unittest.TestCase):
    """NBL-D288 à NBL-D294 : refus au pire cas des autres levées SEUL du générateur."""

    def test_unload_on_robotized_world(self):
        # NBL-D401 : des humains déchargés combattent les robots ; la garde n'a plus d'objet.
        robots = robot_details(WorldDetails("J0", 12, 20, 0, 0, 0, 0, 0))
        fleet = OwnPopulationFleet("F", "R", 2, 0, 0, False, 2)
        unload = order("d", Action.UNLOAD_POPULATION, "F")
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"R": robots}), (unload,), own_car=1)), {})

    def test_bomb_and_robots_on_converts_accepted(self):
        # NBL-D334, NBL-D336 : la garde n'a plus d'objet sur un monde à convertis.
        converted = ConvertedWorldDetails("J1", 10, 20, 0, 0, 0, 0, 0, 3, "J2")
        fleet = OwnPosturedFleet("F", "C", 30, 0, 0, False)
        for o in (order("b", Action.DROP_BOMB, "F"), order("a", Action.ROBOT_ATTACK, "F", amount=2)):
            self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"C": converted}), (o,))), {})

    def test_merchant_market_accepted(self):
        # NBL-D357 : le Marchand livre sur tout marché qui n'est pas à lui.
        neutral = WorldDetails(None, 5, 20, 3, 0, 0, 0, 0)
        fleet = OwnPosturedFleet("F", "W", 2, 0, 2, True)
        unload = order("u", Action.UNLOAD_MP, "F", amount=2)
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"W": neutral}), (unload,), own_role="marchand")), {})


class DepositTests(unittest.TestCase):
    """Dépôt réel (`GameTurns.submit`) d'une partie du générateur : dépôt, aperçu et résolution d'accord."""

    def explorer_game(self, seed=11):
        state, reports, bindings = M.make_start(random.Random(seed), seed)
        explorer = next(p for p in state.players if p.role == "explorateur")
        fleet = next(f for f in state.fleets if f.owner == explorer.id and f.vc >= 2)
        full = fleet.vc + fleet.vt * explorer.car

        def loaded(f):
            return replace(f, cargo_mp=full) if f.id == fleet.id else f

        state = replace(state, fleets=tuple(loaded(f) for f in state.fleets))
        reports = tuple(replace(r, knowledge=replace(r.knowledge, own_fleets=tuple(
            loaded(f) for f in r.knowledge.own_fleets))) for r in reports)
        return M.Game(state, reports, bindings), explorer, fleet

    def test_meva_of_loaded_fleet_loses_the_excess(self):
        g, explorer, fleet = self.explorer_game()
        meva = Order("m1", explorer.id, Action.MEVA, fleet.id, "P", 1)
        ok, errs = g.submit(explorer.id, (meva,))
        self.assertTrue(ok, errs)
        # Le lot seul ne lève pas (NBL-D70).
        self.assertIsNone(M.chain(g.state, (meva,), 7, g.current_binding()))
        # L'aperçu annonce la perte, à la CAR de la fiche.
        report = g.report(explorer.id)
        found = preview(report.knowledge, COMPLETE_PROFILE, (meva,), foreign_fleets=report.foreign_fleets,
                        own_role="explorateur", own_car=explorer.car)
        self.assertIn(("condition", G.CARGO_LOSS), {(d.severity, d.code) for d in found.review.diagnostics})

    def test_shared_mp_loads_relaxed(self):
        # NBL-D300 (relâchement NBL-D250) : le poids 13 de `complet/1` partage le stock (25 MP sur le monde 15) ; seule
        # une quantité au-delà de la place de la flotte reste refusée.
        state, reports, bindings = M.make_start(random.Random(11), 11)
        g = M.Game(state, reports, bindings)
        loads = (Order("a", "J0", Action.LOAD_MP, "15-2", None, 15), Order("b", "J0", Action.LOAD_MP, "15-3", None, 15))
        self.assertEqual(g.submit("J0", loads), (True, {}))
        self.assertIsNone(M.chain(g.state, loads, 7, g.current_binding()))
        alone = (Order("c", "J0", Action.LOAD_MP, "15-5", None, 30),)
        self.assertEqual(g.submit("J0", alone), (True, {}))
        self.assertIsNone(M.chain(g.state, alone, 7, g.current_binding()))
        over = (Order("d", "J0", Action.LOAD_MP, "15-2", None, 27),)
        ok, errs = g.submit("J0", over)
        self.assertFalse(ok)
        self.assertEqual(errs["d"], {"quantite_chargement_mp_hors_tranche"})
        self.assertIsNone(M.chain(g.state, over, 7, g.current_binding()))  # NBL-D443 : le moteur charge le maximum.

    def test_other_profiles_unchanged(self):
        g, explorer, fleet = self.explorer_game()
        report = g.report(explorer.id)
        meva = Order("m1", explorer.id, Action.MEVA, fleet.id, "P", 1)
        calls = []
        original = G.complete_diagnostics
        G.complete_diagnostics = lambda *a, **k: calls.append(1) or original(*a, **k)
        try:
            validate(report.knowledge, EXPLORER_MEVA_MINES_PROFILE, (meva,), own_car=explorer.car)
            self.assertEqual(calls, [])
            validate(report.knowledge, COMPLETE_PROFILE, (meva,), own_car=explorer.car)
            self.assertEqual(calls, [1])
        finally:
            G.complete_diagnostics = original


class CheckpointTests(unittest.TestCase):
    """NBL-D297, NBL-D340 : la reprise ne refait plus les règles ; la vérification par rejeu détecte toute contrefaçon
    qu'elle accepte, et les parties réelles se reprennent à l'identique."""

    def test_forgeries_detected_by_the_replay_and_legitimate_turns_restored(self):
        M.FORGE, M.RESTORE = Counter(), Counter()
        try:
            out = M.play(4, 1, 3, 2)
            forge, restore = dict(M.FORGE), dict(M.RESTORE)
        finally:
            M.FORGE, M.RESTORE = None, None
            M.FORGE_SAMPLES.clear()
        self.assertGreater(out["stats"]["parties"], 0)
        self.assertEqual([k for k in forge if "ACCEPTEE" in k], [], forge)
        self.assertTrue([k for k in forge if k.endswith(":verification_seule")], forge)
        self.assertEqual([k for k in restore if k.startswith("REPRISE_")], [], restore)
        self.assertGreater(restore.get("reprise_ok", 0), 0)


class MeasureSampleTests(unittest.TestCase):
    """Échantillon de `gardes_mesure.py complet` : aucune levée réelle d'un lot accepté."""

    def test_complete_family_sample(self):
        import gardes_mesure
        table, stats = gardes_mesure.complet(5, 1)
        accepted = table[("complet/1", "(lots acceptés)")]
        self.assertGreater(accepted["lots_acceptes"], 0)
        self.assertEqual(accepted["levees_reelles"], 0, dict(accepted))


if __name__ == "__main__":
    unittest.main()
