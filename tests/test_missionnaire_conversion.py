"""Troisième lot du Missionnaire : profil `missionnaire-conversion/1`.

R02 § VI.4.2 pp. 30–31 (conversion automatique, conflit de Foi, capture d'un
monde entièrement converti avec ses protections), § VII.3.4 p. 43 (flottes en
paix), § VII.4 pp. 44–45 (conditions de capture), § VIII.1 p. 47 (étapes
« Conversion » puis « Capture »), § IV.6 p. 21 (surpopulation au prorata N / C),
§ VI.4.3 p. 31 (les convertis informent le Missionnaire) ; interprétation A3 ;
NBL-D45 à NBL-D49.
"""

from dataclasses import asdict, fields, replace
from datetime import timedelta
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.coloniser import (
    CAPTURE_PROFILE, MISSIONARY_CONVERSION_PROFILE, MISSIONARY_CONVERTS_PROFILE, MISSIONARY_POSSESSION_PROFILE,
    Action, CombatPlayer, Converts, Event, Fleet, FrozenOrders, MiningWorld, ObservationResearchPlayer, Order, Snapshot,
    UnsupportedScenario, World, action_supported, resolve_turn,
)
from nebula.conversion import faith_probabilities
from nebula.knowledge import (
    ConvertedIndustryMineDetails, ConvertedIndustryWorldDetails, ConvertedMiningWorldDetails, ConvertedWorldDetails,
    IndustryWorldDetails, Knowledge, OwnPosturedFleet, TotalFleet, WorldDetails, WorldIntel, project_report, validate,
)
from nebula.local_pilot import next_snapshot, provision_pilot
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from test_missionnaire_possession import DurableGame_reopen, dossier
from test_turns import H, REFEREE, TICK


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
        entry = index.get(w.id)
        if w.owner == ident:
            observed = (ConvertedIndustryWorldDetails(*details, role, entry.count, entry.faith) if entry
                        else IndustryWorldDetails(*details, role))
        else:
            observed = ConvertedWorldDetails(*details, entry.count, entry.faith) if entry else WorldDetails(*details)
        intel.append(WorldIntel(w.id, state.turn - 1, w.links, None, observed))
    return Knowledge(state.game, ident, state.turn - 1, 3, tuple(intel), fleets)


def report_worlds(result, ident, state):
    return {w.id: w for w in project_report(result, prior_view(ident, state)).knowledge.worlds}


def following(state, result, revision):
    return replace(state, turn=state.turn + 1, revision=revision, worlds=result.final.worlds,
                   fleets=result.final.fleets, converts=result.converts,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players))


class ConversionProfileTests(unittest.TestCase):
    def test_profile_is_the_capture_base_plus_the_missionary_chain(self):
        import nebula.coloniser as engine

        def enabled(profile):
            return {name for name in dir(engine) if name.endswith("_supported")
                    and name not in ("action_supported", "probe_cargo_supported")
                    and getattr(engine, name)(profile)}
        missionary = {"missionary_possession_supported", "missionary_converts_supported",
                      "missionary_conversion_supported"}
        self.assertEqual(enabled(PROFILE), enabled(CAPTURE_PROFILE) | missionary)
        self.assertNotIn("missionary_conversion_supported", enabled(MISSIONARY_CONVERTS_PROFILE))
        self.assertNotIn("capture_supported", enabled(MISSIONARY_CONVERTS_PROFILE))
        # Aucun chemin de la base ne tue de population : ni tir sur les protections
        # ou les populations, ni robots, ni bombe, ni pillage, ni cadeau de monde.
        for action in (Action.FIRE_PROTECTIONS, Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.PLUNDER_WORLD,
                       Action.GIFT_WORLD, Action.GIFT_FLEET, Action.LOAD_TREASURE):
            self.assertFalse(action_supported(PROFILE, action), action)
        self.assertTrue(action_supported(PROFILE, Action.SET_WAR))

    def test_without_missionary_effects_the_turn_matches_the_capture_profile(self):
        empire = replace(setup(war("FP", "P", "E0", 3), war("FE", "E", "N", 2), N={"population": 7},
                               E0={"cap": 8}),
                         players=tuple(p for p in PLAYERS if p.role == "empereur"),
                         worlds=tuple(w if w.owner not in ("J", "K", "M") else replace(w, owner="E")
                                      for w in setup(N={"population": 7}, E0={"cap": 8}).worlds))
        orders = (Order("e-guerre", "E", Action.SET_WAR, "FE"),)
        m3 = finish(*orders, state=empire)
        base = finish(*orders, state=replace(empire, profile=CAPTURE_PROFILE, converts=None))
        self.assertIsNone(base.converts)
        self.assertEqual(m3.converts, ())
        self.assertEqual((m3.phases, m3.events, m3.draws, m3.outcomes, m3.scores),
                         (base.phases, base.events, base.draws, base.outcomes, base.scores))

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

    def test_ordinary_capture_keeps_the_converts_of_a_partly_converted_world(self):
        state = setup(war("FP", "P", "E0", 3), converts=(Converts("E0", "M", 4),))
        result = finish(state=state)
        self.assertEqual(final(result, "E0").owner, "P")
        self.assertEqual(converts(result), {"E0": ("M", 5)})
        self.assertIn(Event("capture", "capture_ordinaire", "E0", "P", "E"), result.events)

    def test_an_owned_mine_is_not_captured_by_conversion(self):
        mine = MiningWorld(*(getattr(WORLDS[0], f.name) for f in fields(World)), possession_turns=3)
        mine = replace(mine, mining_capacity=2, vp=1)
        state = setup(war("FM", "M", "E0", 40))
        state = replace(state, worlds=tuple(mine if w.id == "E0" else w for w in state.worlds))
        with self.assertRaisesRegex(UnsupportedScenario, "capture_par_conversion_hors_tranche"):
            finish(state=state)
        # Une conversion partielle de la mine est publiée au propriétaire et à M.
        partial = replace(state, fleets=(war("FM", "M", "E0", 8),))
        result = finish(state=partial)
        self.assertEqual(converts(result), {"E0": ("M", 2)})
        self.assertIs(type(report_worlds(result, "E", partial)["E0"].details), ConvertedIndustryMineDetails)
        self.assertIs(type(report_worlds(result, "M", partial)["E0"].details), ConvertedMiningWorldDetails)
        neutral_mine = setup(war("FM", "M", "N", 32), N={"mining_capacity": 2})
        with self.assertRaisesRegex(UnsupportedScenario, "capture_par_conversion_hors_tranche"):
            finish(state=neutral_mine)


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


class RefusalTests(unittest.TestCase):
    def game(self, state):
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
