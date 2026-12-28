"""Deuxième lot du Robotron : profil `robotron-combat/1`.

R02 § VI.5 p. 31 (« 2 points par vaisseau détruit »), § VII.1.1 p. 36 (cibles d'un
tir : flottes, « vaisseaux de protection »), § VII.1.2 pp. 36–38 (résolution
d'un tir), § III.5.1 (VI et VP ont les caractéristiques d'un VC), § IV.5 p. 20
(industries du Robotron : 5 UP, 6 VI), § VII.3.4 p. 43 (flottes en paix),
§ VII.4 pp. 44–45 (capture), § IV.7 pp. 21–22 (blocage), § VIII.1 pp. 46–47.
NBL-D11, NBL-D60, NBL-D67, NBL-D68 à NBL-D70. Base `mines-conventions/1`.
"""

from dataclasses import asdict, fields, replace
import random
import unittest

from nebula.ecrans.report_html import _MOTIVES, _report
from nebula.partie.known_fleets import TotalFleet
from nebula.partie.known_worlds import WorldIntel
from nebula.partie.projection import project_report
from nebula.partie.publication import PublishedReport
from nebula.partie.turn_records import Mode
from nebula.partie.turns import GameTurns
from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.orders import COMPLETE_PROFILE, HIDDEN_BUDGET_REFUSAL, Action, Order, RouteOrder
from nebula.regles.result import following_snapshot
from nebula.regles.state import Fleet, FrozenOrders, MiningWorld, World
from tests.aides.parties import avec, etat, rapport, resoudre
from tests.partie.test_turns import H, TICK
from tests.regles.test_missionnaire_conversion import STATE as M3_STATE, prior_view, seeded_draws, war


PROFILE = COMPLETE_PROFILE
BASE = COMPLETE_PROFILE
MOTIVE, TRACE = "vaisseaux_detruits", "destruction_du_robotron"
FIRE, CFIRE, PFIRE = Action.FIRE, Action.CONDITIONAL_FIRE, Action.FIRE_PROTECTIONS
# Carte de M3 : E0 (E), J0 (J), K0 (K), M0 (M), N (neutre, 8 habitants), P0 (P), sans industrie.
# J, K et M y sont des Robotrons ; E et P des Empereurs. ATT et DEF 1 pour tous.
STATE = avec(M3_STATE, game="robotrons-combat", profile=PROFILE, converts=(),
                players=tuple(replace(p, role="robotron") if p.role == "missionnaire" else p
                              for p in M3_STATE.players))


def setup(*fleets, state=STATE, players=None, **worlds):
    changed = tuple(replace(w, **worlds[w.id]) if w.id in worlds else w for w in state.worlds)
    roster = state.players if players is None else tuple(
        replace(p, **players[p.id]) if p.id in players else p for p in state.players)
    return avec(state, worlds=changed, players=roster, fleets=tuple(sorted(fleets, key=lambda f: f.id)))


def as_mine(state, ident, capacity=2, turns=3):
    w = next(w for w in state.worlds if w.id == ident)
    data = {f.name: getattr(w, f.name) for f in fields(World)}
    data["mining_capacity"] = capacity
    return avec(state, worlds=tuple(MiningWorld(**data, possession_turns=turns) if v.id == ident else v
                                       for v in state.worlds))


def finish(*orders, state=STATE, draws=None):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders),
                        draws if draws is not None else seeded_draws(0))


def refusal(state, *orders):
    try:
        finish(*orders, state=state)
    except (InvalidTurn, UnsupportedScenario) as error:
        return str(error)
    return None


def motives(result, ident):
    return dict(result.score(ident).motives)


def lost(result, ident):
    return {e.kind: e.amount for e in result.events if e.subject == ident and e.kind.startswith("perte_")}


def traces(result):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == TRACE]


def as_emperors(state, profile=BASE):
    """Le même instantané dans la base, chaque Robotron joué en Empereur."""
    return avec(state, profile=profile, players=tuple(
        replace(p, role="empereur") if p.role == "robotron" else p for p in state.players))


def view(ident, state):
    """Rapport publié du tour précédent : mondes propres et orbites des flottes, voisins signalés.

    Lot R3 : les mondes robotisés de l'instantané (`state.robots`) sont publiés comme `project_report`
    les publie, avec la population (NBL-D75).
    """
    knowledge = prior_view(ident, replace(state, converts=()))
    if state.robots:
        knowledge = avec(knowledge, worlds=tuple(
            replace(w, details=robot_details(w.details)) if w.id in state.robots and w.details is not None else w
            for w in knowledge.worlds))
    seen = {w.id for w in knowledge.worlds}
    near = sorted({link for w in state.worlds if w.id in seen for link in w.links} - seen)
    knowledge = avec(knowledge, worlds=tuple(sorted(knowledge.worlds + tuple(WorldIntel(i) for i in near),
                                                       key=lambda w: w.id)))
    foreign = tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt)
                    for f in state.fleets if f.owner != ident and f.world in seen)
    if state.bombs is not None:
        # Lot R7 (NBL-D100) : flottes porteuses (`F#`) et mondes bombés (`M#`), comme `project_report`.
        from nebula.partie.known_fleets import BombTotalFleet, OwnBombFleet
        from nebula.partie.known_worlds import BombedWorldIntel
        carriers, bombed = set(state.bombs.fleets), set(state.bombs.worlds)
        knowledge = avec(knowledge, own_fleets=tuple(
            OwnBombFleet(*(getattr(f, n.name) for n in fields(f))) if f.id in carriers else f
            for f in knowledge.own_fleets), worlds=tuple(
            BombedWorldIntel(*(getattr(w, n.name) for n in fields(w))) if w.id in bombed and w.details is not None
            and w.seen_turn == knowledge.turn else w for w in knowledge.worlds))
        foreign = tuple(BombTotalFleet(*(getattr(f, n.name) for n in fields(f))) if f.id in carriers else f
                        for f in foreign)
    if state.population_cargo:
        # Lot C1 (NBL-D112) : ses propres flottes chargées publient leurs non-convertis.
        from nebula.partie.known_fleets import OwnPopulationFleet
        carried = {e.fleet: e.count for e in state.population_cargo}
        knowledge = replace(knowledge, own_fleets=tuple(
            OwnPopulationFleet(*(getattr(f, n.name) for n in fields(f)), carried[f.id]) if f.id in carried else f
            for f in knowledge.own_fleets))
    if getattr(state, "robot_cargo", None):
        # Lot R8 (NBL-D136) : ses propres flottes publient aussi leurs robots à bord.
        from nebula.partie.known_fleets import carried_population, OwnPosturedFleet, OwnRobotFleet
        robots = {e.fleet: e.count for e in state.robot_cargo}
        knowledge = replace(knowledge, own_fleets=tuple(
            OwnRobotFleet(*(getattr(f, n.name) for n in fields(OwnPosturedFleet)), carried_population(f),
                          robots[f.id]) if f.id in robots else f
            for f in knowledge.own_fleets))
    return rapport(knowledge, foreign)


def robot_details(details):
    """Variante robotisée des détails, comme `project_report` dans `robotron-robots/1`."""
    from nebula.partie.known_worlds import _ROBOT_VARIANTS, ActiveIndustryMineDetails, IndustryMineDetails
    if type(details) is ActiveIndustryMineDetails:
        # Hors de D13, `project_report` ne publie pas l'activité d'une mine.
        details = IndustryMineDetails(*(getattr(details, f.name) for f in fields(IndustryMineDetails)))
    variant = _ROBOT_VARIANTS[type(details)]
    return variant(**{f.name: getattr(details, f.name) for f in fields(details)}, robots=details.population)


def open_game(state, clock=None):
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players},
                    tuple(view(p.id, state) for p in state.players),
                    clock=clock or (lambda: H - TICK), mode=Mode.AUTOMATED)
    app.open(state, H)
    return app


def deposit(state, player, *orders):
    """Codes d'erreur du dépôt (`GameTurns.submit`)."""
    review = open_game(state).submit("compte-" + player.lower(), state.turn, orders).review
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


def following(state, result, revision):
    # Lot R5 : les mondes robotisés suivent le résultat (inchangés dans R3 et R4, `None` ailleurs).
    return following_snapshot(state, result, revision)


class ProfileTests(unittest.TestCase):

    def test_label(self):
        self.assertEqual(_MOTIVES[MOTIVE], "Vaisseaux détruits")


class PointsTests(unittest.TestCase):

    def test_replay_and_input_order(self):
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 6), war("FP", "P", "E0", 20),
                      war("FJ", "J", "P0", 5), war("FB", "M", "E0", 30), P0={"vp": 2})
        orders = (Order("m", "M", FIRE, "FM", "FP"), Order("e", "E", FIRE, "FE", "FP"),
                  Order("j", "J", PFIRE, "FJ"), Order("p", "P", CFIRE, "FP", "FB"))
        first = finish(*orders, state=state)
        self.assertEqual(first, finish(*orders, state=state))
        rng = random.Random(7)
        for _ in range(5):
            shuffled = list(orders)
            rng.shuffle(shuffled)
            self.assertEqual(first, finish(*shuffled, state=state))


class GuardTests(unittest.TestCase):
    """NBL-D70 : ce que la base refuserait à la résolution et que l'auteur peut prévoir est refusé au dépôt."""

    def test_empty_target(self):
        state = setup(war("FM", "M", "E0", 6), Fleet("FZ", "E", "E0", 0, 0, 0, False), war("FE", "E", "E0", 30))
        # Lot G (NBL-D191) : sans effet depuis P8 (NBL-D164), le tir sur une enveloppe publiée n'est plus refusé.
        shot = Order("m", "M", FIRE, "FM", "FZ")
        self.assertNotIn("combat_flotte_vide_hors_tranche", deposit(state, "M", shot))
        self.assertIsNone(chain(state, (shot,), 0, 3))

    def test_mixed_protections(self):
        # 2 VC d'ATT 1 : 1 touche sur 3 VI et 3 VP : la base ne répartit pas (R-J04 hors base).
        state = setup(war("FM", "M", "P0", 2), P0={"vi": 3, "vp": 3})
        shot = Order("m", "M", PFIRE, "FM")
        # Lot P8 (NBL-D163) : la base applique D12 ; lot G (NBL-D191) : la garde ne le refuse plus.
        self.assertEqual(lost(finish(shot, state=state), "P0"), {"perte_vp_combat": 1})
        self.assertEqual(deposit(state, "M", shot), set())
        self.assertIsNone(chain(state, (shot,), 0, 3))
        # Destruction totale certaine, même au DEF maximal : acceptée.
        strong = setup(war("FM", "M", "P0", 40), P0={"vi": 1, "vp": 1})
        self.assertEqual(deposit(strong, "M", shot), set())
        self.assertEqual(lost(finish(shot, state=strong), "P0"), {"perte_vi_combat": 1, "perte_vp_combat": 1})

    def test_mixed_protections_made_by_the_lot(self):
        # NBL-D155 : les VI et VP versés au monde par le lot (poids 11) précèdent le tir (poids 14). Sur `main`,
        # la garde lisait les seules protections publiées : « FM * M » et « FM T 2 VC VI » vers J0 (1 VP) étaient
        # acceptés et la résolution levait `repartition_protections_mixtes_hors_tranche`.
        code = "repartition_protections_mixtes_hors_tranche"
        shot = Order("a", "M", PFIRE, "FM")
        state = setup(war("FM", "M", "J0", 3, 3), J0={"vp": 1, "population": 3})
        for orders, raised in (
                ((Order("b", "M", Action.TRANSFER_VC_TO_VI, "FM", None, 2),), code),
                ((Order("b", "M", Action.TRANSFER_VC_TO_VI, "FM", None, 1),
                  Order("c", "M", Action.TRANSFER_VC_TO_VI, "FM", None, 1)), code),
                # Résolu ici (DEF 1), mais le DEF de J n'est pas publié : au pire (12), 2 VC et 3 VT en laissent une.
                ((Order("b", "M", Action.TRANSFER_VC_TO_VI, "FM", None, 1),), None)):
            with self.subTest(orders=len(orders), amount=orders[0].amount):
                self.assertIsNone(refusal(state, shot, *orders))  # Lot P8 (NBL-D163) : D12.
                self.assertEqual(deposit(state, "M", shot, *orders), set())  # Lot G (NBL-D191).
                self.assertIsNone(chain(state, (shot, *orders), 0, 3))
                self.assertEqual(deposit(state, "M", *orders), set())
        self.assertEqual(deposit(state, "M", shot), set())
        # VP versés par une autre flotte de l'auteur vers un monde qui n'a que des VI.
        vi_only = setup(war("FM", "M", "J0", 3), war("GM", "M", "J0", 3), J0={"vi": 1, "population": 3})
        to_vp = Order("b", "M", Action.TRANSFER_VC_TO_VP, "GM", None, 2)
        self.assertIsNone(refusal(vi_only, shot, to_vp))  # Lot P8 (NBL-D163) : D12 ; la garde refuse toujours.
        self.assertEqual(deposit(vi_only, "M", shot, to_vp), set())  # Lot G (NBL-D191).
        self.assertIsNone(chain(vi_only, (shot, to_vp), 0, 3))
        self.assertEqual(deposit(vi_only, "M", shot), set())
        # Destruction totale certaine au DEF maximal, protections du lot comprises : acceptée et résolue.
        strong = setup(war("FM", "M", "J0", 60), J0={"vp": 1, "population": 3})
        orders = (shot, Order("b", "M", Action.TRANSFER_VC_TO_VI, "FM", None, 1))
        self.assertEqual(deposit(strong, "M", *orders), set())
        self.assertEqual(lost(finish(*orders, state=strong), "J0"), {"perte_vi_combat": 1, "perte_vp_combat": 1})

    def test_war_fleet_entering_an_enemy_industrial_world(self):
        # FO, flotte en paix de M, lui fait observer E0.
        state = setup(war("FM", "M", "N", 4), war("FE", "E", "E0", 2), war("FO", "M", "E0", 1, peaceful=True),
                      E0={"industries": 3})
        move = Order("m", "M", Action.MOVE, "FM", "E0")
        # Depuis NBL-D103 (lot P2), la base reprend le relevé après l'arrivée : E0, disputé, est neutralisé.
        # Lot G (NBL-D195) : la garde ne refuse plus le changement de camp d'un monde industriel.
        self.assertIsNone(refusal(state, move))
        self.assertEqual(deposit(state, "M", move), set())
        self.assertIsNone(chain(state, (move,), 0, 3))
        # Sans industrie, la base sait capturer : accepté, E0 pris par M.
        quiet = setup(war("FM", "M", "N", 4), war("FE", "E", "E0", 2), war("FO", "M", "E0", 1, peaceful=True))
        self.assertEqual(deposit(quiet, "M", move), set())
        self.assertIsNone(refusal(quiet, move))

    def test_orders_on_a_blockaded_orbit(self):
        # FM (M) en guerre sur E0 (3 industries, 2 VP) : relevé IV.7 au poids 1, gardé stable avant
        # NBL-D103 (lot P2), repris après chaque phase depuis. FF, flotte en paix d'E, lui fait observer N.
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 30), war("FF", "E", "N", 1, peaceful=True),
                      E0={"industries": 3, "vp": 2, "mp": 9})
        self.assertIsNone(refusal(state))
        for order, player in ((Order("m", "M", Action.MOVE, "FM", "M0"), "M"),
                              (Order("m", "M", FIRE, "FM", "FE"), "M"),
                              (Order("e", "E", Action.BUILD_VP, "E0", amount=1), "E"),
                              (Order("e", "E", Action.MOVE, "FE", "N"), "E")):
            with self.subTest(order=order.action):
                self.assertIsNone(refusal(state, order))
                self.assertEqual(deposit(state, player, order), set())
        # L'émigration et le budget du poids 1 : la flotte étrangère est supposée en guerre.
        # 10 VC de M contre 2 VP : les 3 industries d'E0 sont bloquées ; l'émigration dépasse le budget.
        state = setup(war("FM", "M", "E0", 10), war("FF", "E", "N", 1, peaceful=True),
                      E0={"industries": 3, "vp": 2, "mp": 9})
        emigrate = Order("e", "E", Action.EMIGRATE, "E0", "N", 2)
        # NBL-D160 (lot P7) : la base n'exécute plus que ce que le budget du poids 1 couvre et refuse l'ordre
        # (`budget_du_poids_1_insuffisant`), au lieu du tour ; lot G (NBL-D193) : la garde refuse toujours
        # l'émigration et la recherche, dont un autre ordre du lot peut dépendre.
        research = Order("e", "E", Action.RESEARCH_DEP, "E0", amount=2)
        for order in (emigrate, research):
            with self.subTest(order=order.action):
                self.assertEqual([(o.applied, o.reason) for o in finish(order, state=state).outcomes],
                                 [(False, HIDDEN_BUDGET_REFUSAL)])
                self.assertEqual(deposit(state, "E", order), {"budget_sous_blocage_hors_tranche"})

    def test_capture_of_an_envelope(self):
        # Enveloppe vide de P sur N, et flotte en paix de M qui y voit : la flotte en guerre FM l'attribuerait.
        state = setup(war("FM", "M", "M0", 4), war("FQ", "M", "N", 1, peaceful=True),
                      Fleet("FZ", "P", "N", 0, 0, 0, False))
        move = Order("m", "M", Action.MOVE, "FM", "N")
        # NBL-D105 (lot P3) : la base applique D15 (FZ passe à M, en guerre) ; la garde accepte.
        self.assertIsNone(refusal(state, move))
        self.assertEqual(deposit(state, "M", move), set())
        fz = next(f for f in finish(move, state=state).final.fleets if f.id == "FZ")
        self.assertEqual((fz.owner, fz.peaceful), ("M", False))
        self.assertEqual(self.draws_raising(state, move, idle=3), set())

    def test_emigration_to_a_disputed_neutral_mine(self):
        # Les émigrants de M prennent la mine neutre N au poids 5 ; FK (K, en guerre) la dispute
        # à la capture : la base ne sait pas neutraliser la mine.
        emigrate = Order("m", "M", Action.EMIGRATE, "M0", "N", 3)
        state = setup(war("FM", "M", "N", 5), war("FK", "K", "N", 5), N={"mining_capacity": 2},
                      M0={"industries": 6, "population": 20})
        # NBL-D105 (lot P3) : la base neutralise la mine disputée ; la garde accepte, lot et tours suivants
        # sans ordre se résolvent.
        self.assertIsNone(refusal(state, emigrate))
        self.assertEqual(deposit(state, "M", emigrate), set())
        self.assertEqual(self.draws_raising(state, emigrate, idle=3), set())
        # Sans flotte d'un autre joueur, la mine est prise sans dispute : accepté.
        alone = setup(war("FM", "M", "N", 5), N={"mining_capacity": 2}, M0={"industries": 6, "population": 20})
        self.assertEqual(deposit(alone, "M", emigrate), set())
        self.assertIsNone(refusal(alone, emigrate))

    def draws_raising(self, state, *orders, idle=1, seeds=40):
        """Codes de la base sur `seeds` tirages : le lot seul, puis `idle` tours sans ordre."""
        return {bad[1] for k in range(seeds) if (bad := chain(state, orders, k, idle))}

    def test_route_longer_than_the_dep_after_research(self):
        # B1 : DEP 3 de M, crédit 8 sur 10 UP par niveau. 1 UP de recherche ne suffit pas pour
        # 4 sauts : l'aperçu l'admet sous condition, la base lève `dep_insuffisant`.
        state = setup(war("FM", "M", "M0", 4, peaceful=True), war("FQ", "M", "N", 1, peaceful=True),
                      players={"M": {"dep_credit": 8}}, M0={"industries": 10, "population": 20, "mp": 30})
        route = RouteOrder("r", "M", Action.ROUTE, "FM", None, None, ("N", "M0", "N", "M0"))
        short = Order("d", "M", Action.RESEARCH_DEP, "M0", amount=1)
        self.assertEqual(refusal(state, route, short), "dep_insuffisant")
        self.assertEqual(deposit(state, "M", route, short), {"dep_insuffisant"})
        enough = replace(short, amount=2)
        self.assertEqual(deposit(state, "M", route, enough), set())
        self.assertIsNone(refusal(state, route, enough))

    def test_war_on_a_protected_industrial_mine(self):
        # B3 : E0, mine d'E (4 industries, 5 VP). Depuis NBL-D55, la base relève le blocage d'une
        # mine : la mise en guerre seule se résout ; depuis NBL-D103 (lot P2), la garde l'accepte, et
        # la base reprend le relevé quand les VC d'une flotte en guerre changent en cours de tour.
        mine = {"industries": 4, "vp": 5, "population": 20, "cap": 30}
        state = as_mine(setup(war("FM", "M", "E0", 10, peaceful=True), E0=mine), "E0")
        self.assertIsNone(chain(state, (), 0, 2))
        set_war = Order("w", "M", Action.SET_WAR, "FM")
        self.assertIsNone(refusal(state, set_war))
        self.assertEqual(deposit(state, "M", set_war), set())
        # Mêmes conséquences, autres chemins : VC versés à une flotte en guerre, arrivée en guerre.
        armed = as_mine(setup(war("FM", "M", "E0", 0, 3), war("FN", "M", "E0", 5, peaceful=True), E0=mine), "E0")
        give = Order("t", "M", Action.TRANSFER_VC, "FN", "FM", 2)
        coming = as_mine(setup(war("FM", "M", "N", 6), war("FN", "M", "E0", 5, peaceful=True), E0=mine), "E0")
        move = Order("m", "M", Action.MOVE, "FM", "E0")
        for lot, order in ((armed, give), (coming, move)):
            with self.subTest(order=order.action):
                self.assertIsNone(chain(lot, (order,), 0, 2))
                self.assertEqual(deposit(lot, "M", order), set())

    def test_fleet_emptied_by_its_own_lot_does_not_leave(self):
        # B4 : FM0 donne ses 2 VC à FM1 (poids 11) puis part (poids 14) : la base la laisse sur
        # P0, protégé par P, comme enveloppe vide d'un tiers.
        state = setup(war("FM0", "M", "P0", 2, peaceful=True), war("FM1", "M", "P0", 7, peaceful=True),
                      war("FP", "P", "E0", 1, peaceful=True), P0={"vi": 2, "population": 20})
        give = Order("t", "M", Action.TRANSFER_VC, "FM0", "FM1", 2)
        leave = Order("m", "M", Action.MOVE, "FM0", "E0")
        # NBL-D105 (lot P3) : seul camp en guerre (ses 2 VI), P prend l'enveloppe FM0, en guerre (D15).
        self.assertIsNone(refusal(state, give, leave))
        fm0 = next(f for f in finish(give, leave, state=state).final.fleets if f.id == "FM0")
        self.assertEqual((fm0.owner, fm0.world, fm0.peaceful), ("P", "P0", False))
        # Lot G (NBL-D194) : la garde ne refuse plus le départ d'une flotte que le lot vide ; elle reste sur place.
        self.assertEqual(deposit(state, "M", give, leave), set())
        self.assertIsNone(chain(state, (give, leave), 0, 3))
        # Sans le transfert, le départ est admis et résolu.
        self.assertEqual(deposit(state, "M", leave), set())
        self.assertIsNone(refusal(state, leave))

    def test_emigration_to_a_foreign_mine_short_of_workers(self):
        # E0, mine d'E (capacité 2) d'un seul habitant : avant NBL-D89, 2 arrivants de M comptaient
        # comme migrants à la mise au point et changeaient l'extraction (`emigration_et_mine_hors_tranche`).
        # Depuis NBL-D89 (lot P4), ils y travaillent dès ce tour (D13) : la base résout ; lot G (NBL-D196) :
        # la garde ne refuse plus.
        state = as_mine(setup(war("FM", "M", "E0", 3, peaceful=True), E0={"population": 1, "cap": 20},
                              M0={"industries": 6, "population": 20}), "E0")
        emigrate = Order("e", "M", Action.EMIGRATE, "M0", "E0", 2)
        self.assertEqual(self.draws_raising(state, emigrate, idle=2), set())
        self.assertEqual(deposit(state, "M", emigrate), set())

    def test_industry_on_an_own_mine_counts_for_the_next_turn(self):
        # M0, mine de M (capacité 5, palier au tour suivant), 6 industries, 12 habitants au plafond :
        # avant NBL-D89, une industrie de plus ne levait pas ce tour, mais le tour suivant sans ordre
        # (`industrie_et_main_d_oeuvre_miniere_hors_tranche`). Depuis NBL-D89 (lot P4), D13 limite
        # les industries actives et les deux tours se résolvent ; lot G (NBL-D196) : la garde ne refuse plus.
        state = as_mine(setup(M0={"industries": 6, "population": 12, "cap": 12, "vi": 12, "mp": 45}),
                        "M0", capacity=5, turns=5)
        self.assertEqual(self.draws_raising(state, idle=2), set())
        convert = Order("c", "M", Action.CONVERT_VI_TO_INDUSTRY, "M0", amount=1)
        self.assertEqual(self.draws_raising(state, convert, idle=2), set())
        self.assertEqual(deposit(state, "M", convert), set())

    def test_round_trip_route_stays_on_its_orbit(self):
        # B1 (3e revue) : un trajet M0 → N → M0 ramène FM sur M0 à l'étape de capture ; en guerre,
        # elle y attribuerait l'enveloppe neutre FX.
        state = setup(war("FM", "M", "M0", 4, peaceful=True), Fleet("FX", None, "M0", 0, 0, 0, False),
                      war("FN", "M", "N", 1, peaceful=True))
        trip = RouteOrder("r", "M", Action.ROUTE, "FM", None, None, ("N", "M0"))
        to_war = Order("w", "M", Action.SET_WAR, "FM")
        self.assertEqual(self.draws_raising(state), set())
        # NBL-D105 (lot P3) : FM, revenue en guerre, prend FX selon D15 ; accepté et résolu.
        self.assertEqual(self.draws_raising(state, to_war, trip), set())
        self.assertEqual(deposit(state, "M", to_war, trip), set())
        self.assertEqual(deposit(state, "M", trip), set())
        self.assertEqual(self.draws_raising(state, trip), set())

    def test_taking_a_neutral_industrial_world(self):
        # I1 (3e revue) : FM prend N, neutre et industriel, sans flotte étrangère publiée : accepté,
        # résolu, et les tours suivants sans ordre passent.
        state = setup(war("FM", "M", "M0", 4), war("FN", "M", "N", 1, peaceful=True), N={"industries": 3})
        move = Order("m", "M", Action.MOVE, "FM", "N")
        self.assertEqual(deposit(state, "M", move), set())
        self.assertEqual(self.draws_raising(state, move, idle=3), set())
        # Avec une flotte d'E publiée sur N (attitude inconnue de M) : refusée avant le lot G (M2), acceptée depuis
        # (NBL-D195) ; la base relève le blocage IV.7 au tour suivant, quelle que soit l'attitude de FE.
        watched = setup(war("FM", "M", "M0", 4), war("FN", "M", "N", 1, peaceful=True),
                        war("FE", "E", "N", 2, peaceful=True), N={"industries": 3})
        self.assertEqual(deposit(watched, "M", move), set())
        self.assertEqual(self.draws_raising(watched, move, idle=3), set())
        hostile = avec(watched, fleets=tuple(replace(f, peaceful=False) if f.id == "FE" else f
                                                for f in watched.fleets))
        self.assertEqual(self.draws_raising(hostile, move, idle=3), set())

    def test_converting_vi_on_a_world_that_may_empty(self):
        # Revue finale : M0 (population 1, plafond 0) peut redevenir neutre à l'ouverture ; la conversion
        # de VI en industrie y lèverait `industrie_monde_non_possede`, même avec des émigrants du lot.
        conv = Order("c", "M", Action.CONVERT_VI_TO_INDUSTRY, "M0", amount=1)
        state = setup(war("FM", "M", "M0", 4, peaceful=True),
                      M0={"population": 1, "cap": 0, "industries": 4, "vi": 6, "vp": 3, "mp": 26})
        self.assertEqual(self.draws_raising(state), set())
        self.assertEqual(deposit(state, "M", conv), {"industrie_monde_non_possede"})
        fed = setup(war("FM", "M", "M0", 4, peaceful=True),
                    M0={"population": 1, "cap": 0, "industries": 4, "vi": 6, "vp": 3, "mp": 26},
                    N={"owner": "M", "population": 20, "cap": 30, "industries": 3, "mp": 10})
        emi = Order("e", "M", Action.EMIGRATE, "N", "M0", 3)
        self.assertEqual(deposit(fed, "M", conv, emi), {"industrie_monde_non_possede"})
        # Plafond 1 et population 3 : le monde ne se vide jamais ; la conversion est acceptée et tient.
        safe = setup(war("FM", "M", "M0", 4, peaceful=True),
                     M0={"population": 3, "cap": 1, "industries": 4, "vi": 6, "mp": 26})
        self.assertEqual(deposit(safe, "M", conv), set())
        self.assertEqual(self.draws_raising(safe, conv, idle=1), set())

    def test_capture_risk_is_incremental(self):
        # I2 (3e revue) : FE (E, attitude non publiée) et l'enveloppe neutre FX sur N vide. Si FE est en
        # guerre, la base lève déjà sans aucun ordre : le départ en paix de FM n'y change rien.
        state = setup(war("FM", "M", "N", 2, peaceful=True), war("FE", "E", "N", 3, peaceful=True),
                      Fleet("FX", None, "N", 0, 0, 0, False), N={"population": 0})
        move = Order("m", "M", Action.MOVE, "FM", "M0")
        self.assertEqual(deposit(state, "M", move), set())
        self.assertEqual(self.draws_raising(state, move, idle=3), set())
        hostile = avec(state, fleets=tuple(replace(f, peaceful=False) if f.id == "FE" else f for f in state.fleets))
        # Depuis NBL-D105 (lot P3), la base attribue FX à E (D15) : plus de levée sans ordre.
        self.assertEqual(self.draws_raising(hostile), set())

    def test_other_profiles_are_unchanged_at_deposit(self):
        # La garde ne vaut que pour `robotron-combat/1` : la base accepte le même tir au dépôt.
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 3))
        fire = Order("m", "M", FIRE, "FM", "FE")
        self.assertEqual(deposit(as_emperors(state), "M", fire), set())


class VisibilityTests(unittest.TestCase):
    def test_motive_is_private_and_traces_are_never_published(self):
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 6), war("FP", "P", "E0", 20),
                      war("FJ", "J", "P0", 5), P0={"vp": 2})
        orders = (Order("m", "M", FIRE, "FM", "FP"), Order("e", "E", FIRE, "FE", "FP"), Order("j", "J", PFIRE, "FJ"))
        result = finish(*orders, state=state)
        base = finish(*orders, state=as_emperors(state))
        own = PublishedReport._from_candidate(project_report(result, view("M", state).knowledge))
        self.assertIn("Vaisseaux détruits · +6", _report(own, lambda ident: "#" + ident))
        for ident in ("E", "P"):
            report = PublishedReport._from_candidate(project_report(result, view(ident, state).knowledge))
            self.assertNotIn(MOTIVE, repr(asdict(report)))
            self.assertNotIn(TRACE, repr(asdict(report)))
            # Le rapport d'un Empereur est celui de la base, Robotrons joués en Empereurs.
            self.assertEqual(report, PublishedReport._from_candidate(
                project_report(base, view(ident, as_emperors(state)).knowledge)))
        self.assertNotIn(TRACE, repr(asdict(own)))


# --- Tirage non biaisé, sur les vrais rapports publiés -------------------------------------------

MAXIMA = {"robotron": (10, 10), "empereur": (12, 10), "antiquaire": (10, 12)}
ROLES = (("R", "robotron"), ("S", "robotron"), ("E", "empereur"), ("A", "antiquaire"))
RESEARCH = (Action.RESEARCH_ATT, Action.RESEARCH_DEF, Action.RESEARCH_CAR, Action.RESEARCH_DEP,
            Action.RESEARCH_RAD, Action.RESEARCH_ALI)


def fuzz_state(rng, seed):
    """Petite galaxie : deux Robotrons, un Empereur, un Antiquaire ; ATT, DEF, DEP, RAD, ALI et crédits aléatoires.

    Mondes industriels, protections (souvent mixtes), stocks de MP, mondes possédés en surpopulation
    (jusqu'au plafond plus 10), mines possédées (protégées ou non, industrielles ou non) ou neutres ;
    chaîne de mondes (longs trajets) et raccourcis ; DEP de 3 à 7 avec crédit ; flottes de 1 à 25
    vaisseaux, VT souvent chargés, postures aléatoires, le plus souvent dans une à trois orbites
    communes (dont les mines).
    """
    from nebula.regles.state import ObservationResearchPlayer
    count = rng.randint(5, 8)
    ids = [f"W{i}" for i in range(count)]
    links = {w: set() for w in ids}
    for i in range(count - 1):
        links[ids[i]].add(ids[i + 1])
        links[ids[i + 1]].add(ids[i])
    for _ in range(rng.randint(0, count // 2)):
        a, b = rng.sample(ids, 2)
        links[a].add(b)
        links[b].add(a)
    owners = [p for p, _ in ROLES]
    rng.shuffle(owners)
    worlds = []
    for i, w in enumerate(ids):
        owner = owners[i] if i < 4 else (rng.choice(owners) if rng.random() < 0.4 else None)
        population = rng.randint(1, 40) if owner else rng.choice((0, 0, rng.randint(1, 15)))
        cap = rng.randint(population, population + 30)
        industries = rng.choice((0, rng.randint(1, 10), rng.randint(5, 25))) if owner else 0
        if owner and rng.random() < 0.25:
            cap = max(1, population - rng.randint(1, 10))  # Surpopulation d'ouverture.
            industries = rng.choice((industries, population))
        vi, vp = (rng.choice((0, 0, rng.randint(1, 8))), rng.choice((0, 0, rng.randint(1, 8)))) if owner else (0, 0)
        world = World(w, tuple(sorted(links[w])), (i, 3 * i), owner, population, cap, industries,
                      rng.randint(0, 30), 0, vp, vi)
        roll = rng.random()
        if owner and roll < 0.22:
            data = {f.name: getattr(world, f.name) for f in fields(World)}
            capacity = rng.randint(1, 4)
            industries = min(industries, 6)
            population = industries + capacity + rng.randint(1, 10)
            data.update(mining_capacity=capacity, industries=industries, population=population,
                        cap=max(cap, population))
            if rng.random() < 0.5:
                data.update(vi=0, vp=0)
            world = MiningWorld(**data, possession_turns=rng.randint(1, 5))
        elif not owner and roll < 0.15:
            world = replace(world, mining_capacity=rng.randint(1, 4))
        worlds.append(world)
    players = []
    for ident, role in ROLES:
        att, defence, dep = rng.randint(1, MAXIMA[role][0]), rng.randint(1, MAXIMA[role][1]), rng.randint(3, 7)
        players.append(ObservationResearchPlayer(
            ident, role, rng.choice((0, 1)), rng.randint(1, 3), dep, rng.randint(1, 3), 0, att, defence,
            dep_credit=rng.randint(0, 9) if dep < 7 else 0, car_credit=rng.randint(0, 7),
            att_credit=rng.randint(0, 3) if att < MAXIMA[role][0] else 0,
            def_credit=rng.randint(0, 3) if defence < MAXIMA[role][1] else 0))
    mines = [w.id for w in worlds if w.mining_capacity and w.owner]
    arenas = rng.sample(ids, rng.randint(1, 3)) + (mines[:1] if rng.random() < 0.5 else [])
    fleets = []
    for ident, _ in ROLES:
        mine = [w.id for w in worlds if w.owner == ident]
        for n in range(rng.randint(1, 4)):
            size = rng.randint(1, 25)
            vt = rng.choice((0, 0, rng.randint(0, size)))
            cargo = rng.randint(0, vt) if vt and rng.random() < 0.6 else 0
            roll = rng.random()
            where = rng.choice(arenas) if roll < 0.6 else rng.choice(mine) if roll < 0.8 else rng.choice(ids)
            fleets.append(Fleet(f"F{ident}{n}", ident, where, size - vt, vt, cargo, rng.random() < 0.3))
    return etat(f"r2-{seed}", 1, "v1", PROFILE, 40, tuple(players), tuple(worlds),
                    tuple(sorted(fleets, key=lambda f: f.id)))


def fuzz_orders(rng, state, ident):
    """Lot d'un joueur seul, tiré sans regarder les autres lots ni les limites de la base.

    Toutes les familles d'ordres du profil, jusqu'à quatre par flotte et trois par monde : postures,
    tirs directs et conditionnels sur une flotte étrangère quelconque de l'orbite (donc souvent
    concentrés), tirs sur protections, déplacements et trajets jusqu'à DEP + 2 sauts, transferts VC
    et VT (dont ceux qui vident une flotte avant son départ), sondages multiples, VC vers VI ou VP,
    chargement et déchargement de MP (quantité explicite ou non), constructions VC, VT, VI et VP,
    industries construites et transformées, six recherches (DEP surtout de faible montant),
    agrandissement du plafond, émigration (souvent vers ses propres mondes, avec agrandissement du
    plafond d'arrivée), VI et VP échangés ou versés à une flotte.
    """
    worlds = {w.id: w for w in state.worlds}
    own = [f for f in state.fleets if f.owner == ident]
    dep = next(p.dep for p in state.players if p.id == ident)
    orders = []

    def new(action, subject, target=None, amount=None, path=None):
        oid = f"{ident.lower()}{len(orders) + 1}"
        orders.append(RouteOrder(oid, ident, action, subject, None, None, tuple(path)) if path
                      else Order(oid, ident, action, subject, target, amount))

    for f in own:
        site = worlds[f.world]
        foes = [g for g in state.fleets if g.world == f.world and g.owner != ident]
        mates = [g for g in own if g.world == f.world and g.id != f.id]
        steps = ("posture", "fire", "pfire", "move", "route", "give", "take", "probe", "vcvi", "cargo", "build", "feed")
        for step in rng.sample(steps, rng.choice((1, 1, 2, 3, 4))):
            if step == "posture" and site.mining_capacity and site.owner not in (None, ident) and f.peaceful:
                new(Action.SET_WAR, f.id)  # Mine d'un autre joueur, protégée ou non.
            elif step == "posture" and rng.random() < 0.5:
                new(rng.choice((Action.SET_WAR, Action.SET_PEACE)), f.id)
            elif step == "fire" and foes:
                new(rng.choice((FIRE, CFIRE)), f.id, rng.choice(foes).id)
            elif step == "pfire" and site.owner not in (None, ident):
                new(PFIRE, f.id)
            elif step == "move":
                new(Action.MOVE, f.id, rng.choice(site.links))
            elif step == "route":
                path = [rng.choice(site.links)]
                for _ in range(rng.randint(1, dep + 1)):
                    path.append(rng.choice(worlds[path[-1]].links))
                new(Action.ROUTE, f.id, path=path)
                homes = [w.id for w in state.worlds if w.owner == ident]
                if len(path) > dep and homes and rng.random() < 0.6:
                    new(Action.RESEARCH_DEP, rng.choice(homes), None, rng.randint(1, 3))
            elif step == "give" and mates:
                new(rng.choice((Action.TRANSFER_VC, Action.TRANSFER_VT)), f.id, rng.choice(mates).id,
                    rng.choice((rng.randint(1, 5), max(1, f.vc), max(1, f.vt))))
                if f.vc and not f.vt and rng.random() < 0.3:
                    # La flotte donne tout puis part : elle reste sur place, vide (poids 11 puis 14).
                    new(Action.TRANSFER_VC, f.id, rng.choice(mates).id, f.vc)
                    new(Action.MOVE, f.id, rng.choice(site.links))
            elif step == "take" and mates:
                new(rng.choice((Action.TRANSFER_VC, Action.TRANSFER_VT)), rng.choice(mates).id, f.id, rng.randint(1, 5))
            elif step == "probe":
                for _ in range(rng.randint(1, 3)):
                    new(Action.PROBE_VC, f.id, rng.choice(site.links))
            elif step == "vcvi" and site.owner == ident:
                new(rng.choice((Action.TRANSFER_VC_TO_VI, Action.TRANSFER_VC_TO_VP)), f.id, None, rng.randint(1, 4))
            elif step == "cargo":
                new(rng.choice((Action.LOAD_MP, Action.UNLOAD_MP)), f.id, None, rng.choice((None, rng.randint(1, 5))))
            elif step == "build" and site.owner == ident:
                new(rng.choice((Action.BUILD_VC, Action.BUILD_VT)), site.id, f.id, rng.randint(1, 4))
            elif step == "feed" and site.owner == ident and (site.vi or site.vp):
                new(rng.choice((Action.TRANSFER_VI_TO_FLEET, Action.TRANSFER_VP_TO_FLEET)), site.id, f.id,
                    rng.randint(1, 3))
    for w in state.worlds:
        if w.owner != ident:
            continue
        if w.population > w.cap and rng.random() < 0.5:
            # Monde propre en surpopulation : dépense entre le budget garanti et le budget publié.
            low, high = min(w.industries, w.cap, w.mp), min(w.industries, w.population, w.mp)
            if high:
                new(Action.BUILD_VI, w.id, None, rng.randint(max(1, low), high))
        for _ in range(rng.randint(0, 3)):
            roll = rng.random()
            if roll < 0.12:
                new(rng.choice((Action.BUILD_VI, Action.BUILD_VP)), w.id, None, rng.randint(1, 3))
            elif roll < 0.2:
                new(rng.choice((Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY)), w.id, None, 1)
            elif roll < 0.32:
                new(rng.choice(RESEARCH), w.id, None, rng.randint(1, 8))
            elif roll < 0.4:
                new(Action.RESEARCH_DEP, w.id, None, rng.randint(1, 3))
            elif roll < 0.47:
                new(Action.RAISE_POPULATION_CAP, w.id, None, rng.randint(1, 3))
            elif roll < 0.7 and w.population > 1:
                target = rng.choice(w.links)
                new(Action.EMIGRATE, w.id, target, rng.randint(1, max(1, min(w.population // 2, rng.choice((3, 6, 12))))))
                if worlds[target].owner == ident and rng.random() < 0.4:
                    new(Action.RAISE_POPULATION_CAP, target, None, rng.randint(1, 5))
            elif roll < 0.8 and (w.vi or w.vp):
                new(rng.choice((Action.VP_TO_VI, Action.VI_TO_VP)), w.id, None, rng.randint(1, 3))
    rng.shuffle(orders)
    return tuple(orders)


def chain(state, orders, seed, idle):
    """Résout `orders` puis `idle` tours sans ordre ; rend (rang du tour, code) au premier refus, sinon None."""
    for k in range(1 + idle):
        try:
            result = finish(*(orders if k == 0 else ()), state=state, draws=seeded_draws(seed + k))
        except (InvalidTurn, UnsupportedScenario) as error:
            return k, str(error)
        state = avec(state, turn=state.turn + 1, revision=f"v{state.turn + 1}", worlds=result.final.worlds,
                        fleets=result.final.fleets, players=tuple(result.players), robots=result.robots,
                        bombs=result.bombs, population_cargo=result.population_cargo,
                        population_loading_grants=result.population_loading_grants,
                        population_unloading_grants=result.population_unloading_grants,
                        robot_cargo=result.robot_cargo)
    return None


# Refus de la base que seuls les ordres d'autres joueurs (ou un monde non observé) peuvent provoquer.
HIDDEN = frozenset(("blocage_industriel_variable_hors_tranche", "emigration_et_blocage_hors_tranche",
                    "tirs_concentres_protections_hors_tranche", "fuite_combat_hors_tranche",
                    "fuite_combat_non_isole_hors_tranche", "fuite_flotte_detruite_hors_tranche",
                    "combat_flotte_detruite_hors_tranche", "combat_flotte_vide_hors_tranche",
                    "interaction_en_trajet_hors_tranche", "traversee_monde_vise_hors_tranche",
                    "repartition_protections_mixtes_hors_tranche", "neutralisation_miniere_hors_tranche",
                    "blocage_industriel_minier_hors_tranche", "posture_enveloppe_capturee_hors_tranche",
                    "enveloppe_plusieurs_camps_hors_tranche", "enveloppe_tierce_sur_monde_protege_hors_tranche",
                    "surpopulation_et_mine_hors_tranche", "surpopulation_a_l_arrivee",
                    "protections_absentes_hors_tranche",
                    "industrie_et_main_d_oeuvre_miniere_hors_tranche", "budget_de_production_insuffisant"))


if __name__ == "__main__":
    unittest.main()
