"""Décharger des populations sur un monde sans habitant le capture (NBL-D125 à NBL-D128).

R02 § V.3 p. 24 (pour décharger des populations, « soit être en présence d'un monde n'ayant aucune population (ni
même un robot). Dans ce dernier cas, le monde sera capturé » ; « Le déchargement ne peut donc pas servir d'arme pour
envahir quelqu'un »), § VIII.1 p. 46 (poids 5 : « Les populations et robots déchargés par les flottes sont comptées
comme des populations émigrées », puis « Résolution des conflits issus de l'émigration »), § IV.2 p. 15 et § VII.4 p.
44 (un monde neutre est pris par le seul arrivant ou le plus nombreux, avec ses protections ; égalité : il reste
neutre ; « Un monde sans population est toujours neutre »), § IV.6 p. 21 (au plus 10 au-delà de la limite). NBL-D125
à NBL-D128.
"""

from collections import Counter
from dataclasses import asdict, replace
from datetime import timedelta
import unittest

from nebula.partie.checkpoint import capture, restore
from nebula.partie.checkpoint_format import encode_record
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.partie.known_fleets import carried_population
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from tests.aides.parties import avec, resoudre
from tests.partie.test_turns import H, TICK
from tests.regles import test_cargaison_declarations as cargaison_declarations, test_cargaison_populations as cargaison_populations, test_robotron_combat as robotron_combat
from tests.regles.test_missionnaire_conversion import seeded_draws, war


PROFILE = COMPLETE_PROFILE
BASE = COMPLETE_PROFILE
LOAD, UNLOAD = Action.LOAD_POPULATION, Action.UNLOAD_POPULATION
# Carte de `test_cargaison_declarations` : E0 (Empereur E), J0 et K0 (Robotrons J et K) humains, 10 habitants, plafond
# 20 ; M0 (Robotron M) et P0 (Empereur P) robotisés ; N neutre, ici vidé (0 habitant, plafond 20). Liaisons : M0–E0,
# M0–J0, M0–N, E0–N, E0–P0, N–K0. CAR 1 pour tous.
STATE = replace(cargaison_declarations.STATE, game="cargaison-capture", profile=PROFILE)


def setup(*fleets, cargo=(), cp=(), dp=(), state=STATE, **worlds):
    worlds = {"N": {"population": 0}, **worlds}
    return cargaison_declarations.setup(*fleets, cargo=cargo, cp=cp, dp=dp, state=state, **worlds)


finish, refusal, load, unload, cargo, population, kinds, reason = (
    cargaison_populations.finish, cargaison_populations.refusal, cargaison_populations.load, cargaison_populations.unload, cargaison_populations.cargo, cargaison_populations.population, cargaison_populations.kinds, cargaison_populations.reason)
deposit, conditions, report = cargaison_declarations.deposit, cargaison_declarations.conditions, cargaison_declarations.report


def emigrate(ident, player, source, target, amount):
    return Order(ident, player, Action.EMIGRATE, source, target, amount)


def world(result, phase, ident):
    return next(w for w in result.phase(phase).worlds if w.id == ident)


def final(result, ident):
    return next(w for w in result.final.worlds if w.id == ident)


# --- Profil -------------------------------------------------------------------------------------------------


class ProfileTests(unittest.TestCase):


    def test_same_format_as_c3(self):
        # Aucun champ nouveau ; l'instantané et le point de reprise ont les champs de `/2` (NBL-D125).
        fe = war("FE", "E", "N", 4)
        here, there = setup(fe, cargo=(("FE", 4),)), setup(fe, cargo=(("FE", 4),), state=replace(STATE, profile=BASE))
        self.assertEqual(set(encode_record(here)), set(encode_record(there)))
        self.assertEqual(set(asdict(finish(state=here))) , set(asdict(finish(state=there))))


# --- Prise du monde (poids 5) -------------------------------------------------------------------------------


class CaptureTests(unittest.TestCase):
    def test_unloading_on_an_empty_neutral_world_takes_it_with_its_protections(self):
        # § V.3 p. 24 : FE (E, 4 VC) porte 4 non-convertis sur N, neutre, sans population, 3 VI et 2 VP : E prend N
        # au poids 5 avec ses protections (§ VII.4 p. 44, « capturé avec ses protections par émigration »).
        state = setup(war("FE", "E", "N", 4), cargo=(("FE", 4),), N={"population": 0, "vi": 3, "vp": 2})
        result = finish(unload("d", "E", "FE"), state=state)
        n5 = world(result, "5", "N")
        self.assertEqual((n5.owner, n5.population, n5.vi, n5.vp), ("E", 4, 3, 2))
        self.assertEqual(cargo(result), {})
        self.assertEqual(kinds(result, "dechargement_populations"), [("FE", "E", "N", 4)])
        self.assertEqual(kinds(result, "capture_emigration"), [("N", "E", None, None)])
        self.assertEqual((final(result, "N").owner, final(result, "N").population), ("E", 4))
        # x est une quantité : 2 déchargés, 2 restent à bord ; le monde est pris quand même.
        result = finish(unload("d", "E", "FE", 2), state=state)
        self.assertEqual((cargo(result), world(result, "5", "N").owner, population(result, "5", "N")),
                         ({"FE": 2}, "E", 2))
        # Dépôt : accepté, avec la condition de prise (arrivées d'autrui inconnues).
        self.assertEqual(deposit(state, "E", unload("d", "E", "FE")), set())
        self.assertIn("prise_par_dechargement_a_verifier", conditions(state, "E", unload("d", "E", "FE")))

    def test_a_neutral_world_with_population_refuses_the_unloading(self):
        # « Le déchargement ne peut donc pas servir d'arme pour envahir » : N neutre à 8 habitants.
        # FE en paix : une flotte en guerre prendrait N à l'étape de capture (§ VII.4), sans rapport avec le lot.
        fe = replace(war("FE", "E", "N", 4), peaceful=True)
        state = setup(fe, cargo=(("FE", 4),), N={"population": 8}, E0={"industries": 10})
        result = finish(unload("d", "E", "FE"), state=state)
        self.assertEqual((reason(result, "d"), cargo(result), final(result, "N").owner),
                         ("dechargement_sur_monde_neutre_peuple", {"FE": 4}, None))
        self.assertEqual(deposit(state, "E", unload("d", "E", "FE")), {"dechargement_sur_monde_neutre_peuple"})
        # Une émigration, elle, prend un monde neutre peuplé (§ IV.2 p. 15) : E0 → N.
        result = finish(emigrate("e", "E", "E0", "N", 2), state=state)
        self.assertEqual((final(result, "N").owner, population(result, "5", "N")), ("E", 10))

    def test_neutral_world_that_the_opening_may_empty(self):
        # N neutre, 6 habitants, plafond 0 : l'ouverture tue chaque excédentaire avec une chance sur deux (§ IV.6).
        # Dépôt : accepté (le monde peut être vide au poids 5) ; résolution : prise si tous sont morts, refus motivé
        # sinon. Jamais de levée.
        state = setup(war("FE", "E", "N", 4), cargo=(("FE", 4),), N={"population": 6, "cap": 0})
        self.assertEqual(deposit(state, "E", unload("d", "E", "FE")), set())
        seen = Counter()
        for seed in range(40):
            result = finish(unload("d", "E", "FE"), state=state, draws=seeded_draws(seed))
            survivors = world(result, "initialisation", "N").population
            if survivors:
                self.assertEqual((reason(result, "d"), cargo(result)), ("dechargement_sur_monde_neutre_peuple",
                                                                         {"FE": 4}))
            else:
                self.assertEqual((world(result, "5", "N").owner, population(result, "5", "N"), cargo(result)),
                                 ("E", 4, {}))
            seen[bool(survivors)] += 1
        self.assertEqual(set(seen), {True, False}, seen)


    def test_competition_with_emigrations_and_other_unloadings(self):
        # Poids 5 : déchargements et émigrations du même tour s'additionnent par joueur ; le plus nombreux prend
        # le monde, égalité : neutre (§ IV.2 p. 15, § VII.4 p. 44). FE (E) décharge 4 sur N ; K émigre de K0.
        fe, fk = war("FE", "E", "N", 4), war("FK", "K", "N", 5)
        state = setup(fe, fk, cargo=(("FE", 4), ("FK", 5)), E0={"industries": 10}, K0={"industries": 10})
        cases = {
            3: ("E", 7),   # 4 contre 3 : E.
            4: (None, 8),  # 4 contre 4 : N reste neutre, avec les 8 arrivants.
            5: ("K", 9),   # 4 contre 5 : K.
        }
        for amount, expected in cases.items():
            with self.subTest(emigres=amount):
                result = finish(unload("d", "E", "FE"), emigrate("e", "K", "K0", "N", amount), state=state)
                self.assertEqual((world(result, "5", "N").owner, population(result, "5", "N")), expected)
                self.assertEqual(cargo(result), {"FK": 5})
        # Deux déchargeurs : FE (4) et FK (5) ; K prend N avec 9 habitants.
        result = finish(unload("d", "E", "FE"), unload("k", "K", "FK"), state=state)
        self.assertEqual((world(result, "5", "N").owner, population(result, "5", "N"), cargo(result)), ("K", 9, {}))
        # Un même joueur additionne déchargement et émigration : E 2 + 2 contre K 3.
        result = finish(unload("d", "E", "FE", 2), emigrate("e", "E", "E0", "N", 2),
                        emigrate("f", "K", "K0", "N", 3), state=state)
        self.assertEqual((world(result, "5", "N").owner, population(result, "5", "N")), ("E", 7))
        # Le monde est lu avant les arrivées : l'émigration de K ne ferme pas N au déchargement de E.
        self.assertEqual(reason(result, "d"), None)


    def test_an_enemy_war_fleet_may_take_the_world_back(self):
        # « capturer un monde par émigration au début d'un tour […] mais aussi de se le faire reprendre avant la fin »
        # (§ IV.2 p. 15) : N sans protection, FK (K, en guerre) en orbite, FE (E) en paix.
        fe = replace(war("FE", "E", "N", 4), peaceful=True)
        state = setup(fe, war("FK", "K", "N", 3), cargo=(("FE", 4),))
        result = finish(unload("d", "E", "FE"), state=state)
        self.assertEqual((world(result, "5", "N").owner, final(result, "N").owner), ("E", "K"))
        self.assertEqual(refusal(state, unload("d", "E", "FE")), None)


# --- Brouillon, visibilité, reprise -------------------------------------------------------------------------


class FlowTests(unittest.TestCase):

    def test_reports_checkpoint_and_replay(self):
        # E prend N par déchargement ; K, en orbite de N, voit le monde changer de mains, sans cargaison ni
        # déchargement (NBL-D112).
        fe, fk = war("FE", "E", "N", 4), replace(war("FK", "K", "N", 1), peaceful=True)
        state = setup(replace(fe, peaceful=True), fk, cargo=(("FE", 4),))
        now = [H - TICK]
        app = cargaison_declarations.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-e", 4, (unload("d", "E", "FE"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual((final(result, "N").owner, cargo(result)), ("E", {}))
        self.assertEqual(resoudre(state, batch.engine_batch, seeded_draws(4)), result)
        plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
            PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        own = {f.id: f for f in app.report("compte-e").knowledge.own_fleets}
        self.assertEqual(carried_population(own["FE"]), 0)
        self.assertIn("N", app.report("compte-e").captures)
        k_report = app.report("compte-k")
        n_seen = next(w for w in k_report.knowledge.worlds if w.id == "N")
        self.assertEqual((n_seen.details.owner, n_seen.details.population), ("E", 4))
        published = repr(asdict(k_report))
        self.assertNotIn("dechargement_populations", published)
        self.assertNotIn("non-convertis", published)
        payload = capture(app, {4: plan})
        restored, plans = restore(payload, lambda: H)
        self.assertEqual(capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        restored.open(robotron_combat.following(state, result, "v5"), H + timedelta(days=7))

    def test_pilot_carries_the_profile(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from nebula.creation.first_turn import provision_pilot
        from nebula.partie.next_turn import next_snapshot
        from tests.regles.test_missionnaire_possession import DurableGame_reopen
        from tests.regles.test_robotron_destructions import dossier
        from tests.partie.test_turns import REFEREE
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "capture.sqlite3"
            with provision_pilot(path, dossier(), PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual((nxt.profile, nxt.population_cargo, nxt.population_loading_grants,
                                  nxt.population_unloading_grants), (PROFILE, (), (), ()))
                game.open(nxt, H + timedelta(days=7))


# --- Tirage : générateurs de `test_cargaison_populations` à `test_cargaison_declarations` étendus aux mondes vides


def capture_state(rng, seed):
    """Départ de `rights_state` (`test_cargaison_declarations`) dans `cargaison-populations/3`, où des mondes neutres
    sont vidés (deux sur trois) ou laissés à quelques habitants sous un plafond nul (que l'ouverture peut vider)."""
    state = cargaison_declarations.rights_state(rng, seed)
    worlds = []
    for w in state.worlds:
        if w.owner is None and not w.mining_capacity and w.kind == "ordinaire" and rng.random() < 0.67:
            w = (replace(w, population=0) if rng.random() < 0.75
                 else replace(w, population=rng.randint(1, 4), cap=0))
        worlds.append(w)
    return avec(state, game=f"c4-{seed}", profile=PROFILE, worlds=tuple(worlds))


def capture_orders(rng, state, ident):
    """Lot de `rights_orders` (`test_cargaison_declarations`), plus des déchargements de ses flottes chargées sur les
    mondes neutres (vides ou non), parfois avec une émigration vers le même monde, et des chargements sur le monde
    pris."""
    orders = list(cargaison_declarations.rights_orders(rng, state, ident))
    busy = {(o.action, o.subject) for o in orders}
    worlds = {w.id: w for w in state.worlds}
    carried = {e.fleet: e.count for e in state.population_cargo or ()}
    out = []
    for f in state.fleets:
        here = worlds.get(f.world)
        if f.owner != ident or here is None or here.owner is not None or not carried.get(f.id):
            continue
        if (UNLOAD, f.id) not in busy and rng.random() < 0.7:
            out.append(unload(f"{ident.lower()}-v{len(out)}", ident, f.id,
                              None if rng.random() < 0.6 else rng.randint(1, carried[f.id])))
            if (LOAD, f.id) not in busy and rng.random() < 0.3:
                out.append(load(f"{ident.lower()}-v{len(out)}", ident, f.id, rng.randint(1, 4)))
            sources = [w for w in state.worlds if w.owner == ident and f.world in w.links and w.population > 2]
            if sources and rng.random() < 0.3:
                out.append(emigrate(f"{ident.lower()}-v{len(out)}", ident, sources[0].id, f.world, 1))
    orders += out
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def check_turn(stats, state, result, app):
    """Contrôles de `test_cargaison_populations` à `test_cargaison_declarations`
    (`test_cargaison_declarations.check_turn`), puis ceux de `test_cargaison_capture`.

    Chaque déchargement sur un monde neutre se fait sur un monde vide au poids 4 ; un monde vide qui reçoit des
    arrivants au poids 5 est pris par le plus nombreux d'entre eux (égalité : neutre) ; un monde neutre peuplé ne
    reçoit aucun déchargement.
    """
    cargaison_declarations.check_turn(stats, state, result, app)
    labels = [frame.phase for frame in result.phases]
    before = {w.id: w for w in result.phases[labels.index("5") - 1].worlds}
    after = {w.id: w for w in result.phase("5").worlds}
    unloads = Counter()
    for e in result.events:
        if e.kind == "dechargement_populations" and before[e.target].owner is None:
            stats["dechargements_monde_vide"] += 1
            stats["depot_monde_neutre_peuple"] += bool(before[e.target].population)
            unloads[e.target, e.player] += e.amount
    arrivals = Counter()
    for o in app._publication._resolved[result.turn].batch.orders:
        if o.action is Action.EMIGRATE and before.get(o.target) is not None and before[o.target].owner is None:
            arrivals[o.target, o.player] += o.amount
    arrivals.update(unloads)
    # Robots émigrés au même poids 5 sur ce monde : la résolution applique les règles des robots contre les humains
    # (populations tuées, `capture_robots`), hors de l'oracle de `test_cargaison_capture`.
    robots = {e.target for e in result.events if e.phase == "5" and e.kind == "emigration_robots"}
    stats["prises_avec_robots"] += len({w for w, _ in unloads} & robots)
    for ident in {w for w, _ in unloads} - robots:
        claims = {p: n for (w, p), n in arrivals.items() if w == ident}
        top = max(claims.values())
        leaders = [p for p, n in claims.items() if n == top]
        expected = leaders[0] if len(leaders) == 1 else None
        stats["prise_incoherente"] += after[ident].owner != expected
        stats["prises_par_dechargement"] += expected is not None and ident in {w for w, p in unloads if p == expected}
        stats["egalites_au_poids_5"] += expected is None


if __name__ == "__main__":
    unittest.main()
