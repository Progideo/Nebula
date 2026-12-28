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
Voir docs/archives/parite-depot-resolution.md.
"""

from dataclasses import asdict, replace
import unittest

from nebula.partie.checkpoint import capture, restore
from nebula.partie.order_review.diagnostic import Diagnostic
from nebula.partie.order_review.review import validate
from nebula.regles.orders import COMPLETE_PROFILE, HIDDEN_BUDGET_REFUSAL, Action, Order, RouteOrder
from nebula.regles.result import Event, following_snapshot
from nebula.regles.state import Fleet, FrozenOrders, MiningWorld, World
from tests.aides import parties
from tests.aides.parties import avec, etat, rapport, resoudre
from tests.regles.test_blockade_turn import RESEARCH, STATE, a0, run, set_fleet
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record


def mine_of(state, ident="A0", capacity=1, turns=1):
    mine = MiningWorld(**{**asdict(record(state.worlds, ident)), "mining_capacity": capacity}, possession_turns=turns)
    return avec(state, worlds=tuple(mine if w.id == ident else w for w in state.worlds))


# Oracle R02 p. 22 sur une mine : A0, mine d'A de capacité 1 au compteur 1, 30 industries,
# 100 habitants, 25 MP, 3 VI, 1 VP ; FA, 2 VC d'A en paix (D07) ; FB, 10 VC de B en guerre.
MINE = mine_of(STATE)


def refused(result, ident="investir"):
    """NBL-D160 (lot P7) : motif de l'issue d'un ordre non appliqué, `None` s'il est appliqué."""
    outcome = next(o for o in result.outcomes if o.id == ident)
    return None if outcome.applied else outcome.reason


def following(state, result, revision):
    return following_snapshot(state, result, revision)


class MineBlockadeTests(unittest.TestCase):
    """NBL-D55 (1) : la mine bloquée suit le monde ordinaire, sans D13 dans `blocage-industriel/1`."""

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

    def test_with_d13_the_active_count_is_that_of_nbl_d51(self):
        result = run(state=replace(MINE, profile=COMPLETE_PROFILE))
        self.assertEqual((a0(result).mp, a0(result).active), (26, 25))

    def test_a_change_of_the_survey_during_the_turn_is_resumed_since_p2(self):
        # Une flotte en guerre qui arrive sur la mine change le relevé du poids 1 ; refus avant P2,
        # relevé repris depuis NBL-D103 (voir `VariableBlockadeTests`).
        arriving = set_fleet(set_fleet(MINE, "FB", world="N"), "FA", world="A0")
        arrival = Order("arrivee", "B", Action.MOVE, "FB", "A0")
        departure = Order("depart", "A", Action.EMIGRATE, "A0", "N", amount=1)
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

    def test_a_besieged_mine_no_longer_refuses_the_next_turn(self):
        # Limite de NBL-D55 levée : A0, mine d'A de capacité 1 au compteur 1, 10 industries,
        # 5 habitants (plafond 5), 3 MP, 1 VI ; 10 VC de B en guerre. Le siège ramène
        # l'activité à 0 et A0 extrait 1 MP (4 MP), avant comme après P4.
        state = avec(MINE, fleets=tuple(f for f in MINE.fleets if f.id != "FA"),
                        worlds=tuple(replace(w, industries=10, population=5, cap=5, mp=3, vi=1, vp=0)
                                     if w.id == "A0" else w for w in MINE.worlds))
        first = run(state=state)
        self.assertEqual((a0(first).mp, a0(first).active), (4, 0))
        # Depuis P4 : 5 habitants, 1 à l'extraction ; 4 industries possibles, toutes bloquées.
        second = idle_turns(state, first, 1)
        self.assertIn(Event("1", "blocage_industriel", "A0", "A", amount=4), second.events)
        self.assertEqual((a0(second).population, a0(second).mp, a0(second).active), (5, 5, 0))
        # Mêmes valeurs qu'avec D13 de `mines-population-locale/1`, et les tours suivants se résolvent.
        workforce = replace(state, profile=COMPLETE_PROFILE)
        self.assertEqual(a0(idle_turns(workforce, run(state=workforce), 1)), a0(second))
        later = idle_turns(state, first, 3)
        self.assertEqual((a0(later).mp, a0(later).active, a0(later).possession_turns), (7, 0, 5))


def empire(profile, *fleets, mine=False, **e0):
    """E0, monde d'E sans protection : 10 habitants, 10 industries, 20 MP ; P0 à P."""
    players = tuple(parties.joueur(p) for p in ("E", "P"))
    worlds = [World("E0", ("P0",), (1, 2), "E", 10, 20, 10, 20, 0, 0),
              World("P0", ("E0",), (2, 2), "P", 10, 20, 0, 0, 0, 0)]
    worlds[0] = replace(worlds[0], **e0)
    if mine:
        worlds[0] = MiningWorld(**{**asdict(replace(worlds[0], mining_capacity=2))}, possession_turns=3)
    return etat("parite", 4, "v4", profile, 12, players, tuple(worlds), tuple(fleets),
                    plunder_grants=(),
                    mp_loading_grants=(),
                    treasures=())


def settle(state, *orders):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, tuple(orders)), parties.tirages(0))


class CaptureRetakeTests(unittest.TestCase):
    """NBL-D55 (2) : le relevé est repris à l'étape de capture, comme NBL-D50."""

    def test_a_contested_neutralization_retakes_the_survey_too(self):
        # Deux camps en guerre sur E0 non protégé : neutre à la capture, plus de relevé.
        state = empire(COMPLETE_PROFILE, Fleet("FP", "P", "E0", 8, 0, 0, False),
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
    players = (parties.joueur("E"), parties.joueur("P", "pirate"))
    e0 = World("E0", ("P0",), (1, 2), "E", 10, 20, 10, 20, 0, 1, 0)
    if mine:
        e0 = MiningWorld(**asdict(replace(e0, mining_capacity=2, industries=4)), possession_turns=3)
    worlds = (e0, World("P0", ("E0",), (2, 2), "P", 10, 20, 0, 0, 0, 0))
    fleets = (Fleet("FE", "E", "E0", 6, 0, 0, True), Fleet("FP", "P", "E0", 12, 0, 0, False))
    return etat("parite", 4, "v4", profile, 12, players, worlds, fleets,
                    plunder_grants=(),
                    mp_loading_grants=(),
                    treasures=())


class PiracyRetakeTests(unittest.TestCase):
    """NBL-D55 (2) : le relevé est repris de même à l'étape du piratage automatique."""

    PROFILES = (COMPLETE_PROFILE, COMPLETE_PROFILE, COMPLETE_PROFILE)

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
        return run(*orders, state=state)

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
        state = avec(change(STATE, "A0", vi=0, vp=0), fleets=(Fleet("FB", "B", "N", 10, 0, 0, False),))
        world = a0(self.outcome(Order("arrivee", "B", Action.MOVE, "FB", "A0"), state=state))
        self.assertEqual((world.owner, world.active), ("B", 25))


# -- Lot P3 (NBL-D105) : règles complètes de capture là seulement où la base refuse. ---------------------

V6, V7 = COMPLETE_PROFILE, COMPLETE_PROFILE
# Profil qui porte toutes ces règles (D15, protections du neutre, `neutralisation-mines/1`).
COMPLETE = COMPLETE_PROFILE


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
    players = tuple(parties.joueur(p) for p in ("A", "E", "P"))
    return etat("parite-p3", 4, "v4", profile, 12, players, worlds, tuple(fleets),
                    plunder_grants=(),
                    mp_loading_grants=(),
                    treasures=())


def resolved(state, seed=0):
    result, refusal = parties.issue(state, (), seed)
    if refusal is not None:
        raise AssertionError(refusal)
    return result


def p3_idle_turns(state, result, count=3):
    """Les `count` tours suivants sans ordre : rend le dernier résultat (lève au premier refus)."""
    for turn in range(state.turn + 1, state.turn + 1 + count):
        state = following_snapshot(state, result, f"v{turn}")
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
        result = self.check((V6, COMPLETE_PROFILE, COMPLETE_PROFILE),
                            "enveloppe_tierce_sur_monde_protege_hors_tranche",
                            {"owner": "E", "vi": 2}, envelope("FV", "A"))
        self.assertEqual(self.fleet(result, "FV"), envelope("FV", "E", peaceful=False))
        self.assertEqual((record(result.final.worlds, "N").owner, record(result.final.worlds, "N").vi), ("E", 2))
        self.assertIn(Event("capture", "capture_flotte_vide", "FV", "E", "N"), result.events)

    def test_two_war_camps_leave_the_envelope_neutral(self):
        # N, à E, 10 habitants, sans protection ; FA (4 VC d'A) et FE (2 VC d'E) en guerre ; FV, enveloppe
        # de P. Deux camps : N est neutralisé (10 habitants, sans croissance) et FV devient neutre, en guerre.
        result = self.check((V6, COMPLETE_PROFILE), "enveloppe_plusieurs_camps_hors_tranche",
                            {"owner": "E"}, armed("FA", "A", 4), armed("FE", "E", 2), envelope("FV", "P"))
        self.assertEqual(self.fleet(result, "FV"), envelope("FV", None, peaceful=False))
        self.assertEqual((record(result.final.worlds, "N").owner, record(result.final.worlds, "N").population),
                         (None, 10))

    def test_a_captured_envelope_is_at_war_for_its_new_owner(self):
        # N, à E, sans protection ni flotte d'E en guerre ; FA (4 VC d'A) en guerre ; FV, enveloppe d'E en
        # paix. A prend N et FV ; FV ne reprend pas la paix de l'ancien propriétaire (D15).
        result = self.check((V6, COMPLETE_PROFILE, COMPLETE_PROFILE),
                            "posture_enveloppe_capturee_hors_tranche",
                            {"owner": "E"}, armed("FA", "A", 4), envelope("FV", "E"))
        self.assertEqual(self.fleet(result, "FV"), envelope("FV", "A", peaceful=False))
        self.assertEqual(record(result.final.worlds, "N").owner, "A")

    def test_an_envelope_on_an_uninhabited_world_goes_to_the_single_war_camp(self):
        # N neutre, sans population ; FA (4 VC d'A) en guerre ; FV, enveloppe d'E. A prend FV, en guerre ;
        # N reste neutre et vide.
        result = self.check((V6, COMPLETE_PROFILE), "enveloppe_monde_sans_population_hors_tranche",
                            {"population": 0}, armed("FA", "A", 4), envelope("FV", "E"))
        self.assertEqual(self.fleet(result, "FV"), envelope("FV", "A", peaceful=False))
        self.assertEqual((record(result.final.worlds, "N").owner, record(result.final.worlds, "N").population),
                         (None, 0))

    def test_neutral_protections_are_a_war_camp(self):
        # N neutre, sans population, 1 VI ; FA (4 VC d'A) en guerre ; FV, enveloppe d'E. Le VI du neutre et
        # FA font deux camps : FV devient neutre, en guerre ; N garde son VI. v7 porte D15, pas les
        # protections du neutre ; `neutralisation-mines/1` non plus.
        result = self.check((V7, COMPLETE_PROFILE, V6), "enveloppe_protection_neutre_hors_tranche",
                            {"population": 0, "vi": 1}, armed("FA", "A", 4), envelope("FV", "E"))
        self.assertEqual(self.fleet(result, "FV"), envelope("FV", None, peaceful=False))
        self.assertEqual((record(result.final.worlds, "N").owner, record(result.final.worlds, "N").vi), (None, 1))

    def test_a_disputed_mine_is_neutralized(self):
        # N, mine d'E (capacité 2, compteur 6), 10 habitants, 7 MP ; FA (4 VC d'A) et FE (2 VC d'E) en guerre.
        # N devient neutre : 10 habitants, 7 MP, capacité 2, sans compteur, ni croissance ni extraction.
        result = self.check((V6, V7, COMPLETE_PROFILE), "neutralisation_miniere_hors_tranche",
                            {"owner": "E", "mining_capacity": 2, "possession_turns": 6, "mp": 7},
                            armed("FA", "A", 4), armed("FE", "E", 2))
        n = record(result.final.worlds, "N")
        self.assertNotIsInstance(n, MiningWorld)
        self.assertEqual((n.owner, n.population, n.mp, n.mining_capacity), (None, 10, 7, 2))
        self.assertIn(Event("capture", "neutralisation_monde_dispute", "N", "E"), result.events)
        self.assertFalse(any(e.subject == "N" and e.kind in ("croissance", "extraction_mp") for e in result.events))


# -- Lot P5 (NBL-D106, NBL-D107) : profils anciens, là seulement où la base refuse. ---------------------


def played(state, *orders):
    result, refusal = parties.issue(state, orders, 0)
    if refusal is not None:
        raise AssertionError(refusal)
    return result


# -- Lot P6 (NBL-D156 à NBL-D159) : refus au dépôt des levées certaines par les seuls ordres de l'auteur. -------

V1 = COMPLETE_PROFILE


def deposit_codes(state, *orders, player="A", car=True):
    """Erreurs de `validate` sur la vue de `player` (rapport du tour précédent), CAR de la fiche ou sans CAR."""
    view, foreign = parties.vue(state, player)
    own_car = next(p.car for p in state.players if p.id == player) if car else None
    review = validate(view, state.profile, orders, foreign_fleets=foreign, own_car=own_car)
    return {d.code: d.orders for d in review.diagnostics if d.severity == "erreur"}, review


def submitted(state, player, *orders):
    """Erreurs du dépôt réel (`GameTurns.submit`), qui lit la CAR de la fiche du joueur."""
    from nebula.partie.turn_records import Mode
    from nebula.partie.turns import GameTurns
    from tests.partie.test_turns import H, TICK
    reports = tuple(rapport(*parties.vue(state, p.id)) for p in state.players)
    app = GameTurns({"c-" + p.id: p.id for p in state.players}, reports, clock=lambda: H - TICK, mode=Mode.AUTOMATED)
    app.open(state, H)
    review = app.submit("c-" + player, state.turn, orders).review
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


def p6_galaxy(profile, n, *fleets):
    """`galaxy`, avec 10 industries sur A0 : A dispose de 5 UP (5 MP) pour émigrer."""
    state = galaxy(profile, n, *fleets)
    return avec(state, worlds=tuple(replace(w, industries=10) if w.id == "A0" else w for w in state.worlds))


ROUTE_PROFILES = (COMPLETE_PROFILE, V1, COMPLETE_PROFILE, COMPLETE_PROFILE)


class P6TransitTests(unittest.TestCase):
    """NBL-D156 : un trajet par un monde observé, protégé et qui n'est pas à l'auteur, ou, sans embuscade, par un
    monde où une flotte d'un autre camp est publiée, lève toujours (`transit_outside_slice`, `plan_fleet_ambushes`).
    R02 § VIII.1 p. 47 (déplacements au poids 14) ; NBL-D70 (même contrôle dans la garde du Robotron)."""

    ROUTE = RouteOrder("r", "A", Action.ROUTE, "FA", path=("N", "E0"))

    def state(self, profile, n, *fleets):
        # FA (2 VC d'A) part d'A0 par N vers E0 ; FX (1 VC d'A) observe N.
        return p6_galaxy(profile, dict(n), Fleet("FA", "A", "A0", 2, 0, 0, True), Fleet("FX", "A", "N", 1, 0, 0, True),
                      *fleets)

    def test_own_world_unobserved_world_and_capturable_neutral_world_are_not_refused(self):
        for profile in ROUTE_PROFILES:
            with self.subTest(profile=profile.slice):
                # N à A, protégé : traversée admise et résolue.
                own = self.state(profile, {"owner": "A", "vi": 1})
                self.assertEqual(deposit_codes(own, self.ROUTE)[0], {})
                self.assertEqual(record(played(own, self.ROUTE).final.fleets, "FA").world, "E0")
                # N vu au tour précédent seulement : information cachée, lot accepté ; la résolution lève.
                hidden = self.state(profile, {"owner": "E", "vi": 1})
                view, foreign = parties.vue(hidden, "A")
                view = avec(view, worlds=tuple(replace(w, seen_turn=w.seen_turn - 1) if w.id == "N" else w
                                                  for w in view.worlds))
                self.assertTrue(validate(view, profile, (self.ROUTE,), foreign_fleets=foreign, own_car=1).accepted)
                # N neutre protégé, qu'A prend par émigration au poids 5 : traversée de son propre monde.
                migrate = Order("e", "A", Action.EMIGRATE, "A0", "N", amount=1)
                neutral = self.state(profile, {"vi": 1})
                self.assertEqual(deposit_codes(neutral, self.ROUTE, migrate)[0], {})
                result = played(neutral, self.ROUTE, migrate)
                self.assertEqual((record(result.final.worlds, "N").owner, record(result.final.fleets, "FA").world),
                                 ("A", "E0"))

    def test_a_fleet_the_lot_may_empty_crosses_nothing(self):
        # FA cède ses 2 VC à FX au poids 11 : la base la laisse sur place (`flotte_vide`), sans lever.
        state = self.state(V1, {"owner": "E", "vi": 1}, Fleet("FB", "A", "A0", 1, 0, 0, True))
        give = Order("t", "A", Action.TRANSFER_VC, "FA", "FB", amount=2)
        self.assertNotIn("interaction_en_trajet_hors_tranche", deposit_codes(state, self.ROUTE, give)[0])
        self.assertEqual(record(played(state, self.ROUTE, give).final.fleets, "FA").world, "A0")


class P6CrowdingTests(unittest.TestCase):
    """NBL-D158 : émigration qui surpeuple à coup sûr un monde observé (`surpopulation_a_l_arrivee`,
    `surpopulation_et_mine_hors_tranche`). R02 § IV.2 p. 15 et § VIII.1 p. 46 (émigration au poids 5) ; NBL-D53."""

    MIGRATE = Order("e", "A", Action.EMIGRATE, "A0", "N", amount=1)

    def test_an_order_refused_for_another_reason_does_not_count(self):
        # « A0 E 30 N » dépasse la population d'A0 : refusé ailleurs, il ne fait pas refuser « A0 E 1 N ».
        state = p6_galaxy(V1, {"owner": "A", "population": 11, "cap": 12})
        too_many = Order("g", "A", Action.EMIGRATE, "E0", "N", amount=30)
        errors, _ = deposit_codes(state, self.MIGRATE, too_many)
        self.assertNotIn("e", {i for ids in errors.values() for i in ids})


# --- Lot P7 (NBL-D160 à NBL-D162) : budget du poids 1 plus bas que le budget publié ---------------------------------

P7_PROFILES = (COMPLETE_PROFILE, V6, V7, COMPLETE_PROFILE)
# N, à E : 10 habitants (plafond 12), 10 industries, 20 MP, 2 VI ; FA, 8 VC d'A en guerre (posture cachée au dépôt).
# Défense 2 × 2 = 4 : au poids 1, 4 des 10 UP sont bloquées ; le rapport d'E publie un budget de 10 UP.
P7_N = {"owner": "E", "industries": 10, "mp": 20, "vi": 2}


def p7_state(profile, **n):
    return galaxy(profile, {**P7_N, **n}, armed("FA", "A", 8))


def p7_deposit(state, *orders):
    """Erreurs du dépôt d'E : `GameTurns.submit`, sauf dans les profils des trésors (`validate` avec la CAR de la
    fiche), dont l'ouverture exige des registres."""
    return set(deposit_codes(state, *orders, player="E")[0])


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
            extra = spend("d", Action.RAISE_POPULATION_CAP, 1)
            # Saisie : l'industrie (poids 6, 4 UP) d'abord. 4 + 3 + 2 + 1 = 10 UP : le budget publié.
            orders = (spend("a", Action.BUILD_INDUSTRY, 1), spend("b", Action.RESEARCH_DEP, 3),
                      spend("c", Action.BUILD_VI, 2), extra)
            with self.subTest(profile=profile.slice):
                self.assertEqual(p7_deposit(state, *orders), set())
                result = played(state, *orders)
                self.assertIn(Event("1", "blocage_industriel", "N", "E", amount=4), result.events)
                # Poids 3 : b (3) puis c (2) ; poids 4 : d (1) ; poids 6 : a (4) ne tient plus dans les 6 UP.
                self.assertEqual(applied(result, "a", "b", "c", "d"), [HIDDEN_BUDGET_REFUSAL, None, None, None])
                n = record(result.phase("6").worlds, "N")
                self.assertEqual((n.industries, n.vi, n.mp), (10, 4, 14))
                self.assertFalse([e for e in result.events if e.phase == "6" and e.subject == "N"])
                outcome = next(o for o in result.outcomes if o.id == "a")
                self.assertEqual((outcome.player, outcome.phase), ("E", "6"))


# -- Lot P8 (NBL-D163 à NBL-D169) : règles complètes du combat là où le profil refusait. --------------------------

def fire(ident, player, shooter, target, conditional=False):
    return Order(ident, player, Action.CONDITIONAL_FIRE if conditional else Action.FIRE, shooter, target)


def p8_check(test, state, orders, code, idle=3):
    """Refusé sous `before_p8` avec `code`, résolu ensuite, et les `idle` tours suivants sans ordre aussi."""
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
        for profile, peaceful in ((V1, True), (COMPLETE_PROFILE, True), (COMPLETE_PROFILE, False),
                                  (COMPLETE_PROFILE, False), (COMPLETE_PROFILE, False)):
            state = self.state(profile, armed("FA", "A", 8, peaceful=peaceful), armed("FE", "E", 2, peaceful=peaceful))
            with self.subTest(profile=profile.slice):
                result = p8_check(self, state, (fire("a", "A", "FA", "FE"),), "combat_flotte_detruite_hors_tranche")
                self.assertEqual(losses(result, "FE"), {"perte_vc_combat": 2})
                self.assertEqual(record(result.phase("14").fleets, "FE").vc, 0)

    def test_a_direct_jump_flees_where_the_profile_had_no_flight(self):
        # 10 VC à ATT 1 : n = 5 ; la cible fuit, CD 1/2 : ⌈2,5⌉ = 3 VC perdus au lieu de 5 ; 7 VC arrivent à E0.
        for profile, peaceful in ((V1, True), (COMPLETE_PROFILE, True), (COMPLETE_PROFILE, False)):
            state = self.state(profile, armed("FA", "A", 10, peaceful=peaceful),
                               armed("FE", "E", 10, peaceful=peaceful))
            orders = (fire("a", "A", "FA", "FE"), Order("e", "E", Action.MOVE, "FE", "E0"))
            with self.subTest(profile=profile.slice):
                result = p8_check(self, state, orders, "fuite_combat_hors_tranche")
                self.assertEqual(losses(result, "FE"), {"perte_vc_combat": 3})
                self.assertEqual(where(record(result.final.fleets, "FE")), ("E0", 7))

    def test_a_fleeing_fleet_emptied_does_not_move(self):
        # pilote-ordinaire/3 a la fuite directe, pas `flottes-videes/1` : 12 VC (n = 6), CD 1/2 : 3 pertes sur 2 VC.
        state = self.state(COMPLETE_PROFILE, armed("FA", "A", 12), armed("FE", "E", 2))
        orders = (fire("a", "A", "FA", "FE"), Order("e", "E", Action.MOVE, "FE", "E0"))
        result = p8_check(self, state, orders, "fuite_flotte_detruite_hors_tranche")
        self.assertEqual(refused(result, "e"), "flotte_vide")
        self.assertEqual(where(record(result.phase("14").fleets, "FE")), ("N", 0))


class P8EmptyFleetTests(unittest.TestCase):
    """NBL-D164 (classe (c)) : un tir dont la flotte tireuse ou la cible n'a aucun vaisseau au poids 14 est sans effet
    sur sa cible, motivé (`flotte_vide`, `cible_vide`). Le tir d'une flotte armée sur une cible vide reste une agression
    (R02 § VII.1.3 p. 39, « Est considéré comme une agression tout tir » ; § VIII.1 p. 47, chaque acte de combat est noté
    avant les tirs conditionnels) ; celui d'une flotte vide ne tire pas et n'en est pas une (comme NBL-D148). R02
    § VII.1.1 p. 36 (ce sont les vaisseaux qui tirent et sont touchés), § VIII.1 p. 47."""

    def test_a_shot_at_a_published_envelope_is_without_effect(self):
        for profile, peaceful in ((V1, True), (COMPLETE_PROFILE, True), (COMPLETE_PROFILE, False), (V7, False),
                                  (COMPLETE_PROFILE, False)):
            state = galaxy(profile, {}, armed("FA", "A", 4, peaceful=peaceful), envelope("FE", "E"))
            orders = (fire("a", "A", "FA", "FE"),)
            with self.subTest(profile=profile.slice):
                errors, review = deposit_codes(state, *orders)
                self.assertEqual(errors, {})
                self.assertIn(Diagnostic("condition", "cible_vide_au_rapport", ("a",)), review.diagnostics)
                result = p8_check(self, state, orders, "combat_flotte_vide_hors_tranche")
                self.assertEqual(refused(result, "a"), "cible_vide")
                self.assertFalse([e for e in result.events if e.phase == "14" and e.kind.startswith(("tir", "perte"))])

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
        for profile in (V7, COMPLETE_PROFILE, COMPLETE_PROFILE):
            state = galaxy(profile, {"owner": "A"}, armed("FA", "A", 10), armed("FE", "E", 10))
            orders = (fire("a", "A", "FA", "FE"), RouteOrder("e", "E", Action.ROUTE, "FE", path=("E0", "A0")))
            with self.subTest(profile=profile.slice):
                result = p8_check(self, state, orders, "fuite_combat_hors_tranche")
                self.assertEqual(losses(result, "FE"), {"perte_vc_combat": 3})
                self.assertEqual(where(record(result.phase("14").fleets, "FE")), ("A0", 7))

    def test_a_fleeing_target_under_several_shots_keeps_its_flight_defence(self):
        # 4 + 4 VC : D11, n = 4 ; CD 1/2 : 2 pertes (4 sans la fuite).
        for profile in (V7, COMPLETE_PROFILE):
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
        for profile in (V7, COMPLETE_PROFILE, COMPLETE_PROFILE):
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
        # Lot Q, bloc D (NBL-D244) : les VI restants d'E embusquent FB à N.
        result, refusal = parties.issue(state, orders, 0)
        self.assertIsNone(refusal)
        self.assertIn(("embuscade", "N"), {(e.kind, e.target) for e in result.events if e.subject == "FB"})


class P8AmbushTests(unittest.TestCase):
    """NBL-D167 (classe (c)) : « Si suite à une embuscade une flotte devient vide, elle est immobilisée et reste sur le
    monde où elle a subi l'embuscade. Elle devient alors soit neutre ou est capturée selon la situation » (R02 § VII.1.5
    p. 40)."""

    def test_a_fleet_emptied_by_an_ambush_stays_where_it_was_ambushed(self):
        # FE (20 VC d'E en guerre) sur N ; FB (1 VC d'A) va de A0 à E0 par N : CAtt doublé, FB est vidée sur N.
        for profile in (V7, COMPLETE_PROFILE, COMPLETE_PROFILE):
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


class P8CheckpointTests(unittest.TestCase):
    """NBL-D169 : le point de reprise recalcule les tirs sans effet et vérifie le trajet arrêté par une embuscade
    (`_valid_result_combat_fallback`) ; le dossier de rejeu d'arbitrage redonne le même résultat."""

    def test_restore_recomputes_the_idle_shots_and_replay_matches(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from nebula.partie.arbitration_replay import capture_replay, replay
        from nebula.partie.durable import DurableGame
        from nebula.partie.turn_records import Mode
        from tests.partie.test_turns import H, TICK

        state = galaxy(V7, {}, armed("FA", "A", 4), envelope("FE", "E"))
        orders = (fire("a", "A", "FA", "FE"),)
        now = [H - TICK]
        clock = lambda: now[0]  # noqa: E731
        reports = tuple(rapport(*parties.vue(state, p.id)) for p in state.players)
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
                payload = capture(app, plans)
        payload = payload if isinstance(payload, str) else payload.decode()
        restored, _ = restore(payload, clock)
        self.assertEqual(restored._publication._resolved[state.turn].result, result)
        marked = '"reason":"cible_vide"'
        self.assertEqual(payload.count(marked), 1)

    def test_an_idle_shot_publishes_neither_a_shot_nor_a_loss(self):
        # Contrefaçon : pertes ajoutées à la cible d'un tir sans effet, au nom du tireur ou sur l'enveloppe visée.
        for shooter, target, reason in ((envelope("FA", "A", peaceful=False), armed("FE", "E", 5), "flotte_vide"),
                                        (armed("FA", "A", 4), envelope("FE", "E", peaceful=False), "cible_vide")):
            state = galaxy(V7, {}, shooter, target)
            orders = (fire("a", "A", "FA", "FE"),)
            result = played(state, *orders)
            with self.subTest(reason=reason):
                self.assertEqual(refused(result, "a"), reason)


if __name__ == "__main__":
    unittest.main()
