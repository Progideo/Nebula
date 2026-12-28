"""Décharger des MP en PC pour déconvertir des habitants (NBL-D45 à NBL-D54, NBL-D56 à NBL-D58).

R02 § V.3 pp. 23–24 (« F_f D (x) PC : la Flotte f Décharge x MP sous forme de PC » ; « Il est possible de décharger
des MP sur n'importe quel monde »), § VI.4.3 p. 31 (« Les MP déchargés de cette façon ont chacun une chance sur deux
de déconvertir un converti. Les MP sont ensuite perdus »), § VI.7 p. 35 (points du Marchand), § VII.4 p. 44 (« à
moins de déconvertir une partie de la population »), § VIII.1 p. 46 (poids 9 puis « Résolution des déchargements de
PC ») ; NBL-D45 à NBL-D54, NBL-D56 à NBL-D58.
"""

from collections import Counter
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import random
import unittest

from nebula.creation.first_turn import provision_pilot
from nebula.partie.known_worlds import WorldIntel
from nebula.partie.next_turn import next_snapshot
from nebula.partie.player_report import OwnOutcome
from nebula.partie.projection import project_report
from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.result import Event, Outcome
from nebula.regles.state import Converts, Fleet, FrozenOrders
from tests.aides.parties import avec, resoudre
from tests.partie.test_turns import H, REFEREE, TICK
from tests.regles.test_missionnaire_conversion import (
    MISSIONARY_CODES, STATE as M3_STATE, Draws, converts, final, following, motives, open_game, prior_view,
    refusal_code, report_worlds, seeded_draws, setup as m3_setup, war,
)
from tests.regles.test_missionnaire_emigration import EC, INDUSTRIAL, M4_CODES, emigration_orders, emigration_state
from tests.regles.test_missionnaire_possession import DurableGame_reopen, dossier


PROFILE = COMPLETE_PROFILE
M4 = COMPLETE_PROFILE
STATE = replace(M3_STATE, profile=PROFILE)
PC, MP = Action.UNLOAD_PC, Action.UNLOAD_MP
# Refus propres au Jamais levés à la résolution d'un lot accepté.
M5_CODES = frozenset(("cargaison_pc_insuffisante",))


def setup(*fleets, converts=(), state=STATE, **worlds):
    """Carte de `test_missionnaire_conversion` (E0, J0, K0, M0, N, P0) avec les règles de
    `test_missionnaire_deconversion`. Tous les CAR valent 1."""
    return m3_setup(*fleets, converts=converts, state=state, **worlds)


def cargo(ident, owner, at, vc, vt, mp, peaceful=True):
    return Fleet(ident, owner, at, vc, vt, mp, peaceful)


def finish(*orders, state=STATE, draws=None):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders),
                        draws if draws is not None else Draws(arrondi_conversion=3))


def ranks(*values):
    """Tirages de déconversion imposés par rang (0 = succès, 1 = échec)."""
    return lambda key, bound: values[key[5]]


def weight_nine(result):
    return [e for e in result.events if e.phase == "9"]


def keys(result, *labels):
    return [(d.key[3], d.key[4], d.key[5], d.bound) for d in result.draws if d.key[3] in labels]


def submit_codes(state, player, orders):
    review = open_game(state).submit("compte-" + player.lower(), 4, orders).review
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


class DeconversionTests(unittest.TestCase):
    """PC pris sur la cargaison, une chance sur deux par PC, consommés (NBL-D56 et NBL-D57)."""

    def scene(self, *fleets, **worlds):
        # E0, monde de Maxtor (E) : 10 habitants dont 4 convertis de Miria (M), 20 MP au sol.
        return setup(*fleets, converts=(Converts("E0", "M", 4),), **worlds)

    def test_worked_example_three_pc(self):
        state = self.scene(cargo("FE", "E", "E0", 3, 2, 5))
        order = Order("e-pc", "E", PC, "FE", amount=3)
        self.assertEqual(submit_codes(state, "E", (order,)), set())
        result = finish(order, state=state, draws=Draws(arrondi_conversion=3, deconversion=ranks(0, 1, 0)))
        self.assertEqual(weight_nine(result), [
            Event("9", "dechargement_pc", "FE", "E", "E0", 3),
            Event("9", "pc_efficaces", "FE", "E", "E0", 2),
            Event("9", "deconversion", "E0", "M", amount=2),
        ])
        self.assertEqual(keys(result, "deconversion"), [("deconversion", "E0", i, 2) for i in range(3)])
        nine = {f.id: f for f in result.phase("9").fleets}
        # Les 3 MP sont consommées : 2 restent à bord, le stock au sol ne change pas.
        self.assertEqual(nine["FE"].cargo_mp, 2)
        self.assertEqual({w.id: w.mp for w in result.phase("9").worlds}["E0"], 20)
        self.assertEqual(result.outcomes, (Outcome("e-pc", "E", "9", True),))
        # 2 convertis : 0,5 conversion arrondie vers le bas (tirage 3) ; la croissance donne un non-converti.
        self.assertEqual(converts(result), {"E0": ("M", 2)})
        self.assertEqual((final(result, "E0").population, final(result, "E0").owner), (11, "E"))

    def test_without_quantity_the_whole_remaining_cargo_is_unloaded(self):
        state = self.scene(cargo("FE", "E", "E0", 3, 2, 5))
        result = finish(Order("e-pc", "E", PC, "FE"), state=state, draws=Draws(arrondi_conversion=3))
        # Quatre succès suffisent : le cinquième PC est perdu sans tirage (aucun converti restant).
        self.assertEqual(weight_nine(result)[0], Event("9", "dechargement_pc", "FE", "E", "E0", 5))
        self.assertEqual(keys(result, "deconversion"), [("deconversion", "E0", i, 2) for i in range(4)])
        self.assertIn(Event("9", "pc_efficaces", "FE", "E", "E0", 4), result.events)
        self.assertNotIn("E0", converts(result))
        self.assertEqual({f.id: f for f in result.final.fleets}["FE"].cargo_mp, 0)

    def test_pc_without_converts_are_lost_without_draw(self):
        for label, worlds in (("monde peuplé", {}), ("monde vide", {"N": {"population": 0}})):
            with self.subTest(label):
                state = self.scene(cargo("FE", "E", "N", 3, 0, 3), **worlds)
                result = finish(Order("e-pc", "E", PC, "FE"), state=state)
                self.assertEqual(weight_nine(result), [Event("9", "dechargement_pc", "FE", "E", "N", 3)])
                self.assertEqual(keys(result, "deconversion", "deconversion_foi"), [])
                self.assertEqual(({f.id: f for f in result.final.fleets}["FE"].cargo_mp,
                                  final(result, "N").mp), (0, 20))

    def test_every_class_unloads_on_any_world(self):
        # Le Missionnaire lui-même, sur son propre monde, ou un Empereur chez un tiers : R02 ne restreint rien.
        state = setup(cargo("FM", "M", "M0", 2, 0, 2), cargo("FE", "E", "P0", 2, 0, 2),
                      converts=(Converts("M0", "M", 3), Converts("P0", "J", 3)))
        result = finish(Order("m-pc", "M", PC, "FM"), Order("e-pc", "E", PC, "FE"), state=state)
        self.assertEqual([e for e in weight_nine(result) if e.kind == "deconversion"],
                         [Event("9", "deconversion", "M0", "M", amount=2), Event("9", "deconversion", "P0", "J", amount=2)])
        self.assertEqual(converts(result), {"M0": ("M", 1), "P0": ("J", 1)})

    def test_nothing_left_to_unload_is_a_refused_order(self):
        state = self.scene(cargo("FE", "E", "E0", 3, 0, 3))
        orders = (Order("e-mp", "E", MP, "FE"), Order("e-pc", "E", PC, "FE"))
        self.assertEqual(submit_codes(state, "E", orders), set())
        result = finish(*orders, state=state)
        self.assertIn(Outcome("e-pc", "E", "9", False, "aucun_pc_a_decharger"), result.outcomes)
        # Les MP du poids 8 vont au stock, les PC n'ont rien pris.
        self.assertEqual({w.id: w.mp for w in result.phase("9").worlds}["E0"], 23)
        self.assertEqual(weight_nine(result), [])


class SeveralUnloadsTests(unittest.TestCase):
    """PC d'un même monde mis en commun, numérotés par identifiant de flotte (NBL-D57)."""

    def test_several_fleets_share_the_converts(self):
        state = setup(cargo("FE", "E", "E0", 3, 0, 3), cargo("FP", "P", "E0", 2, 0, 2),
                      converts=(Converts("E0", "M", 3),))
        draws = lambda: Draws(arrondi_conversion=3, deconversion=ranks(0, 1, 0, 0, 0))
        first = finish(Order("e-pc", "E", PC, "FE"), Order("p-pc", "P", PC, "FP"), state=state, draws=draws())
        # Rangs 0 à 2 pour FE, 3 et 4 pour FP ; le dernier converti part au rang 3, le rang 4 n'est pas tiré.
        self.assertEqual(keys(first, "deconversion"), [("deconversion", "E0", i, 2) for i in range(4)])
        efficient = [e for e in first.events if e.kind == "pc_efficaces"]
        self.assertEqual(efficient, [Event("9", "pc_efficaces", "FE", "E", "E0", 2),
                                     Event("9", "pc_efficaces", "FP", "P", "E0", 1)])
        self.assertIn(Event("9", "deconversion", "E0", "M", amount=3), first.events)
        self.assertNotIn("E0", converts(first))
        # Les identifiants d'ordre ne changent pas le rang des PC (ordre des flottes).
        second = finish(Order("z-pc", "E", PC, "FE"), Order("a-pc", "P", PC, "FP"), state=state, draws=draws())
        self.assertEqual([e for e in second.events if e.kind == "pc_efficaces"], efficient)
        self.assertEqual(second.draws, first.draws)
        self.assertEqual(second.converts, first.converts)


class ConvertedWorldTests(unittest.TestCase):
    """Un monde entièrement converti qui ne l'est plus perd la protection de NBL-D48 (NBL-D58)."""

    def scene(self, **m0):
        # M0, monde de Miria, entièrement converti ; Maxtor (E) y est en guerre avec 8 MP à bord.
        return setup(cargo("FE", "E", "M0", 2, 6, 8, peaceful=False), converts=(Converts("M0", "M", 10),),
                     M0=m0)

    def test_deconverted_world_falls_to_ordinary_capture(self):
        state = self.scene()
        m4 = finish(state=replace(state, profile=M4))
        self.assertEqual(final(m4, "M0").owner, "M")  # E ne peut pas le prendre (NBL-D48).
        result = finish(Order("e-pc", "E", PC, "FE"), state=state)
        self.assertIn(Event("9", "deconversion", "M0", "M", amount=8), result.events)
        # 2 convertis valent 0,5 : arrondi vers le bas, M0 reste partiellement converti et E le prend.
        self.assertIn(Event("capture", "capture_ordinaire", "M0", "E", "M"), result.events)
        self.assertEqual((final(result, "M0").owner, converts(result)["M0"]), ("E", ("M", 2)))
        self.assertEqual((motives(m4, "M")["mondes_convertis"], motives(result, "M")["mondes_convertis"]), (20, 0))
        # Au tour suivant, sans ordre, les convertis restent sur le monde de Maxtor.
        nxt = finish(state=following(state, result, "v5"))
        self.assertEqual(final(nxt, "M0").owner, "E")

    def test_protections_still_hold_the_world(self):
        result = finish(Order("e-pc", "E", PC, "FE"), state=self.scene(vp=1))
        self.assertEqual(final(result, "M0").owner, "M")
        self.assertEqual(converts(result)["M0"], ("M", 2))

    def test_conversion_after_weight_nine_can_restore_the_world(self):
        # Un seul converti perdu : 9 convertis donnent 2,25, M0 redevient entièrement converti (NBL-D48).
        result = finish(Order("e-pc", "E", PC, "FE", amount=1), state=self.scene())
        self.assertEqual((final(result, "M0").owner, converts(result)["M0"]), ("M", ("M", 11)))  # Croissance en convertis (§ III.1.5).

    def test_envelopes_of_a_world_without_converts_follow_d15(self):
        # N, neutre, porte 3 convertis de Miria ; P et E en guerre, enveloppe vide de K.
        state = setup(cargo("FP", "P", "N", 3, 0, 3, peaceful=False), war("FE", "E", "N", 2),
                      Fleet("FV", "K", "N", 0, 0, 0, False), converts=(Converts("N", "M", 3),))
        result = finish(Order("p-pc", "P", PC, "FP"), state=state)
        self.assertNotIn("N", converts(result))
        self.assertIn(Event("capture", "neutralisation_flotte_vide", "FV", "K", "N"), result.events)
        later = following(state, result, "v5")
        # Le tour suivant, sans ordre et sans converti, se résout (NBL-D58) : l'enveloppe reste neutre
        # (NBL-D15, NBL-D105).
        self.assertIsNone({f.id: f for f in finish(state=later).final.fleets}["FV"].owner)
        self.assertIsNone({f.id: f for f in finish(state=replace(later, profile=M4)).final.fleets}["FV"].owner)


class RefusalTests(unittest.TestCase):
    """Parité : `validate` refuse ce que la résolution refuserait, avec le même code."""

    def both(self, state, player, orders, code, error=UnsupportedScenario, deposit_code=None):
        self.assertIn(deposit_code or code, submit_codes(state, player, orders))
        with self.assertRaisesRegex(error, code):
            finish(*orders, state=state)

    def accepted(self, state, player, orders):
        self.assertEqual(submit_codes(state, player, orders), set())
        return finish(*orders, state=state)

    def test_present_and_own_fleet(self):
        state = setup(cargo("FP", "P", "E0", 2, 0, 2), converts=(Converts("E0", "M", 4),))
        self.both(state, "E", (Order("e-pc", "E", PC, "FP"),), "logistique_flotte_non_possedee",
                  error=InvalidTurn, deposit_code="flotte_logistique_non_autorisee")
        self.both(state, "E", (Order("e-pc", "E", PC, "FX"),), "logistique_flotte_non_possedee",
                  error=InvalidTurn, deposit_code="flotte_logistique_non_autorisee")

    def test_one_pc_order_per_fleet(self):
        state = setup(cargo("FE", "E", "E0", 3, 0, 3), converts=(Converts("E0", "M", 4),))
        self.both(state, "E", (Order("e-1", "E", PC, "FE", amount=1), Order("e-2", "E", PC, "FE", amount=1)),
                  "ordres_mp_multiples_hors_tranche")


class PointsTests(unittest.TestCase):
    def test_no_class_of_the_profile_scores_for_pc(self):
        # § VI.7 ne donne de points de PC qu'au Marchand, absent du profil : l'Empereur ne gagne rien.
        state = setup(cargo("FE", "E", "E0", 3, 0, 3), converts=(Converts("E0", "M", 4),))
        with_pc = finish(Order("e-pc", "E", PC, "FE"), state=state)
        without = finish(state=state)
        self.assertEqual(with_pc.score("E"), without.score("E"))
        self.assertEqual(set(motives(with_pc, "E")), {"populations", "industries", "industries_actives",
                                                      "capacite_miniere"})


class VisibilityTests(unittest.TestCase):
    """La Foi apprend la perte de ses convertis ; personne d'autre n'apprend rien de plus (NBL-D49)."""

    def scene(self):
        return setup(cargo("FP", "P", "P0", 3, 0, 3), converts=(Converts("P0", "M", 3),))

    def test_third_parties_learn_nothing(self):
        state = self.scene()
        with_pc = finish(Order("p-pc", "P", PC, "FP"), state=state)
        without = finish(state=state)
        for ident in ("E", "J", "K"):
            with self.subTest(player=ident):
                self.assertEqual(project_report(with_pc, prior_view(ident, state)),
                                 project_report(without, prior_view(ident, state)))
                self.assertIsNone(report_worlds(with_pc, ident, state).get("P0", WorldIntel("P0")).details)


class ReplayTests(unittest.TestCase):
    def test_replay_and_input_order(self):
        state = setup(cargo("FE", "E", "P0", 2, 0, 2), cargo("FP", "P", "P0", 3, 0, 3),
                      converts=(Converts("E0", "M", 4), Converts("P0", "J", 5)), E0=INDUSTRIAL)
        orders = (Order("e-c", "E", EC, "E0", "P0", 3), Order("e-pc", "E", PC, "FE"),
                  Order("p-pc", "P", PC, "FP", amount=2))
        first = finish(*orders, state=state, draws=seeded_draws(7))
        self.assertEqual(first, finish(*orders, state=state, draws=seeded_draws(7)))
        self.assertEqual(first, finish(*reversed(orders), state=state, draws=seeded_draws(7)))
        self.assertEqual(first, finish(*orders[1:], orders[0], state=state, draws=seeded_draws(7)))
        self.assertTrue(keys(first, "deconversion"))
        self.assertTrue(all(key[:2] == ("deconversion", "P0") for key in keys(first, "deconversion")))


def deconversion_state(rng, seed):
    """`emigration_state` de `test_missionnaire_emigration` avec les règles de `test_missionnaire_deconversion`, avec
    des cargaisons et des flottes porteuses.

    Les CAR valent 1 : une flotte porte au plus VC + VT MP. Des flottes chargées sont
    ajoutées sur des mondes porteurs de convertis, souvent entièrement convertis.
    """
    state = emigration_state(rng, seed)
    fleets = []
    for f in state.fleets:
        if f.owner is not None and f.vc + f.vt and rng.random() < 0.6:
            f = replace(f, cargo_mp=rng.randint(0, f.vc + f.vt))
        fleets.append(f)
    sites = [c.world for c in state.converts] or [w.id for w in state.worlds]
    for n in range(rng.randint(1, 3)):
        vc, vt = rng.randint(1, 4), rng.randint(0, 8)
        fleets.append(Fleet(f"C{n}", rng.choice(("E", "P", "M", "J")), rng.choice(sites), vc, vt,
                            rng.randint(0, vc + vt), rng.random() < 0.5))
    return avec(state, profile=PROFILE, fleets=tuple(sorted(fleets, key=lambda f: f.id)))


def deconversion_orders(rng, state, ident):
    """Ordres de `test_missionnaire_emigration`, plus PC (parfois une unité de trop), MP du poids 8 et sondages."""
    orders = list(emigration_orders(rng, state, ident))
    worlds = {w.id: w for w in state.worlds}

    def add(*args, **kwargs):
        orders.append(Order(f"{ident.lower()}-d{len(orders)}", ident, *args, **kwargs))
    for f in state.fleets:
        if f.owner != ident:
            continue
        site = worlds[f.world]
        # Limites de la base évitées comme en M4 : un sondage qui change l'orbite d'un monde
        # industriel possédé (`blocage_industriel_variable_hors_tranche`), une quantité
        # explicite de MP après le sondage (`quantite_dechargement_mp_hors_tranche`).
        probing = f.vc and (site.owner is None or not site.industries) and rng.random() < 0.15
        if probing:
            add(Action.PROBE_VC, f.id, rng.choice(site.links))
        if f.cargo_mp and rng.random() < 0.2:
            add(MP, f.id, amount=None if probing or rng.random() < 0.5 else rng.randint(1, f.cargo_mp))
        if f.cargo_mp and rng.random() < 0.7:
            add(PC, f.id, amount=None if rng.random() < 0.4 else rng.randint(1, f.cargo_mp + 1))
    return tuple(orders)


def outcome(state, orders, seed):
    try:
        return finish(*orders, state=state, draws=seeded_draws(seed)), None
    except (UnsupportedScenario, InvalidTurn) as error:
        return None, f"{type(error).__name__}:{error}"


def submit_with_retry(app, ident, orders):
    """Dépôt ; s'il est refusé, un second essai sans les ordres en erreur. Rend aussi les refus M5."""
    account = "compte-" + ident.lower()
    first = app.submit(account, 4, orders)
    if first.receipt is not None:
        return orders, 0
    errors = [d for d in first.review.diagnostics if d.severity == "erreur"]
    flagged = {i for d in errors for i in d.orders}
    kept = tuple(o for o in orders if o.id not in flagged)
    refusals = sum(d.code in M5_CODES for d in errors)
    if kept and app.submit(account, 4, kept).receipt is not None:
        return kept, refusals
    return (), refusals


class ThreeTurnFuzzTests(unittest.TestCase):
    """Critère du lot : aucun refus imputable à M5, ni au tour avec ordres, ni aux deux tours sans ordre."""

    def test_three_turns_the_last_two_without_orders(self):
        rng = random.Random(20261217)
        stats = Counter()
        for seed in range(500):
            state = deconversion_state(rng, seed)
            app = open_game(state)
            batch = []
            for p in state.players:
                orders, refusals = submit_with_retry(app, p.id, deconversion_orders(rng, state, p.id))
                stats["refus_m5_au_depot"] += refusals
                batch.extend(orders)
            batch = tuple(batch)
            stats["ordres_pc"] += sum(o.action is PC for o in batch)
            result, refusal = outcome(state, batch, seed)
            # M4 sur le même lot, sans les PC : un refus de `test_missionnaire_deconversion` doit y exister aussi
            # (limite de la base).
            _, m4_refusal = outcome(replace(state, profile=M4), tuple(o for o in batch if o.action is not PC), seed)
            with self.subTest(seed=seed, turn=4, refusal=refusal, m4=m4_refusal):
                if refusal is not None:
                    self.assertNotIn(refusal_code(refusal), M5_CODES | M4_CODES | MISSIONARY_CODES)
                    self.assertIsNotNone(m4_refusal)
                    stats["tour_4_refus_de_la_base"] += 1
            if refusal is not None:
                continue
            stats["tour_4_resolus"] += 1
            before = {c.world: c.count for c in state.converts}
            stats["deconversions"] += sum(e.amount for e in result.events if e.kind == "deconversion")
            stats["pc_inutilises"] += (sum(e.amount for e in result.events if e.kind == "dechargement_pc")
                                       - sum(e.amount for e in result.events if e.kind == "pc_efficaces"))
            cleared = {e.subject for e in result.events if e.kind == "deconversion"} - set(converts(result))
            stats["mondes_entierement_deconvertis"] += len(cleared)
            stats["mondes_convertis_perdus"] += sum(
                1 for w in state.worlds if before.get(w.id) == w.population
                and any(e.kind == "deconversion" and e.subject == w.id for e in result.events)
                and converts(result).get(w.id, (None, 0))[1] < final(result, w.id).population)
            stats["plusieurs_foi"] += sum(1 for d in result.draws if d.key[3] == "deconversion_foi")
            current = state
            for turn, revision in ((5, "v5"), (6, "v6")):
                current = following(current, result, revision)
                result, refusal = outcome(current, (), seed)
                with self.subTest(seed=seed, turn=turn, refusal=refusal):
                    self.assertIsNone(refusal)
                if refusal is not None:
                    break
                stats[f"tour_{turn}_resolus"] += 1
        self.assertGreater(stats["tour_4_resolus"], 250, stats)
        self.assertEqual(stats["tour_6_resolus"], stats["tour_4_resolus"], stats)
        for key in ("ordres_pc", "deconversions", "pc_inutilises", "mondes_entierement_deconvertis",
                    "mondes_convertis_perdus", "refus_m5_au_depot"):
            self.assertGreater(stats[key], 0, (key, stats))


class PilotTests(unittest.TestCase):
    def test_pilot_loads_mp_then_unloads_pc(self):
        start = dossier()
        now = [H - TICK]
        clock = lambda: now[0]
        to_war = tuple(Order(f"guerre-{i}", "A", Action.SET_WAR, f"48-{i}") for i in range(1, 5))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "deconversion.sqlite3"
            with provision_pilot(path, start, PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                load = Order("charge", "A", Action.LOAD_MP, "48-1")
                self.assertIsNotNone(game.submit("compte-a", 1, to_war + (load,)).receipt)
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                view = game.report("compte-a").knowledge
                fleet = next(f for f in view.own_fleets if f.id == "48-1")
                self.assertEqual(fleet.cargo_mp, 1)
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual(nxt.converts, (Converts("48", "A", 1),))
                now[0] = H + timedelta(days=7) - TICK
                game.open(nxt, H + timedelta(days=7))
                too_many = game.submit("compte-a", 2, (Order("pc", "A", PC, "48-1", amount=2),))
                self.assertIn("cargaison_pc_insuffisante", {d.code for d in too_many.review.diagnostics})
                self.assertIsNotNone(game.submit("compte-a", 2, (Order("pc", "A", PC, "48-1"),)).receipt)
                now[0] = H + timedelta(days=7)
                batch = game.close(2)
                game.prepare_seed(2, "43" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(2)
            with DurableGame_reopen(path, clock) as game:
                game.publish(2)
                report = game.report("compte-a")
                self.assertIn(OwnOutcome("pc", "9", True), report.orders)
                final_turn = next_snapshot(game, 2, "p3")
                self.assertEqual(next(f.cargo_mp for f in final_turn.fleets if f.id == "48-1"), 0)
                # 1 converti, une chance sur deux de le perdre, puis 4 VC en guerre convertissent (1 à 2).
                self.assertIn(final_turn.converts, ((Converts("48", "A", 1),), (Converts("48", "A", 2),),
                                                    (Converts("48", "A", 3),)))


if __name__ == "__main__":
    unittest.main()
