"""Le Jihad : déclaration, bonus d'attaque, mondes corrompus et points (NBL-D59 à NBL-D66).

R02 § VI.4 p. 29 (points du Missionnaire, « Contre l'adversaire à qui il a déclaré le Jihad : 2 points par population
ou vaisseau ennemi ou industrie détruit »), § VI.4.1 p. 29 (ordre « J:j », +4 en ATT au-delà du maximum, mondes
corrompus, indication dans le CR, changement 5 tours après la déclaration, un seul Jihad à la fois), § VII.1.4 p. 39
(bombe), § VIII.1 pp. 46–47 (déclarations « immédiatement actives » ; « On augmente les compteurs (possession,
corruption de mondes) » à la mise au point), annexe « Liste des ordres ». NBL-D59 à NBL-D61 et NBL-D62 à NBL-D66.
"""

from collections import Counter
from dataclasses import replace
import random
import unittest

from nebula.ecrans.report_html import _MOTIVES
from nebula.partie.known_fleets import TotalFleet
from nebula.partie.projection import project_report
from nebula.partie.turn_records import Mode
from nebula.partie.turns import GameTurns
from nebula.regles.combat_turn import _ATTACK
from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.jihad_turn import (
    Jihad, JihadLedger, WorldRecord, check_jihad_ledger, is_corrupted, seed_jihad_ledger, settle_counters,
)
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.result import Event, Outcome, following_snapshot
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_missionnaire_conversion import motives, prior_view, seeded_draws, war
from tests.regles.test_missionnaire_martyrs import (
    STATE as M6_STATE, combat_state as m6_combat_state, finish as m6_finish, setup as m6_setup,
)


PROFILE = COMPLETE_PROFILE
M6 = COMPLETE_PROFILE
J = Action.DECLARE_JIHAD
FIRE, CFIRE, PFIRE = Action.FIRE, Action.CONDITIONAL_FIRE, Action.FIRE_PROTECTIONS
PENALTY, GAIN = "destructions_en_combat", "destructions_en_jihad"
STATE = replace(M6_STATE, profile=PROFILE, jihad=seed_jihad_ledger(M6_STATE.worlds))


def scene(*fleets, jihads=(), records=(), converts=(), state=STATE, players=None, **worlds):
    """Carte de `test_missionnaire_conversion` (E0, J0, K0, M0, N, P0) avec les règles de `test_missionnaire_jihad` ;
    M, J, K Missionnaires, E, P Empereurs, ATT et DEF 1.

    `jihads` : Jihad actifs ; `records` : compteurs de corruption qui remplacent ceux de l'amorce.
    """
    base = m6_setup(*fleets, converts=converts, state=state, **worlds)
    if players:
        base = avec(base, players=tuple(replace(p, **players[p.id]) if p.id in players else p
                                           for p in base.players))
    seeded = {r.world: r for r in seed_jihad_ledger(base.worlds).worlds}
    seeded.update({r.world: r for r in records})
    ledger = JihadLedger(tuple(sorted(jihads, key=lambda j: j.missionary)),
                         tuple(seeded[k] for k in sorted(seeded)))
    return replace(base, jihad=ledger)


def finish(*orders, state=STATE, draws=None):
    return m6_finish(*orders, state=state, draws=draws)


def following(state, result, revision):
    return following_snapshot(state, result, revision)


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
        reports.append(rapport(view, tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt)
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

    def test_labels(self):
        self.assertEqual(_MOTIVES[GAIN], "Destructions en Jihad")
        self.assertEqual(_MOTIVES[PENALTY], "Destructions en combat")


class DeclarationTests(unittest.TestCase):
    """« J:j » au poids 1, un seul Jihad, changement 5 tours après la déclaration (NBL-D62)."""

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


class AttackBonusTests(unittest.TestCase):
    """+4 en ATT contre la cible, quel que soit le niveau, au-delà du maximum (NBL-D63)."""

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
    """+2 par vaisseau détruit en Jihad, sans pénalité ; pénalité maintenue ailleurs (NBL-D64)."""

    def test_target_fleet_anywhere(self):
        state = scene(war("FM", "M", "N", 4), war("FE", "E", "N", 6), jihads=(Jihad("M", "E", 2),))
        result = finish(Order("m", "M", FIRE, "FM", "FE"), state=state)
        self.assertEqual((penalty(result, "M"), gain(result, "M")), (0, 6))
        self.assertEqual(result.score("M").total, 40 + 5 + 6)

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
    """Compteurs par monde et par joueur, augmentés à la mise au point (NBL-D65)."""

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
            (avec(good, worlds=good.worlds[1:]), "premier_proprietaire_manquant"),
            (avec(good, worlds=good.worlds + (WorldRecord("N", None),)), "compteurs_de_corruption_invalides"),
            (avec(good, worlds=good.worlds + (WorldRecord("N", "E", (("E", 0),)),)),
             "compteurs_de_corruption_invalides"),
            (avec(good, worlds=tuple(reversed(good.worlds))), "compteurs_de_corruption_non_tries"),
        )
        for ledger, code in bad:
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, code):
                    check_jihad_ledger(ledger, roles, worlds, last_turn=3)
                with self.assertRaisesRegex(InvalidTurn, code):
                    finish(state=replace(STATE, jihad=ledger))


class PublicationTests(unittest.TestCase):
    """Le Missionnaire voit son Jihad et les mondes corrompus qu'il voit ; personne d'autre (NBL-D65)."""

    def state(self, jihads=(Jihad("M", "E", 2),)):
        records = (WorldRecord("M0", "M", (("E", 5), ("M", 9))), WorldRecord("P0", "E", (("P", 3),)))
        return scene(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), records=records, jihads=jihads)

    def test_nothing_leaks_to_other_players(self):
        with_jihad, without = finish(state=self.state()), finish(state=self.state(jihads=()))
        for ident in ("E", "J", "K", "P"):
            with self.subTest(player=ident):
                a = project_report(with_jihad, prior_view(ident, self.state()))
                b = project_report(without, prior_view(ident, self.state(jihads=())))
                self.assertIsNone(a.jihad)
                self.assertEqual(a, b)
        self.assertIsNone(project_report(without, prior_view("M", self.state(jihads=()))).jihad)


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
    """`combat_state` de `test_missionnaire_martyrs` avec les règles de `test_missionnaire_jihad`, avec Jihad et
    compteurs de corruption tirés au hasard."""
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
    """Un tir en Jihad qui peut vider une flotte de la cible est admis au dépôt (NBL-D191) : la base le résout (P8,
    NBL-D163) et le dépôt l'accepte, sans levée à la résolution (NBL-D63)."""

    def test_large_enough_fleet_is_accepted(self):
        # Pire cas : DEF 1 inconnu, cargaison pleine (coefficient doublé) : 3 × 2 = 6 pertes au plus.
        state = scene(war("FM", "M", "E0", 4), war("FE", "E", "E0", 7), jihads=(Jihad("M", "E", 1),))
        fire = Order("m-tir", "M", FIRE, "FM", "FE")
        self.assertEqual(submit_codes(state, "M", (fire,)), set())
        result = finish(fire, state=state)
        self.assertEqual(lost(result, "FE"), {"perte_vc_combat": 3})
        self.assertEqual(gain(result, "M"), 6)
        # Six VC : refusés autrefois, acceptés désormais (NBL-D191).
        six = scene(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), jihads=(Jihad("M", "E", 1),))
        self.assertEqual(submit_codes(six, "M", (fire,)), set())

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
        # Plus aucun tir refusé au titre de la destruction complète (NBL-D191).
        self.assertEqual(stats["tirs_refuses_au_depot"], 0, stats)
        for key in ("tirs_du_missionnaire_acceptes", "points_du_jihad"):
            self.assertGreater(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
