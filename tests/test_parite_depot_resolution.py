"""Lots P1, P4, P2, P3, P5, P6, P7 et P8 de la parité dépôt-résolution : NBL-D55, NBL-D89, NBL-D103, NBL-D105,
NBL-D106, NBL-D107, NBL-D156 à NBL-D159, NBL-D160 à NBL-D162 et NBL-D163 à NBL-D169.

R02 § IV.7 pp. 21–22 (blocage par les VC adverses en guerre, sans distinction
des mines ; une industrie bloquée « ne peut pas produire »), § VIII.1 pp. 46–47
(production aux poids 6 et 7, capture après le poids 15, extraction puis
activité à la mise au point) ; NBL-D07, NBL-D50, NBL-D51 et NBL-D55.

Dans `blocage-industriel/1` et ses successeurs, une mine industrielle bloquée
est relevée comme un monde ordinaire, et un monde qui change de propriétaire ou
d'orbite à l'étape de capture ou de piratage reprend son relevé, au lieu des refus
`blocage_industriel_minier_hors_tranche` et `blocage_industriel_variable_hors_tranche`.

P4 (NBL-D89, NBL-D13) : dans ces mêmes profils, la mise au point d'une mine compte
sa main-d'œuvre selon D13 (population nette, naissances comprises ; ouvriers des
autres tâches et extraction retirés des industries actives), au lieu des refus
`industrie_et_main_d_oeuvre_miniere_hors_tranche`, `emigration_et_mine_hors_tranche`
et `croissance_et_main_d_oeuvre_miniere_hors_tranche`.

P2 (NBL-D103) : le budget reste engagé au poids 1 ; le relevé est repris après
chaque phase où l'orbite, le propriétaire, la défense ou la population d'un site
change (arrivée, départ, tir, sondage, construction, transfert, émigration), pour
la seule activité de la mise au point, au lieu des refus
`blocage_industriel_variable_hors_tranche` et `emigration_et_blocage_hors_tranche`.

P3 (NBL-D105) : dans tout profil de la capture ordinaire, un monde que la base refuse à
l'étape de capture suit les règles complètes déjà retenues : enveloppes selon D15,
protections du neutre comptées comme un camp, mine disputée neutralisée.

P5 (NBL-D106, NBL-D107) : dans les profils anciens, là où la base refuse, D09 pour la prise d'une mine,
blocage IV.7 de `blocage-industriel/1`, main-d'œuvre minière selon NBL-D89, et D15 pour une enveloppe sur un
monde protégé hors capture.

P6 (NBL-D156 à NBL-D159) : le dépôt refuse, avec le code de la résolution, un trajet par un monde protégé
ou occupé connu d'un autre camp, un chargement de MP au-delà de la place et du stock connus, et une
émigration dont la surpopulation est certaine par les seuls ordres de l'auteur. La résolution n'est pas touchée.

P7 (NBL-D160 à NBL-D162) : quand le budget du poids 1 (blocage, surpopulation d'ouverture) ne couvre plus un lot
qui tient dans le budget publié, les ordres de production s'exécutent par poids puis dans l'ordre de saisie, et
ceux qui ne tiennent plus sont refusés (`budget_du_poids_1_insuffisant`) au lieu du tour entier.

P8 (NBL-D163 à NBL-D169) : au poids 14, là où le profil refusait, les règles complètes du combat (chaînes, D11,
flotte vidée, fuite, D12), un tir sans effet quand la flotte tireuse ou la cible est vide, la fuite par un trajet ou
sous plusieurs tirs, la traversée d'un monde visé lue après les tirs, la flotte vidée par une embuscade immobilisée et
plusieurs tirs sur les mêmes protections.
Voir docs/parite-depot-resolution.md.
"""

from dataclasses import asdict, replace
import unittest

from nebula.coloniser import (
    Action, AMBUSH_SUPPRESSION_PROFILE, BLOCKADE_PROFILE, CAPTURE_PROFILE, ROBOTRON_ATTACK_PROFILE,
    ROBOTRON_COMBAT_PROFILE, ROUTE_PROFILE, local_mining_workforce_supported, mine_workforce_settlement_supported,
    EXTENDED_PILOT_PROFILE, MINING_CONVENTIONS_PROFILE, MINING_WORKFORCE_PROFILE,
    MISSIONARY_CONVERSION_PROFILE, MP_LOAD_REPORT_PROFILE, PIRACY_PROFILE, PROBE_CAPTURE_PILOT_PROFILE,
    TREASURE_FAMILIES_PROFILE, Event, Fleet, HIDDEN_BUDGET_REFUSAL, InvalidTurn,
    MiningWorld, Order, RouteOrder, Snapshot, UnsupportedScenario, World, blockade_follow_supported,
    blockade_retake_supported,
    blockade_supported, mine_blockade_supported, resolve_turn,
)
import nebula.coloniser as engine
from nebula.coloniser import (
    NEUTRAL_MINES_PROFILE, NEUTRAL_PROTECTED_ENVELOPES_PROFILE, TRADE_PILOT_PROFILE, capture_fallback_supported,
)
from nebula.knowledge import Diagnostic, IndustryMineDetails, project_report
import parite_fuzz as fuzz
import test_mining_conventions_turn as conventions
from test_blockade_turn import RESEARCH, STATE, a0, run, set_fleet
from test_radar_projection import change
from test_research_turn import record


def mine_of(state, ident="A0", capacity=1, turns=1):
    mine = MiningWorld(**{**asdict(record(state.worlds, ident)), "mining_capacity": capacity}, possession_turns=turns)
    return replace(state, worlds=tuple(mine if w.id == ident else w for w in state.worlds))


# Oracle R02 p. 22 sur une mine : A0, mine d'A de capacité 1 au compteur 1, 30 industries,
# 100 habitants, 25 MP, 3 VI, 1 VP ; FA, 2 VC d'A en paix (D07) ; FB, 10 VC de B en guerre.
MINE = mine_of(STATE)


def refused(result, ident="investir"):
    """NBL-D160 (lot P7) : motif de l'issue d'un ordre non appliqué, `None` s'il est appliqué."""
    outcome = next(o for o in result.outcomes if o.id == ident)
    return None if outcome.applied else outcome.reason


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
                self.assertTrue(blockade_follow_supported(profile))
        for name, profile in fuzz.PROFILES[:3]:  # trajets, v1 et capture-ordinaire/1 : pas de blocage
            self.assertFalse(mine_blockade_supported(profile) or blockade_retake_supported(profile)
                             or blockade_follow_supported(profile), name)


class MineBlockadeTests(unittest.TestCase):
    """NBL-D55 (1) : la mine bloquée suit le monde ordinaire, sans D13 dans `blocage-industriel/1`."""

    def test_r02_budget_on_a_mine_is_that_of_an_ordinary_world(self):
        # 10 VC de B dépassent d'une unité la défense 3 VI × 2 + 1 VP + 2 VC (D07) : 24 UP.
        self.assertEqual(a0(run(RESEARCH, state=MINE), "3").mp, 1)
        # NBL-D160 (lot P7) : 25 UP tiennent dans le budget d'ouverture (25) ; l'ordre est refusé, pas le tour.
        self.assertEqual(refused(run(replace(RESEARCH, amount=25), state=MINE)), HIDDEN_BUDGET_REFUSAL)
        self.assertEqual(refused(run(replace(RESEARCH, amount=25))), HIDDEN_BUDGET_REFUSAL)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(replace(RESEARCH, amount=26), state=MINE)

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
        self.assertEqual(refused(run(replace(RESEARCH, amount=26), state=nxt)), HIDDEN_BUDGET_REFUSAL)

    def test_the_next_snapshot_admits_any_activity_up_to_the_maximum(self):
        # Sans D13, NBL-D55 n'admettait sous le maximum que ce maximum moins le blocage de
        # l'orbite de l'instantané. Depuis NBL-D89 (P4), la mise au point retire aussi la
        # main-d'œuvre de la mine : toute activité entière jusqu'au maximum est admise. Elle
        # ne limite pas le budget du tour, donc ne change pas le résultat.
        nxt = following(MINE, run(state=MINE), "v-suivant")
        lifted = replace(nxt, fleets=tuple(f for f in nxt.fleets if f.id != "FB"))

        def with_active(state, active):
            return replace(state, worlds=tuple(replace(w, active=active) if w.id == "A0" else w
                                               for w in state.worlds))

        self.assertEqual(a0(run(state=with_active(nxt, 26))).active, 26)
        for state, active, expected in ((nxt, 24, 26), (nxt, 0, 26), (lifted, 25, 27)):
            with self.subTest(besieged=state is nxt, active=active):
                self.assertEqual(a0(run(state=with_active(state, active))).active, expected)
        self.assertEqual(a0(run(state=with_active(lifted, 26))).active, 27)
        # Au-delà du maximum (26), l'instantané reste refusé.
        with self.assertRaisesRegex(UnsupportedScenario, "industrie_active_miniere_initiale_hors_tranche"):
            run(state=with_active(nxt, 27))

    def test_with_d13_the_active_count_is_that_of_nbl_d51(self):
        result = run(state=replace(MINE, profile=MINING_WORKFORCE_PROFILE))
        self.assertEqual((a0(result).mp, a0(result).active), (26, 25))

    def test_a_change_of_the_survey_during_the_turn_is_resumed_since_p2(self):
        # Une flotte en guerre qui arrive sur la mine change le relevé du poids 1 ; refus avant P2,
        # relevé repris depuis NBL-D103 (voir `VariableBlockadeTests`).
        arriving = set_fleet(set_fleet(MINE, "FB", world="N"), "FA", world="A0")
        arrival = Order("arrivee", "B", Action.MOVE, "FB", "A0")
        departure = Order("depart", "A", Action.EMIGRATE, "A0", "N", amount=1)
        with fuzz.before_p2(MINE.profile):
            with self.assertRaisesRegex(UnsupportedScenario, "blocage_industriel_variable_hors_tranche"):
                run(arrival, state=arriving)
            with self.assertRaisesRegex(UnsupportedScenario, "emigration_et_blocage_hors_tranche"):
                run(departure, state=MINE)
        self.assertEqual(a0(run(arrival, state=arriving)).active, 25)
        self.assertEqual(a0(run(departure, state=MINE)).active, 24)


def idle_turns(state, result, count, play=None):
    """Joue `count` tours sans ordre après `result` ; rend le dernier résultat."""
    play = play or (lambda s: run(state=s))
    for k in range(count):
        state = following(state, result, f"v-sans-ordre-{k}")
        result = play(state)
    return result


class MineWorkforceTests(unittest.TestCase):
    """NBL-D89 (lot P4) : D13 à la mise au point dans les profils du blocage qui ne l'avaient pas."""

    def test_every_blockade_profile_settles_its_mines_with_d13(self):
        for profile in (BLOCKADE_PROFILE, EXTENDED_PILOT_PROFILE, MINING_CONVENTIONS_PROFILE,
                        AMBUSH_SUPPRESSION_PROFILE, ROBOTRON_COMBAT_PROFILE, ROBOTRON_ATTACK_PROFILE):
            with self.subTest(profile=profile.slice):
                self.assertTrue(mine_workforce_settlement_supported(profile))
                # Le rapport et le budget restent ceux du profil : pas de D13 publié.
                self.assertFalse(local_mining_workforce_supported(profile))
        for profile in (MINING_WORKFORCE_PROFILE, PROBE_CAPTURE_PILOT_PROFILE, MISSIONARY_CONVERSION_PROFILE):
            self.assertTrue(local_mining_workforce_supported(profile) and mine_workforce_settlement_supported(profile))
        for profile in (ROUTE_PROFILE, CAPTURE_PROFILE):  # sans blocage : hors du lot (P5)
            self.assertFalse(mine_workforce_settlement_supported(profile), profile.slice)

    def test_a_besieged_mine_no_longer_refuses_the_next_turn(self):
        # Limite de NBL-D55 levée : A0, mine d'A de capacité 1 au compteur 1, 10 industries,
        # 5 habitants (plafond 5), 3 MP, 1 VI ; 10 VC de B en guerre. Le siège ramène
        # l'activité à 0 et A0 extrait 1 MP (4 MP), avant comme après P4.
        state = replace(MINE, fleets=tuple(f for f in MINE.fleets if f.id != "FA"),
                        worlds=tuple(replace(w, industries=10, population=5, cap=5, mp=3, vi=1, vp=0)
                                     if w.id == "A0" else w for w in MINE.worlds))
        first = run(state=state)
        with fuzz.before_p4(BLOCKADE_PROFILE):
            self.assertEqual(run(state=state), first)
            # Avant P4, le tour suivant sans ordre sortait de la tranche.
            with self.assertRaisesRegex(UnsupportedScenario, "industrie_et_main_d_oeuvre_miniere_hors_tranche"):
                run(state=following(state, first, "v-suivant"))
        self.assertEqual((a0(first).mp, a0(first).active), (4, 0))
        # Depuis P4 : 5 habitants, 1 à l'extraction ; 4 industries possibles, toutes bloquées.
        second = idle_turns(state, first, 1)
        self.assertIn(Event("1", "blocage_industriel", "A0", "A", amount=4), second.events)
        self.assertEqual((a0(second).population, a0(second).mp, a0(second).active), (5, 5, 0))
        # Mêmes valeurs qu'avec D13 de `mines-population-locale/1`, et les tours suivants se résolvent.
        workforce = replace(state, profile=MINING_WORKFORCE_PROFILE)
        self.assertEqual(a0(idle_turns(workforce, run(state=workforce), 1)), a0(second))
        later = idle_turns(state, first, 3)
        self.assertEqual((a0(later).mp, a0(later).active, a0(later).possession_turns), (7, 0, 5))

    def test_an_emigration_from_a_mine_now_settles_with_d13(self):
        # Mine A0 d'A (capacité 5, 1 industrie, 6 habitants au plafond, 5 MP) : 1 habitant émigre
        # vers la mine neutre N. Avant P4, il comptait encore comme migrant et changeait
        # l'extraction (`emigration_et_mine_hors_tranche`). D13 : 5 habitants, 1 au travail,
        # 4 MP extraites, plus personne pour l'industrie.
        source = conventions.mine_at(conventions.STATE, "A0", possession=4, population=6, cap=6, industries=1,
                                     mp=5, mining_capacity=5)
        play = lambda state, *orders: conventions.run(*orders, state=state, draw=lambda key, bound: 9)
        with fuzz.before_p4(MINING_CONVENTIONS_PROFILE):
            with self.assertRaisesRegex(UnsupportedScenario, "emigration_et_mine_hors_tranche"):
                play(source, conventions.MIGRATE)
        result = play(source, conventions.MIGRATE)
        mine = record(result.final.worlds, "A0")
        self.assertEqual((mine.population, mine.mp, mine.active), (5, 9, 0))
        self.assertEqual(record(result.final.worlds, "N").owner, "A")
        # Format publié inchangé : le rapport de ce profil ne publie pas l'activité.
        view = conventions.prior_view(conventions.A_REPORT, source, "empereur")
        self.assertIs(type(record(project_report(result, view).knowledge.worlds, "A0").details), IndustryMineDetails)
        # Sans D13 propre au profil, l'activité publiée ne limite pas le budget : 1 UP reste
        # disponible (min(1 industrie, 5 habitants, 9 MP)).
        nxt = following(source, result, "v5")
        research = Order("rech", "A", Action.RESEARCH_DEP, "A0", amount=1)
        self.assertTrue(play(nxt, research).outcomes[0].applied)
        # Tours suivants sans ordre : résolus.
        later = idle_turns(source, result, 3, play=play)
        self.assertEqual(record(later.final.worlds, "A0").possession_turns, 8)

    def test_births_count_for_extraction_without_d08(self):
        # `blocage-industriel/1` n'a pas D08 : avant P4, une naissance qui aurait changé
        # l'extraction faisait refuser le tour (`croissance_et_main_d_oeuvre_miniere_hors_tranche`).
        # D13 compte la population après les naissances : 8 habitants, 8 MP extraites.
        state = conventions.mine_at(replace(conventions.STATE, profile=BLOCKADE_PROFILE), "A0", possession=4,
                                    population=7, cap=8, industries=0, mp=5, mining_capacity=10)
        play = lambda state: conventions.run(state=state, draw=lambda key, bound: 6)
        with fuzz.before_p4(BLOCKADE_PROFILE):
            with self.assertRaisesRegex(UnsupportedScenario, "croissance_et_main_d_oeuvre_miniere_hors_tranche"):
                play(state)
        result = play(state)
        mine = record(result.final.worlds, "A0")
        self.assertEqual((mine.population, mine.mp, mine.possession_turns), (8, 13, 5))
        # Même extraction que `mines-conventions/1` (D08), sans nouveau tirage.
        self.assertEqual(record(play(replace(state, profile=MINING_CONVENTIONS_PROFILE)).final.worlds, "A0"), mine)
        later = idle_turns(state, result, 2, play=play)
        self.assertEqual(record(later.final.worlds, "A0").possession_turns, 7)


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
                self.assertEqual(refused(settle(state, replace(research, amount=3)), "e-rech"), HIDDEN_BUDGET_REFUSAL)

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
                self.assertEqual(refused(settle(state, replace(research, amount=6)), "e-rech"), HIDDEN_BUDGET_REFUSAL)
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


class VariableBlockadeTests(unittest.TestCase):
    """NBL-D103 (lot P2) : budget du poids 1 engagé, relevé repris après chaque phase.

    Oracle R02 p. 22 (`test_blockade_turn.STATE`, `blocage-industriel/1`) : A0, monde d'A de
    30 industries, 100 habitants, 25 MP, 3 VI et 1 VP ; FA, 2 VC d'A en paix ; FB, 10 VC de B
    en guerre. Défense 9 : 1 UP bloquée au poids 1, budget 24 UP, 24 industries actives sans ordre.
    Chaque cas est refusé avant P2 (`before_p2`) et résolu depuis.
    """

    def outcome(self, *orders, state=STATE, code="blocage_industriel_variable_hors_tranche"):
        with fuzz.before_p2(state.profile):
            with self.assertRaisesRegex(UnsupportedScenario, code):
                run(*orders, state=state)
        return run(*orders, state=state)

    def test_departure_keeps_the_engaged_budget_and_frees_the_activity(self):
        # Poids 14 : FB part vers N. Budget du poids 1 : 24 UP (25 refusées) ; plus de siège à la
        # mise au point : 25 industries actives, au lieu du refus.
        leave = Order("depart", "B", Action.MOVE, "FB", "N")
        self.assertEqual(a0(self.outcome(leave)).active, 25)
        self.assertEqual(a0(self.outcome(leave, RESEARCH)).active, 1)  # 24 UP engagées : 1 MP reste.
        self.assertEqual(refused(run(leave, replace(RESEARCH, amount=25))), HIDDEN_BUDGET_REFUSAL)

    def test_arrival_blocks_the_activity_but_not_the_engaged_budget(self):
        # Poids 14 : FB arrive de N en guerre. Sans siège au poids 1, A engage ses 25 UP ; la mise au
        # point relève 1 UP bloquée : 24 industries actives sans dépense, 0 après 25 UP de recherche.
        arriving = set_fleet(STATE, "FB", world="N")
        come = Order("arrivee", "B", Action.MOVE, "FB", "A0")
        result = self.outcome(come, state=arriving)
        self.assertEqual(a0(result).active, 24)
        self.assertFalse(any(e.kind == "blocage_industriel" for e in result.events))
        self.assertEqual(a0(self.outcome(come, replace(RESEARCH, amount=25), state=arriving)).active, 0)

    def test_fire_probe_construction_and_transfer_change_the_defence(self):
        for order, vi, active in (
            # Poids 2 : le sondage consomme 1 VC de FA ; défense 8 : 2 UP bloquées.
            (Order("sonde", "A", Action.PROBE_VC, "FA", "N"), 3, 23),
            # Poids 3 : 1 VI construit ; défense 11 ≥ 10, 24 MP après la construction.
            (Order("vi", "A", Action.BUILD_VI, "A0", amount=1), 4, 24),
            # Poids 11 : 1 VP passe en VI ; défense 10 ≥ 10 : rien n'est bloqué.
            (Order("vp-vi", "A", Action.VP_TO_VI, "A0", amount=1), 4, 25),
            # Poids 4 : le plafond passe à 101 (1 UP) ; défense inchangée, 24 MP : 23 actives.
            (Order("plafond", "A", Action.RAISE_POPULATION_CAP, "A0", amount=1), 3, 23),
        ):
            with self.subTest(order=order.action):
                world = a0(self.outcome(order))
                self.assertEqual((world.vi, world.active), (vi, active))
        # Poids 14 : FA, 9 VC, défend seul (défense 16, aucun siège au poids 1) ; le tir de B la ramène
        # à 4 VC : défense 11 ≥ 10, 25 industries actives.
        fired = self.outcome(Order("tir", "B", Action.FIRE, "FB", "FA"), state=set_fleet(STATE, "FA", vc=9))
        self.assertEqual((record(fired.final.fleets, "FA").vc, a0(fired).active), (4, 25))

    def test_emigration_changes_the_population_of_the_site(self):
        # Poids 5 : 1 habitant part vers N (1 UP, 1 MP) ; la croissance rend 100 habitants ;
        # min(30, 24, 100) − 1 = 23 industries actives.
        leave = Order("emigration", "A", Action.EMIGRATE, "A0", "N", amount=1)
        world = a0(self.outcome(leave, code="emigration_et_blocage_hors_tranche"))
        self.assertEqual((world.population, world.mp, world.active), (100, 24, 23))

    def test_capture_after_an_arrival(self):
        # A0 sans protection ni flotte d'A : FB arrive en guerre au poids 14 et prend A0 à la capture ;
        # B le défend désormais : 25 industries actives pour B.
        state = replace(change(STATE, "A0", vi=0, vp=0), fleets=(Fleet("FB", "B", "N", 10, 0, 0, False),))
        world = a0(self.outcome(Order("arrivee", "B", Action.MOVE, "FB", "A0"), state=state))
        self.assertEqual((world.owner, world.active), ("B", 25))

    def test_mine_with_d13_keeps_the_published_activity_as_next_limit(self):
        # v7 (D13) : FB arrive sur la mine A0 (capacité 1). Mise au point : 26 MP, min(30, 26, 99) − 1
        # = 25 industries actives, publiées. Au tour suivant, le siège est relevé au poids 1
        # (1 UP bloquée sur 26) : 25 UP ; l'activité publiée, 25, donne la même limite.
        state = replace(set_fleet(MINE, "FB", world="N"), profile=PROBE_CAPTURE_PILOT_PROFILE)
        result = self.outcome(Order("arrivee", "B", Action.MOVE, "FB", "A0"), state=state)
        self.assertEqual((a0(result).mp, a0(result).active), (26, 25))
        nxt = following(state, result, "v5")
        self.assertEqual(a0(run(replace(RESEARCH, amount=25), state=nxt), "3").mp, 1)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(replace(RESEARCH, amount=26), state=nxt)
        # Le siège seul donne déjà 25 UP (1 bloquée sur 26) : FB repartie, la base est de 26 UP et
        # seule l'activité publiée (NBL-D51) limite le budget à 25.
        lifted = set_fleet(nxt, "FB", world="N")
        self.assertEqual(a0(run(replace(RESEARCH, amount=25), state=lifted), "3").mp, 1)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(replace(RESEARCH, amount=26), state=lifted)

    def test_an_unchanged_survey_gives_the_same_result(self):
        # Rien ne change après le poids 1 : même résultat avant et après P2.
        for orders in ((), (RESEARCH,)):
            with self.subTest(orders=orders):
                with fuzz.before_p2(STATE.profile):
                    before = run(*orders)
                self.assertEqual(run(*orders), before)


class P2FuzzTests(unittest.TestCase):
    """Fuzz de quatre tours joué avant P2 (`before_p2`) puis après.

    Chaque tour résolu avant P2 l'est à l'identique après ; aucun refus
    `blocage_industriel_variable_hors_tranche` ni `emigration_et_blocage_hors_tranche` ne reste.
    """

    def test_p2_lifts_variable_blockade_refusals_and_keeps_resolved_turns(self):
        seeds = 150
        for name, profile in (("pilote-ordinaire/3", EXTENDED_PILOT_PROFILE),
                              ("pilote-ordinaire/7", PROBE_CAPTURE_PILOT_PROFILE),
                              ("rapport-chargements-mp/1", MP_LOAD_REPORT_PROFILE)):
            with self.subTest(profile=name):
                with fuzz.before_p2(profile):
                    before = [fuzz.run_galaxy(profile, seed)[0] for seed in range(seeds)]
                with fuzz.before_p6(profile):  # P6 et P7 sont mesurés par `P6FuzzTests` et `P7FuzzTests`.
                    after = [fuzz.run_galaxy(profile, seed)[0] for seed in range(seeds)]
                counts, broken = fuzz.compare_traces({name: before}, {name: after})
                self.assertEqual(broken, [])
                self.assertGreater(counts["refus_p2_reference"], 0)
                self.assertEqual(counts["refus_p2_changes"], counts["refus_p2_reference"])
                remaining = {code for trace in after for _, kind, code in trace if kind != "resolu"}
                self.assertFalse(remaining & fuzz.P2_CODES)
                self.assertGreater(counts["tours_resolus_candidat"], counts["tours_resolus_reference"])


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
                with fuzz.before_p6(profile):  # P6 et P7 sont mesurés par `P6FuzzTests` et `P7FuzzTests`.
                    after = [fuzz.run_galaxy(profile, seed, pirates=True)[0] for seed in range(seeds)]
                counts, broken = fuzz.compare_traces({name: before}, {name: after})
                self.assertEqual(broken, [])
                self.assertGreater(counts["refus_p1_changes"], 0)
                automatic = {code for trace in after for _, kind, code in trace if kind in AUTOMATIC}
                self.assertFalse(automatic & P1_CODES)


class P4FuzzTests(unittest.TestCase):
    """Fuzz de quatre tours joué avant P4 (`before_p4`, P1 conservé) puis après.

    Chaque tour résolu avant P4 l'est à l'identique après ; P4 ne fait que lever
    des refus de main-d'œuvre minière, et aucun ne reste, avec ou sans ordre.
    """

    def test_p4_lifts_mine_workforce_refusals_and_keeps_resolved_turns(self):
        seeds = 150
        for name, profile in (("blocage-industriel/1", BLOCKADE_PROFILE), ("pilote-ordinaire/3", EXTENDED_PILOT_PROFILE),
                              ("mines-conventions/1", MINING_CONVENTIONS_PROFILE)):
            with self.subTest(profile=name):
                with fuzz.before_p4(profile):
                    before = [fuzz.run_galaxy(profile, seed)[0] for seed in range(seeds)]
                with fuzz.before_p6(profile):  # P6 et P7 sont mesurés par `P6FuzzTests` et `P7FuzzTests`.
                    after = [fuzz.run_galaxy(profile, seed)[0] for seed in range(seeds)]
                counts, broken = fuzz.compare_traces({name: before}, {name: after})
                self.assertEqual(broken, [])
                self.assertGreater(counts["refus_p4_resolus"], 0)
                self.assertEqual(counts["refus_p4_changes"], counts["refus_p4_reference"])
                remaining = {code for trace in after for _, kind, code in trace if kind != "resolu"}
                self.assertFalse(remaining & fuzz.P4_CODES)
                self.assertTrue({code for trace in before for _, kind, code in trace if kind != "resolu"}
                                & fuzz.P4_CODES)
                self.assertGreater(counts["tours_resolus_candidat"], counts["tours_resolus_reference"])


# -- Lot P3 (NBL-D105) : règles complètes de capture là seulement où la base refuse. ---------------------

V6, V7 = TRADE_PILOT_PROFILE, PROBE_CAPTURE_PILOT_PROFILE
# Profil qui porte toutes ces règles (D15, protections du neutre, `neutralisation-mines/1`).
COMPLETE = NEUTRAL_PROTECTED_ENVELOPES_PROFILE


def galaxy(profile, n, *fleets):
    """A0 (A), N et E0 (E) en anneau ; `n` : champs du monde N ; mine si `possession_turns` est donné."""
    def world(ident, links, owner, **fields):
        data = dict(id=ident, links=links, coordinates=(1, 2), owner=owner, population=10, cap=12, industries=0,
                    mp=5, mining_capacity=0, vp=0, vi=0)
        data.update(fields)
        turns = data.pop("possession_turns", None)
        return World(**data) if turns is None else MiningWorld(**data, possession_turns=turns)
    worlds = (world("A0", ("E0", "N"), "A"), world("E0", ("A0", "N"), "E"),
              world("N", ("A0", "E0"), n.pop("owner", None), **n))
    players = tuple(fuzz.make_player(profile, p) for p in fuzz.PLAYER_IDS)
    return Snapshot("parite-p3", 4, "v4", profile, 12, players, worlds, tuple(fleets),
                    plunder_grants=() if fuzz.plunder_declarations_supported(profile) else None,
                    mp_loading_grants=() if fuzz.mp_loading_rights_supported(profile) else None,
                    treasures=() if fuzz.static_treasures_supported(profile) else None)


def resolved(state, seed=0):
    result, refusal = fuzz.outcome_of(state, (), seed)
    if refusal is not None:
        raise AssertionError(refusal)
    return result


def p3_idle_turns(state, result, count=3):
    """Les `count` tours suivants sans ordre : rend le dernier résultat (lève au premier refus)."""
    for turn in range(state.turn + 1, state.turn + 1 + count):
        state = fuzz.following(state, result, turn)
        result = resolved(state, turn)
    return result


def envelope(ident, owner, world="N", peaceful=True):
    return Fleet(ident, owner, world, 0, 0, 0, peaceful)


def armed(ident, owner, vc, world="N", peaceful=False):
    return Fleet(ident, owner, world, vc, 0, 0, peaceful)


class P3CaptureTests(unittest.TestCase):
    """NBL-D105 : chaque refus de capture du lot P3, refusé sous `before_p3`, puis résolu.

    L'issue est celle du profil qui porte la règle (`enveloppes-protections-neutres/1`) pour le monde et
    les flottes ; les tours suivants sans ordre se résolvent. R02 § VII.4 p. 44 (« le monde est capturé
    ainsi que toutes les flottes vides qui s'y trouvent », « un monde sans population est toujours
    neutre »), § VII.2 p. 41 (le joueur neutre « est en guerre avec tout le monde »), § III.1.6 p. 8 et
    § III.1.5 p. 7 (mine neutre : ni MP ni croissance au tour) ; NBL-D15, NBL-D52.
    """

    def check(self, profiles, code, n, *fleets):
        reference = resolved(galaxy(COMPLETE, dict(n), *fleets))
        for profile in profiles:
            state = galaxy(profile, dict(n), *fleets)
            with self.subTest(profile=profile.slice):
                with fuzz.before_p3(profile):
                    self.assertEqual(fuzz.outcome_of(state, (), 0)[1], code)
                result = resolved(state)
                self.assertEqual((result.final.worlds, result.final.fleets),
                                 (reference.final.worlds, reference.final.fleets))
                p3_idle_turns(state, result)
        return reference

    def fleet(self, result, ident):
        return record(result.final.fleets, ident)

    def test_third_party_envelope_on_a_protected_world_goes_to_the_single_war_camp(self):
        # N, à E, 10 habitants, 2 VI ; FV, enveloppe vide d'A en paix. Seul camp en guerre (ses VI), E prend
        # FV, qui passe en guerre ; N reste à E avec ses 2 VI.
        result = self.check((V6, MINING_CONVENTIONS_PROFILE, EXTENDED_PILOT_PROFILE),
                            "enveloppe_tierce_sur_monde_protege_hors_tranche",
                            {"owner": "E", "vi": 2}, envelope("FV", "A"))
        self.assertEqual(self.fleet(result, "FV"), envelope("FV", "E", peaceful=False))
        self.assertEqual((record(result.final.worlds, "N").owner, record(result.final.worlds, "N").vi), ("E", 2))
        self.assertIn(Event("capture", "capture_flotte_vide", "FV", "E", "N"), result.events)

    def test_two_war_camps_leave_the_envelope_neutral(self):
        # N, à E, 10 habitants, sans protection ; FA (4 VC d'A) et FE (2 VC d'E) en guerre ; FV, enveloppe
        # de P. Deux camps : N est neutralisé (10 habitants, sans croissance) et FV devient neutre, en guerre.
        result = self.check((V6, MINING_CONVENTIONS_PROFILE), "enveloppe_plusieurs_camps_hors_tranche",
                            {"owner": "E"}, armed("FA", "A", 4), armed("FE", "E", 2), envelope("FV", "P"))
        self.assertEqual(self.fleet(result, "FV"), envelope("FV", None, peaceful=False))
        self.assertEqual((record(result.final.worlds, "N").owner, record(result.final.worlds, "N").population),
                         (None, 10))

    def test_a_captured_envelope_is_at_war_for_its_new_owner(self):
        # N, à E, sans protection ni flotte d'E en guerre ; FA (4 VC d'A) en guerre ; FV, enveloppe d'E en
        # paix. A prend N et FV ; FV ne reprend pas la paix de l'ancien propriétaire (D15).
        result = self.check((V6, MINING_CONVENTIONS_PROFILE, EXTENDED_PILOT_PROFILE),
                            "posture_enveloppe_capturee_hors_tranche",
                            {"owner": "E"}, armed("FA", "A", 4), envelope("FV", "E"))
        self.assertEqual(self.fleet(result, "FV"), envelope("FV", "A", peaceful=False))
        self.assertEqual(record(result.final.worlds, "N").owner, "A")

    def test_an_envelope_on_an_uninhabited_world_goes_to_the_single_war_camp(self):
        # N neutre, sans population ; FA (4 VC d'A) en guerre ; FV, enveloppe d'E. A prend FV, en guerre ;
        # N reste neutre et vide.
        result = self.check((V6, MINING_CONVENTIONS_PROFILE), "enveloppe_monde_sans_population_hors_tranche",
                            {"population": 0}, armed("FA", "A", 4), envelope("FV", "E"))
        self.assertEqual(self.fleet(result, "FV"), envelope("FV", "A", peaceful=False))
        self.assertEqual((record(result.final.worlds, "N").owner, record(result.final.worlds, "N").population),
                         (None, 0))

    def test_neutral_protections_are_a_war_camp(self):
        # N neutre, sans population, 1 VI ; FA (4 VC d'A) en guerre ; FV, enveloppe d'E. Le VI du neutre et
        # FA font deux camps : FV devient neutre, en guerre ; N garde son VI. v7 porte D15, pas les
        # protections du neutre ; `neutralisation-mines/1` non plus.
        result = self.check((V7, NEUTRAL_MINES_PROFILE, V6), "enveloppe_protection_neutre_hors_tranche",
                            {"population": 0, "vi": 1}, armed("FA", "A", 4), envelope("FV", "E"))
        self.assertEqual(self.fleet(result, "FV"), envelope("FV", None, peaceful=False))
        self.assertEqual((record(result.final.worlds, "N").owner, record(result.final.worlds, "N").vi), (None, 1))

    def test_a_disputed_mine_is_neutralized(self):
        # N, mine d'E (capacité 2, compteur 6), 10 habitants, 7 MP ; FA (4 VC d'A) et FE (2 VC d'E) en guerre.
        # N devient neutre : 10 habitants, 7 MP, capacité 2, sans compteur, ni croissance ni extraction.
        result = self.check((V6, V7, MINING_CONVENTIONS_PROFILE), "neutralisation_miniere_hors_tranche",
                            {"owner": "E", "mining_capacity": 2, "possession_turns": 6, "mp": 7},
                            armed("FA", "A", 4), armed("FE", "E", 2))
        n = record(result.final.worlds, "N")
        self.assertNotIsInstance(n, MiningWorld)
        self.assertEqual((n.owner, n.population, n.mp, n.mining_capacity), (None, 10, 7, 2))
        self.assertIn(Event("capture", "neutralisation_monde_dispute", "N", "E"), result.events)
        self.assertFalse(any(e.subject == "N" and e.kind in ("croissance", "extraction_mp") for e in result.events))

    def test_a_world_the_base_classifies_keeps_its_result(self):
        # Sans refus de la base, rien ne change : même résultat avant et après P3 (D15 non appliquée à une
        # enveloppe que la base laisse à son propriétaire, ni à la projection des rencontres).
        for n, fleets in (({"owner": "E", "vi": 2}, (envelope("FV", "E"),)),
                          ({"owner": "E"}, (armed("FA", "A", 4), armed("FE", "E", 2))),
                          ({"owner": "E"}, (armed("FA", "A", 4, peaceful=True), envelope("FV", "E")))):
            state = galaxy(V6, dict(n), *fleets)
            with self.subTest(n=n, fleets=fleets):
                with fuzz.before_p3(V6):
                    before = resolved(state)
                self.assertEqual(resolved(state), before)

    def test_profiles_and_projection(self):
        # Tous les profils de la capture ordinaire, et eux seuls ; la projection des rencontres de D15
        # (`empty_fleet_capture_supported`) n'est pas étendue.
        for name, value in vars(engine).items():
            if name.endswith("_PROFILE") and isinstance(value, engine.Profile):
                with self.subTest(profile=value.slice):
                    self.assertEqual(capture_fallback_supported(value), engine.capture_supported(value))
        for profile in (V6, MINING_CONVENTIONS_PROFILE, ROBOTRON_COMBAT_PROFILE, MISSIONARY_CONVERSION_PROFILE):
            self.assertFalse(engine.empty_fleet_capture_supported(profile))


class P3FuzzTests(unittest.TestCase):
    """Fuzz de quatre tours joué avant P3 (`before_p3`) puis après.

    Chaque tour résolu avant P3 l'est à l'identique après ; aucun refus de `P3_CODES` ne reste, et aucun
    refus sans ordre ne reste dans ces profils.
    """

    def test_p3_lifts_capture_refusals_and_keeps_resolved_turns(self):
        seeds = 150
        for name, profile in (("mines-conventions/1", MINING_CONVENTIONS_PROFILE),
                              ("pilote-ordinaire/6", V6), ("pilote-ordinaire/7", V7)):
            with self.subTest(profile=name):
                with fuzz.before_p3(profile):
                    before = [fuzz.run_galaxy(profile, seed)[0] for seed in range(seeds)]
                with fuzz.before_p6(profile):  # P6 et P7 sont mesurés par `P6FuzzTests` et `P7FuzzTests`.
                    after = [fuzz.run_galaxy(profile, seed)[0] for seed in range(seeds)]
                counts, broken = fuzz.compare_traces({name: before}, {name: after})
                self.assertEqual(broken, [])
                self.assertGreater(counts["refus_p3_reference"], 0)
                self.assertEqual(counts["refus_p3_changes"], counts["refus_p3_reference"])
                remaining = {code for trace in after for _, kind, code in trace if kind != "resolu"}
                self.assertFalse(remaining & fuzz.P3_CODES)
                self.assertFalse([e for trace in after for e in trace if e[1] in AUTOMATIC])
                self.assertGreater(counts["tours_resolus_candidat"], counts["tours_resolus_reference"])


# -- Lot P5 (NBL-D106, NBL-D107) : profils anciens, là seulement où la base refuse. ---------------------

P5_MINES = (CAPTURE_PROFILE, EXTENDED_PILOT_PROFILE, BLOCKADE_PROFILE)


def refusal_before_p5(state, *orders):
    with fuzz.before_p5(state.profile):
        return fuzz.outcome_of(state, orders, 0)[1]


def played(state, *orders):
    result, refusal = fuzz.outcome_of(state, orders, 0)
    if refusal is not None:
        raise AssertionError(refusal)
    return result


class P5MineCaptureTests(unittest.TestCase):
    """NBL-D106 : D09 là où le profil ne la portait pas. R02 § VII.4 p. 44 (« Tout monde capturé ne produit
    pas de MP au tour où il est capturé »), § III.1.5–6 pp. 7–8 ; NBL-D09, comme `mines-conventions/1`."""

    def test_an_ordinary_capture_of_a_mine_restarts_the_counter_of_the_taker(self):
        # N, mine d'E (capacité 2, compteur 6), 10 habitants, 7 MP, sans protection ; FA (4 VC d'A) en guerre.
        # A prend N au compteur 1 : 7 MP, capacité 2, 10 habitants, ni croissance ni extraction.
        n = {"owner": "E", "mining_capacity": 2, "possession_turns": 6, "mp": 7}
        reference = played(galaxy(MINING_CONVENTIONS_PROFILE, dict(n), armed("FA", "A", 4)))
        for profile in P5_MINES:
            state = galaxy(profile, dict(n), armed("FA", "A", 4))
            with self.subTest(profile=profile.slice):
                self.assertEqual(refusal_before_p5(state), "capture_ordinaire_de_mine_hors_tranche")
                result = played(state)
                mine = record(result.final.worlds, "N")
                self.assertEqual((mine.owner, mine.possession_turns, mine.mp, mine.mining_capacity, mine.population),
                                 ("A", 1, 7, 2, 10))
                self.assertEqual(mine, record(reference.final.worlds, "N"))
                self.assertFalse(any(e.subject == "N" and e.kind in ("croissance", "extraction_mp")
                                     for e in result.events))
                later = p3_idle_turns(state, result)
                self.assertEqual(record(later.final.worlds, "N").possession_turns, 4)

    def test_a_disputed_mine_is_neutralized_where_d09_was_missing(self):
        # Même mine disputée par FA (4 VC d'A) et FE (2 VC d'E) : neutre, 7 MP, capacité 2, sans compteur (NBL-D105).
        n = {"owner": "E", "mining_capacity": 2, "possession_turns": 6, "mp": 7}
        fleets = (armed("FA", "A", 4), armed("FE", "E", 2))
        for profile in P5_MINES:
            state = galaxy(profile, dict(n), *fleets)
            with self.subTest(profile=profile.slice):
                self.assertEqual(refusal_before_p5(state), "capture_ordinaire_de_mine_hors_tranche")
                mine = record(played(state).final.worlds, "N")
                self.assertNotIsInstance(mine, MiningWorld)
                self.assertEqual((mine.owner, mine.mp, mine.mining_capacity), (None, 7, 2))

    def test_an_emigration_takes_a_neutral_mine_with_the_counter_at_one(self):
        # N, mine neutre et vide (capacité 2, 5 MP) ; A émigre 2 habitants depuis A0 : A prend N au compteur 1.
        n = {"population": 0, "mining_capacity": 2}
        migrate = Order("e", "A", Action.EMIGRATE, "A0", "N", amount=2)

        def with_industries(profile):  # A0 : 3 industries, budget d'émigration de 3 UP.
            state = galaxy(profile, dict(n))
            return replace(state, worlds=tuple(replace(w, industries=3) if w.id == "A0" else w for w in state.worlds))
        reference = played(with_industries(MINING_CONVENTIONS_PROFILE), migrate)
        for profile in P5_MINES + (engine.FLEE_PROFILE,):
            state = with_industries(profile)
            with self.subTest(profile=profile.slice):
                self.assertEqual(refusal_before_p5(state, migrate), "compteur_capture_miniere_hors_tranche")
                mine = record(played(state, migrate).final.worlds, "N")
                self.assertEqual((mine.owner, mine.population, mine.possession_turns, mine.mp), ("A", 2, 1, 5))
                self.assertEqual(mine, record(reference.final.worlds, "N"))
                p3_idle_turns(state, played(state, migrate))


class P5BlockadeTests(unittest.TestCase):
    """NBL-D106 : blocage IV.7 de `blocage-industriel/1` dans `capture-ordinaire/1` et `fuite-directe/1`.
    R02 § IV.7 pp. 21–22 ; NBL-D07, NBL-D51, NBL-D55, NBL-D103."""

    N = {"owner": "E", "industries": 10, "mp": 20, "vi": 2}

    def test_hostile_war_vc_block_production_as_in_the_blockade_profile(self):
        # N, à E : 10 habitants, 10 industries, 20 MP, 2 VI ; FA, 8 VC d'A en guerre. Défense 2 × 2 = 4 :
        # 4 UP bloquées, E dispose de 6 UP ; 6 industries actives. Même issue que `blocage-industriel/1`.
        reference = played(galaxy(BLOCKADE_PROFILE, dict(self.N), armed("FA", "A", 8)))
        for profile in (CAPTURE_PROFILE, engine.FLEE_PROFILE):
            state = galaxy(profile, dict(self.N), armed("FA", "A", 8))
            with self.subTest(profile=profile.slice):
                self.assertEqual(refusal_before_p5(state), "blocage_production_hors_tranche")
                result = played(state)
                self.assertIn(Event("1", "blocage_industriel", "N", "E", amount=4), result.events)
                self.assertEqual(record(result.final.worlds, "N").active, 6)
                self.assertEqual((result.final.worlds, result.final.fleets),
                                 (reference.final.worlds, reference.final.fleets))
                spend = lambda amount: Order("r", "E", Action.RESEARCH_DEP, "N", amount=amount)
                self.assertEqual(refused(fuzz.outcome_of(state, (spend(7),), 0)[0], "r"), HIDDEN_BUDGET_REFUSAL)
                self.assertEqual(fuzz.outcome_of(state, (spend(11),), 0)[1], "budget_de_production_insuffisant")
                self.assertTrue(played(state, spend(6)).outcomes[0].applied)
                p3_idle_turns(state, result)

    def test_a_peaceful_or_lone_fleet_changes_nothing(self):
        # Sans VC adverses en guerre, la base résolvait : même résultat avant et après P5.
        for fleets in ((armed("FA", "A", 8, peaceful=True),), (armed("FE", "E", 3),)):
            state = galaxy(CAPTURE_PROFILE, dict(self.N), *fleets)
            with self.subTest(fleets=fleets):
                with fuzz.before_p5(CAPTURE_PROFILE):
                    before = played(state)
                self.assertEqual(played(state), before)


class P5MineWorkforceTests(unittest.TestCase):
    """NBL-D106 : NBL-D89 (D13 à la mise au point) hors blocage, dans les profils dotés de mines."""

    def test_extraction_workers_leave_the_industries(self):
        # A0, mine d'A (capacité 3, compteur 4) : 10 industries, 5 habitants au plafond, 10 MP. 3 extraient :
        # 13 MP, et min(10, 13, 5 − 3) = 2 industries actives (avant : 5, refusé). Le tour suivant admet
        # cette activité ; le budget reste min(industries, population, MP) = 5 UP (rapport inchangé).
        for profile in (CAPTURE_PROFILE, engine.FLEE_PROFILE):
            state = conventions.mine_at(replace(conventions.STATE, profile=profile), "A0", possession=4,
                                        population=5, cap=5, industries=10, mp=10, mining_capacity=3)
            play = lambda state, *orders: conventions.run(*orders, state=state, draw=lambda key, bound: 9)
            with self.subTest(profile=profile.slice):
                with fuzz.before_p5(profile):
                    with self.assertRaisesRegex(UnsupportedScenario, "industrie_et_main_d_oeuvre_miniere_hors_tranche"):
                        play(state)
                result = play(state)
                mine = record(result.final.worlds, "A0")
                self.assertEqual((mine.population, mine.mp, mine.active), (5, 13, 2))
                nxt = following(state, result, "v5")
                if engine.research_supported(profile):
                    budget = Order("rech", "A", Action.RESEARCH_DEP, "A0", amount=5)
                    self.assertTrue(play(nxt, budget).outcomes[0].applied)
                later = idle_turns(state, result, 3, play=play)
                self.assertEqual(record(later.final.worlds, "A0").possession_turns, 8)

    def test_births_count_for_extraction(self):
        # Sans D08 ni blocage : 7 habitants (plafond 8, capacité 10) ; la naissance compte (D13) : 8 MP extraites.
        state = conventions.mine_at(replace(conventions.STATE, profile=CAPTURE_PROFILE), "A0", possession=4,
                                    population=7, cap=8, industries=0, mp=5, mining_capacity=10)
        play = lambda state: conventions.run(state=state, draw=lambda key, bound: 6)
        with fuzz.before_p5(CAPTURE_PROFILE):
            with self.assertRaisesRegex(UnsupportedScenario, "croissance_et_main_d_oeuvre_miniere_hors_tranche"):
                play(state)
        mine = record(play(state).final.worlds, "A0")
        self.assertEqual((mine.population, mine.mp, mine.possession_turns), (8, 13, 5))
        self.assertEqual(record(play(replace(state, profile=MINING_CONVENTIONS_PROFILE)).final.worlds, "A0"), mine)


class P5EnvelopeTests(unittest.TestCase):
    """NBL-D107 : D15 pour une enveloppe sur un monde protégé, hors capture. R02 § VII.4 p. 44 (« toute
    flotte vide se retrouvant sur un monde où il n'y a pas un seul vaisseau en guerre deviendra neutre » ;
    VI et VP sont des vaisseaux en guerre), § VII.2 p. 41 ; NBL-D15, NBL-D105."""

    def check(self, n, fleet, expected, event=None):
        for profile in (ROUTE_PROFILE, engine.COMPLETION_PROFILE, engine.CONSTRUCTION_PROFILE):
            state = galaxy(profile, dict(n), fleet)
            with self.subTest(profile=profile.slice):
                self.assertEqual(refusal_before_p5(state), "capture_de_flotte_vide_sur_monde_protege")
                result = played(state)
                self.assertEqual(record(result.final.fleets, fleet.id), expected)
                if event is not None:
                    self.assertIn(event, result.events)
                p3_idle_turns(state, result)

    def test_an_envelope_on_a_protected_world_of_another_player_goes_to_its_owner(self):
        # N, à E, 2 VI ; FV, enveloppe d'A : E la prend, en paix (aucune posture de guerre dans ces profils).
        self.check({"owner": "E", "vi": 2}, envelope("FV", "A"), envelope("FV", "E"),
                   Event("capture", "capture_flotte_vide", "FV", "E", "N"))

    def test_an_envelope_on_its_owners_protected_world_stays(self):
        self.check({"owner": "A", "vp": 1}, envelope("FV", "A"), envelope("FV", "A"))

    def test_an_envelope_on_a_protected_neutral_world_becomes_neutral(self):
        self.check({"vi": 1}, envelope("FV", "A"), envelope("FV", None, peaceful=False),
                   Event("capture", "neutralisation_flotte_vide", "FV", "A", "N"))

    def test_the_deposit_warns_about_an_envelope_left_on_a_protected_world(self):
        # FA (2 VC d'A) et FB (1 VC d'A) sur N, à E, 2 VI : « FA T 2 VC FB » vide FA. Lot accepté, avec la
        # condition `enveloppe_prise_sur_monde_protege` ; avant P5, la résolution refusait ; E prend FA.
        state = galaxy(ROUTE_PROFILE, {"owner": "E", "vi": 2}, Fleet("FA", "A", "N", 2, 0, 0, True),
                       Fleet("FB", "A", "N", 1, 0, 0, True))
        give = Order("t", "A", Action.TRANSFER_VC, "FA", "FB", amount=2)
        view, foreign = fuzz.view_of(state, "A")
        review = fuzz.validate(view, ROUTE_PROFILE, (give,), foreign_fleets=foreign)
        self.assertTrue(review.accepted)
        self.assertIn(Diagnostic("condition", "enveloppe_prise_sur_monde_protege", ("t",)), review.diagnostics)
        self.assertEqual(refusal_before_p5(state, give), "capture_de_flotte_vide_sur_monde_protege")
        result = played(state, give)
        self.assertEqual(record(result.final.fleets, "FA"), envelope("FA", "E"))
        self.assertEqual(record(result.final.fleets, "FB").vc, 3)
        # Sur un monde sans protection, ou sans vider la flotte : aucune condition.
        for n, amount in (({"owner": "E"}, 2), ({"owner": "E", "vi": 2}, 1)):
            state = galaxy(ROUTE_PROFILE, n, Fleet("FA", "A", "N", 2, 0, 0, True), Fleet("FB", "A", "N", 1, 0, 0, True))
            view, foreign = fuzz.view_of(state, "A")
            order = replace(give, amount=amount)
            codes = {d.code for d in fuzz.validate(view, ROUTE_PROFILE, (order,), foreign_fleets=foreign).diagnostics}
            self.assertNotIn("enveloppe_prise_sur_monde_protege", codes)
            p3_idle_turns(state, played(state, order))


class P5ProfilesTests(unittest.TestCase):
    def test_new_predicates(self):
        for name, value in vars(engine).items():
            if name.endswith("_PROFILE") and isinstance(value, engine.Profile):
                with self.subTest(profile=value.slice):
                    self.assertEqual(engine.mine_capture_fallback_supported(value), engine.mining_supported(value))
                    self.assertEqual(engine.mine_workforce_fallback_supported(value), engine.mining_supported(value))
                    self.assertEqual(engine.blockade_fallback_supported(value), engine.capture_supported(value))
                    self.assertEqual(engine.empty_fleet_fallback_supported(value), engine.construction_supported(value))
        # Prédicats existants inchangés : le rapport des profils sans D13 ne publie toujours pas l'activité.
        for profile in (CAPTURE_PROFILE, engine.FLEE_PROFILE):
            self.assertFalse(blockade_supported(profile) or mine_workforce_settlement_supported(profile)
                             or local_mining_workforce_supported(profile))
        self.assertIs(engine._blockade_rules(CAPTURE_PROFILE), BLOCKADE_PROFILE)
        self.assertIs(engine._blockade_rules(V7), V7)


class P5FuzzTests(unittest.TestCase):
    """Fuzz de huit tours (quatre derniers sans ordre) joué avant P5 (`before_p5`) puis après.

    Chaque tour résolu avant P5 l'est à l'identique après ; tous les refus de P5 (et de main-d'œuvre hors
    blocage) changent d'issue, aucun ne reste, ni aucun refus sans ordre.
    """

    def test_p5_lifts_old_profile_refusals_and_keeps_resolved_turns(self):
        seeds = 120
        turns = fuzz.TURNS + tuple((8 + i, False) for i in range(4))
        for name, profile in (("capture-ordinaire/1", CAPTURE_PROFILE), ("pilote-ordinaire/3", EXTENDED_PILOT_PROFILE),
                              ("trajet-ordinaire/1", ROUTE_PROFILE)):
            with self.subTest(profile=name):
                with fuzz.before_p5(profile):
                    before = [fuzz.run_galaxy(profile, seed, turns=turns)[0] for seed in range(seeds)]
                with fuzz.before_p6(profile):  # P6 et P7 sont mesurés par `P6FuzzTests` et `P7FuzzTests`.
                    after = [fuzz.run_galaxy(profile, seed, turns=turns)[0] for seed in range(seeds)]
                counts, broken = fuzz.compare_traces({name: before}, {name: after})
                self.assertEqual(broken, [])
                self.assertGreater(counts["refus_p5_reference"], 0)
                self.assertEqual(counts["refus_p5_changes"], counts["refus_p5_reference"])
                self.assertEqual(counts["refus_p4_changes"], counts["refus_p4_reference"])
                remaining = {code for trace in after for _, kind, code in trace if kind != "resolu"}
                self.assertFalse(remaining & (fuzz.P5_CODES | fuzz.P4_CODES))
                self.assertFalse([e for trace in after for e in trace if e[1] in ("ouverture", "automatique")])
                self.assertGreater(counts["tours_resolus_candidat"], counts["tours_resolus_reference"])


class _null:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


# -- Lot P6 (NBL-D156 à NBL-D159) : refus au dépôt des levées certaines par les seuls ordres de l'auteur. -------

V1 = engine.COMPLETION_PROFILE


def deposit_codes(state, *orders, player="A", car=True):
    """Erreurs de `validate` sur la vue de `player` (rapport du tour précédent), CAR de la fiche ou sans CAR."""
    view, foreign = fuzz.view_of(state, player)
    own_car = next(p.car for p in state.players if p.id == player) if car else None
    review = fuzz.validate(view, state.profile, orders, foreign_fleets=foreign, own_car=own_car)
    return {d.code: d.orders for d in review.diagnostics if d.severity == "erreur"}, review


def p6_levee(state, *orders):
    """Avant P6, le lot passait le dépôt ; gelé, il fait refuser le tour : rend le refus (résolution d'avant le lot Q,
    bloc D, postérieur : `before_d`)."""
    with fuzz.before_p6(state.profile):
        errors, _ = deposit_codes(state, *orders)
    if errors:
        raise AssertionError(errors)
    with fuzz.before_d():
        return fuzz.outcome_of(state, orders, 0)[1]


def submitted(state, player, *orders):
    """Erreurs du dépôt réel (`GameTurns.submit`), qui lit la CAR de la fiche du joueur."""
    from nebula.publication import PublishedReport
    from nebula.turns import GameTurns, Mode
    from test_turns import H, TICK
    reports = tuple(PublishedReport(*fuzz.view_of(state, p.id)) for p in state.players)
    app = GameTurns({"c-" + p.id: p.id for p in state.players}, reports, clock=lambda: H - TICK, mode=Mode.AUTOMATED)
    app.open(state, H)
    review = app.submit("c-" + player, state.turn, orders).review
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


def p6_galaxy(profile, n, *fleets):
    """`galaxy`, avec 10 industries sur A0 : A dispose de 5 UP (5 MP) pour émigrer."""
    state = galaxy(profile, n, *fleets)
    return replace(state, worlds=tuple(replace(w, industries=10) if w.id == "A0" else w for w in state.worlds))


ROUTE_PROFILES = (ROUTE_PROFILE, V1, PROBE_CAPTURE_PILOT_PROFILE, MP_LOAD_REPORT_PROFILE)


class P6TransitTests(unittest.TestCase):
    """NBL-D156 : un trajet par un monde observé, protégé et qui n'est pas à l'auteur, ou, sans embuscade, par un
    monde où une flotte d'un autre camp est publiée, lève toujours (`transit_outside_slice`, `plan_fleet_ambushes`).
    R02 § VIII.1 p. 47 (déplacements au poids 14) ; NBL-D70 (même contrôle dans la garde du Robotron)."""

    ROUTE = RouteOrder("r", "A", Action.ROUTE, "FA", path=("N", "E0"))

    def state(self, profile, n, *fleets):
        # FA (2 VC d'A) part d'A0 par N vers E0 ; FX (1 VC d'A) observe N.
        return p6_galaxy(profile, dict(n), Fleet("FA", "A", "A0", 2, 0, 0, True), Fleet("FX", "A", "N", 1, 0, 0, True),
                      *fleets)

    def test_a_route_through_a_protected_world_of_another_camp_is_refused(self):
        for profile in ROUTE_PROFILES:
            for n in ({"owner": "E", "vi": 1}, {"vp": 2}):
                state = self.state(profile, n)
                with self.subTest(profile=profile.slice, n=n):
                    self.assertEqual(p6_levee(state, self.ROUTE), "interaction_en_trajet_hors_tranche")
                    with fuzz.before_e():
                        errors, _ = deposit_codes(state, self.ROUTE)
                        self.assertEqual(errors, {"interaction_en_trajet_hors_tranche": ("r",)})
                        if not engine.treasure_web_supported(profile):
                            self.assertEqual(submitted(state, "A", self.ROUTE),
                                             {"interaction_en_trajet_hors_tranche"})
                    # Lot Q, bloc E (NBL-D251) : le monde protégé d'E (peuplé, sans autre ordre) est toléré là où il
                    # embusque ; le monde neutre protégé reste refusé.
                    errors, _ = deposit_codes(state, self.ROUTE)
                    expected = (({} if engine.crossed_routes_supported(profile) else None) if n.get("owner")
                                else {"interaction_en_trajet_hors_tranche": ("r",)})
                    if expected is not None:
                        self.assertEqual(errors, expected)
                    # Lot Q, bloc D (NBL-D244) : les protections d'E embusquent désormais, celles d'un monde neutre
                    # lèvent toujours ; le refus du dépôt devient excessif (limite du bloc D).
                    expected = None if n.get("owner") else "interaction_en_trajet_hors_tranche"
                    self.assertEqual(fuzz.outcome_of(state, (self.ROUTE,), 0)[1], expected)

    def test_own_world_unobserved_world_and_capturable_neutral_world_are_not_refused(self):
        for profile in ROUTE_PROFILES:
            with self.subTest(profile=profile.slice):
                # N à A, protégé : traversée admise et résolue.
                own = self.state(profile, {"owner": "A", "vi": 1})
                self.assertEqual(deposit_codes(own, self.ROUTE)[0], {})
                self.assertEqual(record(played(own, self.ROUTE).final.fleets, "FA").world, "E0")
                # N vu au tour précédent seulement : information cachée, lot accepté ; la résolution lève.
                hidden = self.state(profile, {"owner": "E", "vi": 1})
                view, foreign = fuzz.view_of(hidden, "A")
                view = replace(view, worlds=tuple(replace(w, seen_turn=w.seen_turn - 1) if w.id == "N" else w
                                                  for w in view.worlds))
                self.assertTrue(fuzz.validate(view, profile, (self.ROUTE,), foreign_fleets=foreign, own_car=1).accepted)
                # N neutre protégé, qu'A prend par émigration au poids 5 : traversée de son propre monde.
                migrate = Order("e", "A", Action.EMIGRATE, "A0", "N", amount=1)
                neutral = self.state(profile, {"vi": 1})
                self.assertEqual(deposit_codes(neutral, self.ROUTE, migrate)[0], {})
                result = played(neutral, self.ROUTE, migrate)
                self.assertEqual((record(result.final.worlds, "N").owner, record(result.final.fleets, "FA").world),
                                 ("A", "E0"))

    def test_a_foreign_fleet_on_the_way_is_refused_only_without_ambush(self):
        fleet = Fleet("FE", "E", "N", 1, 0, 0, True)
        for profile in (ROUTE_PROFILE, V1):
            state = self.state(profile, {}, fleet)
            with self.subTest(profile=profile.slice):
                self.assertEqual(p6_levee(state, self.ROUTE), "interaction_en_trajet_hors_tranche")
                self.assertEqual(deposit_codes(state, self.ROUTE)[0], {"interaction_en_trajet_hors_tranche": ("r",)})
                # Lot Q, bloc D (NBL-D246) : FE, en paix, laisse passer ; le refus du dépôt devient excessif.
                self.assertIsNone(fuzz.outcome_of(state, (self.ROUTE,), 0)[1])
        # Avec l'embuscade (v7, `rapport-chargements-mp/1`), une flotte en paix laisse passer : aucun refus.
        for profile in (PROBE_CAPTURE_PILOT_PROFILE, MP_LOAD_REPORT_PROFILE):
            state = self.state(profile, {}, fleet)
            with self.subTest(profile=profile.slice):
                self.assertEqual(deposit_codes(state, self.ROUTE)[0], {})
                self.assertEqual(record(played(state, self.ROUTE).final.fleets, "FA").world, "E0")

    def test_a_fleet_the_lot_may_empty_crosses_nothing(self):
        # FA cède ses 2 VC à FX au poids 11 : la base la laisse sur place (`flotte_vide`), sans lever.
        state = self.state(V1, {"owner": "E", "vi": 1}, Fleet("FB", "A", "A0", 1, 0, 0, True))
        give = Order("t", "A", Action.TRANSFER_VC, "FA", "FB", amount=2)
        self.assertNotIn("interaction_en_trajet_hors_tranche", deposit_codes(state, self.ROUTE, give)[0])
        self.assertEqual(record(played(state, self.ROUTE, give).final.fleets, "FA").world, "A0")


class P6LoadTests(unittest.TestCase):
    """NBL-D157 : « F_f C x MP » au-delà de la place libre au poids 13, ou, sans partage, du stock du monde, lève
    (`plan_mp`, `quantite_chargement_mp_hors_tranche`). R02 § VIII.1 p. 47 (MP au poids 13) ; NBL-D53."""

    def state(self, profile, *fleets, **a0):
        state = p6_galaxy(profile, {}, *fleets)
        return replace(state, worlds=tuple(replace(w, **a0) if w.id == "A0" else w for w in state.worlds))

    def test_a_load_beyond_the_known_room_is_refused(self):
        load = Order("c", "A", Action.LOAD_MP, "FA", amount=1)
        for profile in (PROBE_CAPTURE_PILOT_PROFILE, MP_LOAD_REPORT_PROFILE, engine.MP_CONTENTION_PROFILE):
            with self.subTest(profile=profile.slice):
                # FA : 1 VT plein (CAR 1). L'aperçu, sans la CAR, ne borne pas une flotte qui garde des VT.
                full = self.state(profile, Fleet("FA", "A", "A0", 0, 1, 1, True), Fleet("FB", "A", "A0", 0, 1, 0, True))
                self.assertEqual(p6_levee(full, load), "quantite_chargement_mp_hors_tranche")
                self.assertEqual(deposit_codes(full, load)[0], {"quantite_chargement_mp_hors_tranche": ("c",)})
                self.assertEqual(deposit_codes(full, load, car=False)[0], {})
                if not engine.treasure_web_supported(profile):  # Hors trésors : le dépôt réel lit la CAR de la fiche.
                    self.assertEqual(submitted(full, "A", load), {"quantite_chargement_mp_hors_tranche"})
                # Avec 1 VC sans VT, la place est connue même sans la CAR.
                vc = self.state(profile, Fleet("FA", "A", "A0", 1, 0, 1, True))
                self.assertEqual(deposit_codes(vc, load, car=False)[0], {"quantite_chargement_mp_hors_tranche": ("c",)})
                # Ses propres transferts (FB T 1 VT FA) ou déchargements (FA D 1 MP) font la place : accepté, résolu.
                for extra, cargo in ((Order("t", "A", Action.TRANSFER_VT, "FB", "FA", amount=1), 2),
                                     (Order("d", "A", Action.UNLOAD_MP, "FA", amount=1), 1)):
                    self.assertEqual(deposit_codes(full, load, extra)[0], {})
                    self.assertEqual(record(played(full, load, extra).final.fleets, "FA").cargo_mp, cargo)

    def test_without_sharing_the_world_stock_after_own_spending_bounds_the_load(self):
        # A0 : 10 industries, 2 MP ; FA, 4 VC vides. « A0 C 2 DEP » dépense 2 UP, donc 2 MP, avant le poids 13.
        load = Order("c", "A", Action.LOAD_MP, "FA", amount=1)
        research = Order("s", "A", Action.RESEARCH_DEP, "A0", amount=2)
        state = self.state(PROBE_CAPTURE_PILOT_PROFILE, Fleet("FA", "A", "A0", 4, 0, 0, True), industries=10, mp=2)
        self.assertFalse(engine.mp_contention_supported(state.profile))
        self.assertEqual(p6_levee(state, load, research), "quantite_chargement_mp_hors_tranche")
        self.assertEqual(deposit_codes(state, load, research)[0], {"quantite_chargement_mp_hors_tranche": ("c",)})
        self.assertEqual(record(played(state, load).final.fleets, "FA").cargo_mp, 1)
        # Une flotte d'un autre camp en orbite peut décharger au poids 8 : pas de borne de stock.
        foreign = replace(state, fleets=state.fleets + (Fleet("FE", "E", "A0", 1, 0, 1, True),))
        self.assertEqual(deposit_codes(foreign, load, research)[0], {})
        # Avec partage des chargements (`rapport-chargements-mp/1`), seule la place compte.
        shared = replace(state, profile=MP_LOAD_REPORT_PROFILE)
        self.assertEqual(deposit_codes(shared, load, research)[0], {})


class P6CrowdingTests(unittest.TestCase):
    """NBL-D158 : émigration qui surpeuple à coup sûr un monde observé (`surpopulation_a_l_arrivee`,
    `surpopulation_et_mine_hors_tranche`). R02 § IV.2 p. 15 et § VIII.1 p. 46 (émigration au poids 5) ; NBL-D53."""

    MIGRATE = Order("e", "A", Action.EMIGRATE, "A0", "N", amount=1)

    def test_without_overcrowding_rules_an_arrival_beyond_the_cap_is_refused(self):
        # Sans la surpopulation (v1, `trajet-ordinaire/1`), toute arrivée au-delà du plafond lève.
        observer = Fleet("FX", "A", "N", 1, 0, 0, True)
        for profile in (ROUTE_PROFILE, V1):
            for n in ({"owner": "A", "population": 12}, {"population": 12}, {"owner": "E", "population": 12}):
                state = p6_galaxy(profile, dict(n, cap=12), observer)
                with self.subTest(profile=profile.slice, n=n):
                    self.assertEqual(p6_levee(state, self.MIGRATE), "surpopulation_a_l_arrivee")
                    self.assertEqual(deposit_codes(state, self.MIGRATE)[0], {"surpopulation_a_l_arrivee": ("e",)})
            with self.subTest(profile=profile.slice):
                # Son propre départ de N fait la place : accepté, résolu (N garde 12 habitants).
                own = p6_galaxy(profile, {"owner": "A", "population": 12, "cap": 12, "industries": 10})
                leave = Order("f", "A", Action.EMIGRATE, "N", "E0", amount=1)
                self.assertEqual(deposit_codes(own, self.MIGRATE, leave)[0], {})
                self.assertEqual(record(played(own, self.MIGRATE, leave).final.worlds, "N").population, 12)
                # N à E, avec un budget publié (5 UP) : E peut en partir ou relever le plafond, lot accepté.
                other = p6_galaxy(profile, {"owner": "E", "population": 12, "cap": 12, "industries": 10}, observer)
                self.assertEqual(deposit_codes(other, self.MIGRATE)[0], {})

    def test_a_mine_of_another_player_without_budget_is_refused_where_overcrowding_exists(self):
        # v7 : N, mine d'E (capacité 2) à son plafond de 12, sans industrie : ni départ ni plafond relevé possible.
        observer = Fleet("FX", "A", "N", 1, 0, 0, True)
        n = {"owner": "E", "population": 12, "cap": 12, "mining_capacity": 2, "possession_turns": 3}
        state = p6_galaxy(PROBE_CAPTURE_PILOT_PROFILE, dict(n), observer)
        self.assertEqual(p6_levee(state, self.MIGRATE), "surpopulation_et_mine_hors_tranche")
        with fuzz.before_p6(state.profile):
            _, review = deposit_codes(state, self.MIGRATE)
        self.assertIn(Diagnostic("condition", "place_a_verifier_au_poids_5", ("e",)), review.diagnostics)
        errors, review = deposit_codes(state, self.MIGRATE)
        self.assertEqual(errors, {"surpopulation_et_mine_hors_tranche": ("e",)})
        self.assertNotIn("place_a_verifier_au_poids_5", {d.code for d in review.diagnostics})
        # Avec 10 industries et 5 MP, E dispose de 5 UP : la place reste à vérifier, lot accepté.
        rich = p6_galaxy(PROBE_CAPTURE_PILOT_PROFILE, dict(n, industries=10), observer)
        errors, review = deposit_codes(rich, self.MIGRATE)
        self.assertEqual(errors, {})
        self.assertIn(Diagnostic("condition", "place_a_verifier_au_poids_5", ("e",)), review.diagnostics)

    def test_an_order_refused_for_another_reason_does_not_count(self):
        # « A0 E 30 N » dépasse la population d'A0 : refusé ailleurs, il ne fait pas refuser « A0 E 1 N ».
        state = p6_galaxy(V1, {"owner": "A", "population": 11, "cap": 12})
        too_many = Order("g", "A", Action.EMIGRATE, "E0", "N", amount=30)
        errors, _ = deposit_codes(state, self.MIGRATE, too_many)
        self.assertNotIn("e", {i for ids in errors.values() for i in ids})


class P6FuzzTests(unittest.TestCase):
    """Fuzz de quatre tours joué avec le dépôt d'avant P6 (`before_p6`) puis le dépôt actuel.

    La résolution n'est pas touchée : chaque tour résolu avec le dépôt antérieur l'est à l'identique ; un refus
    qui change s'explique par un lot nouvellement refusé au dépôt qui, résolu seul, levait (`deposit_changes`).
    """

    def test_p6_refuses_only_lots_that_raised(self):
        seeds = 150
        for name, profile in (("fin-pilote-sans-tresors/1", V1), ("pilote-ordinaire/7", V7),
                              ("rapport-chargements-mp/1", MP_LOAD_REPORT_PROFILE)):
            with self.subTest(profile=name):
                with fuzz.before_p6(profile):
                    before = [fuzz.run_galaxy(profile, seed)[0] for seed in range(seeds)]
                # P7 (NBL-D160), postérieur, est mesuré à part (`P7FuzzTests`).
                with fuzz.before_p7(profile):
                    after = [fuzz.run_galaxy(profile, seed)[0] for seed in range(seeds)]
                    explain = lambda _, seed: fuzz.deposit_changes(profile, seed)  # noqa: E731
                    counts, broken = fuzz.compare_traces({name: before}, {name: after}, explain)
                    changes = [c for seed in range(seeds) for c in fuzz.deposit_changes(profile, seed)]
                self.assertEqual(broken, [])
                self.assertGreater(counts["refus_p6_changes"], 0)
                self.assertEqual(counts["refus_p6_changes_par_p6"], counts["refus_p6_changes"])
                self.assertGreater(counts["tours_resolus_candidat"], counts["tours_resolus_reference"])
                self.assertTrue(changes)
                # Chaque lot nouvellement refusé levait seul, et le tour avec les lots antérieurs aussi.
                self.assertFalse([c for c in changes if c[2] is None or c[3] is None])


# --- Lot P7 (NBL-D160 à NBL-D162) : budget du poids 1 plus bas que le budget publié ---------------------------------

P7_PROFILES = (CAPTURE_PROFILE, V6, V7, MP_LOAD_REPORT_PROFILE)
# N, à E : 10 habitants (plafond 12), 10 industries, 20 MP, 2 VI ; FA, 8 VC d'A en guerre (posture cachée au dépôt).
# Défense 2 × 2 = 4 : au poids 1, 4 des 10 UP sont bloquées ; le rapport d'E publie un budget de 10 UP.
P7_N = {"owner": "E", "industries": 10, "mp": 20, "vi": 2}


def p7_state(profile, **n):
    return galaxy(profile, {**P7_N, **n}, armed("FA", "A", 8))


def p7_deposit(state, *orders):
    """Erreurs du dépôt d'E : `GameTurns.submit`, sauf dans les profils des trésors (`validate` avec la CAR de la
    fiche), dont l'ouverture exige des registres."""
    if fuzz.static_treasures_supported(state.profile):
        return set(deposit_codes(state, *orders, player="E")[0])
    return submitted(state, "E", *orders)


def spend(ident, action, amount, target=None):
    return Order(ident, "E", action, "N", target, amount)


def applied(result, *idents):
    return [refused(result, ident) for ident in idents]


class P7BudgetTests(unittest.TestCase):
    """NBL-D160 : un lot dans le budget publié s'exécute dans le budget du poids 1, par poids (R02 § VIII.1 p. 46 :
    constructions et recherche au poids 3, plafond au poids 4, émigration au poids 5, industries au poids 6), puis
    dans l'ordre de saisie (NBL-D40) ; un ordre qui dépasse le reste est refusé en entier, sans dépense
    (`budget_du_poids_1_insuffisant`), et les suivants sont encore examinés. R02 § IV.7 pp. 21–22 ; NBL-D103."""

    def test_weight_comes_before_entry_order(self):
        for profile in P7_PROFILES:
            state = p7_state(profile)
            extra = (spend("d", Action.RAISE_POPULATION_CAP, 1) if engine.population_supported(profile)
                     else spend("d", Action.BUILD_VP, 1))
            # Saisie : l'industrie (poids 6, 4 UP) d'abord. 4 + 3 + 2 + 1 = 10 UP : le budget publié.
            orders = (spend("a", Action.BUILD_INDUSTRY, 1), spend("b", Action.RESEARCH_DEP, 3),
                      spend("c", Action.BUILD_VI, 2), extra)
            with self.subTest(profile=profile.slice):
                self.assertEqual(p7_deposit(state, *orders), set())
                with fuzz.before_p7(profile):
                    self.assertEqual(fuzz.outcome_of(state, orders, 0)[1], "budget_de_production_insuffisant")
                result = played(state, *orders)
                self.assertIn(Event("1", "blocage_industriel", "N", "E", amount=4), result.events)
                # Poids 3 : b (3) puis c (2) ; poids 4 : d (1) ; poids 6 : a (4) ne tient plus dans les 6 UP.
                self.assertEqual(applied(result, "a", "b", "c", "d"), [HIDDEN_BUDGET_REFUSAL, None, None, None])
                n = record(result.phase("6").worlds, "N")
                self.assertEqual((n.industries, n.vi, n.mp), (10, 4, 14))
                self.assertFalse([e for e in result.events if e.phase == "6" and e.subject == "N"])
                outcome = next(o for o in result.outcomes if o.id == "a")
                self.assertEqual((outcome.player, outcome.phase), ("E", "6"))

    def test_entry_order_within_a_weight_and_later_orders_still_examined(self):
        for profile in P7_PROFILES:
            first, second, third = (spend("e", Action.RESEARCH_DEP, 5), spend("f", Action.BUILD_VI, 2),
                                    spend("g", Action.BUILD_VP, 1))
            state = p7_state(profile)
            with self.subTest(profile=profile.slice):
                self.assertEqual(p7_deposit(state, first, second, third), set())
                # 5 UP, puis 2 refusées (7 > 6), puis 1 : 6 UP engagées.
                result = played(state, first, second, third)
                self.assertEqual(applied(result, "e", "f", "g"), [None, HIDDEN_BUDGET_REFUSAL, None])
                self.assertEqual(record(result.phase("3").worlds, "N").mp, 14)
                # Saisie inverse (rang dans le lot gelé) : 2, puis 5 refusées (7 > 6), puis 1.
                result = played(state, second, first, third)
                self.assertEqual(applied(result, "e", "f", "g"), [HIDDEN_BUDGET_REFUSAL, None, None])
                self.assertEqual(record(result.phase("3").worlds, "N").mp, 17)
                # Budget suffisant : rien ne dépend de l'ordre de saisie.
                calm = replace(state, fleets=(armed("FA", "A", 8, peaceful=True),))
                self.assertEqual(played(calm, first, second, third), played(calm, second, first, third))

    def test_beyond_the_published_budget_the_deposit_refuses_and_the_turn_still_raises(self):
        for profile in P7_PROFILES:
            state = p7_state(profile)
            orders = (spend("a", Action.RESEARCH_DEP, 6), spend("b", Action.BUILD_VI, 5))  # 11 UP > 10 publiées.
            with self.subTest(profile=profile.slice):
                self.assertIn("budget_connu_insuffisant", p7_deposit(state, *orders))
                self.assertEqual(fuzz.outcome_of(state, orders, 0)[1], "budget_de_production_insuffisant")

    def test_a_refused_emigration_leaves_population_and_stock(self):
        # Poids 5 : l'émigration (3 UP) vient après la recherche (4 UP) du poids 3 ; 4 + 3 > 6.
        for profile in P7_PROFILES:
            state = p7_state(profile)
            orders = (Order("m", "E", Action.EMIGRATE, "N", "E0", 3), spend("r", Action.RESEARCH_DEP, 4))
            with self.subTest(profile=profile.slice):
                self.assertEqual(p7_deposit(state, *orders), set())
                result = played(state, *orders)
                self.assertEqual(applied(result, "m", "r"), [HIDDEN_BUDGET_REFUSAL, None])
                n, e0 = record(result.phase("5").worlds, "N"), record(result.phase("5").worlds, "E0")
                self.assertEqual((n.population, n.mp, e0.population), (10, 16, 10))
                self.assertFalse([e for e in result.events if e.kind == "emigration"])

    def test_opening_overcrowding_deaths_lower_the_budget_like_a_blockade(self):
        # v7 : N, à E, 14 habitants pour 12 places, 14 industries, 20 MP, sans siège. Le rapport publie 14 UP ;
        # les pertes tirées à l'ouverture (au plus 2) peuvent ramener le budget à 12.
        state = galaxy(V7, {"owner": "E", "industries": 14, "mp": 20, "population": 14})
        order = spend("r", Action.RESEARCH_DEP, 13)
        self.assertEqual(submitted(state, "E", order), set())
        reasons = set()
        for seed in range(12):
            with fuzz.before_p7(V7):
                before = fuzz.outcome_of(state, (order,), seed)[1]
            result = played_seed(state, seed, order)
            budget = min(14, record(result.phase("initialisation").worlds, "N").population)
            reasons.add(refused(result, "r"))
            self.assertEqual(refused(result, "r"), None if budget >= 13 else HIDDEN_BUDGET_REFUSAL)
            self.assertEqual(before, None if budget >= 13 else "budget_de_production_insuffisant")
        self.assertEqual(reasons, {None, HIDDEN_BUDGET_REFUSAL})

    def test_profiles_of_the_rule(self):
        # La règle couvre les profils où le budget du poids 1 peut tomber sous le budget publié : blocage
        # (`capture-ordinaire/1` compris depuis NBL-D106) ou surpopulation d'ouverture. Sans l'un ni l'autre
        # (`trajet-ordinaire/1`, v1), le budget publié est celui du poids 1 et rien ne change.
        for name, profile in fuzz.PROFILES:
            self.assertEqual(engine.hidden_budget_supported(profile), name not in (
                "trajet-ordinaire/1", "fin-pilote-sans-tresors/1"), name)
        for profile in (engine.TREASURE_WEB_PROFILE, engine.ROBOTRON_COMBAT_PROFILE, engine.ROBOT_CARGO_PROFILE,
                        engine.WORLD_FIRE_PROFILE, engine.POPULATION_CARGO_PROFILE, engine.POPULATION_RIGHTS_PROFILE,
                        engine.POPULATION_CAPTURE_PROFILE, MISSIONARY_CONVERSION_PROFILE,
                        engine.MISSIONARY_CARGO_PROFILE, engine.MISSIONARY_WORLD_FIRE_PROFILE):
            self.assertTrue(engine.hidden_budget_supported(profile), profile.slice)

    def test_same_rule_in_robotron_cargo_and_missionary_profiles(self):
        # Profils non lançables où le code existe : même exécution partielle à la résolution (la garde du dépôt du
        # Robotron, inchangée, refuse déjà ce lot : `budget_sous_blocage_hors_tranche`).
        for profile in (engine.ROBOTRON_COMBAT_PROFILE, engine.ROBOT_CARGO_PROFILE, engine.WORLD_FIRE_PROFILE,
                        engine.POPULATION_RIGHTS_PROFILE, engine.POPULATION_CAPTURE_PROFILE,
                        MISSIONARY_CONVERSION_PROFILE):
            state = p7_extra_state(profile)
            orders = (spend("a", Action.BUILD_INDUSTRY, 1), spend("b", Action.RESEARCH_DEP, 3))
            with self.subTest(profile=profile.slice):
                with fuzz.before_p7(profile):
                    self.assertEqual(fuzz.outcome_of(state, orders, 0)[1], "budget_de_production_insuffisant")
                result = played(state, *orders)
                cost = engine.industry_cost("empereur", 1, conversion=False)
                self.assertEqual(applied(result, "a", "b"), [HIDDEN_BUDGET_REFUSAL if cost + 3 > 6 else None, None])


def played_seed(state, seed, *orders):
    result, refusal = fuzz.outcome_of(state, orders, seed)
    if refusal is not None:
        raise AssertionError(refusal)
    return result


def p7_extra_state(profile):
    """`p7_state` avec les registres que les profils Robotron, cargaison et Missionnaire exigent à l'ouverture."""
    state = p7_state(profile)
    extra = {}
    if engine.missionary_converts_supported(profile):
        extra["converts"] = ()
    if engine.robotron_robots_supported(profile):
        extra["robots"] = ()
    if engine.robotron_bomb_supported(profile):
        extra["bombs"] = engine.BombLedger((), ())
    if engine.population_cargo_supported(profile):
        extra["population_cargo"] = ()
    if engine.population_rights_supported(profile):
        extra["population_loading_grants"] = extra["population_unloading_grants"] = ()
    if engine.convert_cargo_supported(profile):
        extra["convert_cargo"] = ()
    if engine.robot_cargo_supported(profile):
        extra["robot_cargo"] = ()
    if engine.missionary_jihad_supported(profile):
        extra["jihad"] = engine.JihadLedger(())
    return replace(state, **extra)


class P7CheckpointTests(unittest.TestCase):
    """NBL-D162 : le point de reprise recalcule les refus du budget du poids 1 (`_valid_result_budget`), et le
    dossier de rejeu d'arbitrage redonne le même résultat."""

    def test_restore_recomputes_the_refusals_and_replay_matches(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from nebula import _checkpoint
        from nebula.arbitration_replay import capture_replay, replay
        from nebula.durable import DurableGame
        from nebula.publication import PublishedReport
        from nebula.turns import Mode
        from test_turns import H, TICK

        state = p7_state(V7)
        orders = (spend("a", Action.BUILD_INDUSTRY, 1), spend("b", Action.RESEARCH_DEP, 3))
        now = [H - TICK]
        clock = lambda: now[0]  # noqa: E731
        reports = tuple(PublishedReport(*fuzz.view_of(state, p.id)) for p in state.players)
        members = {"c-" + p.id: p.id for p in state.players}
        with TemporaryDirectory() as folder:
            path = Path(folder) / "p7.sqlite3"
            with DurableGame.create(path, members, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(state, H)) as game:
                self.assertIsNotNone(game.submit("c-E", state.turn, orders).receipt)
                now[0] = H
                game.close(state.turn)
                game.prepare_seed(state.turn, "7a" * 32)
                game.resolve(state.turn)
                game.publish(state.turn)
            with DurableGame.reopen(path, clock=clock) as game:  # La reprise recalcule les refus.
                app, plans, _ = game._read()
                result = app._publication._resolved[state.turn].result
                self.assertEqual(applied(result, "1:Ea", "1:Eb"), [HIDDEN_BUDGET_REFUSAL, None])
                self.assertEqual(replay(capture_replay(game, state.turn)), result)
                payload = _checkpoint.capture(app, plans)
        payload = payload if isinstance(payload, str) else payload.decode()
        restored, _ = _checkpoint.restore(payload, clock)
        self.assertEqual(restored._publication._resolved[state.turn].result, result)
        marked = '"reason":"budget_du_poids_1_insuffisant"'
        self.assertEqual(payload.count(marked), 1)
        for forged in ('"reason":"vc_insuffisants"', '"reason":null'):
            with self.subTest(forged=forged), self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                _checkpoint.restore(payload.replace(marked, forged), clock)
        # Hors de la règle, aucun refus de ce motif n'est admis : le même résultat sous un profil sans la règle.
        self.assertFalse(_checkpoint._valid_result_budget(replace(state, profile=engine.ROUTE_PROFILE),
                                                          app._turns[state.turn].batch.engine_batch.orders, result))


class P7FuzzTests(unittest.TestCase):
    """Fuzz de quatre tours joué sans P7 (`before_p7`) puis avec : aucun tour résolu ne change, et seuls les refus
    `budget_de_production_insuffisant` changent (`compare_traces(only={"p7"})`). P8, postérieur, est mesuré à part
    (`P8FuzzTests`) : le candidat est joué sous `before_p8`."""

    def test_p7_changes_only_turns_that_raised_the_budget(self):
        seeds = 150
        for name, profile in (("pilote-ordinaire/7", V7), ("rapport-chargements-mp/1", MP_LOAD_REPORT_PROFILE)):
            with self.subTest(profile=name):
                with fuzz.before_p7(profile):
                    before = [fuzz.run_galaxy(profile, seed)[0] for seed in range(seeds)]
                with fuzz.before_p8(profile):
                    after = [fuzz.run_galaxy(profile, seed)[0] for seed in range(seeds)]
                counts, broken = fuzz.compare_traces({name: before}, {name: after}, only={"p7"})
                self.assertEqual(broken, [])
                self.assertGreater(counts["refus_p7_reference"], 0)
                self.assertEqual(counts["refus_p7_changes"], counts["refus_p7_reference"])
                self.assertGreater(counts["tours_resolus_candidat"], counts["tours_resolus_reference"])
                self.assertFalse([e for trace in after for e in trace if e[2] == "budget_de_production_insuffisant"])



# -- Lot P8 (NBL-D163 à NBL-D169) : règles complètes du combat là où le profil refusait. --------------------------

def fire(ident, player, shooter, target, conditional=False):
    return Order(ident, player, Action.CONDITIONAL_FIRE if conditional else Action.FIRE, shooter, target)


def p8_check(test, state, orders, code, idle=3):
    """Refusé sous `before_p8` avec `code`, résolu ensuite, et les `idle` tours suivants sans ordre aussi."""
    with fuzz.before_p8(state.profile):
        test.assertEqual(fuzz.outcome_of(state, orders, 0)[1], code)
    result = played(state, *orders)
    p3_idle_turns(state, result, idle)
    return result


def where(fleet, *extra):
    """Monde et VC d'une flotte, et les champs `extra`."""
    return (fleet.world, fleet.vc, *(getattr(fleet, name) for name in extra))


def losses(result, fleet):
    return {e.kind: e.amount for e in result.events if e.phase == "14" and e.subject == fleet
            and e.kind.startswith("perte_")}


class P8CombatTests(unittest.TestCase):
    """NBL-D163 (classe (a)) : les règles des profils plus récents, là où le profil refusait. R02 § VII.1.2 p. 37
    (n arrondi au supérieur, pertes ⌈n × CD⌉), § VII.1.6 p. 41 (CDef de fuite divisé par deux ; « Si pendant sa fuite
    une flotte perd tous ses vaisseaux, […] son déplacement n'a donc pas lieu »), § VIII.1 p. 47 ; NBL-D11, NBL-D12,
    `combat-chaines/1`, `tirs-concentres/1`, `flottes-videes/1`, `fuite-directe/1`, `tirs-protections-mixtes/1`."""

    def state(self, profile, *fleets, **n):
        return galaxy(profile, n, *fleets)

    def test_a_fleet_emptied_by_a_shot_stays_as_an_envelope(self):
        # 8 VC à ATT 1 : n = 4 ; 2 VC à DEF 1 : CD 1, les 2 VC sont perdus (min(2, 4)).
        for profile, peaceful in ((V1, True), (ROUTE_PROFILE, True), (CAPTURE_PROFILE, False),
                                  (EXTENDED_PILOT_PROFILE, False), (MINING_CONVENTIONS_PROFILE, False)):
            state = self.state(profile, armed("FA", "A", 8, peaceful=peaceful), armed("FE", "E", 2, peaceful=peaceful))
            with self.subTest(profile=profile.slice):
                result = p8_check(self, state, (fire("a", "A", "FA", "FE"),), "combat_flotte_detruite_hors_tranche")
                self.assertEqual(losses(result, "FE"), {"perte_vc_combat": 2})
                self.assertEqual(record(result.phase("14").fleets, "FE").vc, 0)

    def test_a_direct_jump_flees_where_the_profile_had_no_flight(self):
        # 10 VC à ATT 1 : n = 5 ; la cible fuit, CD 1/2 : ⌈2,5⌉ = 3 VC perdus au lieu de 5 ; 7 VC arrivent à E0.
        for profile, peaceful in ((V1, True), (ROUTE_PROFILE, True), (CAPTURE_PROFILE, False)):
            state = self.state(profile, armed("FA", "A", 10, peaceful=peaceful),
                               armed("FE", "E", 10, peaceful=peaceful))
            orders = (fire("a", "A", "FA", "FE"), Order("e", "E", Action.MOVE, "FE", "E0"))
            with self.subTest(profile=profile.slice):
                result = p8_check(self, state, orders, "fuite_combat_hors_tranche")
                self.assertEqual(losses(result, "FE"), {"perte_vc_combat": 3})
                self.assertEqual(where(record(result.final.fleets, "FE")), ("E0", 7))

    def test_a_fleeing_fleet_emptied_does_not_move(self):
        # pilote-ordinaire/3 a la fuite directe, pas `flottes-videes/1` : 12 VC (n = 6), CD 1/2 : 3 pertes sur 2 VC.
        state = self.state(EXTENDED_PILOT_PROFILE, armed("FA", "A", 12), armed("FE", "E", 2))
        orders = (fire("a", "A", "FA", "FE"), Order("e", "E", Action.MOVE, "FE", "E0"))
        result = p8_check(self, state, orders, "fuite_flotte_detruite_hors_tranche")
        self.assertEqual(refused(result, "e"), "flotte_vide")
        self.assertEqual(where(record(result.phase("14").fleets, "FE")), ("N", 0))

    def test_several_shots_follow_chains_and_d11(self):
        # Deux tirs de puissance 0,5 sur 10 VC : D11 fait une seule perte (deux, arrondis séparément).
        for profile, peaceful, code in ((V1, True, "combat_multilateral_hors_tranche"),
                                        (CAPTURE_PROFILE, False, "tirs_concentres_hors_tranche")):
            state = self.state(profile, armed("FA", "A", 1, peaceful=peaceful), armed("FP", "P", 1, peaceful=peaceful),
                               armed("FE", "E", 10, peaceful=peaceful))
            orders = (fire("a", "A", "FA", "FE"), fire("p", "P", "FP", "FE"))
            with self.subTest(profile=profile.slice):
                result = p8_check(self, state, orders, code)
                self.assertIn(Event("14", "tir_concentre", "FE", "E", amount=2), result.events)
                self.assertEqual(losses(result, "FE"), {"perte_vc_combat": 1})

    def test_mixed_protections_follow_d12(self):
        # D12 : 5 VI et 2 VP, quatre pertes (8 VC, n = 4, DEF 1) : il reste 2 VI et 1 VP.
        for profile in (engine.PROTECTION_FIRE_PROFILE, MINING_CONVENTIONS_PROFILE, engine.COMBAT_PILOT_PROFILE):
            state = self.state(profile, armed("FA", "A", 8), owner="E", vi=5, vp=2)
            with self.subTest(profile=profile.slice):
                result = p8_check(self, state, (Order("a", "A", Action.FIRE_PROTECTIONS, "FA"),),
                                  "repartition_protections_mixtes_hors_tranche")
                n = record(result.phase("14").worlds, "N")
                self.assertEqual((n.vi, n.vp), (2, 1))
        # Le dépôt n'annonce plus la levée (`protections_mixtes_destruction_totale_a_verifier`).
        state = self.state(MINING_CONVENTIONS_PROFILE, armed("FA", "A", 8), owner="E", vi=5, vp=2)
        _, review = deposit_codes(state, Order("a", "A", Action.FIRE_PROTECTIONS, "FA"))
        self.assertTrue(review.accepted)
        self.assertNotIn("protections_mixtes_destruction_totale_a_verifier", {d.code for d in review.diagnostics})
        with fuzz.before_p8(state.profile):
            _, review = deposit_codes(state, Order("a", "A", Action.FIRE_PROTECTIONS, "FA"))
        self.assertIn("protections_mixtes_destruction_totale_a_verifier", {d.code for d in review.diagnostics})


class P8EmptyFleetTests(unittest.TestCase):
    """NBL-D164 (classe (c)) : un tir dont la flotte tireuse ou la cible n'a aucun vaisseau au poids 14 est sans effet
    sur sa cible, motivé (`flotte_vide`, `cible_vide`). Le tir d'une flotte armée sur une cible vide reste une agression
    (R02 § VII.1.3 p. 39, « Est considéré comme une agression tout tir » ; § VIII.1 p. 47, chaque acte de combat est noté
    avant les tirs conditionnels) ; celui d'une flotte vide ne tire pas et n'en est pas une (comme NBL-D148). R02
    § VII.1.1 p. 36 (ce sont les vaisseaux qui tirent et sont touchés), § VIII.1 p. 47."""

    def test_a_shot_at_a_published_envelope_is_without_effect(self):
        for profile, peaceful in ((V1, True), (ROUTE_PROFILE, True), (CAPTURE_PROFILE, False), (V7, False),
                                  (MP_LOAD_REPORT_PROFILE, False)):
            state = galaxy(profile, {}, armed("FA", "A", 4, peaceful=peaceful), envelope("FE", "E"))
            orders = (fire("a", "A", "FA", "FE"),)
            with self.subTest(profile=profile.slice):
                errors, review = deposit_codes(state, *orders)
                self.assertEqual(errors, {})
                self.assertIn(Diagnostic("condition", "cible_vide_au_rapport", ("a",)), review.diagnostics)
                result = p8_check(self, state, orders, "combat_flotte_vide_hors_tranche")
                self.assertEqual(refused(result, "a"), "cible_vide")
                self.assertFalse([e for e in result.events if e.phase == "14" and e.kind.startswith(("tir", "perte"))])

    def test_an_envelope_that_receives_ships_is_hit_as_before(self):
        # E transfère 2 VC de FX dans son enveloppe au poids 11 : le tir s'applique, comme avant P8.
        state = galaxy(V7, {}, armed("FA", "A", 4), envelope("FE", "E", peaceful=False), armed("FX", "E", 2))
        orders = (fire("a", "A", "FA", "FE"), Order("t", "E", Action.TRANSFER_VC, "FX", "FE", 2))
        with fuzz.before_p8(V7):
            before = played(state, *orders)
        self.assertEqual(played(state, *orders), before)
        self.assertEqual(losses(before, "FE"), {"perte_vc_combat": 2})

    def test_a_shot_at_an_envelope_is_an_aggression(self):
        # FE2 d'E tire sous condition sur FA : le tir de FA sur l'enveloppe d'E, sans effet sur elle, est une
        # agression et la déclenche (4 VC à ATT 1 : n = 2, CD 1, 2 pertes).
        state = galaxy(V7, {}, armed("FA", "A", 4), envelope("FE", "E", peaceful=False), armed("FE2", "E", 4))
        orders = (fire("a", "A", "FA", "FE"), fire("e", "E", "FE2", "FA", conditional=True))
        result = p8_check(self, state, orders, "combat_flotte_vide_hors_tranche")
        self.assertEqual([refused(result, "a"), refused(result, "e")], ["cible_vide", None])
        self.assertEqual(losses(result, "FA"), {"perte_vc_combat": 2})
        self.assertEqual(losses(result, "FE"), {})
        self.assertFalse([e for e in result.events if e.kind == "tir_flotte" and e.subject == "FA"])
        self.assertEqual(record(result.phase("14").fleets, "FA").vc, 2)

    def test_an_empty_shooter_is_not_an_aggression(self):
        # FA d'A n'a aucun vaisseau : son tir ne part pas (`flotte_vide`) et ne déclenche pas le tir conditionnel de FE.
        state = galaxy(V7, {}, envelope("FA", "A", peaceful=False), armed("FB", "A", 3), armed("FE", "E", 4))
        orders = (fire("a", "A", "FA", "FE"), fire("e", "E", "FE", "FB", conditional=True))
        result = p8_check(self, state, orders, "combat_flotte_vide_hors_tranche")
        self.assertEqual([refused(result, "a"), refused(result, "e")], ["flotte_vide", "condition_non_remplie"])
        self.assertEqual((losses(result, "FB"), losses(result, "FE")), ({}, {}))

    def test_a_shooter_emptied_by_its_own_transfers_is_without_effect(self):
        # A transfère ses 4 VC de FA vers FB au poids 11, puis FA tire : sans effet (`flotte_vide`, comme NBL-D148).
        state = galaxy(V7, {}, armed("FA", "A", 4), armed("FB", "A", 1), armed("FE", "E", 3))
        orders = (fire("a", "A", "FA", "FE"), Order("t", "A", Action.TRANSFER_VC, "FA", "FB", 4))
        result = p8_check(self, state, orders, "combat_flotte_vide_hors_tranche")
        self.assertEqual(refused(result, "a"), "flotte_vide")
        self.assertEqual(record(result.phase("14").fleets, "FE").vc, 3)


class P8FleeTests(unittest.TestCase):
    """NBL-D165 (classe (c)) : « Toute flotte qui était présente sur un monde et qui le quitte au tour suivant est
    considérée comme étant en fuite. La flotte n'est en fuite que sur le monde d'où elle part » (R02 § VII.1.6 p. 40) :
    un trajet fuit comme un saut direct, et la défense de fuite vaut aussi sous plusieurs tirs (D11)."""

    def test_a_route_flees_from_its_origin(self):
        # 10 VC (n = 5) sur 10 VC qui partent par N → E0 → A0 : 3 pertes ; 7 VC arrivent à A0.
        for profile in (V7, MP_LOAD_REPORT_PROFILE, EXTENDED_PILOT_PROFILE):
            state = galaxy(profile, {"owner": "A"}, armed("FA", "A", 10), armed("FE", "E", 10))
            orders = (fire("a", "A", "FA", "FE"), RouteOrder("e", "E", Action.ROUTE, "FE", path=("E0", "A0")))
            with self.subTest(profile=profile.slice):
                result = p8_check(self, state, orders, "fuite_combat_hors_tranche")
                self.assertEqual(losses(result, "FE"), {"perte_vc_combat": 3})
                self.assertEqual(where(record(result.phase("14").fleets, "FE")), ("A0", 7))

    def test_a_fleeing_target_under_several_shots_keeps_its_flight_defence(self):
        # 4 + 4 VC : D11, n = 4 ; CD 1/2 : 2 pertes (4 sans la fuite).
        for profile in (V7, MINING_CONVENTIONS_PROFILE):
            state = galaxy(profile, {}, armed("FA", "A", 4), armed("FP", "P", 4), armed("FE", "E", 10))
            orders = (fire("a", "A", "FA", "FE"), fire("p", "P", "FP", "FE"), Order("e", "E", Action.MOVE, "FE", "E0"))
            with self.subTest(profile=profile.slice):
                result = p8_check(self, state, orders, "fuite_combat_non_isole_hors_tranche")
                self.assertEqual(losses(result, "FE"), {"perte_vc_combat": 2})
                self.assertEqual(where(record(result.final.fleets, "FE")), ("E0", 8))


class P8TraversalTests(unittest.TestCase):
    """NBL-D166 (classe (c)) : R02 § VIII.1 p. 47, au poids 14, applique les dégâts (« phase 1 : on détruit les
    vaisseaux de protection »), puis la « Résolution des déplacements (Reste-t-il des vaisseaux à la flotte ?
    Embuscades) » : un trajet par un monde dont les protections sont visées lit l'état d'après ces tirs."""

    def test_a_route_through_a_world_whose_protections_are_destroyed_passes(self):
        # N, monde d'E à 1 VI : FA (4 VC) le détruit ; FB passe par N vers E0. Le dépôt de P6 l'admet (tir de l'auteur).
        for profile in (V7, MP_LOAD_REPORT_PROFILE, MINING_CONVENTIONS_PROFILE):
            state = galaxy(profile, {"owner": "E", "vi": 1}, armed("FA", "A", 4),
                           armed("FB", "A", 3, world="A0"))
            orders = (Order("a", "A", Action.FIRE_PROTECTIONS, "FA"),
                      RouteOrder("b", "A", Action.ROUTE, "FB", path=("N", "E0")))
            with self.subTest(profile=profile.slice):
                self.assertEqual(deposit_codes(state, *orders)[0], {})
                result = p8_check(self, state, orders, "traversee_monde_vise_hors_tranche", idle=1)
                self.assertEqual(record(result.phase("14").fleets, "FB").world, "E0")
                self.assertEqual(record(result.phase("14").worlds, "N").vi, 0)

    def test_protections_left_after_the_shot_still_raise_the_transit(self):
        state = galaxy(V7, {"owner": "E", "vi": 9}, armed("FA", "A", 4), armed("FB", "A", 3, world="A0"))
        orders = (Order("a", "A", Action.FIRE_PROTECTIONS, "FA"),
                  RouteOrder("b", "A", Action.ROUTE, "FB", path=("N", "E0")))
        with fuzz.before_d():
            self.assertEqual(fuzz.outcome_of(state, orders, 0)[1], "interaction_en_trajet_hors_tranche")
        # Lot Q, bloc D (NBL-D244) : les VI restants d'E embusquent FB à N.
        result, refusal = fuzz.outcome_of(state, orders, 0)
        self.assertIsNone(refusal)
        self.assertIn(("embuscade", "N"), {(e.kind, e.target) for e in result.events if e.subject == "FB"})


class P8AmbushTests(unittest.TestCase):
    """NBL-D167 (classe (c)) : « Si suite à une embuscade une flotte devient vide, elle est immobilisée et reste sur le
    monde où elle a subi l'embuscade. Elle devient alors soit neutre ou est capturée selon la situation » (R02 § VII.1.5
    p. 40)."""

    def test_a_fleet_emptied_by_an_ambush_stays_where_it_was_ambushed(self):
        # FE (20 VC d'E en guerre) sur N ; FB (1 VC d'A) va de A0 à E0 par N : CAtt doublé, FB est vidée sur N.
        for profile in (V7, MP_LOAD_REPORT_PROFILE, engine.COMBAT_PILOT_PROFILE):
            state = galaxy(profile, {}, armed("FE", "E", 20), armed("FB", "A", 1, world="A0"))
            orders = (RouteOrder("b", "A", Action.ROUTE, "FB", path=("N", "E0")),)
            with self.subTest(profile=profile.slice):
                result = p8_check(self, state, orders, "embuscade_flotte_detruite_hors_tranche")
                self.assertEqual(refused(result, "b"), "flotte_vide")
                self.assertEqual(where(record(result.phase("14").fleets, "FB"), "vt"), ("N", 0, 0))
                self.assertEqual([e.kind for e in result.events if e.subject == "FB" and e.phase == "14"],
                                 ["saut_trajet", "embuscade", "perte_vc_embuscade"])
                # À la capture, l'enveloppe suit le seul camp en guerre de N (D15).
                self.assertEqual(record(result.final.fleets, "FB").owner, "E")


class P8ProtectionConcentrationTests(unittest.TestCase):
    """NBL-D168 (classe (c)) : plusieurs flottes sur les protections d'un même monde additionnent leur puissance
    exacte (D11), la perte se répartit en VI et VP (D12), puis entre les tireurs au prorata (NBL-D60), VI et VP
    séparément, comme les tirs sur un monde de NBL-D147."""

    def test_two_players_on_the_same_protections(self):
        # 1 VC d'A et 1 VC de P (0,5 + 0,5) sur 3 VI d'E : une perte (deux arrondies séparément), au plus fort reste,
        # à égalité dans l'ordre des flottes : FA.
        for profile in (V7, MP_LOAD_REPORT_PROFILE, MINING_CONVENTIONS_PROFILE):
            state = galaxy(profile, {"owner": "E", "vi": 3}, armed("FA", "A", 1), armed("FP", "P", 1))
            orders = (Order("a", "A", Action.FIRE_PROTECTIONS, "FA"), Order("p", "P", Action.FIRE_PROTECTIONS, "FP"))
            with self.subTest(profile=profile.slice):
                result = p8_check(self, state, orders, "tirs_concentres_protections_hors_tranche")
                self.assertEqual(record(result.phase("14").worlds, "N").vi, 2)
                self.assertEqual([e for e in result.events if e.kind == "perte_vi_combat"],
                                 [Event("14", "perte_vi_combat", "N", "E", "FA", 1)])

    def test_the_deposit_still_refuses_two_shots_of_the_same_author(self):
        state = galaxy(V7, {"owner": "E", "vi": 3}, armed("FA", "A", 1), armed("FB", "A", 1))
        shots = (Order("a", "A", Action.FIRE_PROTECTIONS, "FA"), Order("b", "A", Action.FIRE_PROTECTIONS, "FB"))
        with fuzz.before_e():
            errors, _ = deposit_codes(state, *shots)
        self.assertEqual(errors, {"tirs_concentres_protections_hors_tranche": ("a", "b")})
        # Lot Q, bloc E (Q29, NBL-D254) : la base les résout (NBL-D168) ; le dépôt ne les refuse plus.
        self.assertEqual(deposit_codes(state, *shots)[0], {})
        self.assertIsNone(fuzz.outcome_of(state, shots, 0)[1])


class P8ProfilesTests(unittest.TestCase):
    def test_every_combat_profile_follows_the_complete_rules(self):
        profiles = {v for v in vars(engine).values() if isinstance(v, engine.Profile)}
        for profile in profiles:
            with self.subTest(profile=profile.slice):
                self.assertEqual(engine.combat_fallback_supported(profile), engine.duel_supported(profile))
        self.assertFalse(engine.combat_fallback_supported(engine.CONSTRUCTION_PROFILE))
        self.assertTrue(engine.combat_fallback_supported(V1))


class P8CheckpointTests(unittest.TestCase):
    """NBL-D169 : le point de reprise recalcule les tirs sans effet et vérifie le trajet arrêté par une embuscade
    (`_valid_result_combat_fallback`) ; le dossier de rejeu d'arbitrage redonne le même résultat."""

    def test_restore_recomputes_the_idle_shots_and_replay_matches(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from nebula import _checkpoint
        from nebula.arbitration_replay import capture_replay, replay
        from nebula.durable import DurableGame
        from nebula.publication import PublishedReport
        from nebula.turns import Mode
        from test_turns import H, TICK

        state = galaxy(V7, {}, armed("FA", "A", 4), envelope("FE", "E"))
        orders = (fire("a", "A", "FA", "FE"),)
        now = [H - TICK]
        clock = lambda: now[0]  # noqa: E731
        reports = tuple(PublishedReport(*fuzz.view_of(state, p.id)) for p in state.players)
        members = {"c-" + p.id: p.id for p in state.players}
        with TemporaryDirectory() as folder:
            path = Path(folder) / "p8.sqlite3"
            with DurableGame.create(path, members, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(state, H)) as game:
                self.assertIsNotNone(game.submit("c-A", state.turn, orders).receipt)
                now[0] = H
                game.close(state.turn)
                game.prepare_seed(state.turn, "8a" * 32)
                game.resolve(state.turn)
                game.publish(state.turn)
            with DurableGame.reopen(path, clock=clock) as game:
                app, plans, _ = game._read()
                result = app._publication._resolved[state.turn].result
                self.assertEqual(refused(result, "1:Aa"), "cible_vide")
                self.assertEqual(replay(capture_replay(game, state.turn)), result)
                payload = _checkpoint.capture(app, plans)
                batch = app._turns[state.turn].batch.engine_batch.orders
        payload = payload if isinstance(payload, str) else payload.decode()
        restored, _ = _checkpoint.restore(payload, clock)
        self.assertEqual(restored._publication._resolved[state.turn].result, result)
        marked = '"reason":"cible_vide"'
        self.assertEqual(payload.count(marked), 1)
        for forged in ('"reason":"flotte_vide"', '"reason":"condition_non_remplie"'):
            with self.subTest(forged=forged), self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                _checkpoint.restore(payload.replace(marked, forged), clock)
        # Hors de la règle, aucun tir de ce motif n'est admis.
        with fuzz.before_p8(V7):
            self.assertFalse(_checkpoint._valid_result_combat_fallback(state, batch, result))

    def test_a_route_stopped_by_an_ambush_must_end_on_the_ambush_world(self):
        from nebula import _checkpoint
        state = galaxy(V7, {}, armed("FE", "E", 20), armed("FB", "A", 1, world="A0"))
        orders = (RouteOrder("b", "A", Action.ROUTE, "FB", path=("N", "E0")),)
        result = played(state, *orders)
        self.assertTrue(_checkpoint._valid_result_combat_fallback(state, orders, result))
        moved = tuple(replace(f, world="E0") if f.id == "FB" else f for f in result.phase("14").fleets)
        phases = tuple(replace(frame, fleets=moved) if frame.phase == "14" else frame for frame in result.phases)
        self.assertFalse(_checkpoint._valid_result_combat_fallback(state, orders, replace(result, phases=phases)))
        with fuzz.before_p8(V7):
            self.assertFalse(_checkpoint._valid_result_combat_fallback(state, orders, result))

    def test_a_stopped_route_is_found_from_the_events_not_from_its_reason(self):
        # Contrefaçon : le trajet arrêté est déclaré appliqué, sans motif, et la flotte vide arrive à E0 avec un saut de
        # plus. L'embuscade et sa perte (1 VC sur 1 au cadre d'avant « 14 ») suffisent à le reconnaître arrêté.
        from nebula import _checkpoint
        state = galaxy(V7, {}, armed("FE", "E", 20), armed("FB", "A", 1, world="A0"))
        orders = (RouteOrder("b", "A", Action.ROUTE, "FB", path=("N", "E0")),)
        result = played(state, *orders)
        outcomes = tuple(replace(o, applied=True, reason=None) if o.id == "b" else o for o in result.outcomes)
        moved = tuple(replace(f, world="E0") if f.id == "FB" else f for f in result.phase("14").fleets)
        phases = tuple(replace(frame, fleets=moved) if frame.phase == "14" else frame for frame in result.phases)
        jump = (Event("14", "saut_trajet", "FB", "A", "E0"),)
        for forged in (replace(result, outcomes=outcomes),
                       replace(result, outcomes=outcomes, phases=phases, events=result.events + jump),
                       replace(result, events=result.events + jump)):
            with self.subTest(forged=forged.outcomes):
                self.assertFalse(_checkpoint._valid_result_combat_fallback(state, orders, forged))
            with fuzz.before_p8(V7), self.subTest(forged=forged.outcomes, before_p8=True):
                self.assertFalse(_checkpoint._valid_result_combat_fallback(state, orders, forged))

    def test_an_idle_shot_publishes_neither_a_shot_nor_a_loss(self):
        # Contrefaçon : pertes ajoutées à la cible d'un tir sans effet, au nom du tireur ou sur l'enveloppe visée.
        from nebula import _checkpoint
        for shooter, target, reason in ((envelope("FA", "A", peaceful=False), armed("FE", "E", 5), "flotte_vide"),
                                        (armed("FA", "A", 4), envelope("FE", "E", peaceful=False), "cible_vide")):
            state = galaxy(V7, {}, shooter, target)
            orders = (fire("a", "A", "FA", "FE"),)
            result = played(state, *orders)
            with self.subTest(reason=reason):
                self.assertEqual(refused(result, "a"), reason)
                self.assertTrue(_checkpoint._valid_result_combat_fallback(state, orders, result))
                hit = tuple(replace(f, vc=max(0, f.vc - 3)) if f.id == "FE" else f for f in result.phase("14").fleets)
                phases = tuple(replace(frame, fleets=hit) if frame.phase == "14" else frame
                               for frame in result.phases)
                for extra in ((Event("14", "perte_vc_combat", "FE", "E", "FA", 3),),
                              (Event("14", "tir_flotte", "FA", "A", "FE"),)):
                    self.assertFalse(_checkpoint._valid_result_combat_fallback(
                        state, orders, replace(result, events=result.events + extra, phases=phases)))
        # Sur l'enveloppe, même une perte sans auteur (tir concentré d'un tiers) est exclue.
        self.assertFalse(_checkpoint._valid_result_combat_fallback(state, orders, replace(
            result, events=result.events + (Event("14", "tir_concentre", "FE", "E", amount=2),))))


class P8FuzzTests(unittest.TestCase):
    """Fuzz de quatre tours joué sans P8 (`before_p8`) puis avec : aucun tour résolu ne change, seuls les refus de
    `P8_CODES` changent (`compare_traces(only={"p8"})`), et aucun ne subsiste."""

    def test_p8_changes_only_turns_that_raised_in_combat(self):
        seeds = 150
        for name, profile in (("fin-pilote-sans-tresors/1", V1), ("pilote-ordinaire/7", V7),
                              ("rapport-chargements-mp/1", MP_LOAD_REPORT_PROFILE)):
            with self.subTest(profile=name):
                with fuzz.before_p8(profile):
                    before = [fuzz.run_galaxy(profile, seed)[0] for seed in range(seeds)]
                # Les lots Q, blocs D et E, postérieurs, sont mesurés à part (`--seul-d`, `gardes_mesure.py --avant-e`).
                with fuzz.before_d(), fuzz.before_e():
                    after = [fuzz.run_galaxy(profile, seed)[0] for seed in range(seeds)]
                counts, broken = fuzz.compare_traces({name: before}, {name: after}, only={"p8"})
                self.assertEqual(broken, [])
                self.assertGreater(counts["refus_p8_reference"], 0)
                self.assertEqual(counts["refus_p8_changes"], counts["refus_p8_reference"])
                self.assertGreater(counts["tours_resolus_candidat"], counts["tours_resolus_reference"])
                self.assertFalse([e for trace in after for e in trace if e[2] in fuzz.P8_CODES])


if __name__ == "__main__":
    unittest.main()
