"""Lot C5 de la cargaison de populations : profil `missionnaire-cargaison/1`.

Convertis transportés sur la chaîne du Missionnaire : « F_f C (x) C », « F_f D (x) C », « F_f C (x) P »,
« F_f D (x) P », avec « C x N » et « D x N » du lot C1 et le combat d'une flotte chargée du lot C2.

R02 § V.3 pp. 23–24 (cargaison mixte `[2,7N,3C,2R]` ; « Un missionnaire est le seul à pouvoir charger ses
convertis » ; propriétaire du monde ; « C x P » et « D x P » « en conservant le rapport avec lequel ils sont
présents »), § VI.4 p. 29 (« 2 points par martyr », « Un martyr est une population convertie tuée par un autre
joueur », « Sauf si la personne tuant le converti est celle à qui le missionnaire a déclaré le Jihad » ; −1 par
population détruite, +2 en Jihad), § VI.4.2 p. 30 (« ce qu'une flotte ne peut pas faire » : tirer sélectivement),
§ VII.1.2 pp. 36–38 (cargaison de la défense), § VIII.1 pp. 46–47 (poids 5 et 13). NBL-D130 à NBL-D135.
"""

from collections import Counter, defaultdict
from dataclasses import asdict, fields, replace
from datetime import timedelta
import random
import re
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula._jihad_turn import Jihad
from nebula.coloniser import (
    CATALOGUE, MISSIONARY_CARGO_PROFILE, MISSIONARY_JIHAD_PROFILE, Action, ConvertCargo, Converts, FrozenOrders,
    InvalidTurn, Order, PopulationCargo, Profile, World, UnsupportedScenario, action_supported, check_convert_cargo,
    resolve_turn,
)
from nebula.knowledge import (
    OwnConvertFleet, OwnPopulationFleet, TotalFleet, WorldIntel, carried_converts, carried_population,
    convert_cargo_report_matches, population_cargo_report_matches, preview, project_report, validate,
)
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode, TurnFlowError
import test_missionnaire_jihad as m7
from test_missionnaire_conversion import Draws, seeded_draws, war
from test_missionnaire_deconversion import deconversion_orders
from test_missionnaire_martyrs import enabled, fire_orders
from test_turns import H, TICK
import parite_fuzz


PROFILE = MISSIONARY_CARGO_PROFILE
BASE = MISSIONARY_JIHAD_PROFILE
LN, LC, LP = Action.LOAD_POPULATION, Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS
UN, UC, UP = Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS
NEW = frozenset((LN, LC, LP, UN, UC, UP))
FIRE, CFIRE = Action.FIRE, Action.CONDITIONAL_FIRE
# Carte de M3 sous M7 : E0 (E), J0 (J), K0 (K), M0 (M), P0 (P), 10 habitants, plafond 20 ; N neutre (8).
# M, J, K Missionnaires ; E, P Empereurs ; ATT, DEF et CAR 1. Liaisons : M0–E0, M0–J0, M0–N, E0–N, E0–P0, N–K0.
STATE = replace(m7.STATE, game="missionnaire-cargaison", profile=PROFILE, population_cargo=(), convert_cargo=())
# Refus propres au lot C5 et aux lots C1, C2 qu'il reprend : jamais levés à la résolution d'un lot accepté seul.
C5_CODES = frozenset((
    "cargaison_populations_insuffisante", "cargaison_convertis_insuffisante", "ordres_populations_multiples",
    "cargaison_populations_et_mine_hors_tranche", "cargaison_de_populations_hors_tranche",
    "chargements_populations_concurrents_hors_tranche", "cargaison_populations_et_perte_de_vaisseaux_hors_tranche",
    "populations_detruites_en_cargaison_hors_tranche", "cargaison_convertis_invalide",
    "cargaison_populations_au_dela_de_la_capacite", "cargaison_populations_invalide",
))


def scene(*fleets, converts=(), n=(), c=(), jihads=(), state=STATE, players=None, **worlds):
    """Instantané de la carte de M7 sous C5 ; `n` : (flotte, non-convertis) ; `c` : (flotte, convertis)."""
    base = m7.scene(*fleets, converts=converts, jihads=jihads, state=state, players=players, **worlds)
    owners = {f.id: f.owner for f in base.fleets}
    return replace(base, population_cargo=tuple(PopulationCargo(f, k) for f, k in sorted(n)),
                   convert_cargo=tuple(ConvertCargo(f, owners[f], k) for f, k in sorted(c)))


def finish(*orders, state=STATE, draws=None):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders),
                        draws if draws is not None else Draws(arrondi_conversion=3))


def refusal(state, *orders):
    try:
        finish(*orders, state=state)
    except (InvalidTurn, UnsupportedScenario) as error:
        return str(error)
    return None


def order(ident, player, action, fleet, amount=None):
    return Order(ident, player, action, fleet, None, amount)


def aboard(result):
    return ({e.fleet: e.count for e in result.population_cargo}, {e.fleet: e.count for e in result.convert_cargo})


def faiths(result):
    return {c.world: (c.faith, c.count) for c in result.converts}


def world(result, ident, phase=None):
    frame = result.final if phase is None else result.phase(phase)
    return next(w for w in frame.worlds if w.id == ident)


def reason(result, ident):
    return next(o.reason for o in result.outcomes if o.id == ident)


def kinds(result, kind):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == kind]


def motives(result, ident):
    return dict(result.score(ident).motives)


def following(state, result, revision):
    return replace(state, turn=state.turn + 1, revision=revision, worlds=result.final.worlds,
                   fleets=result.final.fleets, converts=result.converts, jihad=result.jihad,
                   population_cargo=result.population_cargo, convert_cargo=result.convert_cargo,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players))


def own_fleets(knowledge, state, ident):
    """Flottes propres publiées comme `project_report` les publie (NBL-D112, NBL-D130)."""
    people = {e.fleet: e.count for e in state.population_cargo or ()}
    converted = {e.fleet: e.count for e in state.convert_cargo or ()}
    out = []
    for f in knowledge.own_fleets:
        base = tuple(getattr(f, n.name) for n in fields(f))
        if f.id in converted:
            out.append(OwnConvertFleet(*base, people.get(f.id, 0), converted[f.id]))
        elif f.id in people:
            out.append(OwnPopulationFleet(*base, people[f.id]))
        else:
            out.append(f)
    return tuple(out)


def view(ident, state):
    """Rapport publié du tour précédent (rencontres : tous), cargaison propre comprise ; voisins signalés."""
    knowledge = m7.met_view(ident, state)
    seen = {w.id for w in knowledge.worlds}
    near = sorted({link for w in state.worlds if w.id in seen for link in w.links} - seen)
    knowledge = replace(knowledge, worlds=tuple(sorted(knowledge.worlds + tuple(WorldIntel(i) for i in near),
                                                       key=lambda w: w.id)),
                        own_fleets=own_fleets(knowledge, state, ident))
    return PublishedReport(knowledge, tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt)
                                            for f in state.fleets if f.owner != ident and f.world in seen))


def open_game(state, clock=None):
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players},
                    tuple(view(p.id, state) for p in state.players),
                    clock=clock or (lambda: H - TICK), mode=Mode.AUTOMATED)
    app.open(state, H)
    return app


def deposit(state, player, *orders):
    review = open_game(state).submit("compte-" + player.lower(), state.turn, orders).review
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


# --- Profil et instantané -----------------------------------------------------------------------------------


class ProfileTests(unittest.TestCase):
    def test_profile_is_m7_plus_c1_c2_and_the_converts(self):
        self.assertEqual(enabled(PROFILE), enabled(BASE) | {
            "missionary_population_cargo_supported", "population_cargo_supported", "convert_cargo_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)} | NEW)
        # Ni déclarations « CP » / « DP » (C3), ni prise d'un monde vide (C4), ni robots (R8) (NBL-D135).
        for name in ("population_rights_supported", "population_capture_supported",
                     "robotron_population_cargo_supported", "robotron_bomb_supported"):
            self.assertFalse(getattr(engine, name)(PROFILE), name)
        for action in engine.POPULATION_DECLARATIONS | {Action.EMIGRATE_ROBOTS, Action.BUILD_BOMB}:
            self.assertFalse(action_supported(PROFILE, action), action)
        expected = {LC: ("13", "F_f C (x) C"), LP: ("13", "F_f C (x) P"), UC: ("5", "F_f D (x) C"),
                    UP: ("5", "F_f D (x) P")}
        for action, (phase, historical) in expected.items():
            self.assertEqual((CATALOGUE[action].phase, CATALOGUE[action].historical, CATALOGUE[action].exclusive),
                             (phase, historical, False))
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n != "COMPLETE_PROFILE"] + [Profile()]
        self.assertGreater(len(profiles), 97)
        for profile in profiles:
            # Le lot « Martyrs » (`missionnaire-tirs/1`, NBL-D179) reprend tout ce profil.
            if profile not in (PROFILE, engine.MISSIONARY_WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.convert_cargo_supported(profile))
                    self.assertFalse(engine.missionary_population_cargo_supported(profile))
                    for action in NEW - {LN, UN}:
                        self.assertFalse(action_supported(profile, action))

    def test_the_new_orders_and_field_are_refused_elsewhere(self):
        import test_cargaison_capture as c4
        base = replace(scene(war("FM", "M", "M0", 3, 2, True)), profile=BASE, population_cargo=None,
                       convert_cargo=None)
        capture = c4.setup(war("FM", "M", "M0", 3, 2, True))
        for state in (base, capture):
            for action in (LC, LP, UC, UP):
                with self.subTest(profile=state.profile.slice, action=action):
                    self.assertEqual(refusal(state, order("o", "M", action, "FM")), "ordre_hors_tranche")
        state = replace(scene(war("FM", "M", "M0", 3, 2, True)), profile=BASE, population_cargo=None)
        self.assertEqual(refusal(state), "cargaison_convertis_hors_tranche")
        self.assertIn("ordre_hors_tranche", deposit(replace(state, convert_cargo=None), "M", order("o", "M", LC, "FM")))

    def test_snapshot_checks(self):
        fm, fe = war("FM", "M", "M0", 3, 2, True), war("FE", "E", "E0", 3, 2, True)
        self.assertIsNone(refusal(scene(fm, n=(("FM", 2),), c=(("FM", 3),))))
        bad = {
            "cargaison_populations_au_dela_de_la_capacite": scene(fm, n=(("FM", 3),), c=(("FM", 3),)),
            "cargaison_convertis_invalide": replace(scene(fm, fe), convert_cargo=(ConvertCargo("FE", "E", 1),)),
            "cargaison_convertis_flotte_inconnue": replace(scene(fm), convert_cargo=(ConvertCargo("FX", "M", 1),)),
            "cargaison_convertis_non_triee_ou_plusieurs_fois": replace(
                scene(fm), convert_cargo=(ConvertCargo("FM", "M", 1), ConvertCargo("FM", "M", 1))),
        }
        for code, state in bad.items():
            with self.subTest(code=code):
                self.assertEqual(refusal(state), code)
        # La Foi est celle du propriétaire (NBL-D131) ; nombre nul ; champ absent du profil.
        self.assertEqual(refusal(replace(scene(fm), convert_cargo=(ConvertCargo("FM", "J", 1),))),
                         "cargaison_convertis_invalide")
        self.assertEqual(refusal(replace(scene(fm), convert_cargo=(ConvertCargo("FM", "M", 0),))),
                         "cargaison_convertis_invalide")
        self.assertEqual(refusal(replace(scene(fm), convert_cargo=None)), "cargaison_convertis_invalide")


# --- Chargement et déchargement -----------------------------------------------------------------------------


class LoadTests(unittest.TestCase):
    def test_load_converts_of_ones_faith(self):
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "M", 4),))
        result = finish(order("c", "M", LC, "FM", 3), state=state)
        self.assertEqual(aboard(result), ({}, {"FM": 3}))
        self.assertEqual(kinds(result, "chargement_convertis"), [("FM", "M", "M0", 3)])
        self.assertEqual(world(result, "M0", "13").population, 7)
        # Sans quantité : autant que la place, ici bornée par les convertis présents (NBL-D109).
        result = finish(order("c", "M", LC, "FM"), state=state)
        self.assertEqual(aboard(result)[1], {"FM": 4})
        self.assertNotIn("M0", faiths(result))

    def test_only_a_missionary_loads_converts(self):
        # « Un missionnaire est le seul à pouvoir charger ses convertis » (§ V.3 p. 24).
        state = scene(war("FE", "E", "E0", 3, 2, True), converts=(Converts("E0", "M", 4),))
        result = finish(order("c", "E", LC, "FE"), state=state)
        self.assertEqual(reason(result, "c"), "convertis_reserves_au_missionnaire")
        self.assertEqual(deposit(state, "E", order("c", "E", LC, "FE")), {"convertis_reserves_au_missionnaire"})
        # Une autre Foi : rien à charger, refus motivé (la conversion peut changer la Foi avant le tour).
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "J", 4),))
        result = finish(order("c", "M", LC, "FM"), state=state)
        self.assertEqual(reason(result, "c"), "aucun_converti_chargeable")
        self.assertEqual(faiths(result).get("M0", ("J", 0))[0], "J")

    def test_load_populations_keeps_the_ratio(self):
        # NBL-D132 : M0 à 10 habitants dont 4 convertis de M ; « C 5 P » prend 3 N et 2 C (5 × 4 / 10 = 2).
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "M", 4),))
        result = finish(order("c", "M", LP, "FM", 5), state=state)
        self.assertEqual(aboard(result), ({"FM": 3}, {"FM": 2}))
        # 7 sur 3 C et 9 N (12 habitants) : 7 × 3 / 12 = 1,75 → 2 C, 5 N.
        state = scene(war("FM", "M", "M0", 5, 2, True), converts=(Converts("M0", "M", 3),),
                      M0={"population": 12})
        self.assertEqual(aboard(finish(order("c", "M", LP, "FM"), state=state)), ({"FM": 5}, {"FM": 2}))
        # Demi-unité aux non-convertis (NBL-D53) : 1 sur 1 N et 1 C (monde de 2 : un habitant reste).
        state = scene(war("FM", "M", "M0", 1, 0, True), converts=(Converts("M0", "M", 1),),
                      M0={"population": 2})
        self.assertEqual(aboard(finish(order("c", "M", LP, "FM"), state=state)), ({"FM": 1}, {}))

    def test_load_populations_never_takes_another_faith(self):
        # Un Empereur sur un monde de convertis de M : « C x P » n'emporte que des non-convertis.
        state = scene(war("FE", "E", "E0", 4, 0, True), converts=(Converts("E0", "M", 5),))
        result = finish(order("c", "E", LP, "FE"), state=state)
        self.assertEqual(aboard(result), ({"FE": 4}, {}))
        self.assertEqual(faiths(result)["E0"][0], "M")
        # Le monde ne garde que des convertis : il passe à leur Foi à l'étape de capture (D48), comme en M2.
        state = scene(war("FE", "E", "E0", 6, 0, True), converts=(Converts("E0", "M", 5),))
        result = finish(order("c", "E", LN, "FE"), state=state)
        self.assertEqual(aboard(result)[0], {"FE": 5})
        self.assertEqual(world(result, "E0").owner, "M")
        self.assertEqual(kinds(result, "capture_conversion"), [("E0", "M", "E", None)])

    def test_mp_first_and_shared_hold(self):
        # MP d'abord (§ VIII.1 p. 47), puis la place restante ; MP + N + C dans la place (§ IV.3.5).
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "M", 6),), n=(("FM", 1),))
        result = finish(Order("mp", "M", Action.LOAD_MP, "FM", None, 2), order("c", "M", LC, "FM"), state=state)
        self.assertEqual(aboard(result), ({"FM": 1}, {"FM": 2}))
        self.assertEqual(reason(finish(order("c", "M", LC, "FM"), state=scene(
            war("FM", "M", "M0", 2, 0, True), converts=(Converts("M0", "M", 6),), n=(("FM", 2),))), "c"),
            "aucun_converti_chargeable")

    def test_one_inhabitant_stays(self):
        state = scene(war("FM", "M", "M0", 20, 0, True), converts=(Converts("M0", "M", 10),))
        result = finish(order("c", "M", LC, "FM"), state=state)
        self.assertEqual(aboard(result)[1], {"FM": 9})
        self.assertEqual(world(result, "M0", "13").population, 1)
        # Croissance de la mise au point (+1) : 2 habitants, 2 convertis (la croissance suit la majorité).
        self.assertEqual((world(result, "M0").population, faiths(result)["M0"]), (2, ("M", 2)))

    def test_one_order_per_fleet_and_phase(self):
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "M", 4),))
        orders = (order("a", "M", LN, "FM", 1), order("b", "M", LC, "FM", 1))
        self.assertEqual(refusal(state, *orders), "ordres_populations_multiples")
        self.assertIn("ordres_populations_multiples", deposit(state, "M", *orders))
        # Un chargement et un déchargement d'une même flotte restent admis.
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "M", 4),), c=(("FM", 1),))
        self.assertIsNone(refusal(state, order("a", "M", UC, "FM"), order("b", "M", LC, "FM", 1)))


class UnloadTests(unittest.TestCase):
    def test_unload_converts_joins_the_faith(self):
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "M", 2),), c=(("FM", 3),))
        result = finish(order("d", "M", UC, "FM"), state=state, draws=Draws(arrondi_conversion=3))
        self.assertEqual(aboard(result), ({}, {}))
        self.assertEqual(kinds(result, "dechargement_convertis"), [("FM", "M", "M0", 3)])
        self.assertEqual(world(result, "M0", "5").population, 13)
        # Convertis du poids 5 : 2 + 3 ; la conversion ajoute ⌊5/4⌋ = 1 (arrondi tiré à 3 : sans le quart).
        self.assertEqual(faiths(result)["M0"], ("M", 6))

    def test_unload_on_a_world_of_another_faith_is_a_faith_conflict(self):
        # M a pris J0 sans en convertir toute la population ; des convertis de J y restent (NBL-D54).
        state = scene(war("FM", "M", "J0", 3, 2, True), converts=(Converts("J0", "J", 3),), c=(("FM", 4),),
                      J0={"owner": "M"})
        draws = Draws(arrondi_conversion=3, conflit_de_foi=0)
        result = finish(order("d", "M", UC, "FM"), state=state, draws=draws)
        self.assertEqual(kinds(result, "conflit_de_foi")[0][0], "J0")
        self.assertIn(faiths(result)["J0"][0], ("M", "J"))
        self.assertTrue(any(key[3] == "conflit_de_foi" for key, _ in draws.keys))

    def test_unload_populations_keeps_the_ratio(self):
        # NBL-D132 : 4 N et 3 C à bord ; « D 5 P » : 5 × 3 / 7 = 2,14 → 2 C, 3 N.
        state = scene(war("FM", "M", "M0", 3, 4, True), n=(("FM", 4),), c=(("FM", 3),))
        result = finish(order("d", "M", UP, "FM", 5), state=state)
        self.assertEqual(aboard(result), ({"FM": 1}, {"FM": 1}))
        self.assertEqual(kinds(result, "dechargement_populations"), [("FM", "M", "M0", 3)])
        self.assertEqual(kinds(result, "dechargement_convertis"), [("FM", "M", "M0", 2)])
        # Sans quantité : tout.
        self.assertEqual(aboard(finish(order("d", "M", UP, "FM"), state=state)), ({}, {}))

    def test_refusals_with_parity(self):
        fm = war("FM", "M", "M0", 3, 4, True)
        state = scene(fm, war("GM", "M", "E0", 3, 0, True), n=(("FM", 2),), c=(("FM", 2), ("GM", 1)))
        cases = {
            "cargaison_convertis_insuffisante": order("d", "M", UC, "FM", 3),
            "cargaison_populations_insuffisante": order("d", "M", UP, "FM", 5),
        }
        for code, o in cases.items():
            with self.subTest(code=code):
                self.assertEqual(refusal(state, o), code)
                self.assertIn(code, deposit(state, "M", o))
        empty = scene(war("FM", "M", "M0", 3, 4, True), n=(("FM", 2),))
        self.assertEqual(reason(finish(order("d", "M", UC, "FM"), state=empty), "d"), "aucun_converti_a_decharger")
        self.assertEqual(deposit(empty, "M", order("d", "M", UC, "FM")), {"aucun_converti_a_decharger"})
        # Monde d'autrui : hors tranche au dépôt (pas de « DP » dans ce profil), refus motivé à la résolution.
        self.assertEqual(reason(finish(order("d", "M", UC, "GM"), state=state), "d"), "possession_au_poids_5_requise")
        self.assertEqual(deposit(state, "M", order("d", "M", UC, "GM")),
                         {"cargaison_populations_monde_d_autrui_hors_tranche"})
        self.assertEqual(deposit(state, "M", order("c", "M", LC, "GM")),
                         {"cargaison_populations_monde_d_autrui_hors_tranche"})

    def test_unload_refused_when_no_opening_death_is_guaranteed(self):
        # M0 : 25 habitants, plafond 20, limite 30 ; 7 convertis déchargés. Chaque excédentaire meurt une fois
        # sur deux : si les 5 survivent, 32 > 30 et la résolution lève. Refus au dépôt, plus une condition.
        state = scene(war("FM", "M", "M0", 7, 0, True), c=(("FM", 7),), M0={"population": 25})
        unload = order("d", "M", UC, "FM")
        raised = set()
        for k in range(2):
            try:
                finish(unload, state=state, draws=Draws(k))
            except UnsupportedScenario as error:
                raised.add(str(error))
        self.assertIn("surpopulation_a_l_arrivee", raised)
        self.assertEqual(deposit(state, "M", unload), {"surpopulation_a_l_arrivee"})
        # 5 convertis : 30 au plus, jamais au-delà ; le dépôt l'accepte.
        self.assertEqual(deposit(state, "M", order("d", "M", UC, "FM", 5)), set())

    def test_unloaded_converts_count_in_the_arrival_limit(self):
        # Plafond 12, 10 habitants : au plus 22 après les arrivées (§ IV.6 p. 21) ; 13 convertis déchargés.
        state = scene(war("FM", "M", "M0", 13, 0, True), c=(("FM", 13),), M0={"cap": 12})
        self.assertEqual(refusal(state, order("d", "M", UC, "FM")), "surpopulation_a_l_arrivee")
        self.assertIn("surpopulation_a_l_arrivee", deposit(state, "M", order("d", "M", UC, "FM")))
        self.assertIsNone(refusal(state, order("d", "M", UC, "FM", 12)))


class AboardTests(unittest.TestCase):
    """NBL-D133 : les convertis à bord ne convertissent pas, ne comptent pas et ne sont pas déconvertis."""

    def test_converts_aboard_do_not_convert_nor_count(self):
        fleet = war("FM", "M", "E0", 4, 6)
        with_cargo = scene(fleet, converts=(Converts("E0", "M", 2),), c=(("FM", 10),))
        without = scene(fleet, converts=(Converts("E0", "M", 2),))
        a, b = finish(state=with_cargo), finish(state=without)
        self.assertEqual(faiths(a), faiths(b))
        self.assertEqual(kinds(a, "conversion"), kinds(b, "conversion"))
        self.assertEqual(motives(a, "M"), motives(b, "M"))
        # 10 convertis à bord, 2 sur E0 : « 1 point pour 10 convertis » ne compte que ceux des mondes (D47).
        self.assertEqual(motives(a, "M")["convertis"], 0)

    def test_pc_do_not_deconvert_the_cargo(self):
        fleet = replace(war("FM", "M", "E0", 4, 6), cargo_mp=4)
        state = scene(fleet, war("FE", "E", "E0", 2, 0, True), converts=(Converts("E0", "M", 2),), c=(("FM", 4),))
        result = finish(Order("pc", "M", Action.UNLOAD_PC, "FM", None, 4), state=state, draws=Draws(0))
        self.assertEqual(aboard(result)[1], {"FM": 4})


# --- Combat ------------------------------------------------------------------------------------------------


def target_fleet():
    # 2 VC et 6 VT à CAR 1, 4 N et 2 C : touché par 5 VC, il garde 3 vaisseaux.
    return war("FM", "M", "E0", 2, 6)


class CombatTests(unittest.TestCase):
    def test_emperor_kills_non_converts_and_martyrs(self):
        state = scene(target_fleet(), war("FS", "E", "E0", 5), n=(("FM", 4),), c=(("FM", 2),), E0={"vp": 1})
        result = finish(Order("t", "E", FIRE, "FS", "FM"), state=state)
        # 3 populations perdues sur 4 N et 2 C : 3 × 2 / 6 = 1 C, 2 N (NBL-D134).
        self.assertEqual(kinds(result, "perte_n_combat"), [("FM", "M", "FS", 2)])
        self.assertEqual(kinds(result, "perte_c_combat"), [("FM", "M", "FS", 1)])
        self.assertEqual(aboard(result), ({"FM": 2}, {"FM": 1}))
        # L'Empereur perd 1 point par population, convertie ou non (§ VI.1, NBL-D116) ; M gagne 2 par martyr.
        self.assertEqual(motives(result, "E")["populations_detruites"], -3)
        self.assertEqual(motives(result, "M")["martyrs"], 2)
        self.assertEqual(kinds(result, "martyrs_en_cargaison"), [("FM", "M", "E", 1)])

    def test_no_martyr_when_killed_by_the_target_of_the_jihad(self):
        state = scene(target_fleet(), war("FS", "E", "E0", 5), n=(("FM", 4),), c=(("FM", 2),), E0={"vp": 1},
                      jihads=(Jihad("M", "E", 1),))
        result = finish(Order("t", "E", FIRE, "FS", "FM"), state=state)
        self.assertEqual(kinds(result, "perte_c_combat"), [("FM", "M", "FS", 1)])
        self.assertNotIn("martyrs", motives(result, "M"))

    def test_any_shot_that_may_empty_a_fleet_is_accepted_since_lot_g(self):
        # Un Empereur (1 VC) tire sur 2 VT de M : vide sans cargaison, la flotte survit ; chargée de 2
        # non-convertis, sa défense est doublée au plus et la base refuse la flotte vidée. La cargaison
        # d'autrui n'est pas publiée : le dépôt la prend pleine (NBL-D134), DEF publié sinon 1.
        shot = Order("t", "E", FIRE, "FS", "FM")
        loaded = scene(war("FM", "M", "E0", 0, 2), war("FS", "E", "E0", 1), n=(("FM", 2),), E0={"vp": 1})
        empty = scene(war("FM", "M", "E0", 0, 2), war("FS", "E", "E0", 1), E0={"vp": 1})
        with parite_fuzz.before_p8(loaded.profile):
            self.assertEqual(refusal(loaded, shot), "combat_flotte_detruite_hors_tranche")
        self.assertIsNone(refusal(loaded, shot))  # Lot P8 (NBL-D163) : la base vide la flotte chargée.
        self.assertIsNone(refusal(empty, shot))
        # Lot G (NBL-D191) : la garde de C5 (NBL-D134) ne refuse plus ces tirs, que la base résout.
        for state in (loaded, empty):
            self.assertEqual(deposit(state, "E", shot), set())
            self.assertEqual(deposit(state, "E", replace(shot, action=CFIRE)), set())
        # M7 ne change pas : le même tir d'un Empereur y reste admis au dépôt.
        self.assertEqual(deposit(replace(empty, profile=BASE, population_cargo=None, convert_cargo=None), "E", shot),
                         set())
        # Une flotte assez grosse : le tir reste admis.
        big = scene(war("FM", "M", "E0", 0, 8), war("FS", "E", "E0", 1), n=(("FM", 8),), E0={"vp": 1})
        self.assertEqual(deposit(big, "E", shot), set())

    def test_preview_warns_when_a_load_leaves_converts_of_another_faith(self):
        # E0 (E) : 10 habitants dont 4 convertis de M. « C x N » emmène des non-convertis ; avec la conversion du
        # poids 15, le monde peut finir entièrement converti et passer à M (R02 § VII.4 p. 44, NBL-D48).
        state = scene(war("FE", "E", "E0", 3, 8, True), converts=(Converts("E0", "M", 4),))
        load = order("c", "E", LN, "FE", 5)
        result = finish(load, state=state)
        self.assertEqual(kinds(result, "capture_conversion"), [("E0", "M", "E", None)])
        knowledge = view("E", state).knowledge
        for action in (LN, LP):
            effects = {e.order: e.conditions
                       for e in preview(knowledge, PROFILE, (replace(load, action=action),)).conditional}
            self.assertIn("monde_entierement_converti_a_verifier", effects["c"])
        mine = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "M", 4),))
        effects = {e.order: e.conditions
                   for e in preview(view("M", mine).knowledge, PROFILE, (order("c", "M", LN, "FM"),)).conditional}
        self.assertNotIn("monde_entierement_converti_a_verifier", effects["c"])
        from nebula._draft_html import _CONDITIONS
        self.assertIn("monde_entierement_converti_a_verifier", _CONDITIONS)

    def test_missionary_shooter_pays_or_gains_per_population(self):
        state = scene(target_fleet(), war("FS", "J", "E0", 5), n=(("FM", 4),), c=(("FM", 2),), E0={"vp": 1})
        result = finish(Order("t", "J", FIRE, "FS", "FM"), state=state)
        # 5 vaisseaux et 3 populations : −8 (D59 étendu aux populations, § VI.4 p. 29).
        self.assertEqual(motives(result, "J")["destructions_en_combat"], -8)
        self.assertEqual(motives(result, "M")["martyrs"], 2)
        # En Jihad contre M : +2 par vaisseau et par population détruits (D64) ; M garde ses martyrs.
        holy = finish(Order("t", "J", FIRE, "FS", "FM"), state=replace(state, jihad=replace(
            state.jihad, jihads=(Jihad("J", "M", 1),))))
        # Le +4 du Jihad (D63) : 6 vaisseaux (2 VC, 4 VT) et 4 populations (4 × 2 / 6 = 1,33 → 1 C, 3 N) : +20.
        self.assertEqual(kinds(holy, "perte_n_combat") + kinds(holy, "perte_c_combat"),
                         [("FM", "M", "FS", 3), ("FM", "M", "FS", 1)])
        self.assertEqual(motives(holy, "J")["destructions_en_jihad"], 20)
        self.assertNotIn("destructions_en_combat", motives(holy, "J"))
        self.assertEqual(motives(holy, "M")["martyrs"], 2)

    def test_concentrated_fire_splits_converts_and_non_converts(self):
        state = scene(war("FM", "M", "E0", 2, 10), war("FS", "E", "E0", 4), war("FT", "P", "E0", 3),
                      n=(("FM", 5),), c=(("FM", 5),), E0={"vp": 1})
        result = finish(Order("t", "E", FIRE, "FS", "FM"), Order("u", "P", FIRE, "FT", "FM"), state=state)
        lost_n = sum(a for *_, a in kinds(result, "perte_n_combat"))
        lost_c = sum(a for *_, a in kinds(result, "perte_c_combat"))
        # 4 populations perdues sur 5 N et 5 C : 2 N, 2 C ; puissances 4 et 3 (NBL-D60) : 1 N et 1 C chacun.
        self.assertEqual((lost_n, lost_c), (2, 2))
        self.assertEqual(kinds(result, "martyrs_en_cargaison"), [("FM", "M", "E", 1), ("FM", "M", "P", 1)])
        killed = Counter()
        for _, player, _, amount in kinds(result, "populations_detruites_en_cargaison"):
            killed[player] += amount
        self.assertEqual(sum(killed.values()), lost_n + lost_c)
        martyrs = Counter()
        for _, _, author, amount in kinds(result, "martyrs_en_cargaison"):
            martyrs[author] += amount
        self.assertEqual(sum(martyrs.values()), lost_c)
        self.assertEqual(motives(result, "M")["martyrs"], 2 * lost_c)
        for p in ("E", "P"):
            self.assertEqual(motives(result, p)["populations_detruites"], -killed[p])

    def test_loss_split_primitive(self):
        self.assertEqual(engine._split_cargo_loss(3, 4, 2), (2, 1))
        self.assertEqual(engine._split_cargo_loss(1, 1, 1), (1, 0))  # Demi-unité aux non-convertis.
        self.assertEqual(engine._split_cargo_loss(4, 1, 3), (1, 3))
        self.assertEqual(engine._split_cargo_loss(0, 4, 2), (0, 0))
        for lost in range(0, 8):
            for n in range(0, 5):
                for c in range(0, 5):
                    if lost <= n + c:
                        ln, lc = engine._split_cargo_loss(lost, n, c)
                        self.assertTrue(0 <= ln <= n and 0 <= lc <= c and ln + lc == lost, (lost, n, c))

    def test_probe_and_transfer_count_the_converts(self):
        # NBL-D117 : la place des vaisseaux restants garde MP, non-convertis et convertis de l'ouverture.
        # FM : 2 VC + 1 VT à CAR 1 (place 3), 1 non-converti et 2 convertis : la sonde laisserait 2 places.
        state = scene(war("FM", "M", "M0", 2, 1, True), war("GM", "M", "M0", 1, 0, True), n=(("FM", 1),),
                      c=(("FM", 2),))
        probe = Order("s", "M", Action.PROBE_VC, "FM", "E0")
        self.assertEqual(refusal(state, probe), "cargaison_de_populations_hors_tranche")
        self.assertIn("cargaison_de_populations_hors_tranche", deposit(state, "M", probe))
        give = Order("x", "M", Action.TRANSFER_VT, "FM", "GM", 1)
        self.assertEqual(refusal(state, give), "cargaison_de_populations_hors_tranche")
        light = scene(war("FM", "M", "M0", 2, 1, True), c=(("FM", 2),))
        self.assertIsNone(refusal(light, probe))
        self.assertEqual(deposit(light, "M", probe), set())


# --- Publication, reprise et rejeu -------------------------------------------------------------------------


class VisibilityTests(unittest.TestCase):
    def test_only_the_owner_sees_the_converts_aboard(self):
        state = scene(war("FM", "M", "M0", 3, 2, True), war("FE", "E", "M0", 1, 0, True),
                      converts=(Converts("M0", "M", 4),))
        result = finish(order("c", "M", LP, "FM"), state=state)
        own = project_report(result, m7.met_view("M", state))
        fm = next(f for f in own.knowledge.own_fleets if f.id == "FM")
        self.assertIsInstance(fm, OwnConvertFleet)
        self.assertEqual((carried_population(fm), carried_converts(fm)), (3, 2))
        self.assertTrue(convert_cargo_report_matches(own.knowledge, result.convert_cargo))
        self.assertTrue(population_cargo_report_matches(own.knowledge, result.population_cargo))
        foreign = project_report(result, m7.met_view("E", state))
        published = repr(asdict(foreign))
        for word in ("converts=2", "chargement_convertis", "OwnConvertFleet", "martyrs"):
            self.assertNotIn(word, published)
        with self.assertRaisesRegex(ValueError, "cargaison_convertis_publiee_invalide"):
            OwnConvertFleet("FM", "M0", 3, 2, 0, True, 3, 0)

    def test_report_page_shows_the_converts(self):
        from nebula._report_html import _MOTIVES, _world_details
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "M", 4),))
        result = finish(order("c", "M", LP, "FM"), state=state)
        report = project_report(result, m7.met_view("M", state))
        m0 = next(w for w in report.knowledge.worlds if w.id == "M0")
        page = _world_details(report, m0, (), lambda ident: f"/monde/{ident}")
        self.assertIn("FM · 3 VC + 2 VT · 0 MP + 3 non-convertis + 2 convertis en cargaison · En paix", page)
        self.assertEqual(_MOTIVES["martyrs"], "Martyrs")

    def test_labels_diagnostics_and_conditions(self):
        from nebula._draft_html import _ACTIONS as _LABELS, _CONDITIONS, _DIAGNOSTICS
        for action in NEW:
            self.assertIn(action, _LABELS)
        for code in ("convertis_reserves_au_missionnaire", "aucun_converti_a_decharger",
                     "cargaison_convertis_insuffisante"):
            self.assertIn(code, _DIAGNOSTICS)
        state = scene(war("FM", "M", "M0", 3, 2, True), converts=(Converts("M0", "M", 4),), c=(("FM", 1),))
        knowledge = view("M", state).knowledge
        orders = (order("c", "M", LP, "FM"), order("d", "M", UC, "FM"))
        effects = {e.order: e.conditions for e in preview(knowledge, PROFILE, orders).conditional}
        self.assertEqual(set(effects), {"c", "d"})
        for conditions in effects.values():
            for condition in conditions:
                self.assertIn(condition, _CONDITIONS)
        self.assertEqual({d.code for d in validate(knowledge, PROFILE, orders).diagnostics
                          if d.severity == "erreur"}, set())


class FlowTests(unittest.TestCase):
    def test_checkpoint_replay_and_next_turn(self):
        state = scene(war("FM", "M", "E0", 2, 6), war("FS", "E", "E0", 5), n=(("FM", 4),), c=(("FM", 2),),
                      E0={"vp": 1})
        now = [H - TICK]
        app = open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-e", 4, (Order("t", "E", FIRE, "FS", "FM"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual(result.convert_cargo, (ConvertCargo("FM", "M", 1),))
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(4)), result)
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        text = payload if isinstance(payload, str) else payload.decode()
        original = '"convert_cargo":[{"count":1,"faith":"M","fleet":"FM"}]'
        self.assertIn(original, text)
        for changed in ('"convert_cargo":[{"count":2,"faith":"M","fleet":"FM"}]',
                        '"convert_cargo":[{"count":1,"faith":"J","fleet":"FM"}]', '"convert_cargo":[]'):
            forged = text.replace(original, changed, 1)
            with self.assertRaises(ValueError):
                _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)
        # Contrefaçon cohérente en arithmétique : un converti perdu de plus, imputé à personne.
        loss = re.search(r'\{[^{}]*"kind":"perte_c_combat"[^{}]*\}', text).group(0)
        forged = text.replace(loss, loss.replace('"amount":1', '"amount":2')).replace(original, '"convert_cargo":[]')
        with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
            _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)
        # Partage N / C et martyrs (NBL-D134) : motif gonflé, événement gonflé, perte de convertis changée en
        # perte de non-convertis avec la cargaison finale accordée (total et Foi intacts).
        martyr = re.search(r'\{[^{}]*"kind":"martyrs_en_cargaison"[^{}]*\}', text).group(0)
        people = '"population_cargo":[{"count":2,"fleet":"FM"}]'
        self.assertIn('["martyrs",2]', text)
        self.assertIn(people, text)
        for forged in (text.replace('["martyrs",2]', '["martyrs",10]'),
                       text.replace(martyr, martyr.replace('"amount":1', '"amount":3')),
                       text.replace(loss, loss.replace("perte_c_combat", "perte_n_combat"))
                       .replace(original, '"convert_cargo":[{"count":2,"faith":"M","fleet":"FM"}]')
                       .replace(people, '"population_cargo":[{"count":1,"fleet":"FM"}]')):
            with self.subTest(forged=forged[:0]), self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)
        own = restored.report("compte-m")
        fm = next(f for f in own.knowledge.own_fleets if f.id == "FM")
        self.assertEqual((carried_population(fm), carried_converts(fm)), (2, 1))
        self.assertEqual(dict(own.score.motives)["martyrs"], 2)
        foreign = repr(asdict(restored.report("compte-e")))
        for word in ("perte_c_combat", "martyrs", "converts=1"):
            self.assertNotIn(word, foreign)
        nxt = following(state, result, "v5")
        with self.assertRaisesRegex(TurnFlowError, "cargaison_convertis_differente_du_resultat"):
            restored.open(replace(nxt, convert_cargo=()), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))
        # FM est sur E0, monde d'E : décharger y reste hors tranche dès le dépôt (NBL-D135).
        outcome = restored.submit("compte-m", 5, (order("d", "M", UP, "FM", 3),))
        self.assertIsNone(outcome.receipt)
        self.assertEqual({d.code for d in outcome.review.diagnostics},
                         {"cargaison_populations_monde_d_autrui_hors_tranche"})
        self.assertIsNotNone(restored.submit("compte-m", 5, (Order("v", "M", Action.MOVE, "FM", "M0"),)).receipt)

    def test_older_profiles_have_no_convert_cargo_field(self):
        app = m7.open_game(m7.scene(war("FM", "M", "N", 1, peaceful=True)))
        app.submit("compte-m", 4, ())
        self.assertNotIn('"convert_cargo"', str(_checkpoint.capture(app, {})))

    def test_replay_and_input_order(self):
        state = scene(war("FM", "M", "E0", 2, 6), war("FS", "E", "E0", 5), war("GM", "M", "M0", 3, 2, True),
                      n=(("FM", 4),), c=(("FM", 2),), converts=(Converts("M0", "M", 4),), E0={"vp": 1})
        orders = (Order("t", "E", FIRE, "FS", "FM"), order("c", "M", LP, "GM"))
        a = finish(*orders, state=state, draws=seeded_draws(3))
        b = finish(*reversed(orders), state=state, draws=seeded_draws(3))
        self.assertEqual(a, b)

    def test_pilot_provision_and_next_snapshot(self):
        """Pilote durable : amorce vide, « C 2 P » au monde de départ, puis copie vers le tour suivant."""
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from nebula.galaxy import GalaxySpec, generate_galaxy
        from nebula.local_pilot import next_snapshot, provision_pilot
        from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
        from test_turns import REFEREE
        draft = generate_galaxy(GalaxySpec(6, 6, 12, 2), 0)
        roles = {"A": "missionnaire", "B": "empereur"}
        entries = tuple(ChosenEntry("compte-" + n.lower(), (EntryChoice(roles[n], n, v),), 0)
                        for n, v in zip(roles, (11, 12)))
        settings = StartSettings("convertis", Resources(20, 20, 3, 9, 0), Resources(0, 0, 0, 0, 0),
                                 initial_rad=1, fleet_vc=2)
        start = freeze_start(draft, settings, entries, (("A", "3"), ("B", "9")))
        now = [H - TICK]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "convertis.sqlite3"
            with provision_pilot(path, start, PROFILE, H, "p1", clock=lambda: now[0], referee=REFEREE) as game:
                first = game._read()[0]._turn(1).initial
                self.assertEqual((first.population_cargo, first.convert_cargo), ((), ()))
                receipt = game.submit("compte-a", 1, (order("c", "A", LP, "3-1", 2),))
                self.assertIsNotNone(receipt.receipt, receipt.review)
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "41" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
                game.publish(1)
                nxt = next_snapshot(game, 1, "p2")
        # Aucun converti au départ : « C x P » ne prend que des non-convertis (NBL-D132).
        self.assertEqual((nxt.population_cargo, nxt.convert_cargo), ((PopulationCargo("3-1", 2),), ()))


# --- Tirage : NBL-D70 sur de vrais rapports publiés ---------------------------------------------------------


def cargo_state(rng, seed):
    """`jihad_state` de M7 sous C5 : non-convertis à bord d'une flotte possédée sur trois, convertis de sa Foi à
    bord d'une flotte de Missionnaire sur trois, dans la place restante après les MP (CAR 1)."""
    state = m7.jihad_state(rng, seed, profile=PROFILE)
    roles = {p.id: p.role for p in state.players}
    people, converted = [], []
    for f in state.fleets:
        room = f.vc + f.vt - f.cargo_mp
        if f.owner in roles and room > 0 and rng.random() < 0.35:
            n = rng.randint(1, room)
            people.append(PopulationCargo(f.id, n))
            room -= n
        if f.owner in roles and roles[f.owner] == "missionnaire" and room > 0 and rng.random() < 0.4:
            converted.append(ConvertCargo(f.id, f.owner, rng.randint(1, room)))
    # Les mines restent hors tranche (NBL-D127) : la plupart des mondes possédés n'en ont pas ici.
    worlds = tuple(World(*(getattr(w, f.name) for f in fields(World)))
                   if type(w) is engine.MiningWorld and rng.random() < 0.75 else w for w in state.worlds)
    worlds = tuple(replace(w, mining_capacity=0) if type(w) is World else w for w in worlds)
    return replace(state, game=f"c5-{seed}", worlds=worlds, population_cargo=tuple(people),
                   convert_cargo=tuple(converted))


def cargo_orders(rng, state, ident):
    """Lot de M7 (postures, sondages, PC, tirs, « J:j ») puis ordres de populations tirés de l'instantané, sans
    filtre de tranche : chargements N, C, P surtout chez soi mais aussi ailleurs, déchargements des flottes chargées, quantités parfois
    au-delà ; tirs sur les flottes chargées d'autrui ; sondages et cessions de ses flottes chargées."""
    roles = {p.id: p.role for p in state.players}
    orders = tuple(o for o in deconversion_orders(rng, state, ident)
                   if o.action in (Action.SET_WAR, Action.SET_PEACE, Action.PROBE_VC, Action.UNLOAD_PC,
                                   Action.EMIGRATE, Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS))
    orders += m7.jihad_orders(rng, state, ident) + fire_orders(rng, state, ident, orders)
    orders = list(orders)
    people = {e.fleet: e.count for e in state.population_cargo}
    converted = {e.fleet: e.count for e in state.convert_cargo}
    busy = {o.subject for o in orders if CATALOGUE[o.action].exclusive}
    owners = {w.id: w.owner for w in state.worlds}

    def new(action, subject, target=None, amount=None):
        orders.append(Order(f"{ident.lower()}-c{len(orders)}", ident, action, subject, target, amount))

    for f in state.fleets:
        if f.owner != ident:
            continue
        carried = people.get(f.id, 0) + converted.get(f.id, 0)
        home = owners.get(f.world) == ident  # Surtout chez soi, parfois ailleurs (refus de NBL-D135).
        if rng.random() < (0.7 if home else 0.12):
            action = rng.choice((LN, LC, LP, LC, LP)) if roles[ident] == "missionnaire" else rng.choice((LN, LP, LC))
            new(action, f.id, amount=None if rng.random() < 0.5 else rng.randint(1, 8))
        if (carried or rng.random() < 0.05) and rng.random() < (0.7 if home else 0.12):
            action = rng.choice((UN, UC, UP))
            pool = {UN: people.get(f.id, 0), UC: converted.get(f.id, 0), UP: carried}[action]
            new(action, f.id, amount=None if rng.random() < 0.5 else rng.randint(1, pool + 2))
        if carried and f.id not in busy and rng.random() < 0.3:
            mates = [g for g in state.fleets if g.owner == ident and g.world == f.world and g.id != f.id]
            if mates and rng.random() < 0.5:
                ship = Action.TRANSFER_VC if f.vc and (not f.vt or rng.random() < 0.5) else Action.TRANSFER_VT
                most = f.vc if ship is Action.TRANSFER_VC else f.vt
                if most:
                    new(ship, f.id, rng.choice(mates).id, rng.randint(1, most))
        targets = [g for g in state.fleets if g.world == f.world and g.owner not in (None, ident)
                   and (people.get(g.id) or converted.get(g.id)) and g.vc + g.vt > 2]
        if targets and f.id not in busy and f.vc + f.vt and rng.random() < 0.25:
            if not any(o.subject == f.id and o.action in (FIRE, CFIRE, Action.FIRE_PROTECTIONS) for o in orders):
                new(FIRE if rng.random() < 0.7 else CFIRE, f.id, rng.choice(targets).id)
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def chain(state, orders, seed, idle):
    """Résout `orders` puis `idle` tours sans ordre ; rend (rang, code) au premier refus, sinon None."""
    for k in range(1 + idle):
        try:
            result = finish(*(orders if k == 0 else ()), state=state, draws=seeded_draws(seed + k))
        except (InvalidTurn, UnsupportedScenario) as error:
            return k, str(error)
        state = following(state, result, f"v{state.turn + 1}")
    return None


def cargo_codes(orders):
    return {o.id for o in orders if o.action in engine.POPULATION_CARGO_ACTIONS}


def hidden_places(report, orders):
    """Ordres qui font entrer une flotte ou des émigrants dans un monde non observé ce tour. Un tir sur une flotte
    d'autrui n'en est pas : sa cargaison n'est pas publiée (`[?]`, NBL-D112), mais la garde du dépôt la prend
    pleine, au pire cas (NBL-D134) ; un tir qui peut vider la flotte est refusé."""
    knowledge = report.knowledge
    fresh = {w.id for w in knowledge.worlds
             if getattr(w, "seen_turn", None) == knowledge.turn and getattr(w, "details", None) is not None}
    return {o.id for o in orders
            if o.action in (Action.MOVE, Action.EMIGRATE, Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS)
            and o.target not in fresh}


def check_turn(stats, state, result, app):
    """Contrôles de C5 sur un tour publié : cargaison N et C cohérente et dans la place, Foi du propriétaire,
    partage des pertes au prorata (NBL-D134), martyrs et points, visibilité (NBL-D112, NBL-D130)."""
    opening_n = Counter({e.fleet: e.count for e in state.population_cargo})
    opening_c = Counter({e.fleet: e.count for e in state.convert_cargo})
    n, c = Counter(opening_n), Counter(opening_c)
    at_14_n, at_14_c = Counter(opening_n), Counter(opening_c)
    lost_n, lost_c, killed, martyred = Counter(), Counter(), Counter(), Counter()
    for e in result.events:
        delta = {"dechargement_populations": (-1, 0), "chargement_populations": (1, 0),
                 "dechargement_convertis": (0, -1), "chargement_convertis": (0, 1)}.get(e.kind)
        if delta is not None:
            n[e.subject] += delta[0] * e.amount
            c[e.subject] += delta[1] * e.amount
            at_14_n[e.subject] += delta[0] * e.amount
            at_14_c[e.subject] += delta[1] * e.amount
            stats[e.kind] += 1
            if e.kind.startswith("chargement"):
                stats["monde_vide_par_chargement"] += world(result, e.target, "13").population < 1
        elif e.kind == "perte_n_combat":
            n[e.subject] -= e.amount
            lost_n[e.subject] += e.amount
        elif e.kind == "perte_c_combat":
            c[e.subject] -= e.amount
            lost_c[e.subject] += e.amount
        elif e.kind == "populations_detruites_en_cargaison":
            killed[e.player] += e.amount
        elif e.kind == "martyrs_en_cargaison":
            martyred[e.player] += e.amount
    final_n, final_c = aboard(result)
    stats["cargaison_incoherente"] += (final_n != {k: v for k, v in n.items() if v}
                                       or final_c != {k: v for k, v in c.items() if v})
    fleets = {f.id: f for f in result.final.fleets}
    for ident in set(final_n) | set(final_c):
        f = fleets.get(ident)
        stats["cargaison_au_dela_de_la_place"] += (
            f is None or f.cargo_mp + final_n.get(ident, 0) + final_c.get(ident, 0) > f.vc + f.vt)
    stats["foi_incoherente"] += any(e.faith != fleets[e.fleet].owner for e in result.convert_cargo)
    for ident in set(lost_n) | set(lost_c):
        expected = engine._split_cargo_loss(lost_n[ident] + lost_c[ident], at_14_n[ident], at_14_c[ident])
        stats["partage_incoherent"] += expected != (lost_n[ident], lost_c[ident])
    stats["pertes_populations_incoherentes"] += sum(lost_n.values()) + sum(lost_c.values()) != sum(killed.values())
    stats["populations_perdues_en_combat"] += sum(lost_n.values()) + sum(lost_c.values())
    stats["convertis_perdus_en_combat"] += sum(lost_c.values())
    stats["martyrs"] += sum(martyred.values())
    roles = {p.id: p.role for p in state.players}
    for p in state.players:
        got = motives(result, p.id)
        stats["points_martyrs_incoherents"] += got.get("martyrs", 0) != 2 * martyred[p.id]
        if roles[p.id] != "missionnaire":
            stats["points_cargaison_incoherents"] += got.get("populations_detruites", 0) != -killed[p.id]
        report = app.report("compte-" + p.id.lower())
        mine = {f.id for f in result.final.fleets if f.owner == p.id}
        stats["cargaison_publiee_incoherente"] += not (
            convert_cargo_report_matches(report.knowledge, tuple(e for e in result.convert_cargo if e.fleet in mine))
            and population_cargo_report_matches(report.knowledge,
                                                tuple(e for e in result.population_cargo if e.fleet in mine)))
        published = repr(asdict(report))
        stats["fuite_cargaison"] += any(kind in published for kind in (
            "chargement_populations", "dechargement_populations", "chargement_convertis", "dechargement_convertis",
            "perte_n_combat", "perte_c_combat", "martyrs_en_cargaison", "populations_detruites_en_cargaison"))
        stats["fuite_cargaison"] += any(isinstance(f, (OwnPopulationFleet, OwnConvertFleet))
                                        for f in report.foreign_fleets)


def fuzz_game(rng, seed, tally, with_orders=2, without=1, idle=3, restore=False):
    """Une partie sur `GameTurns` : `with_orders` tours avec ordres (rapports publiés, dépôt, second dépôt sans
    les ordres refusés, `close`, `resolve`, `publish`), puis `without` tours sans ordre. Chaque lot accepté est
    aussi résolu seul (les autres joueurs sans ordre), suivi de `idle` tours sans ordre (NBL-D70).
    `restore` (lot Q, bloc B) : après chaque tour publié, la partie entière passe par le point de reprise
    (`reprises_exactes` ou `reprise_refusee:<motif>`)."""
    stats, alone, combined, deposits = tally
    start = cargo_state(rng, seed)
    if chain(start, (), seed, 0):
        stats["amorces_ecartees"] += 1
        return
    now = [H - TICK]
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in start.players},
                    tuple(view(p.id, start) for p in start.players), clock=lambda: now[0], mode=Mode.AUTOMATED)
    state, deadline, plans = start, H, {}
    for step in range(with_orders + without):
        app.open(state, deadline)
        now[0] = deadline - TICK
        lots = {}
        for p in state.players:
            if step >= with_orders:
                break
            account = "compte-" + p.id.lower()
            report, orders = app.report(account), cargo_orders(rng, state, p.id)
            first = app.submit(account, state.turn, orders)
            flagged = set()
            for d in first.review.diagnostics:
                if d.severity == "erreur":
                    deposits[d.code] += 1
                    flagged.update(d.orders)
            kept = orders if first.receipt is not None else tuple(o for o in orders if o.id not in flagged)
            if kept is not orders and (not kept or app.submit(account, state.turn, kept).receipt is None):
                kept = ()
                app.submit(account, state.turn, ())
            if kept:
                lots[p.id] = (kept, report)
                for o in kept:
                    stats["ordres_acceptes:" + o.action.name] += o.action in engine.POPULATION_CARGO_ACTIONS
        now[0] = deadline
        batch = app.close(state.turn)
        draws = seed * 1000 + step
        if lots and not chain(state, (), draws, idle):
            for ident, (orders, report) in lots.items():
                stats["lots_acceptes"] += 1
                bad = chain(state, orders, draws, idle)
                if not bad:
                    continue
                hidden = hidden_places(report, orders)
                label = "seul"
                if hidden and not chain(state, tuple(o for o in orders if o.id not in hidden), draws, idle):
                    label = "information_cachee"
                elif bad[1] not in C5_CODES and chain(state, tuple(o for o in orders if o.id not in cargo_codes(orders)),
                                                      draws, idle):
                    # Limite de M7 : le même lot sans ses ordres de populations lève aussi.
                    label = "limite_de_m7"
                alone[(label, bad[1])] += 1
        try:
            app.resolve(state.turn, seeded_draws(draws))
        except (InvalidTurn, UnsupportedScenario) as error:
            combined[str(error)] += 1
            return
        app.publish(state.turn)
        result = app._publication._resolved[state.turn].result
        stats["tours_resolus"] += 1
        stats["tours_sans_ordre_resolus"] += not lots
        if restore:
            plans[state.turn] = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
                _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
            payload = _checkpoint.capture(app, plans)
            try:
                restored, again = _checkpoint.restore(payload, lambda: deadline)
                stats["reprises_exactes"] += _checkpoint.capture(restored, again) == payload
            except ValueError as error:
                stats["reprise_refusee:" + str(error)] += 1
        if resolve_turn(state, batch.engine_batch, seeded_draws(draws)) != result:
            stats["rejeu_different"] += 1
        check_turn(stats, state, result, app)
        state = following(state, result, f"v{state.turn + 1}")
        deadline += timedelta(days=7)


def run_fuzz(base_seed, games, **kwargs):
    rng = random.Random(base_seed)
    tally = (Counter(), Counter(), Counter(), Counter())
    for seed in range(games):
        fuzz_game(rng, base_seed * 100000 + seed, tally, **kwargs)
    return tally


class FuzzTests(unittest.TestCase):
    """NBL-D70 pour C5 sur les vrais rapports publiés : graine 1, 40 parties de deux tours avec ordres puis un
    sans ; chaque lot accepté est rejoué seul puis suivi de trois tours sans ordre. Aucune levée d'un lot seul
    qui ne soit due à une information cachée ou à une limite de M7 (le lot sans ses ordres de populations lève
    aussi) ; jamais un code de C1, C2 ou C5. Les mesures de `docs/cargaison-populations.md` jouent plus loin."""

    def test_no_accepted_lot_raises_on_its_own(self):
        stats, alone, combined, deposits = run_fuzz(1, 40)
        self.assertEqual({k: n for k, n in alone.items() if k[0] == "seul"}, {})
        self.assertFalse({code for _, code in alone} & C5_CODES, alone)
        self.assertFalse(set(combined) & C5_CODES, combined)
        for key in ("rejeu_different", "cargaison_incoherente", "cargaison_au_dela_de_la_place", "foi_incoherente",
                    "partage_incoherent", "pertes_populations_incoherentes", "points_martyrs_incoherents",
                    "points_cargaison_incoherents", "cargaison_publiee_incoherente", "fuite_cargaison",
                    "monde_vide_par_chargement"):
            self.assertEqual(stats[key], 0, (key, stats))
        for key in ("lots_acceptes", "chargement_convertis", "dechargement_convertis", "chargement_populations",
                    "dechargement_populations", "tours_sans_ordre_resolus"):
            self.assertGreater(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
