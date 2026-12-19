"""Générateur de partie 7 classes pour `complet/1` (lot S1, § 5.7 de `docs/partie-complete.md`, NBL-D268 à NBL-D281).

Outil de recette hors de la découverte de `unittest` (nom sans préfixe `test`) ; la suite n'en joue qu'un
échantillon (`test_partie_complete.GeneratorSampleTests`). Usage :

    PYTHONPATH=src:tests python3 tests/partie_complete_mesure.py <graine> <parties> [tours_amorce] [tours_fuzz]
        [--reprise] [--traces] [--classes=empereur,robotron,...] [--echantillons=N]

(`tours_amorce` -1 : 5 à 10 tirés au sort ; mesure du lot S1-a : `<graine> 300 -1 5`, petit format).

Structure, sur le modèle de `tests/robotron_mi_partie.py` :

- départ réel : galaxie générée (`generate_galaxy`, trous noirs possibles), dossier de départ gelé (`freeze_start`),
  instantané et rapports du tour zéro de `local_pilot.pilot_snapshot` et `pilot_reports` (tous les registres amorcés),
  de 7 à 10 joueurs, chaque classe présente au moins une fois, classes répétées tirées au sort ; mondes non possédés
  retouchés (population, plafond, MP, mines neutres, parfois industries) ; le monde de départ d'un Robotron robotisé
  une fois sur deux (instantané d'arbitre, NBL-D75) ; une flotte sur deux reçoit 25 à 35 VC (bombes possibles).
  Petit format : 40 à 70 mondes (MIN_HOME_JUMPS = 6 sépare les départs : 20 à 40 mondes ne suffisent pas à
  7 joueurs, voir `docs/partie-complete.md` § 5.7) ;
- tours d'amorce joués par des joueurs scriptés (ordres de `robotron_mi_partie.gen_orders` en mode « bot », avec
  toutes les familles d'ordres, plus les ordres propres à chaque classe), chaque lot passant par le dépôt réel
  (`GameTurns.submit`, aperçu et garde compris) ;
- puis tours de fuzz tirés du seul rapport publié (mode « fuzz ») ;
- mesures : chaque lot accepté est résolu seul, puis suivi de trois tours sans ordre (invariant NBL-D70) ; une levée
  est classée « monde_non_observe » (ordres vers un monde non observé, ou lot réduit qui ne tient qu'à eux),
  « information_cachee » (cargaison d'autrui non publiée, déchargement chez autrui) ou « SEUL » ; puis le tour
  combiné (tous les lots) est résolu, et des lots sont retirés tant qu'il lève (information cachée entre joueurs) ;
  rejeu (`resolve_turn` sur le lot gelé : même résultat) ; reprise (`--reprise` : capture et restauration de toute
  la partie après chaque tour publié) ; fuites (motifs internes dans un rapport publié) ; oracle de points (lot S1-b,
  NBL-D285 : `oracle_points` recalcule les motifs du barème des destructions de chaque joueur depuis les seuls
  évènements publiés, sans le module `destruction_scores` ni ses traces, et compte `ok:<classe>`, `ECART:<classe>` et
  `non_nul:<classe>` dans `ORACLE_POINTS`).

Chaque levée est comptée par code et rangée dans l'une des catégories du classement de S1-a (`CATEGORIES`,
`docs/partie-complete.md` § 5.8) : « structurel », « interaction_S2 », « interaction_S3 », « information_cachee »
ou « non_classe ». La sortie donne `STATS`, `SEULS` (levées des lots seuls), `COMBINES` (levées des tours
combinés), `ARRETS` (tour sans lot qui lève), `PAR_CATEGORIE`, `REPRISES` et quelques échantillons.

`--traces` écrit, au lieu des compteurs, l'empreinte JSON de chaque tour résolu (différentiels entre deux moteurs
lancés dans des processus séparés, `PYTHONPATH=<src d'une autre version>:tests`) ; `--comparer a.json b.json`
compare deux traces. `--classes=...` restreint les classes tirées (chaque classe nommée au moins une fois).
"""
from collections import Counter, defaultdict
from dataclasses import asdict, replace
from datetime import timedelta
from hashlib import sha256
import json
import random
import sys

from nebula.coloniser import (
    COMPLETE_PROFILE, Action, FrozenOrders, FrozenOrdersWithNames, InvalidTurn, MiningWorld, Order, UnsupportedScenario,
    World, _check_snapshot, frozen_names_supported, resolve_turn,
)
from nebula.galaxy import GalaxySpec, generate_galaxy
from nebula.knowledge import BlackHoleIntel, TotalFleet
from nebula.local_pilot import pilot_reports, pilot_snapshot
from nebula.published_names import NamesFreeze, PublishedNames
from nebula.publication import seed_treasure_reports
from nebula._jihad_turn import seed_jihad_ledger
from nebula.knowledge import WorldDetails
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.turns import GameTurns, Mode

import robotron_mi_partie as rm
from test_turns import H, TICK

CLASSES = ("empereur", "pirate", "antiquaire", "missionnaire", "robotron", "explorateur", "marchand")
SAMPLES_PER_CODE = 3  # Lot S1-c : réductions (`ddmin`) imprimées par code levé SEUL.
INTERNAL = ("destruction_du_robotron", "destruction_du_missionnaire", "destruction_en_jihad", "bareme:")

# Classement des codes `UnsupportedScenario` dans `complet/1` (lot S1-a, bloc 4 ; `docs/partie-complete.md` § 5.8).
# « structurel » : disparaît dans `complet/1` dès S1 (prédicat de tête, admission, règle native) ; « interaction_S2 »
# et « interaction_S3 » : règle croisée à écrire (§ 2) ; « information_cachee » : levée que la garde du dépôt doit
# refuser quand le joueur peut la prévoir (S1-c), le reste relevant de l'information cachée entre joueurs.
CATEGORIES = {}


def _load_categories():
    """Lit le tableau de `docs/partie-complete.md` § 5.8 (une ligne par code : `| code | catégorie | ...`)."""
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "partie-complete.md")
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return
    section = text.split("### 5.8", 1)[-1].split("\n## ", 1)[0] if "### 5.8" in text else ""
    for line in section.splitlines():
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[1] in ("structurel", "interaction S2", "interaction S3", "information cachée"):
            CATEGORIES[cells[0]] = cells[1]


_load_categories()


def category(code):
    bare = code.split(":", 1)[1] if code.startswith(("ouverture:", "publication:")) else code
    return CATEGORIES.get(bare.split(":", 1)[-1], "non classé")


def code_of(err):
    """`UnsupportedScenario:code[:détail]` -> `UnsupportedScenario:code` (préfixe `ouverture:` gardé)."""
    prefix = ""
    for stage in ("ouverture:", "publication:"):
        if err.startswith(stage):
            prefix, err = stage, err[len(stage):]
    kind, _, rest = err.partition(":")
    return prefix + kind + ":" + rest.split(":", 1)[0]


# --------------------------------------------------------------------------- départ


def draw_roles(rng, classes=CLASSES):
    n = rng.randint(max(7, len(classes)), 10)
    roles = list(classes) + [rng.choice(classes) for _ in range(n - len(classes))]
    rng.shuffle(roles)
    return roles


def make_start(rng, seed, classes=CLASSES):
    roles = draw_roles(rng, classes)
    n = len(roles)
    for attempt in range(80):
        count = 40 + 7 * (n - 7) + rng.randint(0, 8)
        spec = GalaxySpec(10, 9, count, n, black_holes=rng.choice((0, 0, 1, 2)), density=rng.choice((0, 5, 5, 10)))
        try:
            draft = generate_galaxy(spec, seed * 100 + attempt)
            break
        except Exception:
            continue
    else:
        raise RuntimeError("galaxie")
    ids = [f"J{i}" for i in range(n)]
    pop = rng.randint(10, 25)
    home = Resources(pop, pop + rng.randint(0, 15), rng.randint(3, 12), rng.randint(5, 30), 0,
                     rng.choice((0, rng.randint(1, 5))), rng.choice((0, rng.randint(1, 5))))
    other = Resources(0, rng.randint(0, 20), 0, rng.randint(0, 10), 0)
    settings = StartSettings(f"pc-{seed}", home, other, initial_rad=rng.randint(1, 3),
                             fleet_vc=rng.randint(1, 6), fleet_vt=rng.randint(0, 2),
                             duration_min=40, duration_max=40, mode=Mode.AUTOMATED)
    entries = tuple(ChosenEntry("c-" + i, (EntryChoice(r, i, 40),), 0) for i, r in zip(ids, roles))
    start = freeze_start(draft, settings, entries, tuple(zip(ids, draft.starts)))
    state = pilot_snapshot(start, COMPLETE_PROFILE, "v1")
    reports = pilot_reports(start, COMPLETE_PROFILE, state)
    homes = {w.id for w in state.worlds if w.owner}
    worlds = []
    for wd in state.worlds:
        if wd.kind != "ordinaire" or wd.id in homes:
            worlds.append(wd)
            continue
        cap = rng.randint(0, 30)
        popn = rng.choice((0, 0, rng.randint(0, cap)))
        mine = rng.randint(1, 4) if rng.random() < 0.25 else 0
        ind = rng.randint(1, 4) if rng.random() < 0.08 else 0
        worlds.append(replace(wd, population=popn, cap=cap, mp=rng.randint(0, 25), mining_capacity=mine,
                              industries=ind if popn else 0))
    players = tuple(replace(p, att=rng.randint(1, 3), defence=rng.randint(1, 3)) for p in state.players)
    state = replace(state, worlds=tuple(worlds), players=players)
    state, reports = robotize(rng, state, reports)
    extra = {f.id: rng.randint(25, 35) for f in state.fleets if rng.random() < 0.3}

    def grown(f):
        if f.id not in extra:
            return f
        if isinstance(f, TotalFleet):
            return replace(f, total=f.total + extra[f.id])
        return replace(f, vc=f.vc + extra[f.id])

    state = replace(state, fleets=tuple(grown(f) for f in state.fleets))
    reports = tuple(replace(r, knowledge=replace(r.knowledge, own_fleets=tuple(
        grown(f) for f in r.knowledge.own_fleets)), foreign_fleets=tuple(grown(f) for f in r.foreign_fleets))
        for r in reports)
    _check_snapshot(state)
    # Comme `DurableGame.create` : rapports privés des trésors du tour zéro (inventaire vide en S1-a).
    reports = seed_treasure_reports(state, reports)
    return state, reports, dict(start.bindings)


def robotize(rng, state, reports):
    """Le monde de départ d'un Robotron sur deux, et parfois un monde peuplé non possédé, robotisés (NBL-D75)."""
    from test_robotron_combat import robot_details
    roles = {p.id: p.role for p in state.players}
    robotrons = [p for p, r in roles.items() if r == "robotron"]
    chosen = {w.id: w.owner for w in state.worlds if w.owner in robotrons and rng.random() < 0.5}
    spare = [w.id for w in state.worlds if w.kind == "ordinaire" and not w.owner and w.population
             and not w.mining_capacity]
    for ident in rng.sample(spare, min(len(spare), rng.randint(0, 2))):
        chosen[ident] = rng.choice(robotrons)
    out = []
    for w in state.worlds:
        if w.id in chosen:
            w = replace(w, owner=chosen[w.id], population=w.cap + rng.randint(1, 20) if rng.random() < 0.3
                        else rng.randint(1, max(1, w.cap)))
        out.append(w)
    index = {w.id: w for w in out}
    patched = []
    for report in reports:
        intel = []
        for wi in report.knowledge.worlds:
            if wi.id in chosen and wi.details is not None:
                w = index[wi.id]
                # `complet/1` omet l'indicateur E d'un monde robotisé (NBL-D278) : détails de base, puis robots.
                base = WorldDetails(*(getattr(wi.details, f) for f in WorldDetails.__dataclass_fields__))
                wi = replace(wi, details=robot_details(replace(base, owner=w.owner, population=w.population)))
            intel.append(wi)
        patched.append(replace(report, knowledge=replace(report.knowledge, worlds=tuple(intel))))
    # Registre du Jihad : premiers propriétaires des mondes possédés au départ (NBL-D65), robotisés compris.
    return (replace(state, worlds=tuple(out), robots=tuple(sorted(chosen)), jihad=seed_jihad_ledger(tuple(out))),
            tuple(patched))


# --------------------------------------------------------------------------- résolution


def nxt(state, result):
    """Instantané suivant, comme `local_pilot.next_snapshot` : tous les registres et les scores."""
    points = {s.player: s.total for s in result.scores}
    return replace(state, turn=state.turn + 1, revision=f"v{state.turn + 1}",
                   players=tuple(replace(p, score=points[p.id]) for p in result.players),
                   worlds=result.final.worlds, fleets=result.final.fleets, plunder_grants=result.plunder_grants,
                   mp_loading_grants=result.mp_loading_grants, treasures=result.treasures,
                   exploration=result.exploration, converts=result.converts, jihad=result.jihad,
                   robots=result.robots, bombs=result.bombs, population_cargo=result.population_cargo,
                   population_loading_grants=result.population_loading_grants,
                   population_unloading_grants=result.population_unloading_grants,
                   convert_cargo=result.convert_cargo, robot_cargo=result.robot_cargo,
                   alliance_grants=result.alliance_grants)


def frozen(state, orders, binding=None):
    if not frozen_names_supported(state.profile):
        return FrozenOrders(state.game, state.turn, state.revision, tuple(orders))
    if binding is None:
        # Tours sans ordre : rubrique des noms où chacun connaît les autres (sans effet sans ordre).
        reports = tuple(PublishedNames(state.game, state.turn - 1, p.id,
                                       tuple(q.id for q in state.players if q.id != p.id)) for p in state.players)
        binding = NamesFreeze.bind("0" * 64, reports, [p.id for p in state.players], game=state.game, turn=state.turn)
    return FrozenOrdersWithNames(state.game, state.turn, state.revision, tuple(orders), binding)


def run(state, orders, seed, binding=None):
    try:
        return resolve_turn(state, frozen(state, orders, binding), rm.seeded_draws(seed)), None
    except (InvalidTurn, UnsupportedScenario) as e:
        return None, f"{type(e).__name__}:{e}"


def chain(state, orders, seed, binding=None, idle=3):
    for k in range(1 + idle):
        res, err = run(state, orders if k == 0 else (), seed + k, binding if k == 0 else None)
        if err:
            return k, err
        state = nxt(state, res)
    return None


FORGE = None  # `--contrefacons` (lot S1-c, bloc 8) : compteurs des contrefaçons croisées, sinon aucune.
FORGE_SAMPLES = []


def _bump(entries, field="count", delta=1):
    """Première entrée d'un registre trié, `field` augmenté de `delta` (None si le registre est vide)."""
    if not entries:
        return None
    first = entries[0]
    return (replace(first, **{field: getattr(first, field) + delta}),) + tuple(entries[1:])


def forgeries(result):
    """Lot S1-c (bloc 8, NBL-D297) : contrefaçons des registres de chaque chaîne, appliquées une à une à un résultat
    réel. Rend {nom : résultat contrefait} pour celles qui s'appliquent au tour (registre non vide)."""
    out = {}
    worlds = {w.id: w for w in result.final.worlds}
    if result.converts:
        c = result.converts[0]
        delta = 1 if c.count < worlds[c.world].population else -1
        out["convertis"] = replace(result, converts=_bump(result.converts, delta=delta))
    if result.robots is not None:
        human = sorted(w.id for w in result.final.worlds if w.owner and w.population and w.id not in result.robots
                       and w.kind == "ordinaire" and not w.mining_capacity)
        if human:
            out["robots_ajoutes"] = replace(result, robots=tuple(sorted(result.robots + (human[0],))))
        if result.robots:
            out["robots_retires"] = replace(result, robots=result.robots[1:])
    ex = result.exploration
    if ex is not None and ex.counts:
        out["meva_compteur"] = replace(result, exploration=replace(
            ex, counts=((ex.counts[0][0], ex.counts[0][1] + 1),) + tuple(ex.counts[1:])))
    if ex is not None and getattr(ex, "growth", ()):
        out["meva_croissance"] = replace(result, exploration=replace(ex, growth=((ex.growth[0][0], ex.growth[0][1] + 1),)
                                                                     + tuple(ex.growth[1:])))
    if ex is not None and getattr(ex, "mining", ()):
        m = ex.mining[0]
        out["meva_avance_miniere"] = replace(result, exploration=replace(ex, mining=((m[0], m[1], m[2] + 1),)
                                                                         + tuple(ex.mining[1:])))
    if result.bombs is not None:
        spare = sorted(w.id for w in result.final.worlds if w.id not in result.bombs.worlds)
        if spare:
            out["monde_bombe"] = replace(result, bombs=replace(
                result.bombs, worlds=tuple(sorted(result.bombs.worlds + (spare[0],)))))
    for name in ("population_cargo", "convert_cargo", "robot_cargo"):
        entries = getattr(result, name)
        if entries:
            out["cargaison:" + name] = replace(result, **{name: _bump(entries, delta=-1)})
    fleets = [f for f in result.final.fleets if f.owner is not None]
    others = sorted(p.id for p in result.players)
    if fleets and len(others) > 1:
        f = fleets[0]
        thief = next(p for p in others if p != f.owner)
        final = replace(result.final, fleets=tuple(replace(g, owner=thief) if g.id == f.id else g
                                                   for g in result.final.fleets))
        out["proprietaire_flotte"] = replace(result, phases=tuple(final if p.phase == "mise_au_point" else p
                                                                  for p in result.phases))
    for score in result.scores:
        if score.motives:
            (name, points), rest = score.motives[0], score.motives[1:]
            forged = replace(score, total=score.total + 1, motives=((name, points + 1),) + rest)
            out["motif:" + name] = replace(result, scores=tuple(forged if x is score else x for x in result.scores))
            break
    return out


RESTORE = None  # `--reprise` : compteurs des reprises, sinon aucune reprise.
RESTORE_SAMPLES = []  # (partie, tour, cause) des reprises refusées.


class Game(rm.Game):
    """`robotron_mi_partie.Game` sur l'instantané complet ; le lot gelé porte la rubrique des noms."""

    def __init__(self, state, reports, bindings):
        self.now = [H - TICK]
        self.app = GameTurns(bindings, reports, clock=lambda: self.now[0], mode=Mode.AUTOMATED)
        self.state, self.deadline = state, H
        self.app.open(state, self.deadline)
        self.now[0] = self.deadline - TICK
        self.binding = None

    def advance(self, seed):
        self.now[0] = self.deadline
        batch = self.app.close(self.state.turn)
        closed = None
        if FORGE is not None:
            from nebula import _checkpoint
            closed = _checkpoint.capture(self.app, self.__dict__.setdefault("plans", {}))
        try:
            self.app.resolve(self.state.turn, rm.seeded_draws(seed))
        except (InvalidTurn, UnsupportedScenario) as e:
            return f"{type(e).__name__}:{e}", None
        try:
            self.app.publish(self.state.turn)
        except Exception as error:
            # Projection d'un rapport impossible (format d'une combinaison jamais réunie).
            return f"publication:{type(error).__name__}:{error}", None
        result = self.app._publication._resolved[self.state.turn].result
        if RESTORE is not None or FORGE is not None:
            from nebula import _checkpoint
            plans = self.__dict__.setdefault("plans", {})
            plans[self.state.turn] = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
                _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        if RESTORE is not None:
            payload = _checkpoint.capture(self.app, plans)
            try:
                app2, plans2 = _checkpoint.restore(payload, lambda: self.deadline)
                RESTORE["reprise_ok" if _checkpoint.capture(app2, plans2) == payload else "REPRISE_differente"] += 1
            except ValueError as error:
                RESTORE["REPRISE_" + str(error)] += 1
                import traceback
                cause = error.__cause__ if error.__cause__ is not None else error
                where = "<".join(f"{f.name}:{f.lineno}" for f in reversed(traceback.extract_tb(cause.__traceback__)[-3:]))
                RESTORE_SAMPLES.append((self.state.game, self.state.turn, f"{type(cause).__name__}:{cause}", where))
        if closed is not None:
            self.forge(closed, batch, result, seed)
        replay = resolve_turn(self.state, batch.engine_batch, rm.seeded_draws(seed))
        gaps = oracle_points(self.state, result)
        if gaps and len(ORACLE_SAMPLES) < 20:
            ORACLE_SAMPLES.append((self.state.game, self.state.turn, gaps))
        self.state = nxt(self.state, result)
        self.deadline += timedelta(days=7)
        try:
            self.app.open(self.state, self.deadline)
        except Exception as error:
            # Résultat publié dont l'instantané suivant est refusé (levée reportée au tour suivant).
            cause = error.__cause__ if error.__cause__ is not None else error
            return f"ouverture:{type(cause).__name__}:{cause}", None
        self.now[0] = self.deadline - TICK
        return None, (replay == result, result)

    def submit(self, pid, orders):
        """Dépôt réel ; lot S1-c : chaque ordre refusé est compté une fois par code (`REFUS`, tours de fuzz)."""
        ok, errs = super().submit(pid, orders)
        refusals = getattr(self, "refusals", None)
        if refusals is not None:
            for ident, codes in errs.items():
                for code in codes:
                    if (pid, ident, code) not in self.refused_once:
                        self.refused_once.add((pid, ident, code))
                        refusals[code] += 1
        return ok, errs

    def forge(self, closed, batch, result, seed):
        """Lot S1-c (bloc 8) : chaque contrefaçon du tour, résolue sur une copie restaurée de la partie close, publiée,
        puis reprise ; la reprise doit la refuser. Registres actifs du tour comptés (`chaines:<n>`)."""
        from nebula import _checkpoint
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        forged = forgeries(result)
        chains = sum(bool(x) for x in (result.converts, result.robots, getattr(result.exploration, "counts", ()),
                                        result.population_cargo, result.convert_cargo, result.robot_cargo,
                                        any(e.kind == "piratage_flotte" for e in result.events),
                                        result.bombs and result.bombs.worlds))
        for name, fake in sorted(forged.items()):
            app, plans = _checkpoint.restore(closed, lambda: self.deadline)
            app.resolve(self.state.turn, rm.seeded_draws(seed))
            stored = app._publication._resolved[self.state.turn]
            app._publication._resolved[self.state.turn] = replace(stored, result=fake)
            try:
                app.publish(self.state.turn)
            except Exception:
                FORGE[name + ":publication_refusee"] += 1
                continue
            plans = dict(plans)
            plans[self.state.turn] = plan
            payload = _checkpoint.capture(app, plans)
            try:
                _checkpoint.restore(payload, lambda: self.deadline)
            except ValueError:
                FORGE[name + ":refusee"] += 1
            else:
                FORGE[name + ":ACCEPTEE"] += 1
                FORGE[f"ACCEPTEE_chaines:{chains}"] += 1
                if len(FORGE_SAMPLES) < 30:
                    FORGE_SAMPLES.append((self.state.game, self.state.turn, name, chains))

    def current_binding(self):
        """Rubrique des noms que la clôture gèlerait au tour ouvert (lu sur les rapports publiés)."""
        if not frozen_names_supported(self.state.profile):
            return None
        reports = tuple(self.report(p.id).known_names for p in self.state.players)
        return NamesFreeze.bind("0" * 64, reports, [p.id for p in self.state.players],
                                game=self.state.game, turn=self.state.turn)


# --------------------------------------------------------------------------- ordres propres aux classes


def class_orders(rng, report, me, role, orders, fuzz):
    """Ordres propres à la classe (et diplomatie), tirés du seul rapport publié ; refus du dépôt attendus parfois."""
    k = report.knowledge
    fresh = {w.id: w.details for w in k.worlds
             if not isinstance(w, BlackHoleIntel) and w.seen_turn == k.turn and w.details is not None}
    own = list(k.own_fleets)
    count = [0]

    def add(action, subject, target=None, amount=None, **extra):
        count[0] += 1
        orders.append(Order(f"{me.lower()}k{count[0]:02d}", me, action, subject, target, amount, **extra))

    rate = 0.5 if fuzz else 0.25
    encounters = list(k.encounters)
    if encounters and rng.random() < rate:
        target = rng.choice(encounters)
        add(rng.choice((Action.DECLARE_ALLY, Action.DECLARE_ALLY, Action.DECLARE_ENEMY, Action.DECLARE_PLUNDERER,
                        Action.GRANT_LOAD_MP, Action.GRANT_LOAD_POPULATION, Action.GRANT_UNLOAD_POPULATION)),
            me, target)
    for f in own:
        here = fresh.get(f.world)
        vc = getattr(f, "vc", 0)
        if role == "explorateur" and vc and rng.random() < rate:
            add(Action.MEVA, f.id, rng.choice(("P", "CM")), rng.randint(1, max(1, vc)))
        elif role == "pirate" and here is not None and here.owner not in (None, me) and rng.random() < rate:
            add(Action.PLUNDER_WORLD, f.id)
        elif role == "marchand" and vc and rng.random() < rate / 2:
            add(Action.CONVERT_VC_TO_VT, f.id, amount=rng.randint(1, vc))
        elif role == "marchand" and getattr(f, "cargo_mp", 0) and rng.random() < rate / 2:
            add(Action.UNLOAD_PC, f.id, None, rng.randint(1, 4))
        elif role == "missionnaire" and here is not None and here.owner == me and rng.random() < rate / 2:
            add(rng.choice((Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS)), f.id, None,
                None if rng.random() < 0.5 else rng.randint(1, 6))
        elif role == "missionnaire" and rng.random() < rate / 4:
            add(rng.choice((Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS)), f.id, None,
                None if rng.random() < 0.5 else rng.randint(1, 6))
        if fuzz and encounters and rng.random() < 0.03:
            add(Action.GIFT_FLEET, f.id, rng.choice(encounters))
    if role == "missionnaire":
        if encounters and rng.random() < rate / 3:
            add(Action.DECLARE_JIHAD, me, rng.choice(encounters))
        for wid, d in fresh.items():
            links = [w.links for w in k.worlds if w.id == wid]
            if d.owner == me and links and links[0] and rng.random() < rate:
                add(rng.choice((Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS)), wid, rng.choice(links[0]),
                    rng.randint(1, max(1, d.population // 3)))


def gen_orders(rng, report, me, role, mode):
    orders = list(rm.gen_orders(rng, report, me, mode, construction=True, attack=True, emigration=True, bomb=True,
                                cargo=True, rights=True, capture=True, robot_cargo=True, world_fire=True))
    class_orders(rng, report, me, role, orders, mode == "fuzz")
    rng.shuffle(orders)
    return tuple(orders)


# --------------------------------------------------------------------------- oracle de points (lot S1-b)

ORACLE = Counter()  # Comptes de l'oracle de points, par classe : `ok:<classe>` ou `ECART:<classe>`.
ORACLE_SAMPLES = []
ORACLE_MOTIVES = ("vaisseaux_detruits", "populations_detruites", "industries_detruites", "bombes_larguees",
                  "destructions_en_combat", "destructions_en_jihad")


def oracle_points(state, result):
    """Lot S1-b (NBL-D285) : points des destructions recalculés indépendamment du barème du moteur.

    Lit les seuls évènements publiés du résultat (jamais les traces `bareme:` ni le module `destruction_scores`),
    l'état qui précède le poids 14 et le registre du Jihad, et réécrit le barème de R02 (§ VI.1 à VI.7, NBL-D273,
    NBL-D274) : Robotron +2 par vaisseau, population ou industrie détruit et 200 par bombe ; Missionnaire −1 par
    destruction, +2 contre la cible de son Jihad ou (vaisseaux et populations) sur un monde corrompu par elle, −100 par
    bombe hors d'un monde de sa cible ; autres classes −1 par population détruite et −100 par bombe. Les parts d'un
    tir concentré sont refaites au prorata de la puissance exacte des tireurs publiés. Rend
    `{joueur: (motifs attendus, motifs publiés)}` pour chaque écart."""
    from nebula._combat_turn import attack_power, jihad_bonus, split_grouped_loss
    from nebula._jihad_turn import CORRUPTION_TURNS
    roles = {p.id: p.role for p in result.players}
    players = {p.id: p for p in result.players}
    labels = [f.phase for f in result.phases]
    before = result.phases[labels.index("14") - 1] if "14" in labels[1:] else result.phases[0]
    fleets, worlds = {f.id: f for f in before.fleets}, {w.id: w for w in before.worlds}
    aims = {j.missionary: j.target for j in (result.jihad.jihads if result.jihad else ())}
    records = {r.world: r for r in (state.jihad.worlds if state.jihad else ())}

    def corrupted(aim, site):
        if worlds.get(site) is not None and worlds[site].owner == aim:
            return True
        r = records.get(site)
        return r is not None and (r.first_owner == aim or dict(r.possession).get(aim, 0) >= CORRUPTION_TURNS)

    found = []  # (auteur, nature, victime, monde, nombre)
    grouped, shooters, step = {}, defaultdict(list), None
    for e in result.events:
        k = e.kind
        if k == "populations_tuees" and e.player is not None:
            found.append((e.player, "populations", e.target, e.subject, e.amount))
        if e.phase != "14":
            continue
        if k in ("populations_tuees_par_bombe", "populations_tuees_par_tir", "industries_detruites_par_tir",
                 "industries_detruites_par_bombe", "protections_detruites_par_bombe"):
            nature = ("populations" if "populations" in k else "industries" if "industries" in k else "vaisseaux")
            found.append((e.player, nature, e.target, e.subject, e.amount))
        elif k == "populations_detruites_en_cargaison":
            v = fleets[e.target]
            found.append((e.player, "populations", v.owner, v.world, e.amount))
        elif k in ("perte_vi_combat", "perte_vp_combat") and e.target in fleets:
            found.append((fleets[e.target].owner, "vaisseaux", e.player, e.subject, e.amount))
        elif k in ("perte_vc_combat", "perte_vt_combat"):
            if e.target is None:
                grouped[e.subject] = grouped.get(e.subject, 0) + e.amount
            else:
                found.append((fleets[e.target].owner, "vaisseaux", e.player, fleets[e.subject].world, e.amount))
        elif k == "tir_flotte":
            shooters[e.target].append(e.subject)
        elif k == "embuscade":
            step = e.target
        elif k in ("perte_vc_embuscade", "perte_vt_embuscade"):
            f = fleets.get(e.target)
            author = f.owner if f is not None and f.world == step else worlds[e.target].owner
            found.append((author, "vaisseaux", e.player, step, e.amount))
    for target, lost in grouped.items():
        victim = fleets[target]
        powers = tuple((s, attack_power(fleets[s], players[fleets[s].owner],
                                        jihad_bonus(aims, fleets[s].owner, victim.owner)))
                       for s in sorted(set(shooters[target])))
        for s, n in split_grouped_loss(lost, powers).items():
            if n:
                found.append((fleets[s].owner, "vaisseaux", victim.owner, victim.world, n))
    expected = {p: Counter() for p in roles}
    for author, nature, victim, site, n in found:
        role, c = roles[author], expected[author]
        if role == "robotron":
            c[{"vaisseaux": "vaisseaux_detruits", "populations": "populations_detruites",
               "industries": "industries_detruites"}[nature]] += 2 * n
        elif role == "missionnaire":
            aim = aims.get(author)
            if aim is not None and (victim == aim or (nature != "industries" and corrupted(aim, site))):
                c["destructions_en_jihad"] += 2 * n
            else:
                c["destructions_en_combat"] -= n
        elif nature == "populations":
            c["populations_detruites"] -= n
    bombed = {e.subject: e.target for e in result.events if e.kind == "monde_bombe"}
    for e in result.events:
        if e.kind == "largage_bombe":
            role = roles[e.player]
            if role == "robotron":
                expected[e.player]["bombes_larguees"] += 200
            elif not (role == "missionnaire" and bombed.get(e.target) is not None
                      and aims.get(e.player) == bombed.get(e.target)):
                expected[e.player]["bombes_larguees"] -= 100
    gaps = {}
    for score in result.scores:
        c = expected[score.player]
        if roles[score.player] == "robotron":
            want = {m: c[m] for m in ("vaisseaux_detruits", "populations_detruites", "bombes_larguees",
                                      "industries_detruites")}
        else:
            want = {m: c[m] for m in ORACLE_MOTIVES if c[m]}
        got = {m: v for m, v in score.motives if m in ORACLE_MOTIVES}
        ORACLE[("ok:" if got == want else "ECART:") + roles[score.player]] += 1
        if any(want.values()):
            ORACLE["non_nul:" + roles[score.player]] += 1  # Motifs du barème non nuls : l'oracle est exercé.
        if got != want:
            gaps[score.player] = (want, got)
    return gaps


# --------------------------------------------------------------------------- partie


def ddmin(state, orders, seed, code, binding):
    """Sous-lot minimal qui lève encore avec le même message."""
    cur, changed = list(orders), True
    while changed and len(cur) > 1:
        changed = False
        for i in range(len(cur)):
            trial = cur[:i] + cur[i + 1:]
            bad = chain(state, trial, seed, binding)
            if bad and bad[1] == code:
                cur, changed = trial, True
                break
    return tuple(cur)


def pending_mine_advance(state, orders, bad):
    """Lot S1-c : surpopulation d'un monde que l'avance minière d'une MEVA (registre `exploration.mining`, non publié au
    joueur, NBL-D278) rend minier aux tours suivants sans ordre."""
    if "surpopulation_et_mine" not in bad[1]:
        return False
    pending = {ident for ident, _, _ in getattr(state.exploration, "mining", ())}
    fleets = {f.id: f.world for f in state.fleets}
    reached = {o.target for o in orders} | {fleets.get(o.subject) for o in orders} | {o.subject for o in orders}
    return bool(pending & reached)


def piracy_secret(report, orders):
    """Lot S1-c : ordres d'un Pirate qui peuvent déclencher le piratage (étape automatique) d'une flotte d'autrui
    publiée sur le même monde : posture, arrivée, VC apportés, rupture d'alliance. La cargaison d'une flotte d'autrui n'est pas publiée
    (`[?]`, R02 p. 52, NBL-D112) ; le piratage d'une flotte chargée de populations relève du lot S3 (PC24)."""
    k = report.knowledge
    own = {f.id: f.world for f in k.own_fleets}
    crowded = {f.world for f in report.foreign_fleets if f.owner is not None}
    secret = set()
    for o in orders:
        if o.subject in own and o.action in (Action.SET_WAR, Action.MOVE, Action.ROUTE):
            ends = {own[o.subject], o.target} | set(getattr(o, "path", None) or ())
            if ends & crowded:
                secret.add(o.id)
        elif o.target in own and own[o.target] in crowded:
            secret.add(o.id)
        elif o.action is Action.DECLARE_ENEMY and any(
                f.owner == o.target and f.world in set(own.values()) for f in report.foreign_fleets):
            secret.add(o.id)  # rupture d'alliance envers un joueur présent sur une orbite du Pirate.
    return secret


def classify_alone(g, report, orders, seedk, binding, bad):
    hidden = rm.entering_unobserved(report, orders)
    if hidden and not chain(g.state, tuple(o for o in orders if o.id not in hidden), seedk, binding):
        return "monde_non_observe"
    from test_robotron_cargaison import foreign_info
    secret = foreign_info(report, orders)
    if secret and not chain(g.state, tuple(o for o in orders if o.id not in secret), seedk, binding):
        return "information_cachee"
    me = report.knowledge.player
    if "cargaison_populations_et_perte" in bad[1] and any(p.id == me and p.role == "pirate" for p in g.state.players):
        secret = piracy_secret(report, orders)
        if secret and not chain(g.state, tuple(o for o in orders if o.id not in secret), seedk, binding):
            return "information_cachee"
    if pending_mine_advance(g.state, orders, bad):
        return "avance_miniere_non_publiee"
    return "SEUL"


def game(seed, rng, warm, fuzz_turns, out, classes=CLASSES, traces=None):
    stats, alone, combined_codes, stops, samples = (out["stats"], out["alone"], out["combined"], out["stops"],
                                                    out["samples"])
    try:
        state, reports, bindings = make_start(rng, seed, classes)
    except Exception as e:
        stats["depart_refuse:" + type(e).__name__ + ":" + str(e)[:50]] += 1
        return
    roles = {p.id: p.role for p in state.players}
    bad = chain(state, (), seed, None, 1)
    if bad:
        stats["amorces_ecartees"] += 1
        stops[("depart", "sans", code_of(bad[1]))] += 1
        return
    try:
        g = Game(state, reports, bindings)
    except Exception as e:
        stats["ouverture_refusee:" + type(e).__name__ + ":" + str(e)[:60]] += 1
        return
    stats["parties"] += 1
    stats["joueurs"] += len(roles)
    for step in range(warm + fuzz_turns):
        mode = "bot" if step < warm else "fuzz"
        lots = {}
        # Lot S1-c : refus du dépôt par code, aux tours de fuzz (garde comprise).
        g.refusals, g.refused_once = (out["refusals"] if mode == "fuzz" else None), set()
        for p in g.state.players:
            report = g.report(p.id)
            orders = gen_orders(rng, report, p.id, roles[p.id], mode)
            if mode == "bot":
                orders = rm.bot_raids(rng, g.state, p.id, orders, p.dep)
            kept = g.deposit(p.id, orders, out["tally"] if mode == "fuzz" else None)
            if kept:
                lots[p.id] = (kept, report)
        seedk = seed * 100 + step
        binding = g.current_binding()
        base = chain(g.state, (), seedk, None, 3)
        if mode == "fuzz" and lots:
            if base:
                stats["base_sans_ordre_leve"] += 1
            else:
                for pid, (orders, report) in lots.items():
                    stats["lots_acceptes"] += 1
                    stats["ordres_acceptes"] += len(orders)
                    bad = chain(g.state, orders, seedk, binding)
                    if not bad:
                        continue
                    label = classify_alone(g, report, orders, seedk, binding, bad)
                    alone[(label, bad[0], code_of(bad[1]))] += 1
                    by_code = out["seul_samples"][code_of(bad[1])]
                    if label == "SEUL" and len(by_code) < SAMPLES_PER_CODE:
                        by_code.append((seed, step, pid, roles[pid], bad[0],
                                        ddmin(g.state, orders, seedk, bad[1], binding)))
                    if label == "SEUL" and len(samples) < 40:
                        samples.append((seed, step, pid, roles[pid], bad, ddmin(g.state, orders, seedk, bad[1], binding)))
        elif mode == "bot":
            stats["lots_amorce"] += len(lots)
        combined = [o for pid in sorted(lots) for o in lots[pid][0]]
        if lots:
            stats["tours_combines:" + mode] += 1
            err = run(g.state, combined, seedk, binding)[1]
            if err:
                stats["tour_combine_leve:" + mode] += 1
                combined_codes[(mode, code_of(err))] += 1
                # Lot S1-c : levée réelle si un lot seul lève déjà ce tour avec le même code (garde en défaut), sinon
                # information cachée entre joueurs (ordres ou cargaisons d'autrui).
                own = any(code_of(e) == code_of(err) for e in
                          (run(g.state, lots[q][0], seedk, binding)[1] for q in sorted(lots)) if e)
                out["combined_kind"][(mode, "levee_reelle" if own else "information_cachee", code_of(err))] += 1
                for pid in sorted(lots, key=lambda _: rng.random()):
                    g.submit(pid, ())
                    del lots[pid]
                    combined = [o for q in sorted(lots) for o in lots[q][0]]
                    if not run(g.state, combined, seedk, binding)[1]:
                        break
        err, info = g.advance(seedk)
        if err:
            stops[(mode, "avec" if lots else "sans", code_of(err))] += 1
            stats["parties_arretees"] += 1
            if traces is not None:
                traces[f"{seed}:{step}"] = "leve:" + code_of(err)
            return
        same, result = info
        if traces is not None:
            traces[f"{seed}:{step}"] = sha256(repr(result).encode()).hexdigest()[:16]
        stats["rejeu_identique" if same else "REJEU_DIFFERENT"] += 1
        for p in g.state.players:
            pub = repr(asdict(g.report(p.id)))
            if any(word in pub for word in INTERNAL):
                stats["FUITE"] += 1
        stats["tours_resolus:" + mode] += 1
    stats["parties_completes"] += 1


def play(base, count, warm=-1, fuzz_turns=5, classes=CLASSES, traces=None):
    rng = random.Random(base)
    out = {"stats": Counter(), "alone": Counter(), "combined": Counter(), "stops": Counter(), "samples": [],
           "tally": defaultdict(Counter), "refusals": Counter(), "combined_kind": Counter(),
           "seul_samples": defaultdict(list)}
    for i in range(count):
        w = warm if warm >= 0 else rng.randint(5, 10)
        game(base * 10000 + i, rng, w, fuzz_turns, out, classes, traces)
    return out


def by_category(out):
    table = Counter()
    for (label, _, code), n in out["alone"].items():
        table[(category(code), "seul:" + label, code)] += n
    for (mode, code), n in out["combined"].items():
        table[(category(code), "combine:" + mode, code)] += n
    for (mode, with_lots, code), n in out["stops"].items():
        table[(category(code), f"arret:{mode}:{with_lots}", code)] += n
    return table


def main(argv):
    global RESTORE
    flags = [a for a in argv[1:] if a.startswith("--")]
    args = [a for a in argv[1:] if not a.startswith("--")]
    if "--comparer" in flags:
        a, b = (json.load(open(p)) for p in args[:2])
        diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
        print(f"traces {len(a)} / {len(b)} ; differences {len(diff)}")
        for k in diff[:30]:
            print("DIFF", k, a.get(k), b.get(k))
        return 0 if not diff else 1
    if "--reprise" in flags:
        RESTORE = Counter()
    global FORGE
    if "--contrefacons" in flags:
        FORGE = Counter()
    classes = CLASSES
    for f in flags:
        if f.startswith("--classes="):
            classes = tuple(c for c in f.split("=", 1)[1].split(",") if c)
    base, count = int(args[0]), int(args[1])
    warm = int(args[2]) if len(args) > 2 else -1
    fz = int(args[3]) if len(args) > 3 else 5
    traces = {} if "--traces" in flags else None
    out = play(base, count, warm, fz, classes, traces)
    if traces is not None:
        json.dump(traces, sys.stdout, sort_keys=True)
        return 0
    print("STATS", dict(sorted(out["stats"].items())))
    if RESTORE is not None:
        print("REPRISES", dict(sorted(RESTORE.items())))
        for sample in RESTORE_SAMPLES[:10]:
            print("--- REPRISE_REFUSEE", *sample)
    if FORGE is not None:
        print("CONTREFACONS", dict(sorted(FORGE.items())))
        for sample in FORGE_SAMPLES[:30]:
            print("--- CONTREFACON_ACCEPTEE", *sample)
    print("ORACLE_POINTS", dict(sorted(ORACLE.items())))
    for sample in ORACLE_SAMPLES[:10]:
        print("--- ORACLE_ECART", *sample)
    print("SEULS", {f"{l}|{k}|{c}": n for (l, k, c), n in sorted(out["alone"].items())})
    print("COMBINES", {f"{m}|{c}": n for (m, c), n in sorted(out["combined"].items())})
    print("ARRETS", {f"{m}|{w}|{c}": n for (m, w, c), n in sorted(out["stops"].items())})
    print("COMBINES_CLASSES", {f"{m}|{k}|{c}": n for (m, k, c), n in sorted(out["combined_kind"].items())})
    print("REFUS", dict(sorted(out["refusals"].items())))
    print("SEULS_PAR_TOUR", dict(sorted(Counter(f"{l}|{k}" for (l, k, _), n in out["alone"].items()
                                                for _ in range(n)).items())))
    for code, found in sorted(out["seul_samples"].items()):
        for seed, step, pid, role, k, lot in found:
            print("--- SEUL", code, seed, step, pid, role, f"tour+{k}",
                  [(o.action.name, o.subject, o.target, o.amount) for o in lot])
    print("PAR_CATEGORIE")
    for (cat, where, code), n in sorted(by_category(out).items()):
        print(f"  {cat:20} {where:22} {code:70} {n}")
    for sample in out["samples"][:5]:
        print("--- ECHANTILLON", *sample[:5])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
