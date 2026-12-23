"""Lot S1-c : garde du dépôt NBL-D70 sur tout `complet/1` et point de reprise des registres réunis.

Décisions NBL-D287 à NBL-D298 (`docs/decisions.md`), mesures au § 5.8.7 de `docs/partie-complete.md`. Chaque refus est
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


class MevaCargoTests(unittest.TestCase):
    """NBL-D287 : MEVA d'une flotte chargée refusée au dépôt au pire cas (MP, populations)."""

    def test_room_after_meva(self):
        fleet = OwnPosturedFleet("F", "A", 4, 1, 5, False)
        v = view([fleet], {"A": HOME})
        meva = order("m", Action.MEVA, "F", "P", 2)
        # 2 VC + 1 VT à CAR 3 = 5 : tient ; un sondage de plus, ou une CAR 2, ne tient plus.
        self.assertEqual(codes(G.complete_diagnostics(v, (meva,), own_car=3)), {})
        self.assertEqual(codes(G.complete_diagnostics(v, (meva,), own_car=2)), {G.MEVA_CARGO: ("m",)})
        probe = order("s", Action.PROBE_VC, "F", "B")
        self.assertEqual(codes(G.complete_diagnostics(v, (meva, probe), own_car=3)), {G.MEVA_CARGO: ("m",)})
        # Une cession de VT au poids 11 compte aussi.
        give = order("t", Action.TRANSFER_VT, "F", "F2", 1)
        self.assertEqual(codes(G.complete_diagnostics(v, (meva, give), own_car=5))[G.MEVA_CARGO], ("m",))

    def test_population_cargo_counts(self):
        fleet = OwnPopulationFleet("F", "A", 3, 0, 0, False, 2)
        v = view([fleet], {"A": HOME})
        self.assertEqual(codes(G.complete_diagnostics(v, (order("m", Action.MEVA, "F", "CM", 2),), own_car=9)),
                         {G.MEVA_CARGO: ("m",)})
        self.assertEqual(codes(G.complete_diagnostics(v, (order("m", Action.MEVA, "F", "CM", 1),), own_car=9)), {})

    def test_preview_without_fiche(self):
        fleet = OwnPosturedFleet("F", "A", 2, 2, 4, False)
        v = view([fleet], {"A": HOME})
        found = G.complete_diagnostics(v, (order("m", Action.MEVA, "F", "P", 2),))
        # Sans CAR : 2 VT tiennent 4 MP à CAR 2 ; condition, pas refus.
        self.assertEqual(codes(found), {})
        self.assertEqual(codes(found, "condition"), {G.MEVA_CARGO_CONDITION: ("m",)})
        found = G.complete_diagnostics(view([replace(fleet, vt=0)], {"A": HOME}), (order("m", Action.MEVA, "F", "P", 1),))
        self.assertEqual(codes(found), {G.MEVA_CARGO: ("m",)})

    def test_empty_fleet_untouched(self):
        fleet = OwnPosturedFleet("F", "A", 2, 0, 0, False)
        self.assertEqual(G.complete_diagnostics(view([fleet], {"A": HOME}), (order("m", Action.MEVA, "F", "P", 2),),
                                                own_car=1), [])


class OtherGuardTests(unittest.TestCase):
    """NBL-D288 à NBL-D294 : refus au pire cas des autres levées SEUL du générateur."""

    def test_unload_on_robotized_world(self):
        robots = robot_details(WorldDetails("J0", 12, 20, 0, 0, 0, 0, 0))
        fleet = OwnPopulationFleet("F", "R", 2, 0, 0, False, 2)
        unload = order("d", Action.UNLOAD_POPULATION, "F")
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"R": robots}), (unload,), own_car=1)),
                         {G.ROBOTIZED_UNLOAD: ("d",)})
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"R": HOME}), (unload,), own_car=1)), {})

    def test_missionary_war_fleet_on_robotized_world(self):
        robots = robot_details(WorldDetails("J1", 12, 20, 0, 0, 0, 0, 0))
        fleet = OwnPosturedFleet("F", "A", 2, 0, 0, True)
        worlds = {"A": HOME, "R": robots}
        war = order("w", Action.SET_WAR, "F")
        move = order("m", Action.MOVE, "F", "R")
        found = G.complete_diagnostics(view([fleet], worlds), (war, move), own_role="missionnaire")
        self.assertEqual(codes(found), {G.ROBOTIZED_CONVERTS: ("m", "w")})
        # En paix, ou pour une autre classe, rien.
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], worlds), (move,), own_role="missionnaire")), {})
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], worlds), (war, move), own_role="empereur")), {})
        # Déjà en guerre sur ce monde sans le lot : la levée est celle de la base sans ordre.
        there = OwnPosturedFleet("F", "R", 2, 0, 0, False)
        self.assertEqual(codes(G.complete_diagnostics(view([there], worlds), (order("x", Action.SET_WAR, "F"),),
                                                      own_role="missionnaire")), {})
        # Une flotte vide qui reçoit des VC en guerre est refusée.
        empty = OwnPosturedFleet("F", "R", 0, 0, 0, False)
        give = order("g", Action.TRANSFER_VI_TO_FLEET, "R", "F", 2)
        self.assertEqual(codes(G.complete_diagnostics(view([empty], worlds), (give,), own_role="missionnaire")),
                         {G.ROBOTIZED_CONVERTS: ("g",)})

    def test_bomb_on_converts(self):
        converted = ConvertedWorldDetails("J1", 10, 20, 0, 0, 0, 0, 0, 3, "J2")
        fleet = OwnPosturedFleet("F", "C", 30, 0, 0, False)
        bomb = order("b", Action.DROP_BOMB, "F")
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"C": converted}), (bomb,))),
                         {G.BOMBED_CONVERTS: ("b",)})
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"C": HOME}), (bomb,))), {})
        arrive = order("e", Action.EMIGRATE_CONVERTS, "H", "C", 2)
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"C": HOME, "H": HOME}), (bomb, arrive))),
                         {G.BOMBED_CONVERTS: ("b",)})

    def test_merchant_market(self):
        neutral = WorldDetails(None, 5, 20, 3, 0, 0, 0, 0)
        crowded = WorldDetails("J1", 5, 0, 3, 0, 0, 0, 0)  # plafond nul : l'ouverture peut le vider.
        market = WorldDetails("J1", 5, 20, 3, 0, 0, 0, 0)
        fleet = OwnPosturedFleet("F", "W", 2, 0, 2, True)
        unload = order("u", Action.UNLOAD_MP, "F", amount=2)
        for details, expected in ((neutral, {G.MARKET: ("u",)}), (crowded, {G.MARKET: ("u",)}), (market, {}),
                                  (replace(neutral, industries=0), {})):
            self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"W": details}), (unload,),
                                                          own_role="marchand")), expected, details)
        bomb = order("b", Action.DROP_BOMB, "F2")
        other = OwnPosturedFleet("F2", "W", 30, 0, 0, False)
        self.assertEqual(codes(G.complete_diagnostics(view([fleet, other], {"W": market}), (unload, bomb),
                                                      own_role="marchand")), {G.MARKET: ("u",)})
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"W": neutral}), (unload,), own_role="pirate")),
                         {})

    def test_transfer_cargo_at_fiche_car(self):
        fleet = OwnPosturedFleet("F", "A", 7, 3, 9, True)
        v = view([fleet], {"A": IndustryWorldDetails("J0", 1, 26, 11, 0, 0, 2, 1, "marchand")})
        vp = order("p", Action.TRANSFER_VC_TO_VP, "F", amount=2)
        vt = order("t", Action.CONVERT_VC_TO_VT, "F", amount=1)
        # Sans transformation marchande, la place se compte à CAR 1 : 5 + 3 < 9.
        self.assertEqual(codes(G.complete_diagnostics(v, (vp,), own_car=3)), {G.TRANSFER_CARGO: ("p",)})
        # Avec elle, à la CAR de la fiche : 4 + 4 × 1 < 9 à CAR 1, 4 + 4 × 2 ≥ 9 à CAR 2.
        self.assertEqual(codes(G.complete_diagnostics(v, (vp, vt), own_car=1)), {G.TRANSFER_CARGO: ("p", "t")})
        self.assertEqual(codes(G.complete_diagnostics(v, (vp, vt), own_car=2)), {})
        # Un déchargement sur son propre monde compte.
        unload = order("u", Action.UNLOAD_MP, "F", amount=2)
        self.assertEqual(codes(G.complete_diagnostics(v, (vp, unload), own_car=3)), {})

    def test_gift_of_loaded_fleet(self):
        loaded = OwnPopulationFleet("F", "A", 2, 0, 0, True, 2)
        gift = order("g", Action.GIFT_FLEET, "F", "J1")
        self.assertEqual(codes(G.complete_diagnostics(view([loaded], {"A": HOME}), (gift,))),
                         {G.GIFT_CARGO: ("g",)})
        empty = OwnPosturedFleet("F", "A", 2, 0, 3, True)
        self.assertEqual(codes(G.complete_diagnostics(view([empty], {"A": HOME}), (gift,))), {})
        load = order("c", Action.LOAD_POPULATION, "F", amount=1)
        self.assertEqual(codes(G.complete_diagnostics(view([empty], {"A": HOME}), (gift, load))),
                         {G.GIFT_CARGO: ("g",)})

    def test_meva_cm_on_crowded_world(self):
        crowded = WorldDetails("J0", 25, 20, 0, 0, 0, 0, 0)
        fleet = OwnPosturedFleet("F", "A", 3, 0, 0, False)
        meva = order("m", Action.MEVA, "F", "CM", 1)
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"A": crowded}), (meva,))),
                         {G.MINE_CROWDING: ("m",)})
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"A": HOME}), (meva,))), {})
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"A": HOME}),
                                                      (meva, order("e", Action.EMIGRATE, "H", "A", 11)))),
                         {G.MINE_CROWDING: ("m",)})
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"A": HOME}),
                                                      (replace(meva, target="P"),
                                                       order("e", Action.EMIGRATE, "H", "A", 11)))), {})

    def test_meva_cm_on_robotized_industrial_world(self):
        # NBL-D299 : 12 robots pour 3 industries : l'avance minière exigerait 3 + 10 robots (NBL-D76).
        fleet = OwnPosturedFleet("F", "R", 3, 0, 0, False)
        meva = order("m", Action.MEVA, "F", "CM", 1)
        short = robot_details(WorldDetails("J1", 12, 20, 3, 0, 0, 0, 0))
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"R": short}), (meva,))),
                         {G.ROBOT_MINE_WORKFORCE: ("m",)})
        enough = robot_details(WorldDetails("J1", 13, 20, 3, 0, 0, 0, 0))
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"R": enough}), (meva,))), {})
        # Sans industries, ou pour une MEVA d'une autre recherche, rien.
        bare = robot_details(WorldDetails("J1", 5, 20, 0, 0, 0, 0, 0))
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"R": bare}), (meva,))), {})
        self.assertEqual(codes(G.complete_diagnostics(view([fleet], {"R": short}), (replace(meva, target="P"),))), {})

    def test_loaded_fleet_exposed_to_piracy(self):
        # NBL-D301 : 3 VC en guerre portent 3 populations ; une flotte d'autrui de 5 vaisseaux sur l'orbite peut être
        # celle d'un Pirate en guerre. Mettre la flotte en paix la laisse sans défense (5 ≥ 3 × 0).
        from nebula.knowledge import TotalFleet
        fleet = OwnPopulationFleet("F", "W", 3, 0, 0, False, 3)
        guard = OwnPosturedFleet("G", "W", 9, 0, 0, True)
        pirate = (TotalFleet("P1", "J1", "W", 5),)
        v = view([fleet, guard], {"W": WorldDetails(None, 17, 28, 0, 12, 0, 0, 0)})
        peace = order("p", Action.SET_PEACE, "F")
        self.assertEqual(codes(G.complete_diagnostics(v, (peace,), foreign_fleets=pirate)), {G.PIRACY_CARGO: ("p",)})
        # Sans flotte d'autrui, ou face à moins du triple des forces restantes, rien.
        self.assertEqual(codes(G.complete_diagnostics(v, (peace,))), {})
        war = order("w", Action.SET_WAR, "G")
        self.assertEqual(codes(G.complete_diagnostics(v, (peace, war), foreign_fleets=pirate)), {})
        # Rompre une alliance envers ce joueur, ou envoyer une flotte chargée sur l'orbite, est refusé de même.
        weak = (TotalFleet("P1", "J1", "W", 9),)
        enemy = order("e", Action.DECLARE_ENEMY, "J0", "J1")
        self.assertEqual(codes(G.complete_diagnostics(v, (enemy,), foreign_fleets=weak)), {G.PIRACY_CARGO: ("e",)})
        far = replace(fleet, world="A")
        move = order("m", Action.MOVE, "F", "W")
        self.assertEqual(codes(G.complete_diagnostics(view([far, guard], {"W": HOME, "A": HOME}), (move,),
                                                      foreign_fleets=pirate)), {G.PIRACY_CARGO: ("m",)})


class DepositTests(unittest.TestCase):
    """Dépôt réel (`GameTurns.submit`) d'une partie du générateur : la garde refuse, la résolution levait."""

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

    def test_meva_of_loaded_fleet_refused_and_raises_without_guard(self):
        g, explorer, fleet = self.explorer_game()
        meva = Order("m1", explorer.id, Action.MEVA, fleet.id, "P", 1)
        ok, errs = g.submit(explorer.id, (meva,))
        self.assertFalse(ok)
        self.assertEqual(errs["m1"], {G.MEVA_CARGO})
        # Sans la garde, le lot seul lève (NBL-D70).
        bad = M.chain(g.state, (meva,), 7, g.current_binding())
        self.assertEqual(bad, (0, "UnsupportedScenario:cargaison_et_meva_hors_tranche"))
        # L'aperçu l'annonce aussi, à la CAR de la fiche.
        report = g.report(explorer.id)
        found = preview(report.knowledge, COMPLETE_PROFILE, (meva,), foreign_fleets=report.foreign_fleets,
                        own_role="explorateur", own_car=explorer.car)
        self.assertIn(G.MEVA_CARGO, {d.code for d in found.review.diagnostics})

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
        self.assertIsNotNone(M.chain(g.state, over, 7, g.current_binding()))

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
    """NBL-D297 (bloc 8) : contrefaçons croisées des registres réunis refusées ; parties réelles reprises à l'identique."""

    def test_forgeries_refused_and_legitimate_turns_restored(self):
        M.FORGE, M.RESTORE = Counter(), Counter()
        try:
            out = M.play(4, 1, 3, 2)
            forge, restore = dict(M.FORGE), dict(M.RESTORE)
        finally:
            M.FORGE, M.RESTORE = None, None
            M.FORGE_SAMPLES.clear()
        self.assertGreater(out["stats"]["parties"], 0)
        self.assertEqual([k for k in forge if "ACCEPTEE" in k], [], forge)
        # Lot S2 (NBL-D331) : seules les limites connues de NBL-D328 passent la reprise ; le rejeu les détecte.
        self.assertEqual({k for k in forge if k.endswith(":verification_seule")},
                         {"limite:population_emigration:verification_seule"}, forge)
        for name in ("mp", "vp", "ordre_des_mondes", "vc", "score", "att"):
            self.assertGreater(forge.get(f"instantane:{name}:refusee", 0), 0, name)
        for kind in ("meva_compteur", "proprietaire_flotte", "monde_bombe"):
            self.assertGreater(forge.get(kind + ":refusee", 0), 0, kind)
        self.assertEqual([k for k in restore if k.startswith("REPRISE_")], [], restore)
        self.assertGreater(restore.get("reprise_ok", 0), 0)

    def test_registers_check_only_in_complete_profile(self):
        from nebula import _checkpoint
        fake = SimpleNamespace(profile=EXPLORER_MEVA_MINES_PROFILE)
        self.assertTrue(_checkpoint._valid_complete_registers(fake, (), None))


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
