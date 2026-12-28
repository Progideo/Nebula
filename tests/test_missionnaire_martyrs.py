"""Sixième lot du Missionnaire : profil `missionnaire-penalites/1`.

R02 § VI.4 p. 29 (« Il perd un point par vaisseau, population ou par industrie
qu'il détruit en combat sauf s'il a déclaré le Jihad à cet adversaire » ;
« 2 points par martyr », « Un martyr est une population convertie tuée par un
autre joueur »), § VII.1.1 p. 36 (cibles des tirs ; tir sélectif des VP sur
convertis ou non-convertis), § VII.1.2 pp. 36–38 (résolution d'un tir),
§ VII.1.3 p. 38 (tirs conditionnels), § VIII.1 pp. 46–47 (poids 14, résolution
des combats). NBL-D11, NBL-D45 à NBL-D54, NBL-D56 à NBL-D61. Base
`missionnaire-deconversion/1`.

Le profil s'appelle `missionnaire-penalites/1` : aucune base ne tue de
population, les martyrs restent hors tranche (NBL-D61).
"""

from collections import Counter
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import random
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula._combat_turn import attack_power, split_grouped_loss
from nebula._report_html import _MOTIVES
from nebula.coloniser import (
    CATALOGUE, MISSIONARY_CONVERSION_PROFILE, MISSIONARY_DECONVERSION_PROFILE, MISSIONARY_EMIGRATION_PROFILE,
    MISSIONARY_PENALTIES_PROFILE, Action, Converts, Event, Fleet, InvalidTurn, Order, Outcome, Profile,
    UnsupportedScenario, action_supported, destruction_penalties,
)
from nebula.drafts import choices
from galaxie_simple import generate_galaxy
from nebula.galaxy import GalaxySpec
from nebula.knowledge import TotalFleet, project_report
from nebula.local_pilot import next_snapshot, provision_pilot
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from test_missionnaire_conversion import (
    MISSIONARY_CODES, Draws, following, motives, open_game, players_as_empire, prior_view,
    refusal_code, seeded_draws, setup as m3_setup, war,
)
from test_missionnaire_deconversion import (
    M5_CODES, PC, STATE as M5_STATE, deconversion_orders, deconversion_state, finish as m5_finish,
)
from test_missionnaire_emigration import M4_CODES
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from test_missionnaire_possession import DurableGame_reopen
from test_turns import H, REFEREE, TICK


PROFILE = MISSIONARY_PENALTIES_PROFILE
M5 = MISSIONARY_DECONVERSION_PROFILE
STATE = replace(M5_STATE, profile=PROFILE)
FIRE, CFIRE, PFIRE = Action.FIRE, Action.CONDITIONAL_FIRE, Action.FIRE_PROTECTIONS
PENALTY = "destructions_en_combat"


def setup(*fleets, converts=(), state=STATE, **worlds):
    """Carte de M3 (E0, J0, K0, M0, N, P0) sous le profil M6. M, J, K Missionnaires ; E, P Empereurs.

    Tous les joueurs ont ATT 1 (CAtt 50) et DEF 1 (CDef 100) : un VC touche une
    demi-cible et chaque touche détruit un vaisseau sans cargaison.
    """
    return m3_setup(*fleets, converts=converts, state=state, **worlds)


def finish(*orders, state=STATE, draws=None):
    return m5_finish(*orders, state=state, draws=draws if draws is not None else Draws(arrondi_conversion=3))


def submit_codes(state, player, orders):
    review = open_game(state).submit("compte-" + player.lower(), 4, orders).review
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


def penalty(result, ident):
    return motives(result, ident).get(PENALTY, 0)


def traces(result):
    return [e for e in result.events if e.kind == "destruction_du_missionnaire"]


def enabled(profile):
    return {name for name in dir(engine) if name.endswith("_supported")
            and name not in ("action_supported", "probe_cargo_supported") and getattr(engine, name)(profile)}


class ProfileTests(unittest.TestCase):
    def test_profile_is_m5_plus_the_penalties(self):
        self.assertEqual(enabled(PROFILE), enabled(M5) | {"missionary_penalties_supported"})
        # Aucun ordre nouveau : les tirs existent déjà ; seul le refus propre au Missionnaire tombe.
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(M5, a)})
        for action in (FIRE, CFIRE, PFIRE):
            self.assertTrue(action_supported(PROFILE, action))
            self.assertEqual(CATALOGUE[action].phase, "14")
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n not in ("COMPLETE_PROFILE", "CRUEL_PROFILE")] + [Profile()]
        for profile in profiles:
            # Le lot M7 (`missionnaire-jihad/1`) reprend tout M6.
            if profile not in (PROFILE, engine.MISSIONARY_JIHAD_PROFILE, engine.MISSIONARY_CARGO_PROFILE,
                               engine.MISSIONARY_WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.missionary_penalties_supported(profile))

    def test_earlier_missionary_profiles_still_refuse_missionary_fire_on_both_sides(self):
        scene = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), E0={"vp": 2})
        for profile in (MISSIONARY_CONVERSION_PROFILE, MISSIONARY_EMIGRATION_PROFILE, M5):
            state = replace(scene, profile=profile)
            for order in (Order("m-tir", "M", FIRE, "FM", "FE"), Order("m-cond", "M", CFIRE, "FM", "FE"),
                          Order("m-prot", "M", PFIRE, "FM")):
                with self.subTest(profile=profile.slice, action=order.action):
                    self.assertIn("tir_du_missionnaire_hors_tranche", submit_codes(state, "M", (order,)))
                    with self.assertRaisesRegex(UnsupportedScenario, "tir_du_missionnaire_hors_tranche"):
                        finish(order, state=state)

    def test_motive_label(self):
        self.assertEqual(_MOTIVES[PENALTY], "Destructions en combat")


class PenaltyTests(unittest.TestCase):
    """NBL-D59 : −1 point par vaisseau détruit par le Missionnaire, motif publié s'il n'est pas nul."""

    def scene(self, **worlds):
        # FM (4 VC de Miria, M) et FE (6 VC de Maxtor, E) en orbite d'E0, protégé par 2 VP.
        return setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), E0={"vp": 2, **worlds})

    def test_direct_fire(self):
        state = self.scene()
        order = Order("m-tir", "M", FIRE, "FM", "FE")
        self.assertEqual(submit_codes(state, "M", (order,)), set())
        result = finish(order, state=state)
        # 4 × 50 / 100 = 2 touches, DEF 100 % : 2 VC de FE détruits.
        self.assertIn(Event("14", "perte_vc_combat", "FE", "E", "FM", 2), result.events)
        self.assertEqual(traces(result), [Event("14", "destruction_du_missionnaire", "FM", "M", "FE", 2)])
        self.assertEqual(penalty(result, "M"), -2)
        # 40 + 5 (M0) + 0 + 0 − 2 ; aucun autre motif ne change.
        self.assertEqual(result.score("M").total, 43)
        self.assertEqual(motives(result, "M"), {"mondes_possedes": 5, "mondes_convertis": 0, "convertis": 0,
                                                PENALTY: -2})
        self.assertNotIn(PENALTY, motives(result, "E"))

    def test_conditional_fire_triggered_or_not(self):
        state = self.scene()
        conditional = Order("m-cond", "M", CFIRE, "FM", "FE")
        aggression = Order("e-tir", "E", FIRE, "FE", "FM")
        self.assertEqual(submit_codes(state, "M", (conditional,)), set())
        quiet = finish(conditional, state=state)
        self.assertIn(Outcome("m-cond", "M", "14", False, "condition_non_remplie"), quiet.outcomes)
        self.assertNotIn(PENALTY, motives(quiet, "M"))
        self.assertEqual(traces(quiet), [])
        # E tire sur FM : la riposte part sur les forces d'avant les tirs (4 VC → 2 touches).
        triggered = finish(conditional, aggression, state=state)
        self.assertIn(Outcome("m-cond", "M", "14", True), triggered.outcomes)
        self.assertIn(Event("14", "perte_vc_combat", "FM", "M", "FE", 3), triggered.events)
        self.assertEqual(penalty(triggered, "M"), -2)
        # Les vaisseaux que le Missionnaire perd ne lui coûtent rien.
        self.assertEqual(triggered.score("M").total, quiet.score("M").total - 2)

    def test_fire_on_protections(self):
        state = self.scene()
        order = Order("m-prot", "M", PFIRE, "FM")
        self.assertEqual(submit_codes(state, "M", (order,)), set())
        result = finish(order, state=state)
        self.assertIn(Event("14", "perte_vp_combat", "E0", "E", "FM", 2), result.events)
        self.assertEqual(traces(result), [Event("14", "destruction_du_missionnaire", "FM", "M", "E0", 2)])
        self.assertEqual(penalty(result, "M"), -2)
        # Les VI comptent comme des vaisseaux (R02 § VII.1.1 : « vaisseaux de protection »).
        vi = finish(order, state=setup(war("FM", "M", "E0", 4), E0={"vi": 1}))
        self.assertEqual(penalty(vi, "M"), -1)

    def test_cargo_lost_is_not_a_vessel(self):
        # FE : 2 VC, 4 VT, 4 MP (CAR 1, capacité 6). 2 touches × CD 4/3 → 3 vaisseaux, 1 MP perdue.
        state = setup(war("FM", "M", "E0", 4), Fleet("FE", "E", "E0", 2, 4, 4, False))
        result = finish(Order("m-tir", "M", FIRE, "FM", "FE"), state=state)
        lost = {e.kind: e.amount for e in result.events if e.subject == "FE" and e.kind.startswith("perte_")}
        self.assertEqual(lost, {"perte_vc_combat": 2, "perte_vt_combat": 1, "perte_mp_combat": 1})
        self.assertEqual(penalty(result, "M"), -3)

    def test_fire_on_another_missionary_costs_points_too(self):
        # Pas de Jihad dans ce profil : une autre Foi n'est pas une exception (M7).
        state = setup(war("FM", "M", "J0", 4), war("FJ", "J", "J0", 6))
        result = finish(Order("m-tir", "M", FIRE, "FM", "FJ"), Order("j-tir", "J", FIRE, "FJ", "FM"), state=state)
        self.assertEqual((penalty(result, "M"), penalty(result, "J")), (-2, -3))

    def test_jihad_extension_point(self):
        players = {p.id: p for p in STATE.players}
        ledger = (("M", "FM", "E", "FE", 2), ("M", "FM", "P", "P0", 1), ("E", "FE", "M", "FM", 3),
                  ("M", "FM2", None, "FN", 0))
        self.assertEqual(destruction_penalties(ledger, players), Counter({"M": -3}))
        # Lot M7 : les destructions contre la cible du Jihad ne coûtent rien (puis rapporteront 2 points).
        self.assertEqual(destruction_penalties(ledger, players, {"M": "E"}), Counter({"M": -1}))

    def test_other_classes_score_the_same(self):
        # Même flotte tirée par l'Empereur P au lieu du Missionnaire : P ne perd rien, E non plus.
        by_m = finish(Order("m-tir", "M", FIRE, "FM", "FE"), state=self.scene())
        by_p = finish(Order("p-tir", "P", FIRE, "FP", "FE"),
                      state=setup(war("FP", "P", "E0", 4), war("FE", "E", "E0", 6), E0={"vp": 2}))
        for ident in ("E", "J", "K", "P"):
            with self.subTest(player=ident):
                self.assertEqual(by_m.score(ident), by_p.score(ident))
        self.assertNotIn(PENALTY, motives(by_p, "P"))


class ConcentratedFireTests(unittest.TestCase):
    """NBL-D60 : perte commune répartie au prorata des puissances exactes, plus forts restes."""

    def test_split_primitive(self):
        self.assertEqual(split_grouped_loss(4, (("FM", 200), ("FP", 150))), {"FM": 2, "FP": 2})
        self.assertEqual(split_grouped_loss(3, (("FJ", 100), ("FM", 200))), {"FJ": 1, "FM": 2})
        # Égalité des restes : ordre des identifiants de flotte.
        self.assertEqual(split_grouped_loss(1, (("FM", 50), ("FJ", 50))), {"FJ": 1, "FM": 0})
        self.assertEqual(split_grouped_loss(0, (("FM", 50), ("FJ", 50))), {"FJ": 0, "FM": 0})
        for count, powers in ((7, (("A", 50), ("B", 130), ("C", 30))), (40, (("A", 1), ("B", 999)))):
            self.assertEqual(sum(split_grouped_loss(count, powers).values()), count)
        for bad in ((-1, (("A", 1),)), (1, (("A", 0),)), (1, (("A", -1), ("B", 3)))):
            with self.assertRaises(ValueError):
                split_grouped_loss(*bad)
        players = {p.id: p for p in STATE.players}
        self.assertEqual(attack_power(Fleet("X", "M", "E0", 4, 2, 0), players["M"]), 4 * 50 + 2 * 30)

    def test_missionary_and_emperor_on_the_same_fleet(self):
        # FM 4 VC (200) et FP 3 VC (150) sur FE 9 VC : 3,5 → 4 touches, 4 VC détruits.
        # Parts : 4 × 200 / 350 = 2,29 et 1,71 → 2 et 1, le reste va à FP (0,71 > 0,29).
        state = setup(war("FM", "M", "E0", 4), war("FP", "P", "E0", 3), war("FE", "E", "E0", 9))
        orders = (Order("m-tir", "M", FIRE, "FM", "FE"), Order("p-tir", "P", FIRE, "FP", "FE"))
        result = finish(*orders, state=state)
        self.assertIn(Event("14", "tir_concentre", "FE", "E", amount=2), result.events)
        self.assertIn(Event("14", "perte_vc_combat", "FE", "E", amount=4), result.events)
        self.assertEqual(traces(result), [Event("14", "destruction_du_missionnaire", "FM", "M", "FE", 2)])
        self.assertEqual(penalty(result, "M"), -2)
        self.assertNotIn(PENALTY, motives(result, "P"))

    def test_two_missionaries_and_a_tie(self):
        state = setup(war("FM", "M", "E0", 4), war("FJ", "J", "E0", 2), war("FE", "E", "E0", 9))
        result = finish(Order("m", "M", FIRE, "FM", "FE"), Order("j", "J", FIRE, "FJ", "FE"), state=state)
        self.assertEqual((penalty(result, "M"), penalty(result, "J")), (-2, -1))
        # 1 VC chacun : 0,5 + 0,5 → 1 touche ; restes égaux, FJ passe avant FM.
        tie = setup(war("FM", "M", "E0", 1), war("FJ", "J", "E0", 1), war("FE", "E", "E0", 9))
        result = finish(Order("m", "M", FIRE, "FM", "FE"), Order("j", "J", FIRE, "FJ", "FE"), state=tie)
        self.assertEqual((penalty(result, "M"), penalty(result, "J")), (0, -1))
        self.assertNotIn(PENALTY, motives(result, "M"))


class MartyrsOutsideTheSliceTests(unittest.TestCase):
    """NBL-D61 : aucun ordre de la base ne tue de population ; martyrs et tir sélectif hors tranche."""

    def test_population_killing_orders_are_refused_on_both_sides(self):
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 30), converts=(Converts("E0", "M", 4),))
        for order in (Order("e-bombe", "E", Action.DROP_BOMB, "FE"),
                      Order("e-robots", "E", Action.ROBOT_ATTACK, "FE", amount=1),
                      Order("e-pille", "E", Action.PLUNDER_WORLD, "E0")):
            with self.subTest(action=order.action):
                self.assertFalse(action_supported(PROFILE, order.action))
                codes = submit_codes(state, "E", (order,))
                self.assertTrue(codes & {"ordre_hors_tranche", "ordre_mal_forme_ou_non_autorise"}, codes)
                with self.assertRaises((UnsupportedScenario, InvalidTurn)):
                    finish(order, state=state)
        # Ni tir sur les populations ni tir sélectif des VP : aucune action de ce profil ne les nomme. Le lot R9
        # (`robotron-tirs/1`, NBL-D145) ajoute « F_f * P » et « F_f * I », hors de la chaîne du Missionnaire.
        self.assertFalse(any(a.value.endswith(("_populations", "_convertis", "_non_convertis", "_industries"))
                             and a.value.startswith("tir") and action_supported(PROFILE, a) for a in Action))

    def test_combat_never_changes_a_population(self):
        # Tous les tirs de la base sur un monde converti : populations et convertis intacts au poids 14.
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), war("FP", "P", "E0", 6),
                      E0={"vp": 2}, converts=(Converts("E0", "J", 4),))
        result = finish(Order("m", "M", PFIRE, "FM"), Order("e", "E", FIRE, "FE", "FP"),
                        Order("p", "P", CFIRE, "FP", "FE"), state=state)
        self.assertEqual({w.id: w.population for w in result.phase("13").worlds},
                         {w.id: w.population for w in result.phase("14").worlds})
        self.assertFalse(any("martyr" in label for label, _ in result.score("J").motives))

    def test_overpopulation_deaths_are_not_martyrs(self):
        # 14 habitants pour 10 places, dont 7 convertis de M : la surpopulation n'est pas un meurtre.
        state = setup(converts=(Converts("E0", "M", 7),), E0={"population": 14, "cap": 10, "vp": 1})
        result = finish(state=state, draws=Draws(surpopulation_categorie=lambda key, bound: bound - 1,
                                                 surpopulation=0, arrondi_conversion=3))
        self.assertIn(Event("initialisation", "mortalite_convertis", "E0", "M", amount=4), result.events)
        self.assertTrue(any(e.kind == "mortalite_convertis" for e in result.events))
        self.assertEqual(motives(result, "M"), {"mondes_possedes": 5, "mondes_convertis": 0, "convertis": 0})


class DepositTests(unittest.TestCase):
    def test_draft_offers_fire_to_the_missionary(self):
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), E0={"vp": 2})
        seen = (TotalFleet("FE", "E", "E0", 6),)
        for profile, expected in ((PROFILE, True), (M5, False)):
            offered = {c.action for c in choices(prior_view("M", replace(state, profile=profile)), "E0", profile,
                                                 foreign_fleets=seen, own_role="missionnaire")}
            with self.subTest(profile=profile.slice):
                self.assertEqual({FIRE, CFIRE, PFIRE} <= offered, expected)

    def test_preview_of_a_missionary_fire(self):
        from nebula.knowledge import preview
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6))
        view = prior_view("M", state)
        result = preview(view, PROFILE, (Order("m", "M", FIRE, "FM", "FE"),),
                         foreign_fleets=(TotalFleet("FE", "E", "E0", 6),))
        self.assertTrue(result.review.accepted)


class VisibilityTests(unittest.TestCase):
    """Le motif n'est publié qu'au Missionnaire ; la trace interne n'est publiée à personne."""

    def test_reports(self):
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6))
        result = finish(Order("m-tir", "M", FIRE, "FM", "FE"), state=state)
        own = project_report(result, prior_view("M", state))
        self.assertIn((PENALTY, -2), own.score.motives)
        for ident in ("E", "J", "K", "M", "P"):
            report = project_report(result, prior_view(ident, state))
            with self.subTest(player=ident):
                self.assertNotIn("destruction_du_missionnaire", repr(report))
                if ident != "M":
                    self.assertNotIn(PENALTY, repr(report))


class ReplayTests(unittest.TestCase):
    def test_replay_and_input_order(self):
        state = setup(war("FM", "M", "E0", 8), war("FJ", "J", "E0", 3), war("FP", "P", "E0", 5),
                      war("FE", "E", "E0", 12), war("FK", "K", "E0", 4), E0={"vp": 2},
                      converts=(Converts("E0", "J", 3),))
        orders = (Order("m", "M", FIRE, "FM", "FE"), Order("j", "J", FIRE, "FJ", "FE"),
                  Order("p", "P", FIRE, "FP", "FE"), Order("k", "K", PFIRE, "FK"),
                  Order("e", "E", CFIRE, "FE", "FM"))
        first = finish(*orders, state=state, draws=seeded_draws(7))
        self.assertEqual(first, finish(*orders, state=state, draws=seeded_draws(7)))
        self.assertEqual(first, finish(*reversed(orders), state=state, draws=seeded_draws(7)))
        self.assertEqual(first, finish(*orders[2:], *orders[:2], state=state, draws=seeded_draws(7)))
        # 16 VC sur FE : 8 touches ; parts 4 / 1,5 / 2,5, le reste à égalité va à FJ (avant FP).
        self.assertEqual({p: penalty(first, p) for p in "MJKP"}, {"M": -4, "J": -2, "K": -2, "P": 0})


class EqualityWithM5Tests(unittest.TestCase):
    """Sans tir du Missionnaire (et sans mort de converti par un joueur) : mêmes dépôts, même résultat que M5."""

    def test_same_deposits_and_results(self):
        rng = random.Random(20261218)
        compared = Counter()
        for seed in range(120):
            m6 = combat_state(rng, seed)
            m5 = replace(m6, profile=M5)
            app5, app6 = open_game(m5), open_game(m6)
            batch = []
            for p in m6.players:
                orders = deconversion_orders(rng, m6, p.id)
                if p.role != "missionnaire":
                    orders += fire_orders(rng, m6, p.id, tuple(orders))
                account = "compte-" + p.id.lower()
                r5, r6 = app5.submit(account, 4, orders), app6.submit(account, 4, orders)
                self.assertEqual(r5.review, r6.review)
                if r6.receipt is not None:
                    batch.extend(orders)
            compared["tirs_d_empereurs"] += sum(o.action in (FIRE, CFIRE, PFIRE) for o in batch)
            expected, expected_refusal = outcome(m5, tuple(batch), seed)
            actual, refusal = outcome(m6, tuple(batch), seed)
            with self.subTest(seed=seed):
                self.assertEqual(refusal, expected_refusal)
                if refusal is None:
                    self.assertEqual(replace(actual, profile=M5), expected)
                    compared["resolus"] += 1
        self.assertGreater(compared["resolus"], 50, compared)
        self.assertGreater(compared["tirs_d_empereurs"], 25, compared)


def combat_state(rng, seed):
    """`deconversion_state` de M5 sous le profil M6, avec une ou deux arènes.

    Dans une arène, deux à quatre joueurs parmi M, J, E et P ont une flotte en
    orbite du même monde, souvent assez grosse pour survivre aux tirs (la base
    refuse la destruction complète d'une flotte en orbite).
    """
    state = deconversion_state(rng, seed)
    fleets = list(state.fleets)
    # Surtout des mondes sans industrie : un tir y change le blocage IV.7, limite de la base.
    quiet = [w.id for w in state.worlds if not w.industries] or [w.id for w in state.worlds]
    for n in range(rng.randint(1, 2)):
        site = rng.choice(quiet) if rng.random() < 0.8 else rng.choice(state.worlds).id
        for owner in rng.sample(("M", "J", "E", "P"), rng.randint(2, 4)):
            fleets.append(Fleet(f"A{n}{owner}", owner, site, rng.choice((1, 2, 4, 8, 20, 40)), rng.randint(0, 2), 0,
                                rng.random() < 0.3))
    return replace(state, profile=PROFILE, fleets=tuple(sorted(fleets, key=lambda f: f.id)))


def fire_orders(rng, state, ident, taken=()):
    """Tirs directs, conditionnels et sur protections des flottes de `ident`, sans ordre exclusif déjà pris."""
    worlds = {w.id: w for w in state.worlds}
    busy = {o.subject for o in taken if CATALOGUE[o.action].exclusive}
    orders = []
    for f in state.fleets:
        if f.owner != ident or not (f.vc + f.vt) or f.id in busy or rng.random() < 0.25:
            continue
        site = worlds[f.world]
        if site.owner and site.industries and rng.random() < 0.9:
            continue  # Un tir y change le plus souvent le relevé IV.7 : limite de la base, au tour.
        armed = sum(g.vc + g.vt for g in state.fleets if g.world == f.world and g.owner is not None)
        # La base refuse la destruction complète d'une flotte en orbite : cible le plus souvent
        # assez grosse pour survivre à tous les tirs possibles (deux pertes par vaisseau tireur au pire).
        targets = [g.id for g in state.fleets if g.world == f.world and g.owner not in (None, ident) and g.vc + g.vt
                   and (3 * (g.vc + g.vt) > 2 * armed or rng.random() < 0.02)]
        roll = rng.random()
        if (site.owner not in (None, ident) and not site.mining_capacity and (site.vi or site.vp)
                and not (site.vi and site.vp) and roll < 0.3):
            orders.append(Order(f"{ident.lower()}-f{len(orders)}", ident, PFIRE, f.id))
        elif targets:
            action = FIRE if roll < 0.75 else CFIRE
            orders.append(Order(f"{ident.lower()}-f{len(orders)}", ident, action, f.id, rng.choice(targets)))
    return tuple(orders)


def outcome(state, orders, seed):
    try:
        return finish(*orders, state=state, draws=seeded_draws(seed)), None
    except (UnsupportedScenario, InvalidTurn) as error:
        return None, f"{type(error).__name__}:{error}"


def as_empire(state):
    """M5 sur le même instantané, Missionnaires joués en Empereurs et sans convertis : tirs admis partout."""
    return replace(players_as_empire(state), profile=M5, converts=())


def submit_with_retry(app, ident, orders):
    account = "compte-" + ident.lower()
    if app.submit(account, 4, orders).receipt is not None:
        return orders
    flagged = {i for d in app.submit(account, 4, orders).review.diagnostics if d.severity == "erreur"
               for i in d.orders}
    kept = tuple(o for o in orders if o.id not in flagged)
    return kept if kept and app.submit(account, 4, kept).receipt is not None else ()


class ThreeTurnFuzzTests(unittest.TestCase):
    """Aucun refus imputable à M6, ni au tour avec ordres, ni aux deux tours suivants sans ordre."""

    def test_three_turns_the_last_two_without_orders(self):
        rng = random.Random(20261219)
        stats = Counter()
        for seed in range(500):
            state = combat_state(rng, seed)
            app = open_game(state)
            batch = []
            for p in state.players:
                # Postures, sondages et PC de M5 ; pas d'émigration, que l'oracle sans convertis refuserait.
                orders = tuple(o for o in deconversion_orders(rng, state, p.id)
                               if o.action in (Action.SET_WAR, Action.SET_PEACE, Action.PROBE_VC, PC))
                batch.extend(submit_with_retry(app, p.id, orders + fire_orders(rng, state, p.id, orders)))
            batch = tuple(batch)
            roles = {p.id: p.role for p in state.players}
            stats["tirs_du_missionnaire_acceptes"] += sum(o.action in (FIRE, CFIRE, PFIRE)
                                                          and roles[o.player] == "missionnaire" for o in batch)
            result, refusal = outcome(state, batch, seed)
            with self.subTest(seed=seed, turn=4, refusal=refusal):
                if refusal is not None:
                    # Limite de la base : M5, Missionnaires joués en Empereurs, refuse le même lot.
                    self.assertNotIn(refusal_code(refusal), M5_CODES | M4_CODES | MISSIONARY_CODES)
                    _, base_refusal = outcome(as_empire(state), batch, seed)
                    self.assertEqual(refusal_code(base_refusal), refusal_code(refusal))
                    stats["tour_4_refus_de_la_base"] += 1
            if refusal is not None:
                continue
            stats["tour_4_resolus"] += 1
            for p in state.players:
                points = penalty(result, p.id)
                self.assertEqual(points, -sum(e.amount for e in traces(result) if e.player == p.id))
                if p.role != "missionnaire":
                    self.assertEqual(points, 0)
                stats["points_perdus"] -= points
            stats["missionnaires_penalises"] += sum(penalty(result, p.id) < 0 for p in state.players)
            stats["tirs_concentres_avec_missionnaire"] += sum(
                1 for e in result.events if e.kind == "tir_concentre"
                and any(t.target == e.subject for t in traces(result)))
            stats["protections_detruites_par_missionnaire"] += sum(
                e.amount for e in traces(result) if e.target in {w.id for w in state.worlds})
            current = state
            for turn, revision in ((5, "v5"), (6, "v6")):
                current = following(current, result, revision)
                result, refusal = outcome(current, (), seed)
                with self.subTest(seed=seed, turn=turn, refusal=refusal):
                    self.assertIsNone(refusal)
                if refusal is not None:
                    break
                self.assertEqual(traces(result), [])
                stats[f"tour_{turn}_resolus"] += 1
        self.assertGreater(stats["tour_4_resolus"], 350, stats)
        self.assertEqual(stats["tour_6_resolus"], stats["tour_4_resolus"], stats)
        for key in ("tirs_du_missionnaire_acceptes", "missionnaires_penalises", "tirs_concentres_avec_missionnaire",
                    "protections_detruites_par_missionnaire"):
            self.assertGreater(stats[key], 0, (key, stats))


def seen_game(state):
    """Comme `deposit_game` de M4, avec les flottes étrangères publiées (cibles de tir) et une horloge mobile."""
    reports = []
    for p in state.players:
        view = prior_view(p.id, state)
        seen = {w.id for w in view.worlds}
        reports.append(PublishedReport(view, tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt)
                                                   for f in state.fleets if f.owner != p.id and f.world in seen)))
    now = [H - TICK]
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players}, reports,
                    clock=lambda: now[0], mode=Mode.AUTOMATED)
    app.open(state, H)
    return app, now


class DurableTests(unittest.TestCase):
    def test_checkpoint_round_trip_and_next_turn(self):
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), E0={"vp": 2})
        app, now = seen_game(state)
        self.assertIsNotNone(app.submit("compte-m", 4, (Order("m-tir", "M", FIRE, "FM", "FE"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, Draws(arrondi_conversion=3))
        result = app._publication._resolved[4].result
        self.assertEqual(penalty(result, "M"), -2)
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(restored._publication._resolved[4].result.profile, PROFILE)
        self.assertIn((PENALTY, -2), restored.report("compte-m", 4).score.motives)
        nxt = following(state, result, "v5")
        self.assertEqual({p.id: p.score for p in nxt.players}["M"], 43)
        restored.open(nxt, H + timedelta(days=7))


class PilotTests(unittest.TestCase):
    """Pilote durable : deux flottes se rejoignent en trois tours, le Missionnaire tire au quatrième."""

    def test_pilot_meeting_then_missionary_fire(self):
        draft = generate_galaxy(GalaxySpec(6, 6, 12, 2), 0)
        roles = {"A": "missionnaire", "B": "empereur"}
        entries = tuple(ChosenEntry("compte-" + n.lower(), (EntryChoice(roles[n], n, v),), 0)
                        for n, v in zip(roles, (11, 12)))
        settings = StartSettings("martyrs", Resources(20, 20, 3, 9, 0), Resources(0, 0, 0, 0, 0),
                                 initial_rad=1, fleet_vc=1)
        self.assertEqual(draft.starts, ("3", "9"))
        start = freeze_start(draft, settings, entries, (("A", "3"), ("B", "9")))
        steps = {"A": ("1", "2", "4"), "B": ("7", "5", "4")}  # « 4 » est à trois sauts des deux départs.
        now = [H - TICK]
        clock = lambda: now[0]

        def play(game, turn, orders):
            for account, batch in orders.items():
                receipt = game.submit(account, turn, batch)
                self.assertIsNotNone(receipt.receipt, receipt.review)
            now[0] = H + timedelta(days=7 * (turn - 1))
            batch = game.close(turn)
            game.prepare_seed(turn, f"{40 + turn}" * 32)
            game.authorize(REFEREE, batch.reference, "Recette fictive")
            game.resolve(turn)

        def reopen(game, turn):
            game.publish(turn - 1)
            nxt = next_snapshot(game, turn - 1, f"p{turn}")
            now[0] = H + timedelta(days=7 * (turn - 1)) - TICK
            game.open(nxt, H + timedelta(days=7 * (turn - 1)))
            return nxt

        with TemporaryDirectory() as folder:
            path = Path(folder) / "penalites.sqlite3"
            with provision_pilot(path, start, PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                gather = tuple(Order(f"b-t{i}", "B", Action.TRANSFER_VC, f"9-{i}", "9-1", 1) for i in range(2, 6))
                play(game, 1, {"compte-a": (Order("a1", "A", Action.MOVE, "3-1", "1"),),
                               "compte-b": gather + (Order("b1", "B", Action.MOVE, "9-1", "7"),)})
            for turn in (2, 3):
                with DurableGame_reopen(path, clock) as game:
                    reopen(game, turn)
                    play(game, turn, {"compte-a": (Order(f"a{turn}", "A", Action.MOVE, "3-1", steps["A"][turn - 1]),),
                                      "compte-b": (Order(f"b{turn}", "B", Action.MOVE, "9-1", steps["B"][turn - 1]),)})
            with DurableGame_reopen(path, clock) as game:
                nxt = reopen(game, 4)
                self.assertEqual({(f.id, f.vc) for f in nxt.fleets if f.world == "4"}, {("3-1", 1), ("9-1", 5)})
                play(game, 4, {"compte-a": (Order("a-tir", "A", FIRE, "3-1", "9-1"),)})
            with DurableGame_reopen(path, clock) as game:
                game.publish(4)
                own = game.report("compte-a").score
                self.assertIn((PENALTY, -1), own.motives)
                self.assertNotIn(PENALTY, repr(game.report("compte-b")))
                final_turn = next_snapshot(game, 4, "p5")
                self.assertEqual({(f.id, f.vc) for f in final_turn.fleets if f.world == "4"},
                                 {("3-1", 1), ("9-1", 4)})
                self.assertEqual({p.id: p.score for p in final_turn.players}["A"], own.total)


if __name__ == "__main__":
    unittest.main()
