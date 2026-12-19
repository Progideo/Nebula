"""Lot Q, bloc E — dépôt : refus excessifs et fuites (Q27 à Q39, NBL-D250 à NBL-D261).

Le dépôt seul change (NBL-D55) : `parite_fuzz.before_e` rétablit le dépôt d'avant le bloc. Chaque relâchement
n'accepte qu'un sous-cas que la résolution sait résoudre (lot seul, puis trois tours sans ordre, invariant NBL-D70) ;
chaque fuite fermée refuse au dépôt ce que la résolution lèverait. Les mesures massives sont celles de
`tests/gardes_mesure.py` (familles `tout`, `parite`, `parite-pirates`, `dxr`, option `--avant-e`).
"""

import gc
import random
from dataclasses import replace
import unittest

from nebula import coloniser as engine
from nebula.coloniser import Action, Fleet, Order, RouteOrder, World
from nebula.knowledge import preview
import parite_fuzz as pf
from parite_fuzz import before_e
from test_turns import H, TICK

PROFILES = {v.slice: v for v in vars(engine).values() if isinstance(v, engine.Profile)}
TRANSIT = "interaction_en_trajet_hors_tranche"


def tearDownModule():
    gc.collect()


def world(ident, links, owner=None, population=5, cap=8, industries=0, mp=5, vp=0, vi=0, mining=0):
    return World(ident, tuple(sorted(links)), (1, 2), owner, population, cap, industries, mp, mining, vp, vi)


# Carte : W0 (A) — W1 (E) — W2 (neutre, vide) — W0 ; W3 (P) relié à W1. A observe W1 par la flotte GA.
def galaxy(slice_name, *, w1=None, fleets=None, players=None, w2=None):
    profile = PROFILES[slice_name]
    base = pf.random_state(random.Random(0), profile, 0)
    worlds = (world("W0", ("W1", "W2"), "A", 6, 9, industries=10, mp=9),
              world("W1", ("W0", "W2", "W3"), **({"owner": "E", "vi": 2} | (w1 or {}))),
              world("W2", ("W0", "W1"), **({"owner": None, "population": 0} | (w2 or {}))),
              world("W3", ("W1",), "P"))
    fleets = fleets if fleets is not None else (Fleet("FA", "A", "W0", 10, 2, 0, True),
                                                Fleet("GA", "A", "W1", 1, 0, 0, True))
    roster = tuple(replace(p, **(players or {}).get(p.id, {})) for p in base.players)
    extra = {"alliance_grants": ()} if base.alliance_grants is not None else {}
    return replace(base, worlds=worlds, fleets=tuple(sorted(fleets, key=lambda f: f.id)), players=roster, **extra)


def deposit(state, player, *orders):
    """Codes d'erreur du vrai dépôt (`GameTurns.submit`) d'une partie ouverte sur l'instantané."""
    app = pf._open_game(state, lambda: H - TICK)
    review = app.submit("compte-" + player.lower(), state.turn, tuple(orders)).review
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


def chain(state, orders, seed=0, idle=3):
    """None si le lot seul, puis `idle` tours sans ordre, se résolvent ; sinon (tour, code)."""
    for k in range(1 + idle):
        result, refusal = pf.outcome_of(state, orders if k == 0 else (), seed + k)
        if refusal is not None:
            return k, refusal
        state = pf.following(state, result, state.turn + 1)
    return None


def route(ident, fleet, *path, player="A"):
    return RouteOrder(ident, player, Action.ROUTE, fleet, None, None, tuple(path))


class ShieldTransitTests(unittest.TestCase):
    """NBL-D251 (NBL-D156, Q37) : traversée d'un monde protégé d'un autre joueur, résolue depuis le bloc D (NBL-D244)."""

    ROUTE = route("t", "FA", "W1", "W2")

    def test_relaxed_in_launchable_profiles_and_resolved(self):
        for name in ("trajet-ordinaire/1", "pilote-ordinaire/4", "rapport-chargements-mp/1", "pilote-ordinaire/5"):
            with self.subTest(profile=name):
                state = galaxy(name)
                with before_e():
                    self.assertEqual(deposit(state, "A", self.ROUTE), {TRANSIT})
                self.assertEqual(deposit(state, "A", self.ROUTE), set())
                result, refusal = pf.outcome_of(state, (self.ROUTE,), 0)
                self.assertIsNone(refusal)
                self.assertIn(("embuscade", "W1"), {(e.kind, e.target) for e in result.events})
                self.assertIsNone(chain(state, (self.ROUTE,)))

    def test_relaxed_in_the_guard(self):
        state = galaxy("robotron-combat/1")
        with before_e():
            self.assertEqual(deposit(state, "A", self.ROUTE), {TRANSIT})
        self.assertEqual(deposit(state, "A", self.ROUTE), set())
        self.assertIsNone(chain(state, (self.ROUTE,)))

    def test_what_stays_refused(self):
        name = "trajet-ordinaire/1"
        cases = {
            # Monde neutre protégé : le joueur neutre n'a pas de niveau d'ATT, la résolution lève.
            "neutre": (galaxy(name, w1={"owner": None, "population": 3}), (self.ROUTE,)),
            # Monde que l'ouverture peut vider (plafond nul) : neutre au poids 14.
            "plafond_nul": (galaxy("capture-ordinaire/1", w1={"population": 2, "cap": 0}), (self.ROUTE,)),
            # Trajet qui revisite son départ.
            "revisite": (galaxy(name), (route("r", "GA", "W0", "W1", "W2"),)),
            # Autre ordre du lot sur le monde traversé (émigration).
            "emigration": (galaxy(name), (self.ROUTE, Order("e", "A", Action.EMIGRATE, "W0", "W1", 1))),
            # Autre ordre de la flotte traversante (chargement de MP).
            "chargement": (galaxy("pilote-ordinaire/4"), (self.ROUTE, Order("c", "A", Action.LOAD_MP, "FA", None,
                                                                             1))),
        }
        for label, (state, orders) in cases.items():
            with self.subTest(case=label):
                self.assertIn(TRANSIT, deposit(state, "A", *orders))

    def test_raises_that_the_refusal_still_prevents(self):
        name = "trajet-ordinaire/1"
        neutral = galaxy(name, w1={"owner": None, "population": 3})
        self.assertEqual(pf.outcome_of(neutral, (self.ROUTE,), 0)[1], TRANSIT)
        revisit = (route("r", "GA", "W0", "W1", "W2"),)
        self.assertEqual(pf.outcome_of(galaxy(name), revisit, 0)[1], "embuscade_revisite_extremite_hors_tranche")

    def test_own_protected_world_that_may_turn_neutral_is_now_refused(self):
        # Fuite fermée (NBL-D251) : W1 à A, protégé, plafond nul ; quand le tirage de l'ouverture le vide (graine 4),
        # ses VI font lever.
        state = galaxy("capture-ordinaire/1", w1={"owner": "A", "population": 2, "cap": 0})
        orders = (route("t", "FA", "W1", "W2"),)
        self.assertEqual(pf.outcome_of(state, orders, 4)[1], TRANSIT)
        with before_e():
            self.assertEqual(deposit(state, "A", *orders), set())
        self.assertEqual(deposit(state, "A", *orders), {TRANSIT})


class EmptyForeignFleetTests(unittest.TestCase):
    """NBL-D251 (NBL-D246) : flotte d'un autre camp publiée vide sur un monde traversé, profils sans embuscade."""

    def test_empty_fleet_is_tolerated_and_an_armed_one_still_refused(self):
        name = "pilote-ordinaire/4"
        orders = (route("t", "FA", "W1", "W2"),)
        base = dict(w1={"vi": 0})
        empty = galaxy(name, **base, fleets=(Fleet("FA", "A", "W0", 10, 2, 0, True),
                                             Fleet("GA", "A", "W1", 1, 0, 0, True), Fleet("FE", "E", "W1", 0, 0, 0,
                                                                                          False)))
        with before_e():
            self.assertEqual(deposit(empty, "A", *orders), {TRANSIT})
        self.assertEqual(deposit(empty, "A", *orders), set())
        self.assertIsNone(chain(empty, orders))
        armed = galaxy(name, **base, fleets=(Fleet("FA", "A", "W0", 10, 2, 0, True),
                                             Fleet("GA", "A", "W1", 1, 0, 0, True), Fleet("FE", "E", "W1", 3, 0, 0,
                                                                                          False)))
        self.assertEqual(deposit(armed, "A", *orders), {TRANSIT})
        self.assertEqual(pf.outcome_of(armed, orders, 0)[1], TRANSIT)
        # La posture d'autrui n'est pas publiée : la même flotte en paix (qui se résoudrait) reste refusée.
        calm = galaxy(name, **base, fleets=(Fleet("FA", "A", "W0", 10, 2, 0, True),
                                            Fleet("GA", "A", "W1", 1, 0, 0, True), Fleet("FE", "E", "W1", 3, 0, 0,
                                                                                         True)))
        self.assertIsNone(pf.outcome_of(calm, orders, 0)[1])
        self.assertEqual(deposit(calm, "A", *orders), {TRANSIT})

    def test_neutral_world_settled_by_a_blockable_emigration_is_refused(self):
        """Galaxie 221 de `parite_fuzz.py --base=99` (`mines-conventions/1`) : la flotte vide d'E sur W2 faisait seule
        refuser le trajet de F5 par W2 (neutre, 3 VP), que l'émigration de W1 vers W2 devait prendre au poids 5 ;
        relâcher la flotte vide a montré que la flotte armée d'A sur W1 (posture non publiée) bloque W1 au poids 1 :
        l'émigration est refusée, W2 reste neutre et le trajet lève. L'exception de NBL-D156 exige désormais une
        émigration que le blocage ne peut pas refuser."""
        profile = PROFILES["mines-conventions/1"]
        rng = random.Random(f"99-{profile.slice}-221")
        state = pf.random_state(rng, profile, 221, pirates=False)
        orders = (Order("p-1", "P", Action.MOVE, "F3", "W1"), route("p-2", "F5", "W2", "W1", player="P"),
                  Order("p-3", "P", Action.EMIGRATE, "W1", "W2", 1))
        self.assertEqual(pf.outcome_of(state, orders, 221)[1], TRANSIT)
        from nebula.knowledge import validate
        car = next(p.car for p in state.players if p.id == "P")

        def refused(galaxy):
            view, foreign = pf.view_of(galaxy, "P")
            return {i for d in validate(view, profile, orders, foreign_fleets=foreign, own_car=car).diagnostics
                    if d.severity == "erreur" for i in d.orders}

        # Sans la flotte vide d'E, le dépôt d'avant le bloc acceptait déjà ce lot, qui lève : fuite de NBL-D156.
        bare = replace(state, fleets=tuple(f for f in state.fleets if f.id != "F4"))
        self.assertEqual(pf.outcome_of(bare, orders, 221)[1], TRANSIT)
        with before_e():
            self.assertEqual(refused(state), {"p-2"})
            self.assertEqual(refused(bare), set())
        self.assertEqual(refused(state), {"p-2"})
        self.assertEqual(refused(bare), {"p-2"})


class ConcentratedProtectionFireTests(unittest.TestCase):
    """Q29 (NBL-D254) : deux tirs du lot sur les protections d'un même monde, hors garde."""

    def test_accepted_and_resolved_in_launchable_profiles(self):
        fleets = (Fleet("FA", "A", "W1", 3, 0, 0, False), Fleet("GA", "A", "W1", 3, 0, 0, False))
        shots = (Order("a", "A", Action.FIRE_PROTECTIONS, "FA"), Order("b", "A", Action.FIRE_PROTECTIONS, "GA"))
        for name in ("pilote-ordinaire/4", "pilote-ordinaire/5", "rapport-chargements-mp/1", "tirs-protections/1"):
            with self.subTest(profile=name):
                state = galaxy(name, fleets=fleets, w1={"vi": 2, "vp": 3})
                with before_e():
                    self.assertIn("tirs_concentres_protections_hors_tranche", deposit(state, "A", *shots))
                self.assertEqual(deposit(state, "A", *shots), set())
                self.assertIsNone(chain(state, shots))


class LotMadeMixedProtectionsTests(unittest.TestCase):
    """Q39 (NBL-D253) : protections mixtes créées par le lot, hors garde. Fuite close depuis le lot P8 (NBL-D163) : la
    base répartit les pertes (D12) dans tout profil doté du tir ; aucun refus n'est nécessaire."""

    def test_no_raise_left(self):
        fleets = (Fleet("FA", "A", "W1", 2, 3, 0, False), Fleet("GA", "A", "W1", 3, 0, 0, False))
        orders = (Order("a", "A", Action.FIRE_PROTECTIONS, "FA"),
                  Order("v", "A", Action.TRANSFER_VC_TO_VI, "GA", None, 2))
        for name in ("tirs-protections/1", "pilote-ordinaire/4", "pilote-ordinaire/5"):
            with self.subTest(profile=name):
                state = galaxy(name, fleets=fleets, w1={"vi": 0, "vp": 1})
                self.assertTrue(engine.combat_fallback_supported(state.profile))
                self.assertIsNone(chain(state, orders))


class ResearchFicheTests(unittest.TestCase):
    """Q33 et Q34 (NBL-D252, NBL-D253) : plafonds, ALI et DEP après recherche, d'après la fiche, hors garde."""

    def test_ali_beyond_one_is_refused_where_the_base_raises(self):
        order = Order("r", "A", Action.RESEARCH_ALI, "W0", None, 5)
        state = galaxy("pilote-ordinaire/5")
        self.assertEqual(chain(state, (order,))[1], "niveau_ali_hors_tranche")
        with before_e():
            self.assertEqual(deposit(state, "A", order), set())
        self.assertEqual(deposit(state, "A", order), {"niveau_ali_hors_tranche"})
        # Profil des renseignements militaires : ALI 2 admis, rien ne change.
        informed = galaxy("rapport-chargements-mp/1")
        self.assertIsNone(chain(informed, (order,)))
        self.assertEqual(deposit(informed, "A", order), set())

    def test_cap_of_every_technology_uses_the_credit_of_the_fiche(self):
        state = galaxy("pilote-ordinaire/5", players={"A": {"att": 11, "att_credit": 4}})
        order = Order("r", "A", Action.RESEARCH_ATT, "W0", None, 2)  # 4 + 2 > (12 − 11) × 5
        self.assertEqual(chain(state, (order,))[1], "up_au_dela_du_plafond")
        with before_e():
            self.assertEqual(deposit(state, "A", order), set())
        self.assertEqual(deposit(state, "A", order), {"up_au_dela_du_plafond"})
        within = Order("r", "A", Action.RESEARCH_ATT, "W0", None, 1)
        self.assertEqual(deposit(state, "A", within), set())
        self.assertIsNone(chain(state, (within,)))

    def test_dep_credit_and_route_after_research(self):
        # DEP 6, crédit 9 sur 10 : 2 UP dépassent le plafond (7), que le rapport seul ne voit pas.
        state = galaxy("pilote-ordinaire/5", players={"A": {"dep": 6, "dep_credit": 9}})
        order = Order("r", "A", Action.RESEARCH_DEP, "W0", None, 2)
        self.assertEqual(chain(state, (order,))[1], "up_au_dela_du_plafond")
        with before_e():
            self.assertEqual(deposit(state, "A", order), set())
        self.assertEqual(deposit(state, "A", order), {"up_au_dela_du_plafond"})
        # DEP 3 sans crédit : 1 UP ne donne pas le niveau 4, le trajet de 4 sauts lève.
        short = galaxy("pilote-ordinaire/5", w1={"vi": 0})
        orders = (Order("r", "A", Action.RESEARCH_DEP, "W0", None, 1), route("t", "FA", "W1", "W0", "W1", "W2"))
        self.assertEqual(chain(short, orders)[1], "dep_insuffisant")
        self.assertEqual(deposit(short, "A", *orders), {"dep_insuffisant"})


class DraftFicheTests(unittest.TestCase):
    """Q36 (NBL-D257) : l'aperçu du brouillon lit la classe et la CAR de la fiche, comme le dépôt."""

    def test_preview_matches_the_deposit(self):
        from nebula.knowledge import WorldDetails
        from dataclasses import astuple
        state = galaxy("pilote-ordinaire/5", players={"A": {"role": "antiquaire"}})
        state = replace(state, worlds=tuple(replace(w, vi=2) if w.id == "W0" else w for w in state.worlds))
        view, foreign = pf.view_of(state, "A")
        # Rapport du tour zéro : classe non publiée (`cout_classe_non_publie`).
        view = replace(view, worlds=tuple(
            replace(w, details=WorldDetails(*astuple(w.details)[:8])) if w.id == "W0" else w for w in view.worlds))
        # 2 VI au monde, plus 2 construits, « VI C 1 I » : 4 VI suffiraient à l'Empereur, pas à l'Antiquaire (6).
        orders = (Order("b", "A", Action.BUILD_VI, "W0", None, 2), Order("c", "A", Action.CONVERT_VI_TO_INDUSTRY,
                                                                          "W0", None, 1))
        blind = preview(view, state.profile, orders, foreign_fleets=foreign).review
        informed = preview(view, state.profile, orders, foreign_fleets=foreign, own_role="antiquaire", own_car=1).review
        self.assertTrue(blind.accepted)
        self.assertEqual({d.code for d in informed.diagnostics if d.severity == "erreur"},
                         {"vi_de_conversion_insuffisants"})
        app = pf._open_game(state, lambda: H - TICK)
        context = app.player_turn("compte-a")
        self.assertEqual((context.fiche_role, context.fiche_car), ("antiquaire", 1))
        self.assertIsNone(context.own_role)  # Inchangé : ne joint la classe qu'aux profils qui l'offrent.


class MevaRouteTests(unittest.TestCase):
    """Q38 (NBL-D256) : MEVA du poids 12 qui vide la flotte avant son trajet (`explorateur-meva/1`)."""

    def test_meva_counted_before_the_route(self):
        from nebula.knowledge import Knowledge, OwnFleet, WorldDetails, WorldIntel, validate
        import test_explorer_meva_turn as mt
        state = replace(mt.STATE, worlds=tuple(replace(w, vi=1) if w.id == "B0" else w for w in mt.STATE.worlds))
        worlds = tuple(WorldIntel(w.id, 3, w.links, (1, 2), WorldDetails(w.owner, w.population, w.cap, w.industries,
                                                                          w.mp, w.mining_capacity, w.vp, w.vi))
                       for w in state.worlds)
        view = Knowledge(state.game, "A", 3, 3, worlds, (OwnFleet("FA", "W1", 3, 0, 0),))
        trip = route("t", "FA", "B0", "W1")
        codes = lambda *orders: {d.code for d in validate(view, state.profile, orders).diagnostics  # noqa: E731
                                 if d.severity == "erreur"}
        with before_e():
            self.assertEqual(codes(mt.meva("m", "A", "FA", 3), trip), {TRANSIT})
        self.assertEqual(codes(mt.meva("m", "A", "FA", 3), trip), set())
        # Une MEVA partielle laisse des VC : la traversée reste refusée ; la résolution lèverait.
        self.assertEqual(codes(mt.meva("m", "A", "FA", 2), trip), {TRANSIT})
        result = mt.finish(mt.meva("m", "A", "FA", 3), trip, state=state, draws=_AnyDraw())
        self.assertEqual({(o.id, o.applied, o.reason) for o in result.outcomes if o.id == "t"},
                         {("t", False, "flotte_vide")})
        with self.assertRaisesRegex(engine.UnsupportedScenario, TRANSIT):
            mt.finish(mt.meva("m", "A", "FA", 2), trip, state=state, draws=_AnyDraw())


class _AnyDraw(dict):
    def __missing__(self, key):
        return 0


class BombBuildTests(unittest.TestCase):
    """Q30 (NBL-D258) : construction de bombe sans 25 VC même au plus haut : sans effet, plus refusée."""

    def test_idle_build_is_accepted_and_refused_by_motive(self):
        import test_robotron_bombe as r7
        import test_robotron_combat as r2
        from test_missionnaire_conversion import war
        state = r7.setup(war("FM", "M", "M0", 20))
        build = r7.build("b", "M", "FM")
        with before_e():
            self.assertEqual(r7.deposit(state, "M", build), {"vc_de_bombe_insuffisants"})
        self.assertEqual(r7.deposit(state, "M", build), set())
        result = r7.finish(build, state=state)
        self.assertEqual([(o.applied, o.reason) for o in result.outcomes if o.id == "b"],
                         [(False, "vc_insuffisants_au_poids_15")])
        self.assertIsNone(r2.chain(state, (build,), 0, 3))
        # Avec 5 VC construits, 25 au plus haut : la construction peut réussir, la garde reprend son contrôle (ici,
        # flotte vidée par la bombe).
        more = Order("c", "M", Action.BUILD_VC, "M0", "FM", 5)
        self.assertEqual(r7.deposit(state, "M", build, more), {"bombe_flotte_videe_hors_tranche"})


class SharedMpLoadTests(unittest.TestCase):
    """Q27 (NBL-D260) : plusieurs chargements de MP explicites sur un même monde, dans le stock et la place au plus
    bas ; un chargement sans quantité reste refusé (`conflit_chargement_mp_hors_tranche`)."""

    def test_explicit_loads_within_the_stock(self):
        import test_robotron_combat as r2
        from test_missionnaire_conversion import war
        state = r2.setup(war("FM", "M", "M0", 4), war("GM", "M", "M0", 4))
        loads = (Order("a", "M", Action.LOAD_MP, "FM", None, 2), Order("b", "M", Action.LOAD_MP, "GM", None, 3))
        with before_e():
            self.assertEqual(r2.deposit(state, "M", *loads), {"conflit_chargement_mp_hors_tranche"})
        self.assertEqual(r2.deposit(state, "M", *loads), set())
        self.assertIsNone(r2.chain(state, loads, 0, 3))
        whole = (Order("a", "M", Action.LOAD_MP, "FM"), Order("b", "M", Action.LOAD_MP, "GM", None, 3))
        self.assertEqual(r2.deposit(state, "M", *whole), {"conflit_chargement_mp_hors_tranche"})


class BlockadeBudgetDependentsTests(unittest.TestCase):
    """Q31 (NBL-D261) : dépense sous blocage ; l'ordre d'une autre flotte de l'orbite n'en dépend plus."""

    def test_order_of_another_orbit_fleet(self):
        import test_gardes_relachees as g
        import test_robotron_combat as r2
        state = g.BlockadeBudgetTests.STATE
        state = replace(state, fleets=tuple(sorted(state.fleets + (Fleet("GE", "E", "E0", 2, 0, 0, True),),
                                                   key=lambda f: f.id)))
        orders = (Order("e", "E", Action.BUILD_VP, "E0", None, 2), Order("w", "E", Action.SET_WAR, "GE"))
        with before_e():
            self.assertEqual(r2.deposit(state, "E", *orders), {"budget_sous_blocage_hors_tranche"})
        self.assertEqual(r2.deposit(state, "E", *orders), set())
        self.assertIsNone(r2.chain(state, orders, 0, 3))
        # Un ordre sur le monde lui-même (conversion des VP construits) en dépend toujours.
        convert = Order("v", "E", Action.VP_TO_VI, "E0", None, 2)
        self.assertIn("budget_sous_blocage_hors_tranche", r2.deposit(state, "E", orders[0], convert))


if __name__ == "__main__":
    unittest.main()


class RobotLandingArrivalsTests(unittest.TestCase):
    """Lot Q (NBL-D265, revue du bloc E) : la prise d'un « D x R » n'est certaine (NBL-D259) que si aucun autre joueur
    ne peut faire arriver au poids 5 des robots ou des populations sur le monde (voisin d'autrui ou non vu au tour,
    flotte d'autrui en orbite) ni son propriétaire y construire des robots au poids 3 (NBL-D266). Reproductions de
    la revue : `q28_b` (émigration de robots du propriétaire), `q28_c` (émigration de populations d'un voisin)."""

    CODE = "ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche"

    @staticmethod
    def orders():
        import test_robotron_cargaison as r8
        dxr = r8.unload_r("d", "M", "FM")
        return r8, dxr, Order("v", "M", Action.TRANSFER_VC_TO_VP, "FM", None, 1)

    def test_owner_robot_emigration(self):
        # P0 (P, 10 robots) relié à E0, robotisé de P (30 robots) : 11 robots de M contre 10, mais P peut y émigrer
        # des robots au poids 5 ; ensemble, les deux lots lèvent `protection_de_monde_neutre_hors_tranche`.
        r8, dxr, to_vp = self.orders()
        st = r8.setup(r8.war("FM", "M", "P0", 20), robots=(("FM", 11),), dp=(("P", "M"),),
                      P0={"vp": 1, "vi": 1, "industries": 0},
                      E0={"owner": "P", "population": 30, "industries": 10, "mp": 20})
        st = replace(st, robots=tuple(sorted(set(st.robots) | {"E0"})))
        em = Order("e", "P", Action.EMIGRATE_ROBOTS, "E0", "P0", 1)
        self.assertEqual(r8.refusal(st, dxr, to_vp, em), "protection_de_monde_neutre_hors_tranche")
        self.assertEqual(r8.deposit(st, "P", em), set())
        self.assertEqual(r8.deposit(st, "M", dxr, to_vp), {self.CODE})
        self.assertEqual(r8.deposit(st, "M", dxr), set())

    def test_neighbour_population_emigration(self):
        # E0 (E, 8 habitants) relié à N (E, 10 habitants) : 3 robots de M (12 > 8), mais E y émigre 4 depuis N.
        r8, dxr, to_vp = self.orders()
        st = r8.setup(r8.war("FM", "M", "E0", 20), robots=(("FM", 3),), dp=(("E", "M"),),
                      E0={"population": 8, "vp": 1, "cap": 20},
                      N={"owner": "E", "population": 10, "industries": 10, "mp": 20, "cap": 20})
        em = Order("e", "E", Action.EMIGRATE, "N", "E0", 4)
        self.assertEqual(r8.refusal(st, dxr, to_vp, em), "protection_de_monde_neutre_hors_tranche")
        self.assertEqual(r8.deposit(st, "E", em), set())
        self.assertEqual(r8.deposit(st, "M", dxr, to_vp), {self.CODE})

    def test_certain_landing_still_accepted(self):
        # Seul voisin à M, aucun budget de construction sur P0, aucune flotte d'autrui : la prise reste certaine.
        r8, dxr, to_vp = self.orders()
        st = r8.setup(r8.war("FM", "M", "P0", 20), robots=(("FM", 11),), dp=(("P", "M"),),
                      P0={"vp": 1, "vi": 1, "industries": 0}, E0={"owner": "M"})
        self.assertEqual(r8.deposit(st, "M", dxr, to_vp), set())
        self.assertIsNone(r8.refusal(st, dxr, to_vp))
        # Budget de construction de P sur P0 (10 robots + au plus 10 construits) : plus certaine.
        st = r8.setup(r8.war("FM", "M", "P0", 20), robots=(("FM", 11),), dp=(("P", "M"),),
                      P0={"vp": 1, "vi": 1}, E0={"owner": "M"})
        self.assertEqual(r8.deposit(st, "M", dxr, to_vp), {self.CODE})
        # Flotte d'un autre joueur en orbite de P0 (déchargement possible au poids 5) : plus certaine.
        st = r8.setup(r8.war("FM", "M", "P0", 20), r8.war("FJ", "J", "P0", 2), robots=(("FM", 11),),
                      dp=(("P", "M"),), P0={"vp": 1, "vi": 1, "industries": 0}, E0={"owner": "M"})
        self.assertEqual(r8.deposit(st, "M", dxr, to_vp), {self.CODE})
