"""Lot C4 de la cargaison de populations : profil `cargaison-populations/3`, déchargement sur un monde sans population,
qui le prend.

R02 § V.3 p. 24 (pour décharger des populations, « soit être en présence d'un monde n'ayant aucune population (ni
même un robot). Dans ce dernier cas, le monde sera capturé » ; « Le déchargement ne peut donc pas servir d'arme pour
envahir quelqu'un »), § VIII.1 p. 46 (poids 5 : « Les populations et robots déchargés par les flottes sont comptées
comme des populations émigrées », puis « Résolution des conflits issus de l'émigration »), § IV.2 p. 15 et § VII.4
p. 44 (un monde neutre est pris par le seul arrivant ou le plus nombreux, avec ses protections ; égalité : il reste
neutre ; « Un monde sans population est toujours neutre »), § IV.6 p. 21 (au plus 10 au-delà de la limite).
NBL-D125 à NBL-D128.
"""

from collections import Counter
from dataclasses import asdict, replace
from datetime import timedelta
import json
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula.coloniser import (
    POPULATION_CAPTURE_PROFILE, POPULATION_RIGHTS_PROFILE, Action, BombLedger, Order, action_supported, resolve_turn,
)
from nebula.drafts import choices
from nebula.knowledge import carried_population
import test_cargaison_declarations as c3
import test_cargaison_populations as c1
import test_robotron_combat as r2
from test_missionnaire_conversion import seeded_draws, war
from test_turns import H, TICK


PROFILE = POPULATION_CAPTURE_PROFILE
BASE = POPULATION_RIGHTS_PROFILE
LOAD, UNLOAD = Action.LOAD_POPULATION, Action.UNLOAD_POPULATION
# Carte de C3 (voir `test_cargaison_declarations`) : E0 (Empereur E), J0 et K0 (Robotrons J et K) humains, 10
# habitants, plafond 20 ; M0 (Robotron M) et P0 (Empereur P) robotisés ; N neutre, ici vidé (0 habitant,
# plafond 20). Liaisons : M0–E0, M0–J0, M0–N, E0–N, E0–P0, N–K0. CAR 1 pour tous.
STATE = replace(c3.STATE, game="cargaison-capture", profile=PROFILE)


def setup(*fleets, cargo=(), cp=(), dp=(), state=STATE, **worlds):
    worlds = {"N": {"population": 0}, **worlds}
    return c3.setup(*fleets, cargo=cargo, cp=cp, dp=dp, state=state, **worlds)


finish, refusal, load, unload, cargo, population, kinds, reason = (
    c1.finish, c1.refusal, c1.load, c1.unload, c1.cargo, c1.population, c1.kinds, c1.reason)
deposit, conditions, report = c3.deposit, c3.conditions, c3.report


def emigrate(ident, player, source, target, amount):
    return Order(ident, player, Action.EMIGRATE, source, target, amount)


def world(result, phase, ident):
    return next(w for w in result.phase(phase).worlds if w.id == ident)


def final(result, ident):
    return next(w for w in result.final.worlds if w.id == ident)


# --- Profil -------------------------------------------------------------------------------------------------


class ProfileTests(unittest.TestCase):
    def test_profile_is_c3_plus_the_capture(self):
        self.assertEqual(r2.enabled(PROFILE), r2.enabled(BASE) | {"robotron_population_capture_supported",
                                                                  "population_capture_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)})
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n != "COMPLETE_PROFILE"] + [engine.Profile()]
        self.assertGreater(len(profiles), 97)
        for profile in profiles:
            # Le lot R8 (`robotron-cargaison/1`, NBL-D136) reprend ce profil.
            if profile not in (PROFILE, engine.ROBOT_CARGO_PROFILE, engine.WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.population_capture_supported(profile))
                    self.assertFalse(engine.robotron_population_capture_supported(profile))

    def test_c3_keeps_its_refusals(self):
        # NBL-D125 : `cargaison-populations/2` reste identique (refus motivé, refus au dépôt).
        state = setup(war("FE", "E", "N", 4), cargo=(("FE", 4),), state=replace(STATE, profile=BASE))
        result = finish(unload("d", "E", "FE"), state=state)
        self.assertEqual((reason(result, "d"), cargo(result), final(result, "N").owner),
                         ("possession_au_poids_5_requise", {"FE": 4}, None))
        self.assertIn("cargaison_populations_monde_neutre_hors_tranche", deposit(state, "E", unload("d", "E", "FE")))

    def test_same_format_as_c3(self):
        # NBL-D125 : aucun champ nouveau ; l'instantané et le point de reprise ont les champs de `/2`.
        fe = war("FE", "E", "N", 4)
        here, there = setup(fe, cargo=(("FE", 4),)), setup(fe, cargo=(("FE", 4),), state=replace(STATE, profile=BASE))
        self.assertEqual(set(_checkpoint._encode_extra(here)), set(_checkpoint._encode_extra(there)))
        self.assertEqual(set(asdict(finish(state=here))) , set(asdict(finish(state=there))))


# --- Prise du monde (poids 5) -------------------------------------------------------------------------------


class CaptureTests(unittest.TestCase):
    def test_unloading_on_an_empty_neutral_world_takes_it_with_its_protections(self):
        # § V.3 p. 24 : FE (E, 4 VC) porte 4 non-convertis sur N, neutre, sans population, 3 VI et 2 VP : E prend N
        # au poids 5 avec ses protections (§ VII.4 p. 44, « capturé avec ses protections par émigration »).
        state = setup(war("FE", "E", "N", 4), cargo=(("FE", 4),), N={"population": 0, "vi": 3, "vp": 2})
        result = finish(unload("d", "E", "FE"), state=state)
        n5 = world(result, "5", "N")
        self.assertEqual((n5.owner, n5.population, n5.vi, n5.vp), ("E", 4, 3, 2))
        self.assertEqual(cargo(result), {})
        self.assertEqual(kinds(result, "dechargement_populations"), [("FE", "E", "N", 4)])
        self.assertEqual(kinds(result, "capture_emigration"), [("N", "E", None, None)])
        self.assertEqual((final(result, "N").owner, final(result, "N").population), ("E", 4))
        # x est une quantité : 2 déchargés, 2 restent à bord ; le monde est pris quand même.
        result = finish(unload("d", "E", "FE", 2), state=state)
        self.assertEqual((cargo(result), world(result, "5", "N").owner, population(result, "5", "N")),
                         ({"FE": 2}, "E", 2))
        # Dépôt : accepté, avec la condition de prise (arrivées d'autrui inconnues).
        self.assertEqual(deposit(state, "E", unload("d", "E", "FE")), set())
        self.assertIn("prise_par_dechargement_a_verifier", conditions(state, "E", unload("d", "E", "FE")))

    def test_a_neutral_world_with_population_refuses_the_unloading(self):
        # « Le déchargement ne peut donc pas servir d'arme pour envahir » : N neutre à 8 habitants.
        # FE en paix : une flotte en guerre prendrait N à l'étape de capture (§ VII.4), sans rapport avec le lot.
        fe = replace(war("FE", "E", "N", 4), peaceful=True)
        state = setup(fe, cargo=(("FE", 4),), N={"population": 8}, E0={"industries": 10})
        result = finish(unload("d", "E", "FE"), state=state)
        self.assertEqual((reason(result, "d"), cargo(result), final(result, "N").owner),
                         ("dechargement_sur_monde_neutre_peuple", {"FE": 4}, None))
        self.assertEqual(deposit(state, "E", unload("d", "E", "FE")), {"dechargement_sur_monde_neutre_peuple"})
        # Une émigration, elle, prend un monde neutre peuplé (§ IV.2 p. 15) : E0 → N.
        result = finish(emigrate("e", "E", "E0", "N", 2), state=state)
        self.assertEqual((final(result, "N").owner, population(result, "5", "N")), ("E", 10))

    def test_neutral_world_that_the_opening_may_empty(self):
        # N neutre, 6 habitants, plafond 0 : l'ouverture tue chaque excédentaire avec une chance sur deux (§ IV.6).
        # Dépôt : accepté (le monde peut être vide au poids 5) ; résolution : prise si tous sont morts, refus motivé
        # sinon. Jamais de levée.
        state = setup(war("FE", "E", "N", 4), cargo=(("FE", 4),), N={"population": 6, "cap": 0})
        self.assertEqual(deposit(state, "E", unload("d", "E", "FE")), set())
        seen = Counter()
        for seed in range(40):
            result = finish(unload("d", "E", "FE"), state=state, draws=seeded_draws(seed))
            survivors = world(result, "initialisation", "N").population
            if survivors:
                self.assertEqual((reason(result, "d"), cargo(result)), ("dechargement_sur_monde_neutre_peuple",
                                                                         {"FE": 4}))
            else:
                self.assertEqual((world(result, "5", "N").owner, population(result, "5", "N"), cargo(result)),
                                 ("E", 4, {}))
            seen[bool(survivors)] += 1
        self.assertEqual(set(seen), {True, False}, seen)

    def test_own_world_emptied_at_the_opening_is_taken_back(self):
        # E0 (E), 5 habitants, plafond 0 : vidé à l'ouverture, il devient neutre (§ VII.4) ; FE y décharge 3 : E
        # le reprend au poids 5 (dans C1 à C3 : refus motivé `possession_au_poids_5_requise`).
        state = setup(war("FE", "E", "E0", 3), cargo=(("FE", 3),), E0={"population": 5, "cap": 0})
        emptied = [seed for seed in range(60)
                   if not world(finish(state=state, draws=seeded_draws(seed)), "initialisation", "E0").population]
        self.assertTrue(emptied)
        result = finish(unload("d", "E", "FE"), state=state, draws=seeded_draws(emptied[0]))
        self.assertEqual((world(result, "5", "E0").owner, population(result, "5", "E0"), cargo(result)),
                         ("E", 3, {}))
        self.assertEqual(kinds(result, "capture_emigration"), [("E0", "E", None, None)])
        older = replace(state, profile=BASE)
        result = finish(unload("d", "E", "FE"), state=older, draws=seeded_draws(emptied[0]))
        self.assertEqual((reason(result, "d"), world(result, "5", "E0").owner), ("possession_au_poids_5_requise", None))
        # NBL-D125 : ce lot est accepté au dépôt de `/2` (condition `possession_au_poids_5_a_verifier`) ; un tour
        # résolu sous `/2` changerait donc si C4 modifiait `/2` sur place.
        self.assertEqual(deposit(older, "E", unload("d", "E", "FE")), set())
        self.assertEqual(deposit(state, "E", unload("d", "E", "FE")), set())

    def test_competition_with_emigrations_and_other_unloadings(self):
        # Poids 5 : déchargements et émigrations du même tour s'additionnent par joueur ; le plus nombreux prend
        # le monde, égalité : neutre (§ IV.2 p. 15, § VII.4 p. 44). FE (E) décharge 4 sur N ; K émigre de K0.
        fe, fk = war("FE", "E", "N", 4), war("FK", "K", "N", 5)
        state = setup(fe, fk, cargo=(("FE", 4), ("FK", 5)), E0={"industries": 10}, K0={"industries": 10})
        cases = {
            3: ("E", 7),   # 4 contre 3 : E.
            4: (None, 8),  # 4 contre 4 : N reste neutre, avec les 8 arrivants.
            5: ("K", 9),   # 4 contre 5 : K.
        }
        for amount, expected in cases.items():
            with self.subTest(emigres=amount):
                result = finish(unload("d", "E", "FE"), emigrate("e", "K", "K0", "N", amount), state=state)
                self.assertEqual((world(result, "5", "N").owner, population(result, "5", "N")), expected)
                self.assertEqual(cargo(result), {"FK": 5})
        # Deux déchargeurs : FE (4) et FK (5) ; K prend N avec 9 habitants.
        result = finish(unload("d", "E", "FE"), unload("k", "K", "FK"), state=state)
        self.assertEqual((world(result, "5", "N").owner, population(result, "5", "N"), cargo(result)), ("K", 9, {}))
        # Un même joueur additionne déchargement et émigration : E 2 + 2 contre K 3.
        result = finish(unload("d", "E", "FE", 2), emigrate("e", "E", "E0", "N", 2),
                        emigrate("f", "K", "K0", "N", 3), state=state)
        self.assertEqual((world(result, "5", "N").owner, population(result, "5", "N")), ("E", 7))
        # Le monde est lu avant les arrivées : l'émigration de K ne ferme pas N au déchargement de E.
        self.assertEqual(reason(result, "d"), None)

    def test_arrival_limit_and_bombed_world(self):
        # Monde bombé (plafond 0, neutre, vide, NBL-D98) : au plus 10 arrivants (§ IV.6 p. 21).
        bombed = setup(war("FE", "E", "N", 12), cargo=(("FE", 11),), N={"population": 0, "cap": 0},
                       bombs=())
        bombed = replace(bombed, bombs=BombLedger((), ("N",)))
        self.assertEqual(refusal(bombed, unload("d", "E", "FE")), "surpopulation_a_l_arrivee")
        self.assertIn("surpopulation_a_l_arrivee", deposit(bombed, "E", unload("d", "E", "FE")))
        result = finish(unload("d", "E", "FE", 10), state=bombed)
        self.assertEqual((world(result, "5", "N").owner, population(result, "5", "N")), ("E", 10))
        self.assertEqual(deposit(bombed, "E", unload("d", "E", "FE", 10)), set())

    def test_neutral_world_peopled_at_the_opening_bounds_the_arrivals_without_the_unloading(self):
        # NBL-D129 : N neutre, 3 habitants, plafond 0. S'ils survivent, le déchargement est refusé (monde peuplé) ;
        # s'ils meurent, 9 non-convertis arrivent sur un monde vide (9 ≤ 0 + 10). Jamais de levée : lot admis.
        state = setup(war("FE", "E", "N", 12), cargo=(("FE", 9),), N={"population": 3, "cap": 0},
                      E0={"industries": 10})
        self.assertEqual(deposit(state, "E", unload("d", "E", "FE")), set())
        for seed in range(30):
            finish(unload("d", "E", "FE"), state=state, draws=seeded_draws(seed))
        # Avec 2 émigrés de E0 : 9 + 2 > 10 si les habitants meurent (levée), refusé au dépôt.
        orders = (unload("d", "E", "FE"), emigrate("e", "E", "E0", "N", 2))
        self.assertIn("surpopulation_a_l_arrivee", deposit(state, "E", *orders))
        raised = set()
        for seed in range(30):
            try:
                finish(*orders, state=state, draws=seeded_draws(seed))
            except (engine.InvalidTurn, engine.UnsupportedScenario) as error:
                raised.add(str(error))
        self.assertEqual(raised, {"surpopulation_a_l_arrivee"})

    def test_vessels_of_a_taken_world_are_bounded_by_its_published_stock(self):
        # NBL-D129 : N neutre vide, 1 VI (ou 1 VP), pris au poids 5 par déchargement ou par émigration. Deux cessions
        # de 1 VI à des flottes au poids 11 lèvent `conflit_de_ressource_transfert` : refusées au dépôt.
        fe, ff = war("FE", "E", "N", 4), war("FF", "E", "N", 2)
        for ship, action in (("vi", Action.TRANSFER_VI_TO_FLEET), ("vp", Action.TRANSFER_VP_TO_FLEET)):
            with self.subTest(ship=ship):
                state = setup(fe, ff, cargo=(("FE", 4),), N={"population": 0, ship: 1}, E0={"industries": 10})
                one, two = Order("a", "E", action, "N", "FE", 1), Order("b", "E", action, "N", "FF", 1)
                for taking in (unload("d", "E", "FE"), emigrate("e", "E", "E0", "N", 3)):
                    self.assertEqual(refusal(state, taking, one, two), "conflit_de_ressource_transfert")
                    self.assertEqual(deposit(state, "E", taking, one, two), {f"{ship}_connus_insuffisants"})
                    self.assertEqual(deposit(state, "E", taking, replace(one, amount=2)),
                                     {f"{ship}_connus_insuffisants"})
                    self.assertEqual(refusal(state, taking, one), None)
                    self.assertEqual(deposit(state, "E", taking, one), set())
                    self.assertIn("possession_et_vaisseaux_a_verifier", conditions(state, "E", taking, one))
        # Même trou avant C4, pour une prise par émigration (`cargaison-populations/2`, profils Robotron) : N neutre
        # peuplé (8 habitants), pris par 9 émigrés de E0.
        for profile in (BASE, engine.ROBOTRON_EMIGRATION_PROFILE):
            with self.subTest(profile=profile.slice):
                state = c3.setup(fe, ff, N={"vi": 1}, E0={"industries": 10})
                state = replace(state, profile=profile)
                if not engine.population_rights_supported(profile):
                    state = replace(state, population_loading_grants=None, population_unloading_grants=None,
                                    population_cargo=None, bombs=None)
                orders = (emigrate("e", "E", "E0", "N", 9), Order("a", "E", Action.TRANSFER_VI_TO_FLEET, "N", "FE", 1),
                          Order("b", "E", Action.TRANSFER_VI_TO_FLEET, "N", "FF", 1))
                self.assertEqual(refusal(state, *orders), "conflit_de_ressource_transfert")
                self.assertEqual(deposit(state, "E", *orders), {"vi_connus_insuffisants"})
                self.assertEqual(deposit(state, "E", *orders[:2]), set())

    def test_mines_and_robots_stay_outside(self):
        # NBL-D127 : mine neutre vide, hors tranche comme toute cargaison sur une mine (refusée au dépôt).
        state = setup(war("FE", "E", "N", 4), cargo=(("FE", 4),), N={"population": 0, "mining_capacity": 2})
        self.assertEqual(refusal(state, unload("d", "E", "FE")), "cargaison_populations_et_mine_hors_tranche")
        self.assertIn("cargaison_populations_et_mine_hors_tranche", deposit(state, "E", unload("d", "E", "FE")))
        # NBL-D128 : des robots émigrés (M0, robotisé, de M) et des non-convertis déchargés sur le même monde.
        fm = war("FM", "M", "N", 4)
        state = setup(fm, war("FE", "E", "N", 4), cargo=(("FE", 4), ("FM", 4)))
        robots = Order("r", "M", Action.EMIGRATE_ROBOTS, "M0", "N", 2)
        # Lot J (NBL-D204) : de deux joueurs sur N neutre et vide, E prend N avec 4 non-convertis, puis les 2 robots
        # de M en tuent 4 et 1 robot survit (4 // 4 = 1 détruit) : M prend N.
        self.assertIsNone(refusal(state, robots, unload("d", "E", "FE")))
        self.assertEqual((final(finish(robots, unload("d", "E", "FE"), state=state), "N").owner,
                          final(finish(robots, unload("d", "E", "FE"), state=state), "N").population), ("M", 1))
        self.assertIn("emigration_robots_et_populations_hors_tranche", deposit(state, "M", robots, unload("d", "M", "FM")))
        self.assertEqual(deposit(state, "M", robots), set())
        # Seuls, les robots prennent N (R6) ; un déchargement refusé (monde peuplé) ne compte pas.
        self.assertEqual(final(finish(robots, state=state), "N").owner, "M")
        peopled = setup(fm, war("FE", "E", "N", 4), cargo=(("FE", 4),), N={"population": 1})
        result = finish(robots, unload("d", "E", "FE"), state=peopled)
        self.assertEqual((reason(result, "d"), final(result, "N").owner), ("dechargement_sur_monde_neutre_peuple", "M"))

    def test_the_new_owner_uses_the_world_in_the_same_turn(self):
        # « Un monde capturé par émigration est immédiatement disponible pour les ordres qui suivent » (§ VIII.1) :
        # E prend N au poids 5, y charge des MP et des populations au poids 13 et y cède des VC aux VI au poids 11.
        state = setup(war("FE", "E", "N", 6), cargo=(("FE", 4),), N={"population": 0, "mp": 10})
        orders = (unload("d", "E", "FE"), Order("v", "E", Action.TRANSFER_VC_TO_VI, "FE", None, 1),
                  Order("m", "E", Action.LOAD_MP, "FE", None, 1), load("c", "E", "FE", 2))
        # Place au poids 13 : 5 VC après la cession ; la garde compte encore les 4 non-convertis de l'ouverture
        # pour les MP (limite de C1) : 1 MP au plus.
        result = finish(*orders, state=state)
        n = final(result, "N")
        self.assertEqual((n.owner, n.vi, n.population, n.mp), ("E", 1, 2, 9))
        self.assertEqual(cargo(result), {"FE": 2})
        self.assertEqual(deposit(state, "E", *orders), set())
        self.assertTrue({"prise_avant_chargement_a_verifier", "possession_a_verifier_au_poids_13"}
                        <= conditions(state, "E", *orders))
        # Sans le déchargement, N reste neutre : les mêmes ordres sont refusés au dépôt.
        self.assertEqual(deposit(state, "E", *orders[1:]),
                         {"possession_au_poids_13_requise", "possession_monde_de_charge_non_etablie"})
        self.assertEqual(deposit(state, "E", orders[1]), {"protection_de_monde_neutre_hors_tranche"})
        self.assertEqual(deposit(state, "E", *orders[:2]), set())

    def test_an_enemy_war_fleet_may_take_the_world_back(self):
        # « capturer un monde par émigration au début d'un tour […] mais aussi de se le faire reprendre avant la fin »
        # (§ IV.2 p. 15) : N sans protection, FK (K, en guerre) en orbite, FE (E) en paix.
        fe = replace(war("FE", "E", "N", 4), peaceful=True)
        state = setup(fe, war("FK", "K", "N", 3), cargo=(("FE", 4),))
        result = finish(unload("d", "E", "FE"), state=state)
        self.assertEqual((world(result, "5", "N").owner, final(result, "N").owner), ("E", "K"))
        self.assertEqual(refusal(state, unload("d", "E", "FE")), None)


# --- Brouillon, visibilité, reprise -------------------------------------------------------------------------


class FlowTests(unittest.TestCase):
    def test_draft_offers_unloading_on_an_empty_neutral_world(self):
        state = setup(war("FE", "E", "N", 4), war("FF", "E", "N", 2), cargo=(("FE", 4),))
        knowledge = report("E", state).knowledge
        offered = {(c.action, c.subject, c.vacant_world) for c in choices(knowledge, "N", PROFILE)}
        self.assertIn((UNLOAD, "FE", True), offered)
        self.assertNotIn((UNLOAD, "FF", True), offered)  # FF ne porte rien.
        self.assertFalse({c.action for c in choices(knowledge, "N", BASE)} & {UNLOAD})
        peopled = report("E", setup(war("FE", "E", "N", 4), cargo=(("FE", 4),), N={"population": 3})).knowledge
        self.assertFalse({c.action for c in choices(peopled, "N", PROFILE)} & {UNLOAD})

    def test_reports_checkpoint_and_replay(self):
        # E prend N par déchargement ; K, en orbite de N, voit le monde changer de mains, sans cargaison ni
        # déchargement (NBL-D112).
        fe, fk = war("FE", "E", "N", 4), replace(war("FK", "K", "N", 1), peaceful=True)
        state = setup(replace(fe, peaceful=True), fk, cargo=(("FE", 4),))
        now = [H - TICK]
        app = c3.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-e", 4, (unload("d", "E", "FE"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual((final(result, "N").owner, cargo(result)), ("E", {}))
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(4)), result)
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        own = {f.id: f for f in app.report("compte-e").knowledge.own_fleets}
        self.assertEqual(carried_population(own["FE"]), 0)
        self.assertIn("N", app.report("compte-e").captures)
        k_report = app.report("compte-k")
        n_seen = next(w for w in k_report.knowledge.worlds if w.id == "N")
        self.assertEqual((n_seen.details.owner, n_seen.details.population), ("E", 4))
        published = repr(asdict(k_report))
        self.assertNotIn("dechargement_populations", published)
        self.assertNotIn("non-convertis", published)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        # Contrefaçon : le même déchargement porté sur K0 (monde de K, sans droit « DP ») est refusé.
        text = payload if isinstance(payload, str) else payload.decode()
        original = '"kind":"dechargement_populations","phase":"5","player":"E","subject":"FE","target":"N"'
        self.assertEqual(text.count(original), 1)
        forged = text.replace(original, original.replace('"target":"N"', '"target":"K0"'))
        with self.assertRaises(ValueError):
            _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)
        # Contrefaçon : N peuplé (3 habitants) au poids 4, la prise gardée. Le droit se lit avant le poids 5
        # (NBL-D129) : un monde neutre peuplé ne reçoit aucun déchargement.
        data, touched = json.loads(text), []

        def populate(node):
            if isinstance(node, dict):
                if node.get("phase") == "4" and "worlds" in node:
                    for world in node["worlds"]:
                        if isinstance(world, dict) and world.get("id") == "N":
                            world["population"] = 3
                            touched.append(world)
                for value in node.values():
                    populate(value)
            elif isinstance(node, list):
                for value in node:
                    populate(value)
        populate(data)
        self.assertEqual(len(touched), 1)
        with self.assertRaises(ValueError):
            _checkpoint.restore(json.dumps(data, separators=(",", ":"), ensure_ascii=False), lambda: H)
        restored.open(r2.following(state, result, "v5"), H + timedelta(days=7))

    def test_pilot_carries_the_profile(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from nebula.local_pilot import next_snapshot, provision_pilot
        from test_missionnaire_possession import DurableGame_reopen
        from test_robotron_destructions import REFEREE, dossier
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "capture.sqlite3"
            with provision_pilot(path, dossier(), PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual((nxt.profile, nxt.population_cargo, nxt.population_loading_grants,
                                  nxt.population_unloading_grants), (PROFILE, (), (), ()))
                game.open(nxt, H + timedelta(days=7))


# --- Tirage : générateurs de C1 à C3 étendus aux mondes vides ------------------------------------------------


def capture_state(rng, seed):
    """Départ de `rights_state` (C3) dans `cargaison-populations/3`, où des mondes neutres sont vidés (deux sur
    trois) ou laissés à quelques habitants sous un plafond nul (que l'ouverture peut vider)."""
    state = c3.rights_state(rng, seed)
    worlds = []
    for w in state.worlds:
        if w.owner is None and not w.mining_capacity and w.kind == "ordinaire" and rng.random() < 0.67:
            w = (replace(w, population=0) if rng.random() < 0.75
                 else replace(w, population=rng.randint(1, 4), cap=0))
        worlds.append(w)
    return replace(state, game=f"c4-{seed}", profile=PROFILE, worlds=tuple(worlds))


def capture_orders(rng, state, ident):
    """Lot de `rights_orders` (C3), plus des déchargements de ses flottes chargées sur les mondes neutres (vides ou
    non), parfois avec une émigration vers le même monde, et des chargements sur le monde pris."""
    orders = list(c3.rights_orders(rng, state, ident))
    busy = {(o.action, o.subject) for o in orders}
    worlds = {w.id: w for w in state.worlds}
    carried = {e.fleet: e.count for e in state.population_cargo or ()}
    out = []
    for f in state.fleets:
        here = worlds.get(f.world)
        if f.owner != ident or here is None or here.owner is not None or not carried.get(f.id):
            continue
        if (UNLOAD, f.id) not in busy and rng.random() < 0.7:
            out.append(unload(f"{ident.lower()}-v{len(out)}", ident, f.id,
                              None if rng.random() < 0.6 else rng.randint(1, carried[f.id])))
            if (LOAD, f.id) not in busy and rng.random() < 0.3:
                out.append(load(f"{ident.lower()}-v{len(out)}", ident, f.id, rng.randint(1, 4)))
            sources = [w for w in state.worlds if w.owner == ident and f.world in w.links and w.population > 2]
            if sources and rng.random() < 0.3:
                out.append(emigrate(f"{ident.lower()}-v{len(out)}", ident, sources[0].id, f.world, 1))
    orders += out
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def check_turn(stats, state, result, app):
    """Contrôles de C1 à C3 (`test_cargaison_declarations.check_turn`), puis ceux de C4.

    Chaque déchargement sur un monde neutre se fait sur un monde vide au poids 4 ; un monde vide qui reçoit des
    arrivants au poids 5 est pris par le plus nombreux d'entre eux (égalité : neutre) ; un monde neutre peuplé ne
    reçoit aucun déchargement.
    """
    c3.check_turn(stats, state, result, app)
    labels = [frame.phase for frame in result.phases]
    before = {w.id: w for w in result.phases[labels.index("5") - 1].worlds}
    after = {w.id: w for w in result.phase("5").worlds}
    unloads = Counter()
    for e in result.events:
        if e.kind == "dechargement_populations" and before[e.target].owner is None:
            stats["dechargements_monde_vide"] += 1
            stats["depot_monde_neutre_peuple"] += bool(before[e.target].population)
            unloads[e.target, e.player] += e.amount
    arrivals = Counter()
    for o in app._publication._resolved[result.turn].batch.orders:
        if o.action is Action.EMIGRATE and before.get(o.target) is not None and before[o.target].owner is None:
            arrivals[o.target, o.player] += o.amount
    arrivals.update(unloads)
    # Robots émigrés au même poids 5 sur ce monde : la résolution applique les règles des robots contre les humains
    # (populations tuées, `capture_robots`), hors de l'oracle de C4. Cas atteint par ce fuzz depuis le lot Q, bloc E,
    # dont le dépôt change les parties tirées.
    robots = {e.target for e in result.events if e.phase == "5" and e.kind == "emigration_robots"}
    stats["prises_avec_robots"] += len({w for w, _ in unloads} & robots)
    for ident in {w for w, _ in unloads} - robots:
        claims = {p: n for (w, p), n in arrivals.items() if w == ident}
        top = max(claims.values())
        leaders = [p for p, n in claims.items() if n == top]
        expected = leaders[0] if len(leaders) == 1 else None
        stats["prise_incoherente"] += after[ident].owner != expected
        stats["prises_par_dechargement"] += expected is not None and ident in {w for w, p in unloads if p == expected}
        stats["egalites_au_poids_5"] += expected is None


class FuzzTests(unittest.TestCase):
    """NBL-D70 étendue au lot C4 (NBL-D126) : générateurs de C1 à C3 avec mondes neutres vides et déchargements
    sur ceux-ci. Échantillon de la suite : recette, graine 1, 40 parties ; mi-partie, graine 17, 2 parties."""

    HIDDEN = c1.FuzzTests.HIDDEN | {"emigration_robots_et_populations_hors_tranche"}

    def test_no_accepted_lot_raises_on_its_own(self):
        stats, alone, combined, stopped, deposits, actions = r2.run_fuzz(
            1, 40, make_state=capture_state, check=check_turn, make_orders=capture_orders, idle=3,
            hidden_orders=c1.foreign_fire)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {})
        self.assertEqual({k: n for k, n in stopped.items() if k[1] != "base_seule_leve_aussi"}, {})
        self.assertTrue(all(code in self.HIDDEN for code in combined), combined)
        for key in ("fuite", "fuite_cargaison", "fuite_declarations", "rejeu_different", "cargaison_incoherente",
                    "cargaison_au_dela_de_la_place", "cargaison_publiee_incoherente", "registre_incoherent_c3",
                    "partage_incoherent_c3", "points_incoherents", "prise_incoherente", "depot_monde_neutre_peuple"):
            self.assertEqual(stats[key], 0, (key, stats))
        for key in ("lots_acceptes", "dechargements_monde_vide", "prises_par_dechargement",
                    "tours_sans_ordres_resolus"):
            self.assertGreater(stats[key], 0, (key, stats))

    def test_mid_game_sample(self):
        from robotron_mi_partie import play
        stats, alone, samples, _ = play(17, 2, cargo=True, rights=True, capture=True)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {}, samples[:1])
        self.assertGreater(stats["lots_acceptes"], 10, stats)
        for key in ("cargaison_incoherente", "cargaison_au_dela_de_la_place", "cargaison_publiee_incoherente",
                    "fuite_cargaison", "fuite_declarations", "rejeu_different", "registre_incoherent_c3",
                    "partage_incoherent_c3", "prise_incoherente", "depot_monde_neutre_peuple"):
            self.assertEqual(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
