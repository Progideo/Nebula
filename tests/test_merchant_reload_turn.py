"""R02 VI.7 p. 35 et VIII.1 pp. 46–47, NBL-D05 et D28."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, Draw, Event, Fleet, FrozenOrdersWithNames, MERCHANT_RELOAD_PROFILE, Order,
    TREASURE_PIRACY_PROFILE, UnsupportedScenario, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet
from nebula.publication import PlayerAccessDenied
from nebula.published_names import NamesFreeze, PublishedNames
from nebula.turns import Mode
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS
from test_merchant_trade_turn import RELOAD, STATE as TRADE_STATE, TRADE_A, TRADE_C, reports
from test_pilot_end_to_end import request
from test_radar_projection import change
from test_research_turn import record
from test_route_turn import no_draw
from test_turns import H, TICK


STATE = replace(TRADE_STATE, profile=MERCHANT_RELOAD_PROFILE, treasures=(), plunder_grants=(), mp_loading_grants=())
KEY = (STATE.game, STATE.turn, "score", "prorata-plus-forts-restes/1/reprises_livraisons_mp", "B0", 0)


def market(stock, *, a=6, c=4, capacity=10, industries=30):
    # Les deux marchands ne livrent que leur cargaison, B recharge du sol.
    cargos = {"A-vente": a, "C-vente": c}
    fleets = tuple(replace(f, vc=capacity) if f.id == "B-orbite" else replace(f, cargo_mp=cargos[f.id])
                   for f in STATE.fleets)
    return change(replace(STATE, fleets=fleets), "B0", mp=stock, industries=industries)


def published(state):
    # Comme `project_report`, chaque rapport publie les flottes d'autrui en orbite d'un monde où le joueur est présent
    # (ici B0 : les marchands y livrent) ; le dépôt de B en tient compte pour le stock de son monde (NBL-D157).
    def foreign(player):
        present = ({f.world for f in state.fleets if f.owner == player}
                   | {w.id for w in state.worlds if w.owner == player})
        return tuple(DetailedFleet(f.id, f.owner, f.world, f.vc, f.vt) for f in state.fleets
                     if f.owner != player and f.world in present)
    return tuple(replace(report, known_names=PublishedNames(state.game, state.turn - 1, report.knowledge.player, ()),
                         foreign_fleets=foreign(report.knowledge.player))
                 for report in reports(state))


def run(state, *orders, source=no_draw):
    binding = NamesFreeze.bind("a" * 64, tuple(report.known_names for report in published(state)),
                               MEMBERS.values(), game=state.game, turn=state.turn)
    batch = FrozenOrdersWithNames(state.game, state.turn, state.revision, orders, binding)
    return resolve_turn(state, batch, source)


def scores(result):
    return tuple(result.score(player).total for player in "AC")


LOAD_SIX = replace(RELOAD, amount=6)
TIE_STATE = market(0, a=5, c=5)


class MerchantReloadTurn(TestCase):
    def test_stock_ancien_est_prioritaire_et_seul_le_surplus_reduit_les_livraisons(self):
        for stock, expected, remaining in ((10, (42, 28), 14), (4, (35, 21), 8)):
            with self.subTest(stock=stock):
                state = market(stock)
                result = run(state, TRADE_A, TRADE_C, LOAD_SIX)
                self.assertEqual(scores(result), expected)
                # 6 + 4 sont réellement livrées. Quand le stock vaut 4,
                # 2 sont reprises, sur des quotas de 1,2 et 0,8 : 1+1.
                self.assertEqual(record(result.phase("7").worlds, "B0").mp, stock)
                self.assertEqual(record(result.phase("8").worlds, "B0").mp, stock + 10)
                self.assertEqual(record(result.phase("13").worlds, "B0").mp, remaining)
                self.assertIn(Event("13", "chargement_mp", RELOAD.subject, "B", "B0", 6), result.events)
                self.assertEqual(result.draws, ())
                self.assertEqual(run(state, LOAD_SIX, TRADE_C, TRADE_A), result)

    def test_stock_avant_poids_8_inclut_la_depense_industrielle_anterieure(self):
        build = Order("auxiliaires", "B", Action.BUILD_VI, "B0", amount=6)
        state = market(10)
        result = run(state, TRADE_A, TRADE_C, build, LOAD_SIX)
        self.assertEqual(record(result.phase("initialisation").worlds, "B0").mp, 10)
        self.assertEqual(record(result.phase("3").worlds, "B0").mp, 4)
        self.assertEqual(record(result.phase("7").worlds, "B0").mp, 4)
        self.assertEqual(record(result.phase("13").worlds, "B0").mp, 8)
        self.assertEqual(scores(result), (35, 21))

    def test_stock_nul_et_reprise_de_toute_la_livraison(self):
        state = market(0)
        # Reprendre 4 sur 6 et 4 retire 2 à chacun ; reprendre 10 ne laisse rien.
        for amount, expected in ((4, (28, 14)), (10, (0, 0))):
            with self.subTest(amount=amount):
                result = run(state, TRADE_A, TRADE_C, replace(RELOAD, amount=amount))
                self.assertEqual(record(result.phase("13").worlds, "B0").mp, 10 - amount)
                self.assertEqual(scores(result), expected)
                self.assertEqual(result.draws, ())
                if amount == 10:
                    self.assertEqual(result.score("A").motives, ())
                    self.assertEqual(result.score("C").motives, ())

    def test_capacite_effective_et_autorisation_du_chargeur(self):
        limited = run(market(4, capacity=2), TRADE_A, TRADE_C, replace(RELOAD, amount=None))
        self.assertEqual(record(limited.phase("13").fleets, RELOAD.subject).cargo_mp, 2)
        self.assertEqual(scores(limited), (42, 28))
        self.assertIn(Event("13", "chargement_mp", RELOAD.subject, "B", "B0", 2), limited.events)

        state = market(4)
        state = replace(state, fleets=(*state.fleets, Fleet("A-prise", "A", "B0", 6, 0, 0)))
        foreign = Order("reprise-etrangere", "A", Action.LOAD_MP, "A-prise", amount=6)
        refused = run(state, TRADE_A, TRADE_C, foreign)
        self.assertEqual(record(refused.outcomes, foreign.id).reason, "autorisation_chargement_mp_requise")
        self.assertEqual(scores(refused), (42, 28))
        self.assertFalse(any(event.kind == "chargement_mp" for event in refused.events))
        authorized = run(replace(state, mp_loading_grants=(("B", "A"),)), TRADE_A, TRADE_C, foreign)
        self.assertIn(Event("13", "chargement_mp", "A-prise", "A", "B0", 6), authorized.events)
        self.assertEqual(scores(authorized), (35, 21))

    def test_repartition_inclut_les_apports_effectifs_du_proprietaire_et_du_non_marchand(self):
        base = market(0, c=6)
        players = tuple(replace(player, role={"B": "marchand", "C": "antiquaire"}[player.id])
                        if player.id != "A" else player for player in base.players)
        state = replace(base, players=players, fleets=(*base.fleets, Fleet("B-vente", "B", "B0", 0, 12, 12)))
        owner_delivery = Order("apport-du-proprietaire", "B", Action.UNLOAD_MP, "B-vente", amount=4)
        non_merchant = replace(TRADE_C, amount=4)
        result = run(state, TRADE_A, owner_delivery, non_merchant, replace(RELOAD, amount=7))
        # À la reprise de 7 : A6, B4, C4 donnent des quantités reprises 3, 2, 2.
        # Ajouter les cargaisons non déchargées conduirait, à tort, à 2 pour A.
        self.assertEqual(record(result.phase("8").worlds, "B0").mp, 14)
        self.assertEqual(record(result.phase("13").worlds, "B0").mp, 7)
        self.assertEqual((result.score("A").total, result.score("B").total, result.score("C").total), (21, 0, 0))
        self.assertEqual(result.draws, ())

    def test_chargement_a_un_autre_monde_et_plafond_sur_les_livraisons_nettes(self):
        state = market(4)
        state = replace(state, fleets=(*state.fleets, Fleet("A-autre", "A", "A0", 6, 0, 0)))
        elsewhere = Order("prise-autre-monde", "A", Action.LOAD_MP, "A-autre", amount=6)
        result = run(state, TRADE_A, TRADE_C, elsewhere)
        self.assertIn(Event("13", "chargement_mp", "A-autre", "A", "A0", 6), result.events)
        self.assertEqual(scores(result), (42, 28))

        # Après reprise : 5 et 3 livrées. Pour 3 industries le plafond est
        # 42 points, à répartir dans le rapport 5:3 (26,25 / 15,75).
        capped = run(market(4, industries=3), TRADE_A, TRADE_C, LOAD_SIX)
        self.assertEqual(scores(capped), (26, 16))
        self.assertEqual(capped.draws, ())

    def test_egalite_d05_sur_les_apports_agreges_par_joueur_est_privee_et_stable(self):
        # A5 et C5, une unité reprise, un seul reste à départager sur deux.
        orders = (TRADE_A, TRADE_C, RELOAD)
        for selected, expected in ((0, (28, 35)), (1, (35, 28))):
            with self.subTest(selected=selected):
                def draw(key, bound):
                    self.assertEqual((key, bound), (KEY, 2))
                    return selected

                result = run(TIE_STATE, *orders, source=draw)
                self.assertEqual(scores(result), expected)
                self.assertEqual(result.draws, (Draw(KEY, 2, selected),))
                self.assertEqual(run(TIE_STATE, *reversed(orders), source=draw), result)

        split = replace(TIE_STATE, fleets=(*TIE_STATE.fleets, Fleet("A-seconde-vente", "A", "B0", 0, 2, 2)))
        part = Order("seconde-livraison-A", "A", Action.UNLOAD_MP, "A-seconde-vente")
        result = run(split, replace(TRADE_A, amount=3), part, TRADE_C, RELOAD,
                     source=lambda key, bound: {KEY: 0}[key])
        self.assertEqual(scores(result), (28, 35))
        self.assertEqual(result.draws, (Draw(KEY, 2, 0),))

    def test_profil_precedent_refuse_encore_le_rechargement(self):
        state = replace(market(10), profile=TREASURE_PIRACY_PROFILE)
        with self.assertRaisesRegex(UnsupportedScenario, "^rechargement_mp_commercial_hors_tranche$"):
            run(state, TRADE_A, TRADE_C, LOAD_SIX)

    def test_reprise_sqlite_publie_les_scores_prives_et_le_dossier_rejoue_le_tirage(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "livraisons-reprises.sqlite"
            with DurableGame.create(path, MEMBERS, published(TIE_STATE), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(TIE_STATE, H)) as game:
                for account, order in (("compte-A", TRADE_A), ("compte-B", RELOAD), ("compte-C", TRADE_C)):
                    self.assertEqual(game.submit(account, STATE.turn, (order,)).receipt.order_count, 1)
                now = H
                game.close(STATE.turn)
                game.prepare_draws(STATE.turn, {KEY: (2, 0)})
                game.resolve(STATE.turn)
                expected = game._read()[0]._publication._resolved[STATE.turn].result
                self.assertEqual(expected.draws, (Draw(KEY, 2, 0),))
                self.assertEqual(scores(expected), (28, 35))
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-A", STATE.turn)
            with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                with DurableGame.reopen(path, clock=clock) as game:
                    game.resolve(STATE.turn)
                    game.publish(STATE.turn)
                    game.publish(STATE.turn)
                    a, b, c = (game.report(account) for account in ("compte-A", "compte-B", "compte-C"))
                    self.assertEqual(a.score.motives, (("livraisons_mp", 28),))
                    self.assertEqual(b.score.motives, ())
                    self.assertEqual(c.score.motives, (("livraisons_mp", 35),))
                    app = create_app(game, clock=clock)
                    for account, own, other in (("compte-A", 28, 35), ("compte-C", 35, 28)):
                        status, _, html = request(app, f"/rapport?tour={STATE.turn}", account)
                        self.assertEqual(status, "200 OK")
                        self.assertIn(f"Livraisons de matières premières · +{own}", html)
                        self.assertNotIn(f"Livraisons de matières premières · +{other}", html)
                        self.assertNotIn(KEY[3], html)
                    package = capture_replay(game, STATE.turn)
            path.unlink()
            self.assertEqual(replay(package), expected)
