"""Lot Q, bloc B : points de reprise (Q7 à Q13, NBL-D225 et suivantes).

Le point de reprise (`_checkpoint`) ne rejoue pas la résolution : il recalcule ce qu'il peut depuis l'instantané, le
lot gelé et les cadres de phase publiés dans le résultat. Le bloc B ferme des trous de ce recalcul :

- Q7 et Q8 : embuscades recalculées par `plan_fleet_ambushes` (présence, auteure, montants), sur tout trajet, croisé
  ou non ;
- Q9 : attaque de robots d'un seul joueur (score `populations_detruites` hors cargaison de robots, doublon d'un
  évènement du bloc rejoué, monde touché avant l'attaque) ;
- Q10 : place de `capture_emigration` dans la suite des évènements du poids 5 ;
- Q11 : registre final des convertis (`result.converts`) ;
- Q12 : martyrs en cargaison, borne basse et calcul exact du tir isolé ;
- Q13 : protections des mondes traversés recalculées depuis l'instantané et le lot gelé.

Chaque classe montre d'abord la contrefaçon que la branche acceptait (le test échoue sur `1f5d14d`), puis qu'elle est
refusée avec `point_de_reprise_incoherent`, et que le tour légitime se reprend exactement.
"""

from dataclasses import replace
import gc
import unittest
import unittest.mock

from nebula import _checkpoint
from nebula import turns as _turns
from nebula import coloniser as engine
from nebula.coloniser import Action, Converts, Event, Order, WORLD_FIRE_PROFILE
from nebula.publication import _ResolvedTurn
import parite_fuzz as pf
import test_attaques_concurrentes as attaques
import test_emigrations_concurrentes as emigrations
import test_missionnaire_cargaison as c5
import test_robotron_cargaison as r8
import test_robotron_combat as r2
from test_missionnaire_conversion import seeded_draws, war
from test_robotron_attaque import attack
from test_turns import H, TICK

REFUSED = "point_de_reprise_incoherent"
PROFILES = {v.slice: v for v in vars(engine).values() if isinstance(v, engine.Profile)}


def tearDownModule():
    gc.collect()


def cycle(state, lots, forge=lambda r: r, *, open_game=None, seed=0, opening=None):
    """Cycle réel (dépôts, clôture, résolution, publication) puis point de reprise d'un résultat contrefait par
    `forge` : None si la reprise est acceptée, sinon le motif.

    `opening` (Q13) : la partie est ouverte sur cet instantané, et le résultat, résolu sur `state` puis contrefait,
    lui est attaché tel quel (contrefaçon de l'instantané que le moteur aurait refusé)."""
    now = [H - TICK]
    if opening is None:
        app = (open_game or pf._open_game)(state, clock=lambda: now[0])
    else:
        # Rapports publiés de `state` (les protections contrefaites n'y figurent pas : information cachée), partie
        # ouverte sur `opening`.
        with unittest.mock.patch.object(_turns.GameTurns,
                                        "open", lambda self, snap, deadline, _o=_turns.GameTurns.open:
                                        _o(self, opening, deadline)):
            app = pf._open_game(state, clock=lambda: now[0])
    for pid, orders in lots:
        assert app.submit("compte-" + pid.lower(), state.turn, orders).receipt is not None, pid
    now[0] = H
    batch = app.close(state.turn)
    if opening is None:
        app.resolve(state.turn, seeded_draws(seed))
        stored = app._publication._resolved[state.turn]
    else:
        result = engine.resolve_turn(state, batch.engine_batch, seeded_draws(seed))
        stored = _ResolvedTurn(app._turns[state.turn].initial, batch.engine_batch, result, batch.local_order_ids)
    plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
        _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(stored.result.draws, key=lambda d: d.key)))
    app._publication._resolved[state.turn] = replace(stored, result=forge(stored.result))
    app.publish(state.turn)
    payload = _checkpoint.capture(app, {state.turn: plan})
    try:
        restored, plans = _checkpoint.restore(payload, lambda: H)
    except ValueError as exc:
        return str(exc)
    if _checkpoint.capture(restored, plans) != payload:
        return "reprise_differente"
    return None


def edit_events(change):
    return lambda r: replace(r, events=tuple(x for x in (change(e) for e in r.events) if x is not None))


def frames_from(label, change, kind="fleets"):
    """Contrefaçon : `change(enregistrement)` appliqué aux flottes (ou mondes) des cadres à partir de `label`."""
    def forge(r):
        labels = [p.phase for p in r.phases]
        start = labels.index(label)
        return replace(r, phases=tuple(
            replace(p, **{kind: tuple(change(x) for x in getattr(p, kind))}) if i >= start else p
            for i, p in enumerate(r.phases)))
    return forge


def chain(*forges):
    def forge(r):
        for f in forges:
            r = f(r)
        return r
    return forge


# --------------------------------------------------------------------------- Q7, Q8 : embuscades

def ambush_played(state, orders, seed):
    result, refusal = pf.outcome_of(state, orders, seed)
    return refusal is None and any(e.kind == "embuscade" for e in result.events)


def ambush_case(name="neutralisation-mines/1", seed=23):
    """Tour d'une galaxie de `parite_fuzz` avec une embuscade sur un trajet que rien ne croise. Par défaut, F5 (12 VC,
    1 VT) perd 11 VC et poursuit son trajet ; `pilote-ordinaire/6`, graine 0 : F1 (1 VC) est vidée et immobilisée."""
    return next(pf.l_cases(PROFILES[name], (seed,), played=ambush_played))


def ambush_events(result, victim):
    return [e for e in result.events if e.subject == victim and e.kind == "embuscade"
            or e.kind.startswith("perte_") and e.kind.endswith("_embuscade") and e.subject == victim]


def drop_ambush(victim):
    """Q7 : embuscade et pertes retirées, la flotte gardant ses vaisseaux dans les cadres suivants."""
    def forge(r):
        lost = {e.kind[6:8]: e.amount for e in ambush_events(r, victim) if e.kind != "embuscade"}
        restored = frames_from("14", lambda f: replace(
            f, vc=f.vc + lost.get("vc", 0), vt=f.vt + lost.get("vt", 0), cargo_mp=f.cargo_mp + lost.get("mp", 0))
            if f.id == victim else f)
        return restored(edit_events(lambda e: None if e in ambush_events(r, victim) else e)(r))
    return forge


def change_loss(victim, kind, delta):
    """Q8 : perte d'embuscade changée de `delta`, les cadres suivants accordés."""
    def forge(r):
        r = edit_events(lambda e: replace(e, amount=e.amount + delta)
                        if e.kind == f"perte_{kind}_embuscade" and e.subject == victim else e)(r)
        field = {"vc": "vc", "vt": "vt", "mp": "cargo_mp"}[kind]
        return frames_from("14", lambda f: replace(f, **{field: getattr(f, field) - delta})
                           if f.id == victim else f)(r)
    return forge


class AmbushCheckpointTests(unittest.TestCase):
    """Q7 (NBL-D225) et Q8 (NBL-D226) : embuscade d'un trajet sans mouvement croisant, montants."""

    @classmethod
    def setUpClass(cls):
        cls.seed, cls.state, cls.lots = ambush_case()
        result, _ = pf.outcome_of(cls.state, tuple(o for _, lot in cls.lots for o in lot), cls.seed)
        cls.victim = next(e.subject for e in result.events if e.kind == "embuscade")

    def refusal(self, forge):
        return cycle(self.state, self.lots, forge, seed=self.seed)

    def test_legitimate_turn_restores_exactly(self):
        result, _ = pf.outcome_of(self.state, tuple(o for _, lot in self.lots for o in lot), self.seed)
        self.assertEqual([(e.kind, e.amount) for e in ambush_events(result, self.victim)],
                         [("embuscade", None), ("perte_vc_embuscade", 11)])
        self.assertIsNone(self.refusal(lambda r: r))

    def test_q7_removed_ambush_is_refused(self):
        self.assertEqual(self.refusal(drop_ambush(self.victim)), REFUSED)
        # Flotte vidée par l'embuscade (NBL-D167) : embuscade retirée, la flotte restant sur le monde traversé.
        seed, state, lots = ambush_case("pilote-ordinaire/6", 0)
        self.assertIsNone(cycle(state, lots, seed=seed))
        self.assertEqual(cycle(state, lots, drop_ambush("F1"), seed=seed), REFUSED)

    def test_q8_amounts_are_recalculated(self):
        for delta in (-1, 1):
            with self.subTest(delta=delta):
                self.assertEqual(self.refusal(change_loss(self.victim, "vc", delta)), REFUSED)


def flatten(f):
    def forge(r):
        forged, events = f(r), []
        for e in forged.events:
            events.extend(e if isinstance(e, tuple) else (e,))
        return replace(forged, events=tuple(events))
    return forge


# --------------------------------------------------------------------------- Q13 : protections des mondes traversés

def crossing_case(name="pilote-ordinaire/6", seed=11):
    """Tour d'une galaxie de `parite_fuzz` dont un trajet traverse un monde d'un autre joueur : W3, monde de P, que
    traverse le trajet `a-1` d'A (graine 11, tour 6)."""
    def played(state, orders, s):
        if pf.outcome_of(state, orders, s)[1] is not None:
            return False
        owners = {w.id: w.owner for w in state.worlds}
        return any(o.action is Action.ROUTE and any(owners[x] != o.player for x in o.path[:-1]) for o in orders)
    return next(pf.l_cases(PROFILES[name], (seed,), played=played))


def shields(ident, vi):
    """Contrefaçon : `vi` VI de plus sur le monde `ident`, dans les cadres (ou dans un instantané)."""
    def change(w):
        return replace(w, vi=w.vi + vi) if w.id == ident else w
    return change


class TraversedProtectionsTests(unittest.TestCase):
    """Q13 (NBL-D231) : protections des mondes traversés recalculées depuis l'instantané et le lot gelé."""

    @classmethod
    def setUpClass(cls):
        cls.seed, cls.state, cls.lots = crossing_case()

    def test_legitimate_turn_restores_exactly(self):
        owners = {w.id: w.owner for w in self.state.worlds}
        route = next(o for _, lot in self.lots for o in lot if o.id == "a-1")
        self.assertEqual((route.path[:-1], owners["W3"]), (("W3",), "P"))
        self.assertIsNone(cycle(self.state, self.lots, seed=self.seed))

    def test_route_through_a_protected_world_is_refused(self):
        # L'instantané porte 2 VI de P sur W3 (non publiés à A) : la résolution lève
        # `interaction_en_trajet_hors_tranche`. Un résultat qui traverse W3, cadres accordés à l'instantané, était
        # accepté.
        opening = replace(self.state, worlds=tuple(shields("W3", 2)(w) for w in self.state.worlds))
        with pf.before_d():
            self.assertEqual(pf.outcome_of(opening, tuple(o for _, lot in self.lots for o in lot), self.seed)[1],
                             "interaction_en_trajet_hors_tranche")
        # Lot Q, bloc D (Q22, NBL-D244) : les VI de P embusquent désormais ; un résultat sans l'embuscade reste une
        # contrefaçon.
        self.assertIsNone(pf.outcome_of(opening, tuple(o for _, lot in self.lots for o in lot), self.seed)[1])
        forge = frames_from("initialisation", shields("W3", 2), kind="worlds")
        self.assertEqual(cycle(self.state, self.lots, forge, seed=self.seed, opening=opening), REFUSED)
        # Même instantané, cadres sans les VI (protections effacées sans ordre) : refusé.
        self.assertEqual(cycle(self.state, self.lots, seed=self.seed, opening=opening), REFUSED)

    def test_frames_that_differ_from_the_opening_are_refused(self):
        forge = frames_from("initialisation", shields("W3", 2), kind="worlds")
        self.assertEqual(cycle(self.state, self.lots, forge, seed=self.seed), REFUSED)


# --------------------------------------------------------------------------- Q9 : attaque de robots d'un seul joueur

A4 = attack("a", "M", "FM", 4)


def single_attack():
    # E0, monde humain d'E (10 habitants) ; M (Robotron) y lance 4 robots (`robotron-attaque/1`).
    return attaques.setup(war("FM", "M", "E0", 6)), (("M", (A4,)),)


def motive(player, delta):
    def forge(r):
        return replace(r, scores=tuple(
            replace(s, motives=tuple((k, v + delta if k == "populations_detruites" else v) for k, v in s.motives),
                    total=s.total + delta) if s.player == player else s for s in r.scores))
    return forge


def duplicate_before(kind):
    """Copie du premier évènement `kind` placée juste avant lui (avant le bloc rejoué)."""
    def forge(r):
        events = list(r.events)
        index = next(i for i, e in enumerate(events) if e.kind == kind)
        events.insert(index, events[index])
        return replace(r, events=tuple(events))
    return forge


def c3_open(state, clock):
    import test_cargaison_declarations as c3
    return c3.open_game(state, clock=clock)


class SingleRobotAttackTests(unittest.TestCase):
    """Q9 (NBL-D227, NBL-D228)."""

    def test_legitimate_turns_restore_exactly(self):
        state, lots = single_attack()
        result = attaques.finish(A4, state=state)
        self.assertEqual(dict(result.score("M").motives)["populations_detruites"], 20)
        self.assertIsNone(cycle(state, lots, open_game=c3_open))
        state, lots = fired_attack()
        self.assertIsNone(cycle(state, lots, open_game=c3_open))

    def test_score_outside_robot_cargo_is_recalculated(self):
        state, lots = single_attack()
        self.assertIsNone(state.robot_cargo)
        for delta in (-2, 2):
            with self.subTest(delta=delta):
                self.assertEqual(cycle(state, lots, motive("M", delta), open_game=c3_open), REFUSED)

    def test_duplicate_just_before_the_replayed_block_is_refused(self):
        state, lots = single_attack()
        for kind in ("populations_tuees", "robots_detruits", "capture_robots"):
            with self.subTest(kind=kind):
                self.assertEqual(cycle(state, lots, duplicate_before(kind), open_game=c3_open), REFUSED)
        # Doublon de populations tuées avec le motif accordé : refusé par le bloc rejoué seul.
        both = chain(duplicate_before("populations_tuees"), motive("M", 20))
        self.assertEqual(cycle(state, lots, both, open_game=c3_open), REFUSED)

    def test_world_touched_before_the_attack_is_replayed(self):
        state, lots = fired_attack()
        result = r2.finish(*(o for _, lot in lots for o in lot), state=state)
        self.assertEqual([(e.kind, e.amount) for e in result.events if e.phase == "14" and e.subject == "E0"],
                         [("populations_tuees_par_tir", 3), ("populations_tuees", 7), ("robots_detruits", 1),
                          ("capture_robots", None)])
        forges = {
            "survivants": lambda r: attaques.set_world(r, "E0", population=4),
            "proprietaire": lambda r: attaques.set_world(r, "E0", owner="E"),
            "capture_retiree": edit_events(lambda e: None if e.kind == "capture_robots" else e),
            "tues_reduits": edit_events(lambda e: replace(e, amount=6) if e.kind == "populations_tuees" else e),
        }
        for name, forge in forges.items():
            with self.subTest(name):
                self.assertEqual(cycle(state, lots, forge, open_game=c3_open), REFUSED)


def fired_attack():
    """`robotron-tirs/1` : K tire sur les populations d'E0 (3 tuées) puis M y lance 4 robots (monde touché)."""
    base = replace(r8.STATE, profile=WORLD_FIRE_PROFILE)
    state = r2.setup(war("FM", "M", "E0", 6), war("FX", "K", "E0", 5), state=base)
    return state, (("M", (A4,)), ("K", (Order("f", "K", Action.FIRE_POPULATIONS, "FX"),)))


# --------------------------------------------------------------------------- Q10 : place de `capture_emigration`

def move_capture_after_block(r):
    events = [e for e in r.events if e.kind != "capture_emigration"]
    captures = [e for e in r.events if e.kind == "capture_emigration"]
    last = max(i for i, e in enumerate(events) if e.phase == "5")
    return replace(r, events=tuple(events[:last + 1] + captures + events[last + 1:]))


class EmigrationCapturePositionTests(unittest.TestCase):
    """Q10 (NBL-D229) : P décharge 4 non-convertis sur N et le prend, puis les 3 robots de M le prennent (lot J)."""

    def test_capture_moved_after_the_replayed_block_is_refused(self):
        state, lots = emigrations.CheckpointTests.CASES["mixte"]
        self.assertIsNone(cycle(state(), lots, open_game=c3_open))
        self.assertEqual(cycle(state(), lots, move_capture_after_block, open_game=c3_open), REFUSED)

        def before_unload(r):
            events = [e for e in r.events if e.kind != "capture_emigration"]
            capture = next(e for e in r.events if e.kind == "capture_emigration")
            index = next(i for i, e in enumerate(events) if e.kind == "dechargement_populations")
            return replace(r, events=tuple(events[:index] + [capture] + events[index:]))
        self.assertEqual(cycle(state(), lots, before_unload, open_game=c3_open), REFUSED)


# --------------------------------------------------------------------------- Q11, Q12 : convertis et martyrs

def c5_open(state, clock):
    return c5.open_game(state, clock)


def cargo_fire():
    """`missionnaire-cargaison/1` : FM (M) porte 4 non-convertis et 2 convertis sur E0, où M a 3 convertis ; FS (E)
    tire sur FM : 1 converti perdu, 1 martyr (2 points)."""
    state = c5.scene(war("FM", "M", "E0", 2, 6), war("FS", "E", "E0", 5), n=(("FM", 4),), c=(("FM", 2),),
                     converts=(Converts("E0", "M", 3),), E0={"vp": 1})
    return state, (("E", (Order("t", "E", Action.FIRE, "FS", "FM"),)),)


def converts_changed(change):
    return lambda r: replace(r, converts=tuple(sorted(change(r.converts), key=lambda c: c.world)))


class ConvertsRegisterTests(unittest.TestCase):
    """Q11 (NBL-D230) : registre final des convertis recalculé."""

    def test_forged_registers_are_refused(self):
        state, lots = cargo_fire()
        result = c5.finish(*(o for _, lot in lots for o in lot), state=state, draws=seeded_draws(0))
        self.assertEqual(result.converts, (Converts("E0", "M", 4),))
        self.assertIsNone(cycle(state, lots, open_game=c5_open))
        forges = {
            "plus_cinq": converts_changed(lambda cs: tuple(replace(c, count=c.count + 5) for c in cs)),
            "moins_un": converts_changed(lambda cs: tuple(replace(c, count=c.count - 1) for c in cs)),
            "monde_ajoute": converts_changed(lambda cs: cs + (Converts("N", "M", 5),)),
            "monde_retire": converts_changed(lambda cs: ()),
            "conversion_gonflee": chain(
                edit_events(lambda e: replace(e, amount=e.amount + 2) if e.kind == "conversion" else e),
                converts_changed(lambda cs: tuple(replace(c, count=c.count + 2) for c in cs))),
        }
        for name, forge in forges.items():
            with self.subTest(name):
                self.assertEqual(cycle(state, lots, forge, open_game=c5_open), REFUSED)


def without_martyrs(r):
    return replace(r, events=tuple(e for e in r.events if e.kind != "martyrs_en_cargaison"), scores=tuple(
        replace(s, motives=tuple((k, v) for k, v in s.motives if k != "martyrs"),
                total=s.total - dict(s.motives).get("martyrs", 0)) for s in r.scores))


class CargoMartyrsTests(unittest.TestCase):
    """Q12 (NBL-D232) : martyrs en cargaison, borne basse et tir isolé exact."""

    def test_missing_martyrs_are_refused(self):
        state, lots = cargo_fire()
        result = c5.finish(*(o for _, lot in lots for o in lot), state=state, draws=seeded_draws(0))
        self.assertEqual(c5.kinds(result, "martyrs_en_cargaison"), [("FM", "M", "E", 1)])
        self.assertEqual(cycle(state, lots, without_martyrs, open_game=c5_open), REFUSED)

    def test_checker(self):
        state, lots = cargo_fire()
        result = c5.finish(*(o for _, lot in lots for o in lot), state=state, draws=seeded_draws(0))
        self.assertTrue(_checkpoint._valid_cargo_martyrs(result))
        self.assertFalse(_checkpoint._valid_cargo_martyrs(without_martyrs(result)))
        # Martyr imputé au propriétaire de la flotte (il ne fait pas de martyr) : refusé.
        self.assertFalse(_checkpoint._valid_cargo_martyrs(edit_events(
            lambda e: replace(e, target="M") if e.kind == "martyrs_en_cargaison" else e)(result)))


if __name__ == "__main__":
    unittest.main()


# --------------------------------------------------------------------------- NBL-D267 : ordre global des étapes


def move_event(kind, after):
    """Contrefaçon : le premier évènement `kind` déplacé juste après le dernier évènement qui vérifie `after`."""
    def forge(r):
        events = list(r.events)
        moved = next(e for e in events if e.kind == kind)
        events.remove(moved)
        anchor = max(i for i, e in enumerate(events) if after(e))
        events.insert(anchor + 1, moved)
        return replace(r, events=tuple(events))
    return forge


def capture_case():
    """`pilote-ordinaire/6`, base 31337, graine 6, tour 4 : tour légitime avec une `capture_emigration`."""
    played = lambda st, b, sd: pf.outcome_of(st, b, sd)[1] is None
    return next(c for c in pf.l_cases(PROFILES["pilote-ordinaire/6"], (6,), base_seed=31337, played=played)
                if c[1].turn == 4)


class EventPhaseOrderTests(unittest.TestCase):
    """Lot Q (NBL-D267, revue du lot Q) : les phases des évènements publiés ne reculent jamais (contrôle global, en
    plus des contrôles d'ordre dans une étape). Contrefaçons de la revue : `capture_emigration` déplacée après le poids
    14 ou la mise au point, `perte_vc_embuscade` après une capture, `renfort_robots` et `capture_robots` déplacés."""

    def test_checker(self):
        events = (Event("1", "a", "X"), Event("5", "b", "X"), Event("5", "c", "X"), Event("14", "d", "X"),
                  Event("15", "e", "X"), Event("conversion", "f", "X"), Event("capture", "g", "X"),
                  Event("16", "h", "X"), Event("piratage", "i", "X"), Event("17", "j", "X"),
                  Event("mise_au_point", "k", "X"))
        check = _checkpoint._valid_event_phases_ordered
        self.assertTrue(check(replace_events(events)))
        self.assertFalse(check(replace_events(events[:3] + events[4:5] + events[3:4] + events[5:])))
        self.assertFalse(check(replace_events(events + (Event("5", "b", "X"),))))
        self.assertFalse(check(replace_events((Event("inconnue", "z", "X"),))))

    def test_capture_emigration_moved_is_refused(self):
        seed, state, lots = capture_case()
        self.assertIsNone(cycle(state, lots, seed=seed))
        result, refusal = pf.outcome_of(state, tuple(o for _, lot in lots for o in lot), seed)
        self.assertIsNone(refusal)
        self.assertTrue(any(e.kind == "capture_emigration" for e in result.events))
        for after in (lambda e: e.phase == "14", lambda e: e.phase == "mise_au_point"):
            if any(after(e) for e in result.events):
                self.assertEqual(cycle(state, lots, move_event("capture_emigration", after), seed=seed), REFUSED)

    def test_ambush_loss_moved_after_a_capture_is_refused(self):
        seed, state, lots = ambush_case()
        self.assertIsNone(cycle(state, lots, seed=seed))
        result, _ = pf.outcome_of(state, tuple(o for _, lot in lots for o in lot), seed)
        later = lambda e: e.phase in ("capture", "16", "piratage", "17", "mise_au_point")
        self.assertTrue(any(e.kind == "perte_vc_embuscade" for e in result.events))
        self.assertTrue(any(later(e) for e in result.events))
        self.assertEqual(cycle(state, lots, move_event("perte_vc_embuscade", later), seed=seed), REFUSED)

    def test_robot_events_moved_are_refused(self):
        import test_robotron_cargaison as r8c
        # M renforce M0 (« D x R ») ; P0 pris par un « D x R » de M chez un déclarant.
        state = r8c.setup(replace(war("FM", "M", "M0", 4, 4), peaceful=True),
                          replace(war("GM", "M", "P0", 20), peaceful=True),
                          robots=(("FM", 2), ("GM", 11)), dp=(("P", "M"),), P0={"industries": 0})
        lots = (("M", (r8c.unload_r("a", "M", "FM"), r8c.unload_r("b", "M", "GM"))),)
        self.assertIsNone(cycle(state, lots, open_game=r8c.c3.open_game))
        result = r8c.finish(*lots[0][1], state=state)
        kinds = {e.kind for e in result.events}
        self.assertTrue({"renfort_robots", "capture_robots"} <= kinds)
        late = lambda e: e.phase not in ("initialisation", "1", "2", "3", "4", "5")
        self.assertTrue(any(late(e) for e in result.events))
        for kind in ("renfort_robots", "capture_robots"):
            self.assertEqual(cycle(state, lots, move_event(kind, late), open_game=r8c.c3.open_game), REFUSED)


def replace_events(events):
    class _R:
        pass
    r = _R()
    r.events = events
    return r
