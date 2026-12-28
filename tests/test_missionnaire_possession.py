"""Premier lot du Missionnaire : profil `missionnaire-possession/1`.

R02 § VI.4 p. 29 (5 points par tour par monde possédé), § VIII.1
pp. 46–47 (capture avant la mise au point), § IV.3.2–3 pp. 16–17
(ATT et DEF au plus 10) ; NBL-D45.
"""

from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import (
    EXPLORER_DISCOVERY_PROFILE, MISSIONARY_POSSESSION_PROFILE, ROUTE_PROFILE, Action, CombatPlayer, Fleet,
    FrozenOrders, InvalidTurn, Order, Snapshot, UnsupportedScenario, World, resolve_turn,
)
from nebula.knowledge import Knowledge, OwnFleet, TotalFleet, WorldIntel, project_report
from nebula.local_pilot import next_snapshot, provision_pilot
from nebula.publication import PublishedReport
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from galaxie_simple import generate_galaxy
from nebula.galaxy import GalaxySpec
from nebula.turns import GameTurns, Mode
from test_turns import H, REFEREE, TICK


def world(ident, links, owner=None, cap=10):
    population = 10 if owner else 0
    return World(ident, links, (1, 2), owner, population, cap, 3, 9, 0, 0)


# M et J sont Missionnaires, E est Empereur. N est neutre.
WORLDS = (
    world("M0", ("M1", "N"), "M"), world("M1", ("E0", "M0"), "M", cap=20),
    world("N", ("E0", "M0")), world("E0", ("M1", "N"), "E"),
)
PLAYERS = (CombatPlayer("M", "missionnaire", 0, 1, 3, 1, 40), CombatPlayer("J", "missionnaire", 0, 1, 3, 1),
           CombatPlayer("E", "empereur", 0, 1, 3, 1, 7))
STATE = Snapshot(
    "missionnaires", 4, "m4", MISSIONARY_POSSESSION_PROFILE, 12, PLAYERS, WORLDS,
    (Fleet("FM", "M", "M0", 2, 0, 0), Fleet("FJ", "J", "N", 1, 0, 0), Fleet("FE", "E", "E0", 2, 0, 0)),
)
M_TO_N = Order("m-emigre", "M", Action.EMIGRATE, "M0", "N", 3)
E_TO_N = Order("e-emigre", "E", Action.EMIGRATE, "E0", "N", 3)
E_TO_M1 = Order("e-chez-m", "E", Action.EMIGRATE, "E0", "M1", 2)


def fixed_draw(key, bound):
    return 0


def finish(*orders, state=STATE):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), fixed_draw)


def owner(result, ident):
    return next(w.owner for w in result.final.worlds if w.id == ident)


def motives(result, player):
    return dict(result.score(player).motives)


def following(state, result, revision):
    return replace(state, turn=state.turn + 1, revision=revision, worlds=result.final.worlds,
                   fleets=result.final.fleets,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players))


class MissionaryPossessionTurnTests(unittest.TestCase):
    def test_five_points_per_owned_world_at_the_end_of_the_turn(self):
        result = finish()
        self.assertEqual(motives(result, "M"), {"mondes_possedes": 10})
        self.assertEqual(result.score("M").total, 50)
        # J ne possède aucun monde : le motif est publié à zéro.
        self.assertEqual(motives(result, "J"), {"mondes_possedes": 0})
        # Aucun motif de conversion : la population n'a pas de convertis ici.
        for player in ("M", "J"):
            self.assertFalse({"convertis", "mondes_convertis", "martyrs"} & set(motives(result, player)))

    def test_points_are_scored_again_every_turn(self):
        first = finish()
        second = finish(state=following(STATE, first, "m5"))
        third = finish(state=following(following(STATE, first, "m5"), second, "m6"))
        self.assertEqual([r.score("M").total for r in (first, second, third)], [50, 60, 70])

    def test_d45_world_captured_by_emigration_scores_on_the_capture_turn(self):
        result = finish(M_TO_N)
        self.assertEqual(owner(result, "N"), "M")
        self.assertEqual(motives(result, "M"), {"mondes_possedes": 15})
        nxt = finish(state=following(STATE, result, "m5"))
        self.assertEqual(motives(nxt, "M"), {"mondes_possedes": 15})

    def test_contested_emigration_leaves_the_world_neutral_and_unscored(self):
        result = finish(M_TO_N, E_TO_N)
        self.assertIsNone(owner(result, "N"))
        self.assertEqual(motives(result, "M"), {"mondes_possedes": 10})

    def test_foreign_arrivals_do_not_take_a_world_in_this_profile(self):
        # Sans capture ordinaire dans ce profil, un monde possédé ne se perd pas.
        result = finish(E_TO_M1)
        self.assertEqual(owner(result, "M1"), "M")
        self.assertEqual(motives(result, "M"), {"mondes_possedes": 10})

    def test_a_world_owned_by_another_player_is_not_counted(self):
        # D45 : seul le propriétaire de l'état final compte. Un monde passé à
        # un autre joueur ne rapporte plus rien au Missionnaire.
        lost = replace(STATE, worlds=tuple(replace(w, owner="E") if w.id == "M1" else w for w in WORLDS))
        self.assertEqual(motives(finish(state=lost), "M"), {"mondes_possedes": 5})

    def test_other_classes_are_scored_as_in_the_route_profile(self):
        base = finish(M_TO_N)
        emperors = replace(STATE, profile=ROUTE_PROFILE, players=tuple(
            replace(p, role="empereur") if p.role == "missionnaire" else p for p in PLAYERS))
        route = finish(M_TO_N, state=emperors)
        self.assertEqual(base.score("E"), route.score("E"))
        self.assertEqual((base.final, base.events, base.draws), (route.final, route.events, route.draws))

    def test_class_is_refused_outside_this_profile_and_others_are_refused_here(self):
        for profile in (ROUTE_PROFILE, EXPLORER_DISCOVERY_PROFILE):
            with self.subTest(profile=profile.slice), self.assertRaises(UnsupportedScenario) as raised:
                finish(state=replace(STATE, profile=profile))
            self.assertEqual(raised.exception.args[0], "classe_hors_tranche")
        for role in ("explorateur", "robotron", "pirate", "marchand"):
            with self.subTest(role=role), self.assertRaisesRegex(UnsupportedScenario, "classe_hors_tranche"):
                finish(state=replace(STATE, players=tuple(replace(p, role=role) if p.id == "J" else p
                                                          for p in PLAYERS)))

    def test_missionary_fire_is_outside_the_slice(self):
        # R02 § VI.4 : −1 point par vaisseau détruit, sauf en Jihad. Non raccordé.
        orbit = replace(STATE, fleets=(*STATE.fleets[:2], replace(STATE.fleets[2], world="M0")))
        for action in (Action.FIRE, Action.CONDITIONAL_FIRE):
            with self.subTest(action=action), self.assertRaisesRegex(UnsupportedScenario,
                                                                     "tir_du_missionnaire_hors_tranche"):
                finish(Order("m-tir", "M", action, "FM", "FE"), state=orbit)
        # Le tir d'un autre joueur sur le Missionnaire reste résolu, sans pénalité ni martyr.
        result = finish(Order("e-tir", "E", Action.FIRE, "FE", "FM"), state=orbit)
        self.assertEqual(motives(result, "M"), {"mondes_possedes": 10})
        self.assertEqual(result.score("M").total, 50)

    def test_war_fleets_that_would_convert_are_refused(self):
        # R02 § VI.4.2 : seuls les VC en guerre convertissent. Le profil n'en admet aucun.
        at_war = replace(STATE, fleets=(replace(STATE.fleets[0], peaceful=False), *STATE.fleets[1:]))
        with self.assertRaisesRegex(UnsupportedScenario, "flotte_neutre_ou_en_guerre"):
            finish(state=at_war)

    def test_missionary_combat_levels_follow_r02_maxima(self):
        # R02 § IV.3.2–3 pp. 16–17 : 10 en ATT et en DEF pour « les autres personnages ».
        for field in ("att", "defence"):
            with self.subTest(field=field):
                finish(state=replace(STATE, players=tuple(replace(p, **{field: 10}) if p.id == "M" else p
                                                          for p in PLAYERS)))
                with self.assertRaises(InvalidTurn):
                    finish(state=replace(STATE, players=tuple(replace(p, **{field: 11}) if p.id == "M" else p
                                                              for p in PLAYERS)))

    def test_private_report_labels_the_motive(self):
        from nebula._report_html import _report
        view = Knowledge(STATE.game, "M", 3, 3, (WorldIntel("M0", 3, ("M1", "N")), WorldIntel("M1", 3, ("E0", "M0")),
                                                 WorldIntel("N")), (OwnFleet("FM", "M0", 2, 0, 0),))
        report = PublishedReport._from_candidate(project_report(finish(M_TO_N), view))
        self.assertIn("Mondes possédés · +15", _report(report, lambda ident: "#" + ident))

    def test_replay_and_input_order_give_the_same_result(self):
        self.assertEqual(finish(M_TO_N, E_TO_M1), finish(E_TO_M1, M_TO_N))


class MissionaryDepositTests(unittest.TestCase):
    def test_deposit_refuses_a_missionary_fire_but_accepts_the_emperor(self):
        orbit = replace(STATE, fleets=(*STATE.fleets[:2], replace(STATE.fleets[2], world="M0")))
        m_view = Knowledge(STATE.game, "M", 3, 3, (WorldIntel("M0", 3, ("M1", "N")), WorldIntel("M1"),
                                                   WorldIntel("N")), (OwnFleet("FM", "M0", 2, 0, 0),))
        e_view = Knowledge(STATE.game, "E", 3, 3, (WorldIntel("M0", 3, ("M1", "N")), WorldIntel("M1"),
                                                   WorldIntel("N")), (OwnFleet("FE", "M0", 2, 0, 0),))
        j_view = Knowledge(STATE.game, "J", 3, 3, (WorldIntel("N", 3, ("E0", "M0")),), (OwnFleet("FJ", "N", 1, 0, 0),))
        reports = (PublishedReport(m_view, foreign_fleets=(TotalFleet("FE", "E", "M0", 2),)),
                   PublishedReport(e_view, foreign_fleets=(TotalFleet("FM", "M", "M0", 2),)),
                   PublishedReport(j_view))
        members = {"compte-m": "M", "compte-e": "E", "compte-j": "J"}
        app = GameTurns(members, reports, clock=lambda: H - TICK, mode=Mode.AUTOMATED)
        app.open(orbit, H)
        for action in (Action.FIRE, Action.CONDITIONAL_FIRE):
            with self.subTest(action=action):
                refused = app.submit("compte-m", 4, (Order("m-tir", "M", action, "FM", "FE"),))
                self.assertIsNone(refused.receipt)
                self.assertIn("tir_du_missionnaire_hors_tranche", {d.code for d in refused.review.diagnostics})
        # Le brouillon ne propose pas de tir au Missionnaire, mais le propose à l'Empereur.
        from nebula.drafts import choices
        fires = {Action.FIRE, Action.CONDITIONAL_FIRE}
        m_turn, e_turn = app.player_turn("compte-m"), app.player_turn("compte-e")
        self.assertEqual(m_turn.own_role, "missionnaire")
        m_options = choices(m_view, "M0", orbit.profile, foreign_fleets=reports[0].foreign_fleets,
                            own_role=m_turn.own_role)
        e_options = choices(e_view, "M0", orbit.profile, foreign_fleets=reports[1].foreign_fleets,
                            own_role=e_turn.own_role)
        self.assertFalse(fires & {o.action for o in m_options})
        self.assertEqual(fires & {o.action for o in e_options}, fires)
        self.assertIsNotNone(app.submit("compte-e", 4, (Order("e-tir", "E", Action.FIRE, "FE", "FM"),)).receipt)
        accepted = app.submit("compte-m", 4, (Order("m-va", "M", Action.MOVE, "FM", "N"),))
        self.assertIsNotNone(accepted.receipt, accepted.review.diagnostics)


def dossier():
    draft = generate_galaxy(GalaxySpec(18, 10, 50, 3), 99)
    roles = {"A": "missionnaire", "B": "empereur", "C": "missionnaire"}
    entries = tuple(ChosenEntry("compte-" + name.lower(), (EntryChoice(roles[name], name, value),), 0)
                    for name, value in zip(roles, (11, 12, 13)))
    settings = StartSettings("missionnaires", Resources(20, 20, 3, 9, 0), Resources(0, 0, 0, 0, 0),
                             initial_rad=1, fleet_vc=1)
    return freeze_start(draft, settings, entries, tuple(zip(roles, draft.starts)))


class MissionaryPilotTests(unittest.TestCase):
    def test_pilot_accepts_the_class_and_carries_scores_to_the_next_turn(self):
        start = dossier()
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "missionnaire.sqlite3"
            with self.assertRaisesRegex(UnsupportedScenario, "classe_hors_tranche"):
                provision_pilot(Path(folder) / "route.sqlite3", start, ROUTE_PROFILE, H, "r1",
                                clock=clock, referee=REFEREE)
            with provision_pilot(path, start, MISSIONARY_POSSESSION_PROFILE, H, "p1",
                                 clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                own = game.report("compte-a").score
                self.assertEqual(dict(own.motives), {"mondes_possedes": 5})
                self.assertNotIn("mondes_possedes", repr(asdict(game.report("compte-b"))))
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual({p.id: p.score for p in nxt.players}["A"], 5)
                game.open(nxt, H + timedelta(days=7))


def DurableGame_reopen(path, clock):
    from nebula.durable import DurableGame
    return DurableGame.reopen(path, clock=clock)


if __name__ == "__main__":
    unittest.main()
