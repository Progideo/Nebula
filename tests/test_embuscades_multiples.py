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

from nebula import coloniser as engine
from nebula.coloniser import Fleet, RouteOrder, Action
from test_ambush_turn import ROUTE, STATE, run
from test_research_turn import record
from test_trajets_lancables import restore_forged
from parties import avec

PROFILES = {v.slice: v for v in vars(engine).values() if isinstance(v, engine.Profile)}
# FA (A) traverse N, où FB (B) est en guerre ; FV (B) traverse N en sens inverse, où FG (A) est en guerre.
CROSS = RouteOrder("croiser", "B", Action.ROUTE, "FV", path=("N", "A0"))
GUARD = Fleet("FG", "A", "N", 4, 0, 0, False)
VOYAGER = Fleet("FV", "B", "B0", 12, 0, 0)
BOTH = avec(STATE, fleets=STATE.fleets + (GUARD, VOYAGER))


def ambush_events(result, subject):
    return [e for e in result.events if e.subject == subject]


class CrossingMoverAmbushTests(unittest.TestCase):
    """NBL-D214 : chaque trajet pris en embuscade se résout comme seul."""

    def test_both_ambushed_routes_equal_each_route_alone(self):
        both = run(ROUTE, CROSS, state=BOTH)
        alone_a = run(ROUTE, state=avec(BOTH, fleets=tuple(f for f in BOTH.fleets if f.id != "FV")))
        alone_b = run(CROSS, state=avec(BOTH, fleets=tuple(f for f in BOTH.fleets if f.id != "FA")))
        for ident, alone in (("FA", alone_a), ("FV", alone_b)):
            with self.subTest(ident):
                self.assertIn("embuscade", [e.kind for e in ambush_events(both, ident)])
                self.assertEqual(ambush_events(both, ident), ambush_events(alone, ident))
                self.assertEqual(record(both.final.fleets, ident), record(alone.final.fleets, ident))

    def test_multiple_authors_now_resolve(self):
        cases = {
            # Deux flottes de A en guerre sur N : embuscade multiple, tir concentré depuis NBL-D243.
            "embuscade_multiple": avec(BOTH, fleets=BOTH.fleets + (Fleet("FH", "A", "N", 1, 0, 0, False),)),
            # Une flotte en guerre d'un tiers C (joueur ajouté) sur N : chaque trajet a deux auteures possibles.
            "flotte_tierce_en_guerre": avec(BOTH, players=BOTH.players + (replace(BOTH.players[1], id="C"),),
                                               fleets=BOTH.fleets + (Fleet("FH", "C", "N", 1, 0, 0, False),)),
        }
        for name, state in cases.items():
            with self.subTest(name):
                result = run(ROUTE, CROSS, state=state)
                authors = {e.target for e in result.events if e.subject == "FA" and e.kind.endswith("_embuscade")}
                self.assertLessEqual(authors, {"FB", "FH"})

    def test_route_emptied_by_fire_with_ambushed_crossing_mover_restores(self):
        """Lot P : FA, vidé par le tir de FS (poids 14), ne traverse rien ; FV, qui le croise, est pris en embuscade
        par FG sur N. La reprise exacte est acceptée, une contrefaçon de l'embuscade de FV est refusée."""
        shooter = Fleet("FS", "B", "A0", 20, 0, 0, False)
        state = avec(BOTH, fleets=tuple(replace(f, vc=1, vt=0, cargo_mp=0) if f.id == "FA" else f
                                           for f in BOTH.fleets) + (shooter,))
        fire = engine.Order("tir", "B", Action.FIRE, "FS", "FA")
        orders = (ROUTE, CROSS, fire)
        result = run(*orders, state=state)
        self.assertIn(("perte_vc_combat", "FA", "FS", 1),
                      [(e.kind, e.subject, e.target, e.amount) for e in result.events])
        self.assertEqual([(e.kind, e.target) for e in ambush_events(result, "FV")],
                         [("saut_trajet", "N"), ("embuscade", "N"), ("perte_vc_embuscade", "FG"),
                          ("saut_trajet", "A0")])
        lots = (("A", (ROUTE,)), ("B", (CROSS, fire)))
        self.assertIsNone(restore_forged(1, state, lots, lambda r: r))


if __name__ == "__main__":
    unittest.main()
