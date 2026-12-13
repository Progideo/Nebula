"""Lot P1 de la parité dépôt-résolution : NBL-D55.

R02 § IV.7 pp. 21–22 (blocage par les VC adverses en guerre, sans distinction
des mines ; une industrie bloquée « ne peut pas produire »), § VIII.1 pp. 46–47
(production aux poids 6 et 7, capture après le poids 15, extraction puis
activité à la mise au point) ; NBL-D07, NBL-D50, NBL-D51 et NBL-D55.

Dans `blocage-industriel/1` et ses successeurs, une mine industrielle bloquée
est relevée comme un monde ordinaire, et un monde qui change de propriétaire ou
d'orbite à l'étape de capture ou de piratage reprend son relevé, au lieu des refus
`blocage_industriel_minier_hors_tranche` et `blocage_industriel_variable_hors_tranche`.
Voir docs/parite-depot-resolution.md.
"""

from dataclasses import asdict, replace
import unittest

from nebula.coloniser import (
    Action, BLOCKADE_PROFILE, EXTENDED_PILOT_PROFILE, MINING_CONVENTIONS_PROFILE, MINING_WORKFORCE_PROFILE,
    MISSIONARY_CONVERSION_PROFILE, MP_LOAD_REPORT_PROFILE, PIRACY_PROFILE, PROBE_CAPTURE_PILOT_PROFILE,
    TREASURE_FAMILIES_PROFILE, Event, Fleet, InvalidTurn,
    MiningWorld, Order, Snapshot, UnsupportedScenario, World, blockade_retake_supported, blockade_supported,
    mine_blockade_supported, resolve_turn,
)
import parite_fuzz as fuzz
from test_blockade_turn import RESEARCH, STATE, a0, run, set_fleet
from test_research_turn import record


def mine_of(state, ident="A0", capacity=1, turns=1):
    mine = MiningWorld(**{**asdict(record(state.worlds, ident)), "mining_capacity": capacity}, possession_turns=turns)
    return replace(state, worlds=tuple(mine if w.id == ident else w for w in state.worlds))


# Oracle R02 p. 22 sur une mine : A0, mine d'A de capacité 1 au compteur 1, 30 industries,
# 100 habitants, 25 MP, 3 VI, 1 VP ; FA, 2 VC d'A en paix (D07) ; FB, 10 VC de B en guerre.
MINE = mine_of(STATE)


def following(state, result, revision):
    return replace(state, turn=state.turn + 1, revision=revision, worlds=result.final.worlds,
                   fleets=result.final.fleets, players=result.players)


class ProfilesTests(unittest.TestCase):
    def test_every_blockade_profile_surveys_mines_and_retakes_at_capture(self):
        for profile in (BLOCKADE_PROFILE, EXTENDED_PILOT_PROFILE, MINING_CONVENTIONS_PROFILE, MINING_WORKFORCE_PROFILE,
                        PROBE_CAPTURE_PILOT_PROFILE, MP_LOAD_REPORT_PROFILE, MISSIONARY_CONVERSION_PROFILE):
            with self.subTest(profile=profile.slice):
                self.assertTrue(blockade_supported(profile))
                self.assertTrue(mine_blockade_supported(profile))
                self.assertTrue(blockade_retake_supported(profile))
        for name, profile in fuzz.PROFILES[:3]:  # trajets, v1 et capture-ordinaire/1 : pas de blocage
            self.assertFalse(mine_blockade_supported(profile) or blockade_retake_supported(profile), name)


class MineBlockadeTests(unittest.TestCase):
    """NBL-D55 (1) : la mine bloquée suit le monde ordinaire, sans D13 dans `blocage-industriel/1`."""

    def test_r02_budget_on_a_mine_is_that_of_an_ordinary_world(self):
        # 10 VC de B dépassent d'une unité la défense 3 VI × 2 + 1 VP + 2 VC (D07) : 24 UP.
        self.assertEqual(a0(run(RESEARCH, state=MINE), "3").mp, 1)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(replace(RESEARCH, amount=25), state=MINE)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(replace(RESEARCH, amount=25))

    def test_extraction_ignores_the_blockade_and_active_industries_lose_it(self):
        result = run(state=MINE)
        self.assertIn(Event("1", "blocage_industriel", "A0", "A", amount=1), result.events)
        self.assertIn(Event("mise_au_point", "extraction_mp", "A0", "A", amount=1), result.events)
        mine = a0(result)
        # Compteur 2, 26 MP ; min(30 industries, 26 MP, 100 habitants) − 1 bloquée = 25.
        self.assertEqual((mine.possession_turns, mine.mp, mine.population, mine.active), (2, 26, 100, 25))
        self.assertEqual(dict(result.score("A").motives)["industries_actives"], 25)
        # Sans les 2 VC d'A, 3 UP sont bloquées : 23 industries actives.
        self.assertEqual(a0(run(state=set_fleet(MINE, "FA", world="N"))).active, 23)
        # Après 24 UP de recherche : 1 + 1 MP, 2 actives moins 1 bloquée.
        self.assertEqual((a0(run(RESEARCH, state=MINE)).mp, a0(run(RESEARCH, state=MINE)).active), (2, 1))
        # Mise en paix de B au poids 1 : rien n'est relevé, 26 actives.
        peace = Order("paix", "B", Action.SET_PEACE, "FB")
        self.assertEqual(a0(run(peace, state=MINE)).active, 26)

    def test_the_next_turn_takes_the_survey_again_at_weight_one(self):
        nxt = following(MINE, run(state=MINE), "v-suivant")
        self.assertEqual(record(nxt.worlds, "A0").active, 25)  # en dessous du maximum de 26 : admis
        result = run(state=nxt)
        self.assertEqual((a0(result).possession_turns, a0(result).mp, a0(result).active), (3, 27, 26))
        # Sans D13, l'activité publiée ne limite pas le budget : 26 − 1 = 25 UP.
        self.assertEqual(a0(run(replace(RESEARCH, amount=25), state=nxt), "3").mp, 1)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(replace(RESEARCH, amount=26), state=nxt)

    def test_the_next_snapshot_admits_only_the_activity_its_orbit_blocks(self):
        # Sans D13, `active` d'une mine sous son maximum n'est admis que s'il vaut ce
        # maximum moins le blocage de l'orbite de l'instantané, celle de la fin du tour
        # précédent. Le maximum reste admis, comme avant NBL-D55.
        nxt = following(MINE, run(state=MINE), "v-suivant")
        lifted = replace(nxt, fleets=tuple(f for f in nxt.fleets if f.id != "FB"))

        def with_active(state, active):
            return replace(state, worlds=tuple(replace(w, active=active) if w.id == "A0" else w
                                               for w in state.worlds))

        self.assertEqual(a0(run(state=with_active(nxt, 26))).active, 26)
        for state, active in ((nxt, 24), (lifted, 25)):
            with self.subTest(besieged=state is nxt, active=active):
                with self.assertRaisesRegex(UnsupportedScenario, "industrie_active_miniere_initiale_hors_tranche"):
                    run(state=with_active(state, active))
        self.assertEqual(a0(run(state=with_active(lifted, 26))).active, 27)

    def test_without_d13_a_besieged_mine_can_still_refuse_a_turn_without_orders(self):
        # Limite connue de NBL-D55, levée par P4 (D13) : A0, mine d'A de capacité 1 au
        # compteur 1, 10 industries, 5 habitants (plafond 5), 3 MP, 1 VI ; 10 VC de B
        # en guerre. Le siège ramène l'activité à 0, les MP s'accumulent et, au tour
        # suivant, la main-d'œuvre minière sans D13 sort de la tranche.
        state = replace(MINE, fleets=tuple(f for f in MINE.fleets if f.id != "FA"),
                        worlds=tuple(replace(w, industries=10, population=5, cap=5, mp=3, vi=1, vp=0)
                                     if w.id == "A0" else w for w in MINE.worlds))
        first = run(state=state)
        self.assertEqual((a0(first).mp, a0(first).active), (4, 0))
        with self.assertRaisesRegex(UnsupportedScenario, "industrie_et_main_d_oeuvre_miniere_hors_tranche"):
            run(state=following(state, first, "v-suivant"))
        # Avec D13, le même siège se résout au tour suivant.
        workforce = replace(state, profile=MINING_WORKFORCE_PROFILE)
        settled = run(state=following(workforce, run(state=workforce), "v-suivant"))
        self.assertEqual(a0(settled).active, 0)

    def test_with_d13_the_active_count_is_that_of_nbl_d51(self):
        result = run(state=replace(MINE, profile=MINING_WORKFORCE_PROFILE))
        self.assertEqual((a0(result).mp, a0(result).active), (26, 25))

    def test_a_change_of_the_survey_during_the_turn_is_still_refused(self):
        # Une flotte en guerre qui arrive sur la mine change le relevé du poids 1.
        arriving = set_fleet(set_fleet(MINE, "FB", world="N"), "FA", world="A0")
        with self.assertRaisesRegex(UnsupportedScenario, "blocage_industriel_variable_hors_tranche"):
            run(Order("arrivee", "B", Action.MOVE, "FB", "A0"), state=arriving)
        with self.assertRaisesRegex(UnsupportedScenario, "emigration_et_blocage_hors_tranche"):
            run(Order("depart", "A", Action.EMIGRATE, "A0", "N", amount=1), state=MINE)


def empire(profile, *fleets, mine=False, **e0):
    """E0, monde d'E sans protection : 10 habitants, 10 industries, 20 MP ; P0 à P."""
    players = tuple(fuzz.make_player(profile, p) for p in ("E", "P"))
    worlds = [World("E0", ("P0",), (1, 2), "E", 10, 20, 10, 20, 0, 0),
              World("P0", ("E0",), (2, 2), "P", 10, 20, 0, 0, 0, 0)]
    worlds[0] = replace(worlds[0], **e0)
    if mine:
        worlds[0] = MiningWorld(**{**asdict(replace(worlds[0], mining_capacity=2))}, possession_turns=3)
    return Snapshot("parite", 4, "v4", profile, 12, players, tuple(worlds), tuple(fleets),
                    plunder_grants=() if fuzz.plunder_declarations_supported(profile) else None,
                    mp_loading_grants=() if fuzz.mp_loading_rights_supported(profile) else None,
                    treasures=() if fuzz.static_treasures_supported(profile) else None)


def settle(state, *orders):
    return resolve_turn(state, fuzz.frozen(state, orders), fuzz.seeded_draws(0))


class CaptureRetakeTests(unittest.TestCase):
    """NBL-D55 (2) : le relevé est repris à l'étape de capture, comme NBL-D50."""

    def test_a_blockaded_world_captured_by_the_besieger_counts_all_its_industries(self):
        for profile in (MINING_CONVENTIONS_PROFILE, PROBE_CAPTURE_PILOT_PROFILE, MP_LOAD_REPORT_PROFILE):
            with self.subTest(profile=profile.slice):
                state = empire(profile, Fleet("FP", "P", "E0", 8, 0, 0, False))
                result = settle(state)
                # Poids 1 : 8 des 10 UP d'E bloquées ; capture : E0 passe à P, que ses VC défendent.
                # Pas de croissance au tour de la prise (§ III.1.5) : min(10, 20, 10) = 10 actives.
                self.assertIn(Event("1", "blocage_industriel", "E0", "E", amount=8), result.events)
                self.assertIn(Event("capture", "capture_ordinaire", "E0", "P", "E"), result.events)
                e0 = record(result.final.worlds, "E0")
                self.assertEqual((e0.owner, e0.population, e0.active), ("P", 10, 10))
                # Le budget du tour reste celui du poids 1 : 2 UP pour E.
                research = Order("e-rech", "E", Action.RESEARCH_DEP, "E0", amount=2)
                self.assertTrue(settle(state, research).outcomes[0].applied)
                with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
                    settle(state, replace(research, amount=3))

    def test_a_mine_captured_by_the_besieger_restarts_its_counter_without_blockade(self):
        state = empire(MINING_CONVENTIONS_PROFILE, Fleet("FP", "P", "E0", 8, 0, 0, False), mine=True, industries=4)
        result = settle(state)
        self.assertIn(Event("1", "blocage_industriel", "E0", "E", amount=4), result.events)
        e0 = record(result.final.worlds, "E0")
        # D09 : compteur 1, ni extraction ni croissance ; min(4, 20, 10) = 4 actives.
        self.assertEqual((e0.owner, e0.possession_turns, e0.mp, e0.population, e0.active), ("P", 1, 20, 10, 4))
        nxt = settle(following(state, result, "v5"))
        self.assertFalse(any(e.kind == "blocage_industriel" for e in nxt.events))

    def test_a_contested_neutralization_retakes_the_survey_too(self):
        # Deux camps en guerre sur E0 non protégé : neutre à la capture, plus de relevé.
        state = empire(MINING_CONVENTIONS_PROFILE, Fleet("FP", "P", "E0", 8, 0, 0, False),
                       Fleet("FE", "E", "E0", 3, 0, 0, False))
        result = settle(state)
        self.assertIn(Event("1", "blocage_industriel", "E0", "E", amount=5), result.events)
        self.assertIn(Event("capture", "neutralisation_monde_dispute", "E0", "E"), result.events)
        self.assertEqual(record(result.final.worlds, "E0").owner, None)


def besieged_by_pirate(profile, mine=False):
    """E0, monde d'E avec 1 VP : 10 habitants, 10 industries, 20 MP ; FE, 6 VC d'E en paix.

    FP, 12 VC du Pirate P en guerre. Le VP empêche la capture ordinaire ; le
    piratage (12 ≥ 3 × 1) prend FE, qui passe en guerre sous P.
    """
    players = (fuzz.make_player(profile, "E"), fuzz.make_player(profile, "P", "pirate"))
    e0 = World("E0", ("P0",), (1, 2), "E", 10, 20, 10, 20, 0, 1, 0)
    if mine:
        e0 = MiningWorld(**asdict(replace(e0, mining_capacity=2, industries=4)), possession_turns=3)
    worlds = (e0, World("P0", ("E0",), (2, 2), "P", 10, 20, 0, 0, 0, 0))
    fleets = (Fleet("FE", "E", "E0", 6, 0, 0, True), Fleet("FP", "P", "E0", 12, 0, 0, False))
    return Snapshot("parite", 4, "v4", profile, 12, players, worlds, fleets,
                    plunder_grants=() if fuzz.plunder_declarations_supported(profile) else None,
                    mp_loading_grants=() if fuzz.mp_loading_rights_supported(profile) else None,
                    treasures=() if fuzz.static_treasures_supported(profile) else None)


class PiracyRetakeTests(unittest.TestCase):
    """NBL-D55 (2) : le relevé est repris de même à l'étape du piratage automatique."""

    PROFILES = (PIRACY_PROFILE, TREASURE_FAMILIES_PROFILE, MP_LOAD_REPORT_PROFILE)

    def test_a_fleet_taken_by_piracy_on_a_besieged_world_retakes_the_survey(self):
        for profile in self.PROFILES:
            with self.subTest(profile=profile.slice):
                state = besieged_by_pirate(profile)
                result = settle(state)
                # Poids 1 : défense 1 VP + 6 VC d'E (D07), 12 VC de P : 5 des 10 UP bloquées.
                self.assertIn(Event("1", "blocage_industriel", "E0", "E", amount=5), result.events)
                self.assertIn(Event("piratage", "piratage_flotte", "FE", "P", "E"), result.events)
                # Après le piratage, 18 VC de P en guerre contre 1 VP : tout est bloqué.
                self.assertEqual(record(result.final.worlds, "E0").active, 0)
                # Le budget du tour reste celui du poids 1 : 5 UP pour E.
                research = Order("e-rech", "E", Action.RESEARCH_DEP, "E0", amount=5)
                self.assertTrue(settle(state, research).outcomes[0].applied)
                with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
                    settle(state, replace(research, amount=6))
                # Le tour suivant relève de nouveau le blocage au poids 1, sans refus.
                nxt = settle(following(state, result, "v5"))
                self.assertIn(Event("1", "blocage_industriel", "E0", "E", amount=10), nxt.events)
                with fuzz.before_p1(profile):
                    with self.assertRaisesRegex(UnsupportedScenario, "blocage_industriel_variable_hors_tranche"):
                        settle(state)

    def test_a_besieged_mine_retakes_its_survey_at_piracy(self):
        for profile in self.PROFILES:
            with self.subTest(profile=profile.slice):
                result = settle(besieged_by_pirate(profile, mine=True))
                self.assertIn(Event("1", "blocage_industriel", "E0", "E", amount=4), result.events)
                e0 = record(result.final.worlds, "E0")
                # D13 : croissance à 11 et 2 MP extraites ; les 4 industries sont bloquées.
                self.assertEqual((e0.possession_turns, e0.mp, e0.active), (4, 22, 0))


SAMPLED = (("mines-conventions/1", MINING_CONVENTIONS_PROFILE),
           ("pilote-ordinaire/7", PROBE_CAPTURE_PILOT_PROFILE),
           ("rapport-chargements-mp/1", MP_LOAD_REPORT_PROFILE))
AUTOMATIC = ("ouverture", "automatique")
P1_CODES = frozenset(("blocage_industriel_minier_hors_tranche", "blocage_industriel_variable_hors_tranche"))


class MultiTurnFuzzTests(unittest.TestCase):
    """Fuzz sur quatre tours (4 et 6 avec ordres acceptés au dépôt, 5 et 7 sans ordre).

    Chaque galaxie est jouée avant P1 (prédicats rétablis) puis après. Un tour
    résolu avant l'est à l'identique après (empreinte du résultat) ; P1 ne
    supprime que des refus, et aucun refus automatique minier ou variable ne reste.
    """

    def test_p1_removes_automatic_refusals_and_keeps_resolved_turns(self):
        seeds = 150
        for name, profile in SAMPLED:
            stats = {"avant": {}, "apres": {}}
            for mode in stats:
                traces = {}
                with (fuzz.before_p1(profile) if mode == "avant" else _null()):
                    for seed in range(seeds):
                        traces[seed] = fuzz.run_galaxy(profile, seed)[0]
                stats[mode] = traces
            automatic = {mode: [entry for trace in stats[mode].values() for entry in trace if entry[1] in AUTOMATIC]
                         for mode in stats}
            idle = {mode: sum(entry[1] == "resolu" and entry[0] in (5, 7) for trace in stats[mode].values()
                              for entry in trace) for mode in stats}
            with self.subTest(profile=name):
                for seed in range(seeds):
                    before, after = stats["avant"][seed], stats["apres"][seed]
                    resolved = next((i for i, entry in enumerate(before) if entry[1] != "resolu"), len(before))
                    # Les tours résolus avant P1 le restent, avec le même résultat officiel.
                    self.assertEqual(after[:resolved], before[:resolved], seed)
                self.assertFalse({code for _, _, code in automatic["apres"]} & P1_CODES)
                self.assertTrue({code for _, _, code in automatic["avant"]} & P1_CODES)
                self.assertLess(len(automatic["apres"]), len(automatic["avant"]))
                self.assertGreater(idle["apres"], idle["avant"])

    def test_piracy_retake_keeps_resolved_turns_of_pirate_galaxies(self):
        # Variante à Pirate : P est Pirate et le piratage automatique change souvent
        # l'orbite d'un monde assiégé. Aucun refus sans ordre minier ou variable ne reste.
        seeds = 100
        for name, profile in (fuzz.PIRATE_PROFILES[0], fuzz.PIRATE_PROFILES[3]):
            with self.subTest(profile=name):
                with fuzz.before_p1(profile):
                    before = [fuzz.run_galaxy(profile, seed, pirates=True)[0] for seed in range(seeds)]
                after = [fuzz.run_galaxy(profile, seed, pirates=True)[0] for seed in range(seeds)]
                counts, broken = fuzz.compare_traces({name: before}, {name: after})
                self.assertEqual(broken, [])
                self.assertGreater(counts["refus_p1_changes"], 0)
                automatic = {code for trace in after for _, kind, code in trace if kind in AUTOMATIC}
                self.assertFalse(automatic & P1_CODES)


class _null:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


if __name__ == "__main__":
    unittest.main()
