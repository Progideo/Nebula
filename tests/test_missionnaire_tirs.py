"""Lot « Martyrs » : profil `missionnaire-tirs/1`, tirs sur les populations et les industries dans la chaîne du
Missionnaire, convertis d'un monde tués, martyrs et points.

R02 § VII.1.1 p. 36 (« Les populations (sans distinction de convertis et de non-convertis) Les VP seront détruits
avant les populations » ; « F_f * P », « F_f * I »), § VI.4 p. 29 (« 2 points par martyr », « Un martyr est une
population convertie tuée par un autre joueur », « Sauf si la personne tuant le converti est celle à qui le
missionnaire a déclaré le Jihad » ; « Il perd un point par vaisseau, population ou par industrie qu'il détruit en
combat sauf s'il a déclaré le Jihad à cet adversaire »), § VI.4.1 p. 29 (Jihad, monde corrompu), § VI.4.2 p. 30
(une flotte ne tire pas sélectivement), § VI.1 p. 27 et § VI.3 p. 28 (−1 par population détruite), § VII.4 p. 44
(« Un monde sans population est toujours neutre »), § VIII.1 p. 47 (poids 14). NBL-D179 à NBL-D185.
"""

from collections import Counter
from dataclasses import replace
from datetime import timedelta
import random
import re
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula._jihad_turn import Jihad, WorldRecord
from nebula.coloniser import (
    CATALOGUE, MISSIONARY_CARGO_PROFILE, MISSIONARY_WORLD_FIRE_PROFILE, Action, Converts, InvalidTurn, Order,
    UnsupportedScenario, action_supported, resolve_turn,
)
from nebula.turns import GameTurns, Mode
import test_missionnaire_cargaison as c5
import test_missionnaire_jihad as m7
from test_missionnaire_conversion import seeded_draws, war
from test_missionnaire_martyrs import enabled
from test_turns import H, TICK


PROFILE = MISSIONARY_WORLD_FIRE_PROFILE
BASE = MISSIONARY_CARGO_PROFILE
FP, FI = Action.FIRE_POPULATIONS, Action.FIRE_INDUSTRIES
NEW_KINDS = ("convertis_avant_tir", "convertis_tues_par_tir", "martyrs_tir_populations")
# Carte de M3 sous C5 : E0 (E), J0 (J), K0 (K), M0 (M), P0 (P), 10 habitants ; N neutre. M, J, K Missionnaires ;
# E, P Empereurs ; ATT, DEF et CAR 1 : 10 VC tuent 5 populations.
STATE = replace(c5.STATE, game="missionnaire-tirs", profile=PROFILE)
# Refus propres au lot : jamais levés à la résolution d'un lot accepté seul.
LOT_CODES = frozenset(("martyrs_tir_populations_hors_tranche", "populations_tuees_par_tir_hors_tranche",
                       "industries_detruites_par_tir_hors_tranche", "tir_monde_mine_hors_tranche"))


def scene(*fleets, state=STATE, **kwargs):
    return c5.scene(*fleets, state=state, **kwargs)


def corrupted_scene():
    """M en Jihad contre J ; P0 de P, corrompu par J (premier capteur), 6 industries."""
    state = m7.scene(war("FM", "M", "P0", 10), jihads=(Jihad("M", "J", 1),), records=(WorldRecord("P0", "J"),),
                     state=STATE, P0={"industries": 6})
    return replace(state, population_cargo=(), convert_cargo=())


def finish(*orders, state=STATE, draws=None):
    return c5.finish(*orders, state=state, draws=draws)


def fire(ident, player, fleet, action=FP):
    return Order(ident, player, action, fleet)


def kinds(result, *names):
    return [(e.kind, e.subject, e.player, e.target, e.amount) for e in result.events if e.kind in names]


def motives(result, ident):
    return dict(result.score(ident).motives)


def refusal(state, *orders):
    try:
        finish(*orders, state=state)
    except (InvalidTurn, UnsupportedScenario) as error:
        return str(error)
    return None


def played(state, lots, seed=4):
    """Un tour joué par `GameTurns` (dépôt, `close`, `resolve`, `publish`) puis capturé ; rend (résultat, texte)."""
    now = [H - TICK]
    app = c5.open_game(state, clock=lambda: now[0])
    for player, orders in lots.items():
        submitted = app.submit("compte-" + player.lower(), state.turn, orders)
        assert submitted.receipt is not None, submitted.review
    now[0] = H
    batch = app.close(state.turn)
    app.resolve(state.turn, seeded_draws(seed))
    result = app._publication._resolved[state.turn].result
    plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
        _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
    app.publish(state.turn)
    payload = _checkpoint.capture(app, {state.turn: plan})
    return result, payload if isinstance(payload, str) else payload.decode()


def restore(text):
    return _checkpoint.restore(text, lambda: H)


# --- Profil -------------------------------------------------------------------------------------------------


class ProfileTests(unittest.TestCase):
    def test_profile_is_c5_plus_the_world_fire_and_the_martyrs(self):
        self.assertEqual(enabled(PROFILE), enabled(BASE) | {
            "missionary_world_fire_supported", "world_fire_supported", "world_fire_martyrs_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)} | {FP, FI})
        self.assertFalse(engine.robotron_world_fire_supported(PROFILE))
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n != "COMPLETE_PROFILE"] + [engine.Profile()]
        self.assertGreater(len(profiles), 100)
        for profile in profiles:
            if profile != PROFILE:
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.missionary_world_fire_supported(profile))
                    self.assertFalse(engine.world_fire_martyrs_supported(profile))
                    self.assertEqual(engine.world_fire_supported(profile), profile == engine.WORLD_FIRE_PROFILE)

    def test_the_base_refuses_the_orders(self):
        older = scene(war("FE", "E", "J0", 10), state=replace(STATE, profile=BASE))
        self.assertEqual(refusal(older, fire("a", "E", "FE")), "ordre_hors_tranche")
        self.assertEqual(c5.deposit(older, "E", fire("a", "E", "FE")), {"ordre_hors_tranche"})


# --- Convertis tués et martyrs ------------------------------------------------------------------------------


class MartyrTests(unittest.TestCase):
    def test_emperor_kills_converts_at_the_ratio_and_makes_martyrs(self):
        # J0 : 10 habitants dont 4 convertis de M. 5 tués : 3 N et 2 C (2 = 5 × 4 / 10) ; M +4 ; E −5.
        state = scene(war("FE", "E", "J0", 10), converts=(Converts("J0", "M", 4),))
        result = finish(fire("e", "E", "FE"), state=state)
        self.assertEqual(kinds(result, "populations_tuees_par_tir", *NEW_KINDS), [
            ("convertis_avant_tir", "J0", "M", None, 4), ("populations_tuees_par_tir", "J0", "E", "J", 5),
            ("convertis_tues_par_tir", "J0", "E", "M", 2), ("martyrs_tir_populations", "J0", "M", "E", 2)])
        self.assertEqual(motives(result, "M")["martyrs"], 4)
        self.assertEqual(motives(result, "E")["populations_detruites"], -5)
        self.assertEqual(c5.faiths(result)["J0"], ("M", 2))
        self.assertEqual(c5.world(result, "J0", "14").population, 5)

    def test_half_unit_goes_to_the_non_converts(self):
        # 5 tués sur 10 habitants dont 5 convertis : 2,5 convertis, la demi-unité aux non-convertis (NBL-D53).
        state = scene(war("FE", "E", "J0", 10), converts=(Converts("J0", "M", 5),))
        result = finish(fire("e", "E", "FE"), state=state)
        self.assertEqual(kinds(result, "convertis_tues_par_tir"), [("convertis_tues_par_tir", "J0", "E", "M", 2)])

    def test_missionary_shooter_pays_and_his_own_converts_are_no_martyrs(self):
        state = scene(war("FM", "M", "J0", 10), converts=(Converts("J0", "M", 4),))
        result = finish(fire("m", "M", "FM"), state=state)
        self.assertEqual(kinds(result, "martyrs_tir_populations"), [])
        self.assertNotIn("martyrs", motives(result, "M"))
        self.assertEqual(motives(result, "M")["destructions_en_combat"], -5)
        other = finish(fire("m", "M", "FM"), state=scene(war("FM", "M", "J0", 10), converts=(Converts("J0", "K", 4),)))
        self.assertEqual(motives(other, "K")["martyrs"], 4)
        self.assertEqual(motives(other, "M")["destructions_en_combat"], -5)

    def test_jihad_exception_and_holy_points(self):
        # K a déclaré le Jihad à E : les convertis de K tués par E ne sont pas des martyrs.
        state = scene(war("FE", "E", "J0", 10), converts=(Converts("J0", "K", 4),), jihads=(Jihad("K", "E", 1),))
        result = finish(fire("e", "E", "FE"), state=state)
        self.assertEqual(kinds(result, "martyrs_tir_populations"), [])
        self.assertNotIn("martyrs", motives(result, "K"))
        # M en Jihad contre J tire sur J0 : +2 par population tuée, convertis compris, sans pénalité ; martyrs à K.
        state = scene(war("FM", "M", "J0", 10), converts=(Converts("J0", "K", 4),), jihads=(Jihad("M", "J", 1),))
        result = finish(fire("m", "M", "FM"), state=state)
        # +4 en ATT contre J (NBL-D63) : 8 tués.
        self.assertEqual(kinds(result, "populations_tuees_par_tir"), [("populations_tuees_par_tir", "J0", "M", "J", 8)])
        self.assertEqual(motives(result, "M")["destructions_en_jihad"], 16)
        self.assertNotIn("destructions_en_combat", motives(result, "M"))
        self.assertEqual(motives(result, "K")["martyrs"], 6)  # 8 × 4 / 10 = 3,2 : 3 martyrs.

    def test_concentrated_fire_splits_non_converts_and_converts_separately(self):
        state = scene(war("FE", "E", "J0", 6), war("FP", "P", "J0", 4), converts=(Converts("J0", "M", 4),))
        result = finish(fire("e", "E", "FE"), fire("p", "P", "FP"), state=state)
        killed = {e.player: e.amount for e in result.events if e.kind == "populations_tuees_par_tir"}
        lost_c = {e.player: e.amount for e in result.events if e.kind == "convertis_tues_par_tir"}
        self.assertEqual(sum(killed.values()), 5)
        self.assertEqual(sum(lost_c.values()), 2)
        self.assertEqual(motives(result, "M")["martyrs"], 4)
        for p in ("E", "P"):
            self.assertEqual(motives(result, p).get("populations_detruites"), -killed[p])

    def test_emptied_world_is_neutral_without_converts(self):
        state = scene(war("FE", "E", "J0", 40), converts=(Converts("J0", "M", 4),))
        result = finish(fire("e", "E", "FE"), state=state)
        self.assertIn(("monde_vide_apres_tir", "J0", None, "J", None), kinds(result, "monde_vide_apres_tir"))
        self.assertNotIn("J0", c5.faiths(result))
        self.assertIsNone(c5.world(result, "J0").owner)
        self.assertEqual(motives(result, "M")["martyrs"], 8)

    def test_world_left_fully_converted_passes_to_the_faith(self):
        # J0 : 10 habitants dont 9 convertis de M ; 5 tués : 0 N et 5 C (4,5 → 4 C ? non : 5 × 9 / 10 = 4,5 → 4).
        state = scene(war("FE", "E", "J0", 10, peaceful=True), converts=(Converts("J0", "M", 9),))
        result = finish(fire("e", "E", "FE"), state=state)
        lost = kinds(result, "convertis_tues_par_tir")[0][-1]
        self.assertEqual(lost, 4)
        # 5 convertis pour 5 habitants : le monde entièrement converti passe à M à l'étape de capture.
        self.assertEqual(c5.world(result, "J0").owner, "M")

    def test_industry_fire_of_a_missionary(self):
        state = scene(war("FM", "M", "J0", 10), converts=(Converts("J0", "K", 4),), J0={"industries": 6})
        result = finish(fire("m", "M", "FM", FI), state=state)
        self.assertEqual(kinds(result, "industries_detruites_par_tir"),
                         [("industries_detruites_par_tir", "J0", "M", "J", 5)])
        self.assertEqual(motives(result, "M")["destructions_en_combat"], -5)
        self.assertEqual(kinds(result, *NEW_KINDS), [])

    def test_industries_of_a_third_party_on_a_corrupted_world_cost_a_point(self):
        # M en Jihad contre J ; P0 appartient à P, J en a été le premier capteur. R02 § VI.4.1 : le +2 du monde
        # corrompu ne vaut que pour « vaisseaux et populations » ; les industries de P suivent D59 (−1).
        for action, kind, holy, ordinary in ((FI, "industries_detruites_par_tir", None, -5),
                                             (FP, "populations_tuees_par_tir", 10, None)):
            with self.subTest(action=action.value):
                result = finish(fire("m", "M", "FM", action), state=corrupted_scene())
                self.assertEqual(kinds(result, kind), [(kind, "P0", "M", "P", 5)])
                self.assertEqual(motives(result, "M").get("destructions_en_jihad"), holy)
                self.assertEqual(motives(result, "M").get("destructions_en_combat"), ordinary)
                self.assertEqual(bool(kinds(result, "destruction_en_jihad")), holy is not None)


class OutsideSliceTests(unittest.TestCase):
    def test_several_faiths_on_the_world(self):
        # K émigre ses convertis vers J0, qui porte ceux de M : deux Foi au poids 14.
        state = scene(war("FE", "E", "J0", 10), converts=(Converts("J0", "M", 4), Converts("K0", "K", 6)),
                      K0={"links": ("N", "J0"), "industries": 10}, J0={"links": ("M0", "K0")})
        emigrate = Order("k", "K", Action.EMIGRATE_CONVERTS, "K0", "J0", 2)
        self.assertIsNone(refusal(state, emigrate))
        self.assertEqual(refusal(state, emigrate, fire("e", "E", "FE")), "martyrs_plusieurs_fois_hors_tranche")

    def test_own_emigration_of_converts_to_the_fired_world_is_refused_at_deposit(self):
        state = scene(war("FK", "K", "J0", 10), converts=(Converts("J0", "M", 4), Converts("K0", "K", 6)),
                      K0={"links": ("N", "J0"), "industries": 10}, J0={"links": ("M0", "K0")})
        orders = (Order("k", "K", Action.EMIGRATE_CONVERTS, "K0", "J0", 2), fire("f", "K", "FK"))
        self.assertEqual(refusal(state, *orders), "martyrs_plusieurs_fois_hors_tranche")
        self.assertEqual(c5.deposit(state, "K", *orders), {"tir_populations_et_emigration_convertis_hors_tranche"})
        self.assertEqual(c5.deposit(state, "K", fire("f", "K", "FK")), set())


# --- Point de reprise -----------------------------------------------------------------------------------------


class FlowTests(unittest.TestCase):
    def test_checkpoint_recomputes_converts_martyrs_and_points(self):
        state = scene(war("FE", "E", "J0", 10), war("FM", "M", "P0", 10), converts=(Converts("J0", "K", 4),))
        result, text = played(state, {"E": (fire("e", "E", "FE"),), "M": (fire("m", "M", "FM"),)})
        self.assertEqual(motives(result, "K")["martyrs"], 4)
        restored, _ = restore(text)
        self.assertEqual(restored._publication._resolved[4].result, result)
        before = re.search(r'\{[^{}]*"kind":"convertis_avant_tir"[^{}]*\}', text).group(0)
        lost = re.search(r'\{[^{}]*"kind":"convertis_tues_par_tir"[^{}]*\}', text).group(0)
        martyr = re.search(r'\{[^{}]*"kind":"martyrs_tir_populations"[^{}]*\}', text).group(0)
        self.assertIn('["martyrs",4]', text)
        self.assertIn('["populations_detruites",-5]', text)
        forgeries = {
            "motif": text.replace('["martyrs",4]', '["martyrs",6]'),
            "martyrs": text.replace(martyr, martyr.replace('"amount":2', '"amount":3')),
            "perte_c": text.replace(lost, lost.replace('"amount":2', '"amount":1')),
            "avant": text.replace(before, before.replace('"amount":4', '"amount":5')),
            "foi": text.replace(before, before.replace('"player":"K"', '"player":"M"')),
            "sans_convertis": text.replace(before + ",", "").replace(lost + ",", "").replace(martyr + ",", "")
                                  .replace('["martyrs",4]', '["martyrs",0]'),
            "points_e": text.replace('["populations_detruites",-5]', '["populations_detruites",-3]'),
            "points_m": text.replace('["destructions_en_combat",-5]', '["destructions_en_combat",-4]'),
        }
        for name, forged in forgeries.items():
            if forged == text:
                continue
            with self.subTest(forgery=name), self.assertRaises(ValueError):
                restore(forged)

    def test_checkpoint_requires_and_bounds_the_converts_of_a_touched_world(self):
        # J0 surpeuplé (24 habitants) : la mortalité d'initialisation le « touche » avant le poids 14.
        state = scene(war("FE", "E", "J0", 10), converts=(Converts("J0", "K", 4),), J0={"population": 24})
        result, text = played(state, {"E": (fire("e", "E", "FE"),)})
        restore(text)
        before = re.search(r'\{[^{}]*"kind":"convertis_avant_tir"[^{}]*\}', text).group(0)
        lost = re.search(r'\{[^{}]*"kind":"convertis_tues_par_tir"[^{}]*\}', text).group(0)
        martyr = re.search(r'\{[^{}]*"kind":"martyrs_tir_populations"[^{}]*\}', text).group(0)
        self.assertIn('"amount":1', lost)
        self.assertIn('["martyrs",2]', text)
        forgeries = {
            # Plus de convertis que l'ouverture (4) sans arrivée, martyrs et motif recalculés en conséquence.
            "avant_gonfle": text.replace(before, before.replace('"amount":4', '"amount":10'))
                                .replace(lost, lost.replace('"amount":1', '"amount":2'))
                                .replace(martyr, martyr.replace('"amount":1', '"amount":2'))
                                .replace('["martyrs",2]', '["martyrs",4]'),
            # Entrée supprimée avec les martyrs : les convertis de l'ouverture n'ont pas pu partir.
            "sans_convertis": text.replace(before + ",", "").replace(lost + ",", "").replace(martyr + ",", "")
                                  .replace('["martyrs",2]', '["martyrs",0]'),
        }
        for name, forged in forgeries.items():
            self.assertNotEqual(forged, text, name)
            with self.subTest(forgery=name), self.assertRaises(ValueError):
                restore(forged)

    def test_checkpoint_refuses_holy_points_for_third_party_industries(self):
        result, text = played(corrupted_scene(), {"M": (fire("m", "M", "FM", FI),)})
        restore(text)
        self.assertIn('["destructions_en_combat",-5]', text)
        loss = re.search(r'\{[^{}]*"kind":"industries_detruites_par_tir"[^{}]*\}', text).group(0)
        trace = '{"amount":5,"kind":"destruction_en_jihad","phase":"14","player":"M","subject":"FM","target":"P0"}'
        forgeries = {
            "plus_2": text.replace(loss, loss + "," + trace)
                          .replace('["destructions_en_combat",-5]', '["destructions_en_jihad",10]'),
            "sans_penalite": text.replace(',["destructions_en_combat",-5]', '')
                                 .replace('["destructions_en_combat",-5],', ''),
        }
        for name, forged in forgeries.items():
            self.assertNotEqual(forged, text, name)
            with self.subTest(forgery=name), self.assertRaises(ValueError):
                restore(forged)

    def test_replay_is_identical_and_order_free(self):
        state = scene(war("FE", "E", "J0", 6), war("FP", "P", "J0", 4), converts=(Converts("J0", "M", 4),))
        orders = (fire("e", "E", "FE"), fire("p", "P", "FP"))
        self.assertEqual(finish(*orders, state=state, draws=seeded_draws(3)),
                         finish(*reversed(orders), state=state, draws=seeded_draws(3)))


# --- Tirage NBL-D70 -------------------------------------------------------------------------------------------
# Chaque lot accepté au dépôt (`GameTurns.submit` sur le vrai rapport publié) est rejoué seul puis suivi de trois
# tours sans ordre ; une levée est classée « information cachée », « limite de la base » (le même lot sans ses tirs
# sur un monde lève aussi) ou « seul », réduite par ddmin. Chaque tour publié est capturé et restauré : le point de
# reprise recalcule les pertes N / C, les martyrs et les points.


def fire_state(rng, seed):
    """`cargo_state` de C5 sous ce profil, avec des convertis sur des mondes d'autrui où se tiennent des flottes."""
    state = c5.cargo_state(rng, seed)
    roles = {p.id: p.role for p in state.players}
    faiths = sorted(i for i, r in roles.items() if r == "missionnaire")
    converts = {c.world: c for c in state.converts or ()}
    for w in state.worlds:
        if (w.owner is not None and w.kind == "ordinaire" and w.population > 1 and w.id not in converts
                and rng.random() < 0.6):
            faith = rng.choice(faiths)
            converts[w.id] = Converts(w.id, faith, rng.randint(1, w.population - 1))
    return replace(state, game=f"mt-{seed}", profile=PROFILE,
                   converts=tuple(converts[k] for k in sorted(converts)))


def lot_orders(rng, state, ident):
    """Lot de C5, puis tirs sur les populations ou les industries des flottes en orbite d'un monde d'autrui."""
    orders = list(c5.cargo_orders(rng, state, ident))
    busy = {o.subject for o in orders if CATALOGUE[o.action].exclusive}
    owners = {w.id: w.owner for w in state.worlds}
    for f in state.fleets:
        if f.owner != ident or f.id in busy or owners.get(f.world) in (None, ident) or rng.random() < 0.4:
            continue
        if rng.random() < 0.5:  # Un tir seul, sans les autres ordres de la flotte : lot plausible.
            orders = [o for o in orders if o.subject != f.id]
        orders.append(Order(f"{ident.lower()}-w{len(orders)}", ident, FP if rng.random() < 0.75 else FI, f.id))
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def chain(state, orders, seed, idle):
    for k in range(1 + idle):
        try:
            result = finish(*(orders if k == 0 else ()), state=state, draws=seeded_draws(seed + k))
        except (InvalidTurn, UnsupportedScenario) as error:
            return k, str(error)
        state = c5.following(state, result, f"v{state.turn + 1}")
    return None


def ddmin(orders, fails):
    """Réduction delta (Zeller) : plus petit sous-lot qui lève encore."""
    n = 2
    while len(orders) >= 2:
        size = max(1, len(orders) // n)
        chunks = [orders[i:i + size] for i in range(0, len(orders), size)]
        for i, _ in enumerate(chunks):
            rest = tuple(o for j, c in enumerate(chunks) if j != i for o in c)
            if rest and fails(rest):
                orders, n = rest, max(n - 1, 2)
                break
        else:
            if n >= len(orders):
                break
            n = min(len(orders), 2 * n)
    return orders


def check_turn(stats, result):
    """Partage N / C, martyrs, points et monde vidé, recalculés depuis les évènements publiés et le cadre du poids
    14 (NBL-D179 à NBL-D182)."""
    before = {w.id: w for w in result.phases[[f.phase for f in result.phases].index("14") - 1].worlds}
    held, killed, lost_c, martyred, destroyed, cargo_martyrs = {}, Counter(), Counter(), Counter(), Counter(), Counter()
    for e in result.events:
        if e.kind == "convertis_avant_tir":
            held[e.subject] = (e.player, e.amount)
        elif e.kind == "populations_tuees_par_tir":
            killed[e.subject] += e.amount
            destroyed[e.player] += e.amount
        elif e.kind == "populations_detruites_en_cargaison":
            destroyed[e.player] += e.amount
        elif e.kind == "convertis_tues_par_tir":
            lost_c[e.subject] += e.amount
        elif e.kind == "martyrs_tir_populations":
            martyred[e.player] += e.amount
            stats["martyrs_tir"] += e.amount
        elif e.kind == "martyrs_en_cargaison":
            cargo_martyrs[e.player] += e.amount
        elif e.kind == "monde_vide_apres_tir":
            stats["mondes_vides"] += 1
            stats["monde_vide_avec_convertis"] += e.subject in c5.faiths(result) and c5.world(result, e.subject).population == 0
    for ident, total in killed.items():
        faith, count = held.get(ident, (None, 0))
        expected = engine._split_cargo_loss(total, before[ident].population - count, count)[1] if count else 0
        stats["partage_incoherent"] += expected != lost_c[ident]
        stats["populations_tuees"] += total
        stats["convertis_tues"] += lost_c[ident]
    roles = {p.id: p.role for p in result.players}
    for p in result.players:
        got = motives(result, p.id)
        stats["points_martyrs_incoherents"] += got.get("martyrs", 0) != 2 * (martyred[p.id] + cargo_martyrs[p.id])
        if roles[p.id] in ("empereur", "antiquaire"):
            stats["points_populations_incoherents"] += got.get("populations_detruites", 0) != -destroyed[p.id]
    for e in result.events:
        if e.kind in ("tir_populations", "tir_industries"):
            stats["tirs_appliques:" + e.kind] += 1


def fuzz_game(rng, seed, tally, with_orders=2, without=1, idle=3, restore_all=False):
    """`restore_all` (lot Q, bloc B) : chaque tour publié passe par le point de reprise, pas seulement ceux d'un tir."""
    stats, alone, combined, deposits, minimal = tally
    start = fire_state(rng, seed)
    if chain(start, (), seed, 0):
        stats["amorces_ecartees"] += 1
        return
    now = [H - TICK]
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in start.players},
                    tuple(c5.view(p.id, start) for p in start.players), clock=lambda: now[0], mode=Mode.AUTOMATED)
    state, deadline, plans = start, H, {}
    for step in range(with_orders + without):
        app.open(state, deadline)
        now[0] = deadline - TICK
        lots = {}
        for p in state.players:
            if step >= with_orders:
                break
            account = "compte-" + p.id.lower()
            report, orders = app.report(account), lot_orders(rng, state, p.id)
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
                stats["tirs_acceptes"] += sum(o.action in (FP, FI) for o in kept)
        now[0] = deadline
        batch = app.close(state.turn)
        draws = seed * 1000 + step
        if lots and not chain(state, (), draws, idle):
            for ident, (orders, report) in lots.items():
                stats["lots_acceptes"] += 1
                stats["lots_avec_tir"] += any(o.action in (FP, FI) for o in orders)
                bad = chain(state, orders, draws, idle)
                if not bad:
                    continue
                hidden = c5.hidden_places(report, orders)
                label = "seul"
                if hidden and not chain(state, tuple(o for o in orders if o.id not in hidden), draws, idle):
                    label = "information_cachee"
                elif bad[1] not in LOT_CODES and chain(state, tuple(o for o in orders if o.action not in (FP, FI)),
                                                       draws, idle):
                    label = "limite_de_c5"
                alone[(label, bad[1])] += 1
                if label == "seul":
                    minimal.append((state, ddmin(orders, lambda sub: bool(chain(state, sub, draws, idle))), bad))
        try:
            app.resolve(state.turn, seeded_draws(draws))
        except (InvalidTurn, UnsupportedScenario) as error:
            combined[str(error)] += 1
            return
        result = app._publication._resolved[state.turn].result
        plans[state.turn] = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(state.turn)
        stats["tours_resolus"] += 1
        stats["tours_sans_ordre_resolus"] += not lots
        if resolve_turn(state, batch.engine_batch, seeded_draws(draws)) != result:
            stats["rejeu_different"] += 1
        check_turn(stats, result)
        if restore_all or any(e.kind in NEW_KINDS or e.kind in ("tir_populations", "tir_industries")
                              for e in result.events):
            try:
                restored, _ = _checkpoint.restore(_checkpoint.capture(app, plans), lambda: deadline)
                stats["reprises_recalculees"] += restored._publication._resolved[state.turn].result == result
            except ValueError as error:
                stats["reprise_refusee:" + str(error)] += 1
        state = c5.following(state, result, f"v{state.turn + 1}")
        deadline += timedelta(days=7)


def run_fuzz(base_seed, games, **kwargs):
    rng = random.Random(base_seed)
    tally = (Counter(), Counter(), Counter(), Counter(), [])
    for seed in range(games):
        fuzz_game(rng, base_seed * 100000 + seed, tally, **kwargs)
    return tally


class FuzzTests(unittest.TestCase):
    """NBL-D70 pour le lot sur les vrais rapports publiés : graine 1, 30 parties de deux tours avec ordres puis un
    sans ; chaque lot accepté est rejoué seul puis suivi de trois tours sans ordre ; aucune levée d'un lot seul
    hors information cachée ou limite de C5 ; partage, martyrs, points et point de reprise cohérents. Les mesures
    de `docs/missionnaire.md` jouent plus loin (`/tmp/mardev/run_fuzz.py`)."""

    def test_no_accepted_lot_raises_on_its_own(self):
        stats, alone, combined, deposits, minimal = run_fuzz(1, 30)
        self.assertEqual({k: n for k, n in alone.items() if k[0] == "seul"}, {}, minimal[:1])
        self.assertFalse({code for _, code in alone} & LOT_CODES, alone)
        for key in ("rejeu_different", "partage_incoherent", "points_martyrs_incoherents",
                    "points_populations_incoherents", "monde_vide_avec_convertis"):
            self.assertEqual(stats[key], 0, (key, stats))
        self.assertFalse([k for k in stats if k.startswith("reprise_refusee")], stats)
        for key in ("lots_avec_tir", "convertis_tues", "martyrs_tir", "reprises_recalculees",
                    "tours_sans_ordre_resolus"):
            self.assertGreater(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
