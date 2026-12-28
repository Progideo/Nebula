"""Une mise en valeur avance la prochaine mine d'un monde (NBL-D08, NBL-D09, NBL-D31, NBL-D35, NBL-D37, NBL-D41 à
NBL-D44).

R02 § VI.6.2 pp. 33–35 (trois tours d'avance par VC CM, exemple M_55 de capacité nulle), § III.1.6 p. 7 (sept tours
de possession, plafond 10) ; NBL-D08, NBL-D09, NBL-D31, NBL-D35, NBL-D37, NBL-D41 à NBL-D44.
"""

from dataclasses import replace
import json
import unittest

from nebula.partie.checkpoint_format import encode_record, read_value
from nebula.regles.exploration import ExplorerLedgerEntry, MevaMinesLedger, StartPotential
from nebula.regles.mining import MevaMineResult, settle_meva_mine
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.result import following_snapshot
from nebula.regles.state import Fleet, FrozenOrders, MiningWorld, ObservationResearchPlayer, Snapshot, World
from tests.aides.parties import avec, etat, resoudre


def world(ident, links, owner=None, *, population=10, cap=10, industries=0, mp=0, mining=0):
    return World(ident, links, (1, 2), owner, population, cap, industries, mp, mining, 0)


def mine(ident, links, owner, *, capacity, turns, population=10, cap=10):
    return MiningWorld(ident, links, (1, 2), owner, population, cap, 0, 0, capacity, 0, possession_turns=turns)


# A et C sont Explorateurs, B (Maxtor) est Empereur. M1 est une mine de B
# possédée depuis 5 tours, de capacité 2. W1 est un monde neutre de capacité 2.
# A0, départ de A, a une capacité nulle.
WORLDS = (
    world("A0", ("M1", "W1"), "A"),
    world("B0", ("M1", "W1"), "B", industries=2, mp=5),
    mine("M1", ("A0", "B0", "W1"), "B", capacity=2, turns=5),
    world("W1", ("A0", "B0", "M1"), population=10, cap=20, mining=2),
)
IDS = ("A0", "B0", "M1", "W1")
LEDGER = MevaMinesLedger(
    (ExplorerLedgerEntry("A", IDS, ("A0", "M1", "W1")), ExplorerLedgerEntry("C", IDS, ("M1", "W1"))),
    tuple((ident, 0) for ident in IDS),
    (StartPotential("A0", "A", 0), StartPotential("B0", "B", 0)),
)
STATE = etat(
    "mines", 4, "t09z-e", COMPLETE_PROFILE, 20,
    (ObservationResearchPlayer("A", "explorateur", 1, 1, 3, 1), ObservationResearchPlayer("B", "empereur", 0, 1, 3, 1),
     ObservationResearchPlayer("C", "explorateur", 1, 1, 3, 1)),
    WORLDS,
    (Fleet("FA", "A", "M1", 4, 0, 0), Fleet("FH", "A", "A0", 2, 0, 0), Fleet("FW", "A", "W1", 2, 0, 0),
     Fleet("FC", "C", "M1", 2, 0, 0)),
    exploration=LEDGER,
)
EFFECT = ("mines", 4, "12", "effets-meva/1", "M1", 0)


def meva(ident, player, fleet, vc, effect="CM"):
    return Order(ident, player, Action.MEVA, fleet, effect, vc)


def emigrate(ident, amount=2):
    return Order(ident, "B", Action.EMIGRATE, "B0", "W1", amount)


def finish(*orders, state=STATE, draws=None):
    draws = {} if draws is None else draws

    def source(key, bound):
        if key not in draws and key[2:4] == ("mise_au_point", "croissance"):
            return bound - 1  # Croissance ordinaire des mondes témoins : aucune population de plus.
        return draws[key]
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), source)


def following(result, state):
    return following_snapshot(state, result, f"t09z-e-{state.turn + 1}")


def run(turns, first_orders=(), state=STATE, draws=None):
    """Joue un tour avec `first_orders`, puis `turns − 1` tours sans ordre."""
    results = [finish(*first_orders, state=state, draws=draws)]
    for _ in range(turns - 1):
        state = following(results[-1], state)
        results.append(finish(state=state))
    return results


def final_world(result, ident):
    return next(w for w in result.final.worlds if w.id == ident)


def mining_of(result):
    return result.exploration.mining


def motives(result, player):
    return dict(result.score(player).motives)


def with_mine(**changes):
    worlds = tuple(replace(w, **changes) if w.id == "M1" else w for w in WORLDS)
    return avec(STATE, worlds=worlds)


class MiningMevaTurnTests(unittest.TestCase):
    def test_d37_example_crosses_seven_and_next_increase_is_at_fourteen(self):
        # Possédé depuis 5 tours, capacité 2, 1 VC CM : le compteur passe de 5 à 8 par la MEVA,
        # puis la mise au point compte le tour (9). La capacité passe à 3 dès ce tour.
        results = run(6, (meva("m", "A", "FA", 1),))
        first = results[0]
        m1 = final_world(first, "M1")
        self.assertEqual((m1.mining_capacity, m1.possession_turns, m1.mp), (3, 6, 3))
        self.assertEqual(mining_of(first), (("M1", "B", 3),))
        self.assertIn(("augmentation_capacite_miniere", "M1", "B", 1),
                      [(e.kind, e.subject, e.player, e.amount) for e in first.events])
        self.assertEqual(motives(first, "A")["mises_en_valeur"], 20)
        self.assertEqual(dict(first.exploration.counts)["M1"], 1)
        # Compteurs effectifs 10 à 13 : capacité 3. Au cinquième tour suivant, 14 : capacité 4.
        self.assertEqual([final_world(r, "M1").mining_capacity for r in results], [3, 3, 3, 3, 3, 4])
        self.assertEqual([final_world(r, "M1").possession_turns for r in results], [6, 7, 8, 9, 10, 11])
        self.assertTrue(all(mining_of(r) == (("M1", "B", 3),) for r in results))
        # Sans MEVA, la hausse historique a lieu au septième tour (tour suivant ici).
        plain = run(2)
        self.assertEqual([final_world(r, "M1").mining_capacity for r in plain], [2, 3])
        self.assertEqual(mining_of(plain[0]), ())

    def test_several_vc_can_cross_two_multiples(self):
        # 4 VC : 5 + 12 = 17, puis 18 à la mise au point. Les paliers 7 et 14 sont franchis.
        result = finish(meva("m", "A", "FA", 4))
        self.assertEqual(final_world(result, "M1").mining_capacity, 4)
        self.assertEqual(final_world(result, "M1").mp, 4)
        self.assertEqual(mining_of(result), (("M1", "B", 12),))
        self.assertEqual(motives(result, "A")["mises_en_valeur"], 80)
        self.assertIn(("augmentation_capacite_miniere", 2),
                      [(e.kind, e.amount) for e in result.events if e.subject == "M1"])

    def test_capacity_is_capped_at_ten(self):
        state = with_mine(mining_capacity=9)
        result = finish(meva("m", "A", "FA", 3), state=state)
        self.assertEqual(final_world(result, "M1").mining_capacity, 10)
        later = run(8, (meva("m", "A", "FA", 3),), state=state)
        self.assertTrue(all(final_world(r, "M1").mining_capacity == 10 for r in later))
        # L'avance reste au registre à la capacité 10, sans effet tant que NBL-D38 n'est pas pris en charge.
        self.assertTrue(all(mining_of(r) == (("M1", "B", 9),) for r in later))

    def test_d44_on_a_zero_capacity_world_follows_m55(self):
        # W1 de capacité nulle : le compteur est l'avance seule (M_55), sans le 1 de NBL-D09.
        state = avec(STATE, worlds=tuple(replace(w, mining_capacity=0) if w.id == "W1" else w for w in WORLDS))
        one = finish(emigrate("e"), meva("w", "A", "FW", 1), state=state)
        self.assertEqual((type(final_world(one, "W1")), mining_of(one)), (World, (("W1", "B", 3),)))
        two = finish(emigrate("e"), meva("w", "A", "FW", 2), state=state)
        self.assertEqual(mining_of(two), (("W1", "B", 6),))
        opened = finish(state=following(two, state))
        w1 = final_world(opened, "W1")
        self.assertEqual((type(w1), w1.mining_capacity, w1.possession_turns), (MiningWorld, 1, 0))

    def test_d35_mixed_effects_are_drawn_among_the_sacrificed_vc(self):
        state = replace(STATE, exploration=replace(LEDGER, counts=(("A0", 0), ("B0", 0), ("M1", 6), ("W1", 0))))
        orders = (meva("cm", "A", "FA", 2), meva("p", "A", "FA", 1, "P"))
        growth = ("mines", 4, "mise_au_point", "croissance_meva", "M1", 0)
        # Tirages 0 puis 0 : deux effets CM parmi les 3 VC engagés pour 2 places.
        both = finish(*orders, state=state, draws={EFFECT: 0, EFFECT[:-1] + (1,): 0})
        self.assertEqual(mining_of(both), (("M1", "B", 6),))
        self.assertEqual((final_world(both, "M1").cap, both.exploration.growth), (10, ()))
        self.assertEqual(final_world(both, "M1").mining_capacity, 3)
        # Tirage 2 : un effet P, puis il ne reste que du CM.
        mixed = finish(*orders, state=state, draws={EFFECT: 2, growth: 39})
        self.assertEqual(mining_of(mixed), (("M1", "B", 3),))
        self.assertEqual((final_world(mixed, "M1").cap, mixed.exploration.growth), (15, (("M1", 1),)))
        for result in (both, mixed):
            self.assertEqual(motives(result, "A")["mises_en_valeur"], 40)
            self.assertEqual(next(f for f in result.final.fleets if f.id == "FA").vc, 1)
            self.assertEqual(dict(result.exploration.counts)["M1"], 8)

    def test_replay_and_input_order_give_the_same_result(self):
        orders = (meva("a", "A", "FA", 2), meva("c", "C", "FC", 1), meva("h", "A", "FH", 1))
        state = replace(STATE, exploration=replace(LEDGER, counts=(("A0", 0), ("B0", 0), ("M1", 6), ("W1", 0))))
        draws = {EFFECT: 1, EFFECT[:-1] + (1,): 0}
        self.assertEqual(finish(*orders, state=state, draws=draws), finish(*orders, state=state, draws=draws))
        self.assertEqual(finish(*orders, state=state, draws=draws),
                         finish(*reversed(orders), state=state, draws=draws))


class SettleMevaMineTests(unittest.TestCase):
    def test_pure_counter_rules(self):
        self.assertEqual(settle_meva_mine(2, 5, 0, 3, 10), MevaMineResult(3, 6, 3, 3))
        self.assertEqual(settle_meva_mine(3, 6, 3, 3, 10), MevaMineResult(3, 7, 3, 3))
        self.assertEqual(settle_meva_mine(3, 10, 3, 3, 2), MevaMineResult(4, 11, 3, 2))
        self.assertEqual(settle_meva_mine(0, None, 0, 3, 10), MevaMineResult(0, None, 3, 0))
        self.assertEqual(settle_meva_mine(0, None, 6, 6, 10), MevaMineResult(1, 0, 7, 1))
        self.assertEqual(settle_meva_mine(0, None, 0, 15, 10), MevaMineResult(2, 0, 15, 2))
        for args in ((2, None, 0, 3, 1), (0, 3, 0, 3, 1), (0, None, 7, 7, 1), (2, 5, 3, 0, 1),
                     (2, 5, 0, 0, 1), (11, 5, 0, 3, 1), (2, 5, 0, 3, -1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                settle_meva_mine(*args)


class MevaMinesLedgerTests(unittest.TestCase):

    def test_checkpoint_round_trip_and_old_ledgers(self):
        result = finish(meva("m", "A", "FA", 1), meva("h", "A", "FH", 1))
        state = following(result, STATE)
        for value, kind in ((result, type(result)), (state, Snapshot)):
            payload = json.loads(json.dumps(value, default=encode_record))
            decoded = read_value(kind, payload)
            self.assertEqual(decoded, value)
            self.assertIs(type(decoded.exploration), MevaMinesLedger)
        for ledger in (MevaMinesLedger(LEDGER.explorers, LEDGER.counts, LEDGER.starts, (("M1", 1),)),
                       MevaMinesLedger(LEDGER.explorers, LEDGER.counts, LEDGER.starts)):
            with self.subTest(kind=type(ledger).__name__):
                old = replace(STATE, exploration=ledger)
                decoded = read_value(Snapshot, json.loads(json.dumps(old, default=encode_record)))
                self.assertIs(type(decoded.exploration), type(ledger))
                self.assertEqual(decoded, old)


if __name__ == "__main__":
    unittest.main()
