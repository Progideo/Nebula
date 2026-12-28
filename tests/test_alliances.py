"""R02 § VII.3.1 p. 42 : déclarations « A : j » et « E : j » du profil `alliances/1` et leurs effets (NBL-D170 à D178).

Effets raccordés : embuscade (p. 42 et § VII.1.5 p. 40), blocage industriel (§ IV.7 p. 22), capture d'un monde
(§ VII.4 p. 44), tirs conditionnels (§ VII.1.3 p. 39) et piratage (§ VI.2.2 p. 28).
"""

from dataclasses import replace
import unittest

from nebula import coloniser as engine
from nebula.coloniser import (
    ALLIANCES_PROFILE, ALLIANCE_DECLARATIONS, Action, Event, Fleet, InvalidTurn, MP_LOAD_REPORT_PROFILE, Order,
    action_supported, alliances_supported, declaration_conflicts, mp_load_report_supported,
)
from nebula.knowledge import project_report
from test_ali_intelligence_turn import STATE as ALI_STATE, resolve, seeds
from test_radar_projection import change
from test_research_turn import record


KNOWN = {"A": ("B", "C"), "B": ("A", "C"), "C": ("A", "B")}
# P (A) – N (B) – H (C). Toutes les flottes en paix au départ.
STATE = replace(ALI_STATE, game="alliances-r02", profile=ALLIANCES_PROFILE, treasures=(), alliance_grants=())
ALLY_AB = Order("allie-A-B", "A", Action.DECLARE_ALLY, "A", "B")
ENEMY_AB = Order("ennemi-A-B", "A", Action.DECLARE_ENEMY, "A", "B")


def run(state, *orders):
    return resolve(state, orders, seeds(state, KNOWN))


def fleets(state, *fleets):
    return replace(state, fleets=fleets)


class DeclarationTests(unittest.TestCase):
    def test_profile_chain_and_matrix(self):
        self.assertTrue(alliances_supported(ALLIANCES_PROFILE))
        self.assertTrue(mp_load_report_supported(ALLIANCES_PROFILE))
        self.assertFalse(alliances_supported(MP_LOAD_REPORT_PROFILE))
        for action in ALLIANCE_DECLARATIONS:
            self.assertTrue(action_supported(ALLIANCES_PROFILE, action))
            self.assertFalse(action_supported(MP_LOAD_REPORT_PROFILE, action))

    def test_declaration_is_directional_immediate_and_persistent_until_e(self):
        result = run(STATE, ALLY_AB)
        self.assertEqual(result.alliance_grants, (("A", "B"),))
        self.assertTrue(record(result.outcomes, ALLY_AB.id).applied)
        self.assertEqual(record(result.outcomes, ALLY_AB.id).phase, "1")
        self.assertIn(Event("1", "declarer_allie", "B", "A"), result.events)
        # Rien ne change sans ordre ; « E : j » l'annule.
        kept = replace(STATE, alliance_grants=(("A", "B"),))
        self.assertEqual(run(kept).alliance_grants, (("A", "B"),))
        revoked = run(kept, ENEMY_AB)
        self.assertEqual(revoked.alliance_grants, ())
        self.assertIn(Event("1", "declarer_ennemi", "B", "A"), revoked.events)

    def test_unknown_self_or_unnamed_target_is_refused_without_effect(self):
        for target in ("A", "Z"):
            order = replace(ALLY_AB, target=target)
            result = run(STATE, order)
            self.assertEqual(result.alliance_grants, ())
            self.assertEqual(record(result.outcomes, order.id).reason, "destinataire_non_autorise")
        unnamed = resolve(STATE, (ALLY_AB,), seeds(STATE, {}))
        self.assertEqual(unnamed.alliance_grants, ())

    def test_contradictory_declarations_are_refused_before_freezing(self):
        self.assertEqual(declaration_conflicts((ALLY_AB, ENEMY_AB)), ((ALLY_AB.id, ENEMY_AB.id),))
        self.assertEqual(declaration_conflicts((ALLY_AB, replace(ALLY_AB, id="pi", action=Action.DECLARE_PLUNDERER))),
                         ())
        with self.assertRaisesRegex(InvalidTurn, "declarations_contradictoires"):
            run(STATE, ALLY_AB, ENEMY_AB)

    def test_snapshot_register_is_required_in_profile_and_absent_elsewhere(self):
        with self.assertRaisesRegex(InvalidTurn, "declarations_allies_invalides"):
            run(replace(STATE, alliance_grants=None))
        with self.assertRaisesRegex(InvalidTurn, "declarations_allies_invalides"):
            run(replace(STATE, alliance_grants=(("A", "A"),)))
        with self.assertRaisesRegex(InvalidTurn, "declarations_allies_invalides"):
            run(replace(STATE, profile=MP_LOAD_REPORT_PROFILE, alliance_grants=()))
        old = replace(STATE, profile=MP_LOAD_REPORT_PROFILE, alliance_grants=None)
        self.assertIsNone(run(old).alliance_grants)

    def test_only_the_author_sees_his_declaration(self):
        result = run(STATE, ALLY_AB)
        for source in seeds(STATE, KNOWN):
            view = project_report(result, source.knowledge, prior_names=source.known_names)
            ids = {o.id for o in view.orders}
            self.assertEqual(ALLY_AB.id in ids, source.knowledge.player == "A")
            self.assertFalse(any("allie" in getattr(e, "kind", "") for e in getattr(view, "events", ())))


class EffectTests(unittest.TestCase):
    def test_capture_an_allys_world_is_not_taken_and_allies_count_as_a_camp(self):
        # A seul en guerre sur N (monde de B sans protections) : A prend N, sauf s'il a déclaré B allié.
        state = fleets(STATE, Fleet("FA", "A", "N", 5, 0, 0, peaceful=False), Fleet("FB", "B", "P", 1, 0, 0))
        self.assertEqual(record(run(state).final.worlds, "N").owner, "A")
        allied = run(state, ALLY_AB)
        self.assertEqual(record(allied.phase("capture").worlds, "N").owner, "B")
        # L'alliance de B envers A ne protège pas N.
        reverse = run(state, Order("allie-B-A", "B", Action.DECLARE_ALLY, "B", "A"))
        self.assertEqual(record(reverse.final.worlds, "N").owner, "A")
        # Deux camps en guerre, même alliés entre eux : personne n'est seul, N devient neutre (§ VII.4 p. 44).
        both = fleets(STATE, Fleet("FA", "A", "N", 5, 0, 0, peaceful=False),
                      Fleet("FC", "C", "N", 5, 0, 0, peaceful=False))
        mutual = run(replace(both, alliance_grants=(("A", "C"), ("C", "A"))))
        self.assertIsNone(record(mutual.phase("capture").worlds, "N").owner)

    def test_piracy_spares_the_pirates_allies_but_they_count_against_him(self):
        players = tuple(replace(p, role="pirate") if p.id == "A" else p for p in STATE.players)
        state = fleets(replace(STATE, players=players), Fleet("FA", "A", "N", 30, 0, 0, peaceful=False),
                       Fleet("FB", "B", "N", 2, 0, 0, peaceful=False), Fleet("FC", "C", "N", 2, 0, 0, peaceful=False))
        state = change(state, "N", vi=0, vp=0)
        plain = run(state)
        self.assertEqual({record(plain.final.fleets, f).owner for f in ("FB", "FC")}, {"A"})
        allied = run(state, ALLY_AB)
        self.assertEqual(record(allied.final.fleets, "FB").owner, "B")
        self.assertEqual(record(allied.final.fleets, "FC").owner, "A")
        # 30 VC contre 2 + 9 (FB en guerre compte) : 30 < 33, aucun piratage.
        strong = fleets(state, Fleet("FA", "A", "N", 30, 0, 0, peaceful=False),
                        Fleet("FB", "B", "N", 9, 0, 0, peaceful=False), Fleet("FC", "C", "N", 2, 0, 0, peaceful=False))
        counted = run(strong, ALLY_AB)
        self.assertEqual(record(counted.final.fleets, "FC").owner, "C")

    def test_blockade_ignores_a_player_who_declared_the_owner_ally(self):
        state = fleets(STATE, Fleet("FA", "A", "N", 15, 0, 0, peaceful=False))
        state = change(state, "N", industries=10, population=20, mp=20)
        blocked = run(state)
        self.assertTrue(any(e.kind == "blocage_industriel" and e.subject == "N" for e in blocked.events))
        allied = run(replace(state, alliance_grants=(("A", "B"),)))
        self.assertFalse(any(e.kind == "blocage_industriel" for e in allied.events))
        # L'alliance de B envers A ne lève pas le blocage de A.
        reverse = run(replace(state, alliance_grants=(("B", "A"),)))
        self.assertTrue(any(e.kind == "blocage_industriel" and e.subject == "N" for e in reverse.events))

    def test_ambush_spares_a_player_declared_ally(self):
        # FB de B traverse N... ici FC de C va de H à P par N, où A attend en guerre.
        state = fleets(STATE, Fleet("FA", "A", "N", 8, 0, 0, peaceful=False), Fleet("FC", "C", "H", 4, 0, 0))
        route = engine.RouteOrder("trajet-C", "C", Action.ROUTE, "FC", path=("N", "P"))
        ambushed = run(state, route)
        self.assertTrue(any(e.kind == "embuscade" for e in ambushed.events))
        free = run(replace(state, alliance_grants=(("A", "C"),)), route)
        self.assertFalse(any(e.kind == "embuscade" for e in free.events))
        self.assertEqual(record(free.final.fleets, "FC").world, "P")

    def test_conditional_fire_protects_the_shooters_allies(self):
        state = fleets(STATE, Fleet("FA", "A", "N", 6, 0, 0, peaceful=False),
                       Fleet("FB", "B", "N", 6, 0, 0, peaceful=False), Fleet("FC", "C", "N", 6, 0, 0, peaceful=False))
        aggression = Order("tir-C", "C", Action.FIRE, "FC", "FB")
        guard = Order("garde-A", "A", Action.CONDITIONAL_FIRE, "FA", "FC")
        idle = run(state, aggression, guard)
        self.assertFalse(any(e.subject == "FA" and e.kind == "tir_flotte" for e in idle.events))
        self.assertEqual(record(idle.final.fleets, "FC").vc, 6)
        allied = run(replace(state, alliance_grants=(("A", "B"),)), aggression, guard)
        self.assertLess(record(allied.final.fleets, "FC").vc, 6)


class FuzzTests(unittest.TestCase):
    """NBL-D70 (NBL-D177) : aucun lot accepté n'ajoute de levée propre au lot « Alliances », ni à son tour ni pendant
    trois tours sans ordre. Échantillon de la suite ; mesures plus larges dans `docs/archives/alliances.md`."""

    def test_no_accepted_lot_raises_because_of_alliances(self):
        from alliances_fuzz import run as fuzz
        for pirates in (False, True):
            stats, _inherited, own = fuzz(40, pirates=pirates)
            self.assertEqual(own, {}, pirates)
            for key in ("lots_acceptes", "declarations", "effets_possibles"):
                self.assertGreater(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
