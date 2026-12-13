"""T09z-e : effet capacité minière de la MEVA (profil `explorateur-meva-mines/1`).

R02 § VI.6.2 pp. 33–35 (trois tours d'avance par VC CM, exemple M_55
de capacité nulle), § III.1.6 p. 7 (sept tours de possession, plafond
10) ; NBL-D08, D09, D31, D35, D37, D41 à D44.
"""

from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from nebula import _checkpoint, coloniser
from nebula.coloniser import (
    EXPLORER_DISCOVERY_PROFILE, EXPLORER_MEVA_MINES_PROFILE, EXPLORER_MEVA_PROFILE, Action, CombatPlayer, Fleet,
    FrozenOrders, InvalidTurn, MiningWorld, Order, Snapshot, UnsupportedScenario, World, action_supported,
    capture_supported, concentrated_fire_supported, explorer_discovery_supported, explorer_meva_mines_supported,
    explorer_meva_supported, industry_supported, local_mining_workforce_supported, logistics_supported,
    mining_conventions_supported, mining_supported, mining_workforce_supported, population_supported, resolve_turn,
    world_naming_supported,
)
from nebula.exploration import (
    ExplorationLedger, ExplorerLedgerEntry, MevaLedger, MevaMinesLedger, StartPotential, check_ledger,
)
from nebula.knowledge import ActiveMevaMineDetails, Knowledge, MevaWorldDetails, OwnFleet, WorldIntel, preview, project_report
from nebula.mining import MevaMineResult, settle_meva_mine
from nebula.publication import PublishedReport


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
STATE = Snapshot(
    "mines", 4, "t09z-e", EXPLORER_MEVA_MINES_PROFILE, 20,
    (CombatPlayer("A", "explorateur", 1, 1, 3, 1), CombatPlayer("B", "empereur", 0, 1, 3, 1),
     CombatPlayer("C", "explorateur", 1, 1, 3, 1)),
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
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), source)


def following(result, state):
    return replace(state, turn=state.turn + 1, revision=f"t09z-e-{state.turn + 1}",
                   worlds=result.final.worlds, fleets=result.final.fleets, exploration=result.exploration,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players))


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
    return replace(STATE, worlds=worlds)


class ProfileTests(unittest.TestCase):
    def test_profile_extends_meva_without_enabling_other_mechanics(self):
        profile = EXPLORER_MEVA_MINES_PROFILE
        self.assertEqual(profile.slice, "explorateur-meva-mines/1")
        self.assertTrue(explorer_meva_mines_supported(profile))
        self.assertTrue(explorer_meva_supported(profile))
        self.assertTrue(explorer_discovery_supported(profile))
        self.assertTrue(mining_supported(profile))
        self.assertTrue(action_supported(profile, Action.MEVA))
        # La chaîne `mining_conventions_supported` activerait capture, industries, logistique, etc.
        for supported in (mining_conventions_supported, concentrated_fire_supported, capture_supported,
                          population_supported, industry_supported, logistics_supported):
            with self.subTest(function=supported.__name__):
                self.assertFalse(supported(profile))
        for other in (EXPLORER_MEVA_PROFILE, EXPLORER_DISCOVERY_PROFILE):
            with self.subTest(profile=other):
                self.assertFalse(explorer_meva_mines_supported(other))
                self.assertFalse(mining_supported(other))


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
        # L'avance reste au registre à la capacité 10, sans effet tant que D38 n'est pas pris en charge.
        self.assertTrue(all(mining_of(r) == (("M1", "B", 9),) for r in later))

    def test_r02_m55_zero_capacity_counter_starts_with_the_meva(self):
        # R02 : « Miranda:0:3 » après 1 VC, puis la capacité passe à +1 après encore 4 tours.
        results = run(6, (meva("m", "A", "FH", 1),))
        self.assertEqual([mining_of(r) for r in results[:4]],
                         [(("A0", "A", advance),) for advance in (3, 4, 5, 6)])
        for result in results[:4]:
            a0 = final_world(result, "A0")
            self.assertIs(type(a0), World)
            self.assertEqual((a0.mining_capacity, a0.mp), (0, 0))
        opened = final_world(results[4], "A0")
        # La mine s'ouvre avec un compteur de possession 0 et une avance 7 : le compteur reste continu.
        self.assertIs(type(opened), MiningWorld)
        self.assertEqual((opened.mining_capacity, opened.possession_turns, opened.mp), (1, 0, 1))
        self.assertEqual(mining_of(results[4]), (("A0", "A", 7),))
        self.assertIn(("augmentation_capacite_miniere", "A0", 1),
                      [(e.kind, e.subject, e.amount) for e in results[4].events])
        after = final_world(results[5], "A0")
        self.assertEqual((after.mining_capacity, after.possession_turns, after.mp), (1, 1, 2))

    def test_zero_capacity_new_cm_effect_adds_to_the_running_counter(self):
        results = run(2, (meva("m", "A", "FH", 1),))
        state = following(results[-1], STATE)
        # Compteur 4 à l'ouverture, +1 pour le tour, +3 pour le VC : 8, la mine s'ouvre.
        result = finish(meva("n", "A", "FH", 1), state=state)
        self.assertEqual(final_world(result, "A0").mining_capacity, 1)
        self.assertEqual(mining_of(result), (("A0", "A", 8),))

    def test_d41_cm_on_a_neutral_world_is_lost_but_counted(self):
        result = finish(meva("w", "A", "FW", 1))
        w1 = final_world(result, "W1")
        self.assertEqual((w1.owner, w1.mining_capacity, type(w1)), (None, 2, World))
        self.assertEqual(mining_of(result), ())
        self.assertEqual(motives(result, "A")["mises_en_valeur"], 20)
        self.assertEqual(dict(result.exploration.counts)["W1"], 1)
        # Maxtor prend W1 par émigration au tour suivant : son compteur part de 1 (D09).
        state = following(result, STATE)
        taken = finish(emigrate("e"), state=state)
        w1 = final_world(taken, "W1")
        self.assertEqual((w1.owner, w1.possession_turns, w1.mining_capacity, w1.mp), ("B", 1, 2, 0))
        self.assertEqual(mining_of(taken), ())
        then = finish(state=following(taken, state))
        self.assertEqual((final_world(then, "W1").possession_turns, final_world(then, "W1").mp), (2, 2))

    def test_d44_on_a_zero_capacity_world_follows_m55(self):
        # W1 de capacité nulle : le compteur est l'avance seule (M_55), sans le 1 de D09.
        state = replace(STATE, worlds=tuple(replace(w, mining_capacity=0) if w.id == "W1" else w for w in WORLDS))
        one = finish(emigrate("e"), meva("w", "A", "FW", 1), state=state)
        self.assertEqual((type(final_world(one, "W1")), mining_of(one)), (World, (("W1", "B", 3),)))
        two = finish(emigrate("e"), meva("w", "A", "FW", 2), state=state)
        self.assertEqual(mining_of(two), (("W1", "B", 6),))
        opened = finish(state=following(two, state))
        w1 = final_world(opened, "W1")
        self.assertEqual((type(w1), w1.mining_capacity, w1.possession_turns), (MiningWorld, 1, 0))

    def test_published_owner_mine_details_survive_the_checkpoint(self):
        from nebula.publication import PublishedReport
        result = finish(meva("m", "A", "FA", 1))
        prior = Knowledge(STATE.game, "B", 3, 3, (WorldIntel("M1", 3, ("A0", "B0", "W1")),), ())
        report = PublishedReport._from_candidate(project_report(result, prior))
        self.assertTrue(any(isinstance(w.details, ActiveMevaMineDetails) for w in report.knowledge.worlds))
        payload = json.loads(json.dumps(report, default=_checkpoint._encode_extra))
        self.assertEqual(_checkpoint._decode(PublishedReport, payload), report)

    def test_d44_cm_on_a_world_taken_at_weight_five_profits_the_taker(self):
        # B prend W1 (capacité 2) au poids 5 ; A y sacrifie 1 VC CM au poids 12.
        # D09 : compteur 1 sans extraction ; D44 : + 3 pour B, soit 4.
        one = finish(emigrate("e"), meva("w", "A", "FW", 1))
        w1 = final_world(one, "W1")
        self.assertEqual((w1.owner, w1.possession_turns, w1.mining_capacity, w1.mp), ("B", 1, 2, 0))
        self.assertEqual(mining_of(one), (("W1", "B", 3),))
        # Avec 2 VC : 1 + 6 = 7, la capacité passe à 3 dès ce tour (D37), toujours sans extraction.
        two = finish(emigrate("e"), meva("w", "A", "FW", 2))
        w1 = final_world(two, "W1")
        self.assertEqual((w1.possession_turns, w1.mining_capacity, w1.mp), (1, 3, 0))
        self.assertEqual(mining_of(two), (("W1", "B", 6),))
        # Tour suivant : compteur 8, extraction ordinaire de la nouvelle capacité.
        then = finish(state=following(two, STATE))
        w1 = final_world(then, "W1")
        self.assertEqual((w1.possession_turns, w1.mining_capacity, w1.mp), (2, 3, 3))
        # L'effet population sur ce monde reste possible au même tour.
        result = finish(emigrate("e"), meva("w", "A", "FW", 1, "P"),
                        draws={("mines", 4, "mise_au_point", "croissance_meva", "W1", 0): 0})
        self.assertEqual(final_world(result, "W1").owner, "B")

    def test_d42_owner_change_erases_the_advance(self):
        """Un changement de propriétaire efface l'avance (NBL-D42).

        La prise D42/D09 d'un monde possédé n'est pas atteignable dans ce profil :
        ni posture de guerre, ni cadeau, et l'émigration ne prend que des mondes
        neutres. La recette force seulement le changement de propriétaire à
        l'étape de capture. Le monde n'est pas marqué comme pris au tour, donc le
        compteur de 1 fixé par D09 n'est pas vérifié ici.
        """
        state = with_mine(possession_turns=3)
        first = finish(meva("m", "A", "FA", 2), state=state)
        m1 = final_world(first, "M1")
        # Exemple D42 : possession 3 et 2 VC CM, compteur 9 après la MEVA,
        # puis 10 avec la mise au point (possession 4 + avance 6) : capacité 3.
        self.assertEqual((m1.possession_turns, m1.mining_capacity, mining_of(first)), (4, 3, (("M1", "B", 6),)))
        # Sans changement de propriétaire, l'avance est conservée.
        self.assertEqual(mining_of(finish(state=following(first, state))), (("M1", "B", 6),))
        original = coloniser._neutralize_empty_fleets

        def m1_to_a(worlds, fleets, events, **kwargs):
            original(worlds, fleets, events, **kwargs)
            worlds["M1"] = coloniser._start_mine_possession(replace(worlds["M1"], owner="A"))

        with mock.patch.object(coloniser, "_neutralize_empty_fleets", m1_to_a):
            taken = finish(state=following(first, state))
        m1 = final_world(taken, "M1")
        self.assertEqual((m1.owner, m1.mining_capacity), ("A", 3))
        self.assertEqual(mining_of(taken), ())
        # À capacité nulle, le compteur disparaît aussi quand A0 passe de A à B.
        zero = finish(meva("m", "A", "FH", 1))
        self.assertEqual(mining_of(zero), (("A0", "A", 3),))

        def a0_to_b(worlds, fleets, events, **kwargs):
            original(worlds, fleets, events, **kwargs)
            worlds["A0"] = replace(worlds["A0"], owner="B")

        with mock.patch.object(coloniser, "_neutralize_empty_fleets", a0_to_b):
            lost = finish(state=following(zero, STATE))
        a0 = final_world(lost, "A0")
        self.assertEqual((a0.owner, a0.mining_capacity, mining_of(lost)), ("B", 0, ()))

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

    def test_cm_is_accepted_here_and_still_refused_by_the_meva_profile(self):
        old_worlds = tuple(w for w in WORLDS if w.id != "M1") + (world("M1", ("A0", "B0", "W1"), "B"),)
        old = replace(STATE, profile=EXPLORER_MEVA_PROFILE, worlds=old_worlds,
                      exploration=MevaLedger(LEDGER.explorers, LEDGER.counts, LEDGER.starts))
        with self.assertRaisesRegex(UnsupportedScenario, "meva_capacite_miniere_hors_tranche"):
            finish(meva("m", "A", "FA", 1), state=old)
        # L'ancien profil refuse toujours une mine possédée.
        with self.assertRaisesRegex(UnsupportedScenario, "extraction_et_compteurs_monde_minier_deja_possede"):
            finish(state=replace(old, worlds=WORLDS))
        view = Knowledge(STATE.game, "A", 3, 3, (WorldIntel("M1", 3, ("A0",)),), (OwnFleet("FA", "M1", 4, 0, 0),))
        self.assertEqual(preview(view, EXPLORER_MEVA_MINES_PROFILE, (meva("m", "A", "FA", 1),)).review.diagnostics, ())
        self.assertEqual([d.code for d in preview(view, EXPLORER_MEVA_PROFILE,
                                                  (meva("m", "A", "FA", 1),)).review.diagnostics],
                         ["meva_capacite_miniere_hors_tranche"])
        shown = preview(view, EXPLORER_MEVA_MINES_PROFILE, (meva("m", "A", "FA", 1),))
        self.assertEqual(shown.conditional[0].conditions, ("vc_disponibles_au_poids_12", "places_au_poids_12_a_verifier"))

    def test_public_report_keeps_the_indicator_and_hides_counters(self):
        result = finish(meva("m", "A", "FA", 1), meva("h", "A", "FH", 1))
        for player in ("A", "B", "C"):
            prior = Knowledge(STATE.game, player, 3, 3, (), ())
            report = PublishedReport._from_candidate(project_report(result, prior))
            with self.subTest(player=player):
                m1 = next(w for w in report.knowledge.worlds if w.id == "M1")
                # NBL-D13 : seul le propriétaire reçoit l'activité de sa mine (10 habitants, 0 industrie).
                self.assertIs(type(m1.details), ActiveMevaMineDetails if player == "B" else MevaWorldDetails)
                self.assertEqual((m1.details.mining_capacity, m1.details.meva_count), (3, 1))
                if player == "B":
                    self.assertEqual(m1.details.active, 0)
                payload = json.dumps(report, default=_checkpoint._encode_extra)
                for private in ('"mining":', '"possession_turns"', '"advance"', '"growth"'):
                    self.assertNotIn(private, payload)

    def test_replay_and_input_order_give_the_same_result(self):
        orders = (meva("a", "A", "FA", 2), meva("c", "C", "FC", 1), meva("h", "A", "FH", 1))
        state = replace(STATE, exploration=replace(LEDGER, counts=(("A0", 0), ("B0", 0), ("M1", 6), ("W1", 0))))
        draws = {EFFECT: 1, EFFECT[:-1] + (1,): 0}
        self.assertEqual(finish(*orders, state=state, draws=draws), finish(*orders, state=state, draws=draws))
        self.assertEqual(finish(*orders, state=state, draws=draws),
                         finish(*reversed(orders), state=state, draws=draws))


def with_worlds(**changes):
    return replace(STATE, worlds=tuple(replace(w, **changes[w.id]) if w.id in changes else w for w in WORLDS))


class LocalMiningWorkforceTests(unittest.TestCase):
    """NBL-D13 : main-d'œuvre locale des mines, comme `mines-population-locale/1`.

    Avant ce raccordement, les trois cas ci-dessous faisaient échouer tout le tour
    (`industrie_et_main_d_oeuvre_miniere_hors_tranche` ou `emigration_et_mine_hors_tranche`).
    """

    def test_profile_uses_d13_without_the_mining_workforce_chain(self):
        self.assertTrue(local_mining_workforce_supported(EXPLORER_MEVA_MINES_PROFILE))
        for supported in (mining_workforce_supported, world_naming_supported):
            with self.subTest(function=supported.__name__):
                self.assertFalse(supported(EXPLORER_MEVA_MINES_PROFILE))
        for other in (EXPLORER_MEVA_PROFILE, EXPLORER_DISCOVERY_PROFILE):
            with self.subTest(profile=other):
                self.assertFalse(local_mining_workforce_supported(other))

    def test_zero_capacity_world_opening_as_a_mine_keeps_one_free_worker(self):
        # A0 : 2 habitants, 2 industries, 5 MP. 3 VC CM : 9 + 1 = 10, la mine s'ouvre et extrait 1 MP.
        state = with_worlds(A0=dict(population=2, industries=2, mp=5))
        state = replace(state, fleets=tuple(replace(f, vc=3) if f.id == "FH" else f for f in state.fleets))
        result = finish(meva("h", "A", "FH", 3), state=state)
        a0 = final_world(result, "A0")
        self.assertIs(type(a0), MiningWorld)
        # Un habitant extrait, l'autre reste libre : une industrie active au tour suivant.
        self.assertEqual((a0.mining_capacity, a0.possession_turns, a0.population, a0.mp, a0.active),
                         (1, 0, 2, 6, 1))
        self.assertEqual(mining_of(result), (("A0", "A", 9),))
        # Le plafond publié au propriétaire borne le budget suivant, à l'aperçu comme au moteur.
        nxt = following(result, state)
        report = PublishedReport._from_candidate(
            project_report(result, Knowledge(STATE.game, "A", 3, 3, (), ()))).knowledge
        details = next(w for w in report.worlds if w.id == "A0").details
        self.assertEqual((type(details), details.active), (ActiveMevaMineDetails, 1))
        self.assertEqual(final_world(finish(Order("e", "A", Action.EMIGRATE, "A0", "W1", 1), state=nxt),
                                     "A0").population, 1)
        too_much = Order("e", "A", Action.EMIGRATE, "A0", "W1", 2)
        self.assertIn("budget_connu_insuffisant",
                      [d.code for d in preview(report, EXPLORER_MEVA_MINES_PROFILE, (too_much,)).review.diagnostics])
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            finish(too_much, state=nxt)

    def test_owned_mine_with_industries_and_few_inhabitants(self):
        # M1 : 3 habitants, 2 industries, capacité 2, sans ordre. 2 extraits, 1 libre.
        state = with_worlds(M1=dict(population=3, industries=2))
        result = finish(state=state)
        m1 = final_world(result, "M1")
        self.assertEqual((m1.population, m1.mp, m1.mining_capacity, m1.possession_turns, m1.active), (3, 2, 2, 6, 1))
        report = PublishedReport._from_candidate(
            project_report(result, Knowledge(STATE.game, "B", 3, 3, (), ()))).knowledge
        details = next(w for w in report.worlds if w.id == "M1").details
        self.assertEqual((type(details), details.active), (ActiveMevaMineDetails, 1))
        # Le tour suivant se résout depuis cet instantané (activité inférieure au minimum physique) :
        # septième tour de possession, capacité 3, les 3 habitants extraient.
        nxt = following(result, state)
        then = final_world(finish(state=nxt), "M1")
        self.assertEqual((then.mining_capacity, then.mp, then.active), (3, 5, 0))
        too_much = Order("e", "B", Action.EMIGRATE, "M1", "W1", 2)
        self.assertIn("budget_connu_insuffisant",
                      [d.code for d in preview(report, EXPLORER_MEVA_MINES_PROFILE, (too_much,)).review.diagnostics])
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            finish(too_much, state=nxt)

    def test_emigration_from_a_low_population_mine(self):
        # M1 : 3 habitants, 2 industries, 2 MP ; 2 partent vers W1. Le dernier habitant extrait 1 MP.
        state = with_worlds(M1=dict(population=3, industries=2, mp=2))
        result = finish(Order("e", "B", Action.EMIGRATE, "M1", "W1", 2), state=state)
        m1, w1 = final_world(result, "M1"), final_world(result, "W1")
        self.assertEqual((m1.population, m1.mp, m1.active), (1, 1, 0))
        # W1 neutre est pris par émigration : D09, compteur 1, sans extraction.
        self.assertEqual((w1.owner, w1.population, w1.possession_turns, w1.mp), ("B", 12, 1, 0))
        self.assertIn(("extraction_mp", "M1", 1), [(e.kind, e.subject, e.amount) for e in result.events])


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
    def test_ledger_is_required_and_checked(self):
        for ledger, error in (
            (MevaLedger(LEDGER.explorers, LEDGER.counts, LEDGER.starts), "registre_exploration_invalide"),
            (replace(LEDGER, mining=(("M1", "A", 3),)), "avance_miniere_meva_invalide"),
            (replace(LEDGER, mining=(("M1", "B", 0),)), "avance_miniere_meva_invalide"),
            (replace(LEDGER, mining=(("M1", "B", True),)), "avance_miniere_meva_invalide"),
            (replace(LEDGER, mining=(("W1", None, 3),)), "avance_miniere_meva_invalide"),
            (replace(LEDGER, mining=(("M1", "B", 3), ("A0", "A", 3))), "avance_miniere_meva_invalide"),
            (replace(LEDGER, mining=(("M1", "B", 3), ("M1", "B", 3))), "avance_miniere_meva_invalide"),
            (replace(LEDGER, mining=(("Z", "B", 3),)), "avance_miniere_meva_invalide"),
            (replace(LEDGER, mining=(("M1", "B"),)), "avance_miniere_meva_invalide"),
            (replace(LEDGER, mining=[("M1", "B", 3)]), "avance_miniere_meva_invalide"),
            # Capacité nulle : un compteur de 7 aurait déjà ouvert la mine.
            (replace(LEDGER, mining=(("A0", "A", 7),)), "avance_miniere_meva_invalide"),
        ):
            with self.subTest(ledger=ledger.mining if isinstance(ledger, MevaMinesLedger) else None), \
                    self.assertRaisesRegex(InvalidTurn, error):
                finish(state=replace(STATE, exploration=ledger))
        self.assertEqual(mining_of(finish(state=replace(STATE, exploration=replace(
            LEDGER, mining=(("A0", "A", 6), ("M1", "B", 3)))))), (("A0", "A", 7), ("M1", "B", 3)))
        old_worlds = tuple(w for w in WORLDS if w.id != "M1") + (world("M1", ("A0", "B0", "W1"), "B"),)
        with self.assertRaisesRegex(InvalidTurn, "registre_exploration_invalide"):
            finish(state=replace(STATE, profile=EXPLORER_MEVA_PROFILE, worlds=old_worlds))
        with self.assertRaisesRegex(ValueError, "avance_miniere_meva_invalide"):
            check_ledger(replace(LEDGER, mining=(("M1", "B", 3),)), explorers={"A", "C"},
                         ordinary_worlds=set(IDS), players={"A", "B", "C"}, meva=True, mines=True)

    def test_checkpoint_round_trip_and_old_ledgers(self):
        result = finish(meva("m", "A", "FA", 1), meva("h", "A", "FH", 1))
        state = following(result, STATE)
        for value, kind in ((result, type(result)), (state, Snapshot)):
            payload = json.loads(json.dumps(value, default=_checkpoint._encode_extra))
            decoded = _checkpoint._decode(kind, payload)
            self.assertEqual(decoded, value)
            self.assertIs(type(decoded.exploration), MevaMinesLedger)
        for ledger in (MevaLedger(LEDGER.explorers, LEDGER.counts, LEDGER.starts, (("M1", 1),)),
                       ExplorationLedger(LEDGER.explorers, LEDGER.counts, LEDGER.starts)):
            with self.subTest(kind=type(ledger).__name__):
                old = replace(STATE, exploration=ledger)
                decoded = _checkpoint._decode(Snapshot, json.loads(json.dumps(old, default=_checkpoint._encode_extra)))
                self.assertIs(type(decoded.exploration), type(ledger))
                self.assertEqual(decoded, old)


class MevaMinesDurableTests(unittest.TestCase):
    def test_pilot_seeds_the_ledger_and_deposit_accepts_cm(self):
        from nebula.local_pilot import next_snapshot, provision_pilot
        from test_explorer_turn_zero import dossier
        from test_turns import H, REFEREE, TICK

        _, start = dossier(fleet_vc=2)
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            game = provision_pilot(Path(folder) / "mines.sqlite3", start, EXPLORER_MEVA_MINES_PROFILE, H, "e1",
                                   clock=clock, referee=REFEREE)
            with game:
                initial = game._read()[0]._turn(1).initial
                self.assertIs(type(initial.exploration), MevaMinesLedger)
                self.assertEqual((initial.exploration.growth, initial.exploration.mining), ((), ()))
                fleet = next(f for f in initial.fleets if f.owner == "A")
                home = next(w for w in initial.worlds if w.id == fleet.world)
                self.assertEqual((home.owner, home.mining_capacity), ("A", 0))
                imperial = next(f for f in initial.fleets if f.owner == "B")
                refused = game.submit("compte-b", 1, (meva("b", "B", imperial.id, 1),))
                self.assertIn("meva_reservee_a_l_explorateur", {d.code for d in refused.review.diagnostics})
                self.assertIsNotNone(game.submit("compte-a", 1, (meva("m", "A", fleet.id, 1),)).receipt)
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
                _, _, payload = game._read()
                parsed = json.loads(payload)
                self.assertEqual(parsed["turns"][0]["result"]["exploration"]["mining"], [[home.id, "A", 3]])
                # Le registre minier du résultat est contrôlé à la reprise.
                for mining in ([[home.id, "A", 0]], [[home.id, "B", 3]], [["X", "A", 3]]):
                    tampered = json.loads(payload)
                    tampered["turns"][0]["result"]["exploration"]["mining"] = mining
                    with self.subTest(mining=mining), self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                        _checkpoint.restore(json.dumps(tampered), clock)
                tampered = json.loads(payload)
                del tampered["turns"][0]["result"]["exploration"]["mining"]
                with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                    _checkpoint.restore(json.dumps(tampered), clock)
                restored, _ = _checkpoint.restore(payload, clock)
                self.assertEqual(restored._publication._resolved[1].result.exploration.mining, ((home.id, "A", 3),))
                game.publish(1)
                self.assertEqual(dict(game.report("compte-a").score.motives)["mises_en_valeur"], 20)
                report_payload = json.dumps(game.report("compte-b"), default=_checkpoint._encode_extra)
                self.assertNotIn('"mining":', report_payload)
                nxt = next_snapshot(game, 1, "e2")
                self.assertIs(type(nxt.exploration), MevaMinesLedger)
                self.assertEqual(nxt.exploration.mining, ((home.id, "A", 3),))


class MevaMinesScreenTests(unittest.TestCase):
    def test_form_offers_cm_only_in_this_profile_and_web_deposit_resolves(self):
        from nebula._draft_html import render_draft
        from nebula.drafts import DraftStore, choices
        from nebula.durable import DurableGame
        from nebula.runner import Progress, run_due
        from nebula.turns import Mode
        from nebula.web import create_app
        from test_pilot_end_to_end import deposit_form, get_form, options, request
        from test_turns import H, TICK

        details = MevaWorldDetails("B", 10, 10, 0, 0, 2, 0, 0, 0)
        view = Knowledge("mines", "A", 3, 3, (WorldIntel("M1", 3, ("A0", "B0", "W1"), None, details),),
                         (OwnFleet("FA", "M1", 4, 0, 0),))
        for profile, effects in ((EXPLORER_MEVA_MINES_PROFILE, ("P", "CM")), (EXPLORER_MEVA_PROFILE, ("P",))):
            with self.subTest(profile=profile):
                offered = [c for c in choices(view, "M1", profile, own_role="explorateur") if c.action is Action.MEVA]
                self.assertEqual([(c.subject, c.targets) for c in offered], [("FA", effects)])
                draft = DraftStore().read("compte-A", view)
                _, form = get_form(render_draft(view, profile, draft, "M1", None, "/ordres", own_role="explorateur"),
                                   operation="ajouter", action=Action.MEVA.value)
                self.assertEqual(options(form, "cible"), list(effects))
                self.assertEqual("Capacité minière</option>" in form, "CM" in effects)
                self.assertEqual("règle D41" in form, "CM" in effects)
        self.assertFalse([c for c in choices(view, "M1", EXPLORER_MEVA_MINES_PROFILE, own_role="empereur")
                          if c.action is Action.MEVA])

        a, b = "compte-A", "compte-B"
        state = replace(STATE, game="mines", turn=4)
        b_view = Knowledge("mines", "B", 3, 3, (WorldIntel("M1", 3, ("A0", "B0", "W1"), None, details),), ())
        with TemporaryDirectory() as folder:
            current = [H - TICK]
            game = DurableGame.create(Path(folder) / "web.sqlite3", {a: "A", b: "B", "compte-C": "C"},
                                      (PublishedReport(view), PublishedReport(b_view),
                                       PublishedReport(Knowledge("mines", "C", 3, 3, (), ()))),
                                      clock=lambda: current[0], mode=Mode.AUTOMATED, first_turn=(state, H))
            try:
                app = create_app(game, clock=lambda: current[0], enable_submissions=True)
                status, _, page = request(app, "/ordres?monde=M1", a)
                self.assertEqual(status, "200 OK", page)
                fields_, _ = get_form(page, operation="ajouter", action=Action.MEVA.value)
                status, headers, body = request(app, "/ordres", a, dict(fields_, cible="CM", quantite="1"))
                self.assertEqual(status, "303 See Other", body)
                status, _, page = request(app, "/ordres?monde=M1", a)
                self.assertIn("Mettre en valeur M1 avec 1 VC de FA · capacité minière", page)
                deposit, _ = deposit_form(app, a)
                status, _, body = request(app, "/depot", a, deposit)
                self.assertEqual(status, "303 See Other", body)
                current[0] = H
                self.assertEqual(run_due(game, 4, seed="cd" * 32), Progress.PUBLISHED)
                result = game._read()[0]._publication._resolved[4].result
                self.assertEqual(result.exploration.mining, (("M1", "B", 3),))
                theirs = game.report(b)
                m1 = next(w for w in theirs.knowledge.worlds if w.id == "M1")
                self.assertEqual((type(m1.details), m1.details.mining_capacity, m1.details.meva_count),
                                 (ActiveMevaMineDetails, 3, 1))
                # NBL-D13 : l'activité de la mine n'est affichée qu'à son propriétaire.
                label = "<dt>Industries actives au prochain tour</dt>"
                self.assertIn(f"{label}<dd>{m1.details.active}</dd>", request(app, "/rapport?monde=M1", b)[2])
                self.assertNotIn(label, request(app, "/rapport?monde=M1", a)[2])
            finally:
                game.close_connection()


if __name__ == "__main__":
    unittest.main()
