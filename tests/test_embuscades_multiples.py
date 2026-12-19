"""Lot O — mouvement croisant pris en embuscade (NBL-D214 à NBL-D216).

Après M, un trajet croisé (NBL-D208) levait encore `interaction_en_trajet_hors_tranche` quand un des mouvements qui le
croisent subissait lui-même une embuscade. Un mouvement croisant ne fait que passer (NBL-D208) : son embuscade se
calcule sans le trajet croisé, et R02 § VII.1.5 p. 40 donne à chaque flotte prise en embuscade ses propres dégâts
(« chacune se prendra les dégâts »). L'embuscade par plusieurs flottes lève toujours : aucun calcul existant ne la
traitait (`embuscade_multiple_ou_neutre_hors_tranche`, NBL-D215) ; depuis le lot Q, bloc D (NBL-D243), elle se
résout comme un tir concentré, et ses contrôles de reprise sont faits par `_valid_result_routes`.
"""

from dataclasses import replace
import unittest

from nebula import _checkpoint
from nebula import coloniser as engine
from nebula.coloniser import Fleet, RouteOrder, Action, UnsupportedScenario
import parite_fuzz
from parite_fuzz import before_o
from test_ambush_turn import ROUTE, STATE, run
from test_flottes_presentes import edit_frames, flatten
from test_research_turn import record
from test_trajets_lancables import resolve, restore_forged
import test_trajets_croises as k

PROFILES = {v.slice: v for v in vars(engine).values() if isinstance(v, engine.Profile)}
# FA (A) traverse N, où FB (B) est en guerre ; FV (B) traverse N en sens inverse, où FG (A) est en guerre.
CROSS = RouteOrder("croiser", "B", Action.ROUTE, "FV", path=("N", "A0"))
GUARD = Fleet("FG", "A", "N", 4, 0, 0, False)
VOYAGER = Fleet("FV", "B", "B0", 12, 0, 0)
BOTH = replace(STATE, fleets=STATE.fleets + (GUARD, VOYAGER))


def routes_valid(state, orders, result):
    """Lot Q, bloc D : le contrôle des trajets croisés délègue les embuscades à `_valid_result_routes`."""
    return (_checkpoint._valid_crossed_routes(state, orders, result)
            and _checkpoint._valid_result_routes(state, orders, result))


def ambush_events(result, subject):
    return [e for e in result.events if e.subject == subject]


class CrossingMoverAmbushTests(unittest.TestCase):
    """NBL-D214 : chaque trajet pris en embuscade se résout comme seul."""

    def test_both_ambushed_routes_equal_each_route_alone(self):
        with before_o(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(ROUTE, CROSS, state=BOTH)
        both = run(ROUTE, CROSS, state=BOTH)
        alone_a = run(ROUTE, state=replace(BOTH, fleets=tuple(f for f in BOTH.fleets if f.id != "FV")))
        alone_b = run(CROSS, state=replace(BOTH, fleets=tuple(f for f in BOTH.fleets if f.id != "FA")))
        for ident, alone in (("FA", alone_a), ("FV", alone_b)):
            with self.subTest(ident):
                self.assertIn("embuscade", [e.kind for e in ambush_events(both, ident)])
                self.assertEqual(ambush_events(both, ident), ambush_events(alone, ident))
                self.assertEqual(record(both.final.fleets, ident), record(alone.final.fleets, ident))
        self.assertTrue(routes_valid(BOTH, (ROUTE, CROSS), both))

    def test_multiple_authors_now_resolve(self):
        cases = {
            # Deux flottes de A en guerre sur N : embuscade multiple, tir concentré depuis NBL-D243.
            "embuscade_multiple": replace(BOTH, fleets=BOTH.fleets + (Fleet("FH", "A", "N", 1, 0, 0, False),)),
            # Une flotte en guerre d'un tiers C (joueur ajouté) sur N : chaque trajet a deux auteures possibles.
            "flotte_tierce_en_guerre": replace(BOTH, players=BOTH.players + (replace(BOTH.players[1], id="C"),),
                                               fleets=BOTH.fleets + (Fleet("FH", "C", "N", 1, 0, 0, False),)),
        }
        for name, state in cases.items():
            with self.subTest(name):
                result = run(ROUTE, CROSS, state=state)
                authors = {e.target for e in result.events if e.subject == "FA" and e.kind.endswith("_embuscade")}
                self.assertLessEqual(authors, {"FB", "FH"})
                self.assertTrue(routes_valid(state, (ROUTE, CROSS), result))

    def test_route_emptied_by_fire_with_ambushed_crossing_mover_restores(self):
        """Lot P : FA, vidé par le tir de FS (poids 14), ne traverse rien ; FV, qui le croise, est pris en embuscade
        par FG sur N. La reprise exacte est acceptée, une contrefaçon de l'embuscade de FV est refusée."""
        shooter = Fleet("FS", "B", "A0", 20, 0, 0, False)
        state = replace(BOTH, fleets=tuple(replace(f, vc=1, vt=0, cargo_mp=0) if f.id == "FA" else f
                                           for f in BOTH.fleets) + (shooter,))
        fire = engine.Order("tir", "B", Action.FIRE, "FS", "FA")
        orders = (ROUTE, CROSS, fire)
        result = run(*orders, state=state)
        self.assertIn(("perte_vc_combat", "FA", "FS", 1),
                      [(e.kind, e.subject, e.target, e.amount) for e in result.events])
        self.assertEqual([(e.kind, e.target) for e in ambush_events(result, "FV")],
                         [("saut_trajet", "N"), ("embuscade", "N"), ("perte_vc_embuscade", "FG"),
                          ("saut_trajet", "A0")])
        self.assertTrue(routes_valid(state, orders, result))
        lots = (("A", (ROUTE,)), ("B", (CROSS, fire)))
        self.assertIsNone(restore_forged(1, state, lots, lambda r: r))
        forged = k.edit_events(lambda e: replace(e, target="FS")
                               if e.kind == "perte_vc_embuscade" and e.subject == "FV" else e)
        self.assertFalse(routes_valid(state, orders, forged(result)))
        self.assertEqual(restore_forged(1, state, lots, flatten(forged)), "point_de_reprise_incoherent")

    def test_checkpoint_refuses_forged_crossing_mover_ambush(self):
        legit = run(ROUTE, CROSS, state=BOTH)
        orders = (ROUTE, CROSS)

        def events(change):
            out = []
            for e in legit.events:
                e = change(e) if e.subject == "FV" else e
                if e is not None:
                    out.extend(e if isinstance(e, tuple) else (e,))
            return replace(legit, events=tuple(out))
        forges = {
            "auteure_changee": events(lambda e: replace(e, target="FB") if e.kind.startswith("perte_") else e),
            "embuscade_retiree": events(lambda e: None if e.kind == "embuscade" else e),
            "embuscade_deplacee": events(lambda e: replace(e, target="A0") if e.kind == "embuscade" else e),
            "perte_negative": events(lambda e: replace(e, amount=-1) if e.kind == "perte_vc_embuscade" else e),
            "auteure_en_paix": edit_frames(lambda f: replace(f, peaceful=True) if f.id == "FG" else f)(legit),
            "seconde_flotte_en_guerre": replace(legit, phases=tuple(replace(p, fleets=tuple(sorted(
                p.fleets + (Fleet("FZ", "A", "N", 1, 0, 0, False),), key=lambda f: f.id))) for p in legit.phases)),
        }
        for name, forged in forges.items():
            with self.subTest(name):
                self.assertFalse(routes_valid(BOTH, orders, forged))


class GalaxyTests(unittest.TestCase):
    """Tour d'une galaxie de `parite_fuzz` : départ d'un monde croisé, pris en embuscade et vidé (NBL-D167)."""

    def test_galaxy_resolves_restores_and_refuses_forgeries(self):
        seed, state, lots = next(parite_fuzz.l_cases(PROFILES["mines-population-locale/1"], (102,),
                                                     played=parite_fuzz.o_rule_played))
        result, refusal = resolve(state, lots, seed)
        self.assertIsNone(refusal)
        with before_o():
            self.assertEqual(resolve(state, lots, seed)[1], "interaction_en_trajet_hors_tranche")
        self.assertEqual([(e.kind, e.target) for e in result.events if e.subject == "F0" and e.phase == "14"],
                         [("saut_trajet", "W0"), ("embuscade", "W0"), ("perte_vc_embuscade", "F2"),
                          ("perte_vt_embuscade", "F2"), ("perte_mp_embuscade", "F2")])
        self.assertIsNone(restore_forged(seed, state, lots, lambda r: r))

        def on(kind, change):
            return k.edit_events(lambda e: change(e) if e.kind == kind and e.subject == "F0" else e)
        forges = {
            "auteure_changee": on("perte_vc_embuscade", lambda e: replace(e, target="F1")),
            "embuscade_retiree": on("embuscade", lambda e: None),
            "perte_negative": on("perte_vt_embuscade", lambda e: replace(e, amount=-1)),
            "auteure_en_paix": edit_frames(lambda f: replace(f, peaceful=True) if f.id == "F2" else f),
            "seconde_flotte_en_guerre": lambda r: replace(r, phases=tuple(replace(p, fleets=tuple(sorted(
                p.fleets + (Fleet("FZ", "A", "W0", 1, 0, 0, False),), key=lambda f: f.id))) for p in r.phases)),
            "trajet_poursuivi": k.move_fleet("F0", "W4"),
        }
        for name, forge in forges.items():
            with self.subTest(name):
                self.assertEqual(restore_forged(seed, state, lots, flatten(forge)), "point_de_reprise_incoherent")


class CompareTests(unittest.TestCase):
    def test_only_o(self):
        ref = {"p": [[[4, "ordres", "interaction_en_trajet_hors_tranche"]],
                     [[4, "ordres", "surpopulation_a_l_arrivee"]]]}
        cand = {"p": [[[4, "resolu", "x"], [5, "resolu", "y"]], [[4, "resolu", "x"]]]}
        counts, broken = parite_fuzz.compare_traces(ref, cand, only={"o"})
        self.assertEqual((counts["refus_o_resolus"], broken), (1, [("p", 1, "autre_refus_change")]))


if __name__ == "__main__":
    unittest.main()
