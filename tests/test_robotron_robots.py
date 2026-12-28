"""Troisième lot du Robotron : profil `robotron-robots/1`, robots dans l'état du monde.

R02 § III.1.5 pp. 7–8 (trois types de population, robots et humains ne coexistent pas,
`[P=25R(167)]`, robots au-delà de la limite), § IV.4 p. 18 (les robots ne comptent pas dans
le total des populations), § IV.6 p. 21 (surpopulation), § VI.2.1 p. 27 (le pillage épargne
les robots), § VI.5 p. 31 (20 points par tour par monde robotisé possédé), § VII.4 pp. 44–45
(capture d'un monde robotisé), § VIII.1 pp. 46–47, légende p. 52 (`P=50R(26)`, `{-7R}`).
NBL-D72 à NBL-D76. Base `robotron-combat/1` (NBL-D67 à NBL-D71).
"""

from collections import Counter
from dataclasses import asdict, fields, replace
from datetime import timedelta
import random
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula._combat_guard import combat_guard
from nebula._report_html import _MOTIVES, _report
from nebula.coloniser import (
    ROBOTRON_COMBAT_PROFILE, ROBOTRON_ROBOTS_PROFILE, Action, Fleet, FrozenOrders, InvalidTurn, MiningWorld,
    Order, Profile, Snapshot, UnsupportedScenario, World, action_supported, resolve_turn,
    world_plunder_supported,
)
from nebula.knowledge import (
    RobotIndustryWorldDetails, RobotWorldDetails, WorldDetails, project_report, robotized, robots_report_matches,
)
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode, TurnFlowError
import parite_fuzz
import test_robotron_combat as r2
from test_missionnaire_conversion import seeded_draws
from test_turns import H, TICK


PROFILE = ROBOTRON_ROBOTS_PROFILE
BASE = ROBOTRON_COMBAT_PROFILE
MOTIVE = "mondes_robotises"
# Carte de R2 (celle de M3) : E0 (E), J0 (J), K0 (K), M0 (M), N (neutre, 8 habitants), P0 (P).
# J, K et M sont des Robotrons ; E et P des Empereurs. M0 (Robotron M) et P0 (Empereur P) sont robotisés.
STATE = replace(r2.STATE, game="robotrons-robots", profile=PROFILE, robots=("M0", "P0"))


def setup(*fleets, state=STATE, robots=None, **worlds):
    state = r2.setup(*fleets, state=state, **worlds)
    return state if robots is None else replace(state, robots=robots)


def finish(*orders, state=STATE, draws=None):
    return r2.finish(*orders, state=state, draws=draws)


def refusal(state, *orders):
    return r2.refusal(state, *orders)


def world(result, ident):
    return next(w for w in result.final.worlds if w.id == ident)


def motives(result, ident):
    return dict(result.score(ident).motives)


def order(ident, player, action, subject, target=None, amount=None):
    return Order(ident, player, action, subject, target, amount)


def deposit(state, player, *orders):
    return r2.deposit(state, player, *orders)


def report_of(state, result, ident):
    return project_report(result, r2.view(ident, state).knowledge)


def seen_worlds(state, result, ident):
    return {w.id: w for w in report_of(state, result, ident).knowledge.worlds}


def humans(state):
    """Le même instantané sans robots, dans la base : les mondes robotisés y sont humains."""
    return replace(state, profile=BASE, robots=None)


# --- Tirage : mondes robotisés ajoutés au générateur de R2 ---------------------------------------


def robot_state(rng, seed):
    """Départ de `fuzz_state` (R2) dont environ 40 % des mondes possédés sont robotisés.

    Robots au-delà du plafond une fois sur trois (jusqu'à 30 de plus, sans limite de surpopulation),
    mondes robotisés de chaque classe (Robotron, Empereur, Antiquaire), mines robotisées industrielles
    avec assez de robots pour leurs industries et l'extraction maximale de 10 (NBL-D76).
    """
    state = r2.fuzz_state(rng, seed)
    worlds, chosen = [], []
    for w in state.worlds:
        if w.owner and rng.random() < 0.4:
            if isinstance(w, MiningWorld):
                count = (w.industries + 10 if w.industries else w.mining_capacity + 1) + rng.randint(0, 20)
            elif rng.random() < 0.35:
                count = w.cap + rng.randint(1, 30)
            else:
                count = rng.randint(1, max(1, w.cap))
            w = replace(w, population=count)
            chosen.append(w.id)
        worlds.append(w)
    return replace(state, game=f"r3-{seed}", profile=PROFILE, worlds=tuple(worlds), robots=tuple(sorted(chosen)))


def check_turn(stats, state, result, app):
    """Contrôles de R3 sur un tour publié : robots inchangés, points, populations, visibilité."""
    robots = set(state.robots)
    before = {w.id: w for w in state.worlds}
    stats["mondes_robotises_vus"] += len(robots)
    stats["robots_modifies"] += result.robots != state.robots
    for ident in robots:
        w = world(result, ident)
        stats["robots_modifies"] += (w.population, w.owner) != (before[ident].population, before[ident].owner)
        stats["robots_au_dela_du_plafond"] += w.population > w.cap
    roles = {p.id: p.role for p in state.players}
    for p in state.players:
        owned = [w for w in result.final.worlds if w.owner == p.id]
        got = motives(result, p.id)
        if roles[p.id] == "robotron":
            expected = 20 * sum(w.id in robots for w in owned)
            stats["points_robotises_incoherents"] += got.get(MOTIVE) != expected
            stats["points_robotises"] += expected
        else:
            stats["motif_robotise_a_tort"] += MOTIVE in got
        if roles[p.id] == "empereur":
            stats["populations_incoherentes"] += got["populations"] != sum(
                w.population for w in owned if w.id not in robots) // 10
        knowledge = app.report("c-" + p.id).knowledge
        stats["visibilite_incoherente"] += not robots_report_matches(knowledge, state.robots)
        for w in knowledge.worlds:
            if w.seen_turn == knowledge.turn and w.details is not None and robotized(w.details):
                stats["robots_publies"] += 1
                stats["robots_publies_hors_population"] += w.details.robots != w.details.population


from test_missionnaire_conversion import war  # noqa: E402  (flotte en guerre, ou en paix)


def emigrate(ident, player, source, target, amount):
    return order(ident, player, Action.EMIGRATE, source, target, amount)


class ProfileTests(unittest.TestCase):
    def test_profile_is_r2_plus_the_robots(self):
        self.assertEqual(r2.enabled(PROFILE), r2.enabled(BASE) | {"robotron_robots_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)})
        # Aucun ordre de robots (lots R4 et R5) ; aucun pillage dans la chaîne (§ VI.2.1 sans objet ici).
        for action in (Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.PLUNDER_WORLD):
            self.assertFalse(action_supported(PROFILE, action))
        self.assertFalse(world_plunder_supported(PROFILE))
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n not in ("COMPLETE_PROFILE", "CRUEL_PROFILE")] + [Profile()]
        self.assertGreater(len(profiles), 90)
        for profile in profiles:
            # Les lots R4 (`robotron-construction/1`), R5 (`robotron-attaque/1`), R6 (`robotron-emigration/1`) et
            # R7 (`robotron-bombe/1`) prolongent la chaîne,
            # avec le lot C1 (`cargaison-populations/1`) et reprennent ce prédicat.
            if profile not in (PROFILE, engine.ROBOTRON_CONSTRUCTION_PROFILE, engine.ROBOTRON_ATTACK_PROFILE,
                               engine.ROBOTRON_EMIGRATION_PROFILE, engine.ROBOTRON_BOMB_PROFILE,
                               engine.POPULATION_CARGO_PROFILE, engine.POPULATION_RIGHTS_PROFILE,
                               engine.POPULATION_CAPTURE_PROFILE, engine.ROBOT_CARGO_PROFILE, engine.WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.robotron_robots_supported(profile))
        # R2 reste lui-même : son prédicat inclut R3, pas l'inverse.
        self.assertTrue(engine.robotron_combat_supported(PROFILE))
        self.assertNotIn("robotron_robots_supported", r2.enabled(BASE))

    def test_snapshot_invariants(self):
        finish()
        cases = (
            (replace(STATE, profile=BASE), UnsupportedScenario, "robots_hors_tranche"),
            (replace(STATE, robots=None), InvalidTurn, "robots_invalides"),
            (replace(STATE, robots=("P0", "M0")), InvalidTurn, "robots_non_tries_ou_plusieurs_fois"),
            (replace(STATE, robots=("M0", "M0")), InvalidTurn, "robots_non_tries_ou_plusieurs_fois"),
            (replace(STATE, robots=("ZZ",)), InvalidTurn, "robots_monde_invalide"),
            (replace(STATE, robots=("N",)), UnsupportedScenario, "monde_robotise_neutre_hors_tranche"),
        )
        for state, error, code in cases:
            with self.subTest(code=code), self.assertRaisesRegex(error, code):
                finish(state=state)

    def test_robots_beyond_the_limit_are_admitted(self):
        # Légende p. 52 : « P=50R(26) ». Des humains au-delà du plafond plus 10 sont refusés.
        state = setup(M0={"population": 50, "cap": 26})
        self.assertEqual(world(finish(state=state), "M0").population, 50)
        self.assertEqual(refusal(replace(state, robots=("P0",))), "surpopulation_initiale_hors_limite")


class RulesTests(unittest.TestCase):
    def test_robots_do_not_grow(self):
        # NBL-D72 : 10 robots restent 10 ; 10 humains deviennent 11 (§ III.1.5 p. 7).
        result = finish()
        self.assertEqual(world(result, "M0").population, 10)
        self.assertEqual(world(result, "E0").population, 11)
        self.assertFalse([e for e in result.events if e.kind == "croissance" and e.subject in ("M0", "P0")])
        self.assertEqual(world(finish(state=humans(STATE)), "M0").population, 11)

    def test_no_overcrowding_death_for_robots(self):
        state = setup(M0={"population": 30, "cap": 20}, J0={"population": 25})
        result = finish(state=state)
        self.assertEqual(world(result, "M0").population, 30)
        self.assertFalse([d for d in result.draws if "M0" in d.key])
        self.assertFalse([e for e in result.events if e.kind == "mortalite_surpopulation" and e.subject == "M0"])
        # Mêmes habitants humains : l'excédent peut mourir (§ IV.6 p. 21), avec un tirage par excédentaire.
        self.assertTrue([d for d in finish(state=humans(state)).draws if "M0" in d.key])

    def test_robots_work_industries_and_mines(self):
        # NBL-D73 : `[I=2]=3 [P=25R(167)]=1 MP=7(+1)` (§ III.1.5 p. 8) : les robots font produire.
        state = setup(war("FM", "M", "M0", 2), M0={"industries": 5})
        result = finish(order("m", "M", Action.BUILD_VC, "M0", "FM", 5), state=state)
        self.assertEqual(next(f for f in result.final.fleets if f.id == "FM").vc, 7)
        self.assertEqual(world(result, "M0").active, 5)
        mine = r2.as_mine(setup(M0={"industries": 3, "population": 13}), "M0", capacity=2)
        result = finish(state=mine)
        self.assertEqual(world(result, "M0").mp, 22)  # 2 MP extraites par les robots.
        self.assertEqual(world(result, "M0").active, 3)

    def test_robotized_industrial_mine_keeps_its_reserve(self):
        # NBL-D76 : les robots ne croissent pas, la capacité minière monte jusqu'à 10 (§ III.1.6 p. 8) ;
        # une mine industrielle robotisée garde industries + 10 robots, sinon un tour sans ordre lèverait.
        short = r2.as_mine(setup(M0={"industries": 3, "population": 12}), "M0", capacity=2)
        self.assertEqual(refusal(short), "mine_robotisee_main_d_oeuvre_hors_tranche")
        self.assertIsNone(refusal(humans(short)))
        self.assertIsNone(refusal(r2.as_mine(setup(M0={"population": 3}), "M0", capacity=2)))
        mine = r2.as_mine(setup(war("FM", "M", "M0", 1), M0={"industries": 8, "population": 18, "mp": 30}),
                          "M0", capacity=2)
        build = order("m", "M", Action.BUILD_INDUSTRY, "M0", None, 1)
        self.assertEqual(refusal(mine, build), "mine_robotisee_main_d_oeuvre_hors_tranche")
        self.assertIn("main_d_oeuvre_miniere_hors_tranche", deposit(mine, "M", build))
        self.assertEqual(deposit(mine, "M"), set())
        self.assertIsNone(refusal(humans(mine), build))  # Des humains croissent : la base l'admet.

    def test_points_and_populations(self):
        # NBL-D74 : 20 points par monde robotisé possédé par un Robotron ; aucun pour l'Empereur P.
        state = setup(J0={"owner": "M"}, robots=("J0", "M0", "P0"))
        result = finish(state=state)
        self.assertEqual(motives(result, "M"), {"vaisseaux_detruits": 0, MOTIVE: 40})
        self.assertEqual(motives(result, "K"), {"vaisseaux_detruits": 0, MOTIVE: 0})
        self.assertEqual(result.score("M").delta, 40)
        self.assertNotIn(MOTIVE, motives(result, "P"))
        # § IV.4 p. 18 : les robots de P0 ne comptent pas dans les populations de l'Empereur P.
        self.assertEqual(motives(result, "P")["populations"], 0)
        self.assertEqual(motives(finish(state=humans(state)), "P")["populations"], 1)

    def test_a_robotized_world_is_not_captured(self):
        # NBL-D76 (§ VII.4 p. 45) : FE en guerre, sans protection, ne prend pas M0 ; l'enveloppe FM suit D15.
        state = setup(war("FE", "E", "M0", 4), war("FM", "M", "M0", 0))
        result = finish(state=state)
        self.assertEqual(world(result, "M0").owner, "M")
        self.assertEqual(next(f for f in result.final.fleets if f.id == "FM").owner, "E")
        self.assertFalse([e for e in result.events if e.kind == "capture_ordinaire"])
        # Mêmes habitants humains (sans l'enveloppe, que la base n'attribue pas) : E capture M0.
        human = finish(state=humans(setup(war("FE", "E", "M0", 4))))
        self.assertEqual(world(human, "M0").owner, "E")

    def test_emigration_from_or_to_a_robotized_world(self):
        state = setup(M0={"industries": 5}, E0={"industries": 5})
        self.assertEqual(refusal(state, emigrate("m", "M", "M0", "N", 2)), "emigration_de_robots_hors_tranche")
        self.assertEqual(refusal(state, emigrate("e", "E", "E0", "M0", 2)),
                         "emigration_vers_monde_robotise_hors_tranche")
        self.assertIn("emigration_de_robots_hors_tranche", deposit(state, "M", emigrate("m", "M", "M0", "N", 2)))
        # E observe M0 par sa flotte : refus au dépôt. Sans observation, information cachée.
        seen = setup(war("FE", "E", "M0", 1, peaceful=True), M0={"industries": 5}, E0={"industries": 5})
        self.assertIn("emigration_vers_monde_robotise_hors_tranche",
                      deposit(seen, "E", emigrate("e", "E", "E0", "M0", 2)))
        self.assertNotIn("emigration_vers_monde_robotise_hors_tranche",
                         deposit(state, "E", emigrate("e", "E", "E0", "M0", 2)))
        # Des robots observés lors d'un tour précédent y sont encore : refus aussi.
        report = r2.view("E", seen)
        old = next(w for w in report.knowledge.worlds if w.id == "M0")
        stale = replace(report, knowledge=replace(report.knowledge, worlds=tuple(
            replace(w, seen_turn=w.seen_turn - 2) if w.id == "M0" else w for w in report.knowledge.worlds)))
        self.assertTrue(robotized(old.details))
        review = engine_validate(stale, (emigrate("e", "E", "E0", "M0", 2),))
        self.assertIn("emigration_vers_monde_robotise_hors_tranche", review)

    def test_guard_keeps_the_published_robots_beyond_the_limit(self):
        # Robots au-delà du plafond : pas de perte d'ouverture, le budget publié est garanti (NBL-D76).
        state = setup(war("FM", "M", "M0", 1), M0={"population": 30, "cap": 10, "industries": 30, "mp": 30})
        build = order("m", "M", Action.BUILD_VI, "M0", None, 20)
        self.assertEqual(deposit(state, "M", build), set())
        self.assertEqual(world(finish(build, state=state), "M0").vi, 20)
        self.assertIn("budget_de_production_insuffisant", deposit(humans(state), "M", build))

    def test_guard_on_the_envelopes_of_a_robotized_world(self):
        # Mi-partie, graine 11 : sur un monde robotisé industriel et protégé, une flotte qui entre en guerre
        # rend neutre l'enveloppe du propriétaire (D15, deux camps) ; le relevé du blocage change et la
        # résolution lève. La garde compare l'issue des enveloppes avec et sans le lot (NBL-D76).
        state = setup(war("FM", "M", "M0", 0), war("FE", "E", "M0", 5, peaceful=True),
                      M0={"industries": 3, "vi": 1})
        to_war = order("e", "E", Action.SET_WAR, "FE")
        # Depuis NBL-D55, la base relève ce blocage et la résolution passe. Avant le lot P3, la garde
        # refusait encore la mise en guerre, au titre de l'enveloppe qui change de camp ; depuis NBL-D105,
        # la base tranche toute enveloppe selon D15 et la garde n'en tient plus compte.
        self.assertIsNone(refusal(state, to_war))
        with parite_fuzz.before_p3(PROFILE):
            self.assertIn("capture_en_orbite_hors_tranche", deposit(state, "E", to_war))
        self.assertEqual(deposit(state, "E", to_war), set())
        self.assertEqual({r2.chain(state, (to_war,), seed, 3) for seed in range(10)}, {None})
        self.assertIsNone(refusal(state))

    def test_replay_and_input_order(self):
        state = setup(war("FE", "E", "M0", 4), M0={"industries": 5})
        orders = (order("m", "M", Action.BUILD_VI, "M0", None, 3), order("e", "E", Action.SET_PEACE, "FE"))
        first = finish(*orders, state=state)
        self.assertEqual(finish(*reversed(orders), state=state), first)
        self.assertEqual(finish(*orders, state=state), first)


def world_page(report, ident):
    from nebula._report_html import _world_details
    intel = next(w for w in report.knowledge.worlds if w.id == ident)
    return _world_details(report, intel, (), lambda name: "#" + name)


def engine_validate(report, orders):
    from nebula.knowledge import validate
    review = validate(report.knowledge, PROFILE, orders, foreign_fleets=report.foreign_fleets)
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


class VisibilityTests(unittest.TestCase):
    def test_robots_follow_the_published_population(self):
        state = setup(war("FE", "E", "M0", 1, peaceful=True), M0={"industries": 2})
        result = finish(state=state)
        own = seen_worlds(state, result, "M")["M0"]
        self.assertIs(type(own.details), RobotIndustryWorldDetails)
        self.assertEqual((own.details.robots, own.details.population), (10, 10))
        seen = seen_worlds(state, result, "E")["M0"]
        self.assertIs(type(seen.details), RobotWorldDetails)
        # J n'observe pas M0 (voisin signalé) : ni population ni robots.
        unseen = [w for i, w in seen_worlds(state, result, "J").items() if i == "M0"]
        self.assertTrue(all(w.details is None for w in unseen))
        # Les autres mondes publiés ne portent pas de robots.
        self.assertFalse(robotized(seen_worlds(state, result, "E")["E0"].details))

    def test_report_page_and_private_motive(self):
        state = setup(war("FE", "E", "M0", 1, peaceful=True))
        result = finish(state=state)
        own = PublishedReport._from_candidate(report_of(state, result, "M"))
        page = _report(own, lambda ident: "#" + ident)
        self.assertIn("Mondes robotisés · +20", page)
        self.assertIn("10R · robots", world_page(own, "M0"))
        self.assertEqual(_MOTIVES[MOTIVE], "Mondes robotisés")
        other = PublishedReport._from_candidate(report_of(state, result, "E"))
        self.assertNotIn(MOTIVE, repr(asdict(other)))
        self.assertIn("10R · robots", world_page(other, "M0"))
        self.assertNotIn("R · robots", world_page(other, "E0"))


class FlowTests(unittest.TestCase):
    def test_open_requires_published_robots(self):
        r2.open_game(STATE)
        with self.assertRaisesRegex(TurnFlowError, "robots_absents_ou_hors_tranche"):
            r2.open_game(replace(STATE, robots=None))
        app = GameTurns({"compte-" + p.id.lower(): p.id for p in STATE.players},
                        tuple(r2.view(p.id, replace(STATE, robots=())) for p in STATE.players),
                        clock=lambda: H - TICK, mode=Mode.AUTOMATED)
        with self.assertRaisesRegex(TurnFlowError, "robots_publies_differents_de_l_instantane"):
            app.open(STATE, H)

    def test_checkpoint_round_trip_and_next_turn(self):
        state = setup(war("FM", "M", "M0", 2), M0={"industries": 3})
        now = [H - TICK]
        app = r2.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-m", 4, (order("m", "M", Action.BUILD_VC, "M0", "FM", 3),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual(result.robots, ("M0", "P0"))
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        self.assertIn('"robots":["M0","P0"]', payload)
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertIn((MOTIVE, 20), restored.report("compte-m", 4).score.motives)
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(4)), result)
        nxt = r2.following(state, result, "v5")
        with self.assertRaisesRegex(TurnFlowError, "robots_differents_du_resultat"):
            restored.open(replace(nxt, robots=("M0",)), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))
        # Un point de reprise de R2 ne porte pas le champ : il se relit et se réécrit à l'identique.
        old = r2.setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 10))
        old_app = r2.open_game(old)
        old_payload = _checkpoint.capture(old_app, {})
        self.assertNotIn('"robots"', old_payload)
        again, old_plans = _checkpoint.restore(old_payload, lambda: H)
        self.assertEqual(_checkpoint.capture(again, old_plans), old_payload)

    def test_pilot_seeds_no_robots_and_carries_them(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from nebula.local_pilot import next_snapshot, provision_pilot
        from test_missionnaire_possession import DurableGame_reopen
        from test_robotron_destructions import REFEREE, dossier
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "robots.sqlite3"
            with provision_pilot(path, dossier(), PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                self.assertEqual(dict(game.report("compte-a").score.motives), {"vaisseaux_detruits": 0, MOTIVE: 0})
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual((nxt.robots, nxt.profile), ((), PROFILE))
                game.open(nxt, H + timedelta(days=7))


class FuzzTests(unittest.TestCase):
    """NBL-D70 étendue aux robots (NBL-D76) : générateur de R2 avec mondes robotisés, vrais rapports publiés.

    Graine 1, 120 parties : tour d'amorce, 3 tours avec ordres, 2 sans ordre ; chaque lot accepté est
    rejoué seul puis suivi de deux tours sans ordre. Les mesures de `docs/archives/robotron.md` jouent plus loin.
    """

    def test_no_accepted_lot_raises_on_its_own(self):
        stats, alone, combined, stopped, deposits, _ = r2.run_fuzz(1, 120, make_state=robot_state, check=check_turn)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {})
        self.assertEqual({k: n for k, n in stopped.items() if k[1] != "base_seule_leve_aussi"}, {})
        hidden = r2.HIDDEN | {"emigration_vers_monde_robotise_hors_tranche"}
        self.assertTrue(all(code in hidden for code in combined), combined)
        for key in ("points_incoherents", "fuite", "rejeu_different", "robots_modifies", "points_robotises_incoherents",
                    "motif_robotise_a_tort", "populations_incoherentes", "visibilite_incoherente",
                    "robots_publies_hors_population"):
            self.assertEqual(stats[key], 0, (key, stats))
        for key in ("lots_acceptes", "points_robotises", "robots_au_dela_du_plafond", "robots_publies",
                    "tours_sans_ordres_resolus"):
            self.assertGreater(stats[key], 0, (key, stats))
        self.assertGreater(deposits["emigration_de_robots_hors_tranche"], 0)
        self.assertGreater(deposits["emigration_vers_monde_robotise_hors_tranche"], 0)

    def test_mid_game_sample(self):
        from robotron_mi_partie import play
        stats, alone, samples, _ = play(12, 6, robots=True)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {}, samples[:1])
        self.assertGreater(stats["lots_acceptes"], 50, stats)
        self.assertGreater(stats["mondes_robotises_vus"], 0, stats)
        for key in ("robots_modifies", "points_robotises_incoherents", "populations_incoherentes",
                    "visibilite_incoherente", "rejeu_different"):
            self.assertEqual(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
