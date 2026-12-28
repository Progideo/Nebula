"""Premier lot du Robotron : profil `robotron-destructions/1`.

R02 § VI.5 p. 31 (points du Robotron : « 2 points par vaisseau détruit »),
§ IV.3.2–3 pp. 16–17 (ATT et DEF au plus 10 pour « les autres personnages »),
§ VIII.1 p. 47 (combats au poids 14, points à la mise au point) ; NBL-D67.
Base `trajet-ordinaire/1`.
"""

from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory
import random
import unittest
from unittest import mock

import nebula.coloniser as engine
from nebula._report_html import _MOTIVES, _report
from nebula.coloniser import (
    MISSIONARY_POSSESSION_PROFILE, ROBOTRON_DESTRUCTIONS_PROFILE, ROUTE_PROFILE, Action, CombatPlayer, Fleet,
    FrozenOrders, InvalidTurn, Order, Profile, Snapshot, UnsupportedScenario, World, action_supported,
    resolve_turn,
)
from nebula.drafts import choices
from nebula.knowledge import Knowledge, OwnFleet, TotalFleet, WorldDetails, WorldIntel, project_report
from nebula.local_pilot import provision_pilot
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from test_missionnaire_possession import DurableGame_reopen, dossier as missionary_dossier
from test_turns import H, REFEREE, TICK


PROFILE = ROBOTRON_DESTRUCTIONS_PROFILE
MOTIVE, TRACE = "vaisseaux_detruits", "destruction_du_robotron"
FIRE, CFIRE = Action.FIRE, Action.CONDITIONAL_FIRE


def world(ident, links, owner=None, cap=10):
    population = 10 if owner else 0
    return World(ident, links, (1, 2), owner, population, cap, 3, 9, 0, 0)


# R et S sont Robotrons, E est Empereur. N est neutre.
WORLDS = (
    world("R0", ("R1", "N"), "R"), world("R1", ("E0", "R0"), "R", cap=20),
    world("N", ("E0", "R0")), world("E0", ("R1", "N"), "E"),
)
PLAYERS = (CombatPlayer("R", "robotron", 0, 1, 3, 1, 40), CombatPlayer("S", "robotron", 0, 1, 3, 1),
           CombatPlayer("E", "empereur", 0, 1, 3, 1, 7))
STATE = Snapshot(
    "robotrons", 4, "r4", PROFILE, 12, PLAYERS, WORLDS,
    (Fleet("FR", "R", "R0", 6, 0, 0), Fleet("FS", "S", "N", 1, 0, 0), Fleet("FE", "E", "R0", 5, 0, 0)),
)
R_FIRES_E = Order("r-tir", "R", FIRE, "FR", "FE")


def fixed_draw(key, bound):
    return 0


def finish(*orders, state=STATE, draw=fixed_draw):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)


def motives(result, player):
    return dict(result.score(player).motives)


def lost(result, fleet):
    return {e.kind: e.amount for e in result.events if e.subject == fleet and e.kind.startswith("perte_")}


def following(state, result, revision):
    return replace(state, turn=state.turn + 1, revision=revision, worlds=result.final.worlds,
                   fleets=result.final.fleets,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players))


def as_emperors(state):
    """Le même instantané dans la base, chaque Robotron joué en Empereur."""
    return replace(state, profile=ROUTE_PROFILE, players=tuple(
        replace(p, role="empereur") if p.role == "robotron" else p for p in state.players))


def fleets(*items, state=STATE):
    return replace(state, fleets=items)


class ProfileTests(unittest.TestCase):
    def test_profile_is_the_route_profile_plus_the_robotron(self):
        predicates = sorted(n for n in dir(engine) if n.endswith("_supported")
                            and n not in ("action_supported", "probe_cargo_supported"))

        def enabled(profile):
            return {n for n in predicates if getattr(engine, n)(profile)}

        self.assertEqual(enabled(PROFILE), enabled(ROUTE_PROFILE) | {"robotron_destructions_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(ROUTE_PROFILE, a)})
        # Aucun ordre du Robotron n'est ouvert : attaque de robots et bombe restent au catalogue, non raccordées.
        for action in (Action.ROBOT_ATTACK, Action.DROP_BOMB):
            self.assertFalse(action_supported(PROFILE, action))
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n not in ("COMPLETE_PROFILE", "CRUEL_PROFILE")] + [Profile()]
        self.assertGreater(len(profiles), 88)
        for profile in profiles:
            # Les lots R2 (`robotron-combat/1`), R3 (`robotron-robots/1`), R4 (`robotron-construction/1`),
            # R5 (`robotron-attaque/1`), R6 (`robotron-emigration/1`) et R7 (`robotron-bombe/1`) prolongent
            # la chaîne.
            if profile not in (PROFILE, engine.ROBOTRON_COMBAT_PROFILE, engine.ROBOTRON_ROBOTS_PROFILE,
                               engine.ROBOTRON_CONSTRUCTION_PROFILE, engine.ROBOTRON_ATTACK_PROFILE,
                               engine.ROBOTRON_EMIGRATION_PROFILE, engine.ROBOTRON_BOMB_PROFILE,
                               engine.POPULATION_CARGO_PROFILE, engine.POPULATION_RIGHTS_PROFILE,
                               engine.POPULATION_CAPTURE_PROFILE, engine.ROBOT_CARGO_PROFILE, engine.WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.robotron_destructions_supported(profile))

    def test_class_is_refused_outside_this_profile_and_others_are_refused_here(self):
        for profile in (ROUTE_PROFILE, MISSIONARY_POSSESSION_PROFILE, engine.LOGISTICS_PROFILE):
            with self.subTest(profile=profile.slice), self.assertRaisesRegex(UnsupportedScenario,
                                                                             "classe_hors_tranche"):
                finish(state=replace(STATE, profile=profile))
        for role in ("explorateur", "missionnaire", "pirate", "marchand"):
            with self.subTest(role=role), self.assertRaisesRegex(UnsupportedScenario, "classe_hors_tranche"):
                finish(state=replace(STATE, players=tuple(replace(p, role=role) if p.id == "S" else p
                                                          for p in PLAYERS)))

    def test_robot_attack_and_bomb_are_refused(self):
        orbit = fleets(*STATE.fleets)
        for action in (Action.ROBOT_ATTACK, Action.DROP_BOMB):
            with self.subTest(action=action), self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
                finish(Order("r-robots", "R", action, "FR", "R0", 2), state=orbit)

    def test_robotron_combat_levels_follow_r02_maxima(self):
        for field in ("att", "defence"):
            with self.subTest(field=field):
                finish(state=replace(STATE, players=tuple(replace(p, **{field: 10}) if p.id == "R" else p
                                                          for p in PLAYERS)))
                with self.assertRaisesRegex(InvalidTurn, "technologie_de_combat_invalide"):
                    finish(state=replace(STATE, players=tuple(replace(p, **{field: 11}) if p.id == "R" else p
                                                              for p in PLAYERS)))

    def test_label(self):
        self.assertEqual(_MOTIVES[MOTIVE], "Vaisseaux détruits")


class PointsTests(unittest.TestCase):
    def test_two_points_per_vessel_destroyed_by_a_direct_fire(self):
        # 6 VC × CAtt 50 / 100 = 3 VC détruits sur FE : 6 points.
        result = finish(R_FIRES_E)
        self.assertEqual(lost(result, "FE"), {"perte_vc_combat": 3})
        self.assertEqual(motives(result, "R"), {MOTIVE: 6})
        self.assertEqual(result.score("R").total, 46)
        traces = [e for e in result.events if e.kind == TRACE]
        self.assertEqual([(e.subject, e.player, e.target, e.amount) for e in traces], [("FR", "R", "FE", 3)])

    def test_motive_is_published_at_zero_without_destruction(self):
        result = finish()
        self.assertEqual(motives(result, "R"), {MOTIVE: 0})
        self.assertEqual(motives(result, "S"), {MOTIVE: 0})
        self.assertEqual(result.score("R").total, 40)
        # Aucun motif de robotisation, de bombe, de population ni d'industrie détruite.
        self.assertFalse({"mondes_robotises", "bombes", "populations_detruites", "industries_detruites"}
                         & set(motives(result, "R")))

    def test_points_are_counted_once_on_the_destruction_turn(self):
        first = finish(R_FIRES_E)
        second = finish(state=following(STATE, first, "r5"))
        self.assertEqual(motives(second, "R"), {MOTIVE: 0})
        self.assertEqual([r.score("R").total for r in (first, second)], [46, 46])

    def test_vt_count_and_cargo_does_not(self):
        # 6 VC contre 1 VC et 4 VT chargés de 2 MP : 1 VC et 3 VT détruits, 1 MP perdu.
        # La cargaison perdue n'est pas un vaisseau (NBL-D67) : 8 points, pas 10.
        state = fleets(Fleet("FR", "R", "R0", 6, 0, 0), Fleet("FE", "E", "R0", 1, 4, 2), *STATE.fleets[1:2])
        result = finish(R_FIRES_E, state=state)
        self.assertEqual(lost(result, "FE"), {"perte_vc_combat": 1, "perte_vt_combat": 3, "perte_mp_combat": 1})
        self.assertEqual(motives(result, "R"), {MOTIVE: 8})

    def test_conditional_fire_scores_only_when_triggered(self):
        conditional = Order("r-cond", "R", CFIRE, "FR", "FE")
        quiet = finish(conditional)
        self.assertEqual(motives(quiet, "R"), {MOTIVE: 0})
        self.assertEqual(lost(quiet, "FE"), {})
        triggered = finish(conditional, Order("e-tir", "E", FIRE, "FE", "FR"))
        self.assertEqual(lost(triggered, "FE"), {"perte_vc_combat": 3})
        self.assertEqual(motives(triggered, "R"), {MOTIVE: 6})

    def test_vessels_lost_by_the_robotron_or_destroyed_by_others_give_nothing(self):
        # NBL-D67 : seul ce que le Robotron détruit lui-même compte, pas ses propres pertes.
        hit = finish(Order("e-tir", "E", FIRE, "FE", "FR"))
        self.assertEqual(lost(hit, "FR"), {"perte_vc_combat": 3})
        self.assertEqual(motives(hit, "R"), {MOTIVE: 0})
        self.assertEqual(motives(hit, "S"), {MOTIVE: 0})
        # Échange de tirs : chacun ses destructions.
        both = finish(R_FIRES_E, Order("e-tir", "E", FIRE, "FE", "FR"))
        self.assertEqual(motives(both, "R"), {MOTIVE: 6})
        self.assertEqual(both.score("E"), finish(Order("e-tir", "E", FIRE, "FE", "FR"),
                                                 state=as_emperors(STATE)).score("E"))

    def test_a_robotron_firing_on_another_robotron(self):
        state = fleets(Fleet("FR", "R", "R0", 6, 0, 0), Fleet("FS", "S", "R0", 5, 0, 0), STATE.fleets[2])
        result = finish(Order("r-tir", "R", FIRE, "FR", "FS"), state=state)
        self.assertEqual(motives(result, "R"), {MOTIVE: 6})
        self.assertEqual(motives(result, "S"), {MOTIVE: 0})

    def test_everything_but_robotron_scores_is_the_route_profile(self):
        orders = (R_FIRES_E, Order("e-emigre", "E", Action.EMIGRATE, "E0", "N", 3))
        result, base = finish(*orders), finish(*orders, state=as_emperors(STATE))
        self.assertEqual((result.final, result.draws, result.outcomes, result.phases[:-1]),
                         (base.final, base.draws, base.outcomes, base.phases[:-1]))
        self.assertEqual(tuple(e for e in result.events if e.kind != TRACE), base.events)
        self.assertEqual(result.score("E"), base.score("E"))

    def test_replay_and_input_order_give_the_same_result(self):
        orders = (R_FIRES_E, Order("e-cond", "E", CFIRE, "FE", "FR"), Order("s-va", "S", Action.MOVE, "FS", "E0"))
        self.assertEqual(finish(*orders), finish(*reversed(orders)))


def report_view(ident, state):
    """Rapport publié du tour précédent de la base des trajets, cohérent avec l'instantané."""
    player = next(p for p in state.players if p.id == ident)
    seen = {w.id for w in state.worlds if w.owner == ident} | {f.world for f in state.fleets if f.owner == ident}
    worlds = {w.id: w for w in state.worlds}
    intel = []
    for w in state.worlds:
        if w.id in seen:
            intel.append(WorldIntel(w.id, state.turn - 1, w.links, w.coordinates if w.owner == ident else None,
                                    WorldDetails(w.owner, w.population, w.cap, w.industries, w.mp,
                                                 w.mining_capacity, w.vp, w.vi)))
        elif any(w.id in worlds[s].links for s in seen):
            intel.append(WorldIntel(w.id))
    own = tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp) for f in state.fleets if f.owner == ident)
    foreign = tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt) for f in state.fleets
                    if f.owner != ident and f.world in seen)
    return PublishedReport(Knowledge(state.game, ident, state.turn - 1, player.dep, tuple(intel), own), foreign)


def open_game(state):
    reports = tuple(report_view(p.id, state) for p in state.players)
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players}, reports,
                    clock=lambda: H - TICK, mode=Mode.AUTOMATED)
    app.open(state, H)
    return app


class ChainTests(unittest.TestCase):
    """Un lot chaîné (R2) admettra tirs concentrés et tirs sur protections : R1 ne les compte pas."""

    def test_grouped_and_protection_fires_score_in_a_chained_profile(self):
        # Profil chaîné simulé sur `mines-conventions/1`, qui a tirs concentrés et tirs sur
        # protections. Lot Q (NBL-D220) : la part d'une perte commune (NBL-D68) et les VI et VP détruits
        # (NBL-D69) comptent dès `robotron-destructions/1` ; avant, seuls les tirs isolés comptaient.
        import test_missionnaire_conversion as base
        real = engine.robotron_destructions_supported

        def chained(profile):
            return real(profile) or profile == engine.MINING_CONVENTIONS_PROFILE

        players = tuple(replace(p, role="robotron") if p.role == "missionnaire" else p for p in base.PLAYERS)
        state = base.setup(base.war("FJ", "J", "E0", 6), base.war("FK", "K", "E0", 6),
                           base.war("FE", "E", "E0", 20), base.war("FM", "M", "P0", 8),
                           base.war("FX", "M", "N", 8), base.war("FY", "P", "N", 20),
                           state=replace(base.STATE, profile=engine.MINING_CONVENTIONS_PROFILE, players=players),
                           P0={"vp": 2, "vi": 2})
        state = replace(state, converts=None)
        orders = (Order("j", "J", FIRE, "FJ", "FE"), Order("k", "K", FIRE, "FK", "FE"),
                  Order("m-prot", "M", Action.FIRE_PROTECTIONS, "FM"), Order("m-tir", "M", FIRE, "FX", "FY"))
        with mock.patch.object(engine, "robotron_destructions_supported", chained):
            result = finish(*orders, state=state)
        # Tir concentré de J et K : 6 VC perdus par FE, parts 3 et 3 (même puissance) : 6 points chacun.
        self.assertEqual(lost(result, "FE"), {"perte_vc_combat": 6})
        self.assertEqual(motives(result, "J"), {MOTIVE: 6})
        self.assertEqual(motives(result, "K"), {MOTIVE: 6})
        # Tir sur protections de M (2 VI, 2 VP) : 8 points ; son tir isolé (4 VC) : 8 points.
        self.assertEqual(lost(result, "P0"), {"perte_vi_combat": 2, "perte_vp_combat": 2})
        self.assertEqual(motives(result, "M"), {MOTIVE: 16})
        self.assertEqual(sorted((e.subject, e.amount) for e in result.events if e.kind == TRACE),
                         [("FJ", 3), ("FK", 3), ("FM", 4), ("FX", 4)])


class DepositTests(unittest.TestCase):
    def test_deposit_accepts_the_robotron_fire_and_the_draft_offers_it(self):
        app = open_game(STATE)
        for action in (FIRE, CFIRE):
            with self.subTest(action=action):
                accepted = app.submit("compte-r", 4, (Order("r-tir", "R", action, "FR", "FE"),))
                self.assertIsNotNone(accepted.receipt, accepted.review.diagnostics)
        view = report_view("R", STATE)
        options = {o.action for o in choices(view.knowledge, "R0", PROFILE, foreign_fleets=view.foreign_fleets)}
        self.assertEqual({FIRE, CFIRE} & options, {FIRE, CFIRE})

    def test_robot_attack_and_bomb_are_refused_at_deposit(self):
        app = open_game(STATE)
        for action in (Action.ROBOT_ATTACK, Action.DROP_BOMB):
            with self.subTest(action=action):
                refused = app.submit("compte-r", 4, (Order("r-robots", "R", action, "FR", "R0", 2),))
                self.assertIsNone(refused.receipt)
                self.assertIn("ordre_hors_tranche", {d.code for d in refused.review.diagnostics})


class PublicationTests(unittest.TestCase):
    def test_private_report_labels_the_motive_and_nothing_leaks(self):
        result = finish(R_FIRES_E)
        own = PublishedReport._from_candidate(project_report(result, report_view("R", STATE).knowledge))
        self.assertIn("Vaisseaux détruits · +6", _report(own, lambda ident: "#" + ident))
        other = PublishedReport._from_candidate(project_report(result, report_view("E", STATE).knowledge))
        self.assertNotIn(MOTIVE, repr(asdict(other)))
        self.assertNotIn(TRACE, repr(asdict(own)) + repr(asdict(other)))
        # Le rapport de l'Empereur est celui de la base, Robotron joué en Empereur.
        base = finish(R_FIRES_E, state=as_emperors(STATE))
        self.assertEqual(other, PublishedReport._from_candidate(
            project_report(base, report_view("E", as_emperors(STATE)).knowledge)))


def dossier():
    start = missionary_dossier()
    return replace(start, players=tuple(replace(p, role="robotron") if p.role == "missionnaire" else p
                                        for p in start.players))


class PilotTests(unittest.TestCase):
    def test_pilot_accepts_the_class_only_in_this_profile(self):
        start = dossier()
        self.assertEqual({p.id: p.role for p in start.players}["A"], "robotron")
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            with self.assertRaisesRegex(UnsupportedScenario, "classe_hors_tranche"):
                provision_pilot(Path(folder) / "route.sqlite3", start, ROUTE_PROFILE, H, "r1",
                                clock=clock, referee=REFEREE)
            path = Path(folder) / "robotron.sqlite3"
            with provision_pilot(path, start, PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                # A et C sont Robotrons, B est Empereur (dossier du lot M1, classes remplacées).
                self.assertEqual(dict(game.report("compte-a").score.motives), {MOTIVE: 0})
                self.assertNotIn(MOTIVE, repr(asdict(game.report("compte-b"))))


# --- Fuzz multi-tours -------------------------------------------------------------------------------

def fuzz_state(rng, seed):
    """Petite galaxie : deux Robotrons, un Empereur et un Antiquaire, flottes souvent en orbite commune."""
    count = rng.randint(4, 7)
    ids = [f"W{i}" for i in range(count)]
    links = {w: set() for w in ids}
    for i, w in enumerate(ids):
        other = ids[(i + 1) % count]
        links[w].add(other)
        links[other].add(w)
    for _ in range(rng.randint(0, count)):
        a, b = rng.sample(ids, 2)
        links[a].add(b)
        links[b].add(a)
    owners = ["R", "S", "E", "A"]
    rng.shuffle(owners)
    worlds = []
    for i, w in enumerate(ids):
        owner = owners[i] if i < len(owners) and rng.random() < 0.9 else None
        population = rng.randint(2, 25) if owner else rng.choice((0, 0, rng.randint(1, 10)))
        worlds.append(World(w, tuple(sorted(links[w])), (i, 2 * i), owner, population, 30,
                            rng.randint(0, 6) if owner else 0, rng.randint(0, 12), 0, 0))
    players = tuple(CombatPlayer(ident, role, 0, 1, 3, 1, rng.randint(0, 50), rng.randint(1, 10), rng.randint(1, 10))
                    for ident, role in (("R", "robotron"), ("S", "robotron"), ("E", "empereur"), ("A", "antiquaire")))
    arenas = rng.sample(ids, min(len(ids), rng.randint(1, 3)))
    fleet_list = []
    for ident in ("R", "S", "E", "A"):
        for n in range(rng.randint(1, 3)):
            vc, vt = rng.randint(1, 30), rng.choice((0, 0, rng.randint(1, 3)))
            fleet_list.append(Fleet(f"F{ident}{n}", ident, rng.choice(arenas) if rng.random() < 0.8
                                    else rng.choice(ids), vc, vt, rng.randint(0, vc)))
    return Snapshot(f"robotrons-{seed}", 3, "v3", PROFILE, 30, players, tuple(worlds), tuple(fleet_list))


def fuzz_orders(rng, state):
    """Ordres de tous les joueurs, tirés ensemble pour rester le plus souvent dans la base.

    La base `trajet-ordinaire/1` n'admet par orbite qu'un tir ou un échange entre deux flottes,
    sans fuite de la cible ni flotte vidée (limites communes à toutes les classes). Une fois sur
    dix, un monde reçoit des tirs sans ces précautions, pour recetter la parité de ces refus.

    Biais assumé : le filtre `b.vc + b.vt > 3 * (a.vc + a.vt) + 2` ne garde, neuf fois sur dix,
    que des cibles plus de trois fois plus grosses que le tireur, qui survivent au tir. Ce
    générateur recette la parité avec la base, pas la fréquence des refus : sans ce filtre,
    58 % à 72 % des lots contenant un tir accepté d'un Robotron lèvent à la résolution
    (surtout `combat_flotte_detruite_hors_tranche`), à l'identique dans la base
    (docs/archives/robotron.md, recette de R1).
    """
    worlds = {w.id: w for w in state.worlds}
    orders, engaged = {p.id: [] for p in state.players}, set()
    count = Counter()

    def new(ident, action, subject, target=None, amount=None):
        count[ident] += 1
        orders[ident].append(Order(f"{ident.lower()}-{count[ident]}", ident, action, subject, target, amount))

    live = [f for f in state.fleets if f.vc + f.vt]
    for w in sorted({f.world for f in live}):
        here = [f for f in live if f.world == w]
        pairs = [(a, b) for a in here for b in here if a.owner != b.owner]
        if not pairs or rng.random() < 0.3:
            continue
        careless = rng.random() < 0.1
        if not careless:
            pairs = [(a, b) for a, b in pairs if b.vc + b.vt > 3 * (a.vc + a.vt) + 2]
            if not pairs:
                continue
        for shooter, target in rng.sample(pairs, 3 if careless and len(pairs) >= 3 else 1):
            new(shooter.owner, rng.choice((FIRE, FIRE, CFIRE)), shooter.id, target.id)
            engaged |= {shooter.id, target.id}
            if rng.random() < 0.4 and (careless or shooter.vc + shooter.vt > 3 * (target.vc + target.vt) + 2):
                new(target.owner, rng.choice((FIRE, CFIRE)), target.id, shooter.id)
    for f in live:
        if f.id in engaged:
            continue
        mates = [g for g in live if g.world == f.world and g.owner == f.owner and g.id != f.id
                 and g.id not in engaged]
        roll = rng.random()
        if roll < 0.3:
            new(f.owner, Action.MOVE, f.id, rng.choice(worlds[f.world].links))
        elif mates and roll < 0.45 and f.vc:
            new(f.owner, Action.TRANSFER_VC, f.id, rng.choice(mates).id, rng.randint(1, f.vc))
    for w in state.worlds:
        if w.owner is None:
            continue
        if w.population > 1 and rng.random() < 0.3:
            new(w.owner, Action.EMIGRATE, w.id, rng.choice(w.links), rng.randint(1, w.population - 1))
        docked = [f for f in state.fleets if f.owner == w.owner and f.world == w.id]
        if docked and w.industries and rng.random() < 0.3:
            new(w.owner, Action.BUILD_VC, w.id, rng.choice(docked).id, rng.randint(1, 3))
    return {ident: tuple(items) for ident, items in orders.items()}


def submit_with_retry(app, ident, orders, turn):
    account = "compte-" + ident.lower()
    first = app.submit(account, turn, orders)
    if first.receipt is not None:
        return orders
    flagged = {i for d in first.review.diagnostics if d.severity == "erreur" for i in d.orders}
    kept = tuple(o for o in orders if o.id not in flagged)
    return kept if kept and app.submit(account, turn, kept).receipt is not None else ()


def outcome(state, orders, seed):
    def draw(key, bound):
        return random.Random(repr((seed, key))).randrange(bound)
    try:
        return finish(*orders, state=state, draw=draw), None
    except (UnsupportedScenario, InvalidTurn) as error:
        return None, f"{type(error).__name__}:{error}"


class MultiTurnFuzzTests(unittest.TestCase):
    """Deux tours avec ordres déposés par `GameTurns.submit`, puis deux tours sans ordre.

    Un lot accepté ne lève à la résolution que si la base (`trajet-ordinaire/1`, Robotrons
    joués en Empereurs) refuse le même lot gelé avec le même code ; un tour sans ordre ne
    lève jamais. Sur chaque tour résolu, tout sauf les scores des Robotrons et leur trace
    interne est identique à la base, et le motif vaut deux fois les VC et VT détruits.
    """

    def test_turns_with_orders_then_without(self):
        rng = random.Random(20261213)
        stats = Counter()
        for seed in range(250):
            state = fuzz_state(rng, seed)
            for step in range(4):
                batch = ()
                if step < 2:
                    app, drawn = open_game(state), fuzz_orders(rng, state)
                    batch = tuple(o for p in state.players
                                  for o in submit_with_retry(app, p.id, drawn[p.id], state.turn))
                result, refused = outcome(state, batch, seed)
                base, base_refused = outcome(as_emperors(state), batch, seed)
                with self.subTest(seed=seed, turn=state.turn, refusal=refused):
                    self.assertEqual(refused, base_refused)
                    if step >= 2:
                        self.assertIsNone(refused)
                if refused is not None:
                    stats["limite_de_la_base_partagee"] += 1
                    break
                stats["tours_avec_ordres_resolus" if step < 2 else "tours_sans_ordre_resolus"] += 1
                stats["tirs_du_robotron"] += sum(o.player in ("R", "S") and o.action in (FIRE, CFIRE)
                                                 for o in batch)
                self.assertEqual((result.final, result.draws), (base.final, base.draws))
                self.assertEqual(tuple(e for e in result.events if e.kind != TRACE), base.events)
                for p in state.players:
                    if p.role != "robotron":
                        self.assertEqual(result.score(p.id), base.score(p.id))
                        continue
                    # Tirs isolés (NBL-D67), puis lot Q (NBL-D220) : part d'une perte commune (D11, NBL-D68) et
                    # VI ou VP détruits (NBL-D69), portés par les traces.
                    destroyed = sum(e.amount for e in base.events
                                    if e.kind in ("perte_vc_combat", "perte_vt_combat") and e.target is not None
                                    and next(f.owner for f in state.fleets if f.id == e.target) == p.id)
                    grouped = {e.subject: sum(x.amount for x in base.events if x.subject == e.subject
                                              and x.kind in ("perte_vc_combat", "perte_vt_combat")
                                              and x.target is None)
                               for e in base.events if e.kind == "tir_concentre"}
                    shares = sum(e.amount for e in result.events if e.kind == TRACE and e.player == p.id
                                 and e.target in grouped)
                    shields = sum(e.amount for e in result.events if e.kind == TRACE and e.player == p.id
                                  and e.target not in grouped and e.target not in {f.id for f in state.fleets})
                    for target, count in grouped.items():
                        self.assertLessEqual(sum(e.amount for e in result.events
                                                 if e.kind == TRACE and e.target == target), count)
                    stats["parts_de_perte_commune"] += shares
                    destroyed += shares + shields
                    self.assertEqual(motives(result, p.id), {MOTIVE: 2 * destroyed})
                    self.assertEqual(result.score(p.id).total, p.score + 2 * destroyed)
                    stats["points_du_robotron"] += 2 * destroyed
                stats["pertes_du_robotron_sans_point"] += sum(
                    e.amount for e in result.events if e.kind == "perte_vc_combat" and e.target is not None
                    and e.player in ("R", "S") and next(f.owner for f in state.fleets if f.id == e.target) != e.player
                    and next(f.owner for f in state.fleets if f.id == e.target) not in ("R", "S"))
                state = following(state, result, f"v{state.turn + 1}")
        self.assertGreater(stats["tours_sans_ordre_resolus"], 200, stats)
        self.assertGreater(stats["tours_avec_ordres_resolus"], 200, stats)
        for key in ("tirs_du_robotron", "points_du_robotron", "pertes_du_robotron_sans_point", "parts_de_perte_commune"):
            self.assertGreater(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
