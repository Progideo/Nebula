"""Lot R9 : profil `robotron-tirs/1`, tirs sur les populations (« F_f * P ») et les industries (« F_f * I »).

R02 § VII.1.1 p. 36 (cibles d'une flotte : « Les populations (sans distinction de convertis et de non-convertis)
Les VP seront détruits avant les populations. Une population est équivalente à un vaisseau au niveau des
dommages » ; « Les industries du monde. Les VI seront détruits avant les industries » ; ordres « F_f * P » et
« F_f * I »), § VII.1.2 p. 37 (résolution d'un tir), § VII.1.3 p. 39 (tout tir est une agression), § VII.4 p. 44
(« Un monde sans population est toujours neutre » ; « Un monde robotisé ne peut être capturé sans détruire les
robots qui le peuplent en tirant sur les populations »), § VI.5 p. 31 (Robotron : 2 points par population et par
industrie détruites), § VI.1 p. 27 et § VI.3 p. 28 (Empereur, Antiquaire : −1 par population détruite), § VIII.1
p. 47 (poids 14). NBL-D145 à NBL-D153.
"""

from collections import Counter, defaultdict
from dataclasses import asdict, replace
from datetime import timedelta
import random
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula.coloniser import (
    CATALOGUE, ROBOT_CARGO_PROFILE, WORLD_FIRE_PROFILE, Action, InvalidTurn, Order, UnsupportedScenario,
    action_supported, resolve_turn,
)
from nebula.knowledge import preview
from nebula.turns import GameTurns, Mode
import test_robotron_cargaison as r8
import test_robotron_combat as r2
from test_missionnaire_conversion import seeded_draws, war
from test_turns import H, TICK
import parite_fuzz


PROFILE = WORLD_FIRE_PROFILE
BASE = ROBOT_CARGO_PROFILE
FP, FI = Action.FIRE_POPULATIONS, Action.FIRE_INDUSTRIES
# Carte de C4 et R8 (voir `test_cargaison_capture`) : E0 (Empereur E), J0 et K0 (Robotrons J et K) humains, 10
# habitants, plafond 20 ; M0 (Robotron M, 10 robots, 10 industries) et P0 (Empereur P, 10 robots, 10 industries)
# robotisés ; N neutre, vide. Liaisons : M0–E0, M0–J0, M0–N, E0–N, E0–P0, N–K0. ATT et DEF 1 pour tous.
STATE = replace(r8.STATE, game="robotron-tirs", profile=PROFILE)

finish, refusal, deposit, final = r8.finish, r8.refusal, r8.deposit, r8.final


def setup(*fleets, state=STATE, **worlds):
    return r8.setup(*fleets, state=state, **worlds)


def fire(ident, player, fleet, action=FP):
    return Order(ident, player, action, fleet)


def loss_events(result):
    kinds = _checkpoint.WORLD_FIRE_KINDS | {"perte_vp_combat", "perte_vi_combat"}
    return [(e.kind, e.subject, e.player, e.target, e.amount) for e in result.events if e.kind in kinds]


def motives(result, ident):
    return dict(result.score(ident).motives)


def errors(review):
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


# --- Profil -------------------------------------------------------------------------------------------------


class ProfileTests(unittest.TestCase):
    def test_profile_is_r8_plus_the_world_fire(self):
        self.assertEqual(r2.enabled(PROFILE), r2.enabled(BASE) | {"world_fire_supported",
                                                                  "robotron_world_fire_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)} | {FP, FI})
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n != "COMPLETE_PROFILE"] + [engine.Profile()]
        self.assertGreater(len(profiles), 99)
        for profile in profiles:
            if profile != PROFILE:
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.robotron_world_fire_supported(profile))
                    # Le lot « Martyrs » (`missionnaire-tirs/1`, NBL-D179) reprend la mécanique dans la chaîne du
                    # Missionnaire.
                    if profile != engine.MISSIONARY_WORLD_FIRE_PROFILE:
                        self.assertFalse(engine.world_fire_supported(profile))
                        self.assertFalse(action_supported(profile, FP) or action_supported(profile, FI))
        for action, code in ((FP, "F_f * P"), (FI, "F_f * I")):
            rule = CATALOGUE[action]
            self.assertEqual((rule.phase, rule.historical, rule.exclusive, rule.supported), ("14", code, True, False))

    def test_orders_are_refused_outside_the_profile(self):
        older = r8.setup(war("FM", "M", "J0", 4))
        self.assertEqual(refusal(older, fire("a", "M", "FM")), "ordre_hors_tranche")
        self.assertEqual(deposit(older, "M", fire("a", "M", "FM")), {"ordre_hors_tranche"})


# --- Tir sur les populations ----------------------------------------------------------------------------------


class PopulationFireTests(unittest.TestCase):
    def test_vp_first_then_humans_and_points_of_the_robotron(self):
        # 10 VC d'ATT 1 (CAtt 50) touchent 5 ; DEF 1 (CDef 100) : 5 détruits, 2 VP puis 3 humains.
        state = setup(war("FM", "M", "J0", 10), J0={"vp": 2})
        result = finish(fire("a", "M", "FM"), state=state)
        self.assertEqual(loss_events(result), [("tir_populations", "FM", "M", "J0", None),
                                               ("perte_vp_combat", "J0", "J", "FM", 2),
                                               ("populations_tuees_par_tir", "J0", "M", "J", 3)])
        # Sans VP ni VI, J0 n'est plus protégé : M, seul en guerre, le capture avec ses 7 habitants (§ VII.4).
        w = final(result, "J0")
        self.assertEqual((w.owner, w.vp, w.population >= 7), ("M", 0, True))
        # 2 points par VP (NBL-D69) et par humain tué (NBL-D150).
        self.assertEqual((motives(result, "M")["vaisseaux_detruits"], motives(result, "M")["populations_detruites"]),
                         (4, 6))

    def test_world_emptied_becomes_neutral(self):
        state = setup(war("FM", "M", "J0", 40))
        result = finish(fire("a", "M", "FM"), state=state)
        self.assertIn(("monde_vide_apres_tir", "J0", None, "J", None), loss_events(result))
        w = final(result, "J0")
        self.assertEqual((w.owner, w.population), (None, 0))
        self.assertEqual(motives(result, "M")["populations_detruites"], 20)

    def test_robots_die_without_points_and_the_world_leaves_the_robotized_set(self):
        state = setup(war("FM", "M", "P0", 8))
        result = finish(fire("a", "M", "FM"), state=state)
        self.assertEqual(loss_events(result)[1:], [("robots_detruits_par_tir", "P0", "M", "P", 4)])
        self.assertEqual(r8.owner_pop(result, "P0"), ("P", 6, True))
        self.assertEqual(motives(result, "M")["populations_detruites"], 0)
        result = finish(fire("a", "M", "FM"), state=setup(war("FM", "M", "P0", 20)))
        self.assertEqual(r8.owner_pop(result, "P0"), (None, 0, False))
        self.assertIn(("monde_vide_apres_tir", "P0", None, "P", None), loss_events(result))

    def test_an_emperor_loses_a_point_per_human(self):
        state = setup(war("FE", "E", "J0", 10))
        result = finish(fire("a", "E", "FE"), state=state)
        self.assertEqual(motives(result, "E")["populations_detruites"], -5)
        # Des robots ne sont pas des populations (§ IV.4) : rien.
        result = finish(fire("a", "E", "FE"), state=setup(war("FE", "E", "M0", 10)))
        self.assertNotIn("populations_detruites", motives(result, "E"))

    def test_defence_of_the_owner_and_attack_of_the_shooter(self):
        # ATT 3 (CAtt 61) : 10 VC touchent 7 ; DEF 3 du propriétaire (CDef 81) : 7 × 0,81 = 5,67, soit 6.
        players = tuple(replace(p, att=3) if p.id == "M" else replace(p, defence=3) if p.id == "J" else p
                        for p in STATE.players)
        state = setup(war("FM", "M", "J0", 10), state=replace(STATE, players=players))
        result = finish(fire("a", "M", "FM"), state=state)
        self.assertEqual(loss_events(result)[1], ("populations_tuees_par_tir", "J0", "M", "J", 6))

    def test_concentrated_fire_one_rounding_and_shares(self):
        # D11 : 3 + 3 VC d'ATT 1 font 3 touchés ensemble (1,5 + 1,5), 4 séparément ; parts au prorata (NBL-D60).
        state = setup(war("FM", "M", "J0", 3), war("GM", "M", "J0", 3), war("FE", "E", "J0", 2))
        result = finish(fire("a", "M", "FM"), fire("b", "M", "GM"), fire("c", "E", "FE"), state=state)
        kills = Counter()
        for kind, _, player, _, amount in loss_events(result):
            if kind == "populations_tuees_par_tir":
                kills[player] += amount
        self.assertEqual(sum(kills.values()), 4)  # (150 + 150 + 100) / 100 = 4.
        self.assertEqual(motives(result, "M")["populations_detruites"], 2 * kills["M"])
        self.assertEqual(motives(result, "E").get("populations_detruites"), -kills["E"])

    def test_fire_is_an_aggression_for_conditional_fire(self):
        state = setup(war("FM", "M", "J0", 4), war("FJ", "J", "J0", 4))
        result = finish(fire("a", "M", "FM"), Order("c", "J", Action.CONDITIONAL_FIRE, "FJ", "FM"), state=state)
        self.assertIn("tir_flotte", {e.kind for e in result.events})

    def test_no_effect_on_an_own_or_neutral_world_at_weight_14(self):
        # NBL-D148 : sans effet, sans levée, pas une agression.
        state = setup(war("FM", "M", "M0", 4), war("FN", "M", "N", 4))
        result = finish(fire("a", "M", "FM"), fire("b", "M", "FN", FI), state=state)
        self.assertEqual({(o.id, o.applied, o.reason) for o in result.outcomes if o.id in "ab"},
                         {("a", False, "monde_non_admissible_au_poids_14"), ("b", False, "monde_non_admissible_au_poids_14")})
        self.assertEqual(deposit(state, "M", fire("a", "M", "FM")), {"tir_monde_ou_orbite_non_autorise"})


class IndustryFireTests(unittest.TestCase):
    def test_vi_first_then_industries_and_points(self):
        state = setup(war("FM", "M", "P0", 10), P0={"vi": 2})
        result = finish(fire("a", "M", "FM", FI), state=state)
        self.assertEqual(loss_events(result), [("tir_industries", "FM", "M", "P0", None),
                                               ("perte_vi_combat", "P0", "P", "FM", 2),
                                               ("industries_detruites_par_tir", "P0", "M", "P", 3)])
        self.assertEqual((final(result, "P0").industries, final(result, "P0").owner), (7, "P"))
        self.assertEqual((motives(result, "M")["industries_detruites"], motives(result, "M")["vaisseaux_detruits"]),
                         (6, 4))
        # L'Empereur ne paie pas une industrie détruite (§ VI.1 ne nomme que les populations).
        result = finish(fire("a", "E", "FE", FI), state=setup(war("FE", "E", "P0", 10)))
        self.assertEqual(final(result, "P0").industries, 5)
        self.assertNotIn("industries_detruites", motives(result, "E"))

    def test_populations_and_industries_of_one_world(self):
        state = setup(war("FM", "M", "P0", 20), war("GM", "M", "P0", 4))
        result = finish(fire("a", "M", "FM"), fire("b", "M", "GM", FI), state=state)
        w = final(result, "P0")
        self.assertEqual((w.owner, w.population, w.industries), (None, 0, 8))


class OutsideSliceTests(unittest.TestCase):
    def test_protection_fire_on_the_same_world(self):
        state = setup(war("FM", "M", "J0", 4), war("GM", "M", "J0", 4), J0={"vp": 2})
        orders = (fire("a", "M", "FM"), Order("b", "M", Action.FIRE_PROTECTIONS, "GM"))
        # Lot H (NBL-D199) : la base résout le cas (protections d'abord, puis le tir sur le monde sur les VP restants) ;
        # le dépôt refuse toujours les deux tirs dans un même lot (NBL-D151).
        self.assertIsNone(refusal(state, *orders))
        self.assertEqual(deposit(state, "M", *orders), {"tir_monde_et_protections_hors_tranche"})

    def test_mines_and_unseen_worlds(self):
        state = r2.as_mine(setup(war("FM", "M", "J0", 4)), "J0")
        self.assertEqual(refusal(state, fire("a", "M", "FM")), "tir_monde_mine_hors_tranche")
        self.assertEqual(deposit(state, "M", fire("a", "M", "FM")), {"tir_monde_mine_hors_tranche"})

    def test_robot_landing_on_the_world_conditions_the_fire(self):
        # NBL-D144 étendue (NBL-D148) : un « D x R » chez autrui peut prendre ou vider le monde au poids 5 ; le tir
        # du même auteur sur ce monde reste accepté, sans effet si le monde n'est plus à autrui.
        state = r8.setup(war("FM", "M", "P0", 20), war("GM", "M", "P0", 4), robots=(("FM", 12),),
                         dp=(("P", "M"),), state=STATE)
        orders = (r8.unload_r("u", "M", "FM"), fire("a", "M", "GM"))
        self.assertEqual(deposit(state, "M", *orders), set())
        result = finish(*orders, state=state)
        self.assertEqual({(o.id, o.reason) for o in result.outcomes if o.id == "a"},
                         {("a", "monde_non_admissible_au_poids_14")})

    def test_r8_suite_defects_in_this_profile(self):
        # NBL-D154, présents sur `main` sous `robotron-cargaison/1` comme ici. « T x R I » devenu impossible après le
        # « D x R » d'autrui : refus motivé sans effet, au lieu de `etat_de_capture_invalide`.
        state = r8.setup(war("FJ", "J", "M0", 60), robots=(("FJ", 15),), dp=(("M", "J"),), M0={"population": 20},
                         state=STATE)
        orders = (r8.unload_r("a", "J", "FJ", 15), Order("b", "M", Action.ROBOTS_TO_INDUSTRY, "M0", None, 12))
        result = finish(*orders, state=state)
        self.assertEqual(r8.reason(result, "b"), "robots_insuffisants_au_poids_6")
        self.assertEqual(r8.owner_pop(result, "M0"), ("M", 5, True))
        # NBL-D155 : protections mixtes créées par le lot de l’auteur, refusées au dépôt avant le lot G (NBL-D191).
        mixed = setup(war("FM", "M", "J0", 3, 3), J0={"vp": 1, "population": 3})
        shot = (Order("c", "M", Action.FIRE_PROTECTIONS, "FM"), Order("d", "M", Action.TRANSFER_VC_TO_VI, "FM", None, 2))
        with parite_fuzz.before_p8(PROFILE):
            self.assertEqual(refusal(mixed, *shot), "repartition_protections_mixtes_hors_tranche")
        self.assertIsNone(refusal(mixed, *shot))  # Lot P8 (NBL-D163) : D12 ; lot G : la garde accepte.
        self.assertEqual(deposit(mixed, "M", *shot), set())


# --- Dépôt, aperçu, reprise, pilote ----------------------------------------------------------------------------


class FlowTests(unittest.TestCase):
    def test_preview_conditions(self):
        state = setup(war("FM", "M", "J0", 4), war("GM", "M", "J0", 4))
        report = r2.view("M", state)
        shown = preview(report.knowledge, PROFILE, (fire("a", "M", "FM"), fire("b", "M", "GM", FI)),
                        foreign_fleets=report.foreign_fleets)
        self.assertTrue(shown.review.accepted, shown.review)
        conditions = {e.order: e.conditions for e in shown.conditional}
        self.assertIn("monde_vide_devient_neutre", conditions["a"])
        self.assertIn("vi_detruits_avant_les_industries", conditions["b"])
        # Libellés du brouillon : toutes les conditions et erreurs R9 sont traduites (`_CONDITIONS` est une
        # recherche stricte) ; le brouillon ne propose pas encore ces ordres (limite documentée).
        from nebula._draft_html import _CONDITIONS, _DIAGNOSTICS, _label
        for ident in ("a", "b"):
            for condition in conditions[ident]:
                self.assertIn(condition, _CONDITIONS)
        for code in ("tir_monde_ou_orbite_non_autorise", "tir_monde_mine_hors_tranche",
                     "tir_monde_et_protections_hors_tranche", "flotte_vide_pour_tir"):
            self.assertIn(code, _DIAGNOSTICS)
        self.assertEqual(_label(report.knowledge, fire("a", "M", "FM")), "Tirer sur les populations du monde avec FM")

    def test_checkpoint_recomputes_the_fire(self):
        state = setup(war("FM", "M", "J0", 10), J0={"vp": 2})
        app, payload = checkpoint(state, {"M": (fire("a", "M", "FM"),)})
        restored, _ = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(restored._publication._resolved[STATE.turn].result, app._publication._resolved[STATE.turn].result)
        for old, new in (('"amount":3,"kind":"populations_tuees_par_tir"', '"amount":4,"kind":"populations_tuees_par_tir"'),
                         ('"kind":"populations_tuees_par_tir","phase":"14","player":"M"',
                          '"kind":"populations_tuees_par_tir","phase":"14","player":"E"'),
                         ('"amount":2,"kind":"perte_vp_combat","phase":"14","player":"J"',
                          '"amount":2,"kind":"perte_vp_combat","phase":"14","player":"E"'),
                         ('["populations_detruites",6]', '["populations_detruites",8]')):
            with self.subTest(forgery=new):
                self.assertGreaterEqual(payload.count(old), 1, old)  # Résultat (et rapport publié du score).
                with self.assertRaises(ValueError):
                    _checkpoint.restore(payload.replace(old, new), lambda: H)

    def test_checkpoint_checks_the_robotized_set_and_industry_points(self):
        state = setup(war("FM", "M", "P0", 20), war("GM", "M", "P0", 4))
        app, payload = checkpoint(state, {"M": (fire("a", "M", "FM"), fire("b", "M", "GM", FI))})
        restored, _ = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(restored._publication._resolved[STATE.turn].result.robots, ("M0",))
        old = '["industries_detruites",4]'
        self.assertGreaterEqual(payload.count(old), 1)
        with self.assertRaises(ValueError):
            _checkpoint.restore(payload.replace(old, '["industries_detruites",6]'), lambda: H)

    def test_pilot_carries_the_profile(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from nebula.local_pilot import next_snapshot, provision_pilot
        from test_missionnaire_possession import DurableGame_reopen
        from test_robotron_destructions import REFEREE, dossier
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "tirs.sqlite3"
            with provision_pilot(path, dossier(), PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual((nxt.profile, nxt.robot_cargo), (PROFILE, ()))
                game.open(nxt, H + timedelta(days=7))


def checkpoint(state, lots):
    """Un tour joué par `GameTurns` (`c3.open_game`), résolu, publié et capturé ; rend (application, point)."""
    import test_cargaison_declarations as c3
    now = [H - TICK]
    app = c3.open_game(state, clock=lambda: now[0])
    for player, orders in lots.items():
        submitted = app.submit("compte-" + player.lower(), state.turn, orders)
        assert submitted.receipt is not None, submitted.review
    now[0] = H
    batch = app.close(state.turn)
    app.resolve(state.turn, seeded_draws(4))
    result = app._publication._resolved[state.turn].result
    plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
        _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
    app.publish(state.turn)
    payload = _checkpoint.capture(app, {state.turn: plan})
    return app, payload if isinstance(payload, str) else payload.decode()


# --- Tirage NBL-D70 -------------------------------------------------------------------------------------------
# Chaque lot accepté au dépôt (`GameTurns.submit` sur le vrai rapport publié) est rejoué seul, puis suivi de trois
# tours sans ordre ; une levée est classée « monde non observé », « information cachée », « base » (la même levée
# sous `robotron-cargaison/1`, même instantané, même lot sans les tirs du lot R9) ou « seul », réduite par ddmin.

COLOCATED = (Action.FIRE_PROTECTIONS, Action.TRANSFER_VC_TO_VP, Action.TRANSFER_VC_TO_VI, Action.ROBOT_ATTACK,
             Action.DROP_BOMB, Action.UNLOAD_ROBOTS, Action.UNLOAD_POPULATION, Action.LOAD_MP, Action.MOVE,
             Action.SET_PEACE, Action.SET_WAR, Action.FIRE, Action.LOAD_ROBOTS, Action.BUILD_BOMB)


def fire_state(rng, seed):
    """Départ de `robot_state` (R8) dans `robotron-tirs/1`, où certaines flottes sont posées sur le monde d'un
    autre joueur, pour que les tirs du lot R9 y soient plausibles."""
    state = r8.robot_state(rng, seed)
    owned = [w for w in state.worlds if w.owner is not None and w.kind == "ordinaire"]
    fleets = []
    for f in state.fleets:
        targets = [w for w in owned if w.owner != f.owner]
        if f.owner is not None and targets and rng.random() < 0.35:
            f = replace(f, world=rng.choice(targets).id, vc=f.vc + rng.randint(0, 12), peaceful=rng.random() < 0.2)
        fleets.append(f)
    return replace(state, game=f"r9-{seed}", profile=PROFILE, fleets=tuple(fleets))


def fire_orders(rng, state, ident, *, plausible=None):
    """Lot de `robot_orders` (R8), plus des tirs sur les populations ou les industries des mondes d'autrui où l'auteur
    a une flotte (ordres plausibles), parfois hors tranche (son monde, un monde neutre), et d'autres ordres de
    l'auteur sur le même monde (protections, VC vers VP ou VI, attaque de robots, bombe, déchargements, MP,
    arrivées, postures, tirs de flotte)."""
    orders = list(r8.robot_orders(rng, state, ident))
    worlds = {w.id: w for w in state.worlds}
    mine = [f for f in state.fleets if f.owner == ident]
    extra = []
    for f in mine:
        here = worlds[f.world]
        foreign = here.owner not in (None, ident) and here.kind == "ordinaire"
        if not (foreign and rng.random() < 0.7 or rng.random() < 0.05):
            continue
        orders = [o for o in orders if not (o.subject == f.id and CATALOGUE[o.action].exclusive)]
        extra = [o for o in extra if not (o.subject == f.id and CATALOGUE[o.action].exclusive)]
        exclusive = {o.subject for o in orders + extra if CATALOGUE[o.action].exclusive} | {f.id}
        o = fire(f"{ident.lower()}-t{len(extra)}", ident, f.id, FP if rng.random() < 0.6 else FI)
        extra.append(o)
        if plausible is not None and foreign and not here.mining_capacity:
            plausible.add((state.game, state.turn, o.id))
        if rng.random() < 0.5:
            others = [g for g in mine if g.id != f.id and g.id not in exclusive]
            action = rng.choice(COLOCATED)
            if not others and CATALOGUE[action].exclusive:
                continue
            subject = rng.choice(others).id if others else f.id
            target, amount = None, None
            if action in (Action.TRANSFER_VC_TO_VP, Action.TRANSFER_VC_TO_VI):
                amount = rng.randint(1, 3)
            elif action is Action.ROBOT_ATTACK:
                amount = 2 * rng.randint(1, 3)
            elif action is Action.MOVE:
                near = [g for g in mine if g.world in here.links and g.id not in exclusive]
                if near:
                    subject, target = rng.choice(near).id, here.id
                else:
                    continue
            elif action is Action.FIRE:
                foes = [g for g in state.fleets if g.world == here.id and g.owner not in (None, ident)]
                if not foes:
                    continue
                target = rng.choice(foes).id
            elif action in (Action.UNLOAD_ROBOTS, Action.UNLOAD_POPULATION, Action.LOAD_MP, Action.LOAD_ROBOTS):
                amount = None if rng.random() < 0.5 else rng.randint(1, 4)
            extra.append(Order(f"{ident.lower()}-x{len(extra)}", ident, action, subject, target, amount))
    orders += extra
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") if not o.id.startswith(f"{ident.lower()}-t") else o
                 for n, o in enumerate(orders))


def chain(state, orders, seed, idle, profile=None):
    if profile is not None:
        state = replace(state, profile=profile)
    return r2.chain(state, orders, seed, idle)


def ddmin(orders, fails):
    """Réduction delta classique (Zeller) : plus petit sous-lot qui lève encore."""
    orders, n = list(orders), 2
    while len(orders) >= 2:
        size = max(1, len(orders) // n)
        chunks = [orders[i:i + size] for i in range(0, len(orders), size)]
        reduced = False
        for i, chunk in enumerate(chunks):
            rest = [o for j, c in enumerate(chunks) if j != i for o in c]
            if fails(tuple(chunk)):
                orders, n, reduced = chunk, 2, True
                break
            if n > 2 and fails(tuple(rest)):
                orders, n, reduced = rest, max(n - 1, 2), True
                break
        if not reduced:
            if n >= len(orders):
                break
            n = min(len(orders), 2 * n)
    return tuple(orders)


def classify(state, report, orders, draws, idle, bad):
    """Classe une levée d'un lot accepté rejoué seul (NBL-D70)."""
    hidden = r2.unobserved_places(report, orders)
    if hidden and not chain(state, tuple(o for o in orders if o.id not in hidden), draws, idle):
        return "monde_non_observe", None
    secret = r8.foreign_info(report, orders)
    if secret and not chain(state, tuple(o for o in orders if o.id not in secret), draws, idle):
        return "information_cachee", None
    rest = tuple(o for o in orders if o.action not in (FP, FI))
    for profile in (BASE, None):
        other = chain(state, rest, draws, idle, profile)
        if other is not None and other[1] == bad[1]:
            return "base", None
    small = ddmin(orders, lambda sub: (chain(state, sub, draws, idle) or (None, None))[1] == bad[1])
    return "seul", small


R9_DEPOSIT_CODES = frozenset(("tir_monde_ou_orbite_non_autorise", "tir_monde_mine_hors_tranche",
                              "tir_monde_et_protections_hors_tranche", "flotte_vide_pour_tir",
                              "capture_en_orbite_hors_tranche"))


# Contrôles de R3 à R8 qui ignorent les tirs du lot R9 (populations ou robots d'un monde changés au poids 14, points
# recalculés sans ces tirs) : comptés à part (`<clé>_tour_r9`) sur les tours où un tir du lot R9 est appliqué ; le
# lot R9 les remplace par `registre_robots_r9_incoherent` et `tirs_monde_incoherents`.
R9_BLIND = ("registre_robots_incoherent", "ensemble_robotise_incoherent", "robots_incoherents",
            "populations_incoherentes")


def check_turn(stats, state, result, app):
    """Contrôles du lot R8 (`r8.check_turn`) sur le résultat sans les points des tirs du lot R9, puis ceux du lot R9 :
    plan recalculé (`_checkpoint._valid_result_world_fire`), mondes vidés neutres, aucun évènement de tir publié."""
    seen = Counter()
    adjusted = _without_fire_points(result)
    r8.check_turn(seen, state, adjusted, _ScoreView(app, adjusted))
    touched = any(e.kind in ("tir_populations", "tir_industries") for e in result.events)
    for key, n in seen.items():
        stats[f"{key}_tour_r9" if key in R9_BLIND and touched else key] += n
    orders = app._publication._resolved[result.turn].batch.orders
    stats["tirs_monde_incoherents"] += not _checkpoint._valid_result_world_fire(state, orders, result)
    stats["registre_robots_r9_incoherent"] += not _checkpoint._valid_result_robot_cargo(state, result, orders)
    for e in result.events:
        if e.kind in ("tir_populations", "tir_industries"):
            stats[f"{e.kind}_appliques"] += 1
        elif e.kind in ("populations_tuees_par_tir", "robots_detruits_par_tir", "industries_detruites_par_tir"):
            stats[e.kind] += e.amount
        elif e.kind == "monde_vide_apres_tir":
            stats["mondes_vides_par_tir"] += 1
            after = {w.id: w for w in result.phase("14").worlds}[e.subject]
            attacked = any(a.kind == "attaque_robots" and a.target == e.subject for a in result.events)
            stats["monde_vide_non_neutre"] += not attacked and (after.owner is not None or after.population != 0)
    # État du monde après les tirs : sur un monde que rien d'autre ne touche au poids 14 (ni attaque de robots, ni
    # bombe), VP, VI, population et industries baissent des pertes publiées, et un monde vidé est neutre.
    labels = [frame.phase for frame in result.phases]
    before = {w.id: w for w in result.phases[labels.index("14") - 1].worlds}
    after = {w.id: w for w in result.phase("14").worlds}
    lost = defaultdict(Counter)
    for e in result.events:
        if e.phase == "14" and e.kind in ("perte_vp_combat", "perte_vi_combat"):
            lost[e.subject][e.kind[6:8]] += e.amount
        elif e.kind in ("populations_tuees_par_tir", "robots_detruits_par_tir"):
            lost[e.subject]["population"] += e.amount
        elif e.kind == "industries_detruites_par_tir":
            lost[e.subject]["industries"] += e.amount
    other = {e.target if e.kind in ("attaque_robots", "largage_bombe") else e.subject for e in result.events
             if e.phase == "14" and e.kind in ("attaque_robots", "largage_bombe", "tir_protections")}
    fired = {e.target for e in result.events if e.kind in ("tir_populations", "tir_industries")}
    for ident in fired - other:
        b, a = before[ident], after[ident]
        stats["etat_apres_tir_incoherent"] += (
            any(getattr(a, k) != getattr(b, k) - lost[ident][k] for k in ("vp", "vi", "population", "industries"))
            or (a.owner is None) != (a.population == 0) or (a.owner is not None and a.owner != b.owner))
    for p in state.players:
        published = repr(asdict(app.report("c-" + p.id)))
        stats["fuite_tirs"] += any(kind in published for kind in _checkpoint.WORLD_FIRE_KINDS)


def _without_fire_points(result):
    """Le résultat sans les points des tirs du lot R9, pour les contrôles de R2 à R8 qui ne les connaissent pas."""
    roles = {p.id: p.role for p in result.players}
    kills, industries = Counter(), Counter()
    for e in result.events:
        if e.kind == "populations_tuees_par_tir":
            kills[e.player] += e.amount
        elif e.kind == "industries_detruites_par_tir":
            industries[e.player] += e.amount
    if not kills and not industries:
        return result
    scores = []
    for score in result.scores:
        k, i = kills[score.player], industries[score.player]
        robotron = roles[score.player] == "robotron"
        delta = {"populations_detruites": 2 * k if robotron else -k, "industries_detruites": 2 * i if robotron else 0}
        motives = tuple((name, points - delta.get(name, 0)) for name, points in score.motives)
        if not robotron:
            motives = tuple(m for m in motives if m != ("populations_detruites", 0))
        scores.append(replace(score, total=score.total - sum(points for _, points in score.motives)
                              + sum(points for _, points in motives), motives=motives))
    return replace(result, scores=tuple(scores))


class _ScoreView(r8._LandingScoreView):
    pass


def fire_game(rng, seed, tally, *, with_orders=3, without=2, idle=3, plausible=None):
    """Une partie : amorce sans ordre, `with_orders` tours avec ordres, `without` sans ordre (voir `r2.fuzz_game`)."""
    stats, alone, combined, stopped, deposits, actions, samples = tally
    start = fire_state(rng, seed)
    if chain(start, (), seed, 0):
        stats["amorces_ecartees"] += 1
        return
    now = [H - TICK]
    app = GameTurns({"c-" + p.id: p.id for p in start.players}, tuple(r2.view(p.id, start) for p in start.players),
                    clock=lambda: now[0], mode=Mode.AUTOMATED)
    state, deadline = start, H
    for step in range(1 + with_orders + without):
        app.open(state, deadline)
        now[0] = deadline - TICK
        lots = {}
        for p in state.players:
            if not 1 <= step <= with_orders:
                break
            report = app.report("c-" + p.id)
            orders = fire_orders(rng, state, p.id, plausible=plausible)
            first = app.submit("c-" + p.id, state.turn, orders)
            codes = defaultdict(set)
            for d in first.review.diagnostics:
                if d.severity == "erreur":
                    deposits[d.code] += 1
                    for i in d.orders:
                        codes[i].add(d.code)
            for o in orders:
                kind = "acceptes" if o.id not in codes else "refuses"
                actions[o.action.name][kind] += 1
                if plausible is not None and (state.game, state.turn, o.id) in plausible:
                    stats[f"plausibles_{kind}"] += 1
                    for code in codes.get(o.id, ()):
                        deposits[f"plausible:{code}"] += 1
            kept = orders if first.receipt is not None else tuple(o for o in orders if o.id not in codes)
            second = app.submit("c-" + p.id, state.turn, kept) if kept and kept is not orders else None
            if kept is not orders and (second is None or second.receipt is None):
                kept = ()
                app.submit("c-" + p.id, state.turn, ())
            if kept:
                lots[p.id] = (kept, report)
        now[0] = deadline
        batch = app.close(state.turn)
        draws = seed * 1000 + step
        if lots and not chain(state, (), draws, idle):
            for ident, (orders, report) in lots.items():
                stats["lots_acceptes"] += 1
                stats["ordres_acceptes"] += len(orders)
                stats["lots_avec_tir_r9"] += any(o.action in (FP, FI) for o in orders)
                bad = chain(state, orders, draws, idle)
                if bad:
                    label, small = classify(state, report, orders, draws, idle, bad)
                    alone[(label, bad[1])] += 1
                    if small is not None:
                        samples.append((state, small, draws, bad))
        elif lots:
            stats["base_sans_ordre_leve"] += 1
        kind = "avec" if lots else "sans"
        stats[f"tours_{kind}_ordres"] += 1
        try:
            app.resolve(state.turn, seeded_draws(draws))
        except (InvalidTurn, UnsupportedScenario) as error:
            if lots:
                combined[str(error)] += 1
            else:
                natural = chain(start, (), seed * 1000, step) is not None
                stopped[(str(error), "base_seule_leve_aussi" if natural else "apres_lots")] += 1
            return
        app.publish(state.turn)
        result = app._publication._resolved[state.turn].result
        if resolve_turn(state, batch.engine_batch, seeded_draws(draws)) != result:
            stats["rejeu_different"] += 1
        stats[f"tours_{kind}_ordres_resolus"] += 1
        check_turn(stats, state, result, app)
        state = r2.following(state, result, f"v{state.turn + 1}")
        deadline += timedelta(days=7)


def run_fire_fuzz(base_seed, games, **kwargs):
    rng = random.Random(base_seed)
    tally = (Counter(), Counter(), Counter(), Counter(), Counter(), defaultdict(Counter), [])
    for seed in range(games):
        fire_game(rng, base_seed * 100000 + seed, tally, **kwargs)
    return tally


# Levées que seuls les ordres d'autres joueurs (ou un monde non observé) peuvent provoquer dans un lot combiné.
# `protection_de_monde_neutre_hors_tranche` : levée d'un lot combiné sans tir du lot R9 (ordres d'autres joueurs qui
# rendent neutre, avant le poids 11, un monde où l'auteur transfère des VC vers les protections ; graine 2,
# `/tmp/r9dev/combined_probe.py`), information cachée antérieure au lot.
HIDDEN = r8.HIDDEN | {"tir_monde_et_protections_hors_tranche", "protection_de_monde_neutre_hors_tranche"}


class FuzzTests(unittest.TestCase):
    """NBL-D70 étendue au lot R9 (NBL-D152) : échantillon de la suite, graine 1, 30 parties ; les mesures de
    `docs/robotron.md` jouent plus loin (`/tmp/r9dev/`)."""

    def test_no_accepted_lot_raises_on_its_own(self):
        plausible = set()
        stats, alone, combined, stopped, deposits, actions, samples = run_fire_fuzz(1, 30, plausible=plausible)
        self.assertEqual({k: n for k, n in alone.items() if k[0] not in ("monde_non_observe", "information_cachee",
                                                                         "base")}, {}, samples[:1])
        self.assertEqual({k: n for k, n in stopped.items() if k[1] != "base_seule_leve_aussi"}, {})
        self.assertTrue(all(code in HIDDEN for code in combined), combined)
        for key in ("rejeu_different", "tirs_monde_incoherents", "registre_robots_r9_incoherent",
                    "monde_vide_non_neutre", "fuite_tirs", "etat_apres_tir_incoherent", "fuite", "points_incoherents", "registre_robots_incoherent",
                    "ensemble_robotise_r8_incoherent", "cargaison_incoherente", "points_cargaison_incoherents",
                    "points_de_bombe_incoherents", "populations_incoherentes"):
            self.assertEqual(stats[key], 0, (key, stats))
        for key in ("lots_avec_tir_r9", "tir_populations_appliques", "tir_industries_appliques",
                    "tours_sans_ordres_resolus"):
            self.assertGreater(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
