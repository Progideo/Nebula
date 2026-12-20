"""Mesure des gardes du dépôt (lot G, « gardes relâchées », NBL-D191 et suivantes).

Outil de recette hors de la découverte de `unittest` (nom sans préfixe `test`) ; la suite n'en joue qu'un
échantillon (`test_gardes_relachees`). Pour chaque lot tiré, le dépôt réel (`GameTurns.submit`) est rejoué en
retirant les ordres refusés pour un autre motif que les gardes mesurées, jusqu'à ce qu'il ne reste que des refus de
garde. Pour chaque code de garde du lot, le sous-lot sans les ordres refusés par une autre garde est redéposé avec
CE code contourné (`contourne`) : s'il est alors accepté, il est résolu seul, puis 3 tours sans ordre. Le refus est
« excessif » si la chaîne passe, « levée » si elle lève (code de la levée relevé, et si le lot entre dans un monde
non observé). Chaque lot accepté sans contournement est aussi résolu seul puis 3 tours sans ordre (invariant
NBL-D70) ; une levée y est classée comme dans `robotron_mi_partie.py`. Un tour n'est mesuré que si la base le
résout sans aucun lot (3 tours sans ordre).

Usage :

    PYTHONPATH=src:tests python3 tests/gardes_mesure.py robotron <graine> <parties> [mode]
    PYTHONPATH=src:tests python3 tests/gardes_mesure.py missionnaire <graine> <galaxies> [profil]
    PYTHONPATH=src:tests python3 tests/gardes_mesure.py tout <graine> <parties>
    PYTHONPATH=src:tests python3 tests/gardes_mesure.py parite <graine> <galaxies>
    PYTHONPATH=src:tests python3 tests/gardes_mesure.py parite-pirates <graine> <galaxies>
    PYTHONPATH=src:tests python3 tests/gardes_mesure.py dxr <graine> <galaxies>
    PYTHONPATH=src:tests python3 tests/gardes_mesure.py complet <graine> <parties>

`mode` du Robotron : celui de `robotron_mi_partie.py` (`""` pour `robotron-combat/1`, `robots`, `construction`,
`attaque`, `emigration`, `bombe`, `cargaison`, `cargaison-c3`, `cargaison-c4`, `robotron-cargaison`,
`robotron-tirs`) ; `profil` du Missionnaire : `missionnaire-jihad/1`, `missionnaire-cargaison/1`,
`missionnaire-tirs/1`. `tout` joue chaque mode et chaque profil et imprime le tableau par code. `--avant-e` mesure
le dépôt antérieur au lot Q, bloc E (`parite_fuzz.before_e`). Les lignes « (nouveau) code » comptent les lots
acceptés que ce dépôt antérieur refusait sous `code`, et leurs levées (lot seul puis 3 tours sans ordre).

Lot Q, bloc E : `parite` (et `parite-pirates`) tire les galaxies de `parite_fuzz.py` (profils lançables et maillons de
la chaîne) et dépose par le vrai `GameTurns.submit` d'une partie ouverte sur l'instantané ; les codes de P6
(NBL-D156 à NBL-D158), le plafond DEP de `knowledge.validate` et les refus fondés sur la fiche hors garde
(`fiche_research_refusals`, NBL-D252) deviennent contournables.

Lot S1-c : `complet` joue les parties 7 classes de `partie_complete_mesure.py` (`complet/1`) ; les codes de la garde de
`complet/1` (`COMPLETE_CODES`, `_complete_guard`) y deviennent contournables, en plus des précédents.
"""

from collections import Counter, defaultdict
from contextlib import contextmanager
import random
import sys

import nebula.turns as _turns
from nebula.coloniser import (
    MISSIONARY_CARGO_PROFILE, MISSIONARY_JIHAD_PROFILE, MISSIONARY_WORLD_FIRE_PROFILE, Action, InvalidTurn, Order,
    UnsupportedScenario,
)
from nebula.coloniser import EMIGRATIONS as _EMIGRATIONS
from nebula.knowledge import Review

# Codes contournables : ceux des gardes (`combat_guard`, `_jihad_overkill`) et ces codes de `knowledge.validate`.
VALIDATE_CODES = frozenset((
    "tirs_concentres_protections_hors_tranche",
    "ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche",
    # Lot Q, bloc E : refus du dépôt de P6 (NBL-D156 à NBL-D158) et plafond DEP de `knowledge.validate`.
    "interaction_en_trajet_hors_tranche",
    "quantite_chargement_mp_hors_tranche",
    "surpopulation_a_l_arrivee",
    "surpopulation_et_mine_hors_tranche",
    "up_au_dela_du_plafond",
))
ROBOTRON_MODES = ("", "robots", "construction", "attaque", "emigration", "bombe", "cargaison", "cargaison-c3",
                  "cargaison-c4", "robotron-cargaison", "robotron-tirs")
MISSIONARY_PROFILES = {
    "missionnaire-jihad/1": MISSIONARY_JIHAD_PROFILE,
    "missionnaire-cargaison/1": MISSIONARY_CARGO_PROFILE,
    "missionnaire-tirs/1": MISSIONARY_WORLD_FIRE_PROFILE,
}
FIRE, CFIRE, PFIRE = Action.FIRE, Action.CONDITIONAL_FIRE, Action.FIRE_PROTECTIONS


# Lot S1-c : codes de la garde de `complet/1` (`_complete_guard`, appelée par `knowledge.validate`), contournables dans
# la famille `complet` seulement (les familles existantes gardent leurs codes, à l'identique).
COMPLETE_CODES = frozenset((
    "cargaison_et_meva_hors_tranche",
    "dechargement_sur_monde_robotise_hors_tranche",
    "convertis_sur_monde_robotise_hors_tranche",
    "convertis_au_dela_de_la_population",
    "propriete_du_marche_hors_tranche",
    "cargaison_transfert_hors_tranche",
    "cargaison_cadeau_hors_tranche",
    "mine_robotisee_main_d_oeuvre_hors_tranche",
    "cargaison_et_piratage_hors_tranche",
    "cargaison_populations_et_trou_noir_hors_tranche",  # Revue de S1 (B1, NBL-D306).
    "robots_sur_monde_converti_hors_tranche",  # Seconde revue de S1 (B-1, NBL-D314).
    "nom_et_avance_miniere_hors_tranche",  # NBL-D323.
))


class _Guards:
    """Codes rendus par les gardes au dernier dépôt (pour savoir lesquels sont contournables)."""
    seen: set = set()
    extra: frozenset = frozenset()  # Lot S1-c : codes de `knowledge.validate` contournables en plus (`complet`).


@contextmanager
def contourne(codes=frozenset()):
    """Gardes du dépôt sans les codes `codes` ; relève les codes de garde produits."""
    codes = frozenset(codes)
    guard, overkill, validate = _turns.combat_guard, _turns._jihad_overkill, _turns.validate

    def keep(found):
        _Guards.seen.update(found)
        return {c: ids for c, ids in found.items() if c not in codes}

    def checked(*args, **kwargs):
        review = validate(*args, **kwargs)
        _Guards.seen.update(d.code for d in review.diagnostics if d.code in VALIDATE_CODES | _Guards.extra)
        return Review(tuple(d for d in review.diagnostics if d.code not in codes))

    # Lot Q, bloc E (NBL-D252) : refus fondés sur la fiche hors garde, absents des versions antérieures.
    fiche = getattr(_turns, "fiche_research_refusals", None)
    _turns.combat_guard = lambda *a, **k: keep(guard(*a, **k))
    _turns._jihad_overkill = lambda *a, **k: keep(overkill(*a, **k))
    _turns.validate = checked
    if fiche is not None:
        _turns.fiche_research_refusals = lambda *a, **k: keep(fiche(*a, **k))
    try:
        yield
    finally:
        _turns.combat_guard, _turns._jihad_overkill, _turns.validate = guard, overkill, validate
        if fiche is not None:
            _turns.fiche_research_refusals = fiche


def _errors(review):
    errs = defaultdict(set)
    for d in review.diagnostics:
        if d.severity == "erreur":
            for i in d.orders:
                errs[i].add(d.code)
            if not d.orders:
                errs["*"].add(d.code)
    return errs


def measure_lot(submit, chain, orders, table, profile, hidden=lambda orders, bad: False):
    """Réduit `orders` aux refus de garde, mesure chaque code contourné ; rend le lot réduit sans ses refus.

    `submit(orders)` : revue du dépôt réel ; `chain(orders)` : None ou (tour, levée) du lot seul puis 3 tours sans
    ordre ; `table[code]` : compteurs. `hidden(orders, levée)` : la levée tient à une information cachée (monde non
    observé, cargaison d'autrui), comme dans `robotron_mi_partie.py`.
    """
    for _ in range(6):
        if not orders:
            return ()
        _Guards.seen = set()
        with contourne():
            review = submit(orders)
        if review.accepted:
            return orders
        errs = _errors(review)
        if "*" in errs:
            return ()
        guards = _Guards.seen
        bad = {i for i, cs in errs.items() if cs - guards}
        if bad:
            orders = tuple(o for o in orders if o.id not in bad)
            continue
        break
    else:
        return ()
    codes = set().union(*errs.values())
    for code in sorted(codes):
        row = table[(profile, code)]
        row["lots_refuses"] += 1
        others = codes - {code}
        sub = tuple(o for o in orders if not (errs.get(o.id, set()) & others))
        bypassed = {code}
        for _ in range(3):
            # Une garde levée peut en masquer une autre (`review.accepted` les enchaîne) : on contourne aussi les
            # codes de garde ainsi révélés, et le lot reste compté sous `code`.
            _Guards.seen = set()
            with contourne(bypassed):
                review = submit(sub)
            revealed = set().union(set(), *_errors(review).values())
            if review.accepted or not revealed <= _Guards.seen:
                break
            bypassed |= revealed
        if not review.accepted:
            row["contournement_insuffisant"] += 1
            continue
        if len(bypassed) > 1:
            row["avec_garde_revelee"] += 1
        bad = chain(sub)
        if bad is None:
            row["refus_excessifs"] += 1
        else:
            label = "levees_non_observe" if hidden(sub, bad) else "levees_reelles"
            row[label] += 1
            row["levee:" + bad[1][:90]] += 1
    flagged = {i for i, cs in errs.items() if cs}
    return tuple(o for o in orders if o.id not in flagged)


# --------------------------------------------------------------------------- Robotron (mi-partie)

def robotron(base, count, mode="", table=None, stats=None, fuzz_turns=4):
    import robotron_mi_partie as rm
    table = defaultdict(Counter) if table is None else table
    stats = Counter() if stats is None else stats
    flags = dict(robots=mode == "robots", construction=mode == "construction", attack=mode == "attaque",
                 emigration=mode == "emigration", bomb=mode == "bombe", cargo=mode == "cargaison",
                 rights=mode == "cargaison-c3", capture=mode == "cargaison-c4",
                 robot_cargo=mode == "robotron-cargaison", world_fire=mode == "robotron-tirs")
    f = dict(flags)
    f["robot_cargo"] = f["robot_cargo"] or f["world_fire"]
    f["capture"] = f["capture"] or f["robot_cargo"]
    f["rights"] = f["rights"] or f["capture"]
    f["cargo"] = f["cargo"] or f["rights"]
    f["bomb"] = f["bomb"] or f["cargo"]
    f["emigration"] = f["emigration"] or f["bomb"]
    f["attack"] = f["attack"] or f["emigration"]
    f["construction"] = f["construction"] or f["attack"]
    rng = random.Random(base)
    for i in range(count):
        seed = base * 10000 + i
        warm = rng.randint(5, 10)
        try:
            state, reports = rm.make_start(rng, seed, f["robots"] or f["construction"], f["construction"], f["attack"],
                                           f["emigration"], f["bomb"], f["cargo"], f["rights"], f["capture"],
                                           f["robot_cargo"], f["world_fire"])
        except Exception:
            stats["depart_refuse"] += 1
            continue
        if rm.chain(state, (), seed, 1):
            continue
        try:
            g = rm.Game(state, reports)
        except Exception:
            continue
        profile = state.profile.slice
        stats["parties:" + profile] += 1
        for step in range(warm + fuzz_turns):
            fuzz = step >= warm
            seedk = seed * 100 + step
            base_ok = not fuzz or rm.chain(g.state, (), seedk, 3) is None
            lots, newly = {}, {}
            for p in g.state.players:
                report = g.report(p.id)
                orders = rm.gen_orders(rng, report, p.id, "fuzz" if fuzz else "bot", f["construction"], f["attack"],
                                       f["emigration"], f["bomb"], f["cargo"], f["rights"], f["capture"],
                                       f["robot_cargo"], f["world_fire"])
                if not fuzz:
                    orders = rm.bot_raids(rng, g.state, p.id, orders, p.dep)
                elif base_ok:
                    def submit(lot, pid=p.id):
                        return g.app.submit("c-" + pid, g.state.turn, tuple(lot)).review

                    def chained(lot):
                        return rm.chain(g.state, tuple(lot), seedk)

                    def hidden(lot, bad, report=report):
                        return _hidden(rm, g.state, report, lot, bad, seedk, f)

                    orders = measure_lot(submit, chained, tuple(orders), table, profile, hidden)
                    if orders and g.app.submit("c-" + p.id, g.state.turn, tuple(orders)).receipt is not None:
                        newly[p.id] = _newly(submit, orders)
                kept = g.deposit(p.id, orders)
                if kept:
                    lots[p.id] = (kept, report)
            if fuzz and base_ok:
                stats["tours_mesures:" + profile] += 1
                for pid, (orders, report) in lots.items():
                    bad = rm.chain(g.state, orders, seedk)
                    _accepted(table, stats, profile, bad,
                              bad is not None and _hidden(rm, g.state, report, orders, bad, seedk, f), len(orders),
                              newly.get(pid))
            # Lots combinés : on retire des lots tant que l'ensemble lève (information cachée entre joueurs).
            combined = [o for pid in sorted(lots) for o in lots[pid][0]]
            if lots and rm.run(g.state, combined, seedk)[1]:
                for pid in sorted(lots):
                    g.submit(pid, ())
                    del lots[pid]
                    combined = [o for q in sorted(lots) for o in lots[q][0]]
                    if not rm.run(g.state, combined, seedk)[1]:
                        break
            shots = {o.target for pid in lots for o in lots[pid][0] if o.action in (FIRE, CFIRE)}
            err, _ = g.advance(seedk)
            if err:
                stats["partie_arretee"] += 1
                break
            stats["cibles_videes_par_un_tir_accepte"] += _emptied(shots, g.state.fleets)
    return table, stats


# --------------------------------------------------------------------------- Partie complète (lot S1-c)

def complet(base, count, table=None, stats=None, fuzz_turns=4):
    """Lot S1-c (NBL-D269, NBL-D296) : parties 7 classes de `tests/partie_complete_mesure.py` (`complet/1`, petit
    format) ; amorce par les joueurs scriptés, puis tours de fuzz où chaque lot passe par `measure_lot` (codes de
    `combat_guard`, de P6 et de la garde de `complet/1` contournables), lot seul puis 3 tours sans ordre. Une levée est
    « non observée » si le classement du générateur (`classify_alone`) la range hors de « SEUL » (monde non observé,
    sortie d'un trou noir connu, cargaison d'autrui ; l'avance minière du joueur n'excuse plus rien, NBL-D307)."""
    import partie_complete_mesure as M
    import robotron_mi_partie as rm
    table = defaultdict(Counter) if table is None else table
    stats = Counter() if stats is None else stats
    name = "complet/1"
    rng = random.Random(base)
    _Guards.extra = COMPLETE_CODES
    try:
        for i in range(count):
            seed = base * 10000 + i
            try:
                state, reports, bindings = M.make_start(rng, seed)
            except Exception:
                stats["depart_refuse"] += 1
                continue
            if M.chain(state, (), seed, None, 1):
                continue
            try:
                g = M.Game(state, reports, bindings)
            except Exception:
                continue
            roles = {p.id: p.role for p in state.players}
            stats["parties:" + name] += 1
            warm = rng.randint(5, 10)
            for step in range(warm + fuzz_turns):
                fuzz = step >= warm
                seedk = seed * 100 + step
                binding = g.current_binding()
                base_ok = not fuzz or M.chain(g.state, (), seedk, None, 3) is None
                lots = {}
                for p in g.state.players:
                    report = g.report(p.id)
                    orders = M.gen_orders(rng, report, p.id, roles[p.id], "fuzz" if fuzz else "bot")
                    if not fuzz:
                        orders = rm.bot_raids(rng, g.state, p.id, orders, p.dep)
                    elif base_ok:
                        def submit(lot, pid=p.id):
                            return g.app.submit("c-" + pid, g.state.turn, tuple(lot)).review

                        def chained(lot):
                            return M.chain(g.state, tuple(lot), seedk, binding)

                        def hidden(lot, bad, report=report):
                            return M.classify_alone(g, report, tuple(lot), seedk, binding, bad) != "SEUL"

                        orders = measure_lot(submit, chained, tuple(orders), table, name, hidden)
                    kept = g.deposit(p.id, orders)
                    if kept:
                        lots[p.id] = (kept, report)
                if fuzz and base_ok:
                    stats["tours_mesures:" + name] += 1
                    for pid, (orders, report) in lots.items():
                        bad = M.chain(g.state, orders, seedk, binding)
                        hide = bad is not None and M.classify_alone(g, report, orders, seedk, binding, bad) != "SEUL"
                        _accepted(table, stats, name, bad, hide, len(orders))
                combined = [o for pid in sorted(lots) for o in lots[pid][0]]
                if lots and M.run(g.state, combined, seedk, binding)[1]:
                    for pid in sorted(lots):
                        g.submit(pid, ())
                        del lots[pid]
                        combined = [o for q in sorted(lots) for o in lots[q][0]]
                        if not M.run(g.state, combined, seedk, binding)[1]:
                            break
                err, _ = g.advance(seedk)
                if err:
                    stats["partie_arretee"] += 1
                    break
    finally:
        _Guards.extra = frozenset()
    return table, stats


def _emptied(targets, fleets) -> int:
    """Flottes visées par un tir accepté et vides après la résolution (destruction complète, NBL-D163)."""
    return sum(1 for f in fleets if f.id in targets and not f.vc + f.vt)


def _hidden(rm, state, report, orders, bad, seedk, f):
    """Classement de `robotron_mi_partie.game` : monde non observé (retrait ou lot réduit), cargaison d'autrui."""
    hidden = rm.entering_unobserved(report, orders)
    if hidden and not rm.chain(state, tuple(o for o in orders if o.id not in hidden), seedk):
        return True
    if hidden and {o.id for o in rm.ddmin(state, orders, seedk, bad[1])} <= hidden:
        return True
    if f["cargo"]:
        if f["robot_cargo"]:
            from test_robotron_cargaison import foreign_info as foreign_fire
        else:
            from test_cargaison_populations import foreign_fire
        secret = foreign_fire(report, orders)
        if secret and not rm.chain(state, tuple(o for o in orders if o.id not in secret), seedk):
            return True
    return False


def _accepted(table, stats, profile, bad, hidden, size, newly=None):
    row = table[(profile, "(lots acceptés)")]
    row["lots_acceptes"] += 1
    stats["ordres_acceptes"] += size
    if bad is not None:
        row["levees_non_observe" if hidden else "levees_reelles"] += 1
        row["levee:" + bad[1][:90]] += 1
    if newly:
        # Lot Q, bloc E : lot accepté que le dépôt antérieur (`parite_fuzz.before_e`) refusait, par code d'avant.
        for code in sorted(newly):
            fresh = table[(profile, "(nouveau) " + code)]
            fresh["lots_acceptes"] += 1
            if bad is not None:
                fresh["levees_non_observe" if hidden else "levees_reelles"] += 1
                fresh["levee:" + bad[1][:90]] += 1


def _newly(submit, lot):
    """Codes d'erreur du dépôt antérieur au lot Q, bloc E pour un lot accepté aujourd'hui (vide : déjà accepté ;
    None : outil lancé sur une version sans `before_e`)."""
    import nebula.knowledge as knowledge
    if not hasattr(knowledge, "shield_transit_tolerated"):
        return None
    import parite_fuzz as pf
    with pf.before_e():
        review = submit(lot)
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


# --------------------------------------------------------------------------- Missionnaire (Jihad)

def missionary_orders(rng, state, ident):
    """Tirs de toutes les flottes armées sur des flottes d'autrui du même monde (toutes tailles), sur les
    protections (parfois deux flottes sur le même monde), déclarations de Jihad et recherche ATT."""
    from test_missionnaire_jihad import J
    worlds = {w.id: w for w in state.worlds}
    orders = []
    me = next(p for p in state.players if p.id == ident)

    def add(action, subject, target=None, amount=None):
        orders.append(Order(f"{ident.lower()}-g{len(orders)}", ident, action, subject, target, amount))

    if me.role == "missionnaire" and rng.random() < 0.3:
        add(J, ident, rng.choice([p.id for p in state.players if p.id != ident]))
    home = next((w.id for w in state.worlds if w.owner == ident), None)
    if rng.random() < 0.15 and home is not None:
        add(Action.RESEARCH_ATT, home, None, rng.randint(1, 6))
    for f in state.fleets:
        if f.owner != ident or not (f.vc + f.vt) or rng.random() < 0.2:
            continue
        site = worlds[f.world]
        targets = [g.id for g in state.fleets if g.world == f.world and g.owner not in (None, ident)]
        roll = rng.random()
        if site.owner not in (None, ident) and (site.vi or site.vp) and roll < 0.35:
            add(PFIRE, f.id)
        elif targets:
            add(FIRE if roll < 0.75 else CFIRE, f.id, rng.choice(targets))
    return tuple(orders)


def missionary(base, count, slice_name="missionnaire-jihad/1", table=None, stats=None):
    import test_missionnaire_cargaison as c5
    import test_missionnaire_jihad as m7
    import test_missionnaire_tirs as mt
    from test_missionnaire_conversion import seeded_draws
    table = defaultdict(Counter) if table is None else table
    stats = Counter() if stats is None else stats
    rng = random.Random(base)
    if slice_name == "missionnaire-jihad/1":
        make, finish, following, open_game = (lambda rng, seed: m7.jihad_state(rng, seed, MISSIONARY_JIHAD_PROFILE),
                                              m7.finish, m7.following, m7.open_game)
    else:
        make = c5.cargo_state if slice_name == "missionnaire-cargaison/1" else mt.fire_state
        finish, following, open_game = c5.finish, c5.following, c5.open_game

    def run(state, orders, seed):
        try:
            return finish(*orders, state=state, draws=seeded_draws(seed)), None
        except (InvalidTurn, UnsupportedScenario) as error:
            return None, f"{type(error).__name__}:{error}"

    def chain(state, orders, seed, idle=3):
        for k in range(1 + idle):
            result, err = run(state, orders if k == 0 else (), seed + k)
            if err:
                return k, err
            state = following(state, result, f"v{state.turn + 1}")
        return None

    for i in range(count):
        seed = base * 10000 + i
        state = make(rng, seed)
        stats["parties:" + slice_name] += 1
        for step in range(2):
            if chain(state, (), seed, 3) is not None:
                break
            stats["tours_mesures:" + slice_name] += 1
            app = open_game(state)
            batch = []
            for p in state.players:
                account = "compte-" + p.id.lower()

                def submit(lot, account=account, turn=state.turn):
                    return app.submit(account, turn, tuple(lot)).review

                lot = measure_lot(submit, lambda lot: chain(state, tuple(lot), seed),
                                  missionary_orders(rng, state, p.id), table, slice_name)
                if lot and app.submit(account, state.turn, lot).receipt is not None:
                    fresh = _newly(submit, lot)
                    app.submit(account, state.turn, lot)
                    _accepted(table, stats, slice_name, chain(state, lot, seed), False, len(lot), fresh)
                    batch.extend(lot)
            result, err = run(state, tuple(batch), seed)
            if not err:
                stats["cibles_videes_par_un_tir_accepte"] += _emptied(
                    {o.target for o in batch if o.action in (FIRE, CFIRE)}, result.final.fleets)
            if err:
                stats["tour_combine_leve"] += 1
                result, err = run(state, (), seed)
                if err:
                    break
            state = following(state, result, f"v{state.turn + 1}")
    return table, stats


# --------------------------------------------------------------------------- Profils lançables (lot Q, bloc E)

def _walk(rng, worlds, start, length):
    path, here = [], start
    for _ in range(length):
        here = rng.choice(worlds[here].links)
        path.append(here)
    return tuple(path)


def parite_orders(rng, state, ident):
    """Ordres de `parite_fuzz.random_orders`, plus des trajets de 2 ou 3 sauts (traversées), des tirs sur les
    protections et de la recherche (lot Q, bloc E : NBL-D156, tirs concentrés, plafonds)."""
    import parite_fuzz as pf
    from nebula.coloniser import RouteOrder, action_supported
    orders = list(pf.random_orders(rng, state, ident))
    worlds = {w.id: w for w in state.worlds}
    profile = state.profile

    def add(action, *args, kind=Order, **kwargs):
        if action_supported(profile, action):
            orders.append(kind(f"{ident.lower()}-x{len(orders)}", ident, action, *args, **kwargs))

    busy = {o.subject for o in orders}
    for f in state.fleets:
        if f.owner != ident or f.id in busy:
            continue
        roll = rng.random()
        if roll < 0.35:
            add(Action.ROUTE, f.id, kind=RouteOrder, path=_walk(rng, worlds, f.world, rng.choice((2, 2, 3))))
        elif roll < 0.5:
            add(PFIRE, f.id)
    for w in state.worlds:
        if w.owner == ident and rng.random() < 0.1:
            action = rng.choice((Action.RESEARCH_ATT, Action.RESEARCH_DEF, Action.RESEARCH_RAD, Action.RESEARCH_ALI,
                                 Action.RESEARCH_DEP))
            add(action, w.id, amount=rng.randint(1, 12))
    return tuple(orders)


def parite(base, count, profiles=None, table=None, stats=None, pirates=False, measured=2):
    """Galaxies de `parite_fuzz.random_state` (profils lançables et maillons) : dépôt réel (`GameTurns.submit` d'une
    partie ouverte sur l'instantané, `parite_fuzz._open_game`), lot seul puis 3 tours sans ordre."""
    import parite_fuzz as pf
    from test_turns import H, TICK
    table = defaultdict(Counter) if table is None else table
    stats = Counter() if stats is None else stats
    chosen = profiles or (pf.PIRATE_PROFILES if pirates else pf.PROFILES)

    def chain(state, orders, seed, idle=3):
        for k in range(1 + idle):
            result, err = pf.outcome_of(state, orders if k == 0 else (), seed + k)
            if err:
                return k, err
            state = pf.following(state, result, state.turn + 1)
        return None

    for name, profile in chosen:
        for i in range(count):
            seed = base * 10000 + i
            rng = random.Random(f"gardes-{base}-{name}-{'pirates-' if pirates else ''}{i}")
            state = pf.random_state(rng, profile, seed, pirates=pirates)
            stats["parties:" + name] += 1
            for _ in range(measured):
                if chain(state, (), seed) is not None:
                    break
                stats["tours_mesures:" + name] += 1
                try:
                    app = pf._open_game(state, lambda: H - TICK)
                except Exception:
                    stats["ouverture_refusee:" + name] += 1
                    break
                batch = []
                for p in state.players:
                    account = "compte-" + p.id.lower()

                    def submit(lot, account=account, turn=state.turn):
                        return app.submit(account, turn, tuple(lot)).review

                    def hidden(lot, bad, ident=p.id, state=state):
                        return _parite_hidden(state, ident, lot, seed, chain)

                    lot = measure_lot(submit, lambda lot: chain(state, tuple(lot), seed),
                                      parite_orders(rng, state, p.id), table, name, hidden)
                    if lot and app.submit(account, state.turn, lot).receipt is not None:
                        fresh = _newly(submit, lot)
                        app.submit(account, state.turn, lot)
                        bad = chain(state, lot, seed)
                        _accepted(table, stats, name, bad, bad is not None and hidden(lot, bad), len(lot), fresh)
                        batch.extend(lot)
                result, err = pf.outcome_of(state, tuple(batch), seed)
                if err:
                    stats["tour_combine_leve"] += 1
                    result, err = pf.outcome_of(state, (), seed)
                    if err:
                        break
                state = pf.following(state, result, state.turn + 1)
    return table, stats


def dxr_orders(rng, state, ident):
    """Lot Q, bloc E (Q28) : « D x R » des flottes porteuses de robots sur un monde d'autrui, avec des transferts de
    VC vers les VP ou les VI de ce monde et parfois un tir sur ses protections, plus le lot de `robot_orders`."""
    import test_robotron_cargaison as r8
    worlds = {w.id: w for w in state.worlds}
    carried = {e.fleet: e.count for e in state.robot_cargo or ()}
    orders = list(r8.robot_orders(rng, state, ident)) if rng.random() < 0.3 else []
    for f in state.fleets:
        here = worlds.get(f.world)
        if f.owner != ident or not carried.get(f.id) or here is None or here.owner in (None, ident):
            continue
        orders.append(Order(f"{ident.lower()}-d{len(orders)}", ident, Action.UNLOAD_ROBOTS, f.id, None,
                            None if rng.random() < 0.5 else rng.randint(1, carried[f.id] + 1)))
        mates = [g for g in state.fleets if g.owner == ident and g.world == f.world and g.vc]
        for g in mates:
            roll = rng.random()
            if roll < 0.35:
                orders.append(Order(f"{ident.lower()}-d{len(orders)}", ident, Action.TRANSFER_VC_TO_VP, g.id, None,
                                    rng.randint(1, g.vc)))
            elif roll < 0.7:
                orders.append(Order(f"{ident.lower()}-d{len(orders)}", ident, Action.TRANSFER_VC_TO_VI, g.id, None,
                                    rng.randint(1, g.vc)))
            elif roll < 0.8:
                orders.append(Order(f"{ident.lower()}-d{len(orders)}", ident, PFIRE, g.id))
    seen, unique = set(), []
    for o in orders:
        if o.id not in seen:
            seen.add(o.id)
            unique.append(o)
    return tuple(unique)


def dxr(base, count, table=None, stats=None):
    """Lot Q, bloc E (Q28, NBL-D259) : galaxies de `test_robotron_cargaison.robot_state` (C4 et robots à bord), dépôt
    réel, lot seul puis 3 tours sans ordre."""
    import robotron_mi_partie as rm
    import test_cargaison_declarations as c3
    import test_robotron_cargaison as r8
    table = defaultdict(Counter) if table is None else table
    stats = Counter() if stats is None else stats
    name = "robotron-cargaison/1 (D x R)"
    rng = random.Random(base)
    for i in range(count):
        seed = base * 10000 + i
        try:
            state = r8.robot_state(rng, seed)
        except Exception:
            stats["depart_refuse"] += 1
            continue
        if rm.chain(state, (), seed) is not None:
            continue
        stats["tours_mesures:" + name] += 1
        app = c3.open_game(state)
        for p in state.players:
            account = "compte-" + p.id.lower()

            def submit(lot, account=account, turn=state.turn):
                return app.submit(account, turn, tuple(lot)).review

            lot = measure_lot(submit, lambda lot: rm.chain(state, tuple(lot), seed), dxr_orders(rng, state, p.id),
                              table, name)
            if lot and app.submit(account, state.turn, lot).receipt is not None:
                fresh = _newly(submit, lot)
                app.submit(account, state.turn, lot)
                stats["dxr_acceptes"] += sum(o.action is Action.UNLOAD_ROBOTS for o in lot)
                _accepted(table, stats, name, rm.chain(state, lot, seed), False, len(lot), fresh)
    return table, stats


def _parite_hidden(state, ident, orders, seed, chain):
    """Information cachée des galaxies de `parite_fuzz` : le lot entre (émigration, déplacement, trajet) dans un monde
    que le joueur n'observe pas ce tour, et le lot sans ces ordres ne lève plus."""
    import parite_fuzz as pf
    view, _ = pf.view_of(state, ident)
    seen = {w.id for w in view.worlds if w.seen_turn == view.turn and w.details is not None}
    entering = set()
    for o in orders:
        reached = (o.path if o.action is Action.ROUTE else
                   (o.target,) if o.action in (Action.MOVE,) or o.action in _EMIGRATIONS else ())
        if any(step not in seen for step in reached or ()):
            entering.add(o.id)
    return bool(entering) and chain(state, tuple(o for o in orders if o.id not in entering), seed) is None


# --------------------------------------------------------------------------- Tableau

COLUMNS = ("lots_refuses", "refus_excessifs", "levees_reelles", "levees_non_observe", "contournement_insuffisant",
           "lots_acceptes")


def render(table, by_profile=False):
    totals = defaultdict(Counter)
    for (profile, code), row in table.items():
        totals[(profile, code) if by_profile else code].update(row)
    lines = ["| code | " + " | ".join(COLUMNS) + " |", "|" + "---|" * (len(COLUMNS) + 1)]
    for key in sorted(totals, key=str):
        row = totals[key]
        lines.append(f"| {key} | " + " | ".join(str(row[c]) for c in COLUMNS) + " |")
    raises = Counter()
    for key, row in totals.items():
        for k, v in row.items():
            if k.startswith("levee:"):
                raises[(key, k[6:])] += v
    for (key, why), n in sorted(raises.items(), key=str):
        lines.append(f"  levée {key} : {why} ×{n}")
    return "\n".join(lines)


def main(argv):
    if "--avant-e" in argv:
        # Lot Q, bloc E : tout le dépôt antérieur au bloc (`parite_fuzz.before_e`), colonne « refus avant ».
        import parite_fuzz as pf
        with pf.before_e():
            return main([a for a in argv if a != "--avant-e"])
    argv = list(argv)
    flags = [a for a in argv if a.startswith("--")]
    argv = [a for a in argv if not a.startswith("--")] + flags
    family, base, count = argv[0], int(argv[1]), int(argv[2])
    extra = argv[3] if len(argv) > 3 and not argv[3].startswith("--") else None
    table, stats = defaultdict(Counter), Counter()
    if family in ("robotron", "tout"):
        for mode in ((extra if extra is not None else "",) if family == "robotron" else ROBOTRON_MODES):
            robotron(base, count, mode, table, stats)
    if family in ("missionnaire", "tout"):
        for name in ((extra or "missionnaire-jihad/1",) if family == "missionnaire" else MISSIONARY_PROFILES):
            missionary(base, count * 4, name, table, stats)
    if family == "complet":
        complet(base, count, table=table, stats=stats)
    if family == "dxr":
        dxr(base, count, table=table, stats=stats)
    if family in ("parite", "parite-pirates"):
        parite(base, count, table=table, stats=stats, pirates=family == "parite-pirates")
    print(dict(sorted(stats.items())))
    print(render(table, by_profile="--profils" in argv))


if __name__ == "__main__":
    main(sys.argv[1:])
