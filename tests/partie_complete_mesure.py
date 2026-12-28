"""Générateur de partie 7 classes pour `complet/1` (lot S1, § 5.7 de `docs/archives/partie-complete.md`, NBL-D268 à NBL-D281).

Outil de recette hors de la découverte de `unittest` (nom sans préfixe `test`) ; la suite n'en joue qu'un
échantillon (`test_partie_complete.GeneratorSampleTests`). Usage :

    PYTHONPATH=src:tests python3 tests/partie_complete_mesure.py <graine> <parties> [tours_amorce] [tours_fuzz]
        [--reprise] [--contrefacons] [--traces] [--classes=empereur,robotron,...]
        [--jusqu-a-la-finale] [--moyen] [--tresors=mondes|flottes] [--amorces-seules] [--sans-pillages] [--sans-noms] [--sans-tactique]
        [--foi]

(`tours_amorce` -1 : 5 à 10 tirés au sort ; mesure du lot S1-a : `<graine> 300 -1 5`, petit format).

Structure, sur le modèle de `tests/robotron_mi_partie.py` :

- départ réel : galaxie générée (`generate_galaxy`, trous noirs possibles), dossier de départ gelé (`freeze_start`),
  instantané et rapports du tour zéro de `local_pilot.pilot_snapshot` et `pilot_reports` (tous les registres amorcés),
  de 7 à 10 joueurs, chaque classe présente au moins une fois, classes répétées tirées au sort ; mondes non possédés
  retouchés (population, plafond, MP, mines neutres, parfois industries) ; le monde de départ d'un Robotron robotisé
  une fois sur deux (instantané d'arbitre, NBL-D75) ; une flotte sur deux reçoit 25 à 35 VC (bombes possibles).
  Petit format : 40 à 70 mondes (MIN_HOME_JUMPS = 6 sépare les départs : 20 à 40 mondes ne suffisent pas à
  7 joueurs, voir `docs/archives/partie-complete.md` § 5.7) ;
- tours d'amorce joués par des joueurs scriptés (ordres de `robotron_mi_partie.gen_orders` en mode « bot », avec
  toutes les familles d'ordres, plus les ordres propres à chaque classe), chaque lot passant par le dépôt réel
  (`GameTurns.submit`, aperçu et garde compris) ;
- puis tours de fuzz tirés du seul rapport publié (mode « fuzz ») ;
- mesures : chaque lot accepté est résolu seul, puis suivi de trois tours sans ordre (invariant NBL-D70) ; une levée
  est classée « monde_non_observe » (ordres vers un monde non observé, ou lot réduit qui ne tient qu'à eux),
  « sortie_de_trou_noir » (saut vers un trou noir connu : sortie tirée au sort, D14 ; jamais pour une levée de
  cargaison vivante, que le dépôt refuse, NBL-D306), « information_cachee » (cargaison d'autrui non publiée,
  déchargement chez autrui) ou « SEUL » ; avec `--amorces-seules` (revue de S1, NBL-D308), les lots des tours
  d'amorce sont mesurés de même (`AMORCES_SEULES`, `bot|levee_reelle|…` pour une levée réelle) ; puis le tour
  combiné (tous les lots) est résolu, et des lots sont retirés tant qu'il lève (information cachée entre joueurs) ;
  rejeu (`resolve_turn` sur le lot gelé : même résultat) ; reprise (`--reprise` : capture et restauration de toute
  la partie après chaque tour publié) ; fuites (motifs internes dans un rapport publié) ; oracle de points (lot S1-b,
  NBL-D285 : `oracle_points` recalcule les motifs du barème des destructions de chaque joueur depuis les seuls
  évènements publiés, sans le module `destruction_scores` ni ses traces, et compte `ok:<classe>`, `ECART:<classe>` et
  `non_nul:<classe>` dans `ORACLE_POINTS`).

Chaque levée est comptée par code et rangée dans l'une des catégories du classement de S1-a (`CATEGORIES`,
`docs/archives/partie-complete.md` § 5.8) : « structurel », « interaction_S2 », « interaction_S3 », « information_cachee »
ou « non_classe ». La sortie donne `STATS`, `SEULS` (levées des lots seuls), `COMBINES` (levées des tours
combinés), `ARRETS` (tour sans lot qui lève), `PAR_CATEGORIE`, `REPRISES` et quelques échantillons.

Lot S1-d (NBL-D305) : `--jusqu-a-la-finale` fixe le dernier tour de la partie au dernier tour joué (amorce plus
fuzz), pose des trésors sur des mondes, puis vérifie la finale (`FINALE`) : rien de lisible avant la publication du
dernier tour, classement de l'archive de chaque joueur contre le cumul des scores publiés (place, total, ex æquo),
reprise de la partie finie, tour suivant refusé, oracle des trésors et des bonus finaux (`oracle_treasures`) ;
`--moyen` joue le format moyen (12 à 16 joueurs, 150 à 300 mondes) ; `--tresors=mondes` ou `--tresors=flottes` pose
des trésors sans finale (les porteurs relèvent du lot S3, PC31) ; avec `--contrefacons`, les deux derniers tours
d'une partie jouée jusqu'à la finale reçoivent aussi les contrefaçons de `final_forgeries` (classement, bonus,
motifs, registres du Jihad et de l'Explorateur).

Seconde revue de S1 (NBL-D317) : tant qu'une avance minière attend (`pending_mines`), l'horizon sans ordre de `chain` va jusqu'au tour qui suit l'ouverture
de la mine ; une ouverture de mine qui lève est classée `avance_miniere_en_cours` (tour combiné, arrêt) et jamais
`base_sans_ordre` ; excuse `avance_miniere_d_autrui` (information cachée) quand la levée d'un lot seul disparaît sans
les avances des mondes d'autres propriétaires. Les pillages de mondes possédés (« M_m P ») manquaient aux ordres
tirés (le Pirate n'y nommait qu'une flotte : refus du dépôt) ; ils mesurent aussi le rejeu des pillages à la reprise
(NBL-D315).

Pillages (NBL-D319 à NBL-D322) : le pillage d'un monde possédé est tiré par défaut, pour toutes les classes ;
`--sans-pillages` rend les tirages antérieurs (mesures des § 5.8.1 à 5.8.9 et des graines 501 à 603 du § 5.8.10) ;
`--pillages`, devenu sans effet, reste accepté. `oracle_pillages` recalcule, depuis les seuls évènements publiés et
les cadres du résultat, les points de chaque pillage (R02 § VI.2 p. 27 : 80, 50, 40, 30, puis 20 au Pirate selon le
rang du pillage du monde ; § V.2 p. 23 : −40 aux autres classes), la perte (un tiers, D16 ; aucune sur un monde
robotisé) et, quand seule la conversion touche les convertis du monde au tour, leur part au prorata N / C ; il compte
`pillages_ok:<classe>`, `PILLAGES_ECART:<classe>` et les pillages par famille (`pillage:robotise`, `:convertis`,
`:mine`, `:avance_miniere`, `:bombe`, `:tresor`, `:ordinaire`) dans `ORACLE_POINTS`.

Lot S2, bloc 0 (NBL-D329 à NBL-D331) : avec `--reprise`, chaque tour repris est vérifié par rejeu, puis chaque partie
complète est installée dans un fichier SQLite, rouverte et vérifiée en entier par `verify_game` (`VERIFICATION`) ;
avec `--contrefacons`, une contrefaçon que la reprise accepte passe par la même vérification : `:refusee` (reprise),
`:verification_seule` (rejeu divergent) ou `:ACCEPTEE` (ni l'une ni l'autre) ; familles ajoutées : `limit_forgeries`
(limites de NBL-D328) et `snapshot_forgeries` (instantané ouvert qui s'écarte du résultat précédent).

Lot S2, bloc 1 (NBL-D333) : chaque joueur nomme parfois un de ses mondes, mines d'abord ; `--sans-noms` rend les tirages
antérieurs. `oracle_noms` suit le nom de chaque monde (`nom:<famille>`, `nom_garde:<changement>`, `nom_publie:mine`,
`noms_ok`, `NOMS_ECART`) ; `name_forgeries` ajoute les contrefaçons `nom:*`.
Robots et Foi (NBL-D334, NBL-D335) : l'excuse `hidden_mission` est retirée, sa levée n'existe plus ; `oracle_foi`
recalcule les convertis tués par des robots ou des bombes et les martyrs (`foi_ok`, `FOI_ECART`). Ces rencontres sont
rares dans une partie tirée au sort : `--foi` sème des convertis au départ (`seed_faiths`) et dirige une partie des
ordres vers elles (`faith_orders`), bombes comprises.

`--traces` écrit, au lieu des compteurs, l'empreinte JSON de chaque tour résolu (différentiels entre deux moteurs
lancés dans des processus séparés, `PYTHONPATH=<src d'une autre version>:tests`) ; `--comparer a.json b.json`
compare deux traces. `--classes=...` restreint les classes tirées (chaque classe nommée au moins une fois).
"""
from collections import Counter, defaultdict
from dataclasses import asdict, fields, replace
from datetime import timedelta
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

from nebula.coloniser import (
    COMPLETE_PROFILE, CRUEL_PROFILE, Action, Fleet, FrozenOrders, FrozenOrdersWithNames, InvalidTurn, MiningWorld, Order, PlunderedWorld,
    UnsupportedScenario, World, WorldNameOrder, _check_snapshot, frozen_names_supported, resolve_turn,
)
from nebula.fallback import resolve_turn as whole_turn
from nebula.galaxy import GalaxySpec, generate_galaxy
from nebula.knowledge import BlackHoleIntel, TotalFleet
from nebula.local_pilot import pilot_reports, pilot_snapshot
from nebula.published_names import NamesFreeze, PublishedNames
from nebula.publication import seed_treasure_reports
from nebula.replay_verification import TurnStatus, _verify_turn, verify_game
from nebula._jihad_turn import seed_jihad_ledger
from nebula.knowledge import WorldDetails
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.turns import GameTurns, Mode

import robotron_mi_partie as rm
from test_turns import H, TICK

CLASSES = ("empereur", "pirate", "antiquaire", "missionnaire", "robotron", "explorateur", "marchand")
SAMPLES_PER_CODE = 3  # Lot S1-c : réductions (`ddmin`) imprimées par code levé SEUL.
INTERNAL = ("destruction_du_robotron", "destruction_du_missionnaire", "destruction_en_jihad", "bareme:")

# Classement des codes `UnsupportedScenario` dans `complet/1` (lot S1-a, bloc 4 ; `docs/archives/partie-complete.md` § 5.8).
# « structurel » : disparaît dans `complet/1` dès S1 (prédicat de tête, admission, règle native) ; « interaction_S2 »
# et « interaction_S3 » : règle croisée à écrire (§ 2) ; « information_cachee » : levée que la garde du dépôt doit
# refuser quand le joueur peut la prévoir (S1-c), le reste relevant de l'information cachée entre joueurs.
CATEGORIES = {}


def _load_categories():
    """Lit le tableau de `docs/archives/partie-complete.md` § 5.8 (une ligne par code : `| code | catégorie | ...`)."""
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "archives", "partie-complete.md")
    with open(path, encoding="utf-8") as page:
        text = page.read()
    section = text.split("### 5.8", 1)[-1].split("\n## ", 1)[0] if "### 5.8" in text else ""
    for line in section.splitlines():
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        # Quatre colonnes : le tableau du classement, pas les tableaux de mesures passées, qui citent des codes retirés.
        if len(cells) == 4 and cells[1] in ("structurel", "interaction S2", "interaction S3", "information cachée"):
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


FORMATS = {
    # nom : (joueurs min, max, largeur, hauteur, mondes de base, mondes par joueur au-delà du minimum, marge tirée)
    "petit": (7, 10, 10, 9, 40, 7, 8),      # 40 à 70 mondes (lots S1-a à S1-c).
    "moyen": (12, 16, 20, 18, 150, 30, 30),  # Lot S1-d : 12 à 16 joueurs, 150 à 300 mondes.
}


def draw_roles(rng, classes=CLASSES, fmt="petit"):
    low, high = FORMATS[fmt][:2]
    n = rng.randint(max(low, len(classes)), high)
    roles = list(classes) + [rng.choice(classes) for _ in range(n - len(classes))]
    rng.shuffle(roles)
    return roles


def make_cruel_start(seed):
    """Départ réel d'une partie CRUEL (NBL-D468), avec ses trésors placés."""
    from nebula.launch import CRUEL_PLAYERS, Seat, prepare_start
    from nebula.treasure_setup import place_treasures
    start, treasures = prepare_start(f"cruel-{seed}", tuple(Seat(f"c-J{i}", f"J{i}", "empereur") for i in range(CRUEL_PLAYERS)),
                                     seed=seed, cruel=True)
    state = pilot_snapshot(start, CRUEL_PROFILE, "v1", place_treasures(treasures, start))
    return state, seed_treasure_reports(state, pilot_reports(start, CRUEL_PROFILE, state)), dict(start.bindings)


def make_start(rng, seed, classes=CLASSES, fmt="petit", final_turn=None, treasures=False):
    """Départ réel. Lot S1-d : `fmt` (FORMATS), `final_turn` (dernier tour de la partie, sinon 40) et `treasures`
    (« mondes » ou « flottes » : inventaire tiré d'un aléa séparé, le tirage principal ne change pas)."""
    roles = draw_roles(rng, classes, fmt)
    n = len(roles)
    low, _, width, height, base, per_player, slack = FORMATS[fmt]
    for attempt in range(80):
        count = base + per_player * (n - low) + rng.randint(0, slack)
        spec = GalaxySpec(width, height, count, n, black_holes=rng.choice((0, 0, 1, 2)),
                          density=rng.choice((0, 5, 5, 10)))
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
    home_of = {w.owner: w.id for w in state.worlds if w.owner}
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
    if FAITHS:
        state, reports = seed_faiths(rng, state, reports)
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
    if final_turn is not None:
        state = replace(state, final_turn=final_turn)
    if callable(treasures):
        state = replace(state, treasures=treasures(state, home_of))  # Inventaire construit par un test.
    elif treasures:
        state = replace(state, treasures=draw_treasures(random.Random(seed * 7919 + 17), state, home_of,
                                                          treasures == "flottes"))
    _check_snapshot(state)
    # Comme `DurableGame.create` : rapports privés des trésors du tour zéro (inventaire vide en S1-a).
    reports = seed_treasure_reports(state, reports)
    return state, reports, dict(start.bindings)


NOUNS = ("couronne", "épée", "croix", "statue", "machine", "arche", "monnaie", "coupe", "sceptre", "masque",
         "anneau", "livre", "lampe", "miroir")
ADJECTIVES = ("royal", "brillant", "sacré", "ancien", "noir", "perdu", "doré", "maudit", "céleste", "obscur",
              "fragile", "géant", "oublié")


def draw_treasures(rng, state, homes, carriers=False):
    """Lot S1-d : inventaire privé tiré (R02 § III.6 pp. 11–13) : 20 à 60 trésors ordinaires de paires distinctes
    (14 noms, 13 adjectifs), 0 à 9 tomes, diamants et mangeurs ; support tiré, monde ordinaire ou flotte. Une fois
    sur deux, un Antiquaire réunit sur son monde de départ de quoi fonder un musée (12 trésors ou plus) et une
    famille ; une fois sur trois, un joueur tiré détient 3 tomes ou plus sur son monde de départ ; une fois sur trois,
    le catalogue ne garde qu'une paire du nom recherché d'un joueur, posée sur son monde de départ (collection)."""
    from nebula.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
    from nebula.treasure_scores import FAVOURITES, SpecialTreasure
    # Un monde robotisé à l'amorce hors du monde de départ n'est pas connu de son Robotron : aucun trésor n'y est posé.
    worlds = sorted(w.id for w in state.worlds if w.kind == "ordinaire"
                    and (w.owner is None or homes.get(w.owner) == w.id))
    fleets = sorted(f.id for f in state.fleets if f.world in set(worlds))
    roles = {p.id: p.role for p in state.players}

    def support():
        if carriers and fleets and rng.random() < 0.5:
            return TreasureLocation.FLEET, rng.choice(fleets)
        return TreasureLocation.WORLD, rng.choice(worlds)

    pairs = rng.sample([(n, a) for n in NOUNS for a in ADJECTIVES], rng.randint(20, 60))
    forced = {}
    if rng.random() < 1 / 3:
        lucky = rng.choice(sorted(roles))
        noun = FAVOURITES[roles[lucky]][0]
        kept = [p for p in pairs if p[0] == noun][:1] or [(noun, rng.choice(ADJECTIVES))]
        pairs = [p for p in pairs if p[0] != noun] + kept
        forced[kept[0]] = homes[lucky]
    antiquarians = sorted(p for p, r in roles.items() if r == "antiquaire")
    if antiquarians and rng.random() < 0.5:
        museum = homes[rng.choice(antiquarians)]
        adjective = rng.choice(ADJECTIVES)
        family = [p for p in pairs if p[1] == adjective]
        for pair in (family + rng.sample(pairs, min(len(pairs), rng.randint(8, 14))))[:14]:
            forced.setdefault(pair, museum)
    out = []
    for i, (noun, adjective) in enumerate(sorted(pairs)):
        location, holder = support()
        if (noun, adjective) in forced:
            location, holder = TreasureLocation.WORLD, forced[(noun, adjective)]
        out.append(OrdinaryTreasure(f"t{i:03d}", location, holder, noun, adjective))
    tomes = rng.randint(0, 9)
    reader = homes[rng.choice(sorted(roles))] if rng.random() < 1 / 3 else None
    for i in range(tomes):
        location, holder = support()
        if reader is not None and i < 5:
            location, holder = TreasureLocation.WORLD, reader
        out.append(SpecialTreasurePiece(f"u{i:02d}", location, holder, SpecialTreasure.TOME))
    others = [k for k in SpecialTreasure if k is not SpecialTreasure.TOME]
    for i, kind in enumerate(rng.sample(others, rng.randint(0, len(others)))):
        out.append(SpecialTreasurePiece(f"v{i:02d}", *support(), kind))
    return tuple(sorted(out, key=lambda t: t.id))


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


def pending_mines(state, owner=None):
    """Seconde revue de S1 (M-1, NBL-D317) : mondes sans capacité minière dont une avance de MEVA CM attend au
    registre (monde : avance), ceux de `owner` seulement s'il est donné."""
    entries = getattr(getattr(state, "exploration", None), "mining", ()) or ()
    if not entries:
        return {}
    capacity = {w.id: w.mining_capacity for w in state.worlds}
    return {ident: advance for ident, who, advance in entries
            if not capacity.get(ident) and (owner is None or who == owner)}


def chain(state, orders, seed, binding=None, idle=3):
    """Lot seul puis `idle` tours sans ordre : None, ou (rang du tour, levée).

    Seconde revue de S1 (M-1, NBL-D317) : une avance minière en cours ouvre sa mine quand son compteur atteint 7
    (R02 § VI.6.2, exemple M_55 : un tour par mise au point), jusqu'à six tours après la MEVA ; l'horizon sans ordre
    est étendu jusqu'au tour qui suit cette ouverture (invariants de la mine robotisée à la mise au point, de la mine
    surpeuplée à l'ouverture suivante)."""
    k = 0
    while k <= idle:
        res, err = run(state, orders if k == 0 else (), seed + k, binding if k == 0 else None)
        if err:
            return k, err
        if state.turn == state.final_turn:
            return None  # Lot S1-d : la partie finit au dernier tour ; aucun tour sans ordre ne le suit.
        state = nxt(state, res)
        waiting = pending_mines(state)
        if waiting:
            idle = max(idle, k + 8 - min(waiting.values()))
        k += 1
    return None


FORGE = None  # `--contrefacons` (lot S1-c, bloc 8) : compteurs des contrefaçons croisées, sinon aucune.
FORGE_SAMPLES = []


def _bump(entries, field="count", delta=1):
    """Première entrée d'un registre trié, `field` augmenté de `delta` (None si le registre est vide)."""
    if not entries:
        return None
    first = entries[0]
    return (replace(first, **{field: getattr(first, field) + delta}),) + tuple(entries[1:])


def forgeries(result, extended=False):
    """Lot S1-c (bloc 8, NBL-D297) : contrefaçons des registres de chaque chaîne, appliquées une à une à un résultat
    réel. Rend {nom : résultat contrefait} pour celles qui s'appliquent au tour (registre non vide). Lot S1-d :
    `extended` ajoute celles de `final_forgeries` (classement, bonus finaux, motifs, Jihad, Explorateur)."""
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
    out.update(anchor_forgeries(result))
    out.update(limit_forgeries(result))
    out.update(name_forgeries(result))
    out.update(faith_forgeries(result))
    out.update(bomb_forgeries(result))
    if extended:
        out.update(final_forgeries(result))
    return out


def anchor_forgeries(result):
    """Troisième revue de S1 (NBL-D324 à NBL-D326) : contrefaçons de l'historique de pillage, du stock de MP d'un
    monde et de la cargaison de MP d'une flotte, sur les cadres seuls (ni évènement, ni motif)."""
    out = {}
    labels = [p.phase for p in result.phases]
    last = len(labels) - 1

    def reframe(start, worlds=None, fleets=None):
        return replace(result, phases=tuple(
            replace(p, worlds=tuple(worlds(w) for w in p.worlds) if worlds else p.worlds,
                    fleets=tuple(fleets(f) for f in p.fleets) if fleets else p.fleets)
            if n >= start else p for n, p in enumerate(result.phases)))

    def on(ident, change):
        return lambda item: change(item) if item.id == ident else item

    def stripped(w):
        return World(**{f.name: getattr(w, f.name) for f in fields(World)})

    def marked(w, count, countdown):
        return PlunderedWorld(**{f.name: getattr(w, f.name) for f in fields(World)}, plunder_count=count,
                              plunder_countdown=countdown)

    final = sorted(result.final.worlds, key=lambda w: w.id)
    known = [w for w in final if type(w) is PlunderedWorld]
    if known:
        w = known[0]
        out["pillage:historique_efface_final"] = reframe(last, on(w.id, stripped))
        out["pillage:delai_final"] = reframe(last, on(w.id, lambda x: replace(
            x, plunder_countdown=(x.plunder_countdown + 1) % 5)))
        out["pillage:rang_final"] = reframe(last, on(w.id, lambda x: replace(x, plunder_count=x.plunder_count + 1)))
    fresh = [w for w in final if type(w) is World and w.kind == "ordinaire"]
    if fresh:
        out["pillage:historique_invente_final"] = reframe(last, on(fresh[0].id, lambda x: marked(x, 1, 3)))
    if "14" in labels[1:] and "capture" in labels:
        before = {w.id: w for w in result.phases[labels.index("14") - 1].worlds}
        hit = sorted(e.subject for e in result.events if e.kind == "monde_bombe"
                     and type(before.get(e.subject)) is PlunderedWorld)
        if hit:
            w = before[hit[0]]
            out["pillage:monde_bombe_garde_son_historique"] = reframe(
                labels.index("capture"), on(w.id, lambda x: marked(x, w.plunder_count, w.plunder_countdown)))
    fleets = sorted((f for f in result.final.fleets if f.owner is not None), key=lambda f: f.id)
    if fleets:
        more = on(fleets[0].id, lambda f: replace(f, cargo_mp=f.cargo_mp + 1))
        out["mp:cargaison_finale"] = reframe(last, None, more)
        if "13" in labels:
            out["mp:cargaison_depuis_13"] = reframe(labels.index("13"), None, more)
    if final:
        more = on(final[0].id, lambda w: replace(w, mp=w.mp + 1))
        out["mp:stock_final"] = reframe(last, more)
        if "16" in labels:
            out["mp:stock_depuis_16"] = reframe(labels.index("16"), more)
    return out


def name_forgeries(result):
    """NBL-D333 : nom d'un monde changé, perdu ou inventé au cadre final ; évènement de nommage effacé."""
    from nebula.coloniser import retyped_world
    out = {}
    last = len(result.phases) - 1

    def final(ident, change):
        return replace(result, phases=tuple(replace(p, worlds=tuple(change(w) if w.id == ident else w for w in p.worlds))
                                            if n == last else p for n, p in enumerate(result.phases)))

    worlds = sorted(result.final.worlds, key=lambda w: (not w.mining_capacity, w.id))
    named = next((w for w in worlds if hasattr(w, "name")), None)
    plain = next((w for w in worlds if not hasattr(w, "name") and w.owner), None)
    if named is not None:
        out["nom:change"] = final(named.id, lambda w: replace(w, name=w.name + "x"))
        out["nom:perdu"] = final(named.id, lambda w: retyped_world(w, named=False))
    if plain is not None:
        out["nom:invente"] = final(plain.id, lambda w: retyped_world(w, named=True, name="Faux"))
    if any(e.kind == "nommage_monde" for e in result.events):
        out["nom:evenement_efface"] = replace(result, events=tuple(e for e in result.events if e.kind != "nommage_monde"))
    return out


def faith_forgeries(result):
    """NBL-D334, NBL-D336 : convertis tués par des robots ou des bombes, martyrs et registre, une contrefaçon à la fois ;
    les points des martyrs suivent les évènements contrefaits (contrefaçon cohérente avec le total)."""
    deaths = [e for e in result.events if e.kind.startswith("convertis_tues_par_") and e.kind != "convertis_tues_par_tir"]
    if not deaths:
        return {}
    dead, out = deaths[0], {}
    means = dead.kind.rpartition("_")[2]
    martyr = next((e for e in result.events if e.kind == "martyrs_" + means
                   and (e.subject, e.player, e.target) == (dead.subject, dead.target, dead.player)), None)

    def edited(change, points=0, count=0):
        fake = replace(result, events=tuple(x for e in result.events for x in change(e)))
        if points:
            score = next(s for s in result.scores if s.player == dead.target)
            fake = _rescored(fake, score, tuple(
                m for m in ((n, v + points) if n == "martyrs" else (n, v) for n, v in score.motives)))
        if count and any(c.world == dead.subject for c in result.converts):
            fake = replace(fake, converts=tuple(replace(c, count=c.count + count) if c.world == dead.subject else c
                                                for c in fake.converts))
        return fake

    out["foi:morts_en_plus"] = edited(lambda e: (replace(e, amount=e.amount + 1) if e is dead or e is martyr else e,),
                                      2 if martyr else 0, -1)
    out["foi:morts_effacees"] = edited(lambda e: () if e is dead or e is martyr else (e,),
                                       -2 * martyr.amount if martyr else 0, dead.amount)
    out["foi:auteur"] = edited(lambda e: (replace(e, player=next(p.id for p in result.players if p.id != dead.player))
                                          if e is dead else e,))
    if martyr:
        out["foi:martyrs_effaces"] = edited(lambda e: () if e is martyr else (e,), -2 * martyr.amount)
        out["foi:martyrs_en_plus"] = edited(lambda e: (replace(e, amount=e.amount + 1) if e is martyr else e,), 2)
    else:
        out["foi:martyrs_inventes"] = edited(lambda e: (e, replace(e, kind="martyrs_" + means, player=dead.target,
                                                                   target=dead.player)) if e is dead else (e,),
                                             2 * dead.amount)
    return out


def bomb_forgeries(result):
    """NBL-D274, NBL-D388 : capacité d'une mine bombée gardée ; pénalité de la bombe du Missionnaire retirée ou ajoutée."""
    out, labels = {}, [p.phase for p in result.phases]
    hits = sorted({e.subject for e in result.events if e.kind == "monde_bombe"})
    mine, capacity = next(((w.id, w.mining_capacity) for w in result.phases[0].worlds
                           if w.id in hits and w.mining_capacity), (None, 0))
    if mine is not None:
        out["bombe:capacite_gardee"] = replace(result, phases=tuple(
            replace(p, worlds=tuple(replace(w, mining_capacity=capacity) if w.id == mine else w for w in p.worlds))
            if n >= labels.index("14") else p for n, p in enumerate(result.phases)))
    author = next((e.player for e in result.events if e.kind == "largage_bombe"
                   and any(p.id == e.player and p.role == "missionnaire" for p in result.players)), None)
    if author is not None:
        score = next(s for s in result.scores if s.player == author)
        kept = [m for m in score.motives if m[0] != "bombes_larguees"]
        fined = dict(score.motives).get("bombes_larguees", 0)
        out["bombe:penalite_" + ("effacee" if fined else "inventee")] = _rescored(
            result, score, kept if fined else kept + [("bombes_larguees", -100)])
    return out


def limit_forgeries(result):
    """Lot S2, bloc 0 (NBL-D328, NBL-D331) : deux familles que la reprise peut accepter, limite gardée que seule la
    vérification par rejeu ferme. Population d'un monde d'arrivée d'une émigration augmentée depuis le cadre « 14 » ;
    industrie construite retirée depuis le cadre « 6 », avec son motif."""
    out = {}
    labels = [p.phase for p in result.phases]

    def reframe(label, ident, change):
        start = labels.index(label)
        return replace(result, phases=tuple(replace(p, worlds=tuple(change(w) if w.id == ident else w for w in p.worlds))
                                            if n >= start else p for n, p in enumerate(result.phases)))

    final = {w.id: w for w in result.final.worlds}
    before = {w.id: w for w in result.phases[labels.index("14") - 1].worlds}
    arrivals = sorted({e.target for e in result.events if e.phase == "5" and e.target in final
                       and before[e.target].population and final[e.target].population})
    if arrivals:
        out["limite:population_emigration"] = reframe("14", arrivals[0], lambda w: replace(w, population=w.population + 1))
    opening = {w.id: w for w in result.phases[0].worlds}
    built = sorted(w.id for w in result.final.worlds if w.owner and w.owner == opening[w.id].owner
                   and w.industries > opening[w.id].industries)
    for ident in built:
        score = next(s for s in result.scores if s.player == final[ident].owner)
        points = dict(score.motives).get("industries", 0)
        if points > 0:
            motives = tuple((n, v - 1) if n == "industries" else (n, v) for n, v in score.motives)
            out["limite:industrie_retiree"] = _rescored(
                reframe("6", ident, lambda w: replace(w, industries=w.industries - 1)), score,
                tuple(m for m in motives if m[0] != "industries" or m[1]))
            break
    return out


def snapshot_forgeries(state):
    """Lot S2, bloc 0 (NBL-D330) : instantané ouvert qui s'écarte du résultat du tour précédent. Rend {nom : instantané}."""
    world = next(w for w in state.worlds if w.kind == "ordinaire" and w.owner)
    fleet, player = state.fleets[0], state.players[0]

    def on(entries, item, **fields_):
        return tuple(replace(x, **fields_) if x is item else x for x in entries)

    return {
        "mp": replace(state, worlds=on(state.worlds, world, mp=world.mp + 5)),
        "vp": replace(state, worlds=on(state.worlds, world, vp=world.vp + 3)),
        "ordre_des_mondes": replace(state, worlds=state.worlds[::-1]),
        "vc": replace(state, fleets=on(state.fleets, fleet, vc=fleet.vc + 5)),
        "score": replace(state, players=on(state.players, player, score=player.score + 100)),
        "att": replace(state, players=on(state.players, player, att=player.att + 1)),
    }


def _rescored(result, score, motives):
    """Résultat où `score` porte `motives`, total refait (ancien total, moins l'ancien écart, plus le nouveau)."""
    forged = replace(score, total=score.total - score.delta + sum(v for _, v in motives), motives=tuple(motives))
    return replace(result, scores=tuple(forged if x is score else x for x in result.scores))


def final_forgeries(result):
    """Lot S1-d (PC9, NBL-D304) : contrefaçons du classement, des bonus finaux et des registres des nouvelles classes,
    le total de chaque score restant cohérent avec ses motifs (une contrefaçon du seul total est déjà refusée).

    - `motif+:<nom>` et `motif-:<nom>` : chaque motif publié du tour, augmenté d'un point ou retiré, une fois par nom ;
    - `bonus_invente:<nom>` : un bonus final absent, ajouté (au dernier tour comme avant) ; `motif_inconnu` et
      `motif_double` : un motif hors du vocabulaire, un motif publié deux fois ;
    - `classement` : totaux de deux joueurs échangés, motifs gardés ; `classement_decale` : tous les totaux
      augmentés de 1 000 (places inchangées, totaux faux) ;
    - `jihad_possession` : compteur de possession d'un monde du registre du Jihad augmenté ; `jihad_premier` :
      premier propriétaire changé ; `explorateur_pe` : potentiel d'exploration du registre augmenté."""
    out = {}
    seen = set()
    for score in result.scores:
        for i, (name, points) in enumerate(score.motives):
            if name in seen:
                continue
            seen.add(name)
            rest = score.motives[:i] + score.motives[i + 1:]
            out["motif+:" + name] = _rescored(result, score, score.motives[:i] + ((name, points + 1),)
                                              + score.motives[i + 1:])
            if points:
                out["motif-:" + name] = _rescored(result, score, rest)
    first = result.scores[0]
    for name in ("bonus_final_musees", "bonus_final_familles", "bonus_final_tomes", "bonus_final_collections"):
        if name not in dict(first.motives):
            out["bonus_invente:" + name] = _rescored(result, first, first.motives + ((name, 500),))
    out["motif_inconnu"] = _rescored(result, first, first.motives + (("prime_de_fin", 500),))
    if first.motives:
        out["motif_double"] = _rescored(result, first, first.motives + (first.motives[0],))
    pair = next(((a, b) for a in result.scores for b in result.scores if a.total != b.total), None)
    if pair is not None:
        a, b = pair
        swap = {a.player: replace(a, total=b.total), b.player: replace(b, total=a.total)}
        out["classement"] = replace(result, scores=tuple(swap.get(x.player, x) for x in result.scores))
    out["classement_decale"] = replace(result, scores=tuple(replace(x, total=x.total + 1000) for x in result.scores))
    ledger = result.jihad
    if ledger is not None and ledger.worlds:
        record = ledger.worlds[0]
        owner = record.first_owner or result.players[0].id
        counts = dict(record.possession)
        counts[owner] = counts.get(owner, 0) + 1
        out["jihad_possession"] = replace(result, jihad=replace(ledger, worlds=(replace(
            record, possession=tuple(sorted(counts.items()))),) + ledger.worlds[1:]))
        other = next((p.id for p in result.players if p.id != record.first_owner), None)
        if other is not None:
            out["jihad_premier"] = replace(result, jihad=replace(ledger, worlds=(replace(
                record, first_owner=other),) + ledger.worlds[1:]))
    ex = result.exploration
    if ex is not None and ex.starts:
        out["explorateur_pe"] = replace(result, exploration=replace(
            ex, starts=(replace(ex.starts[0], pe=ex.starts[0].pe + 1),) + ex.starts[1:]))
    if ex is not None and ex.explorers:
        entry = ex.explorers[0]
        unknown = sorted({w.id for w in result.final.worlds} - set(entry.localized))
        if unknown:
            out["explorateur_localisation"] = replace(result, exploration=replace(ex, explorers=(replace(
                entry, localized=tuple(sorted(entry.localized + (unknown[0],)))),) + ex.explorers[1:]))
    return out


RESTORE = None  # `--reprise` : compteurs des reprises, sinon aucune reprise.
RESTORE_SAMPLES = []  # (partie, tour, cause) des reprises refusées.
# Lot S2, bloc 0 (NBL-D331) : verdicts de la vérification par rejeu, avec `--reprise` : `tour:` après chaque reprise,
# `partie:` une fois par partie complète, par `verify_game` sur une vraie partie SQLite rouverte.
VERIFY = Counter()


def verdict_of(turn):
    """Compteur d'un verdict : « conforme », « non_resolu » ou « DIVERGENT:<famille> »."""
    if turn.status is TurnStatus.DIVERGENT:
        return "DIVERGENT:" + turn.divergence.value
    return turn.status.value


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
        terminal = self.state.turn == self.state.final_turn
        if terminal and any(self.app.own_archive("c-" + p.id) is not None for p in self.state.players):
            FINALE["FUITE_archive_avant_publication"] += 1  # Résolu, non publié : aucune fin visible.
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
                VERIFY["tour:" + verdict_of(_verify_turn(app2, plans2, self.state.turn))] += 1
                RESTORE["reprise_ok" if _checkpoint.capture(app2, plans2) == payload else "REPRISE_differente"] += 1
                if terminal:
                    same = all(app2.own_archive("c-" + p.id) == self.app.own_archive("c-" + p.id)
                               for p in self.state.players)
                    FINALE["reprise_finale_identique" if same else "REPRISE_FINALE_DIFFERENTE"] += 1
            except ValueError as error:
                RESTORE["REPRISE_" + str(error)] += 1
                import traceback
                cause = error.__cause__ if error.__cause__ is not None else error
                where = "<".join(f"{f.name}:{f.lineno}" for f in reversed(traceback.extract_tb(cause.__traceback__)[-3:]))
                RESTORE_SAMPLES.append((self.state.game, self.state.turn, f"{type(cause).__name__}:{cause}", where))
        if closed is not None:
            self.forge(closed, batch, result, seed)
        replay = whole_turn(self.state, batch.engine_batch, rm.seeded_draws(seed))
        gaps = oracle_points(self.state, result)
        if gaps and len(ORACLE_SAMPLES) < 20:
            ORACLE_SAMPLES.append((self.state.game, self.state.turn, gaps))
        gaps = oracle_treasures(self.state, result)
        if gaps and len(ORACLE_SAMPLES) < 20:
            ORACLE_SAMPLES.append((self.state.game, self.state.turn, gaps))
        gaps = oracle_pillages(self.state, result)
        if gaps and len(ORACLE_SAMPLES) < 20:
            ORACLE_SAMPLES.append((self.state.game, self.state.turn, gaps))
        gaps = oracle_foi(self.state, result)
        if gaps and len(ORACLE_SAMPLES) < 20:
            ORACLE_SAMPLES.append((self.state.game, self.state.turn, gaps))
        gaps = oracle_bombes(self.state, result)
        if gaps and len(ORACLE_SAMPLES) < 20:
            ORACLE_SAMPLES.append((self.state.game, self.state.turn, gaps))
        gaps = oracle_noms(self.state, batch.engine_batch.orders, result,
                           [self.report(p.id) for p in self.state.players])
        if gaps and len(ORACLE_SAMPLES) < 20:
            ORACLE_SAMPLES.append((self.state.game, self.state.turn, gaps))
        if terminal:
            # Lot S1-d (PC9) : la partie est finie ; aucun tour ne s'ouvre après le dernier.
            beyond = nxt(self.state, result)
            try:
                self.app.open(beyond, self.deadline + timedelta(days=7))
            except Exception:
                FINALE["ouverture_apres_la_fin_refusee"] += 1
            else:
                FINALE["OUVERTURE_APRES_LA_FIN_ADMISE"] += 1
            try:
                _check_snapshot(beyond)
            except (InvalidTurn, UnsupportedScenario):
                FINALE["instantane_apres_la_fin_refuse"] += 1
            else:
                FINALE["INSTANTANE_APRES_LA_FIN_ADMIS"] += 1
            self.final_result = result
            return None, (replay == result, result)
        self.state = nxt(self.state, result)
        self.deadline += timedelta(days=7)
        try:
            self.app.open(self.state, self.deadline)
        except Exception as error:
            # Résultat publié dont l'instantané suivant est refusé (levée reportée au tour suivant).
            cause = error.__cause__ if error.__cause__ is not None else error
            return f"ouverture:{type(cause).__name__}:{cause}", None
        self.now[0] = self.deadline - TICK
        if FORGE is not None:
            self.forge_snapshot()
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
        # Lot S1-d : familles de la finale au dernier tour et à l'avant-dernier (bonus hors du dernier tour) ; chaque
        # contrefaçon reprend toute la partie, d'où cette borne.
        forged = forgeries(result, self.state.turn >= self.state.final_turn - 1)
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
                app, plans = _checkpoint.restore(payload, lambda: self.deadline)
            except ValueError:
                FORGE[name + ":refusee"] += 1
                continue
            if _verify_turn(app, plans, self.state.turn).status is TurnStatus.DIVERGENT:
                FORGE[name + ":verification_seule"] += 1  # Reprise acceptée, rejeu divergent (NBL-D331).
            else:
                FORGE[name + ":ACCEPTEE"] += 1
                FORGE[f"ACCEPTEE_chaines:{chains}"] += 1
                if len(FORGE_SAMPLES) < 30:
                    FORGE_SAMPLES.append((self.state.game, self.state.turn, name, chains))

    def forge_snapshot(self):
        """NBL-D330 : l'instantané du tour qui vient de s'ouvrir, falsifié, doit être refusé à la reprise."""
        from nebula import _checkpoint
        turn = self.app._turns[self.state.turn]
        for name, fake in snapshot_forgeries(self.state).items():
            turn.initial = fake
            payload = _checkpoint.capture(self.app, self.plans)
            try:
                _checkpoint.restore(payload, lambda: self.deadline)
            except ValueError:
                FORGE[f"instantane:{name}:refusee"] += 1
            else:
                FORGE[f"instantane:{name}:ACCEPTEE"] += 1
        turn.initial = self.state

    def verify_durable(self):
        """Toute la partie, installée dans un fichier SQLite neuf, rouverte, puis vérifiée par rejeu."""
        from nebula import _checkpoint
        from nebula.durable import DurabilityError, DurableGame
        with TemporaryDirectory() as folder:
            path = Path(folder) / "partie.sqlite"
            DurableGame._install_checkpoint(path, _checkpoint.capture(self.app, self.plans), lambda: self.now[0])
            stored = path.read_bytes()
            try:
                game = DurableGame.reopen(path, clock=lambda: self.now[0])
            except DurabilityError:
                VERIFY["PARTIE_NON_ROUVERTE"] += 1  # Faux refus : la partie est réelle.
                return
            with game:
                for turn in verify_game(game).turns:
                    VERIFY["partie:" + verdict_of(turn)] += 1
            VERIFY["fichier_inchange" if path.read_bytes() == stored else "FICHIER_CHANGE"] += 1

    def current_binding(self):
        """Rubrique des noms que la clôture gèlerait au tour ouvert (lu sur les rapports publiés)."""
        if not frozen_names_supported(self.state.profile):
            return None
        reports = tuple(self.report(p.id).known_names for p in self.state.players)
        return NamesFreeze.bind("0" * 64, reports, [p.id for p in self.state.players],
                                game=self.state.game, turn=self.state.turn)


# --------------------------------------------------------------------------- ordres propres aux classes

# Pillage d'un monde possédé, tiré par défaut depuis NBL-D322 ; `--sans-pillages` rend les tirages antérieurs.
PLUNDERS = True
# NBL-D333 : noms des mondes possédés (« M_m = nom »), mines comprises ; `--sans-noms` rend les tirages antérieurs.
NAMES = True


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
        elif role == "missionnaire" and here is not None and here.owner is not None and rng.random() < rate / 2:
            add(rng.choice((Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS)), f.id, None,
                None if rng.random() < 0.5 else rng.randint(1, 6))
        elif role == "missionnaire" and rng.random() < rate / 4:
            add(rng.choice((Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS)), f.id, None,
                None if rng.random() < 0.5 else rng.randint(1, 6))
        elif role == "robotron" and here is not None and here.owner not in (None, me) and rng.random() < rate / 2:
            add(Action.LOAD_ROBOTS, f.id)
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
    if PLUNDERS:  # Pillage d'un monde possédé (« M_m P »), toutes classes ; tirages en fin de lot.
        mine = sorted(w for w, d in fresh.items() if d.owner == me)
        if mine and rng.random() < rate:
            add(Action.PLUNDER_WORLD, rng.choice(mine))
    if NAMES:
        mine = sorted(w for w, d in fresh.items() if d.owner == me)
        mines = [w for w in mine if fresh[w].mining_capacity]
        while mine and rng.random() < rate:  # Parfois deux noms du même monde : le dernier déposé l'emporte.
            count[0] += 1
            orders.append(WorldNameOrder(f"{me.lower()}k{count[0]:02d}", me, Action.NAME_WORLD,
                                         rng.choice(mines or mine) if rng.random() < 0.4 else rng.choice(mine),
                                         name=f"Nom {rng.randint(1, 999)}"))


# NBL-D359 à NBL-D364 : tirs des VI et des VP, tirs conditionnels sur un monde, « Z », espions ; `--sans-tactique` rend
# les tirages antérieurs.
TACTICS = True
ANSWERS = {Action.FIRE_PROTECTIONS: Action.CONDITIONAL_PROTECTIONS,
           Action.FIRE_POPULATIONS: Action.CONDITIONAL_POPULATIONS,
           Action.FIRE_INDUSTRIES: Action.CONDITIONAL_INDUSTRIES}


def tactics_orders(rng, report, me, orders, fuzz):
    k = report.knowledge
    rate = 0.4 if fuzz else 0.2
    for i, o in enumerate(orders):
        if o.action in ANSWERS and rng.random() < 0.4:
            orders[i] = replace(o, action=ANSWERS[o.action])
    found = [(Action.SUPPRESS_AMBUSHES, me, None, None)] if rng.random() < rate / 5 else []
    for w in k.worlds:
        d = None if isinstance(w, BlackHoleIntel) or w.seen_turn != k.turn else w.details
        if d is None or d.owner != me:
            continue
        foes = sorted(f.id for f in report.foreign_fleets if f.world == w.id)
        for ships, direct, answer in ((d.vi, Action.FIRE_VI, Action.CONDITIONAL_VI),
                                      (d.vp, Action.FIRE_VP, Action.CONDITIONAL_VP)):
            if foes and (ships or rng.random() < 0.1) and rng.random() < 2 * rate:
                found.append((rng.choice((direct, answer)), w.id, rng.choice(foes), None))
        if d.vp and rng.random() < rate / 4:
            found.append((rng.choice((Action.FIRE_VP_NONCONVERTS, Action.FIRE_VP_CONVERTS,
                                      Action.CONDITIONAL_VP_CONVERTS)), w.id, None, None))
        if rng.random() < rate / 2:
            found.append((Action.SPY, w.id, str(rng.randint(1, 9)), rng.randint(1, 3)))
    orders += [Order(f"{me.lower()}t{i:02d}", me, *order) for i, order in enumerate(found)]


def gen_orders(rng, report, me, role, mode):
    orders = list(rm.gen_orders(rng, report, me, mode, construction=True, attack=True, emigration=True, bomb=True,
                                cargo=True, rights=True, capture=True, robot_cargo=True, world_fire=True))
    class_orders(rng, report, me, role, orders, mode == "fuzz")
    if TACTICS:
        tactics_orders(rng, report, me, orders, mode == "fuzz")
    rng.shuffle(orders)
    return tuple(orders)


FAITHS = False  # `--foi` : départs et ordres dirigés vers les rencontres de robots, de bombes et de convertis.


def seed_faiths(rng, state, reports):
    """`--foi` : convertis semés sur des mondes peuplés et sur le départ de la moitié des joueurs, un monde robotisé par
    Missionnaire (comme pris ou reçu en cadeau). Les rapports du tour zéro des propriétaires publient leurs convertis."""
    from test_partie_complete_revue import with_converts
    roles = {p.id: p.role for p in state.players}
    preachers = sorted(p for p, r in roles.items() if r == "missionnaire")
    if not preachers:
        return state, reports
    robots, seen = set(state.robots), {w.id for r in reports for w in r.knowledge.worlds
                                       if getattr(w, "details", None) is not None}
    links = {w.id: w.links for w in state.worlds}
    home = {w.owner: w.id for w in state.worlds if w.owner and w.id in seen}
    spare = [w.id for w in state.worlds if w.kind == "ordinaire" and not w.owner and w.population > 1 and w.id not in seen]
    rng.shuffle(spare)
    given = {}
    for me in preachers:
        near = [i for i in spare if home.get(me) in links[i]] or spare
        near = [i for i in near if i not in given and not next(w for w in state.worlds if w.id == i).mining_capacity]
        if near:
            given[near[0]] = me
    worlds = tuple(replace(w, owner=given[w.id]) if w.id in given else w for w in state.worlds)
    state = replace(state, worlds=worlds, robots=tuple(sorted(robots | set(given))), jihad=seed_jihad_ledger(worlds))
    # Une flotte de chaque Missionnaire attend, avec les VC d'une bombe, au-dessus du départ d'un autre joueur.
    for me in preachers:
        fleet = next((f for f in state.fleets if f.owner == me), None)
        others = sorted(home[p] for p in home if p != me)
        if fleet is not None and others:
            placed = replace(fleet, world=rng.choice(others), vc=max(fleet.vc, 60), peaceful=True)
            state = replace(state, fleets=tuple(placed if f.id == fleet.id else f for f in state.fleets))
            # Son rapport la publie à sa place : sinon les ordres du premier tour partiraient d'une position périmée.
            reports = tuple(replace(r, knowledge=replace(r.knowledge, own_fleets=tuple(
                replace(f, world=placed.world, vc=placed.vc,
                        **({"peaceful": True} if hasattr(f, "peaceful") else {})) if f.id == placed.id else f
                for f in r.knowledge.own_fleets))) for r in reports)
    for w in state.worlds:
        chosen = w.id in spare and w.id not in given or w.id in home.values() and rng.random() < 0.5
        if chosen and w.id not in state.robots and w.population > 1:
            state, reports = with_converts(state, reports, w.id, rng.choice(preachers), rng.randint(1, w.population - 1))
    return state, reports


def faith_orders(rng, state, me, role, orders, encounters=()):
    """`--foi` : ordres dirigés, tirés de l'état réel (le dépôt les juge comme les autres).

    Une flotte sur deux attaque, bombarde ou décharge ses robots là où vivent des convertis ou sur un monde de la cible
    de son Jihad, construit une bombe, ou part vers un tel monde ; le Missionnaire part en guerre vers les mondes
    robotisés, et déclare le Jihad au joueur rencontré (`encounters`) dont il va bombarder le monde ; les mondes robotisés
    envoient des robots vers les mondes neutres à convertis, ou là où des convertis peuvent arriver le même tour."""
    worlds = {w.id: w for w in state.worlds}
    faithful, robots = {c.world for c in state.converts or ()}, set(state.robots or ())
    aim = next((j.target for j in state.jihad.jihads if j.missionary == me), None)
    holy = {w.id for w in state.worlds if aim is not None and w.owner == aim}
    mines = {w.id for w in state.worlds if w.mining_capacity and w.owner != me}
    cargo = {e.fleet for e in state.robot_cargo or ()}
    # Mondes neutres voisins d'un monde robotisé et d'un monde possédé à convertis : rencontre de NBL-D235.
    shared = {w.id for w in state.worlds if w.kind == "ordinaire" and w.owner is None and not w.mining_capacity
              and any(t in robots for t in w.links)
              and any(t in faithful and worlds[t].owner is not None and t not in robots for t in w.links)}
    out, count = list(orders), [0]

    def put(subject, *found):
        out[:] = [o for o in out if o.subject != subject or o.action in (Action.DECLARE_JIHAD,)]
        for action, target, amount in found:
            count[0] += 1
            out.append(Order(f"{me.lower()}f{count[0]:02d}", me, action, subject, target, amount))

    for f in state.fleets:
        if f.owner != me or rng.random() < 0.5:
            continue
        here = worlds[f.world]
        goals = (robots if role == "missionnaire" and rng.random() < 0.4 else faithful) | holy | (
            mines if f.id in state.bombs.fleets else set())
        if role == "missionnaire" and f.id in state.bombs.fleets:
            goals = holy or {w.id for w in state.worlds if w.owner in encounters} or goals
        if f.world in goals and here.owner != me and f.id in state.bombs.fleets:
            put(f.id, (Action.DROP_BOMB, None, None))
            if role == "missionnaire" and here.owner in encounters and aim is None and not any(
                    o.action is Action.DECLARE_JIHAD for o in out) and rng.random() < 0.7:
                out.append(Order(f"{me.lower()}fj", me, Action.DECLARE_JIHAD, me, here.owner))
        elif f.world in faithful and f.id in cargo:
            put(f.id, (Action.UNLOAD_ROBOTS, None, None))
        elif f.world in faithful and here.owner != me and role == "robotron" and f.vc >= 3:
            put(f.id, (Action.ROBOT_ATTACK, None, 2 * rng.randint(1, max(1, (f.vc - 1) // 2))))
        elif f.vc > 26 and f.id not in state.bombs.fleets and rng.random() < 0.7:
            put(f.id, (Action.BUILD_BOMB, None, None))
        else:
            steps = [t for t in here.links if t in goals] or [
                t for t in here.links if set(worlds[t].links) & goals and worlds[t].kind == "ordinaire"]
            if steps:
                posture = Action.SET_WAR if role == "missionnaire" and rng.random() < 0.7 else Action.SET_PEACE
                put(f.id, (posture, None, None), (Action.MOVE, rng.choice(steps), None))
    for w in state.worlds:
        if w.owner == me and w.id in robots and w.population > 1 and rng.random() < 0.6:
            steps = [min(set(w.links) & shared)] if set(w.links) & shared and rng.random() < 0.7 else [
                t for t in w.links if t in faithful and worlds[t].owner is None] or [
                t for t in w.links if worlds[t].kind == "ordinaire" and worlds[t].owner is None]
            if steps:
                put(w.id, (Action.EMIGRATE_ROBOTS, rng.choice(steps), rng.randint(1, max(1, w.population // 2))))
        elif w.owner == me and w.id not in robots and w.id in faithful and rng.random() < 0.5:
            steps = [min(set(w.links) & shared)] if set(w.links) & shared and rng.random() < 0.7 else [
                t for t in w.links if t in robots] or [t for t in w.links if worlds[t].kind == "ordinaire"]
            if steps:
                put(w.id, (rng.choice((Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS)), rng.choice(steps),
                           rng.randint(1, max(1, w.population // 3))))
    return tuple(out)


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
    destruction (sauf à bord d'une flotte, NBL-D354), +2 contre la cible de son Jihad ou (vaisseaux et populations) sur un monde corrompu par elle, −100 par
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
    # NBL-D359 : les VI et les VP qui tirent sur une flotte valent une flotte de VC.
    fleets |= {f"{kind.upper()} {w.id}": Fleet(f"{kind.upper()} {w.id}", w.owner, w.id, getattr(w, kind), 0, 0)
               for w in worlds.values() for kind in ("vi", "vp")}
    aims = {j.missionary: j.target for j in (result.jihad.jihads if result.jihad else ())}
    records = {r.world: r for r in (state.jihad.worlds if state.jihad else ())}

    def corrupted(aim, site):
        if worlds.get(site) is not None and worlds[site].owner == aim:
            return True
        r = records.get(site)
        return r is not None and (r.first_owner == aim or dict(r.possession).get(aim, 0) >= CORRUPTION_TURNS)

    emptied = {e.subject for e in result.events if e.kind == "monde_vide_apres_tir"}
    found = []  # (auteur, nature, victime, monde, nombre)
    grouped, shooters, step = {}, defaultdict(list), None
    for e in result.events:
        k = e.kind
        if k == "populations_tuees" and e.phase != "5" and e.player is not None:
            found.append((e.player, "populations", e.target, e.subject, e.amount))
        if k == "populations_comptees":  # NBL-D465 : au poids 5, chacun ne compte que la part de ses robots.
            found.append((e.player, "populations", worlds[e.subject].owner, e.subject, e.amount))
        if e.phase != "14":
            continue
        if k in ("populations_tuees_par_bombe", "populations_tuees_par_tir", "industries_detruites_par_tir",
                 "industries_detruites_par_bombe", "protections_detruites_par_bombe",
                 "robots_detruits_par_tir"):  # NBL-D441.
            nature = ("populations" if "populations" in k else "industries" if "industries" in k else "vaisseaux")
            found.append((e.player, nature, e.target, e.subject, e.amount))
        elif k == "populations_detruites_en_cargaison":
            v = fleets[e.target]
            found.append((e.player, "populations_a_bord", v.owner, v.world, e.amount))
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
        elif k in ("perte_vc_embuscade", "perte_vt_embuscade", "perte_n_embuscade", "perte_c_embuscade"):
            f = fleets.get(e.target)
            # NBL-D436 : un monde vidé par un tir du même poids embusque encore pour son propriétaire.
            author = (f.owner if f is not None and f.world == step
                      else worlds[e.target].owner)
            found.append((author, "vaisseaux" if k[6] == "v" else "populations_a_bord", e.player, step, e.amount))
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
        if author is None:
            continue  # NBL-D347 : le neutre combat sans marquer.
        role, c = roles[author], expected[author]
        if role == "missionnaire" and nature == "industries":
            continue  # NBL-D457.
        if nature == "populations_a_bord":
            continue  # NBL-D354 et NBL-D441 : tuée à bord, elle ne coûte ni ne rapporte rien.
        if role == "robotron":
            c[{"vaisseaux": "vaisseaux_detruits", "populations": "populations_detruites",
               "industries": "industries_detruites"}[nature]] += 2 * n
        elif role == "missionnaire":
            aim = aims.get(author)
            if aim is not None and (victim == aim or nature == "populations" and corrupted(aim, site)):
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


def oracle_pillages(state, result):
    """NBL-D322 : points, pertes et convertis des pillages recalculés sans `world_phase` ni `_apply_world_plunder`.

    Lit les évènements publiés `pillage_monde`, les cadres qui encadrent « 16 » et les registres de l'instantané et
    du résultat. Le rang d'un pillage est celui de l'instantané plus un (premier rang sur un monde bombé au tour,
    NBL-D325) : il ne se lit pas des cadres du résultat. La population d'avant le pillage, elle, est celle du cadre
    qui précède « 16 ». Pirate : 80, 50, 40, 30, puis 20 points selon le rang du pillage du monde (R02 § VI.2 p. 27) ;
    autre classe : la moitié, perdue (NBL-D459). Perte : un tiers de la population au plus proche, un habitant au moins restant
    (D16) ; aucune sur un monde robotisé (§ VI.2.1 p. 27). Convertis : part de la perte au prorata, la demi-unité
    aux non-convertis (NBL-D53), contrôlée quand seule la conversion du poids 15 touche les convertis du monde au tour.
    Le motif `pillages` de chaque joueur vaut la somme de ses pillages, publié seulement s'il n'est pas nul. Rend
    `{joueur ou monde: (attendu, publié)}` pour chaque écart."""
    roles = {p.id: p.role for p in result.players}
    plunders = [e for e in result.events if e.kind == "pillage_monde"]
    want, gaps = Counter(), {}
    if plunders:
        labels = [f.phase for f in result.phases]
        index = labels.index("16")
        old = {w.id: w for w in result.phases[index - 1].worlds}
        new = {w.id: w for w in result.phases[index].worlds}
        robots = set(result.robots or ())
        opening = {c.world: c.count for c in state.converts or ()}
        closing = {c.world: c.count for c in result.converts or ()}
        gained = Counter()  # Convertis gagnés à la conversion du poids 15, avant le pillage.
        for e in result.events:
            if e.kind == "conversion":
                gained[e.subject] += e.amount
        touched = {x for e in result.events if "convert" in e.kind or e.kind in ("conflit_de_foi", "deconversion")
                   for x in (e.subject, e.target) if x is not None}
        touched |= {e.subject for e in result.events if e.kind in ("emigration_perdue", "capture_conversion")}
        treasures = {t.holder for t in result.treasures or () if t.location.value == "monde"}
        waiting = {ident for ident, _, _ in getattr(state.exploration, "mining", ())}
        start = {w.id: w for w in state.worlds}
        bombed = {e.subject for e in result.events if e.kind == "monde_bombe"}
        for e in plunders:
            before, after = old[e.subject], new[e.subject]
            rank = (0 if e.subject in bombed else getattr(start[e.subject], "plunder_count", 0)) + 1
            scale = (80, 50, 40, 30, 20) if roles[e.player] == "pirate" else (-40, -25, -20, -15, -10)  # NBL-D459.
            want[e.player] += scale[min(rank, 5) - 1]
            loss = 0 if e.subject in robots else min(before.population - 1, (2 * before.population + 3) // 6)
            families = [name for name, hit in (
                ("robotise", e.subject in robots), ("convertis", e.subject in opening or e.subject in closing),
                ("mine", isinstance(before, MiningWorld)), ("avance_miniere", e.subject in waiting),
                ("bombe", e.subject in (state.bombs.worlds if state.bombs else ())),
                ("tresor", e.subject in treasures)) if hit] or ["ordinaire"]
            for name in families:
                ORACLE["pillage:" + name] += 1
            got = (e.amount, after.population, getattr(after, "plunder_count", 0), getattr(after, "plunder_countdown", 0))
            if got != (loss, before.population - loss, rank, 4):
                gaps["monde:" + e.subject] = ((loss, before.population - loss, rank, 4), got)
            held = opening.get(e.subject, 0) + gained[e.subject]
            if e.subject not in touched and (held or e.subject in closing):
                whole, rest = divmod(loss * held, before.population)
                left = held - whole - (2 * rest > before.population)
                ORACLE["pillage_convertis_ok" if closing.get(e.subject, 0) == left
                       else "PILLAGE_CONVERTIS_ECART"] += 1
                if closing.get(e.subject, 0) != left:
                    gaps["convertis:" + e.subject] = (left, closing.get(e.subject, 0))
    for score in result.scores:
        got = dict(score.motives).get("pillages")
        expected = want[score.player] or None
        if plunders or got is not None:
            ORACLE[("pillages_ok:" if got == expected else "PILLAGES_ECART:") + roles[score.player]] += 1
        if got != expected:
            gaps[score.player] = (expected, got)
    return gaps


def oracle_noms(state, orders, result, reports):
    """NBL-D333 : nom de chaque monde recalculé sans `_apply_world_names` ni les classes du moteur.

    Le nom d'un monde est celui du dernier « M_m = nom » du lot gelé (ordre du dépôt) dont l'auteur possède le monde
    au cadre « capture », sinon celui de l'instantané (R02 § III.1.1). Chaque rapport publie ce nom avec les détails du
    monde, sauf sur un monde bombé (`M#`, NBL-D278). Compte dans `ORACLE_POINTS` : `nom:<famille>` (monde nommé au
    tour), `nom_garde:<transition>` (monde déjà nommé qui change d'état et garde son nom), `nom_publie:mine`."""
    owners = {w.id: w.owner for w in next(f for f in result.phases if f.phase == "capture").worlds}
    start = {w.id: w for w in state.worlds}
    want, given = {w.id: getattr(w, "name", None) for w in state.worlds}, set()
    for o in orders:
        if o.action is Action.NAME_WORLD and owners[o.subject] == o.player:
            want[o.subject] = o.name
            given.add(o.subject)
    robots, faithful = set(result.robots or ()), {c.world for c in result.converts or ()}
    bombed = set(result.bombs.worlds)
    waiting = {ident for ident, _, _ in getattr(result.exploration, "mining", ())}
    plundered = {e.subject for e in result.events if e.kind == "pillage_monde"}
    gaps = {}
    for w in result.final.worlds:
        got, old = getattr(w, "name", None), start[w.id]
        if got != want[w.id]:
            gaps["nom:" + w.id] = (want[w.id], got)
        if w.id in given:
            for name in [n for n, hit in (("mine", w.mining_capacity), ("robotise", w.id in robots),
                                          ("convertis", w.id in faithful), ("pille", hasattr(w, "plunder_count")),
                                          ("avance_miniere", w.id in waiting and not w.mining_capacity),
                                          ("bombe", w.id in bombed)) if hit] or ["ordinaire"]:
                ORACLE["nom:" + name] += 1
        if getattr(old, "name", None) is not None:
            mine = "mine_" if w.mining_capacity else ""
            for name, hit in (("mine_ouverte", w.mining_capacity and not old.mining_capacity),
                              (mine + "prise", w.owner not in (None, old.owner)),
                              (mine + "neutralisee", w.owner is None and old.owner is not None),
                              (mine + "pillee", w.id in plundered),
                              ("bombe", w.id in bombed and w.id not in state.bombs.worlds)):
                if hit:
                    ORACLE["nom_garde:" + name] += 1
    for report in reports:
        k = report.knowledge
        for w in k.worlds:
            if isinstance(w, BlackHoleIntel) or w.seen_turn != k.turn or w.details is None:
                continue
            expected = None if w.id in bombed else want[w.id]
            if getattr(w, "name", None) != expected:
                gaps[f"rapport:{k.player}:{w.id}"] = (expected, getattr(w, "name", None))
            elif expected is not None and w.details.mining_capacity:
                ORACLE["nom_publie:mine"] += 1
    ORACLE["NOMS_ECART" if gaps else "noms_ok"] += 1
    return gaps


def oracle_bombes(state, result):
    """NBL-D274, NBL-D336, NBL-D337 : mondes bombés et pénalité de 100 points (R02 § VI.4 p. 29, § VII.1.4 p. 39).

    Un monde bombé est neutre, vide, sans industrie, protection, MP ni limite de population au cadre « 14 », et garde sa
    capacité minière. Compte `bombe:mine`, `bombe:mine_possedee`, `bombe:convertis`, `bombe:plusieurs` et, pour le
    Missionnaire, `bombe:jihad_cible` (sans pénalité), `bombe:jihad_tiers` ou `bombe:sans_jihad`."""
    hits = {e.subject: e for e in result.events if e.kind == "monde_bombe"}
    if not hits:
        return {}
    gaps, roles = {}, {p.id: p.role for p in result.players}
    aims = {j.missionary: j.target for j in result.jihad.jihads}
    labels = [f.phase for f in result.phases]
    start = {w.id: w for w in state.worlds}
    before = {w.id: w for w in result.phases[labels.index("14") - 1].worlds}
    after = {w.id: w for w in result.phases[labels.index("14")].worlds}
    drops, penalty = Counter(), Counter()
    for e in result.events:
        if e.kind != "largage_bombe":
            continue
        drops[e.target] += 1
        spared = roles[e.player] == "missionnaire" and aims.get(e.player) not in (None, e.player) and (
            hits[e.target].target == aims[e.player])
        if roles[e.player] == "missionnaire":
            ORACLE["bombe:" + ("jihad_cible" if spared else "jihad_tiers" if e.player in aims else "sans_jihad")] += 1
        penalty[e.player] += 200 if roles[e.player] == "robotron" else 0 if spared else -100
    dead = {e.subject for e in result.events if e.kind == "convertis_tues_par_bombe"}
    for ident in hits:
        w = after[ident]
        ORACLE["bombe:mondes"] += 1
        ORACLE["bombe:mine"] += start[ident].mining_capacity > 0
        ORACLE["bombe:mine_possedee"] += start[ident].mining_capacity > 0 and before[ident].owner is not None
        ORACLE["bombe:convertis"] += ident in dead
        ORACLE["bombe:plusieurs"] += drops[ident] > 1
        if (w.owner, w.population, w.cap, w.industries, w.vi, w.vp, w.mp) != (None, 0, 0, 0, 0, 0, 0) or (
                w.mining_capacity):  # NBL-D388
            gaps["monde:" + ident] = w
    for score in result.scores:
        got = dict(score.motives).get("bombes_larguees", 0)
        if got != penalty[score.player]:
            gaps["penalite:" + score.player] = (penalty[score.player], got)
    ORACLE["BOMBE_ECART" if gaps else "bombe_ok"] += 1
    return gaps


def _prorata(lost, held):
    """`lost` partagé entre les parts de `held` (`{clé: nombre}`) aux plus forts restes ; à égalité la plus grande part,
    puis l'ordre des clés. Écrit sans les fonctions du moteur."""
    total = sum(held.values())
    exact = {k: Fraction(lost * n, total) for k, n in held.items()}
    out = {k: int(x) for k, x in exact.items()}
    while sum(out.values()) < lost:
        out[min((k for k in held if out[k] == int(exact[k])), key=lambda k: (int(exact[k]) - exact[k], -held[k], k))] += 1
    return out


def oracle_foi(state, result):
    """NBL-D334 à NBL-D336 : convertis tués par des robots ou des bombes, martyrs et conversion sur les mondes robotisés,
    recalculés sans les fonctions du moteur, depuis les cadres et les évènements qui ne parlent pas de ces morts.

    La population humaine d'un monde avant des tués est celle qui reste au cadre de l'étape, plus les tués. Compte dans
    `ORACLE_POINTS` : `foi:<étape>` (étape qui tue des convertis), `foi:tues_sans_converti_perdu`, `foi:plusieurs_foi`,
    `foi:arrives_avec_robots` (NBL-D235), `martyrs:<moyen>`, `sans_martyre:<raison>`, `foi:vc_sans_effet` (VC en guerre
    d'un Missionnaire sur un monde robotisé), `robots_du_missionnaire:<barème>` (PC12)."""
    labels = [f.phase for f in result.phases]
    frame = {name: {w.id: w for w in result.phases[labels.index(name)].worlds} for name in ("5", "14")}
    roles = {p.id: p.role for p in result.players}
    aims = {j.missionary: j.target for j in result.jihad.jihads}
    held = defaultdict(Counter)
    for c in state.converts or ():
        held[c.world][c.faith] = c.count
    arrived, unsure, landed = Counter(), set(), set()
    kills = [(i, e) for i, e in enumerate(result.events) if e.kind in ("populations_tuees", "populations_tuees_par_bombe")]
    want, gaps, done = Counter(), {}, set()
    points = Counter()

    def deaths(e, killed, humans, means, authors):
        """Convertis tués parmi `killed` humains sur `humans` ; `authors` : largueurs, flotte par flotte."""
        here = +held[e.subject]
        total = sum(here.values())
        exact = Fraction(killed * total, humans)
        lost = int(exact) + (exact - int(exact) > Fraction(1, 2))
        if not lost:
            ORACLE["foi:tues_sans_converti_perdu"] += 1
            return
        ORACLE["foi:plusieurs_foi"] += len(here) > 1
        shares = Counter()
        for n, author in enumerate(authors):
            shares[author] += lost // len(authors) + (n < lost % len(authors))
        for author in dict.fromkeys(authors):
            if not shares[author]:
                continue
            for faith, n in _prorata(shares[author], +held[e.subject]).items():
                if not n:
                    continue
                held[e.subject][faith] -= n
                want[f"convertis_tues_par_{means}", e.phase, e.subject, author, faith, n] += 1
                if author == faith or aims.get(faith) == author:
                    ORACLE["sans_martyre:" + ("sa_foi" if author == faith else "cible_du_jihad")] += 1
                    continue
                want[f"martyrs_{means}", e.phase, e.subject, faith, author, n] += 1
                points[faith] += 2 * n
                ORACLE["martyrs:" + means] += n

    for i, e in enumerate(result.events):
        k = e.kind
        if e.phase in ("conversion", "capture", "15"):
            break
        if k in ("mortalite_convertis", "deconversion"):
            held[e.subject][e.player] -= e.amount
        elif k == "emigration_convertis":
            held[e.subject][e.player] -= e.amount
            held[e.target][e.player] += e.amount
            landed.add(e.target)
        elif k == "dechargement_convertis":
            held[e.target][e.player] += e.amount
            landed.add(e.target)
        elif k == "chargement_convertis":
            held[e.target][e.player] -= e.amount
        elif k == "convertis_tues_par_tir":
            held[e.subject][e.target] -= e.amount
        elif k == "emigration_perdue" and any(held[e.subject].values()):
            unsure.add(e.subject)
        if k in ("emigration", "dechargement_populations", "dechargement_convertis"):
            arrived[e.target] += e.amount
        if (i, e) not in kills or (e.phase, k, e.subject, i) in done:
            continue
        ident, robotized = e.subject, e.subject in set(state.robots or ())
        same = [x for x in kills if (x[1].phase, x[1].kind, x[1].subject) == (e.phase, k, ident) and x[0] >= i]
        if k == "populations_tuees_par_bombe":
            done |= {(e.phase, k, ident, j) for j, _ in same}
            killed, left = sum(x.amount for _, x in same), 0
        else:
            killed = e.amount
            later = sum(x.amount for j, x in same if j > i)
            taken = any(x.phase == e.phase and x.subject == ident
                        and x.kind in ("capture_robots", "robotisation_par_dechargement") for x in result.events[i:])
            # Son propre monde, humain, attaqué par ses robots : robotisé sans évènement de prise.
            taken = taken or e.phase == "14" and ident in set(result.robots or ())
            if e.phase == "5" and robotized and not later and not taken and killed == arrived[ident]:
                left = 0  # Les humains arrivés sont tous morts : il reste des robots, ou rien.
            else:
                left = later + (0 if taken else frame[e.phase][ident].population)
        if ident in unsure:
            ORACLE["foi:incertain"] += 1
            continue
        if not any(held[ident].values()):
            continue
        if k == "populations_tuees_par_bombe":
            fleets = sorted((x.subject, x.player) for x in result.events if x.kind == "largage_bombe" and x.target == ident)
            deaths(e, killed, killed + left, "bombe", [p for _, p in fleets])
            ORACLE["foi:bombe"] += 1
        else:
            deaths(e, killed, killed + left, "robots", [e.player])
            ORACLE["foi:" + ("attaque" if e.phase == "14" else "humains_sur_robots"
                             if robotized and same[-1][0] == i and e.target is None and not taken
                             else "robots_arrives")] += 1
            ORACLE["foi:arrives_avec_robots"] += e.phase == "5" and ident in landed and not robotized
    got = Counter((e.kind, e.phase, e.subject, e.player, e.target, e.amount) for e in result.events
                  if e.subject not in unsure and e.kind in ("convertis_tues_par_robots", "martyrs_robots",
                                                            "convertis_tues_par_bombe", "martyrs_bombe"))
    if got != want:
        gaps["morts"] = (dict(want - got), dict(got - want))
    if not unsure:
        for e in result.events:
            if e.kind in ("martyrs_tir_populations", "martyrs_en_cargaison"):
                points[e.player] += 2 * e.amount
        for score in result.scores:
            if dict(score.motives).get("martyrs", 0) != points[score.player]:
                gaps["martyrs:" + score.player] = (points[score.player], dict(score.motives).get("martyrs", 0))
    robots, final = set(result.robots or ()), {c.world: (c.faith, c.count) for c in result.converts or ()}
    moved = {e.subject for e in result.events if e.phase in ("conversion", "capture", "16", "mise_au_point")}
    for f in result.phases[labels.index("14")].fleets:
        if f.world in robots and f.vc and not f.peaceful and roles.get(f.owner) == "missionnaire":
            ORACLE["foi:vc_sans_effet"] += 1
    if robots & (set(final) | {e.subject for e in result.events if e.phase == "conversion"}):
        gaps["monde_robotise_converti"] = sorted(robots & set(final))
    for ident in {e.subject for _, e in kills} - unsure - moved:
        left = +held[ident]
        if final.get(ident) != (next(iter(left.items())) if left else None):
            gaps["registre:" + ident] = (dict(left), final.get(ident))
    for e in result.events:
        if e.kind.startswith("bareme:robots:populations") and roles[e.player] == "missionnaire":
            ORACLE["robots_du_missionnaire:" + ("jihad" if e.kind.endswith(":jihad") else "ordinaire")] += 1
    ORACLE["FOI_ECART" if gaps else "foi_ok"] += 1
    return gaps


# --------------------------------------------------------------------------- finale (lot S1-d, PC9)

FINALE = Counter()  # Comptes de la finale et de l'oracle des trésors.
FINALE_SAMPLES = []
TREASURE_MOTIVES = ("tresors_ordinaires", "tresors_speciaux", "tresors_musees", "tresors_familles",
                    "bonus_final_musees", "bonus_final_familles", "bonus_final_tomes", "bonus_final_collections")
_WANTED = {"empereur": ("couronne", "royal"), "pirate": ("épée", "brillant"), "missionnaire": ("croix", "sacré"),
           "antiquaire": ("statue", "ancien"), "robotron": ("machine", "noir"), "explorateur": ("arche", "perdu"),
           "marchand": ("monnaie", "doré")}
_SPECIALS = {"la_chose": (0, 15), "petit_diamant": (10, 30), "grand_diamant": (20, 30), "tres_grand_diamant": (30, 40),
             "diamant_gigantesque": (40, 40), "petit_mangeur": (-15, 30), "grand_mangeur": (-30, 30),
             "tres_grand_mangeur": (-35, 40), "mangeur_gigantesque": (-40, 40), "tome_magique": (0, 30)}
_FAMILY_END = {5: 100, 6: 150, 7: 250, 8: 400, 9: 600, 10: 850, 11: 1150, 12: 1500, 13: 1900, 14: 2350}


def oracle_treasures(state, result):
    """Lot S1-d (NBL-D302, NBL-D303) : points des trésors et bonus finaux recalculés sans `treasure_inventory` ni
    `treasure_scores`, sur l'inventaire et l'état final du résultat (R02 § III.6 pp. 12–13, § VI.3 pp. 28–29, A11,
    NBL-D22 à D25). Par tour : barème de chaque pièce au propriétaire de son support ; à l'Antiquaire, 100 par musée
    (12 trésors sur un de ses mondes) et le dixième du bonus de chaque famille réunie sur un monde. Au dernier tour
    seulement : 1 000 par musée, bonus des familles, 500 par tome à partir du troisième, 500 (1 500 à l'Antiquaire)
    par catégorie recherchée entièrement possédée. Tout autre motif `bonus_final_*`, ou un bonus avant le dernier
    tour, est un écart. Rend `{joueur: (attendu, publié)}`."""
    final = state.turn == state.final_turn
    roles = {p.id: p.role for p in result.players}
    worlds = {w.id: w for w in result.final.worlds}
    fleets = {f.id: f for f in result.final.fleets}
    want = {p: Counter() for p in roles}
    on_world, nouns, adjectives = Counter(), Counter(), Counter()
    catalogue, held, tomes = set(), defaultdict(set), Counter()
    for t in result.treasures or ():
        at_world = t.location.value == "monde"
        owner = (worlds if at_world else fleets)[t.holder].owner
        ordinary = hasattr(t, "noun")
        if ordinary:
            catalogue.add((t.noun, t.adjective))
        if owner is None:
            continue
        antiquarian = roles[owner] == "antiquaire"
        if ordinary:
            noun, adjective = _WANTED[roles[owner]]
            hits = (t.noun == noun) + (t.adjective == adjective)
            want[owner]["tresors_ordinaires"] += ((15, 30, 90) if antiquarian else (0, 5, 15))[hits] - (
                10 if t.adjective == "maudit" and not antiquarian else 0)
            held[owner].add((t.noun, t.adjective))
        else:
            want[owner]["tresors_speciaux"] += _SPECIALS[t.kind.value][antiquarian]
            tomes[owner] += t.kind.value == "tome_magique"
        if antiquarian and at_world:
            on_world[t.holder] += 1
            if ordinary:
                nouns[t.holder, t.noun] += 1
                adjectives[t.holder, t.adjective] += 1
    for ident, count in on_world.items():
        if count >= 12:
            want[worlds[ident].owner]["tresors_musees"] += 100
            if final:
                want[worlds[ident].owner]["bonus_final_musees"] += 1000
    for ceiling, groups in ((13, nouns), (14, adjectives)):
        for (ident, _), count in groups.items():
            end = _FAMILY_END.get(min(count, ceiling), 0)
            want[worlds[ident].owner]["tresors_familles"] += end // 10
            if final:
                want[worlds[ident].owner]["bonus_final_familles"] += end
    if final:
        for owner, role in roles.items():
            want[owner]["bonus_final_tomes"] += 500 * max(tomes[owner] - 2, 0)
            for axis, key in enumerate(_WANTED[role]):
                needed = {pair for pair in catalogue if pair[axis] == key}
                if needed and needed <= held[owner]:
                    want[owner]["bonus_final_collections"] += 1500 if role == "antiquaire" else 500
    gaps = {}
    for score in result.scores:
        expected = {m: v for m, v in want[score.player].items() if v}
        got = {m: v for m, v in score.motives if m in TREASURE_MOTIVES or m.startswith("bonus")}
        FINALE[("tresors_ok:" if got == expected else "TRESORS_ECART:") + roles[score.player]] += 1
        for name in expected:
            FINALE["motif_non_nul:" + name] += 1
        if got != expected:
            gaps[score.player] = (expected, got)
    return gaps


def check_finale(g, totals):
    """Lot S1-d (PC9, NBL-D302) : classement de la partie finie, recalculé depuis les seuls scores publiés.

    `totals` : cumul, tour après tour, des motifs du rapport publié de chaque joueur (voir `game`). Vérifie que
    l'archive privée de chacun (`own_archive`) donne ce total, la place « nombre de totaux strictement supérieurs
    plus un », l'ex æquo, et rien d'autrui ; que le dernier rapport publié est celui du dernier tour."""
    turn = g.state.final_turn
    for p in g.state.players:
        archive = g.app.own_archive("c-" + p.id)
        if archive is None:
            FINALE["ARCHIVE_ABSENTE"] += 1
            continue
        mine = totals[p.id]
        position = 1 + sum(v > mine for v in totals.values())
        tied = sum(v == mine for v in totals.values()) > 1
        ok = (archive.turn, archive.player, archive.total, archive.position, archive.tied) == (
            turn, p.id, mine, position, tied) and archive.report_turns[0] == turn
        FINALE["classement_ok" if ok else "CLASSEMENT_ECART"] += 1
        if tied:
            FINALE["ex_aequo"] += 1
        if not ok and len(FINALE_SAMPLES) < 10:
            FINALE_SAMPLES.append((g.state.game, p.id, archive, mine, position, tied))
        if set(asdict(archive)) != {"turn", "player", "position", "total", "tied", "report_turns"}:
            FINALE["FUITE_archive"] += 1  # Résultat propre seulement : aucun champ d'autrui.
    FINALE["finales"] += 1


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


def emigrating_unobserved(report, orders):
    """Lot S1-d : émigrations propres aux classes réunies (« E x P », « E x C », robots) vers un monde que le rapport
    n'observe pas ce tour, comme `rm.entering_unobserved` pour « E x N » : le dépôt n'y pose qu'une condition
    (`place_a_verifier_au_poids_5`), la population et le plafond du jour n'étant pas publiés."""
    k = report.knowledge
    fresh = {w.id for w in k.worlds if getattr(w, "seen_turn", None) == k.turn
             and getattr(w, "details", None) is not None}
    fresh |= {w.id for w in k.worlds if isinstance(w, BlackHoleIntel)}  # NBL-D306 : un trou noir connu est connu.
    return {o.id for o in orders if o.action in (Action.EMIGRATE_POPULATIONS, Action.EMIGRATE_CONVERTS,
                                                 Action.EMIGRATE_ROBOTS) and o.target not in fresh}


CARGO_LOSS = "cargaison_populations_et_perte_de_vaisseaux_hors_tranche"
# Seconde revue de S1 (M-1, NBL-D317) : levées d'une mine qui s'ouvre sur un monde qui ne peut pas la porter.
MINE_OPENING_CODES = ("mine_robotisee_main_d_oeuvre_hors_tranche", "surpopulation_et_mine_hors_tranche")


def black_hole_exits(report, orders):
    """Revue de S1 (B1, NBL-D306) : sauts directs vers un trou noir que la vue du joueur connaît. Le trou noir est
    connu, mais la sortie est tirée parmi tous les mondes ordinaires (D14) : ce qui attend la flotte à l'arrivée reste
    inconnu au dépôt. La perte de coques, elle, est prévisible : une levée de cargaison vivante n'est jamais excusée
    par cette sortie (`classify_alone`)."""
    holes = {w.id for w in report.knowledge.worlds if isinstance(w, BlackHoleIntel)}
    return {o.id for o in orders if o.action is Action.MOVE and o.target in holes}


def classify_alone(g, report, orders, seedk, binding, bad):
    # Revue de S1 (B1, NBL-D306) : un trou noir connu (`BlackHoleIntel`, sans `details`) n'est pas un monde non observé.
    hidden = rm.entering_unobserved(report, orders, known_black_holes=True) | emigrating_unobserved(report, orders)
    if hidden:
        rest = tuple(o for o in orders if o.id not in hidden)
        other = chain(g.state, rest, seedk, binding)
        if not other:
            return "monde_non_observe"
        apart = chain(g.state, tuple(o for o in orders if o.id in hidden), seedk, binding)
        if code_of(other[1]) != code_of(bad[1]) and apart and code_of(apart[1]) == code_of(bad[1]):
            # Revue de S1 (mesure de fin, graine 205, partie 2050023) : le lot lève pour deux causes indépendantes.
            # Les ordres vers un monde non observé lèvent à eux seuls le code mesuré ; le reste du lot lève un autre
            # code, classé à son tour : le lot n'est excusé que si ce reste l'est aussi (sinon « SEUL »).
            return "SEUL" if classify_alone(g, report, rest, seedk, binding, other) == "SEUL" else "monde_non_observe"
    exits = black_hole_exits(report, orders)
    if (exits and CARGO_LOSS not in bad[1]
            and not chain(g.state, tuple(o for o in orders if o.id not in exits), seedk, binding)):
        return "sortie_de_trou_noir"
    from test_robotron_cargaison import foreign_info
    secret = foreign_info(report, orders)
    if secret and not chain(g.state, tuple(o for o in orders if o.id not in secret), seedk, binding):
        return "information_cachee"
    me = report.knowledge.player
    if "cargaison_populations_et_perte" in bad[1] and any(p.id == me and p.role == "pirate" for p in g.state.players):
        secret = piracy_secret(report, orders)
        if secret and not chain(g.state, tuple(o for o in orders if o.id not in secret), seedk, binding):
            return "information_cachee"
    if any(code in bad[1] for code in MINE_OPENING_CODES):
        # Seconde revue de S1 (M-1, NBL-D317) : avance minière d'un monde d'autrui, que le rapport ne publie pas
        # (registre du propriétaire, NBL-D278, PC32) ; la levée disparaît sans ces avances.
        foreign = {ident for ident in pending_mines(g.state)} - set(pending_mines(g.state, me))
        if foreign:
            ledger = g.state.exploration
            calm = replace(g.state, exploration=replace(ledger, mining=tuple(
                entry for entry in ledger.mining if entry[0] not in foreign)))
            if not chain(calm, orders, seedk, binding):
                return "avance_miniere_d_autrui"
    if "contenant_de_tresor" in bad[1] and hidden_treasure(g.state, report, orders):
        return "tresor_non_publie"
    return "SEUL"


def hidden_treasure(state, report, orders):
    """Lot S1-d : le lot touche un support (monde ou flotte) d'un trésor que le rapport du joueur ne publie pas
    (inventaire propre seulement, T09d) : monde neutre ou d'autrui pris par émigration, conversion ou robots
    (PC31, lot S3)."""
    own = {t.id for t in getattr(report, "own_treasures", ())}
    hidden = {t.holder for t in state.treasures or () if t.id not in own}
    position = {f.id: f.world for f in state.fleets}
    touched = set()
    for o in orders:
        touched |= {o.subject, o.target, position.get(o.subject), position.get(o.target)}
        touched |= set(getattr(o, "path", None) or ())
    return bool(hidden & touched)


def game(seed, rng, warm, fuzz_turns, out, classes=CLASSES, traces=None, fmt="petit", finale=False, treasures=False,
         warm_alone=False):
    stats, alone, combined_codes, stops, samples = (out["stats"], out["alone"], out["combined"], out["stops"],
                                                    out["samples"])
    try:
        state, reports, bindings = make_start(rng, seed, classes, fmt,
                                              warm + fuzz_turns if finale else None,
                                              treasures or ("mondes" if finale else False))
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
    stats["mondes"] += len(state.worlds)
    totals = {p.id: p.score for p in state.players}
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
            if FAITHS:
                orders = faith_orders(rng, g.state, p.id, roles[p.id], orders, report.knowledge.encounters)
            kept = g.deposit(p.id, orders, out["tally"] if mode == "fuzz" else None)
            if kept:
                lots[p.id] = (kept, report)
        seedk = seed * 100 + step
        binding = g.current_binding()
        base = chain(g.state, (), seedk, None, 3)
        if mode == "fuzz" and lots:
            if base:
                stats["base_sans_ordre_leve"] += 1
                if pending_mines(g.state) and any(c in base[1] for c in MINE_OPENING_CODES):
                    stats["base_sans_ordre_leve:avance_miniere_en_cours"] += 1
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
            if warm_alone and lots and not base:
                # Revue de S1 (M2, NBL-D308) : chaque lot d'amorce accepté est aussi résolu seul, puis suivi de trois
                # tours sans ordre, comme un lot de fuzz (invariant NBL-D70) ; classé `bot|levee_reelle` ou
                # `bot|<excuse>` dans `AMORCES_SEULES`.
                for pid, (orders, report) in lots.items():
                    stats["lots_amorce_mesures"] += 1
                    bad = chain(g.state, orders, seedk, binding)
                    if not bad:
                        continue
                    label = classify_alone(g, report, orders, seedk, binding, bad)
                    kind = "levee_reelle" if label == "SEUL" else label
                    out["warm_alone"][("bot", kind, bad[0], code_of(bad[1]))] += 1
                    by_code = out["seul_samples"]["amorce:" + code_of(bad[1])]
                    if label == "SEUL" and len(by_code) < SAMPLES_PER_CODE:
                        by_code.append((seed, step, pid, roles[pid], bad[0],
                                        ddmin(g.state, orders, seedk, bad[1], binding)))
            elif warm_alone and lots:
                stats["base_sans_ordre_leve:amorce"] += 1
                if pending_mines(g.state) and any(c in base[1] for c in MINE_OPENING_CODES):
                    stats["base_sans_ordre_leve:amorce:avance_miniere_en_cours"] += 1
        combined = [o for pid in sorted(lots) for o in lots[pid][0]]
        if lots:
            stats["tours_combines:" + mode] += 1
            err = run(g.state, combined, seedk, binding)[1]
            if err:
                stats["tour_combine_leve:" + mode] += 1
                combined_codes[(mode, code_of(err))] += 1
                # Lot S1-c : levée réelle si un lot seul lève déjà ce tour avec le même code (garde en défaut), sinon
                # information cachée entre joueurs (ordres ou cargaisons d'autrui).
                # Revue de S1 (M2, NBL-D308) : un lot seul qui lève n'est une levée réelle que si `classify_alone` ne
                # l'excuse pas (monde non observé, sortie de trou noir, cargaison d'autrui) ; sinon son excuse est notée.
                kinds = set()
                for q in sorted(lots):
                    e = run(g.state, lots[q][0], seedk, binding)[1]
                    if e and code_of(e) == code_of(err):
                        label = classify_alone(g, lots[q][1], lots[q][0], seedk, binding, (0, e))
                        kinds.add("levee_reelle" if label == "SEUL" else label)
                kind = ("levee_reelle" if "levee_reelle" in kinds else min(kinds) if kinds else "information_cachee")
                idle = run(g.state, (), seedk, binding)[1]
                if idle and code_of(idle) == code_of(err):
                    # La partie lève déjà ce tour sans aucun ordre : aucun lot n'en est la cause (limite de la base,
                    # comptée aussi par `base_sans_ordre_leve` et, à l'avancée, par `ARRETS`).
                    # Seconde revue de S1 (M-1, NBL-D317) : si une avance minière attend au registre et que la levée
                    # est celle d'une ouverture de mine, la cause est un lot accepté à un tour précédent (MEVA CM,
                    # robots retirés) : jamais `base_sans_ordre`.
                    kind = ("avance_miniere_en_cours"
                            if pending_mines(g.state) and any(c in idle for c in MINE_OPENING_CODES)
                            else "base_sans_ordre")
                out["combined_kind"][(mode, kind, code_of(err))] += 1
                for pid in sorted(lots, key=lambda _: rng.random()):
                    g.submit(pid, ())
                    del lots[pid]
                    combined = [o for q in sorted(lots) for o in lots[q][0]]
                    if not run(g.state, combined, seedk, binding)[1]:
                        break
        waiting = pending_mines(g.state)
        err, info = g.advance(seedk)
        if err:
            stops[(mode, "avec" if lots else "sans", code_of(err))] += 1
            stats["parties_arretees"] += 1
            if waiting and any(c in err for c in MINE_OPENING_CODES):
                stats["parties_arretees:avance_miniere_en_cours"] += 1
            if traces is not None:
                traces[f"{seed}:{step}"] = "leve:" + code_of(err)
            return
        same, result = info
        if traces is not None:
            traces[f"{seed}:{step}"] = sha256(repr(result).encode()).hexdigest()[:16]
        stats["rejeu_identique" if same else "REJEU_DIFFERENT"] += 1
        for p in g.state.players:
            report = g.report(p.id)
            pub = repr(asdict(report))
            if any(word in pub for word in INTERNAL):
                stats["FUITE"] += 1
            if not finale and "bonus_final" in pub:
                stats["FUITE"] += 1  # Aucun bonus final hors du dernier tour.
            # Lot S1-d : cumul du score publié (total = total précédent + somme des motifs publiés).
            score = report.score
            totals[p.id] += sum(points for _, points in score.motives)
            if (score.total, score.delta) != (totals[p.id], sum(points for _, points in score.motives)):
                stats["SCORE_PUBLIE_INCOHERENT"] += 1
        stats["tours_resolus:" + mode] += 1
    stats["parties_completes"] += 1
    if RESTORE is not None:
        g.verify_durable()
    if finale:
        check_finale(g, totals)


def play(base, count, warm=-1, fuzz_turns=5, classes=CLASSES, traces=None, fmt="petit", finale=False,
         treasures=False, warm_alone=False):
    rng = random.Random(base)
    out = {"stats": Counter(), "alone": Counter(), "combined": Counter(), "stops": Counter(), "samples": [],
           "tally": defaultdict(Counter), "refusals": Counter(), "combined_kind": Counter(),
           "seul_samples": defaultdict(list), "warm_alone": Counter()}
    for i in range(count):
        w = warm if warm >= 0 else rng.randint(5, 10)
        game(base * 10000 + i, rng, w, fuzz_turns, out, classes, traces, fmt, finale, treasures, warm_alone)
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
    global PLUNDERS
    PLUNDERS = "--sans-pillages" not in flags
    global NAMES
    NAMES = "--sans-noms" not in flags
    global TACTICS
    TACTICS = "--sans-tactique" not in flags
    global FAITHS
    FAITHS = "--foi" in flags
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
    finale = "--jusqu-a-la-finale" in flags
    treasures = next((f.split("=", 1)[1] for f in flags if f.startswith("--tresors=")), False)
    if treasures not in (False, "mondes", "flottes"):
        raise SystemExit("--tresors=mondes ou --tresors=flottes")
    out = play(base, count, warm, fz, classes, traces, "moyen" if "--moyen" in flags else "petit", finale,
               treasures, "--amorces-seules" in flags)
    if traces is not None:
        json.dump(traces, sys.stdout, sort_keys=True)
        return 0
    print("STATS", dict(sorted(out["stats"].items())))
    if RESTORE is not None:
        print("REPRISES", dict(sorted(RESTORE.items())))
        print("VERIFICATION", dict(sorted(VERIFY.items())))
        for sample in RESTORE_SAMPLES[:10]:
            print("--- REPRISE_REFUSEE", *sample)
    if FORGE is not None:
        print("CONTREFACONS", dict(sorted(FORGE.items())))
        # Lot S2 (NBL-D331) : la reprise refuse ; seule la vérification détecte ; ni l'une ni l'autre.
        print("CONTREFACONS_PAR_CONTROLE", {end: sum(n for k, n in FORGE.items() if k.endswith(":" + end))
                                            for end in ("publication_refusee", "refusee", "verification_seule",
                                                        "ACCEPTEE")})
        for sample in FORGE_SAMPLES[:30]:
            print("--- CONTREFACON_ACCEPTEE", *sample)
    print("ORACLE_POINTS", dict(sorted(ORACLE.items())))
    if finale or treasures:
        print("FINALE", dict(sorted(FINALE.items())))
        for sample in FINALE_SAMPLES[:10]:
            print("--- CLASSEMENT_ECART", *sample)
    for sample in ORACLE_SAMPLES[:10]:
        print("--- ORACLE_ECART", *sample)
    print("SEULS", {f"{l}|{k}|{c}": n for (l, k, c), n in sorted(out["alone"].items())})
    if "--amorces-seules" in flags:
        print("AMORCES_SEULES", {f"{m}|{k}|{t}|{c}": n for (m, k, t, c), n in sorted(out["warm_alone"].items())})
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
