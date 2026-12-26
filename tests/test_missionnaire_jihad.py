"""Septième lot du Missionnaire : profil `missionnaire-jihad/1`.

R02 § VI.4 p. 29 (points du Missionnaire, « Contre l'adversaire à qui il a
déclaré le Jihad : 2 points par population ou vaisseau ennemi ou industrie
détruit »), § VI.4.1 p. 29 (ordre « J:j », +4 en ATT au-delà du maximum,
mondes corrompus, indication dans le CR, changement 5 tours après la
déclaration, un seul Jihad à la fois), § VII.1.4 p. 39 (bombe), § VIII.1
pp. 46–47 (déclarations « immédiatement actives » ; « On augmente les compteurs
(possession, corruption de mondes) » à la mise au point), annexe « Liste des
ordres ». NBL-D59 à NBL-D61 et NBL-D62 à NBL-D66. Base `missionnaire-penalites/1`.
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
from nebula._combat_turn import _ATTACK
from nebula._jihad_turn import (
    Jihad, JihadLedger, WorldRecord, check_jihad_ledger, is_corrupted, jihad_fire_may_deplete, seed_jihad_ledger,
    settle_counters,
)
from nebula._report_html import _MOTIVES, render_page
from nebula.coloniser import (
    CATALOGUE, MISSIONARY_JIHAD_PROFILE, MISSIONARY_PENALTIES_PROFILE, Action, Event, Fleet, InvalidTurn,
    Order, Outcome, Profile, UnsupportedScenario, action_supported,
)
from nebula.galaxy import GalaxySpec, generate_galaxy
from nebula.knowledge import JihadIntel, TotalFleet, preview, project_report
from nebula.local_pilot import next_snapshot, provision_pilot
from nebula.publication import PublishedReport
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.turns import GameTurns, Mode
from test_missionnaire_conversion import (
    MISSIONARY_CODES, Draws, final, motives, prior_view, refusal_code, seeded_draws, war,
)
from test_missionnaire_deconversion import M5_CODES, PC, deconversion_orders
from test_missionnaire_emigration import M4_CODES
from test_missionnaire_martyrs import (
    STATE as M6_STATE, combat_state as m6_combat_state, enabled, finish as m6_finish, fire_orders,
    setup as m6_setup,
)
from test_missionnaire_possession import DurableGame_reopen
from test_turns import H, REFEREE, TICK
import parite_fuzz


PROFILE = MISSIONARY_JIHAD_PROFILE
M6 = MISSIONARY_PENALTIES_PROFILE
J = Action.DECLARE_JIHAD
FIRE, CFIRE, PFIRE = Action.FIRE, Action.CONDITIONAL_FIRE, Action.FIRE_PROTECTIONS
PENALTY, GAIN = "destructions_en_combat", "destructions_en_jihad"
STATE = replace(M6_STATE, profile=PROFILE, jihad=seed_jihad_ledger(M6_STATE.worlds))
# Refus propres au lot M7 : jamais levés à la résolution d'un lot accepté au dépôt.
M7_CODES = frozenset(("declarations_de_jihad_multiples", "jihad_reserve_au_missionnaire", "cible_de_jihad_invalide",
                      "jihad_deja_declare_a_cette_cible", "changement_de_jihad_trop_tot", "jihad_invalide",
                      "jihads_non_tries_ou_multiples", "compteurs_de_corruption_invalides",
                      "compteurs_de_corruption_non_tries", "premier_proprietaire_manquant", "registre_jihad_invalide",
                      "jihad_hors_tranche"))


def scene(*fleets, jihads=(), records=(), converts=(), state=STATE, players=None, **worlds):
    """Carte de M3 (E0, J0, K0, M0, N, P0) sous M7 ; M, J, K Missionnaires, E, P Empereurs, ATT et DEF 1.

    `jihads` : Jihad actifs ; `records` : compteurs de corruption qui remplacent ceux de l'amorce.
    """
    base = m6_setup(*fleets, converts=converts, state=state, **worlds)
    if players:
        base = replace(base, players=tuple(replace(p, **players[p.id]) if p.id in players else p
                                           for p in base.players))
    seeded = {r.world: r for r in seed_jihad_ledger(base.worlds).worlds}
    seeded.update({r.world: r for r in records})
    ledger = JihadLedger(tuple(sorted(jihads, key=lambda j: j.missionary)),
                         tuple(seeded[k] for k in sorted(seeded)))
    return replace(base, jihad=ledger)


def finish(*orders, state=STATE, draws=None):
    return m6_finish(*orders, state=state, draws=draws)


def following(state, result, revision):
    return replace(state, turn=state.turn + 1, revision=revision, worlds=result.final.worlds,
                   fleets=result.final.fleets, converts=result.converts, jihad=result.jihad,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players))


def met_view(ident, state, met=None):
    """Rapport publié du tour précédent, avec les rencontres (tous les autres joueurs par défaut)."""
    view = prior_view(ident, state)
    others = tuple(sorted(p.id for p in state.players if p.id != ident)) if met is None else tuple(sorted(met))
    return replace(view, encounters=others)


def open_game(state, met=None):
    """Partie ouverte au tour de l'instantané ; `met` : rencontres publiées par joueur."""
    reports = []
    for p in state.players:
        view = met_view(p.id, state, None if met is None else met.get(p.id, ()))
        seen = {w.id for w in view.worlds}
        reports.append(PublishedReport(view, tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt)
                                                   for f in state.fleets if f.owner != p.id and f.world in seen)))
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players}, reports,
                    clock=lambda: H - TICK, mode=Mode.AUTOMATED)
    app.open(state, H)
    return app


def submit_codes(state, player, orders, met=None):
    review = open_game(state, met).submit("compte-" + player.lower(), state.turn, orders).review
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


def declare(target, author="M", ident="m-j"):
    return Order(ident, author, J, author, target)


def gain(result, ident):
    return motives(result, ident).get(GAIN, 0)


def penalty(result, ident):
    return motives(result, ident).get(PENALTY, 0)


def lost(result, fleet):
    return {e.kind: e.amount for e in result.events if e.subject == fleet and e.kind.startswith("perte_")}


def refusal(state, *orders):
    try:
        finish(*orders, state=state)
    except (InvalidTurn, UnsupportedScenario) as error:
        return str(error)
    return None


class ProfileTests(unittest.TestCase):
    def test_profile_is_m6_plus_the_jihad(self):
        self.assertEqual(enabled(PROFILE), enabled(M6) | {"missionary_jihad_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(M6, a)} | {J})
        self.assertEqual((CATALOGUE[J].phase, CATALOGUE[J].historical, CATALOGUE[J].exclusive), ("1", "J:j", False))
        self.assertEqual(J.value, "declarer_jihad")
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n not in ("COMPLETE_PROFILE", "CRUEL_PROFILE")] + [Profile()]
        for profile in profiles:
            # Le lot C5 (`missionnaire-cargaison/1`, NBL-D130) reprend tout ce profil.
            if profile not in (PROFILE, engine.MISSIONARY_CARGO_PROFILE, engine.MISSIONARY_WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.missionary_jihad_supported(profile))
                    self.assertFalse(action_supported(profile, J))

    def test_the_jihad_is_refused_elsewhere(self):
        state = replace(m6_setup(), profile=M6)
        self.assertIn("ordre_hors_tranche", submit_codes(state, "M", (declare("E"),)))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            finish(declare("E"), state=state)
        # Un registre de Jihad hors de M7 est refusé ; M7 exige le sien.
        with self.assertRaisesRegex(UnsupportedScenario, "jihad_hors_tranche"):
            finish(state=replace(state, jihad=JihadLedger()))
        with self.assertRaisesRegex(InvalidTurn, "registre_jihad_invalide"):
            finish(state=replace(STATE, jihad=None))

    def test_labels(self):
        self.assertEqual(_MOTIVES[GAIN], "Destructions en Jihad")
        self.assertEqual(_MOTIVES[PENALTY], "Destructions en combat")


class DeclarationTests(unittest.TestCase):
    """NBL-D62 : « J:j » au poids 1, un seul Jihad, changement 5 tours après la déclaration."""

    def test_declaration_is_recorded_and_immediately_active(self):
        # 7 VC : au pire cas (DEF 1, cargaison pleine), 6 pertes au plus ; 6 VC seraient refusés au dépôt.
        state = scene(war("FM", "M", "E0", 4), war("FE", "E", "E0", 7))
        orders = (declare("E"), Order("m-tir", "M", FIRE, "FM", "FE"))
        self.assertEqual(submit_codes(state, "M", orders), set())
        result = finish(*orders, state=state)
        self.assertEqual(result.jihad.jihads, (Jihad("M", "E", 4),))
        self.assertIn(Outcome("m-j", "M", "1", True), result.outcomes)
        self.assertIn(Event("1", "declaration_jihad", "M", "M", "E"), result.events)
        # Actif dès ce tour : ATT 1 + 4 = 5 (CAtt 73), 4 × 73 / 100 = 2,92 → 3 VC détruits, +6 points.
        self.assertEqual(lost(result, "FE"), {"perte_vc_combat": 3})
        self.assertEqual((gain(result, "M"), penalty(result, "M")), (6, 0))
        self.assertEqual(result.score("M").total, 40 + 5 + 6)

    def test_replacement_after_five_turns_and_refusal_before(self):
        # Déclaré au tour 1 : changement admis à partir du tour 6, pas avant.
        for turn, expected in ((5, "changement_de_jihad_trop_tot"), (6, None), (9, None)):
            state = replace(scene(jihads=(Jihad("M", "E", 1),)), turn=turn, revision=f"v{turn}")
            with self.subTest(turn=turn):
                codes = submit_codes(state, "M", (declare("P"),))
                self.assertEqual(codes, set() if expected is None else {expected})
                self.assertEqual(refusal(state, declare("P")), expected)
                if expected is None:
                    result = finish(declare("P"), state=state)
                    # La nouvelle déclaration annule la précédente.
                    self.assertEqual(result.jihad.jihads, (Jihad("M", "P", turn),))

    def test_the_same_target_twice_is_refused(self):
        state = replace(scene(jihads=(Jihad("M", "E", 1),)), turn=7, revision="v7")
        self.assertEqual(submit_codes(state, "M", (declare("E"),)), {"jihad_deja_declare_a_cette_cible"})
        self.assertEqual(refusal(state, declare("E")), "jihad_deja_declare_a_cette_cible")

    def test_jihad_without_order_persists(self):
        state = scene(jihads=(Jihad("M", "E", 2), Jihad("J", "P", 3)))
        result = finish(state=state)
        self.assertEqual(result.jihad.jihads, state.jihad.jihads)

    def test_refusals_with_parity(self):
        state = scene()
        cases = (
            ((declare("M"),), "M", {"cible_de_jihad_non_autorisee"}, "cible_de_jihad_invalide"),
            ((declare("Z"),), "M", {"cible_de_jihad_non_autorisee"}, "cible_de_jihad_invalide"),
            ((declare("M", author="E", ident="e-j"),), "E", {"jihad_reserve_au_missionnaire"},
             "jihad_reserve_au_missionnaire"),
            ((declare("E"), declare("P", ident="m-j2")), "M", {"declarations_de_jihad_multiples"},
             "declarations_de_jihad_multiples"),
        )
        for orders, author, deposit, resolution in cases:
            with self.subTest(orders=orders):
                self.assertEqual(submit_codes(state, author, orders), deposit)
                self.assertEqual(refusal(state, *orders), resolution)

    def test_only_a_met_player_can_be_targeted(self):
        # M n'a rencontré que J : E reçoit le même refus qu'un pseudonyme inconnu ou le sien.
        state = scene()
        met = {"M": ("J",)}
        for target in ("E", "Z", "M"):
            with self.subTest(target=target):
                self.assertEqual(submit_codes(state, "M", (declare(target),), met), {"cible_de_jihad_non_autorisee"})
        self.assertEqual(submit_codes(state, "M", (declare("J"),), met), set())
        # Une autre Foi peut être visée.
        self.assertEqual(finish(declare("J"), state=state).jihad.jihads, (Jihad("M", "J", 4),))

    def test_preview_conditions(self):
        state = scene()
        result = preview(met_view("M", state), PROFILE, (declare("E"),))
        self.assertTrue(result.review.accepted)
        effect = (result.certain + result.conditional)[0]
        self.assertEqual(effect.conditions, ("jihad_actif_au_poids_1", "remplace_le_jihad_precedent"))


class AttackBonusTests(unittest.TestCase):
    """NBL-D63 : +4 en ATT contre la cible, quel que soit le niveau, au-delà du maximum."""

    def test_table_beyond_twelve(self):
        self.assertEqual(_ATTACK[13:], (157, 173))
        self.assertEqual(_ATTACK[1:], tuple(round(50 * 1.1 ** (n - 1)) for n in range(1, 15)))

    def test_att_ten_becomes_fourteen(self):
        att10 = {"M": {"att": 10}}
        fleets = (war("FM", "M", "E0", 4), war("FE", "E", "E0", 20))
        quiet = finish(Order("m", "M", FIRE, "FM", "FE"), state=scene(*fleets, players=att10))
        holy = finish(Order("m", "M", FIRE, "FM", "FE"), state=scene(*fleets, players=att10,
                                                                     jihads=(Jihad("M", "E", 2),)))
        # 4 × 118 = 4,72 → 5 ; 4 × 173 = 6,92 → 7.
        self.assertEqual(lost(quiet, "FE"), {"perte_vc_combat": 5})
        self.assertEqual(lost(holy, "FE"), {"perte_vc_combat": 7})
        self.assertEqual((penalty(quiet, "M"), gain(quiet, "M")), (-5, 0))
        self.assertEqual((penalty(holy, "M"), gain(holy, "M")), (0, 14))

    def test_no_bonus_against_another_player_or_for_the_target(self):
        fleets = (war("FM", "M", "E0", 4), war("FP", "P", "E0", 6), war("FE", "E", "E0", 6))
        state = scene(*fleets, jihads=(Jihad("M", "E", 2),))
        result = finish(Order("m", "M", FIRE, "FM", "FP"), Order("e", "E", FIRE, "FE", "FM"), state=state)
        # FP n'est pas à la cible : 2 VC détruits ; FE (cible) n'a pas de bonus contre FM : 3 VC.
        self.assertEqual(lost(result, "FP"), {"perte_vc_combat": 2})
        self.assertEqual(lost(result, "FM"), {"perte_vc_combat": 3})

    def test_conditional_fire(self):
        state = scene(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), jihads=(Jihad("M", "E", 2),))
        result = finish(Order("m", "M", CFIRE, "FM", "FE"), Order("e", "E", FIRE, "FE", "FM"), state=state)
        self.assertIn(Outcome("m", "M", "14", True), result.outcomes)
        self.assertEqual(lost(result, "FE"), {"perte_vc_combat": 3})
        self.assertEqual(gain(result, "M"), 6)

    def test_concentrated_fire_share(self):
        # FM (ATT 5 en Jihad, 292) et FP (150) sur FE : 4,42 → 5 VC détruits.
        # Parts 3,30 et 1,70 → 3 et 1, le reste à FP : Miria gagne 6 points (NBL-D60, NBL-D64).
        state = scene(war("FM", "M", "E0", 4), war("FP", "P", "E0", 3), war("FE", "E", "E0", 12),
                      jihads=(Jihad("M", "E", 2),))
        result = finish(Order("m", "M", FIRE, "FM", "FE"), Order("p", "P", FIRE, "FP", "FE"), state=state)
        self.assertIn(Event("14", "perte_vc_combat", "FE", "E", amount=5), result.events)
        self.assertEqual([e for e in result.events if e.kind == "destruction_en_jihad"],
                         [Event("14", "destruction_en_jihad", "FM", "M", "FE", 3)])
        self.assertEqual((gain(result, "M"), penalty(result, "M")), (6, 0))

    def test_protections_of_the_target(self):
        fleets = (war("FM", "M", "E0", 4),)
        quiet = finish(Order("m", "M", PFIRE, "FM"), state=scene(*fleets, E0={"vp": 6}))
        holy = finish(Order("m", "M", PFIRE, "FM"), state=scene(*fleets, E0={"vp": 6}, jihads=(Jihad("M", "E", 2),)))
        self.assertIn(Event("14", "perte_vp_combat", "E0", "E", "FM", 2), quiet.events)
        self.assertIn(Event("14", "perte_vp_combat", "E0", "E", "FM", 3), holy.events)
        self.assertEqual((penalty(quiet, "M"), gain(holy, "M"), penalty(holy, "M")), (-2, 6, 0))

    def test_no_bonus_on_a_corrupted_world_of_another_owner(self):
        # P0 appartient à P mais E l'a possédé 5 tours : protections sans bonus, points du Jihad.
        records = (WorldRecord("P0", "P", (("E", 5), ("P", 2))),)
        state = scene(war("FM", "M", "P0", 4), P0={"vp": 6}, records=records, jihads=(Jihad("M", "E", 2),))
        result = finish(Order("m", "M", PFIRE, "FM"), state=state)
        self.assertIn(Event("14", "perte_vp_combat", "P0", "P", "FM", 2), result.events)
        self.assertEqual((gain(result, "M"), penalty(result, "M")), (4, 0))


class PointsTests(unittest.TestCase):
    """NBL-D64 : +2 par vaisseau détruit en Jihad, sans pénalité ; pénalité maintenue ailleurs."""

    def test_penalty_kept_against_others(self):
        state = scene(war("FM", "M", "N", 4), war("FP", "P", "N", 6), jihads=(Jihad("M", "E", 2),))
        result = finish(Order("m", "M", FIRE, "FM", "FP"), state=state)
        self.assertEqual((penalty(result, "M"), gain(result, "M")), (-2, 0))
        self.assertEqual([e.kind for e in result.events if e.kind.startswith("destruction_")],
                         ["destruction_du_missionnaire"])

    def test_target_fleet_anywhere(self):
        state = scene(war("FM", "M", "N", 4), war("FE", "E", "N", 6), jihads=(Jihad("M", "E", 2),))
        result = finish(Order("m", "M", FIRE, "FM", "FE"), state=state)
        self.assertEqual((penalty(result, "M"), gain(result, "M")), (0, 6))
        self.assertEqual(result.score("M").total, 40 + 5 + 6)

    def test_third_party_fleet_on_a_corrupted_world(self):
        # FP (P) en orbite d'E0, monde d'E : « vaisseaux situés sur un monde ayant été corrompu ».
        state = scene(war("FM", "M", "E0", 4), war("FP", "P", "E0", 6), jihads=(Jihad("M", "E", 2),))
        result = finish(Order("m", "M", FIRE, "FM", "FP"), state=state)
        self.assertEqual(lost(result, "FP"), {"perte_vc_combat": 2})
        self.assertEqual((penalty(result, "M"), gain(result, "M")), (0, 4))

    def test_the_three_conditions_of_corruption(self):
        def on_n(record):
            state = scene(war("FM", "M", "N", 4), war("FP", "P", "N", 6), records=(record,) if record else (),
                          jihads=(Jihad("M", "E", 2),))
            result = finish(Order("m", "M", FIRE, "FM", "FP"), state=state)
            return gain(result, "M"), penalty(result, "M")
        # N est neutre : seul l'historique le corrompt.
        self.assertEqual(on_n(None), (0, -2))
        self.assertEqual(on_n(WorldRecord("N", "E")), (4, 0))  # premier propriétaire
        self.assertEqual(on_n(WorldRecord("N", "P", (("E", 5), ("P", 1)))), (4, 0))  # 5 tours cumulés
        self.assertEqual(on_n(WorldRecord("N", "P", (("E", 4), ("P", 9)))), (0, -2))  # 4 tours : non
        # Propriétaire actuel : J0 donné à E.
        state = scene(war("FM", "M", "J0", 4), war("FP", "P", "J0", 6), J0={"owner": "E"},
                      jihads=(Jihad("M", "E", 2),), records=(WorldRecord("J0", "J", (("J", 3),)),))
        self.assertEqual(gain(finish(Order("m", "M", FIRE, "FM", "FP"), state=state), "M"), 4)

    def test_is_corrupted_primitive(self):
        record = WorldRecord("W", "A", (("B", 5), ("C", 4)))
        self.assertTrue(is_corrupted(record, None, "A"))
        self.assertTrue(is_corrupted(record, None, "B"))
        self.assertFalse(is_corrupted(record, None, "C"))
        self.assertTrue(is_corrupted(record, "C", "C"))
        self.assertTrue(is_corrupted(None, "C", "C"))
        self.assertFalse(is_corrupted(None, None, "C"))
        self.assertFalse(is_corrupted(record, "A", None))

    def test_other_classes_are_unchanged(self):
        fleets = (war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), war("FP", "P", "E0", 6))
        orders = (Order("p", "P", FIRE, "FP", "FE"),)
        quiet = finish(*orders, state=scene(*fleets))
        holy = finish(*orders, state=scene(*fleets, jihads=(Jihad("M", "E", 2), Jihad("J", "P", 1))))
        self.assertEqual(quiet.scores, holy.scores)
        self.assertEqual(quiet.final, holy.final)


class CountersTests(unittest.TestCase):
    """NBL-D65 : compteurs par monde et par joueur, augmentés à la mise au point."""

    def test_seed_and_increment(self):
        self.assertEqual(STATE.jihad.worlds, tuple(WorldRecord(w, o) for w, o in
                                                   (("E0", "E"), ("J0", "J"), ("K0", "K"), ("M0", "M"), ("P0", "P"))))
        result = finish(state=STATE)
        self.assertEqual(result.jihad.worlds[0], WorldRecord("E0", "E", (("E", 1),)))
        nxt = finish(state=following(STATE, result, "v5"))
        self.assertEqual(nxt.jihad.worlds[0], WorldRecord("E0", "E", (("E", 2),)))

    def test_capture_records_the_first_owner(self):
        state = scene(N={"population": 0}, E0={"industries": 10})
        result = finish(Order("e", "E", Action.EMIGRATE, "E0", "N", 2), state=state)
        self.assertIn(Event("5", "capture_emigration", "N", "E"), result.events)
        self.assertIn(WorldRecord("N", "E", (("E", 1),)), result.jihad.worlds)

    def test_non_consecutive_possession(self):
        class W:
            def __init__(self, ident, owner):
                self.id, self.owner = ident, owner
        ledger = JihadLedger((), (WorldRecord("X", "A", (("A", 1),)),))
        for owner in ("B", "A", "B", "A", None, "A", "B"):
            ledger = settle_counters(ledger, (W("X", owner),), ())
        self.assertEqual(ledger.worlds, (WorldRecord("X", "A", (("A", 4), ("B", 3))),))
        self.assertTrue(is_corrupted(ledger.worlds[0], None, "A"))
        ledger = settle_counters(ledger, (W("X", "B"), W("Y", "C")), (Event("5", "capture_emigration", "Y", "D"),))
        self.assertEqual(ledger.worlds, (WorldRecord("X", "A", (("A", 4), ("B", 4))),
                                         WorldRecord("Y", "D", (("C", 1),))))
        self.assertTrue(is_corrupted(ledger.worlds[1], "C", "D"))

    def test_invalid_ledgers(self):
        roles = {p.id: p.role for p in STATE.players}
        worlds = {w.id: w for w in STATE.worlds}
        good = STATE.jihad
        check_jihad_ledger(replace(good, jihads=(Jihad("M", "E", 3),)), roles, worlds, last_turn=3)
        bad = (
            (replace(good, jihads=(Jihad("E", "M", 1),)), "jihad_invalide"),
            (replace(good, jihads=(Jihad("M", "M", 1),)), "jihad_invalide"),
            (replace(good, jihads=(Jihad("M", "E", 4),)), "jihad_invalide"),
            (replace(good, jihads=(Jihad("M", "E", 1), Jihad("M", "P", 2))), "jihads_non_tries_ou_multiples"),
            (replace(good, worlds=good.worlds[1:]), "premier_proprietaire_manquant"),
            (replace(good, worlds=good.worlds + (WorldRecord("N", None),)), "compteurs_de_corruption_invalides"),
            (replace(good, worlds=good.worlds + (WorldRecord("N", "E", (("E", 0),)),)),
             "compteurs_de_corruption_invalides"),
            (replace(good, worlds=tuple(reversed(good.worlds))), "compteurs_de_corruption_non_tries"),
        )
        for ledger, code in bad:
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, code):
                    check_jihad_ledger(ledger, roles, worlds, last_turn=3)
                with self.assertRaisesRegex(InvalidTurn, code):
                    finish(state=replace(STATE, jihad=ledger))


class PublicationTests(unittest.TestCase):
    """NBL-D65 : le Missionnaire voit son Jihad et les mondes corrompus qu'il voit ; personne d'autre."""

    def state(self, jihads=(Jihad("M", "E", 2),)):
        records = (WorldRecord("M0", "M", (("E", 5), ("M", 9))), WorldRecord("P0", "E", (("P", 3),)))
        return scene(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), records=records, jihads=jihads)

    def test_missionary_report(self):
        state = self.state()
        result = finish(state=state)
        report = project_report(result, prior_view("M", state))
        # E0 (propriétaire actuel) et M0 (5 tours d'E) sont vus ; P0 (premier propriétaire E) ne l'est pas.
        self.assertEqual(report.jihad, JihadIntel("E", 2, 7, ("E0", "M0")))
        published = PublishedReport._from_candidate(report)
        self.assertEqual(published.jihad, report.jihad)
        page = render_page(published, next(w for w in published.knowledge.worlds if w.id == "M0"),
                           previous=None, route="/rapport")
        self.assertIn("<h2>Monde M0</h2><p><strong>Monde corrompu par E</strong> · Jihad</p>", page)
        self.assertIn("Déclaré à E au tour 02 · changement possible à partir du tour 07", page)
        other = render_page(published, next(w for w in published.knowledge.worlds if w.id == "J0"),
                            previous=None, route="/rapport") if any(
            w.id == "J0" for w in published.knowledge.worlds) else ""
        self.assertNotIn("corrompu", other)

    def test_nothing_leaks_to_other_players(self):
        with_jihad, without = finish(state=self.state()), finish(state=self.state(jihads=()))
        for ident in ("E", "J", "K", "P"):
            with self.subTest(player=ident):
                a = project_report(with_jihad, prior_view(ident, self.state()))
                b = project_report(without, prior_view(ident, self.state(jihads=())))
                self.assertIsNone(a.jihad)
                self.assertEqual(a, b)
        self.assertIsNone(project_report(without, prior_view("M", self.state(jihads=()))).jihad)

    def test_internal_traces_are_not_published(self):
        state = self.state()
        result = finish(Order("m", "M", FIRE, "FM", "FE"), state=state)
        self.assertTrue(any(e.kind == "destruction_en_jihad" for e in result.events))
        for ident in ("E", "M", "P"):
            report = project_report(result, prior_view(ident, state))
            self.assertNotIn("destruction_en_jihad", repr(report))
            self.assertNotIn("declaration_jihad", repr(report))
            if ident != "M":
                self.assertNotIn(GAIN, repr(report))


class ReplayTests(unittest.TestCase):
    def test_replay_and_input_order(self):
        state = scene(war("FM", "M", "E0", 40), war("FJ", "J", "E0", 3), war("FP", "P", "E0", 5),
                      war("FE", "E", "E0", 60), war("FK", "K", "P0", 4), P0={"vp": 2},
                      jihads=(Jihad("J", "E", 1),))
        orders = (declare("E"), Order("m", "M", FIRE, "FM", "FE"), Order("j", "J", FIRE, "FJ", "FE"),
                  Order("p", "P", FIRE, "FP", "FE"), Order("k", "K", PFIRE, "FK"),
                  Order("e", "E", CFIRE, "FE", "FM"), declare("P", author="K", ident="k-j"))
        first = finish(*orders, state=state, draws=seeded_draws(7))
        self.assertEqual(first, finish(*orders, state=state, draws=seeded_draws(7)))
        self.assertEqual(first, finish(*reversed(orders), state=state, draws=seeded_draws(7)))
        self.assertEqual(first, finish(*orders[3:], *orders[:3], state=state, draws=seeded_draws(7)))
        self.assertEqual(first.jihad.jihads, (Jihad("J", "E", 1), Jihad("K", "P", 4), Jihad("M", "E", 4)))
        # K vise P et tire sur les protections de P0 le tour même : +4 ATT, sans pénalité.
        self.assertEqual((gain(first, "K"), penalty(first, "K")), (4, 0))


def jihad_state(rng, seed, profile=PROFILE):
    """`combat_state` de M6 sous M7, avec Jihad et compteurs de corruption tirés au hasard."""
    state = m6_combat_state(rng, seed)
    ids = [p.id for p in state.players]
    roles = {p.id: p.role for p in state.players}
    jihads = tuple(Jihad(m, rng.choice([i for i in ids if i != m]), rng.randint(1, state.turn - 1))
                   for m in sorted(ids) if roles[m] == "missionnaire" and rng.random() < 0.6)
    records = []
    for w in state.worlds:
        first = w.owner if w.owner is not None else (rng.choice(ids) if rng.random() < 0.4 else None)
        counts = {i: rng.randint(1, 7) for i in ids if rng.random() < 0.3}
        if w.owner is not None and rng.random() < 0.5:
            counts[w.owner] = counts.get(w.owner, 0) + 1
        if first is not None or counts:
            records.append(WorldRecord(w.id, first, tuple(sorted(counts.items()))))
    return replace(state, profile=profile, jihad=JihadLedger(jihads, tuple(records)))


def jihad_orders(rng, state, ident):
    roles = {p.id: p.role for p in state.players}
    if roles[ident] != "missionnaire" and rng.random() < 0.9:
        return ()
    if rng.random() < 0.4:
        return ()
    target = rng.choice([p.id for p in state.players] + ["Z"])
    orders = [Order(f"{ident.lower()}-j0", ident, J, ident, target)]
    if rng.random() < 0.05:
        orders.append(Order(f"{ident.lower()}-j1", ident, J, ident, rng.choice([p.id for p in state.players])))
    return tuple(orders)


def outcome(state, orders, seed):
    try:
        return finish(*orders, state=state, draws=seeded_draws(seed)), None
    except (UnsupportedScenario, InvalidTurn) as error:
        return None, f"{type(error).__name__}:{error}"


def submit_with_retry(app, ident, orders, turn):
    account = "compte-" + ident.lower()
    first = app.submit(account, turn, orders)
    if first.receipt is not None:
        return orders, set()
    flagged = {i for d in first.review.diagnostics if d.severity == "erreur" for i in d.orders}
    codes = {d.code for d in first.review.diagnostics if d.severity == "erreur"}
    kept = tuple(o for o in orders if o.id not in flagged)
    return (kept if kept and app.submit(account, turn, kept).receipt is not None else ()), codes


def _without_concentrated(review):
    return tuple(d for d in review.diagnostics if d.code != "tirs_concentres_protections_hors_tranche")


class EqualityWithM6Tests(unittest.TestCase):
    """Sans Jihad (ni ordre ni registre) : mêmes dépôts, même résultat que M6, hors du registre."""

    def test_same_deposits_and_results(self):
        rng = random.Random(20261220)
        compared = Counter()
        for seed in range(70):
            m7 = replace(jihad_state(rng, seed), jihad=None)
            m7 = replace(m7, jihad=seed_jihad_ledger(m7.worlds))
            m6 = replace(m7, profile=M6, jihad=None)
            app6, app7 = open_game(m6), open_game(m7)
            batch = []
            for p in m7.players:
                orders = deconversion_orders(rng, m7, p.id)
                orders += fire_orders(rng, m7, p.id, tuple(orders))
                account = "compte-" + p.id.lower()
                r6, r7 = app6.submit(account, 4, orders), app7.submit(account, 4, orders)
                # Lot G (NBL-D192) : M7, profil de la chaîne du Jihad, admet deux tirs de l'auteur sur les mêmes
                # protections, que M6 refuse encore ; le reste du dépôt est identique.
                self.assertEqual(_without_concentrated(r6.review), _without_concentrated(r7.review))
                if r7.receipt is not None and r6.receipt is not None:
                    batch.extend(orders)
            compared["tirs"] += sum(o.action in (FIRE, CFIRE, PFIRE) for o in batch)
            expected, expected_refusal = outcome(m6, tuple(batch), seed)
            actual, refusal_ = outcome(m7, tuple(batch), seed)
            with self.subTest(seed=seed):
                self.assertEqual(refusal_, expected_refusal)
                if refusal_ is None:
                    self.assertEqual(replace(actual, profile=M6, jihad=None), expected)
                    compared["resolus"] += 1
        self.assertGreater(compared["resolus"], 30, compared)
        self.assertGreater(compared["tirs"], 15, compared)


class ThreeTurnFuzzTests(unittest.TestCase):
    """Aucun refus imputable à M7 pour un lot accepté, ni au tour avec ordres, ni aux deux suivants sans ordre."""

    def test_three_turns_the_last_two_without_orders(self):
        rng = random.Random(20261221)
        stats = Counter()
        own_codes = M7_CODES | M5_CODES | M4_CODES | MISSIONARY_CODES
        for seed in range(300):
            state = jihad_state(rng, seed)
            if rng.random() < 0.5:
                # Tour 9 : les Jihad déclarés aux tours 1 à 8 peuvent changer ou non (NBL-D62).
                state = replace(state, turn=9, revision="v9", jihad=replace(state.jihad, jihads=tuple(
                    replace(j, declared=rng.randint(1, 8)) for j in state.jihad.jihads)))
            app = open_game(state)
            batch = []
            for p in state.players:
                orders = tuple(o for o in deconversion_orders(rng, state, p.id)
                               if o.action in (Action.SET_WAR, Action.SET_PEACE, Action.PROBE_VC, PC))
                orders += jihad_orders(rng, state, p.id) + fire_orders(rng, state, p.id, orders)
                kept, codes = submit_with_retry(app, p.id, orders, state.turn)
                stats["refus_m7_au_depot"] += len(codes & M7_CODES | codes & {"cible_de_jihad_non_autorisee"})
                batch.extend(kept)
            batch = tuple(batch)
            stats["declarations_acceptees"] += sum(o.action is J for o in batch)
            stats["changements_acceptes"] += sum(o.action is J and any(j.missionary == o.player
                                                                       for j in state.jihad.jihads) for o in batch)
            result, refused = outcome(state, batch, seed)
            with self.subTest(seed=seed, turn=state.turn, refusal=refused):
                if refused is not None:
                    # Limite de la base (combat, blocage), jamais un code de M3 à M7 : M6 refuse le
                    # même lot sans les déclarations, sur le même instantané sans registre. Le dépôt
                    # refuse le tir en Jihad qui pourrait vider seul une flotte de la cible (NBL-D63) ;
                    # reste le tir concentré de plusieurs joueurs, limite de la base partagée avec M6.
                    self.assertNotIn(refusal_code(refused), own_codes)
                    _, m6_refusal = outcome(replace(state, profile=M6, jihad=None),
                                            tuple(o for o in batch if o.action is not J), seed)
                    if m6_refusal == refused:
                        stats["tour_avec_ordres_meme_refus_que_m6"] += 1
                    else:
                        self.assertIn(refusal_code(refused), ("combat_flotte_detruite_hors_tranche",
                                                              "fuite_flotte_detruite_hors_tranche"))
                        shooters = Counter()
                        for target in {o.target for o in batch if o.action in (FIRE, CFIRE)}:
                            shooters[target] = len({o.player for o in batch
                                                    if o.action in (FIRE, CFIRE) and o.target == target})
                        self.assertGreater(max(shooters.values()), 1)
                        stats["tour_avec_ordres_tir_concentre_de_plusieurs_joueurs"] += 1
            if refused is not None:
                continue
            stats["tour_avec_ordres_resolus"] += 1
            stats["points_du_jihad"] += sum(gain(result, p.id) for p in state.players)
            stats["destructions_en_jihad"] += sum(e.amount for e in result.events if e.kind == "destruction_en_jihad")
            stats["destructions_sur_monde_corrompu"] += sum(
                1 for e in result.events if e.kind == "destruction_en_jihad"
                and dict((j.missionary, j.target) for j in result.jihad.jihads)[e.player]
                != next((f.owner for f in state.fleets if f.id == e.target),
                        next((w.owner for w in state.worlds if w.id == e.target), None)))
            for p in state.players:
                self.assertEqual(gain(result, p.id),
                                 2 * sum(e.amount for e in result.events
                                         if e.kind == "destruction_en_jihad" and e.player == p.id))
            current = state
            for turn in (state.turn + 1, state.turn + 2):
                current = following(current, result, f"v{turn}")
                result, refused = outcome(current, (), seed)
                with self.subTest(seed=seed, turn=turn, refusal=refused):
                    self.assertIsNone(refused)
                if refused is not None:
                    break
                stats[f"tour_{turn - state.turn + 1}_sans_ordre_resolus"] += 1
        self.assertGreater(stats["tour_avec_ordres_resolus"], 200, stats)
        self.assertEqual(stats["tour_3_sans_ordre_resolus"], stats["tour_avec_ordres_resolus"], stats)
        for key in ("declarations_acceptees", "changements_acceptes", "refus_m7_au_depot", "points_du_jihad",
                    "destructions_sur_monde_corrompu"):
            self.assertGreater(stats[key], 0, (key, stats))


OVERKILL = "tir_en_jihad_destruction_complete_hors_tranche"


def overkill_orders(rng, state, ident):
    """Ordres tirés au hasard pour la garde du dépôt (NBL-D63) : tirs de M sur E ou P, ripostes, fuites.

    Aucun tir concentré de deux joueurs sur une même flotte : c'est la limite de la base que
    M6 partage (le dépôt d'un joueur ignore les tirs des autres).
    """
    here = [f for f in state.fleets if f.vc + f.vt]
    own = [f for f in here if f.owner == ident]
    orders = []
    if ident == "M":
        if rng.random() < 0.15:
            orders.append(Order("m-j", "M", J, "M", rng.choice(("E", "P"))))
        for f in own:
            targets = [g for g in here if g.world == f.world and g.owner == "E"
                       or g.world == f.world and g.owner == "P" and rng.random() < 0.3]
            if targets and rng.random() < 0.8:
                orders.append(Order(f"m-{f.id}", "M", rng.choice((FIRE, FIRE, CFIRE)), f.id, rng.choice(targets).id))
        return tuple(orders)
    worlds = {w.id: w for w in state.worlds}
    for f in own:
        enemies = [g for g in here if g.world == f.world and g.owner == "M"]
        roll = rng.random()
        if enemies and roll < 0.2:
            orders.append(Order(f"{ident.lower()}-{f.id}", ident, rng.choice((FIRE, CFIRE)), f.id,
                                rng.choice(enemies).id))
        elif ident == "E" and roll < 0.45:
            # La fuite (R02 § VII.1.6) divise la défense par deux : jamais pire que de rester.
            orders.append(Order(f"e-{f.id}", "E", Action.MOVE, f.id, rng.choice(worlds[f.world].links)))
    return tuple(orders)


class JihadOverkillTests(unittest.TestCase):
    """NBL-D63 : un tir en Jihad qui peut vider une flotte de la cible était refusé au dépôt ; depuis le lot G
    (NBL-D191), la base le résout (P8, NBL-D163) et le dépôt l'accepte, sans levée à la résolution."""

    def test_reviewer_scenario_is_refused_at_deposit(self):
        # Miria (M, Missionnaire) : 4 VC, ATT 1, Jihad contre E depuis le tour 1. E : 3 VC, DEF 1, sur E0.
        state = scene(war("FM", "M", "E0", 4), war("FE", "E", "E0", 3), jihads=(Jihad("M", "E", 1),))
        fire = Order("m-tir", "M", FIRE, "FM", "FE")
        # Sans la garde, la résolution lèverait : 4 × 73 / 100 = 2,92 → 3 VC, toute la flotte FE.
        with parite_fuzz.before_p8(state.profile):
            self.assertEqual(refusal(state, fire), "combat_flotte_detruite_hors_tranche")
        # Lot P8 (NBL-D163) : la base vide désormais FE, 2 points par VC détruit (D63).
        self.assertEqual(lost(finish(fire, state=state), "FE"), {"perte_vc_combat": 3})
        self.assertEqual(gain(finish(fire, state=state), "M"), 6)
        # M6 la laisse en vie (4 × 50 / 100 = 2 VC) : c'est bien le +4 qui la vide.
        self.assertEqual(lost(finish(fire, state=replace(state, profile=M6, jihad=None)), "FE"),
                         {"perte_vc_combat": 2})
        # Lot G (NBL-D191) : au tour 4, direct comme conditionnel, le tir est accepté et la chaîne passe.
        self.assertEqual(submit_codes(state, "M", (fire,)), set())
        self.assertEqual(submit_codes(state, "M", (Order("m-tir", "M", CFIRE, "FM", "FE"),)), set())
        current = state
        for turn in range(4):
            result = finish(*((fire,) if turn == 0 else ()), state=current)
            current = following(current, result, f"v{current.turn + 1}")
        # Déclaration du même lot, sans Jihad au registre : accepté aussi ; sans Jihad du tout, M6 inchangé.
        fresh = scene(war("FM", "M", "E0", 4), war("FE", "E", "E0", 3))
        self.assertEqual(submit_codes(fresh, "M", (declare("E"), fire)), set())
        self.assertEqual(lost(finish(declare("E"), fire, state=fresh), "FE"), {"perte_vc_combat": 3})
        self.assertEqual(submit_codes(fresh, "M", (fire,)), set())
        # Une flotte d'un autre joueur que la cible n'a pas de +4 : pas de refus propre à M7.
        other = scene(war("FM", "M", "E0", 4), war("FP", "P", "E0", 3), jihads=(Jihad("M", "E", 1),))
        self.assertEqual(submit_codes(other, "M", (Order("m-tir", "M", FIRE, "FM", "FP"),)), set())

    def test_large_enough_fleet_is_accepted(self):
        # Pire cas : DEF 1 inconnu, cargaison pleine (coefficient doublé) : 3 × 2 = 6 pertes au plus.
        state = scene(war("FM", "M", "E0", 4), war("FE", "E", "E0", 7), jihads=(Jihad("M", "E", 1),))
        fire = Order("m-tir", "M", FIRE, "FM", "FE")
        self.assertEqual(submit_codes(state, "M", (fire,)), set())
        result = finish(fire, state=state)
        self.assertEqual(lost(result, "FE"), {"perte_vc_combat": 3})
        self.assertEqual(gain(result, "M"), 6)
        # Six VC : refusés avant le lot G ; acceptés depuis (NBL-D191).
        six = scene(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), jihads=(Jihad("M", "E", 1),))
        self.assertEqual(submit_codes(six, "M", (fire,)), set())

    def test_own_fleets_firing_together_are_summed(self):
        # Deux flottes de M de 2 VC : seule, chacune touche 2 (pire cas 4 < 6) ; ensemble 2,92 → 3 (6).
        state = scene(war("FM", "M", "E0", 2), war("FN", "M", "E0", 2), war("FE", "E", "E0", 6),
                      jihads=(Jihad("M", "E", 1),))
        one = Order("m-1", "M", FIRE, "FM", "FE")
        both = (one, Order("m-2", "M", FIRE, "FN", "FE"))
        self.assertEqual(submit_codes(state, "M", (one,)), set())
        self.assertEqual(submit_codes(state, "M", both), set())  # Lot G (NBL-D191) : plus de refus.
        self.assertEqual(lost(finish(*both, state=state), "FE"), {"perte_vc_combat": 3})

    def test_worst_case_formula(self):
        self.assertTrue(jihad_fire_may_deplete(((4, 0),), 1, 3, None))
        self.assertTrue(jihad_fire_may_deplete(((4, 0),), 1, 6, None))
        self.assertFalse(jihad_fire_may_deplete(((4, 0),), 1, 7, None))
        # DEF 12 publié (CDef 31) : le coefficient des VT (70) reste le pire, 3 × 0,7 × 2 = 4,2 → 5 < 6.
        self.assertFalse(jihad_fire_may_deplete(((4, 0),), 1, 6, 12))
        # ATT 10 + 4 = 14 (CAtt 173), VT à 30 : (4 × 173 + 2 × 30) / 100 = 7,52 → 8, pire cas 16.
        self.assertTrue(jihad_fire_may_deplete(((4, 2),), 10, 16, None))
        self.assertFalse(jihad_fire_may_deplete(((4, 2),), 10, 17, None))

    def test_multi_turn_fuzz_no_refusal_at_resolution(self):
        """Deux tours avec ordres puis deux sans ordre : aucun lot accepté ne lève à la résolution,
        sauf une limite de la base que M6 lève aussi, sur le même lot sans déclaration."""
        rng = random.Random(20261223)
        stats = Counter()
        for seed in range(150):
            fleets = [war("FM", "M", "E0", rng.randint(1, 8)), war("FE", "E", "E0", rng.randint(1, 14)),
                      war("FF", "E", "E0", rng.randint(1, 14), rng.randint(0, 2)),
                      war("FP", "P", "E0", rng.randint(1, 10))]
            if rng.random() < 0.5:
                fleets.append(war("FN", "M", "E0", rng.randint(1, 4), rng.randint(0, 2)))
            jihads = (Jihad("M", "E", rng.randint(1, 3)),) if rng.random() < 0.8 else ()
            state = scene(*fleets, jihads=jihads, players={"M": {"att": rng.randint(1, 10)},
                                                           "E": {"defence": rng.randint(1, 6)}})
            for step in range(4):
                batch = []
                if step < 2:
                    app = open_game(state)
                    for ident in ("M", "E", "P"):
                        kept, codes = submit_with_retry(app, ident, overkill_orders(rng, state, ident), state.turn)
                        stats["tirs_refuses_au_depot"] += OVERKILL in codes
                        batch.extend(kept)
                batch = tuple(batch)
                stats["tirs_du_missionnaire_acceptes"] += sum(o.player == "M" and o.action in (FIRE, CFIRE)
                                                              for o in batch)
                result, refused = outcome(state, batch, seed)
                with self.subTest(seed=seed, turn=state.turn, refusal=refused):
                    if refused is not None:
                        _, m6_refusal = outcome(replace(state, profile=M6, jihad=None),
                                                tuple(o for o in batch if o.action is not J), seed)
                        self.assertEqual(refused, m6_refusal)
                        self.assertTrue(batch)
                if refused is not None:
                    stats["limite_de_la_base_partagee_avec_m6"] += 1
                    break
                stats["tours_avec_ordres_resolus" if step < 2 else "tours_sans_ordre_resolus"] += 1
                stats["points_du_jihad"] += gain(result, "M")
                state = following(state, result, f"v{state.turn + 1}")
        self.assertGreater(stats["tours_sans_ordre_resolus"], 150, stats)
        # Lot G (NBL-D191) : plus aucun tir refusé au titre de la destruction complète.
        self.assertEqual(stats["tirs_refuses_au_depot"], 0, stats)
        for key in ("tirs_du_missionnaire_acceptes", "points_du_jihad"):
            self.assertGreater(stats[key], 0, (key, stats))


class FireSiteTests(unittest.TestCase):
    """NBL-D64 : le monde du tir est porté par chaque destruction, jamais deviné depuis l'identifiant visé."""

    def test_fleet_named_like_a_world(self):
        # E0 appartient à E (corrompu) ; N est un monde neutre. Une flotte de P nommée « N »
        # en orbite d'E0 rapporte, comme « FX », 2 × 2 points en Jihad, sans pénalité D59.
        for name in ("FX", "N"):
            with self.subTest(name=name):
                state = scene(war("FM", "M", "E0", 4), war(name, "P", "E0", 6), jihads=(Jihad("M", "E", 1),))
                result = finish(Order("m-tir", "M", FIRE, "FM", name), state=state)
                self.assertEqual(lost(result, name), {"perte_vc_combat": 2})
                self.assertEqual((gain(result, "M"), penalty(result, "M")), (4, 0))
                self.assertIn(Event("14", "destruction_en_jihad", "FM", "M", name, 2), result.events)


class ReportSignatureTests(unittest.TestCase):
    """NBL-D65 : le champ `jihad` précède l'inventaire des rapports à trésors (Python 3.9, sans `kw_only`)."""

    def test_positional_inventory_is_refused(self):
        from nebula.publication import PublishedTreasureReport
        view = met_view("M", STATE)
        intel = JihadIntel("E", 2, 7)
        # L'ancien appel positionnel place l'inventaire dans `jihad` : refusé, jamais publié.
        with self.assertRaisesRegex(ValueError, "jihad_publie"):
            PublishedTreasureReport(view, (), (), (), None, None, (), ())
        with self.assertRaisesRegex(ValueError, "jihad_publie_hors_profil"):
            PublishedTreasureReport(view, jihad=intel)
        self.assertEqual(PublishedReport(view, jihad=intel).jihad, intel)


class DurableTests(unittest.TestCase):
    def test_checkpoint_round_trip_and_next_turn(self):
        # 7 VC : au pire cas (DEF 1, cargaison pleine), 6 pertes au plus ; 6 VC seraient refusés au dépôt.
        state = scene(war("FM", "M", "E0", 4), war("FE", "E", "E0", 7))
        app = open_game(state)
        now = [H - TICK]
        app._clock = lambda: now[0]
        self.assertIsNotNone(app.submit("compte-m", 4, (declare("E"), Order("m-tir", "M", FIRE, "FM", "FE"))).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, Draws(arrondi_conversion=3))
        result = app._publication._resolved[4].result
        self.assertEqual(gain(result, "M"), 6)
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(restored._publication._resolved[4].result.jihad.jihads, (Jihad("M", "E", 4),))
        self.assertEqual(restored.report("compte-m", 4).jihad, JihadIntel("E", 4, 9, ("E0",)))
        self.assertIsNone(restored.report("compte-e", 4).jihad)
        nxt = following(state, result, "v5")
        restored.open(nxt, H + timedelta(days=7))
        # Un registre différent du résultat est refusé à l'ouverture.
        other, _ = _checkpoint.restore(payload, lambda: H)
        with self.assertRaisesRegex(Exception, "registre_jihad_different_du_resultat"):
            other.open(replace(nxt, jihad=state.jihad), H + timedelta(days=7))


class PilotTests(unittest.TestCase):
    """Pilote durable : rencontre en trois tours, Jihad et tir au quatrième, refus au cinquième."""

    def test_pilot_meeting_then_jihad(self):
        draft = generate_galaxy(GalaxySpec(6, 6, 12, 2), 0)
        roles = {"A": "missionnaire", "B": "empereur"}
        entries = tuple(ChosenEntry("compte-" + n.lower(), (EntryChoice(roles[n], n, v),), 0)
                        for n, v in zip(roles, (11, 12)))
        settings = StartSettings("jihad", Resources(20, 20, 3, 9, 0), Resources(0, 0, 0, 0, 0),
                                 initial_rad=1, fleet_vc=1)
        start = freeze_start(draft, settings, entries, (("A", "3"), ("B", "9")))
        steps = {"A": ("1", "2", "4"), "B": ("7", "5", "4")}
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
            path = Path(folder) / "jihad.sqlite3"
            with provision_pilot(path, start, PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                # Avant la rencontre, B n'est pas une cible autorisée.
                early = game.submit("compte-a", 1, (Order("a-j", "A", J, "A", "B"),))
                self.assertIsNone(early.receipt)
                self.assertEqual({d.code for d in early.review.diagnostics}, {"cible_de_jihad_non_autorisee"})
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
                self.assertEqual(nxt.jihad.jihads, ())
                self.assertEqual(dict(next(r for r in nxt.jihad.worlds if r.world == "3").possession), {"A": 3})
                play(game, 4, {"compte-a": (Order("a-j", "A", J, "A", "B"), Order("a-tir", "A", FIRE, "3-1", "9-1"))})
            with DurableGame_reopen(path, clock) as game:
                game.publish(4)
                own = game.report("compte-a")
                self.assertIn((GAIN, 2), own.score.motives)
                self.assertNotIn(PENALTY, dict(own.score.motives))
                self.assertEqual((own.jihad.target, own.jihad.declared, own.jihad.change_from), ("B", 4, 9))
                self.assertIsNone(game.report("compte-b").jihad)
                self.assertNotIn(GAIN, repr(game.report("compte-b")))
                nxt = reopen(game, 5)
                self.assertEqual(nxt.jihad.jihads, (Jihad("A", "B", 4),))
                again = game.submit("compte-a", 5, (Order("a-j5", "A", J, "A", "B"),))
                self.assertEqual({d.code for d in again.review.diagnostics}, {"jihad_deja_declare_a_cette_cible"})


if __name__ == "__main__":
    unittest.main()
