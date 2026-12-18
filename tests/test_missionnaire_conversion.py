"""Troisième lot du Missionnaire : profil `missionnaire-conversion/1`.

R02 § VI.4.2 pp. 30–31 (conversion automatique, conflit de Foi, capture d'un
monde entièrement converti avec ses protections), § VII.3.4 p. 43 (flottes en
paix), § VII.4 pp. 44–45 (conditions de capture), § VIII.1 p. 47 (étapes
« Conversion » puis « Capture »), § IV.6 p. 21 (surpopulation au prorata N / C),
§ VI.4.3 p. 31 (les convertis informent le Missionnaire), § IV.7 pp. 21–22
(blocage) ; interprétation A3 ; NBL-D45 à NBL-D51, NBL-D13. Base `mines-conventions/1`.
"""

from dataclasses import asdict, fields, replace
from datetime import timedelta
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
import random
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.coloniser import (
    CAPTURE_PROFILE, MINING_CONVENTIONS_PROFILE, MISSIONARY_CONVERSION_PROFILE, MISSIONARY_CONVERTS_PROFILE, MISSIONARY_POSSESSION_PROFILE,
    Action, CombatPlayer, Converts, Event, Fleet, FrozenOrders, HIDDEN_BUDGET_REFUSAL, InvalidTurn, MiningWorld, ObservationResearchPlayer, Order, Snapshot,
    UnsupportedScenario, World, action_supported, local_mining_workforce_supported, resolve_turn,
)
from nebula.conversion import faith_probabilities
from nebula.knowledge import (
    ActiveIndustryMineDetails, ConvertedActiveIndustryMineDetails, ConvertedIndustryWorldDetails, ConvertedMiningWorldDetails, ConvertedWorldDetails,
    IndustryWorldDetails, Knowledge, MiningWorldDetails, OwnPosturedFleet, TotalFleet, WorldDetails, WorldIntel, project_report, validate,
)
from nebula.drafts import choices
from nebula.local_pilot import next_snapshot, provision_pilot
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from test_missionnaire_possession import DurableGame_reopen, dossier
from test_turns import H, REFEREE, TICK
from parite_fuzz import before_p3


PROFILE = MISSIONARY_CONVERSION_PROFILE


def player(ident, role, score=0):
    return ObservationResearchPlayer(ident, role, 0, 1, 3, 1, score)


def world(ident, links, owner=None, population=None, cap=20, vp=0, vi=0, industries=0):
    population = (10 if owner else 0) if population is None else population
    return World(ident, links, (1, 2), owner, population, cap, industries, 20, 0, vp, vi)


# M, J et K sont Missionnaires, E et P Empereurs. N est neutre et peuplé.
WORLDS = (
    world("E0", ("M0", "N", "P0"), "E"),
    world("J0", ("M0",), "J"),
    world("K0", ("N",), "K"),
    world("M0", ("E0", "J0", "N"), "M"),
    world("N", ("E0", "K0", "M0"), population=8),
    world("P0", ("E0",), "P"),
)
PLAYERS = (player("E", "empereur"), player("J", "missionnaire"), player("K", "missionnaire"),
           player("M", "missionnaire", 40), player("P", "empereur"))
STATE = Snapshot("conversion", 4, "v4", PROFILE, 12, PLAYERS, WORLDS, (), converts=())


def war(ident, owner, at, vc, vt=0, peaceful=False):
    return Fleet(ident, owner, at, vc, vt, 0, peaceful)


def setup(*fleets, converts=(), state=STATE, **worlds):
    """Instantané dérivé : flottes, convertis et changements de mondes {id: {champ: valeur}}."""
    changed = tuple(replace(w, **worlds[w.id]) if w.id in worlds else w for w in state.worlds)
    return replace(state, worlds=changed, fleets=tuple(sorted(fleets, key=lambda f: f.id)),
                   converts=tuple(sorted(converts, key=lambda c: c.world)))


def mine_state(*fleets, converts=(), **worlds):
    """E0 devient une mine d'E (capacité 2) ; `worlds` peut fixer son compteur."""
    changes = dict(worlds.get("E0", {}))
    turns = changes.pop("possession_turns", 3)
    state = setup(*fleets, converts=converts, **{**worlds, "E0": changes})
    e0 = next(w for w in state.worlds if w.id == "E0")
    data = {f.name: getattr(e0, f.name) for f in fields(World)}
    data["mining_capacity"] = 2
    mine = MiningWorld(**data, possession_turns=turns)
    return replace(state, worlds=tuple(mine if w.id == "E0" else w for w in state.worlds))


def players_as_empire(state):
    """Même instantané pour la base : les Missionnaires y deviennent des Empereurs."""
    return replace(state, players=tuple(replace(p, role="empereur") if p.role == "missionnaire" else p
                                        for p in state.players))


def refused(result, ident):
    """NBL-D160 (lot P7) : motif de l'issue d'un ordre non appliqué, `None` s'il est appliqué."""
    outcome = next(o for o in result.outcomes if o.id == ident)
    return None if outcome.applied else outcome.reason


class Draws:
    """Tirages imposés par (étiquette, sujet), sinon `default` ; journal des clés lues."""

    def __init__(self, default=0, **by_label):
        self.default, self.by_label, self.keys = default, by_label, []

    def __call__(self, key, bound):
        self.keys.append((key, bound))
        value = self.by_label.get(key[3], self.default)
        return value(key, bound) if callable(value) else value


def finish(*orders, state=STATE, draws=None):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders),
                        draws if draws is not None else Draws())


def final(result, ident):
    return next(w for w in result.final.worlds if w.id == ident)


def converts(result):
    return {c.world: (c.faith, c.count) for c in result.converts}


def motives(result, ident):
    return dict(result.score(ident).motives)


def stage(result, phase):
    return [e for e in result.events if e.phase == phase]


def conversion_keys(draws):
    return [(key[3], key[4], bound) for key, bound in draws.keys if key[2] == "conversion"]


def prior_view(ident, state):
    """Rapport publié du tour précédent, cohérent avec l'instantané (convertis compris)."""
    index = {c.world: c for c in state.converts}
    role = next(p.role for p in state.players if p.id == ident)
    fleets = tuple(OwnPosturedFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp, f.peaceful)
                   for f in state.fleets if f.owner == ident)
    seen = {w.id for w in state.worlds if w.owner == ident} | {f.world for f in state.fleets if f.owner == ident}
    intel = []
    for w in state.worlds:
        if w.id not in seen:
            continue
        details = (w.owner, w.population, w.cap, w.industries, w.mp, w.mining_capacity, w.vp, w.vi)
        if isinstance(w, MiningWorld):
            details += (w.possession_turns,)
        entry = index.get(w.id)
        if w.owner == ident:
            if isinstance(w, MiningWorld):
                # Comme `project_report` en M3 : le propriétaire d'une mine connaît son
                # activité retenue (D13, blocage compris selon D51) ; une mine amorcée
                # sans décompte précédent l'a à son maximum.
                active = w.active if w.active is not None else min(w.industries, w.population, w.mp)
                plain, converted = ActiveIndustryMineDetails, ConvertedActiveIndustryMineDetails
                observed = (converted(*details, role, active, entry.count, entry.faith) if entry
                            else plain(*details, role, active))
            else:
                plain, converted = IndustryWorldDetails, ConvertedIndustryWorldDetails
                observed = converted(*details, role, entry.count, entry.faith) if entry else plain(*details, role)
        else:
            plain, converted = ((MiningWorldDetails, ConvertedMiningWorldDetails) if isinstance(w, MiningWorld)
                                else (WorldDetails, ConvertedWorldDetails))
            observed = converted(*details, entry.count, entry.faith) if entry else plain(*details)
        intel.append(WorldIntel(w.id, state.turn - 1, w.links, None, observed))
    return Knowledge(state.game, ident, state.turn - 1, 3, tuple(intel), fleets)


def report_worlds(result, ident, state):
    return {w.id: w for w in project_report(result, prior_view(ident, state)).knowledge.worlds}


def following(state, result, revision):
    return replace(state, turn=state.turn + 1, revision=revision, worlds=result.final.worlds,
                   fleets=result.final.fleets, converts=result.converts,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players))


class ConversionProfileTests(unittest.TestCase):
    def test_profile_is_the_mining_conventions_base_plus_the_missionary_chain(self):
        import nebula.coloniser as engine

        def enabled(profile):
            return {name for name in dir(engine) if name.endswith("_supported")
                    and name not in ("action_supported", "probe_cargo_supported")
                    and getattr(engine, name)(profile)}
        missionary = {"missionary_possession_supported", "missionary_converts_supported",
                      "missionary_conversion_supported"}
        # Base `mines-conventions/1` : IV.7 (blocage), D08/D09 (capture de mine),
        # tirs sur protections, tirs concentrés, fuite et sondage du surplus. D13
        # (main-d'œuvre locale) est repris seul, comme `explorateur-meva-mines/1`.
        # Lot L (NBL-D208) : les trajets croisés de la base ne sont pas repris par la chaîne du Missionnaire (Jihad,
        # conversion et martyrs lisent les flottes présentes au poids 14).
        self.assertEqual(enabled(PROFILE),
                         enabled(MINING_CONVENTIONS_PROFILE) - {"crossed_routes_supported"} | missionary
                         | {"local_mining_workforce_supported"})
        self.assertTrue(engine.crossed_routes_supported(MINING_CONVENTIONS_PROFILE))
        self.assertFalse(engine.crossed_routes_supported(PROFILE))
        self.assertFalse(local_mining_workforce_supported(MINING_CONVENTIONS_PROFILE))
        self.assertNotIn("mining_workforce_supported", enabled(PROFILE))
        self.assertTrue({"blockade_supported", "mining_conventions_supported"} <= enabled(PROFILE))
        # La neutralisation des mines (chaîne des cadeaux et trésors) n'est pas reprise.
        self.assertNotIn("neutral_mines_supported", enabled(PROFILE))
        self.assertNotIn("missionary_conversion_supported", enabled(MISSIONARY_CONVERTS_PROFILE))
        self.assertNotIn("capture_supported", enabled(MISSIONARY_CONVERTS_PROFILE))
        self.assertNotIn("missionary_conversion_supported", enabled(MINING_CONVENTIONS_PROFILE))
        # Aucun chemin de la base ne tue de population : le tir sur protections ne
        # détruit que des VI et VP ; ni robots, ni bombe, ni pillage, ni cadeau.
        for action in (Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.PLUNDER_WORLD,
                       Action.GIFT_WORLD, Action.GIFT_FLEET, Action.LOAD_TREASURE):
            self.assertFalse(action_supported(PROFILE, action), action)
        self.assertTrue(action_supported(PROFILE, Action.SET_WAR))
        self.assertTrue(action_supported(PROFILE, Action.FIRE_PROTECTIONS))

    def test_without_missionary_effects_the_turn_matches_the_base_profile(self):
        def empire(*fleets, **worlds):
            state = setup(*fleets, **worlds)
            return replace(state, players=tuple(p for p in PLAYERS if p.role == "empereur"),
                           worlds=tuple(w if w.owner not in ("J", "K", "M") else replace(w, owner="E")
                                        for w in state.worlds))

        def mine(state, ident, **changes):
            w = next(w for w in state.worlds if w.id == ident)
            data = {**{f.name: getattr(w, f.name) for f in fields(World)}, **changes}
            return replace(state, worlds=tuple(MiningWorld(**data, possession_turns=6) if v.id == ident else v
                                               for v in state.worlds))
        cases = {
            "capture ordinaire": (empire(war("FP", "P", "E0", 3), war("FE", "E", "N", 2), N={"population": 7},
                                         E0={"cap": 8}), (Order("e-guerre", "E", Action.SET_WAR, "FE"),)),
            # IV.7 : 8 VC d'E en guerre sur P0 (10 industries, 1 VP) ; P cherche avec 2 UP.
            "blocage": (empire(war("FE", "E", "P0", 8), P0={"industries": 10, "vp": 1}),
                        (Order("p-rech", "P", Action.RESEARCH_DEP, "P0", amount=2),)),
            # D09 : P prend la mine E0 ; D08 : la mine M0 d'E extrait après sa croissance.
            "mines": (mine(mine(empire(war("FP", "P", "E0", 3)), "E0", mining_capacity=2), "M0",
                           mining_capacity=10, population=7), ()),
        }
        for label, (state, orders) in cases.items():
            with self.subTest(label):
                m3 = finish(*orders, state=state)
                base = finish(*orders, state=replace(state, profile=MINING_CONVENTIONS_PROFILE, converts=None))
                self.assertIsNone(base.converts)
                self.assertEqual(m3.converts, ())
                self.assertEqual((m3.phases, m3.events, m3.draws, m3.outcomes, m3.scores),
                                 (base.phases, base.events, base.draws, base.outcomes, base.scores))
                self.assertTrue(any(e.kind in ("capture_ordinaire", "blocage_industriel", "extraction_mp")
                                    for e in m3.events))

    def test_earlier_missionary_profiles_still_refuse_war_fleets(self):
        for profile in (MISSIONARY_POSSESSION_PROFILE, MISSIONARY_CONVERTS_PROFILE):
            state = replace(setup(war("FM", "M", "E0", 4)), profile=profile,
                            players=tuple(CombatPlayer(p.id, p.role, 0, 1, 3, 1, p.score) for p in PLAYERS),
                            converts=() if profile == MISSIONARY_CONVERTS_PROFILE else None)
            with self.subTest(profile=profile.slice), self.assertRaisesRegex(UnsupportedScenario,
                                                                             "flotte_neutre_ou_en_guerre"):
                finish(state=state)


class ConversionTests(unittest.TestCase):
    def test_a_quarter_per_war_vc_with_random_rounding(self):
        # E0 protégé : pas de capture ordinaire. 6 VC → 1,5 converti.
        state = setup(war("FM", "M", "E0", 6), E0={"vp": 1})
        expected = {0: 2, 1: 2, 2: 1, 3: 1}  # La fraction ,5 donne deux chances sur quatre.
        for value, count in expected.items():
            with self.subTest(value=value):
                draws = Draws(arrondi_conversion=value)
                result = finish(state=state, draws=draws)
                self.assertEqual(converts(result), {"E0": ("M", count)})
                self.assertEqual(conversion_keys(draws), [("arrondi_conversion", "E0:M", 4)])
                self.assertIn(Event("conversion", "conversion", "E0", "M", amount=count), result.events)
                self.assertEqual(final(result, "E0").owner, "E")
        draw = next(d for d in finish(state=state).draws if d.key[2] == "conversion")
        self.assertEqual(draw.key, ("conversion", 4, "conversion", "arrondi_conversion", "E0:M", 0))

    def test_t07_example_fifteen_units_give_three_or_four(self):
        state = setup(war("FM", "M", "E0", 15), E0={"vp": 1})
        self.assertEqual(converts(finish(state=state, draws=Draws(arrondi_conversion=2)))["E0"], ("M", 4))
        self.assertEqual(converts(finish(state=state, draws=Draws(arrondi_conversion=3)))["E0"], ("M", 3))

    def test_peaceful_fleets_vt_protections_and_other_classes_do_not_convert(self):
        cases = {
            "flotte en paix": setup(war("FM", "M", "E0", 8, peaceful=True), E0={"vp": 1}),
            "VT seuls": setup(war("FM", "M", "E0", 0, vt=8), E0={"vp": 1}),
            "VI du Missionnaire": setup(M0={"vi": 8, "vp": 4}),
            "VC d'un Empereur": setup(war("FE", "E", "N", 8)),
        }
        for label, state in cases.items():
            with self.subTest(label), self.subTest():
                draws = Draws()
                result = finish(state=state, draws=draws)
                self.assertEqual(result.converts, ())
                self.assertEqual(conversion_keys(draws), [])
                self.assertEqual(stage(result, "conversion"), [])

    def test_posture_orders_of_weight_one_decide_who_converts(self):
        at_peace = setup(war("FM", "M", "E0", 8, peaceful=True), E0={"vp": 1})
        result = finish(Order("m-guerre", "M", Action.SET_WAR, "FM"), state=at_peace)
        self.assertEqual(converts(result), {"E0": ("M", 2)})
        at_war = setup(war("FM", "M", "E0", 8), E0={"vp": 1})
        self.assertEqual(finish(Order("m-paix", "M", Action.SET_PEACE, "FM"), state=at_war).converts, ())

    def test_fleets_convert_where_they_are_after_movements(self):
        state = setup(war("FM", "M", "M0", 8), E0={"vp": 1})
        result = finish(Order("m-saut", "M", Action.MOVE, "FM", "E0"), state=state)
        self.assertEqual(converts(result), {"E0": ("M", 2)})

    def test_existing_converts_convert_without_any_fleet(self):
        # 4 convertis → 1 de plus, sans fraction ni tirage de conversion.
        state = setup(converts=(Converts("E0", "M", 4),), E0={"vp": 1})
        draws = Draws()
        result = finish(state=state, draws=draws)
        self.assertEqual(conversion_keys(draws), [])
        self.assertEqual(converts(result), {"E0": ("M", 5)})
        # Croissance du monde en non-convertis (§ III.1.5).
        self.assertEqual(final(result, "E0").population, 11)
        # 3 convertis → 0,75 : tirage, 3 chances sur 4 d'en gagner un.
        three = setup(converts=(Converts("E0", "M", 3),), E0={"vp": 1})
        self.assertEqual(converts(finish(state=three, draws=Draws(arrondi_conversion=2)))["E0"], ("M", 4))
        self.assertEqual(converts(finish(state=three, draws=Draws(arrondi_conversion=3)))["E0"], ("M", 3))

    def test_converts_and_war_vc_add_up_on_the_missionary_own_world(self):
        state = setup(war("FM", "M", "M0", 6), converts=(Converts("M0", "M", 2),))
        result = finish(state=state, draws=Draws(arrondi_conversion=0))
        self.assertEqual(converts(result), {"M0": ("M", 4)})  # 8 unités → 2

    def test_conversion_is_capped_by_the_population_and_captures_with_protections(self):
        state = setup(war("FM", "M", "E0", 40), E0={"vp": 2, "vi": 1})
        draws = Draws()
        result = finish(state=state, draws=draws)
        e0 = final(result, "E0")
        self.assertEqual((e0.owner, e0.population, e0.vp, e0.vi), ("M", 10, 2, 1))
        self.assertEqual(converts(result), {"E0": ("M", 10)})
        # Foi seule et monde entièrement convertible : aucun tirage utile.
        self.assertEqual(conversion_keys(draws), [])
        self.assertIn(Event("capture", "capture_conversion", "E0", "M", "E"), result.events)
        self.assertFalse(any(e.kind in ("capture_ordinaire", "croissance") and e.subject == "E0"
                             for e in result.events))
        self.assertEqual(next(w for w in result.phase("14").worlds if w.id == "E0").owner, "E")
        self.assertEqual(motives(result, "M"), {"mondes_possedes": 10, "mondes_convertis": 20, "convertis": 1})
        # Au tour suivant, il croît en convertis et ne repasse pas en capture.
        nxt = finish(state=following(state, result, "v5"))
        self.assertEqual((final(nxt, "E0").population, converts(nxt)["E0"]), (11, ("M", 11)))
        self.assertFalse(any(e.kind == "capture_conversion" for e in nxt.events))

    def test_a_neutral_world_fully_converted_goes_to_the_faith(self):
        result = finish(state=setup(war("FM", "M", "N", 32)))
        self.assertEqual((final(result, "N").owner, converts(result)), ("M", {"N": ("M", 8)}))
        self.assertIn(Event("capture", "capture_conversion", "N", "M", None), result.events)
        self.assertFalse(any(e.kind == "capture_ordinaire" for e in result.events))


class FaithConflictTests(unittest.TestCase):
    BIG = {"population": 100, "cap": 100}

    def test_r02_example_one_sixty_against_forty(self):
        self.assertEqual(dict(faith_probabilities({"M": 60, "J": 40})), {"J": Fraction(3, 10), "M": Fraction(7, 10)})
        state = setup(war("FM", "M", "N", 240), war("FJ", "J", "N", 160), N=self.BIG)
        # Distribution dans l'ordre des Foi : J sur [0, 3), M sur [3, 10).
        for value, winner in ((3, ("M", 60)), (2, ("J", 40))):
            with self.subTest(value=value):
                draws = Draws(conflit_de_foi=value)
                result = finish(state=state, draws=draws)
                self.assertEqual(conversion_keys(draws), [("conflit_de_foi", "N", 10)])
                self.assertEqual(converts(result), {"N": winner})
                self.assertIn(Event("conversion", "conflit_de_foi", "N", winner[0], amount=winner[1]), result.events)
                # Deux camps en guerre : le monde neutre le reste (§ VII.4).
                self.assertIsNone(final(result, "N").owner)

    def test_r02_example_two_three_faiths(self):
        self.assertEqual(dict(faith_probabilities({"M": 10, "J": 5, "K": 3})),
                         {"M": Fraction(7, 9), "J": Fraction(2, 9), "K": Fraction(0)})  # 78 %, 22 %, 0 %
        state = setup(war("FM", "M", "N", 40), war("FJ", "J", "N", 20), war("FK", "K", "N", 12), N=self.BIG)
        outcomes = {value: converts(finish(state=state, draws=Draws(conflit_de_foi=value)))["N"] for value in range(9)}
        self.assertEqual(outcomes, {0: ("J", 5), 1: ("J", 5), **{v: ("M", 10) for v in range(2, 9)}})

    def test_three_times_more_potential_wins_without_draw(self):
        state = setup(war("FM", "M", "N", 240), war("FJ", "J", "N", 80), N=self.BIG)
        draws = Draws()
        self.assertEqual(converts(finish(state=state, draws=draws)), {"N": ("M", 60)})
        self.assertEqual(conversion_keys(draws), [])

    def test_losing_faith_converts_become_non_converts(self):
        # J a 40 convertis (+10 potentiels) ; M arrive avec 240 VC (60 potentiels).
        state = setup(war("FM", "M", "N", 240), converts=(Converts("N", "J", 40),), N=self.BIG)
        self.assertEqual(dict(faith_probabilities({"M": 60, "J": 50})),
                         {"J": Fraction(9, 22), "M": Fraction(13, 22)})
        result = finish(state=state, draws=Draws(conflit_de_foi=9))  # J sur [0, 9), M sur [9, 22).
        self.assertEqual(converts(result), {"N": ("M", 60)})
        self.assertEqual(final(result, "N").population, 100)
        self.assertIn(Event("conversion", "convertis_perdus", "N", "J", "M", 40), result.events)
        self.assertIn(Event("conversion", "conversion", "N", "M", amount=60), result.events)
        kept = finish(state=state, draws=Draws(conflit_de_foi=8))
        self.assertEqual(converts(kept), {"N": ("J", 50)})
        self.assertIn(Event("conversion", "conversion", "N", "J", amount=10), kept.events)
        self.assertFalse(any(e.kind == "convertis_perdus" for e in kept.events))

    def test_potentials_ignore_the_population_and_the_winner_is_capped(self):
        # N a 8 habitants : 32 et 24 VC donnent 8 et 6 potentiels, au-delà de la population.
        state = setup(war("FM", "M", "N", 32), war("FJ", "J", "N", 24))
        self.assertEqual(dict(faith_probabilities({"M": 8, "J": 6})), {"J": Fraction(5, 14), "M": Fraction(9, 14)})
        result = finish(state=state, draws=Draws(conflit_de_foi=5))
        self.assertEqual(converts(result), {"N": ("M", 8)})
        # Entièrement converti : capturé par la Foi gagnante malgré J en guerre (NBL-D48).
        self.assertEqual(final(result, "N").owner, "M")


class CaptureInteractionTests(unittest.TestCase):
    """NBL-D48 : la capture par conversion l'emporte sur la capture ordinaire."""

    def test_a_contested_world_fully_converted_goes_to_the_faith(self):
        state = setup(war("FM", "M", "E0", 40), war("FP", "P", "E0", 3))
        result = finish(state=state)
        self.assertEqual(final(result, "E0").owner, "M")
        self.assertIn(Event("capture", "capture_conversion", "E0", "M", "E"), result.events)
        self.assertFalse(any(e.kind == "neutralisation_monde_dispute" for e in result.events))
        # Sans conversion (flotte de M en paix), la capture ordinaire revient à P.
        calm = finish(state=setup(war("FM", "M", "E0", 40, peaceful=True), war("FP", "P", "E0", 3)))
        self.assertEqual(final(calm, "E0").owner, "P")

    def test_a_fully_converted_world_cannot_be_captured_ordinarily(self):
        state = setup(war("FP", "P", "M0", 3), converts=(Converts("M0", "M", 10),))
        result = finish(state=state)
        self.assertEqual(final(result, "M0").owner, "M")
        self.assertFalse(any(e.phase == "capture" and e.subject == "M0" for e in result.events))
        # Sans convertis, P seul en guerre prend M0.
        self.assertEqual(final(finish(state=setup(war("FP", "P", "M0", 3))), "M0").owner, "P")

    def test_d48_examples_partly_converted_own_world(self):
        # Exemple de NBL-D48 : 9 convertis sur 10 valent 2,25, M0 devient entièrement
        # converti, reste à M et croît en convertis (11).
        nine = finish(state=setup(war("FP", "P", "M0", 3), converts=(Converts("M0", "M", 9),)))
        self.assertEqual((final(nine, "M0").owner, converts(nine)), ("M", {"M0": ("M", 11)}))
        self.assertIn(Event("conversion", "conversion", "M0", "M", amount=1), nine.events)
        # 5 sur 10 valent 1,25 : 6 ou 7 convertis selon l'arrondi, P prend M0 qui les garde.
        for value, expected in ((0, 7), (1, 6)):
            with self.subTest(draw=value):
                five = finish(state=setup(war("FP", "P", "M0", 3), converts=(Converts("M0", "M", 5),)),
                              draws=Draws(arrondi_conversion=value))
                self.assertEqual((final(five, "M0").owner, converts(five)), ("P", {"M0": ("M", expected)}))
                self.assertIn(Event("capture", "capture_ordinaire", "M0", "P", "M"), five.events)

    def test_ordinary_capture_keeps_the_converts_of_a_partly_converted_world(self):
        state = setup(war("FP", "P", "E0", 3), converts=(Converts("E0", "M", 4),))
        result = finish(state=state)
        self.assertEqual(final(result, "E0").owner, "P")
        self.assertEqual(converts(result), {"E0": ("M", 5)})
        self.assertIn(Event("capture", "capture_ordinaire", "E0", "P", "E"), result.events)

    def test_an_enemy_mine_fully_converted_is_captured_with_the_d09_counter(self):
        # NBL-D50 : E0, mine d'E (capacité 2, compteur 6, 20 MP), protégée par 1 VP.
        state = mine_state(war("FM", "M", "E0", 40), E0={"vp": 1, "possession_turns": 6})
        result = finish(state=state)
        e0 = final(result, "E0")
        self.assertIs(type(e0), MiningWorld)
        self.assertEqual((e0.owner, e0.possession_turns, e0.mining_capacity, e0.mp, e0.population, e0.vp),
                         ("M", 1, 2, 20, 10, 1))
        self.assertIn(Event("capture", "capture_conversion", "E0", "M", "E"), result.events)
        # Ni croissance, ni extraction, ni palier au tour de la prise (D09).
        self.assertFalse(any(e.subject == "E0" and e.phase == "mise_au_point" for e in result.events))
        self.assertEqual(converts(result), {"E0": ("M", 10)})
        self.assertEqual(motives(result, "M"), {"mondes_possedes": 10, "mondes_convertis": 20, "convertis": 1})
        # Le Missionnaire et l'ancien propriétaire voient la mine et ses convertis.
        self.assertEqual(report_worlds(result, "M", state)["E0"].details,
                         ConvertedActiveIndustryMineDetails("M", 10, 20, 0, 20, 2, 1, 0, 1, "missionnaire", 0,
                                                            10, "M"))
        self.assertEqual(report_worlds(result, "E", state)["E0"].details,
                         ConvertedMiningWorldDetails("M", 10, 20, 0, 20, 2, 1, 0, 1, 10, "M"))
        # Tour suivant : compteur 2, extraction par les convertis, croissance en convertis.
        nxt = finish(state=following(state, result, "v5"))
        e0 = final(nxt, "E0")
        self.assertEqual((e0.owner, e0.possession_turns, e0.mp, e0.population), ("M", 2, 22, 11))
        self.assertEqual(converts(nxt), {"E0": ("M", 11)})

    def test_a_neutral_mine_fully_converted_opens_a_counter(self):
        state = setup(war("FM", "M", "N", 32), N={"mining_capacity": 2, "mp": 5})
        result = finish(state=state)
        n = final(result, "N")
        self.assertEqual((type(n), n.owner, n.possession_turns, n.mp), (MiningWorld, "M", 1, 5))
        self.assertIn(Event("capture", "capture_conversion", "N", "M", None), result.events)

    def test_ordinary_capture_of_a_partly_converted_mine_follows_d09(self):
        state = mine_state(war("FP", "P", "E0", 3), converts=(Converts("E0", "M", 4),), E0={"possession_turns": 6})
        result = finish(state=state)
        e0 = final(result, "E0")
        self.assertEqual((e0.owner, e0.possession_turns), ("P", 1))
        self.assertEqual(converts(result), {"E0": ("M", 5)})
        self.assertIn(Event("capture", "capture_ordinaire", "E0", "P", "E"), result.events)
        # Une conversion partielle de la mine est publiée au propriétaire et à M.
        partial = mine_state(war("FM", "M", "E0", 8), E0={"vp": 1})
        result = finish(state=partial)
        self.assertEqual(converts(result), {"E0": ("M", 2)})
        # NBL-D13 : le propriétaire connaît aussi l'activité retenue de sa mine.
        self.assertIs(type(report_worlds(result, "E", partial)["E0"].details), ConvertedActiveIndustryMineDetails)
        self.assertIs(type(report_worlds(result, "M", partial)["E0"].details), ConvertedMiningWorldDetails)

    def test_a_contested_converted_mine_is_neither_neutralized_nor_refused(self):
        # Sans D48, deux camps en guerre neutraliseraient la mine (hors tranche dans la base).
        state = mine_state(war("FM", "M", "E0", 40), war("FP", "P", "E0", 3), E0={"possession_turns": 6})
        result = finish(state=state)
        self.assertEqual((final(result, "E0").owner, final(result, "E0").possession_turns), ("M", 1))
        self.assertFalse(any(e.kind == "neutralisation_monde_dispute" for e in result.events))
        base = replace(players_as_empire(state), converts=None, profile=MINING_CONVENTIONS_PROFILE)
        with before_p3(base.profile), self.assertRaisesRegex(UnsupportedScenario,
                                                             "neutralisation_miniere_hors_tranche"):
            finish(state=base)
        # Depuis NBL-D105 (lot P3), la base neutralise la mine disputée, comme `neutralisation-mines/1`.
        neutral = final(finish(state=base), "E0")
        self.assertEqual((neutral.owner, type(neutral)), (None, World))


class BlockadeTests(unittest.TestCase):
    """Base IV.7 : la flotte de conversion bloque, et NBL-D50 à la prise par conversion."""

    def test_war_vc_on_an_enemy_industrial_world_blockade_and_convert(self):
        # E0 : 10 habitants, 10 industries, 20 MP, 1 VP. 8 VC de M en guerre : 7 UP bloquées.
        state = setup(war("FM", "M", "E0", 8), E0={"industries": 10, "vp": 1})
        result = finish(state=state, draws=Draws(croissance=9))
        self.assertIn(Event("1", "blocage_industriel", "E0", "E", amount=7), result.events)
        self.assertEqual(converts(result), {"E0": ("M", 2)})
        e0 = final(result, "E0")
        self.assertEqual((e0.owner, e0.population, e0.active), ("E", 11, 3))
        # Budget d'E : 3 UP de recherche passent, 4 sont refusées (aperçu sans posture adverse).
        research = Order("e-rech", "E", Action.RESEARCH_DEP, "E0", amount=3)
        self.assertTrue(next(o for o in finish(research, state=state).outcomes if o.id == "e-rech").applied)
        # NBL-D160 (lot P7) : 4 UP tiennent dans le budget d'ouverture (10) ; l'ordre est refusé, pas le tour.
        self.assertEqual(refused(finish(replace(research, amount=4), state=state), "e-rech"), HIDDEN_BUDGET_REFUSAL)

    def test_a_change_of_owner_at_the_capture_step_retakes_the_survey(self):
        cases = {
            # 40 VC : prise par conversion ; 8 VC : capture ordinaire d'un monde non protégé.
            "conversion": (40, "capture_conversion", {"E0": ("M", 10)}),
            "capture ordinaire": (8, "capture_ordinaire", {"E0": ("M", 2)}),
        }
        for label, (vc, kind, expected) in cases.items():
            with self.subTest(label):
                state = setup(war("FM", "M", "E0", vc), E0={"industries": 10})
                result = finish(state=state, draws=Draws(croissance=9))
                self.assertIn(Event("1", "blocage_industriel", "E0", "E", amount=min(vc, 10)), result.events)
                self.assertIn(Event("capture", kind, "E0", "M", "E"), result.events)
                self.assertEqual(converts(result), expected)
                # Les VC de M défendent désormais son monde : aucune industrie bloquée.
                self.assertEqual((final(result, "E0").owner, final(result, "E0").active), ("M", 10))
                # NBL-D55 : la base reprend aussi le relevé ; M y prend E0 par capture ordinaire.
                base = replace(players_as_empire(state), converts=None, profile=MINING_CONVENTIONS_PROFILE)
                settled = final(finish(state=base, draws=Draws(croissance=9)), "E0")
                self.assertEqual((settled.owner, settled.active), ("M", 10))
        # Prise disputée (D48) : les 45 VC de P en guerre dépassent de 5 la défense de M.
        contested = setup(war("FM", "M", "E0", 40), war("FP", "P", "E0", 45), E0={"industries": 10})
        e0 = final(finish(state=contested), "E0")
        self.assertEqual((e0.owner, e0.active), ("M", 5))

    def test_an_industrial_mine_taken_by_conversion_is_blockaded_the_next_turn(self):
        # Scénario A, NBL-D51 : E0, mine industrielle d'E (4 industries, capacité 2),
        # 2 VC d'E en guerre et 9 convertis de M sur 10 (9 unités : 2,25, monde complet).
        state = mine_state(war("FE", "E", "E0", 2), converts=(Converts("E0", "M", 9),), E0={"industries": 4})
        result = finish(state=state)
        self.assertEqual((final(result, "E0").owner, final(result, "E0").possession_turns), ("M", 1))
        nxt_state = following(state, result, "v5")
        nxt = finish(state=nxt_state)
        # Tour 5 sans ordre : les 2 VC d'E bloquent 2 des 4 UP de M (IV.7, poids 1).
        self.assertIn(Event("1", "blocage_industriel", "E0", "M", amount=2), nxt.events)
        # Croissance et extraction ignorent le blocage ; l'activité D13 (4) en perd les
        # 2 UP bloquées, comme un monde ordinaire (IV.7, NBL-D51 révisée le 13 décembre).
        calm = finish(state=replace(nxt_state, fleets=(war("FE", "E", "E0", 2, peaceful=True),)))
        e0 = final(nxt, "E0")
        self.assertEqual((e0.possession_turns, e0.mp, e0.population, e0.active), (2, 22, 11, 2))
        self.assertEqual(replace(e0, active=4), final(calm, "E0"))
        # Le budget du poids 1 vaut 4 − 2 = 2 UP pour M.
        research = Order("m-rech", "M", Action.RESEARCH_DEP, "E0", amount=2)
        self.assertTrue(next(o for o in finish(research, state=nxt_state).outcomes if o.id == "m-rech").applied)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            finish(replace(research, amount=3), state=nxt_state)
        # NBL-D55 : la base relève aussi la mine, avec le même budget de 2 UP ; sans
        # conversion, E y est seul en guerre et reprend E0 à la capture (relevé repris).
        base = replace(players_as_empire(nxt_state), converts=None, profile=MINING_CONVENTIONS_PROFILE,
                       worlds=tuple(replace(w, active=None) if isinstance(w, MiningWorld) else w
                                    for w in nxt_state.worlds))
        settled = finish(state=base)
        self.assertIn(Event("1", "blocage_industriel", "E0", "M", amount=2), settled.events)
        self.assertEqual((final(settled, "E0").owner, final(settled, "E0").active), ("E", 4))
        self.assertEqual(refused(finish(replace(research, amount=3), state=base), "m-rech"), HIDDEN_BUDGET_REFUSAL)

    def test_a_neutral_industrial_mine_taken_by_conversion_resolves_the_next_turn(self):
        # Scénario B : P seul en guerre sur la mine neutre N, M la prend par conversion (D48).
        state = setup(war("FM", "M", "N", 32), war("FP", "P", "N", 3), N={"mining_capacity": 2, "industries": 4})
        result = finish(state=state)
        self.assertEqual(final(result, "N").owner, "M")
        nxt = finish(state=following(state, result, "v5"))
        # Les 32 VC de M défendent la mine (D07) : rien n'est bloqué ; compteur 2.
        self.assertFalse(any(e.kind == "blocage_industriel" for e in nxt.events))
        self.assertEqual((final(nxt, "N").owner, final(nxt, "N").possession_turns), ("M", 2))
        # Sans la flotte de M, les 3 VC de P bloquent 3 UP.
        alone = following(state, result, "v5")
        alone = replace(alone, fleets=tuple(f for f in alone.fleets if f.id != "FM"))
        self.assertIn(Event("1", "blocage_industriel", "N", "M", amount=3), finish(state=alone).events)

    def test_war_vc_on_an_enemy_industrial_mine_are_surveyed(self):
        # NBL-D51 : 8 VC de M sur la mine d'E (4 industries) bloquent ses 4 UP et convertissent.
        state = mine_state(war("FM", "M", "E0", 8), E0={"industries": 4})
        result = finish(state=state)
        self.assertIn(Event("1", "blocage_industriel", "E0", "E", amount=4), result.events)
        self.assertEqual(converts(result), {"E0": ("M", 2)})
        self.assertEqual(refused(finish(Order("e-rech", "E", Action.RESEARCH_DEP, "E0", amount=1), state=state),
                                 "e-rech"), HIDDEN_BUDGET_REFUSAL)
        # NBL-D55 : la base relève aussi la mine ; M, seul en guerre, la prend sans protection.
        base = replace(players_as_empire(state), converts=None, profile=MINING_CONVENTIONS_PROFILE)
        settled = finish(state=base)
        self.assertIn(Event("1", "blocage_industriel", "E0", "E", amount=4), settled.events)
        self.assertEqual((final(settled, "E0").owner, final(settled, "E0").active), ("M", 4))


    def test_a_blockaded_mine_counts_its_active_industries_like_an_ordinary_world(self):
        # NBL-D51 révisée : E0 d'E a 1 VP, 4 industries, 20 MP ; 8 VC de M en guerre
        # dépassent de 7 la défense : les 4 UP sont bloquées (IV.7, R02 p. 18).
        ordinary = setup(war("FM", "M", "E0", 8), E0={"industries": 4, "vp": 1})
        mine = mine_state(war("FM", "M", "E0", 8), E0={"industries": 4, "vp": 1})
        for label, state in (("monde ordinaire", ordinary), ("mine", mine)):
            with self.subTest(label):
                result = finish(state=state)
                self.assertIn(Event("1", "blocage_industriel", "E0", "E", amount=4), result.events)
                e0 = final(result, "E0")
                self.assertEqual((e0.owner, e0.population, e0.active), ("E", 11, 0))
                self.assertEqual(motives(result, "E")["industries_actives"], 0)
                # Le propriétaire reçoit cette activité ; elle limite l'aperçu et le budget suivants.
                nxt_state = following(state, result, "v5")
                order = Order("e-rech", "E", Action.RESEARCH_DEP, "E0", amount=1)
                if label == "mine":
                    # L'activité publiée (0) fixe le budget d'ouverture : le tour lève, comme au dépôt.
                    with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
                        finish(order, state=nxt_state)
                else:
                    # Monde ordinaire : le siège qui reste au poids 1 bloque les 4 UP ; NBL-D160 refuse l'ordre.
                    self.assertEqual(refused(finish(order, state=nxt_state), "e-rech"), HIDDEN_BUDGET_REFUSAL)
                if label == "mine":
                    self.assertEqual(final(result, "E0").mp, 22)  # extraction inchangée (D13)
                    details = report_worlds(result, "E", state)["E0"].details
                    self.assertEqual((type(details), details.active), (ConvertedActiveIndustryMineDetails, 0))
                    review = validate(prior_view("E", nxt_state), PROFILE, (order,))
                    self.assertIn("budget_connu_insuffisant", {d.code for d in review.diagnostics})
        # En paix, la flotte de M ne bloque rien : la mine garde ses 4 industries actives.
        calm = finish(state=mine_state(war("FM", "M", "E0", 8, peaceful=True), E0={"industries": 4, "vp": 1}))
        self.assertEqual((final(calm, "E0").active, motives(calm, "E")["industries_actives"]), (4, 4))

    def test_a_mine_taken_by_conversion_is_surveyed_again_at_the_capture_step(self):
        # NBL-D50 et D51 : M prend la mine E0 (4 industries) par conversion ; les 3 VC de P
        # en guerre sont désormais hostiles à M : 3 des 4 industries sont bloquées.
        state = mine_state(war("FP", "P", "E0", 3), converts=(Converts("E0", "M", 9),), E0={"industries": 4})
        result = finish(state=state)
        e0 = final(result, "E0")
        self.assertEqual((e0.owner, e0.possession_turns, e0.active), ("M", 1, 1))
        nxt = finish(state=following(state, result, "v5"))
        self.assertIn(Event("1", "blocage_industriel", "E0", "M", amount=3), nxt.events)
        # Tour 5 : 11 habitants, 2 MP extraits, D13 donne 4, le blocage en retire 3.
        self.assertEqual((final(nxt, "E0").population, final(nxt, "E0").active), (11, 1))


class EnvelopeTests(unittest.TestCase):
    """R02 § VII.4 et NBL-D48 : le monde converti est pris avec ses flottes vides (D15)."""

    def test_an_envelope_emptied_this_turn_goes_to_the_faith(self):
        # Scénario D' : E vide FE dans les VP d'E0, que la conversion donne à M.
        state = setup(war("FE", "E", "E0", 2), converts=(Converts("E0", "M", 9),), E0={"vp": 1})
        order = Order("e-vp", "E", Action.TRANSFER_VC_TO_VP, "FE", amount=2)
        self.assertIsNotNone(open_game(state).submit("compte-e", 4, (order,)).receipt)
        result = finish(order, state=state)
        self.assertEqual((final(result, "E0").owner, final(result, "E0").vp), ("M", 3))
        self.assertEqual(next(f for f in result.final.fleets if f.id == "FE"), Fleet("FE", "M", "E0", 0, 0, 0, False))
        self.assertEqual([e.kind for e in stage(result, "capture")], ["capture_conversion", "capture_flotte_vide"])
        self.assertIn(Event("capture", "capture_flotte_vide", "FE", "M", "E0"), result.events)
        finish(state=following(state, result, "v5"))
        # Dans la base, l'enveloppe d'E sur son monde protégé ne change pas de mains.
        base = replace(players_as_empire(state), converts=None, profile=MINING_CONVENTIONS_PROFILE)
        self.assertEqual(next(f for f in finish(order, state=base).final.fleets if f.id == "FE").owner, "E")

    def test_an_envelope_left_from_the_previous_turn_goes_to_the_faith(self):
        # Scénario D : même prise, sans ordre ; l'enveloppe en paix passe en guerre chez M (D15).
        state = setup(Fleet("FE", "E", "E0", 0, 0, 0, True), converts=(Converts("E0", "M", 9),), E0={"vp": 1})
        result = finish(state=state)
        self.assertEqual(next(f for f in result.final.fleets if f.id == "FE"), Fleet("FE", "M", "E0", 0, 0, 0, False))
        finish(state=following(state, result, "v5"))

    def test_several_camps_leave_the_envelope_neutral(self):
        # D15 : M (VP du monde converti) et P en guerre : l'enveloppe d'E devient neutre.
        state = setup(Fleet("FE", "E", "E0", 0, 0, 0, True), war("FP", "P", "E0", 3),
                      converts=(Converts("E0", "M", 9),), E0={"vp": 1})
        result = finish(state=state)
        self.assertEqual(final(result, "E0").owner, "M")
        self.assertEqual(next(f for f in result.final.fleets if f.id == "FE"), Fleet("FE", None, "E0", 0, 0, 0, False))
        self.assertIn(Event("capture", "neutralisation_flotte_vide", "FE", "E", "E0"), result.events)
        finish(state=following(state, result, "v5"))


    def test_an_envelope_on_a_blockaded_converted_world_follows_d15(self):
        # M0, entièrement converti et sans protection, a 10 industries ; P y a 3 VC en guerre
        # (3 UP bloquées). L'enveloppe d'E va au seul camp en guerre, P (D15), et M garde M0.
        state = setup(war("FP", "P", "M0", 3), Fleet("FE", "E", "M0", 0, 0, 0, True),
                      converts=(Converts("M0", "M", 10),), M0={"industries": 10})
        result = finish(state=state)
        self.assertIn(Event("1", "blocage_industriel", "M0", "M", amount=3), result.events)
        self.assertEqual(final(result, "M0").owner, "M")
        self.assertIn(Event("capture", "capture_flotte_vide", "FE", "P", "M0"), result.events)
        # L'orbite relevée est reprise à la capture : budget inchangé, 10 − 3 = 7 actives.
        self.assertEqual(final(result, "M0").active, 7)
        finish(state=following(state, result, "v5"))


def faith_swing(key, bound):
    """Conflit de Foi gagné par M (dernière Foi triée) au tour 4, par J (première) ensuite."""
    return bound - 1 if key[1] == 4 else 0


class NoOrderAfterConversionTests(unittest.TestCase):
    """NBL-D52 : la conversion seule ne fait jamais sortir de la tranche, même sans ordre."""

    def three_turns(self, state):
        draws = Draws(conflit_de_foi=faith_swing)
        result = finish(state=state, draws=draws)
        nxt_state = following(state, result, "v5")
        nxt = finish(state=nxt_state, draws=draws)
        third = finish(state=following(nxt_state, nxt, "v6"), draws=draws)
        return result, nxt, third

    def test_a_mine_lost_to_another_faith_is_neutralized(self):
        # Scénario 1 : E0, mine d'E (capacité 2, 20 MP), 10 habitants dont 9 convertis de M ;
        # E y a 12 VC en guerre, J 30 VC en guerre.
        state = mine_state(war("FE", "E", "E0", 12), war("FJ", "J", "E0", 30), converts=(Converts("E0", "M", 9),))
        result, nxt, third = self.three_turns(state)
        # Tour 4 : M (9 + 3 = 12) gagne contre J (8) et prend la mine (D48, D50).
        self.assertEqual((final(result, "E0").owner, final(result, "E0").possession_turns), ("M", 1))
        # Tour 5, sans ordre : J (8) gagne contre M (10 + 3 = 13) ; E et J en guerre se
        # disputent le monde partiellement converti, qui est neutralisé (neutralisation-mines/1).
        self.assertIn(Event("conversion", "conflit_de_foi", "E0", "J", amount=8), nxt.events)
        self.assertIn(Event("capture", "neutralisation_monde_dispute", "E0", "M"), nxt.events)
        e0 = final(nxt, "E0")
        self.assertIs(type(e0), World)
        self.assertEqual((e0.owner, e0.population, e0.mp, e0.mining_capacity), (None, 10, 20, 2))
        self.assertEqual(converts(nxt), {"E0": ("J", 8)})
        # Sans D52, le tour 5 sortait de la tranche.
        self.assertFalse(any(e.kind == "extraction_mp" and e.subject == "E0" for e in nxt.events))
        # Tour 6, sans ordre : J seul convertit tout E0 et ouvre un compteur à 1 (D50).
        e0 = final(third, "E0")
        self.assertEqual((type(e0), e0.owner, e0.possession_turns, e0.mp), (MiningWorld, "J", 1, 20))

    def test_an_envelope_under_a_lost_faith_follows_d15(self):
        # Scénario 2 : E0 d'E, 1 VP, l'enveloppe FE d'E en paix ; 9 convertis de M, 20 VC de J.
        state = setup(Fleet("FE", "E", "E0", 0, 0, 0, True), war("FJ", "J", "E0", 20),
                      converts=(Converts("E0", "M", 9),), E0={"vp": 1})
        result, nxt, third = self.three_turns(state)
        # Tour 4 : M l'emporte, E0 passe à M ; M (VP) et J en guerre : FE devient neutre (D15).
        self.assertEqual(final(result, "E0").owner, "M")
        self.assertIn(Event("capture", "neutralisation_flotte_vide", "FE", "E", "E0"), result.events)
        # Tour 5, sans ordre : J l'emporte (5 convertis) ; M garde E0 protégé et FE reste
        # neutre, au lieu du refus `enveloppe_plusieurs_camps_hors_tranche`.
        self.assertEqual(converts(nxt), {"E0": ("J", 5)})
        self.assertEqual(final(nxt, "E0").owner, "M")
        self.assertEqual(next(f for f in nxt.final.fleets if f.id == "FE"), Fleet("FE", None, "E0", 0, 0, 0, False))
        self.assertFalse([e for e in stage(nxt, "capture") if e.subject == "FE"])
        # Tour 6 : J convertit tout E0 et le prend avec son VP ; seul camp en guerre, il prend FE.
        self.assertEqual((final(third, "E0").owner, final(third, "E0").vp), ("J", 1))
        self.assertIn(Event("capture", "capture_flotte_vide", "FE", "J", "E0"), third.events)

    def test_worlds_without_converts_keep_the_base_guards(self):
        # Sans convertis ni conflit, la mine disputée suit la base : hors tranche avant le lot P3,
        # neutralisée depuis NBL-D105, comme dans la base et dans `neutralisation-mines/1`.
        # Le VT de J en guerre ne convertit pas (§ VI.4.2) mais compte comme camp armé (§ VII.4).
        state = mine_state(war("FP", "P", "E0", 12), war("FJ", "J", "E0", 0, vt=1))
        with before_p3(state.profile), self.assertRaisesRegex(UnsupportedScenario,
                                                              "neutralisation_miniere_hors_tranche"):
            finish(state=state)
        result = finish(state=state)
        self.assertIsNone(final(result, "E0").owner)
        self.assertIn(Event("capture", "neutralisation_monde_dispute", "E0", "E"), result.events)


class MiningWorkforceTests(unittest.TestCase):
    """NBL-D13 raccordé : une mine prise par conversion ne sort pas de la tranche ensuite."""

    def test_extraction_limits_the_active_industries_of_a_converted_mine(self):
        # E0 : mine d'E, 10 industries, 10 habitants dont 9 convertis de M. Prise au tour 4.
        state = mine_state(converts=(Converts("E0", "M", 9),), E0={"industries": 10})
        result = finish(state=state)
        self.assertEqual(final(result, "E0").owner, "M")
        nxt_state = following(state, result, "v5")
        nxt = finish(state=nxt_state)
        # Tour 5 : 11 habitants, 2 MP extraits, 11 − 2 = 9 industries actives (D13).
        e0 = final(nxt, "E0")
        self.assertEqual((e0.population, e0.mp, e0.active), (11, 22, 9))
        # La base refusait ce décompte (main-d'œuvre minière hors tranche) ; depuis NBL-D89 (lot P4),
        # elle applique D13 à la mise au point et trouve la même activité.
        base = replace(players_as_empire(nxt_state), converts=None, profile=MINING_CONVENTIONS_PROFILE,
                       worlds=tuple(replace(w, active=None) if isinstance(w, MiningWorld) else w
                                    for w in nxt_state.worlds))
        self.assertEqual(final(finish(state=base), "E0").active, 9)
        # Le propriétaire connaît l'activité retenue, qui limite son budget suivant.
        details = report_worlds(nxt, "M", nxt_state)["E0"].details
        self.assertEqual((type(details), details.active, details.converts), (ConvertedActiveIndustryMineDetails, 9, 11))
        # Le point de reprise relit ce détail publié à l'identique.
        intel = report_worlds(nxt, "M", nxt_state)["E0"]
        payload = json.loads(json.dumps(intel, default=_checkpoint._encode_extra))
        self.assertEqual(_checkpoint._decode(WorldIntel, payload), intel)
        third = following(nxt_state, nxt, "v6")
        research = Order("m-rech", "M", Action.RESEARCH_DEP, "E0", amount=9)
        self.assertTrue(next(o for o in finish(research, state=third).outcomes if o.id == "m-rech").applied)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            finish(replace(research, amount=10), state=third)


class PopulationTests(unittest.TestCase):
    def test_opening_surpopulation_is_drawn_pro_rata(self):
        # 14 habitants pour un plafond de 10, dont 7 convertis : 4 excédentaires.
        state = setup(converts=(Converts("E0", "M", 7),), E0={"population": 14, "cap": 10, "vp": 1})
        converted = Draws(surpopulation_categorie=lambda key, bound: bound - 1, surpopulation=0,
                          arrondi_conversion=3)
        result = finish(state=state, draws=converted)
        opening = next(w for w in result.phase("initialisation").worlds if w.id == "E0")
        self.assertEqual(opening.population, 10)
        self.assertIn(Event("initialisation", "mortalite_convertis", "E0", "M", amount=4), result.events)
        self.assertIn(Event("initialisation", "mortalite_surpopulation", "E0", "E", amount=4), result.events)
        self.assertEqual(converts(result), {"E0": ("M", 3)})  # 3 unités → 0,75, tirage défavorable
        labels = [key[3] for key, _ in converted.keys if key[2] == "initialisation"]
        self.assertEqual(labels, ["surpopulation_categorie", "surpopulation"] * 4)
        # Catégorie non convertie et survie : personne ne meurt.
        spared = finish(state=state, draws=Draws(surpopulation_categorie=0, surpopulation=1, arrondi_conversion=3))
        self.assertEqual(next(w for w in spared.phase("initialisation").worlds if w.id == "E0").population, 14)

    def test_without_converts_opening_keys_are_unchanged(self):
        draws = Draws(surpopulation=1)
        finish(state=setup(E0={"population": 12, "cap": 10}), draws=draws)
        self.assertEqual([key for key, _ in draws.keys if key[2] == "initialisation"],
                         [("conversion", 4, "initialisation", "surpopulation", "E0", i) for i in range(2)])

    def test_surpopulation_can_leave_a_world_fully_converted_then_captured(self):
        state = setup(converts=(Converts("E0", "M", 10),), E0={"population": 12, "cap": 10})
        result = finish(state=state, draws=Draws(surpopulation_categorie=0, surpopulation=0))
        self.assertEqual((final(result, "E0").owner, converts(result)), ("M", {"E0": ("M", 10)}))
        self.assertIn(Event("capture", "capture_conversion", "E0", "M", "E"), result.events)

    def test_a_world_emptied_by_surpopulation_loses_owner_and_converts(self):
        state = setup(converts=(Converts("E0", "M", 2),), E0={"population": 4, "cap": 0})
        result = finish(state=state, draws=Draws(surpopulation_categorie=0, surpopulation=0))
        self.assertEqual((final(result, "E0").owner, final(result, "E0").population), (None, 0))
        self.assertEqual(result.converts, ())

    def test_d46_deposit_takes_the_worst_opening_losses(self):
        state = setup(converts=(Converts("E0", "M", 7),),
                      E0={"population": 14, "cap": 10, "industries": 10, "vp": 1})
        view = prior_view("E", state)
        worst = Draws(surpopulation_categorie=0, surpopulation=0)
        for amount in range(1, 8):
            order = Order("e", "E", Action.EMIGRATE, "E0", "N", amount)
            review = validate(view, PROFILE, (order,))
            with self.subTest(amount=amount):
                # 7 non-convertis dont 4 peuvent mourir : 3 au plus.
                self.assertEqual(review.accepted, amount <= 3,
                                 [d.code for d in review.diagnostics])
                if review.accepted:
                    finish(order, state=state, draws=worst)
                else:
                    self.assertIn("emigration_de_convertis_hors_tranche", {d.code for d in review.diagnostics})
                    with self.assertRaisesRegex(UnsupportedScenario, "emigration_de_convertis_hors_tranche"):
                        finish(order, state=state, draws=worst)


def open_game(state):
    """Partie ouverte sur l'instantané, avec les rapports publiés du tour précédent."""
    reports = []
    for p in state.players:
        view = prior_view(p.id, state)
        seen = {w.id for w in view.worlds}
        reports.append(PublishedReport(view, tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt)
                                                   for f in state.fleets
                                                   if f.owner != p.id and f.world in seen)))
    members = {"compte-" + p.id.lower(): p.id for p in state.players}
    app = GameTurns(members, reports, clock=lambda: H - TICK, mode=Mode.AUTOMATED)
    app.open(state, H)
    return app


class RefusalTests(unittest.TestCase):
    def game(self, state):
        return open_game(state)

    def test_missionary_fire_is_refused_at_deposit_and_resolution(self):
        state = setup(war("FM", "M", "E0", 4), war("FP", "P", "E0", 2), E0={"vp": 1})
        app = self.game(state)
        for action in (Action.FIRE, Action.CONDITIONAL_FIRE):
            order = Order("m-tir", "M", action, "FM", "FP")
            with self.subTest(action=action):
                refused = app.submit("compte-m", 4, (order,))
                self.assertIsNone(refused.receipt)
                self.assertIn("tir_du_missionnaire_hors_tranche", {d.code for d in refused.review.diagnostics})
                with self.assertRaisesRegex(UnsupportedScenario, "tir_du_missionnaire_hors_tranche"):
                    finish(order, state=state)

    def test_missionary_protection_fire_is_refused_on_both_sides(self):
        # Base `mines-conventions/1` : le tir sur protections est raccordé, mais ses
        # destructions coûteraient des points au Missionnaire (R02 § VI.4 p. 29).
        state = setup(war("FM", "M", "E0", 4), E0={"vp": 1})
        order = Order("m-prot", "M", Action.FIRE_PROTECTIONS, "FM")
        refused = self.game(state).submit("compte-m", 4, (order,))
        self.assertIsNone(refused.receipt)
        self.assertIn("tir_du_missionnaire_hors_tranche", {d.code for d in refused.review.diagnostics})
        with self.assertRaisesRegex(UnsupportedScenario, "tir_du_missionnaire_hors_tranche"):
            finish(order, state=state)
        # Le brouillon ne le propose qu'aux autres classes.
        offered = {c.action for c in choices(prior_view("M", state), "E0", PROFILE, own_role="missionnaire")}
        self.assertNotIn(Action.FIRE_PROTECTIONS, offered)
        self.assertIn(Action.SET_PEACE, offered)
        other = replace(state, fleets=(war("FP", "P", "E0", 4),))
        self.assertIn(Action.FIRE_PROTECTIONS,
                      {c.action for c in choices(prior_view("P", other), "E0", PROFILE, own_role="empereur")})

    def test_protection_fire_on_a_converted_world_kills_no_population(self):
        # Seuls VI et VP sont détruits : aucun martyr possible dans ce profil.
        state = setup(war("FP", "P", "E0", 6), E0={"vp": 2}, converts=(Converts("E0", "M", 4),))
        order = Order("p-prot", "P", Action.FIRE_PROTECTIONS, "FP")
        self.assertIsNotNone(self.game(state).submit("compte-p", 4, (order,)).receipt)
        result = finish(order, state=state)
        self.assertTrue(any(e.kind == "perte_vp_combat" for e in result.events))
        self.assertEqual(next(w for w in result.phase("14").worlds if w.id == "E0").population, 10)
        self.assertEqual(converts(result)["E0"], ("M", 5))

    def test_war_on_an_enemy_industrial_world_is_accepted_and_resolved(self):
        # Parité : la mise en guerre sur place est acceptée au dépôt et résolue (IV.7).
        state = setup(war("FM", "M", "E0", 8, peaceful=True), E0={"industries": 10, "vp": 1})
        order = Order("m-guerre", "M", Action.SET_WAR, "FM")
        self.assertIsNotNone(self.game(state).submit("compte-m", 4, (order,)).receipt)
        result = finish(order, state=state)
        self.assertIn(Event("1", "blocage_industriel", "E0", "E", amount=7), result.events)
        self.assertEqual(converts(result), {"E0": ("M", 2)})

    def test_fire_on_a_missionary_fleet_is_resolved_without_martyrs(self):
        state = setup(war("FM", "M", "E0", 4), war("FP", "P", "E0", 2), E0={"vp": 1},
                      converts=(Converts("E0", "M", 4),))
        order = Order("p-tir", "P", Action.FIRE, "FP", "FM")
        self.assertIsNotNone(self.game(state).submit("compte-p", 4, (order,)).receipt)
        result = finish(order, state=state)
        self.assertLess(next(f for f in result.final.fleets if f.id == "FM").vc, 4)
        # Seuls des vaisseaux sont perdus ; la population et ses convertis restent.
        self.assertEqual(final(result, "E0").population, 11)

    def test_out_of_slice_orders_are_refused_on_both_sides(self):
        state = setup(war("FM", "M", "E0", 4), E0={"vp": 1})
        app = self.game(state)
        for order in (Order("p", "M", Action.FIRE_PROTECTIONS, "FM"), Order("x", "E", Action.PLUNDER_WORLD, "E0")):
            account = "compte-" + order.player.lower()
            with self.subTest(action=order.action):
                self.assertIsNone(app.submit(account, 4, (order,)).receipt)
                with self.assertRaises(UnsupportedScenario):
                    finish(order, state=state)

    def test_d46_still_refuses_emigrating_converts(self):
        state = setup(converts=(Converts("E0", "M", 7),), E0={"industries": 10, "vp": 1})
        order = Order("e", "E", Action.EMIGRATE, "E0", "N", 4)
        app = self.game(state)
        self.assertIn("emigration_de_convertis_hors_tranche",
                      {d.code for d in app.submit("compte-e", 4, (order,)).review.diagnostics})
        with self.assertRaisesRegex(UnsupportedScenario, "emigration_de_convertis_hors_tranche"):
            finish(order, state=state)
        self.assertIsNotNone(app.submit("compte-e", 4, (replace(order, amount=3),)).receipt)


# Refus propres au Missionnaire : aucun ne doit lever à la résolution d'un lot accepté.
MISSIONARY_CODES = frozenset(("capture_par_conversion_hors_tranche", "emigration_de_convertis_hors_tranche",
                              "tir_du_missionnaire_hors_tranche", "convertis_au_dela_de_la_population"))


def random_state(rng, seed):
    """Petite galaxie : mines et mondes industriels, convertis et flottes de Missionnaires."""
    ids = [f"W{i}" for i in range(rng.randint(3, 5))]
    links = {ident: set() for ident in ids}
    for i, ident in enumerate(ids):  # anneau, plus une corde éventuelle
        other = ids[(i + 1) % len(ids)]
        links[ident].add(other), links[other].add(ident)
    a, b = rng.sample(ids, 2)
    links[a].add(b), links[b].add(a)
    owners = ("M", "J", "E", "P")
    worlds, converts = [], []
    for ident in ids:
        owner = rng.choice((None,) + owners)
        population = rng.randint(1, 12) if owner else rng.randint(0, 12)
        world = World(ident, tuple(sorted(links[ident])), (1, 2), owner, population,
                      population + rng.randint(0, 6), rng.choice((0, 0, 3, 10)), rng.randint(0, 15),
                      rng.choice((0, 0, 1, 3)), rng.choice((0, 0, 1)), rng.choice((0, 0, 1)))
        if owner and world.mining_capacity:
            world = MiningWorld(*(getattr(world, f.name) for f in fields(World)),
                                possession_turns=rng.randint(0, 8))
        worlds.append(world)
        if population and rng.random() < 0.5:
            faith = rng.choice(("M", "J"))
            count = rng.randint(1, population)
            if count == population and owner != faith:
                count -= 1
            if count:
                converts.append(Converts(ident, faith, count))
    fleets = []
    for n in range(rng.randint(1, 5)):
        owner = rng.choice(("M", "M", "J", "E", "P"))
        vc, vt = rng.choice((0, 1, 4, 8, 20, 40)), rng.randint(0, 2)
        fleets.append(Fleet(f"F{n}", owner, rng.choice(ids), vc or 1, vt, 0,
                            rng.random() < (0.2 if owner in ("M", "J") else 0.6)))
    return Snapshot(f"hasard-{seed}", 4, "v4", PROFILE, 12, PLAYERS_ALEA, tuple(worlds), tuple(fleets),
                    converts=tuple(converts))


PLAYERS_ALEA = (player("E", "empereur"), player("J", "missionnaire"), player("M", "missionnaire"),
                player("P", "empereur"))


def random_orders(rng, state, ident):
    own = [f for f in state.fleets if f.owner == ident]
    worlds = {w.id: w for w in state.worlds}
    orders = []

    def add(*args, **kwargs):
        orders.append(Order(f"{ident.lower()}-{len(orders)}", ident, *args, **kwargs))
    for f in own:
        roll = rng.random()
        if roll < 0.2:
            add(Action.SET_PEACE if not f.peaceful else Action.SET_WAR, f.id)
        elif roll < 0.4:
            add(Action.MOVE, f.id, rng.choice(worlds[f.world].links))
        elif roll < 0.55:
            targets = [g.id for g in state.fleets if g.world == f.world and g.owner not in (ident, None)]
            if targets:
                add(rng.choice((Action.FIRE, Action.CONDITIONAL_FIRE)), f.id, rng.choice(targets))
        elif roll < 0.6:
            add(Action.FIRE_PROTECTIONS, f.id)
    for w in state.worlds:
        if w.owner == ident and rng.random() < 0.3:
            add(Action.EMIGRATE, w.id, rng.choice(w.links), rng.randint(1, 3))
        if w.owner == ident and rng.random() < 0.2:
            add(Action.RESEARCH_DEP, w.id, amount=rng.randint(1, 3))
    return tuple(orders)


def seeded_draws(seed):
    def source(key, bound):
        digest = sha256(repr((seed, key)).encode()).digest()
        return int.from_bytes(digest[:8], "big") % bound
    return source


def outcome_of(state, orders, seed):
    try:
        return finish(*orders, state=state, draws=seeded_draws(seed)), None
    except (UnsupportedScenario, InvalidTurn) as error:
        return None, f"{type(error).__name__}:{error}"


class AcceptedBatchesTests(unittest.TestCase):
    """Non-régression : un lot accepté au dépôt n'ajoute aucun refus de résolution à la base."""

    def test_random_states_never_raise_beyond_the_base(self):
        rng = random.Random(20261212)
        stats = Counter()
        for seed in range(400):
            state = random_state(rng, seed)
            app = open_game(state)
            batch = []
            for p in state.players:
                orders = random_orders(rng, state, p.id)
                submission = app.submit("compte-" + p.id.lower(), 4, orders)
                if submission.receipt is not None:
                    batch.extend(orders)
                else:
                    stats["lots_refuses"] += 1
            result, refusal = outcome_of(state, tuple(batch), seed)
            base_state = replace(players_as_empire(state), converts=None, profile=MINING_CONVENTIONS_PROFILE)
            _, base_refusal = outcome_of(base_state, tuple(batch), seed)
            with self.subTest(seed=seed, refusal=refusal, base=base_refusal):
                if refusal is not None:
                    self.assertNotIn(refusal.split(":", 1)[1], MISSIONARY_CODES)
                    # Seules les limites de la base restent : elle refuse aussi ce lot gelé
                    # (D50 peut faire passer l'étape de capture, puis une autre garde de la base).
                    self.assertIsNotNone(base_refusal)
                    stats["refus_de_la_base"] += 1
                    stats["meme_refus"] += refusal == base_refusal
                    continue
                stats["base_refuse_m3_resout"] += base_refusal is not None
                stats["resolus"] += 1
                kinds = Counter((e.kind, isinstance(final(result, e.subject), MiningWorld))
                                for e in result.events if e.phase == "capture" and e.kind == "capture_conversion")
                stats["prises_de_mines"] += kinds[("capture_conversion", True)]
                stats["prises_par_conversion"] += sum(kinds.values())
                stats["blocages"] += sum(e.kind == "blocage_industriel" for e in result.events)
                stats["conversions"] += sum(e.kind == "conversion" for e in result.events)
        # Le tirage couvre bien les cas visés, et la plupart des tours se résolvent.
        self.assertGreater(stats["resolus"], 150, stats)
        for key in ("prises_de_mines", "prises_par_conversion", "blocages", "conversions", "lots_refuses"):
            self.assertGreater(stats[key], 0, (key, stats))


def envelope_state(rng, seed):
    """Variante de `random_state` : mines industrielles, protections, enveloppes vides."""
    state = random_state(rng, seed)
    worlds = []
    for w in state.worlds:
        changes = {}
        if w.owner and rng.random() < 0.4:
            changes["vp"] = w.vp + rng.randint(0, 2)
        if w.mining_capacity and rng.random() < 0.6:
            changes["industries"] = rng.choice((2, 4, 10))
        worlds.append(replace(w, **changes))
    fleets = list(state.fleets)
    for n in range(rng.randint(0, 3)):
        owner = rng.choice((None, "M", "J", "E", "P"))
        fleets.append(Fleet(f"V{n}", owner, rng.choice(worlds).id, 0, 0, 0, owner is not None and rng.random() < 0.5))
    return replace(state, worlds=tuple(worlds), fleets=tuple(fleets))


def envelope_orders(rng, state, ident):
    """`random_orders` plus des transferts qui peuvent vider une flotte."""
    orders = list(random_orders(rng, state, ident))
    worlds = {w.id: w for w in state.worlds}
    for f in state.fleets:
        if f.owner != ident or not f.vc or rng.random() > 0.5:
            continue
        mates = [g.id for g in state.fleets if g.world == f.world and g.owner is not None and g.id != f.id]
        roll = rng.random()
        if worlds[f.world].owner == ident and roll < 0.6:
            action = Action.TRANSFER_VC_TO_VP if roll < 0.4 else Action.TRANSFER_VC_TO_VI
            orders.append(Order(f"{ident.lower()}-t{len(orders)}", ident, action, f.id, amount=f.vc))
        elif mates:
            orders.append(Order(f"{ident.lower()}-t{len(orders)}", ident, Action.TRANSFER_VC, f.id,
                                rng.choice(mates), f.vc))
    return tuple(orders)


def base_of(state):
    """Base `mines-conventions/1` du même instantané : sans convertis, Missionnaires en Empereurs.

    La base n'a pas D13 : l'activité enregistrée d'une mine est oubliée (budget d'ouverture
    sans décompte précédent), comme pour une mine amorcée.
    """
    return replace(players_as_empire(state), converts=None, profile=MINING_CONVENTIONS_PROFILE,
                   worlds=tuple(replace(w, active=None) if isinstance(w, MiningWorld) else w
                                for w in state.worlds))


# Limites de la base à l'étape de capture : la base s'arrête au premier monde fautif ;
# M3 passe les mondes entièrement convertis (NBL-D48) et peut s'arrêter sur un autre.
BASE_CAPTURE_STEP = frozenset((
    "enveloppe_tierce_sur_monde_protege_hors_tranche", "enveloppe_plusieurs_camps_hors_tranche",
    "enveloppe_protection_neutre_hors_tranche", "enveloppe_monde_sans_population_hors_tranche",
    "posture_enveloppe_capturee_hors_tranche", "neutralisation_miniere_hors_tranche",
))


def refusal_code(refusal):
    return refusal.split(":", 1)[1] if refusal is not None else None


def faith_state(rng, seed):
    """Variante d'`envelope_state` : convertis plus fréquents et duels de Foi.

    Sur un ou deux mondes, souvent des mines sans protection, M et J ont des VC en
    guerre, parfois avec un Empereur en guerre et une enveloppe vide : les conflits
    de Foi des tours suivants, sans ordre, peuvent y faire passer le monde d'une Foi
    à l'autre, le rendre partiellement converti et disputé.
    """
    state = envelope_state(rng, seed)
    worlds = list(state.worlds)
    conv = {c.world: c for c in state.converts}
    for w in worlds:
        if w.population and w.id not in conv and rng.random() < 0.5:
            faith = rng.choice(("M", "J"))
            count = rng.randint(1, w.population)
            if count == w.population and w.owner != faith:
                count -= 1
            if count:
                conv[w.id] = Converts(w.id, faith, count)
    fleets = list(state.fleets)
    for n in range(rng.randint(1, 4)):
        fleets.append(Fleet(f"G{n}", rng.choice(("M", "J", "E", "P")), rng.choice(worlds).id,
                            rng.choice((1, 4, 8, 12, 20, 30, 40)), rng.randint(0, 1), 0, rng.random() < 0.15))
    for n, w in enumerate(rng.sample(worlds, rng.randint(1, 2))):
        index = worlds.index(w)
        if w.owner and not isinstance(w, MiningWorld) and rng.random() < 0.6:
            data = {f.name: getattr(w, f.name) for f in fields(World)}
            data.update(mining_capacity=rng.choice((1, 2, 3)), industries=rng.choice((0, 2, 4)))
            w = MiningWorld(**data, possession_turns=rng.randint(0, 6))
        if rng.random() < 0.5:
            w = replace(w, vp=0, vi=0)
        worlds[index] = w
        for faith in ("M", "J"):
            fleets.append(Fleet(f"D{n}{faith}", faith, w.id, rng.choice((4, 8, 12, 20, 30)), 0, 0, False))
        if rng.random() < 0.7:
            fleets.append(Fleet(f"D{n}X", rng.choice(("E", "P")), w.id, rng.choice((1, 3, 12)), 0, 0, False))
        if rng.random() < 0.5:
            fleets.append(Fleet(f"D{n}V", rng.choice(("E", "P", "M", "J")), w.id, 0, 0, 0, rng.random() < 0.5))
    population = {w.id: w for w in worlds}
    # Un monde entièrement converti appartient à sa Foi (invariant de M2).
    conv = {k: c for k, c in conv.items() if c.count < population[k].population or population[k].owner == c.faith}
    return replace(state, worlds=tuple(worlds), fleets=tuple(fleets),
                   converts=tuple(sorted(conv.values(), key=lambda c: c.world)))


class ThreeTurnTests(unittest.TestCase):
    """Critère du lot M3 : aucun refus imputable à M3 ; aucun refus d'un tour sans ordre (NBL-D52)."""

    def test_three_turns_the_last_two_without_orders_are_never_refused(self):
        rng = random.Random(20261213)
        stats = Counter()
        for seed in range(2000):
            state = faith_state(rng, seed)
            app = open_game(state)
            batch = []
            # Un tour 4 sur deux est joué sans ordre : plus de galaxies atteignent les tours 5 et 6.
            for p in state.players if seed % 2 else ():
                orders = envelope_orders(rng, state, p.id)
                if app.submit("compte-" + p.id.lower(), 4, orders).receipt is not None:
                    batch.extend(orders)
                    stats["transferts"] += sum(o.action in (Action.TRANSFER_VC, Action.TRANSFER_VC_TO_VP,
                                                            Action.TRANSFER_VC_TO_VI) for o in orders)
            result, refusal = outcome_of(state, tuple(batch), seed)
            _, base_refusal = outcome_of(base_of(state), tuple(batch), seed)
            # Base d'avant le lot P3 (NBL-D105), qui refusait les enveloppes et la mine disputée
            # que D52 tranche : elle ne sert qu'à compter les tours que M3 résolvait seul.
            with before_p3(state.profile):
                _, old_base_refusal = outcome_of(base_of(state), tuple(batch), seed)
            with self.subTest(seed=seed, turn=4, refusal=refusal, base=base_refusal):
                # Tour 4 avec ordres : M3 ne refuse que ce que la base refuse aussi.
                if refusal is not None:
                    code, base_code = refusal_code(refusal), refusal_code(base_refusal)
                    self.assertNotIn(code, MISSIONARY_CODES)
                    self.assertIsNotNone(base_refusal)
                    self.assertTrue(code == base_code or {code, base_code} <= BASE_CAPTURE_STEP)
                    stats["tour_4_refus_de_la_base"] += 1
            if refusal is not None:
                continue
            stats["tour_4_resolus"] += 1
            stats["tour_4_base_refuse_m3_resout"] += old_base_refusal is not None
            current = state
            for turn, revision in ((5, "v5"), (6, "v6")):
                current = following(current, result, revision)
                result, refusal = outcome_of(current, (), seed)
                with self.subTest(seed=seed, turn=turn, refusal=refusal):
                    # Tours 5 et 6 sans ordre : la conversion seule ne fait jamais lever la résolution.
                    self.assertIsNone(refusal)
                if refusal is not None:
                    break
                stats[f"tour_{turn}_resolus"] += 1
                mines = {w.id for w in current.worlds if isinstance(w, MiningWorld)}
                owners = {w.id: w.owner for w in current.worlds}
                stats["prises_par_conversion"] += sum(e.kind == "capture_conversion" for e in result.events)
                stats["conflits_de_foi"] += sum(e.kind == "conflit_de_foi" for e in result.events)
                stats["foi_supplantee"] += sum(e.kind == "convertis_perdus" for e in result.events)
                stats["mines_neutralisees"] += sum(e.kind == "neutralisation_monde_dispute" and e.subject in mines
                                                   for e in result.events)
                stats["enveloppes_d15"] += sum(e.kind in ("capture_flotte_vide", "neutralisation_flotte_vide")
                                               for e in result.events)
                stats["blocages_de_mines"] += sum(e.kind == "blocage_industriel" and e.subject in mines
                                                  for e in result.events)
                stats["mines_bloquees_actives_reduites"] += sum(
                    w.active < min(w.industries, w.mp, w.population) for w in result.final.worlds
                    if isinstance(w, MiningWorld) and w.owner is not None and w.id in mines)
                stats["mondes_changeant_de_mains"] += sum(owners[w.id] != w.owner for w in result.final.worlds)
        self.assertGreater(stats["tour_6_resolus"], 800, stats)
        self.assertEqual(stats["tour_6_resolus"], stats["tour_4_resolus"], stats)
        for key in ("prises_par_conversion", "conflits_de_foi", "foi_supplantee", "mines_neutralisees",
                    "enveloppes_d15", "blocages_de_mines", "mines_bloquees_actives_reduites", "transferts",
                    "mondes_changeant_de_mains",
                    "tour_4_base_refuse_m3_resout"):
            self.assertGreater(stats[key], 0, (key, stats))


class VisibilityTests(unittest.TestCase):
    """NBL-D49, avec des comparaisons entre joueurs et des assertions négatives."""

    def test_former_owner_learns_the_loss_without_any_fleet(self):
        state = setup(war("FM", "M", "E0", 40), E0={"vp": 2})
        result = finish(state=state)
        report = project_report(result, prior_view("E", state))
        e0 = next(w for w in report.knowledge.worlds if w.id == "E0")
        self.assertEqual(e0.seen_turn, 4)
        self.assertEqual(e0.details, ConvertedWorldDetails("M", 10, 20, 0, 20, 0, 2, 0, 10, "M"))
        self.assertIn("E0", report.captures)
        # Un tiers qui ne voit pas E0 n'apprend rien.
        p = project_report(result, prior_view("P", state))
        self.assertNotIn("E0", p.captures)
        self.assertIsNone(next((w for w in p.knowledge.worlds if w.id == "E0"), WorldIntel("E0")).details)

    def test_capture_profile_losses_without_conversion_keep_their_visibility(self):
        # Hors conversion, la perte ordinaire reste traitée comme dans la base.
        state = setup(war("FP", "P", "E0", 3))
        report = project_report(finish(state=state), prior_view("E", state))
        self.assertNotIn("E0", report.captures)

    def test_missionary_is_informed_by_his_converts(self):
        state = setup(converts=(Converts("E0", "M", 4),), E0={"vp": 1})
        result = finish(state=state)
        m = report_worlds(result, "M", state)
        self.assertEqual(m["E0"].details, ConvertedWorldDetails("E", 11, 20, 0, 20, 0, 1, 0, 5, "M"))
        self.assertIs(type(report_worlds(result, "E", state)["E0"].details), ConvertedIndustryWorldDetails)
        for ident in ("J", "P"):
            with self.subTest(player=ident):
                self.assertIsNone(report_worlds(result, ident, state).get("E0", WorldIntel("E0")).details)

    def test_losing_faith_is_informed_of_the_lost_converts(self):
        state = setup(war("FM", "M", "N", 240), converts=(Converts("N", "J", 40),),
                      N={"population": 100, "cap": 100})
        result = finish(state=state, draws=Draws(conflit_de_foi=9))
        # J n'a plus de convertis sur N mais en apprend l'état final (NBL-D49).
        self.assertEqual(report_worlds(result, "J", state)["N"].details,
                         ConvertedWorldDetails("M", 100, 100, 0, 20, 0, 0, 0, 60, "M"))  # M seul en guerre prend N.
        self.assertIsNone(report_worlds(result, "K", state).get("N", WorldIntel("N")).details)

    def test_hidden_conversions_do_not_change_other_reports(self):
        base = setup(converts=(Converts("E0", "M", 3),), E0={"vp": 1})
        variants = (
            setup(converts=(Converts("E0", "M", 4),), E0={"vp": 1}),
            setup(war("FM", "M", "E0", 40), E0={"vp": 1}),
            setup(E0={"vp": 1}),
        )
        for ident in ("J", "K", "P"):
            reference = project_report(finish(state=base), prior_view(ident, base))
            for variant in variants:
                with self.subTest(player=ident, fleets=variant.fleets, converts=variant.converts):
                    self.assertEqual(project_report(finish(state=variant), prior_view(ident, variant)), reference)


class ReplayTests(unittest.TestCase):
    def test_replay_and_input_order(self):
        state = setup(war("FM", "M", "M0", 6), war("FJ", "J", "N", 9), war("FE", "E", "E0", 2, peaceful=True),
                      converts=(Converts("E0", "M", 3),), E0={"vp": 1})
        orders = (Order("m-saut", "M", Action.MOVE, "FM", "E0"), Order("e-guerre", "E", Action.SET_WAR, "FE"),
                  Order("j-paix", "J", Action.SET_PEACE, "FJ"))
        first = finish(*orders, state=state, draws=Draws(arrondi_conversion=1))
        self.assertEqual(first, finish(*orders, state=state, draws=Draws(arrondi_conversion=1)))
        self.assertEqual(first, finish(*reversed(orders), state=state, draws=Draws(arrondi_conversion=1)))
        self.assertEqual([d.key[3:5] for d in first.draws if d.key[2] == "conversion"],
                         [("arrondi_conversion", "E0:M")])


class DurableTests(unittest.TestCase):
    def test_checkpoint_round_trip_and_next_turn(self):
        state = setup(war("FM", "M", "E0", 8, peaceful=True), converts=(Converts("E0", "M", 3),), E0={"vp": 1})
        reports = tuple(PublishedReport(prior_view(p.id, state)) for p in state.players)
        members = {"compte-" + p.id.lower(): p.id for p in state.players}
        now = [H - TICK]
        app = GameTurns(members, reports, clock=lambda: now[0], mode=Mode.AUTOMATED)
        app.open(state, H)
        self.assertIsNotNone(app.submit("compte-m", 4, (Order("m-guerre", "M", Action.SET_WAR, "FM"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, Draws(arrondi_conversion=0))
        result = app._publication._resolved[4].result
        self.assertEqual(converts(result), {"E0": ("M", 6)})  # 3 + 8 = 11 unités → 2,75 → 3
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        e0 = {w.id: w for w in restored.report("compte-e", 4).knowledge.worlds}["E0"]
        self.assertEqual((type(e0.details), e0.details.converts, e0.details.faith),
                         (ConvertedIndustryWorldDetails, 6, "M"))
        restored.open(following(state, result, "v5"), H + timedelta(days=7))

    def test_existing_payload_shapes_are_unchanged(self):
        m1 = replace(STATE, profile=MISSIONARY_POSSESSION_PROFILE, converts=None)
        self.assertNotIn("converts", _checkpoint._encode_extra(m1))
        self.assertEqual(_checkpoint._encode_extra(STATE)["converts"], ())


class PilotTests(unittest.TestCase):
    def test_pilot_produces_converts_over_two_turns(self):
        start = dossier()
        now = [H - TICK]
        clock = lambda: now[0]
        to_war = tuple(Order(f"guerre-{i}", "A", Action.SET_WAR, f"48-{i}") for i in range(1, 5))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "conversion.sqlite3"
            with provision_pilot(path, start, PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                receipt = game.submit("compte-a", 1, to_war)
                self.assertIsNotNone(receipt.receipt, receipt.review.diagnostics)
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                # 4 VC en guerre sur son monde de départ : exactement 1 converti.
                own = {w.id: w for w in game.report("compte-a").knowledge.worlds}["48"]
                self.assertEqual((type(own.details), own.details.converts, own.details.faith),
                                 (ConvertedIndustryWorldDetails, 1, "A"))
                self.assertEqual(dict(game.report("compte-a").score.motives),
                                 {"mondes_possedes": 5, "mondes_convertis": 0, "convertis": 0})
                self.assertNotIn("'faith'", repr(asdict(game.report("compte-b"))))
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual(nxt.converts, (Converts("48", "A", 1),))
                now[0] = H + timedelta(days=7) - TICK
                game.open(nxt, H + timedelta(days=7))
                self.assertIsNotNone(game.submit("compte-a", 2, ()).receipt)
                now[0] = H + timedelta(days=7)
                batch = game.close(2)
                game.prepare_seed(2, "43" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(2)
            with DurableGame_reopen(path, clock) as game:
                game.publish(2)
                final_turn = next_snapshot(game, 2, "p3")
                # 1 converti + 4 VC = 5 unités : 1 ou 2 nouveaux convertis.
                self.assertIn(final_turn.converts, ((Converts("48", "A", 2),), (Converts("48", "A", 3),)))


if __name__ == "__main__":
    unittest.main()
