"""Lot C3 de la cargaison de populations : profil `cargaison-populations/2`, déclarations « CP : j », « NCP : j »,
« DP : j », « NDP : j », chargement et déchargement sur le monde d'autrui, chargements concurrents.

R02 § V.3 pp. 23–24 (« Pour charger une cargaison, il faut être propriétaire du monde. Si le monde ne vous
appartient pas, il faut que le propriétaire du monde vous ait déclaré chargeur » ; pour décharger des populations,
« être propriétaire du monde, soit avoir été déclaré déchargeur de populations par le propriétaire du monde, soit
être en présence d'un monde n'ayant aucune population »), § VII.3.3 p. 42 (déclarations), § VIII.1 pp. 46–47
(déclarations « immédiatement actives » au poids 1 ; déchargements au poids 5 « comptées comme des populations
émigrées » ; chargements au poids 13, puis « Résolution des conflits lors du chargement »). NBL-D119 à NBL-D124.
"""

from collections import Counter
from dataclasses import asdict, replace
from datetime import timedelta
import random
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula.coloniser import (
    CATALOGUE, POPULATION_CARGO_PROFILE, POPULATION_DECLARATIONS, POPULATION_RIGHTS_PROFILE, Action, InvalidTurn,
    Order, action_supported, resolve_turn,
)
from nebula.drafts import choices, published_recipients
from nebula.knowledge import carried_population
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode, TurnFlowError
import test_cargaison_populations as c1
import test_robotron_combat as r2
from test_missionnaire_conversion import seeded_draws, war
from test_turns import H, TICK


PROFILE = POPULATION_RIGHTS_PROFILE
BASE = POPULATION_CARGO_PROFILE
LOAD, UNLOAD = Action.LOAD_POPULATION, Action.UNLOAD_POPULATION
CP, NCP = Action.GRANT_LOAD_POPULATION, Action.REVOKE_LOAD_POPULATION
DP, NDP = Action.GRANT_UNLOAD_POPULATION, Action.REVOKE_UNLOAD_POPULATION
# Carte de R7 (voir `test_cargaison_populations`) : E0 (Empereur E), J0 et K0 (Robotrons J et K) humains, 10
# habitants, plafond 20 ; M0 (Robotron M) et P0 (Empereur P) robotisés ; N neutre (8 humains). CAR 1 pour tous.
STATE = replace(c1.STATE, game="cargaison-declarations", profile=PROFILE, population_loading_grants=(),
                population_unloading_grants=())


def setup(*fleets, cargo=(), cp=(), dp=(), state=STATE, **worlds):
    state = c1.setup(*fleets, cargo=cargo, state=state, **worlds)
    return replace(state, population_loading_grants=tuple(sorted(set(cp))),
                   population_unloading_grants=tuple(sorted(set(dp))))


def declare(ident, player, action, target):
    return Order(ident, player, action, player, target)


finish, refusal = c1.finish, c1.refusal
load, unload, cargo, population, kinds, reason = c1.load, c1.unload, c1.cargo, c1.population, c1.kinds, c1.reason


def met(state, ident):
    """Rencontres publiées : propriétaires des flottes étrangères sur les orbites de ses flottes (constat mutuel)."""
    orbits = {f.world for f in state.fleets if f.owner == ident and f.vc + f.vt}
    return tuple(sorted({f.owner for f in state.fleets
                         if f.owner not in (None, ident) and f.world in orbits and f.vc + f.vt}))


def report(ident, state):
    published = r2.view(ident, state)
    return replace(published, knowledge=replace(published.knowledge, encounters=met(state, ident)))


def open_game(state, clock=None):
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players},
                    tuple(report(p.id, state) for p in state.players),
                    clock=clock or (lambda: H - TICK), mode=Mode.AUTOMATED)
    app.open(state, H)
    return app


def submitted(state, player, *orders):
    return open_game(state).submit("compte-" + player.lower(), state.turn, orders).review


def deposit(state, player, *orders):
    return {d.code for d in submitted(state, player, *orders).diagnostics if d.severity == "erreur"}


def conditions(state, player, *orders):
    return {d.code for d in submitted(state, player, *orders).diagnostics if d.severity == "condition"}


def following(state, result):
    return r2.following(state, result, f"v{state.turn + 1}")


# --- Profil et instantané ----------------------------------------------------------------------------------


class ProfileTests(unittest.TestCase):
    def test_profile_is_c2_plus_the_declarations(self):
        self.assertEqual(r2.enabled(PROFILE), r2.enabled(BASE) | {"robotron_population_rights_supported",
                                                                  "population_rights_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)} | POPULATION_DECLARATIONS)
        for action in (Action.GRANT_LOAD_MP, Action.DECLARE_PLUNDERER, Action.EMIGRATE_CONVERTS):
            self.assertFalse(action_supported(PROFILE, action))
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n != "COMPLETE_PROFILE"] + [engine.Profile()]
        self.assertGreater(len(profiles), 96)
        for profile in profiles:
            # Le lot C4 (`cargaison-populations/3`, NBL-D125) reprend ce profil.
            if profile not in (PROFILE, engine.POPULATION_CAPTURE_PROFILE, engine.ROBOT_CARGO_PROFILE, engine.WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.population_rights_supported(profile))
                    self.assertFalse(engine.robotron_population_rights_supported(profile))
                    self.assertFalse(any(action_supported(profile, a) for a in POPULATION_DECLARATIONS))
        self.assertEqual({a: (CATALOGUE[a].phase, CATALOGUE[a].historical, CATALOGUE[a].exclusive)
                          for a in POPULATION_DECLARATIONS},
                         {CP: ("1", "CP : j", False), NCP: ("1", "NCP : j", False),
                          DP: ("1", "DP : j", False), NDP: ("1", "NDP : j", False)})

    def test_registers_are_required_here_and_refused_elsewhere(self):
        fe = war("FE", "E", "E0", 3, 2, True)
        self.assertIsNone(refusal(setup(fe)))
        for name in ("population_loading_grants", "population_unloading_grants"):
            with self.subTest(registre=name):
                self.assertEqual(refusal(replace(setup(fe), **{name: None})),
                                 "declarations_chargeurs_populations_invalides")
                self.assertEqual(refusal(replace(c1.setup(fe), **{name: ()})),
                                 "declarations_chargeurs_populations_invalides")
                for forged in ((("E", "E"),), (("E", "X"),), (("J", "E"), ("E", "J")), (("E", "J"), ("E", "J"))):
                    self.assertEqual(refusal(replace(setup(fe), **{name: forged})),
                                     "declarations_chargeurs_populations_invalides")
        # Dans `cargaison-populations/1`, les déclarations restent hors tranche.
        state = c1.setup(war("FE", "E", "E0", 3, 2, True))
        self.assertEqual(refusal(state, declare("g", "E", CP, "J")), "ordre_hors_tranche")


# --- Déclarations (poids 1) --------------------------------------------------------------------------------


class DeclarationTests(unittest.TestCase):
    def test_declarations_persist_until_revoked(self):
        # § VII.3.3 p. 42 : « CP : j », « DP : j », annulées par « NCP : j », « NDP : j ».
        state = setup(war("FE", "E", "E0", 3, 2, True))
        result = finish(declare("a", "E", CP, "J"), declare("b", "E", DP, "K"), declare("c", "J", DP, "E"),
                        state=state)
        self.assertEqual(result.population_loading_grants, (("E", "J"),))
        self.assertEqual(result.population_unloading_grants, (("E", "K"), ("J", "E")))
        # Persistance : le tour suivant sans ordre garde les droits.
        state = following(state, result)
        result = finish(state=state)
        self.assertEqual((result.population_loading_grants, result.population_unloading_grants),
                         ((("E", "J"),), (("E", "K"), ("J", "E"))))
        # Retirer la charge ne retire pas la décharge ; un retrait sans droit ne change rien.
        state = following(state, result)
        result = finish(declare("a", "E", NCP, "J"), declare("b", "J", NCP, "K"), state=state)
        self.assertEqual((result.population_loading_grants, result.population_unloading_grants),
                         ((), (("E", "K"), ("J", "E"))))
        self.assertEqual(kinds(result, "retirer_chargeur_population"), [("J", "E", None, None)])

    def test_targets_and_contradictions(self):
        state = setup(war("FE", "E", "E0", 3, 2, True))
        result = finish(declare("a", "E", CP, "E"), declare("b", "E", CP, "X"), state=state)
        self.assertEqual((reason(result, "a"), reason(result, "b")),
                         ("destinataire_non_autorise", "destinataire_non_autorise"))
        self.assertEqual(result.population_loading_grants, ())
        with self.assertRaisesRegex(InvalidTurn, "declarations_contradictoires"):
            finish(declare("a", "E", CP, "J"), declare("b", "E", NCP, "J"), state=state)
        # « CP : J » et « NDP : J » portent sur deux droits distincts.
        self.assertIsNone(refusal(state, declare("a", "E", CP, "J"), declare("b", "E", NDP, "J")))

    def test_deposit_requires_a_published_encounter(self):
        # J (FJ) et E (FE) se sont rencontrés sur E0 ; K, jamais.
        state = setup(war("FE", "E", "E0", 3, 2, True), war("FJ", "J", "E0", 2))
        self.assertEqual(deposit(state, "E", declare("a", "E", CP, "J"), declare("b", "E", DP, "J")), set())
        for target in ("K", "E", "X"):
            with self.subTest(cible=target):
                self.assertIn("destinataire_non_autorise", deposit(state, "E", declare("a", "E", CP, target)))
        self.assertIn("declarations_contradictoires",
                      deposit(state, "E", declare("a", "E", CP, "J"), declare("b", "E", NCP, "J")))
        # Brouillon : les rencontres publiées sont les destinataires.
        knowledge = report("E", state).knowledge
        recipients = published_recipients(knowledge, None, PROFILE)
        self.assertEqual(recipients, ("J",))
        self.assertEqual(published_recipients(knowledge, None, BASE), ())
        self.assertEqual({c.action for c in choices(knowledge, None, PROFILE, recipients=recipients)},
                         POPULATION_DECLARATIONS)


# --- Monde d'autrui ----------------------------------------------------------------------------------------


class ForeignWorldTests(unittest.TestCase):
    def test_declared_loader_loads_on_the_world_of_another(self):
        # FJ (J, 4 VC) sur E0 (E, 10 habitants).
        fj = war("FJ", "J", "E0", 4)
        result = finish(load("c", "J", "FJ"), state=setup(fj))
        self.assertEqual((cargo(result), reason(result, "c")), ({}, "autorisation_chargement_populations_requise"))
        result = finish(load("c", "J", "FJ"), state=setup(fj, cp=(("E", "J"),)))
        self.assertEqual((cargo(result), population(result, "13", "E0")), ({"FJ": 4}, 6))
        self.assertEqual(kinds(result, "chargement_populations"), [("FJ", "J", "E0", 4)])
        # Le droit de décharger ne donne pas celui de charger ; un droit de K ne vaut pas chez E.
        for grants in ({"dp": (("E", "J"),)}, {"cp": (("K", "J"),)}, {"cp": (("J", "E"),)}):
            self.assertEqual(reason(finish(load("c", "J", "FJ"), state=setup(fj, **grants)), "c"),
                             "autorisation_chargement_populations_requise")
        # Déclarations « immédiatement actives » (§ VIII.1 p. 46) : le droit vaut dès le tour de la déclaration,
        # et le retrait aussi.
        result = finish(declare("g", "E", CP, "J"), load("c", "J", "FJ"), state=setup(fj))
        self.assertEqual(cargo(result), {"FJ": 4})
        result = finish(declare("g", "E", NCP, "J"), load("c", "J", "FJ"), state=setup(fj, cp=(("E", "J"),)))
        self.assertEqual(cargo(result), {})
        # Un monde neutre ne donne aucun droit.
        result = finish(load("c", "J", "FN"), state=setup(war("FN", "J", "N", 4), cp=(("E", "J"),)))
        self.assertEqual(reason(result, "c"), "possession_au_poids_13_requise")

    def test_declared_unloader_unloads_as_emigrants(self):
        # FJ (J) porte 4 non-convertis sur E0 (E, 10 habitants) ; ils deviennent des habitants de E0, qui reste à E.
        fj = war("FJ", "J", "E0", 4)
        state = setup(fj, cargo=(("FJ", 4),), dp=(("E", "J"),))
        result = finish(unload("d", "J", "FJ"), state=state)
        e0 = next(w for w in result.phase("5").worlds if w.id == "E0")
        self.assertEqual((cargo(result), e0.population, e0.owner), ({}, 14, "E"))
        self.assertEqual(kinds(result, "dechargement_populations"), [("FJ", "J", "E0", 4)])
        result = finish(unload("d", "J", "FJ"), state=setup(fj, cargo=(("FJ", 4),), cp=(("E", "J"),)))
        self.assertEqual((cargo(result), reason(result, "d")),
                         ({"FJ": 4}, "autorisation_dechargement_populations_requise"))
        # Monde neutre : lot C4 (prise du monde), refus motivé à la résolution et refus au dépôt.
        neutral = setup(war("FN", "J", "N", 4), cargo=(("FN", 4),), dp=(("E", "J"),))
        self.assertEqual(reason(finish(unload("d", "J", "FN"), state=neutral), "d"), "possession_au_poids_5_requise")
        self.assertIn("cargaison_populations_monde_neutre_hors_tranche", deposit(neutral, "J", unload("d", "J", "FN")))
        self.assertIn("cargaison_populations_monde_neutre_hors_tranche", deposit(neutral, "J", load("c", "J", "FN")))

    def test_arrival_limit_on_the_world_of_another(self):
        # § IV.6 p. 21 : E0 à 18 habitants, plafond 20 : 12 déchargés passent (30), 13 lèvent ; le dépôt de J
        # refuse au pire cas (population publiée, sans perte d'ouverture).
        fj = war("FJ", "J", "E0", 20)
        ok = setup(fj, cargo=(("FJ", 12),), dp=(("E", "J"),), E0={"population": 18})
        self.assertEqual(population(finish(unload("d", "J", "FJ"), state=ok), "5", "E0"), 30)
        self.assertEqual(deposit(ok, "J", unload("d", "J", "FJ")), set())
        over = setup(fj, cargo=(("FJ", 13),), dp=(("E", "J"),), E0={"population": 18})
        self.assertEqual(refusal(over, unload("d", "J", "FJ")), "surpopulation_a_l_arrivee")
        self.assertIn("surpopulation_a_l_arrivee", deposit(over, "J", unload("d", "J", "FJ")))
        # Sans droit, le déchargement est refusé à la résolution : le tour se résout.
        self.assertIsNone(refusal(replace(over, population_unloading_grants=()), unload("d", "J", "FJ")))

    def test_deposit_on_the_world_of_another(self):
        state = setup(war("FJ", "J", "E0", 4), war("FK", "J", "M0", 4), cargo=(("FJ", 2), ("FK", 2)))
        self.assertEqual(deposit(state, "J", load("c", "J", "FJ")), set())
        self.assertEqual(deposit(state, "J", unload("d", "J", "FJ")), set())
        self.assertIn("autorisation_chargement_populations_a_verifier", conditions(state, "J", load("c", "J", "FJ")))
        self.assertIn("autorisation_dechargement_populations_a_verifier",
                      conditions(state, "J", unload("d", "J", "FJ")))
        # Monde robotisé d'autrui (M0) : pas de non-convertis ; décharger des humains reste hors tranche (R8, R9).
        self.assertIn("aucun_non_converti_sur_monde_robotise", deposit(state, "J", load("c", "J", "FK")))
        self.assertIn("dechargement_sur_monde_robotise_hors_tranche", deposit(state, "J", unload("d", "J", "FK")))
        # Brouillon : chargement et déchargement proposés sur le monde d'autrui, sous condition.
        knowledge = report("J", state).knowledge
        offered = {(c.action, c.subject, c.conditional_loading) for c in choices(knowledge, "E0", PROFILE)}
        self.assertTrue({(LOAD, "FJ", True), (UNLOAD, "FJ", True)} <= offered, offered)
        self.assertFalse({c.action for c in choices(knowledge, "E0", BASE)} & {LOAD, UNLOAD})


# --- Chargements concurrents (poids 13) --------------------------------------------------------------------


class ContentionTests(unittest.TestCase):
    def test_owner_and_declared_loader_share_the_world(self):
        # E0 : 10 habitants, 9 chargeables. FE (E, 3 VC + 2 VT, place 5) et FJ (J, 8 VC, place 8) demandent
        # 13 : 9 × 5/13 = 3,46 et 9 × 8/13 = 5,54 ; le reste va au plus fort (J) : 3 et 6. Aucun tirage.
        state = setup(war("FE", "E", "E0", 3, 2, True), war("FJ", "J", "E0", 8), cp=(("E", "J"),))
        result = finish(load("c", "E", "FE"), load("d", "J", "FJ"), state=state)
        self.assertEqual((cargo(result), population(result, "13", "E0")), ({"FE": 3, "FJ": 6}, 1))
        self.assertFalse([d for d in result.draws if d.key[2] == "13"])
        # Le propriétaire ne passe pas avant (NBL-D29) ; x reste un plafond : 2 et 7 demandés, 2 et 7 chargés.
        result = finish(load("c", "E", "FE", 2), load("d", "J", "FJ", 7), state=state)
        self.assertEqual((cargo(result), population(result, "13", "E0")), ({"FE": 2, "FJ": 7}, 1))
        # Les demandes refusées (sans droit) ne réduisent pas la part des autres.
        result = finish(load("c", "E", "FE"), load("d", "J", "FJ"), state=replace(state, population_loading_grants=()))
        self.assertEqual(cargo(result), {"FE": 5})

    def test_fleets_of_one_player_share_its_part(self):
        # Deux flottes de E (5 VC chacune) sur E0 : 9 chargeables pour 10 demandés ; à égalité de reste, un tirage
        # départage les flottes, jamais l'ordre de dépôt ni l'identifiant d'ordre.
        state = setup(war("FE", "E", "E0", 5), war("FF", "E", "E0", 5))
        self.assertEqual(c1.refusal(replace(state, profile=BASE, population_loading_grants=None,
                                            population_unloading_grants=None),
                                    load("c", "E", "FE"), load("d", "E", "FF")),
                         "chargements_populations_concurrents_hors_tranche")
        result = finish(load("c", "E", "FE"), load("d", "E", "FF"), state=state, draws=seeded_draws(0))
        draws = [d for d in result.draws if d.key[2] == "13"]
        self.assertEqual([d.key[3] for d in draws],
                         ["prorata-plus-forts-restes/1/chargements_populations_flottes/E"])
        self.assertEqual(sorted(cargo(result).values()), [4, 5])
        swapped = finish(load("d", "E", "FE"), load("c", "E", "FF"), state=state, draws=seeded_draws(0))
        self.assertEqual(cargo(swapped), cargo(result))
        # Avec J déclaré chargeur : agrégation par joueur, puis répartition entre ses flottes. 9 chargeables,
        # E demande 10 et J 8 : 9 × 10/18 = 5 et 9 × 8/18 = 4.
        three = setup(war("FE", "E", "E0", 5), war("FF", "E", "E0", 5), war("FJ", "J", "E0", 8),
                      cp=(("E", "J"),))
        result = finish(load("a", "E", "FE"), load("b", "E", "FF"), load("c", "J", "FJ"), state=three)
        loaded = cargo(result)
        self.assertEqual((loaded["FE"] + loaded["FF"], loaded["FJ"], population(result, "13", "E0")), (5, 4, 1))
        self.assertEqual(deposit(three, "E", load("a", "E", "FE"), load("b", "E", "FF")), set())

    def test_mp_first_then_shared_populations(self):
        # § VIII.1 p. 47 : MP puis populations. FJ (J, 5 VC) charge 3 MP (droit de MP absent : refus motivé)
        # puis des populations dans la place restante.
        state = setup(war("FE", "E", "E0", 3, 2, True), war("FJ", "J", "E0", 5), cp=(("E", "J"),), E0={"mp": 20})
        result = finish(Order("m", "E", Action.LOAD_MP, "FE", None, 3), load("c", "E", "FE"),
                        load("d", "J", "FJ"), state=state)
        # Place après les MP : FE 2, FJ 5 ; 7 demandés pour 9 chargeables.
        self.assertEqual(cargo(result), {"FE": 2, "FJ": 5})


# --- Visibilité, reprise, rejeu ----------------------------------------------------------------------------


class FlowTests(unittest.TestCase):
    def test_registers_are_private_and_checkpointed(self):
        state = setup(war("FE", "E", "E0", 3, 2, True), war("FJ", "J", "E0", 4))
        now = [H - TICK]
        app = open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-e", 4, (declare("g", "E", CP, "J"),)).receipt)
        self.assertIsNotNone(app.submit("compte-j", 4, (load("c", "J", "FJ"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual((result.population_loading_grants, cargo(result)), ((("E", "J"),), {"FJ": 4}))
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        # NBL-D123 : ni le registre ni la déclaration n'apparaissent dans un rapport ; J ne voit que sa cargaison.
        for account in ("compte-e", "compte-j", "compte-k"):
            published = repr(asdict(app.report(account)))
            self.assertNotIn("chargeur_population", published)
            self.assertNotIn("population_loading_grants", published)
        own = {f.id: f for f in app.report("compte-j").knowledge.own_fleets}
        self.assertEqual(carried_population(own["FJ"]), 4)
        self.assertNotIn("'FJ', 4", repr(asdict(app.report("compte-e"))))
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(4)), result)
        text = payload if isinstance(payload, str) else payload.decode()
        original = '"population_loading_grants":[["E","J"]]'
        self.assertEqual(text.count(original), 1)
        for changed in ('"population_loading_grants":[]', '"population_loading_grants":[["E","K"]]'):
            forged = text.replace(original, changed, 1)
            with self.assertRaises(ValueError):
                _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)
        # Un chargement sur le monde d'autrui sans droit dans le résultat est une contrefaçon.
        forged = text.replace('"population_loading_grants":[["E","J"]]', '"population_loading_grants":[]')
        forged = forged.replace('{"kind":"declarer_chargeur_population"', '{"kind":"x"', 1)
        with self.assertRaises(ValueError):
            _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)
        nxt = following(state, result)
        with self.assertRaisesRegex(TurnFlowError, "declarations_chargeurs_populations_differentes_du_resultat"):
            restored.open(replace(nxt, population_loading_grants=()), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))

    def test_older_profiles_keep_their_payload(self):
        # Points de reprise et empreinte du lot gelé d'avant C3 : champs absents quand ils valent None.
        state = c1.setup(war("FE", "E", "E0", 3, 2, True))
        app = r2.open_game(state)
        app.submit("compte-e", 4, ())
        text = str(_checkpoint.capture(app, {}))
        self.assertNotIn("population_loading_grants", text)
        self.assertNotIn("population_unloading_grants", text)
        self.assertEqual(_checkpoint._encode_extra(STATE)["population_loading_grants"], ())
        self.assertNotIn("population_loading_grants", _checkpoint._encode_extra(state))


# --- Tirage : générateurs C1 et C2 étendus aux droits et au monde d'autrui ----------------------------------


def rights_state(rng, seed):
    """Départ de `cargo_state` (C1) dans `cargaison-populations/2`, avec des droits tirés (un sens sur quatre)."""
    state = c1.cargo_state(rng, seed)
    ids = sorted(p.id for p in state.players)
    pairs = [(a, b) for a in ids for b in ids if a != b]
    return replace(state, game=f"c3-{seed}", profile=PROFILE,
                   population_loading_grants=tuple(p for p in pairs if rng.random() < 0.25),
                   population_unloading_grants=tuple(p for p in pairs if rng.random() < 0.25))


def rights_orders(rng, state, ident):
    """Lot de `combat_orders` (C2), plus des chargements et déchargements de ses flottes sur les mondes d'autrui
    (souvent avec droit), plusieurs flottes sur un même monde, et des déclarations « CP », « NCP », « DP »,
    « NDP » vers d'autres joueurs, rencontrés ou non, parfois contradictoires (refus attendus au dépôt)."""
    orders = list(c1.combat_orders(rng, state, ident))
    busy = {(o.action, o.subject) for o in orders}
    owners = {w.id: w.owner for w in state.worlds}
    carried = {e.fleet: e.count for e in state.population_cargo or ()}
    out = []
    for f in state.fleets:
        if f.owner != ident or owners.get(f.world) in (None, ident):
            continue
        if (LOAD, f.id) not in busy and rng.random() < 0.5:
            out.append(load(f"{ident.lower()}-e{len(out)}", ident, f.id,
                            None if rng.random() < 0.5 else rng.randint(1, 12)))
        if (UNLOAD, f.id) not in busy and carried.get(f.id) and rng.random() < 0.5:
            out.append(unload(f"{ident.lower()}-e{len(out)}", ident, f.id,
                              None if rng.random() < 0.6 else rng.randint(1, carried[f.id])))
    others = sorted(p.id for p in state.players if p.id != ident)
    for _ in range(rng.choice((0, 0, 1, 2, 3))):
        action = rng.choice((CP, CP, DP, DP, NCP, NDP))
        out.append(declare(f"{ident.lower()}-d{len(out)}", ident, action, rng.choice(others)))
    orders += out
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def check_turn(stats, state, result, app):
    """Contrôles de C1 et C2 (`test_cargaison_populations.check_turn`), puis ceux de C3.

    Chaque chargement (poids 13) et déchargement (poids 5) se fait sur un monde de l'auteur ou d'un joueur qui l'a
    déclaré ; registres = ouverture + déclarations du lot gelé ; partage : chaque flotte reçoit sa demande
    (min(x, place après les MP)) sauf si la population chargeable est épuisée (un habitant reste) ; aucun registre
    ni déclaration dans un rapport (NBL-D123).
    """
    c1.check_turn(stats, state, result, app)
    resolved = app._publication._resolved[result.turn]
    orders = resolved.batch.orders
    stats["registre_incoherent_c3"] += not _checkpoint._valid_result_population_rights(state, orders, result)
    frame13 = result.phase("13")
    worlds13 = {w.id: w for w in frame13.worlds}
    fleets13 = {f.id: f for f in frame13.fleets}
    cars = {p.id: p.car for p in result.players}
    events = {e.subject: e for e in result.events if e.kind == "chargement_populations"}
    unloads = Counter()
    for e in result.events:
        if e.kind == "dechargement_populations":
            unloads[e.subject] += e.amount
    opening = {e.fleet: e.count for e in state.population_cargo or ()}
    per_world = Counter()
    for o in orders:
        if o.action is not LOAD or o.subject not in events:
            continue
        e = events[o.subject]
        f = fleets13[o.subject]
        per_world[e.target] += 1
        before = opening.get(f.id, 0) - unloads[f.id]
        room = f.vc + f.vt * cars[f.owner] - f.cargo_mp - before
        request = min(room, o.amount if o.amount is not None else room)
        stats["partage_incoherent_c3"] += e.amount > request or (
            e.amount < request and worlds13[e.target].population != 1)
        if worlds13[e.target].owner != o.player:
            stats["chargements_chez_autrui"] += 1
    stats["mondes_charges_par_plusieurs_flottes"] += sum(n > 1 for n in per_world.values())
    stats["mondes_charges_par_plusieurs_joueurs"] += sum(
        len({e.player for e in events.values() if e.target == w}) > 1 for w in per_world)
    frame5 = {w.id: w.owner for w in result.phase("5").worlds}
    stats["dechargements_chez_autrui"] += sum(
        e.kind == "dechargement_populations" and frame5.get(e.target) != e.player for e in result.events)
    stats["declarations_appliquees"] += sum(e.kind in {a.value for a in POPULATION_DECLARATIONS}
                                            for e in result.events)
    for p in state.players:
        published = repr(asdict(app.report("c-" + p.id)))
        stats["fuite_declarations"] += any(word in published for word in (
            "chargeur_population", "dechargeur_population", "population_loading_grants",
            "population_unloading_grants"))


class FuzzTests(unittest.TestCase):
    """NBL-D70 étendue au lot C3 (NBL-D124) : générateurs de C1 et C2 avec droits tirés, chargements et
    déchargements sur les mondes d'autrui, plusieurs flottes par monde, déclarations.

    Échantillon de la suite : recette, graine 1, 40 parties (lot accepté rejoué seul puis trois tours sans ordre) ;
    mi-partie, graine 17, 2 parties. Les mesures de `docs/cargaison-populations.md` jouent plus loin.
    """

    def test_no_accepted_lot_raises_on_its_own(self):
        stats, alone, combined, stopped, deposits, actions = r2.run_fuzz(
            1, 40, make_state=rights_state, check=check_turn, make_orders=rights_orders, idle=3,
            hidden_orders=c1.foreign_fire)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {})
        self.assertEqual({k: n for k, n in stopped.items() if k[1] != "base_seule_leve_aussi"}, {})
        self.assertTrue(all(code in c1.FuzzTests.HIDDEN for code in combined), combined)
        for key in ("fuite", "fuite_cargaison", "fuite_declarations", "rejeu_different", "cargaison_incoherente",
                    "cargaison_au_dela_de_la_place", "cargaison_publiee_incoherente", "monde_vide_par_chargement",
                    "registre_incoherent", "registre_incoherent_c3", "partage_incoherent_c3",
                    "points_incoherents", "pertes_populations_incoherentes", "partage_incoherent",
                    "points_cargaison_incoherents"):
            self.assertEqual(stats[key], 0, (key, stats))
        for key in ("lots_acceptes", "chargements_populations", "dechargements_populations",
                    "tours_sans_ordres_resolus", "chargements_chez_autrui", "mondes_charges_par_plusieurs_flottes",
                    "declarations_appliquees"):
            self.assertGreater(stats[key], 0, (key, stats))
        for action in (LOAD, UNLOAD, CP, DP, NCP):
            self.assertGreater(actions[action.name]["acceptes"], 0, action)

    def test_mid_game_sample(self):
        from robotron_mi_partie import play
        stats, alone, samples, _ = play(17, 2, cargo=True, rights=True)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {}, samples[:1])
        self.assertGreater(stats["lots_acceptes"], 10, stats)
        for key in ("cargaison_incoherente", "cargaison_au_dela_de_la_place", "cargaison_publiee_incoherente",
                    "fuite_cargaison", "fuite_declarations", "rejeu_different", "monde_vide_par_chargement",
                    "registre_incoherent_c3", "partage_incoherent_c3", "pertes_populations_incoherentes",
                    "partage_incoherent", "points_cargaison_incoherents"):
            self.assertEqual(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
