"""Tirer sur un monde à convertis : pertes, martyrs et points (NBL-D179 à NBL-D185).

R02 § VII.1.1 p. 36 (« Les populations (sans distinction de convertis et de non-convertis) Les VP seront détruits
avant les populations » ; « F_f * P », « F_f * I »), § VI.4 p. 29 (« 2 points par martyr », « Un martyr est une
population convertie tuée par un autre joueur », « Sauf si la personne tuant le converti est celle à qui le
missionnaire a déclaré le Jihad » ; « Il perd un point par vaisseau, population ou par industrie qu'il détruit en
combat sauf s'il a déclaré le Jihad à cet adversaire »), § VI.4.1 p. 29 (Jihad, monde corrompu), § VI.4.2 p. 30 (une
flotte ne tire pas sélectivement), § VI.1 p. 27 et § VI.3 p. 28 (−1 par population détruite), § VII.4 p. 44 (« Un
monde sans population est toujours neutre »), § VIII.1 p. 47 (poids 14). NBL-D179 à NBL-D185.
"""

from collections import Counter
from dataclasses import replace
import re
import unittest

from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.regles.combat_turn import split_cargo_loss
from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.jihad_turn import Jihad
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Converts
from tests.partie.test_turns import H, TICK
from tests.regles import test_missionnaire_cargaison as missionnaire_cargaison
from tests.regles.test_missionnaire_conversion import seeded_draws, war


PROFILE = COMPLETE_PROFILE
BASE = COMPLETE_PROFILE
FP, FI = Action.FIRE_POPULATIONS, Action.FIRE_INDUSTRIES
NEW_KINDS = ("convertis_avant_tir", "convertis_tues_par_tir", "martyrs_tir_populations")
# Carte de `test_missionnaire_conversion` sous `test_missionnaire_cargaison` : E0 (E), J0 (J), K0 (K), M0 (M), P0 (P),
# 10 habitants ; N neutre. M, J, K Missionnaires ; E, P Empereurs ; ATT, DEF et CAR 1 : 10 VC tuent 5 populations.
STATE = replace(missionnaire_cargaison.STATE, game="missionnaire-tirs", profile=PROFILE)


def scene(*fleets, state=STATE, **kwargs):
    return missionnaire_cargaison.scene(*fleets, state=state, **kwargs)


def finish(*orders, state=STATE, draws=None):
    return missionnaire_cargaison.finish(*orders, state=state, draws=draws)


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
    app = missionnaire_cargaison.open_game(state, clock=lambda: now[0])
    for player, orders in lots.items():
        submitted = app.submit("compte-" + player.lower(), state.turn, orders)
        assert submitted.receipt is not None, submitted.review
    now[0] = H
    batch = app.close(state.turn)
    app.resolve(state.turn, seeded_draws(seed))
    result = app._publication._resolved[state.turn].result
    plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
        PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
    app.publish(state.turn)
    payload = capture(app, {state.turn: plan})
    return result, payload if isinstance(payload, str) else payload.decode()


def reopened(text):
    return restore(text, lambda: H)


# --- Profil -------------------------------------------------------------------------------------------------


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
        self.assertEqual(missionnaire_cargaison.faiths(result)["J0"], ("M", 2))
        self.assertEqual(missionnaire_cargaison.world(result, "J0", "14").population, 5)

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
        self.assertNotIn("J0", missionnaire_cargaison.faiths(result))
        self.assertIsNone(missionnaire_cargaison.world(result, "J0").owner)
        self.assertEqual(motives(result, "M")["martyrs"], 8)

    def test_world_left_fully_converted_passes_to_the_faith(self):
        # J0 : 10 habitants dont 9 convertis de M ; 5 tués : 0 N et 5 C (4,5 → 4 C ? non : 5 × 9 / 10 = 4,5 → 4).
        state = scene(war("FE", "E", "J0", 10, peaceful=True), converts=(Converts("J0", "M", 9),))
        result = finish(fire("e", "E", "FE"), state=state)
        lost = kinds(result, "convertis_tues_par_tir")[0][-1]
        self.assertEqual(lost, 4)
        # 5 convertis pour 5 habitants : le monde entièrement converti passe à M à l'étape de capture.
        self.assertEqual(missionnaire_cargaison.world(result, "J0").owner, "M")


# --- Point de reprise -----------------------------------------------------------------------------------------


class FlowTests(unittest.TestCase):
    def test_checkpoint_keeps_converts_martyrs_and_points(self):
        state = scene(war("FE", "E", "J0", 10), war("FM", "M", "P0", 10), converts=(Converts("J0", "K", 4),))
        result, text = played(state, {"E": (fire("e", "E", "FE"),), "M": (fire("m", "M", "FM"),)})
        self.assertEqual(motives(result, "K")["martyrs"], 4)
        restored, _ = reopened(text)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertIn('["martyrs",4]', text)
        self.assertIn('["populations_detruites",-5]', text)

    def test_checkpoint_keeps_the_converts_of_a_touched_world(self):
        # J0 surpeuplé (24 habitants) : la mortalité d'initialisation le « touche » avant le poids 14.
        state = scene(war("FE", "E", "J0", 10), converts=(Converts("J0", "K", 4),), J0={"population": 24})
        result, text = played(state, {"E": (fire("e", "E", "FE"),)})
        reopened(text)
        lost = re.search(r'\{[^{}]*"kind":"convertis_tues_par_tir"[^{}]*\}', text).group(0)
        self.assertIn('"amount":1', lost)
        self.assertIn('["martyrs",2]', text)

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
    """`cargo_state` de `test_missionnaire_cargaison` sous ce profil, avec des convertis sur des mondes d'autrui où se
    tiennent des flottes."""
    state = missionnaire_cargaison.cargo_state(rng, seed)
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


def chain(state, orders, seed, idle):
    for k in range(1 + idle):
        try:
            result = finish(*(orders if k == 0 else ()), state=state, draws=seeded_draws(seed + k))
        except (InvalidTurn, UnsupportedScenario) as error:
            return k, str(error)
        state = missionnaire_cargaison.following(state, result, f"v{state.turn + 1}")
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
            stats["monde_vide_avec_convertis"] += e.subject in missionnaire_cargaison.faiths(result) and missionnaire_cargaison.world(result, e.subject).population == 0
    for ident, total in killed.items():
        faith, count = held.get(ident, (None, 0))
        expected = split_cargo_loss(total, before[ident].population - count, count)[1] if count else 0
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


if __name__ == "__main__":
    unittest.main()
