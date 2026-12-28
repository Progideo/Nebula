"""Les points perdus par le Missionnaire au combat, et ses martyrs (NBL-D59 à NBL-D61).

R02 § VI.4 p. 29 (« Il perd un point par vaisseau, population ou par industrie qu'il détruit en combat sauf s'il a
déclaré le Jihad à cet adversaire » ; « 2 points par martyr », « Un martyr est une population convertie tuée par un
autre joueur »), § VII.1.1 p. 36 (cibles des tirs ; tir sélectif des VP sur convertis ou non-convertis), § VII.1.2
pp. 36–38 (résolution d'un tir), § VII.1.3 p. 38 (tirs conditionnels), § VIII.1 pp. 46–47 (poids 14, résolution des
combats). NBL-D11, NBL-D45 à NBL-D54, NBL-D56 à NBL-D61.
"""

from collections import Counter
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import random
import unittest

from nebula.creation.first_turn import provision_pilot
from nebula.creation.galaxy import GalaxySpec
from nebula.creation.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.ecrans.report_html import _MOTIVES
from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.partie.known_fleets import TotalFleet
from nebula.partie.next_turn import next_snapshot
from nebula.partie.projection import project_report
from nebula.partie.turn_records import Mode
from nebula.partie.turns import GameTurns
from nebula.regles.combat_turn import attack_power, split_grouped_loss
from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from nebula.regles.result import Event, Outcome
from nebula.regles.state import Converts, Fleet
from tests.aides.galaxie_simple import generate_galaxy
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, REFEREE, TICK
from tests.regles.test_missionnaire_conversion import (
    Draws, following, motives, open_game, prior_view, seeded_draws, setup as m3_setup, war,
)
from tests.regles.test_missionnaire_deconversion import (
    STATE as M5_STATE, deconversion_orders, deconversion_state, finish as m5_finish,
)
from tests.regles.test_missionnaire_possession import DurableGame_reopen


PROFILE = COMPLETE_PROFILE
M5 = COMPLETE_PROFILE
STATE = replace(M5_STATE, profile=PROFILE)
FIRE, CFIRE, PFIRE = Action.FIRE, Action.CONDITIONAL_FIRE, Action.FIRE_PROTECTIONS
PENALTY = "destructions_en_combat"


def setup(*fleets, converts=(), state=STATE, **worlds):
    """Carte de `test_missionnaire_conversion` (E0, J0, K0, M0, N, P0) avec les règles de `test_missionnaire_martyrs`.
    M, J, K Missionnaires ; E, P Empereurs.

    Tous les joueurs ont ATT 1 (CAtt 50) et DEF 1 (CDef 100) : un VC touche une
    demi-cible et chaque touche détruit un vaisseau sans cargaison.
    """
    return m3_setup(*fleets, converts=converts, state=state, **worlds)


def finish(*orders, state=STATE, draws=None):
    return m5_finish(*orders, state=state, draws=draws if draws is not None else Draws(arrondi_conversion=3))


def submit_codes(state, player, orders):
    review = open_game(state).submit("compte-" + player.lower(), 4, orders).review
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


def penalty(result, ident):
    return motives(result, ident).get(PENALTY, 0)


def traces(result):
    return [e for e in result.events if e.kind == "destruction_du_missionnaire"]


class ProfileTests(unittest.TestCase):

    def test_motive_label(self):
        self.assertEqual(_MOTIVES[PENALTY], "Destructions en combat")


class PenaltyTests(unittest.TestCase):
    """−1 point par vaisseau détruit par le Missionnaire, motif publié s'il n'est pas nul (NBL-D59)."""

    def scene(self, **worlds):
        # FM (4 VC de Miria, M) et FE (6 VC de Maxtor, E) en orbite d'E0, protégé par 2 VP.
        return setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), E0={"vp": 2, **worlds})

    def test_conditional_fire_triggered_or_not(self):
        state = self.scene()
        conditional = Order("m-cond", "M", CFIRE, "FM", "FE")
        aggression = Order("e-tir", "E", FIRE, "FE", "FM")
        self.assertEqual(submit_codes(state, "M", (conditional,)), set())
        quiet = finish(conditional, state=state)
        self.assertIn(Outcome("m-cond", "M", "14", False, "condition_non_remplie"), quiet.outcomes)
        self.assertNotIn(PENALTY, motives(quiet, "M"))
        self.assertEqual(traces(quiet), [])
        # E tire sur FM : la riposte part sur les forces d'avant les tirs (4 VC → 2 touches).
        triggered = finish(conditional, aggression, state=state)
        self.assertIn(Outcome("m-cond", "M", "14", True), triggered.outcomes)
        self.assertIn(Event("14", "perte_vc_combat", "FM", "M", "FE", 3), triggered.events)
        self.assertEqual(penalty(triggered, "M"), -2)
        # Les vaisseaux que le Missionnaire perd ne lui coûtent rien.
        self.assertEqual(triggered.score("M").total, quiet.score("M").total - 2)

    def test_cargo_lost_is_not_a_vessel(self):
        # FE : 2 VC, 4 VT, 4 MP (CAR 1, capacité 6). 2 touches × CD 4/3 → 3 vaisseaux, 1 MP perdue.
        state = setup(war("FM", "M", "E0", 4), Fleet("FE", "E", "E0", 2, 4, 4, False))
        result = finish(Order("m-tir", "M", FIRE, "FM", "FE"), state=state)
        lost = {e.kind: e.amount for e in result.events if e.subject == "FE" and e.kind.startswith("perte_")}
        self.assertEqual(lost, {"perte_vc_combat": 2, "perte_vt_combat": 1, "perte_mp_combat": 1})
        self.assertEqual(penalty(result, "M"), -3)

    def test_fire_on_another_missionary_costs_points_too(self):
        # Pas de Jihad dans ce profil : une autre Foi n'est pas une exception (M7).
        state = setup(war("FM", "M", "J0", 4), war("FJ", "J", "J0", 6))
        result = finish(Order("m-tir", "M", FIRE, "FM", "FJ"), Order("j-tir", "J", FIRE, "FJ", "FM"), state=state)
        self.assertEqual((penalty(result, "M"), penalty(result, "J")), (-2, -3))

    def test_other_classes_score_the_same(self):
        # Même flotte tirée par l'Empereur P au lieu du Missionnaire : P ne perd rien, E non plus.
        by_m = finish(Order("m-tir", "M", FIRE, "FM", "FE"), state=self.scene())
        by_p = finish(Order("p-tir", "P", FIRE, "FP", "FE"),
                      state=setup(war("FP", "P", "E0", 4), war("FE", "E", "E0", 6), E0={"vp": 2}))
        for ident in ("E", "J", "K", "P"):
            with self.subTest(player=ident):
                self.assertEqual(by_m.score(ident), by_p.score(ident))
        self.assertNotIn(PENALTY, motives(by_p, "P"))


class ConcentratedFireTests(unittest.TestCase):
    """Perte commune répartie au prorata des puissances exactes, plus forts restes (NBL-D60)."""

    def test_split_primitive(self):
        self.assertEqual(split_grouped_loss(4, (("FM", 200), ("FP", 150))), {"FM": 2, "FP": 2})
        self.assertEqual(split_grouped_loss(3, (("FJ", 100), ("FM", 200))), {"FJ": 1, "FM": 2})
        # Égalité des restes : ordre des identifiants de flotte.
        self.assertEqual(split_grouped_loss(1, (("FM", 50), ("FJ", 50))), {"FJ": 1, "FM": 0})
        self.assertEqual(split_grouped_loss(0, (("FM", 50), ("FJ", 50))), {"FJ": 0, "FM": 0})
        for count, powers in ((7, (("A", 50), ("B", 130), ("C", 30))), (40, (("A", 1), ("B", 999)))):
            self.assertEqual(sum(split_grouped_loss(count, powers).values()), count)
        for bad in ((-1, (("A", 1),)), (1, (("A", 0),)), (1, (("A", -1), ("B", 3)))):
            with self.assertRaises(ValueError):
                split_grouped_loss(*bad)
        players = {p.id: p for p in STATE.players}
        self.assertEqual(attack_power(Fleet("X", "M", "E0", 4, 2, 0), players["M"]), 4 * 50 + 2 * 30)


class MartyrsOutsideTheSliceTests(unittest.TestCase):
    """Aucun ordre de la base ne tue de population ; martyrs et tir sélectif hors tranche (NBL-D61)."""

    def test_combat_never_changes_a_population(self):
        # Tous les tirs de la base sur un monde converti : populations et convertis intacts au poids 14.
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), war("FP", "P", "E0", 6),
                      E0={"vp": 2}, converts=(Converts("E0", "J", 4),))
        result = finish(Order("m", "M", PFIRE, "FM"), Order("e", "E", FIRE, "FE", "FP"),
                        Order("p", "P", CFIRE, "FP", "FE"), state=state)
        self.assertEqual({w.id: w.population for w in result.phase("13").worlds},
                         {w.id: w.population for w in result.phase("14").worlds})
        self.assertFalse(any("martyr" in label for label, _ in result.score("J").motives))


class DepositTests(unittest.TestCase):

    def test_preview_of_a_missionary_fire(self):
        from nebula.partie.order_review.review import validate
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6))
        view = prior_view("M", state)
        result = validate(view, PROFILE, (Order("m", "M", FIRE, "FM", "FE"),),
                         foreign_fleets=(TotalFleet("FE", "E", "E0", 6),))
        self.assertTrue(result.accepted)


class VisibilityTests(unittest.TestCase):
    """Le motif n'est publié qu'au Missionnaire ; la trace interne n'est publiée à personne."""

    def test_reports(self):
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6))
        result = finish(Order("m-tir", "M", FIRE, "FM", "FE"), state=state)
        own = project_report(result, prior_view("M", state))
        self.assertIn((PENALTY, -2), own.score.motives)
        for ident in ("E", "J", "K", "M", "P"):
            report = project_report(result, prior_view(ident, state))
            with self.subTest(player=ident):
                self.assertNotIn("destruction_du_missionnaire", repr(report))
                if ident != "M":
                    self.assertNotIn(PENALTY, repr(report))


class ReplayTests(unittest.TestCase):
    def test_replay_and_input_order(self):
        state = setup(war("FM", "M", "E0", 8), war("FJ", "J", "E0", 3), war("FP", "P", "E0", 5),
                      war("FE", "E", "E0", 12), war("FK", "K", "E0", 4), E0={"vp": 2},
                      converts=(Converts("E0", "J", 3),))
        orders = (Order("m", "M", FIRE, "FM", "FE"), Order("j", "J", FIRE, "FJ", "FE"),
                  Order("p", "P", FIRE, "FP", "FE"), Order("k", "K", PFIRE, "FK"),
                  Order("e", "E", CFIRE, "FE", "FM"))
        first = finish(*orders, state=state, draws=seeded_draws(7))
        self.assertEqual(first, finish(*orders, state=state, draws=seeded_draws(7)))
        self.assertEqual(first, finish(*reversed(orders), state=state, draws=seeded_draws(7)))
        self.assertEqual(first, finish(*orders[2:], *orders[:2], state=state, draws=seeded_draws(7)))
        # 16 VC sur FE : 8 touches ; parts 4 / 1,5 / 2,5, le reste à égalité va à FJ (avant FP).
        self.assertEqual({p: penalty(first, p) for p in "MJKP"}, {"M": -4, "J": -2, "K": -2, "P": 0})


class EqualityWithM5Tests(unittest.TestCase):
    """Sans tir du Missionnaire (et sans mort de converti par un joueur) : mêmes dépôts, même résultat que M5."""

    def test_same_deposits_and_results(self):
        rng = random.Random(20261218)
        compared = Counter()
        for seed in range(120):
            m6 = combat_state(rng, seed)
            m5 = replace(m6, profile=M5)
            app5, app6 = open_game(m5), open_game(m6)
            batch = []
            for p in m6.players:
                orders = deconversion_orders(rng, m6, p.id)
                if p.role != "missionnaire":
                    orders += fire_orders(rng, m6, p.id, tuple(orders))
                account = "compte-" + p.id.lower()
                r5, r6 = app5.submit(account, 4, orders), app6.submit(account, 4, orders)
                self.assertEqual(r5.review, r6.review)
                if r6.receipt is not None:
                    batch.extend(orders)
            compared["tirs_d_empereurs"] += sum(o.action in (FIRE, CFIRE, PFIRE) for o in batch)
            expected, expected_refusal = outcome(m5, tuple(batch), seed)
            actual, refusal = outcome(m6, tuple(batch), seed)
            with self.subTest(seed=seed):
                self.assertEqual(refusal, expected_refusal)
                if refusal is None:
                    self.assertEqual(replace(actual, profile=M5), expected)
                    compared["resolus"] += 1
        self.assertGreater(compared["resolus"], 50, compared)
        self.assertGreater(compared["tirs_d_empereurs"], 25, compared)


def combat_state(rng, seed):
    """`deconversion_state` de `test_missionnaire_deconversion` avec les règles de `test_missionnaire_martyrs`, avec
    une ou deux arènes.

    Dans une arène, deux à quatre joueurs parmi M, J, E et P ont une flotte en
    orbite du même monde, souvent assez grosse pour survivre aux tirs (la base
    refuse la destruction complète d'une flotte en orbite).
    """
    state = deconversion_state(rng, seed)
    fleets = list(state.fleets)
    # Surtout des mondes sans industrie : un tir y change le blocage IV.7, limite de la base.
    quiet = [w.id for w in state.worlds if not w.industries] or [w.id for w in state.worlds]
    for n in range(rng.randint(1, 2)):
        site = rng.choice(quiet) if rng.random() < 0.8 else rng.choice(state.worlds).id
        for owner in rng.sample(("M", "J", "E", "P"), rng.randint(2, 4)):
            fleets.append(Fleet(f"A{n}{owner}", owner, site, rng.choice((1, 2, 4, 8, 20, 40)), rng.randint(0, 2), 0,
                                rng.random() < 0.3))
    return avec(state, profile=PROFILE, fleets=tuple(sorted(fleets, key=lambda f: f.id)))


def fire_orders(rng, state, ident, taken=()):
    """Tirs directs, conditionnels et sur protections des flottes de `ident`, sans ordre exclusif déjà pris."""
    worlds = {w.id: w for w in state.worlds}
    busy = {o.subject for o in taken if CATALOGUE[o.action].exclusive}
    orders = []
    for f in state.fleets:
        if f.owner != ident or not (f.vc + f.vt) or f.id in busy or rng.random() < 0.25:
            continue
        site = worlds[f.world]
        if site.owner and site.industries and rng.random() < 0.9:
            continue  # Un tir y change le plus souvent le relevé IV.7 : limite de la base, au tour.
        armed = sum(g.vc + g.vt for g in state.fleets if g.world == f.world and g.owner is not None)
        # La base refuse la destruction complète d'une flotte en orbite : cible le plus souvent
        # assez grosse pour survivre à tous les tirs possibles (deux pertes par vaisseau tireur au pire).
        targets = [g.id for g in state.fleets if g.world == f.world and g.owner not in (None, ident) and g.vc + g.vt
                   and (3 * (g.vc + g.vt) > 2 * armed or rng.random() < 0.02)]
        roll = rng.random()
        if (site.owner not in (None, ident) and not site.mining_capacity and (site.vi or site.vp)
                and not (site.vi and site.vp) and roll < 0.3):
            orders.append(Order(f"{ident.lower()}-f{len(orders)}", ident, PFIRE, f.id))
        elif targets:
            action = FIRE if roll < 0.75 else CFIRE
            orders.append(Order(f"{ident.lower()}-f{len(orders)}", ident, action, f.id, rng.choice(targets)))
    return tuple(orders)


def outcome(state, orders, seed):
    try:
        return finish(*orders, state=state, draws=seeded_draws(seed)), None
    except (UnsupportedScenario, InvalidTurn) as error:
        return None, f"{type(error).__name__}:{error}"


def submit_with_retry(app, ident, orders):
    account = "compte-" + ident.lower()
    if app.submit(account, 4, orders).receipt is not None:
        return orders
    flagged = {i for d in app.submit(account, 4, orders).review.diagnostics if d.severity == "erreur"
               for i in d.orders}
    kept = tuple(o for o in orders if o.id not in flagged)
    return kept if kept and app.submit(account, 4, kept).receipt is not None else ()


def seen_game(state):
    """Comme `deposit_game` de `test_missionnaire_emigration`, avec les flottes étrangères publiées (cibles de tir) et
    une horloge mobile."""
    reports = []
    for p in state.players:
        view = prior_view(p.id, state)
        seen = {w.id for w in view.worlds}
        reports.append(rapport(view, tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt)
                                                   for f in state.fleets if f.owner != p.id and f.world in seen)))
    now = [H - TICK]
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players}, reports,
                    clock=lambda: now[0], mode=Mode.AUTOMATED)
    app.open(state, H)
    return app, now


class DurableTests(unittest.TestCase):
    def test_checkpoint_round_trip_and_next_turn(self):
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 6), E0={"vp": 2})
        app, now = seen_game(state)
        self.assertIsNotNone(app.submit("compte-m", 4, (Order("m-tir", "M", FIRE, "FM", "FE"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, Draws(arrondi_conversion=3))
        result = app._publication._resolved[4].result
        self.assertEqual(penalty(result, "M"), -2)
        plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
            PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = capture(app, {4: plan})
        restored, plans = restore(payload, lambda: H)
        self.assertEqual(capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(restored._publication._resolved[4].result.profile, PROFILE)
        self.assertIn((PENALTY, -2), restored.report("compte-m", 4).score.motives)
        nxt = following(state, result, "v5")
        self.assertEqual({p.id: p.score for p in nxt.players}["M"], 43)
        restored.open(nxt, H + timedelta(days=7))


class PilotTests(unittest.TestCase):
    """Pilote durable : deux flottes se rejoignent en trois tours, le Missionnaire tire au quatrième."""

    def test_pilot_meeting_then_missionary_fire(self):
        draft = generate_galaxy(GalaxySpec(6, 6, 12, 2), 0)
        roles = {"A": "missionnaire", "B": "empereur"}
        entries = tuple(ChosenEntry("compte-" + n.lower(), (EntryChoice(roles[n], n, v),), 0)
                        for n, v in zip(roles, (11, 12)))
        settings = StartSettings("martyrs", Resources(20, 20, 3, 9, 0), Resources(0, 0, 0, 0, 0),
                                 initial_rad=1, fleet_vc=1)
        self.assertEqual(draft.starts, ("3", "9"))
        start = freeze_start(draft, settings, entries, (("A", "3"), ("B", "9")))
        steps = {"A": ("1", "2", "4"), "B": ("7", "5", "4")}  # « 4 » est à trois sauts des deux départs.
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
            path = Path(folder) / "penalites.sqlite3"
            with provision_pilot(path, start, PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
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
                self.assertEqual({(f.id, f.vc) for f in nxt.fleets if f.world == "4"}, {("3-1", 1), ("9-1", 5)})
                play(game, 4, {"compte-a": (Order("a-tir", "A", FIRE, "3-1", "9-1"),)})
            with DurableGame_reopen(path, clock) as game:
                game.publish(4)
                own = game.report("compte-a").score
                self.assertIn((PENALTY, -1), own.motives)
                self.assertNotIn(PENALTY, repr(game.report("compte-b")))
                final_turn = next_snapshot(game, 4, "p5")
                self.assertEqual({(f.id, f.vc) for f in final_turn.fleets if f.world == "4"},
                                 {("3-1", 1), ("9-1", 4)})
                self.assertEqual({p.id: p.score for p in final_turn.players}["A"], own.total)


if __name__ == "__main__":
    unittest.main()
