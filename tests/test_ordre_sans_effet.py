"""NBL-D339 : dans `complet/1`, un cas que les règles codées ne traitent pas rend un ordre sans effet, sans bloquer le tour.

- cas réel (surpopulation sur une mine) : les autres ordres jouent comme si l'ordre retiré n'avait pas été donné ;
- choix de l'ordre : déterministe, le plus tardif d'abord, une cause à la fois, indépendant du rang dans le lot ;
- ce qui remonte encore : tirage manquant, tour impossible même sans ordre, autres profils ;
- rapport du joueur sans le code, suivi de l'arbitre avec le code seul, reprise exacte et vérification conforme.
"""
from dataclasses import replace
from datetime import timedelta
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula import _checkpoint, coloniser, fallback
from nebula._referee_html import referee_html
from nebula._report_html import _report
from nebula.coloniser import (
    Action, FrozenOrders, InvalidTurn, Order, UnsupportedScenario, resolve_turn as engine_turn, retyped_world,
)
from nebula.durable import DurableGame
from nebula.fallback import UNFORESEEN, _smallest_blocking, resolve_turn, unforeseen_code
from nebula.knowledge import OwnOutcome, OwnUnforeseenOutcome
from nebula.local_pilot import open_next
from nebula.refereeing import RefereeTurn
from nebula.replay_verification import TurnStatus, verify_game
from nebula.turns import Mode, Role

import partie_complete_mesure as M
from test_publication import STATE as OLD_STATE
from test_turns import H, TICK

CODE = "surpopulation_a_l_arrivee"


def ids(orders):
    return {o.id for o in orders}


class EngineDouble:
    """Moteur réel, sauf pour les lots où `blocks(identifiants)` rend un code : il lève alors ce code."""

    def __init__(self, blocks, error=UnsupportedScenario):
        self.blocks, self.error, self.asks, self.calls = blocks, error, False, 0

    def __call__(self, state, batch, source):
        self.calls += 1
        code = self.blocks(ids(batch.orders))
        if code:
            if self.asks:  # L'ordre bloquant demande un tirage avant de lever.
                try:
                    source((state.game, state.turn, "14", "propre_a_l_ordre", "x", 0), 2)
                except LookupError as error:
                    raise InvalidTurn("tirage_manquant:x") from error
            raise self.error(code)
        return engine_turn(state, batch, source)


class FallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state, _, _ = M.make_start(random.Random(11), 11)
        cls.empire = next(p.id for p in cls.state.players if p.role == "empereur")
        cls.home = next(w for w in cls.state.worlds if w.owner == cls.empire)
        cls.industry = Order("industrie", cls.empire, Action.BUILD_INDUSTRY, cls.home.id, None, 1)
        cls.move = cls.emigrate("emigrer", 1)
        cls.draw = staticmethod(M.rm.seeded_draws(5))

    @classmethod
    def emigrate(cls, ident, amount):
        return Order(ident, cls.empire, Action.EMIGRATE, cls.home.id, cls.home.links[0], amount)

    def resolve(self, *orders, state=None):
        state = state or self.state
        return resolve_turn(state, M.frozen(state, orders), self.draw)

    def blocked(self, blocks, *orders, error=UnsupportedScenario):
        double = EngineDouble(blocks, error)
        with patch.object(fallback, "_engine_turn", double):
            return self.resolve(*orders), double

    def idle(self, result):
        return {o.id: unforeseen_code(o) for o in result.outcomes if unforeseen_code(o)}

    def test_cas_reel_les_autres_ordres_jouent(self):
        # L'émigration dépasse la limite de population de plus de dix (R02 § IV.6 p. 21).
        target = self.home.links[0]
        state = replace(self.state, worlds=tuple(
            retyped_world(w, mining=False, population=3, cap=3, owner=None) if w.id == target
            else replace(w, population=40, cap=100, industries=20, mp=60) if w.id == self.home.id else w
            for w in self.state.worlds))
        crowd = self.emigrate("foule", 11)
        with self.assertRaisesRegex(UnsupportedScenario, CODE):
            engine_turn(state, M.frozen(state, (self.industry, crowd)), self.draw)
        result = self.resolve(self.industry, crowd, state=state)
        self.assertEqual(self.idle(result), {"foule": CODE})
        alone = engine_turn(state, M.frozen(state, (self.industry,)), self.draw)
        self.assertEqual(replace(result, outcomes=result.outcomes[:-1]), alone)
        refused = result.outcomes[-1]
        self.assertEqual((refused.id, refused.player, refused.applied, refused.reason),
                         ("foule", self.empire, False, f"{UNFORESEEN}:{CODE}"))
        self.assertEqual(result, self.resolve(self.industry, crowd, state=state))

    def test_sans_cas_non_prevu_rien_ne_change(self):
        orders = (self.industry, self.move)
        result, double = self.blocked(lambda some: None, *orders)
        self.assertEqual((result, double.calls),
                         (engine_turn(self.state, M.frozen(self.state, orders), self.draw), 1))

    def test_l_ordre_le_plus_tardif_est_retire(self):
        # Retirer l'un ou l'autre débloquerait ; l'industrie agit après l'émigration (poids plus élevé).
        self.assertGreater(int(coloniser.CATALOGUE[Action.BUILD_INDUSTRY].phase),
                           int(coloniser.CATALOGUE[Action.EMIGRATE].phase))
        both = lambda some: "paire" if {"emigrer", "industrie"} <= some else None
        for orders in ((self.industry, self.move), (self.move, self.industry)):
            result, _ = self.blocked(both, *orders)
            self.assertEqual(self.idle(result), {"industrie": "paire"})

    def test_a_poids_egal_le_rang_dans_le_lot_ne_compte_pas(self):
        moves = tuple(self.emigrate(f"e{i}", 1) for i in range(4))
        many = lambda some: "foule" if len(some) > 3 else None
        chosen = {tuple(self.idle(self.blocked(many, *lot)[0])) for lot in (moves, moves[::-1], moves[2:] + moves[:2])}
        self.assertEqual(len(chosen), 1)

    def test_plusieurs_causes(self):
        moves = tuple(self.emigrate(f"e{i}", 1) for i in range(5))
        cause = lambda some: "a:detail" if "e1" in some else "b" if "e3" in some else None
        result, _ = self.blocked(cause, self.industry, *moves)
        self.assertEqual(self.idle(result), {"e1": "a", "e3": "b"})  # Chaque ordre porte le code de sa propre cause.
        # Le code rendu ne porte jamais le détail, qui peut nommer un objet.
        self.assertLessEqual(set(self.idle(result).values()), {"a", "b"})

    def test_plusieurs_causes_le_rang_dans_le_lot_ne_compte_pas(self):
        moves = tuple(self.emigrate(f"e{i}", 1) for i in range(6))
        pairs = lambda some: "a" if {"e0", "e1"} <= some else "b" if {"e2", "e3"} <= some else None
        chosen = {frozenset(self.idle(self.blocked(pairs, *lot)[0]).items())
                  for lot in (moves, moves[::-1], moves[3:] + moves[:3])}
        self.assertEqual(len(chosen), 1)
        self.assertEqual(sorted(code for _, code in chosen.pop()), ["a", "b"])

    def test_plus_petit_groupe_bloquant(self):
        orders = tuple(range(12))
        self.assertEqual(sorted(_smallest_blocking(orders, lambda some: {2, 9} <= set(some))), [2, 9])
        self.assertEqual(_smallest_blocking(orders, lambda some: 7 in some), (7,))

    def test_lot_invalide_du_moteur(self):
        result, _ = self.blocked(lambda some: "incoherent" if "emigrer" in some else None, self.industry, self.move,
                                 error=InvalidTurn)
        self.assertEqual(self.idle(result), {"emigrer": "incoherent"})

    def test_tirage_manquant_remonte(self):
        with self.assertRaisesRegex(InvalidTurn, "tirage_manquant"):
            self.blocked(lambda some: "tirage_manquant:x" if some else None, self.move, error=InvalidTurn)

    def test_tour_impossible_sans_ordre_remonte_la_premiere_levee(self):
        with self.assertRaisesRegex(UnsupportedScenario, "avec_ordre"):
            self.blocked(lambda some: "avec_ordre" if some else "sans_ordre", self.move)

    def test_autres_profils_inchanges(self):
        batch = FrozenOrders(OLD_STATE.game, OLD_STATE.turn, OLD_STATE.revision, ())
        with patch.object(fallback, "_engine_turn", side_effect=UnsupportedScenario("ancien")) as engine:
            with self.assertRaisesRegex(UnsupportedScenario, "ancien"):
                resolve_turn(OLD_STATE, batch, self.draw)
        engine.assert_called_once()


class GameTests(unittest.TestCase):
    """Partie enregistrée où l'émigration du tour 1 est un cas non prévu."""

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "partie.sqlite"
        self.double = EngineDouble(lambda some: "monde_cache:M7" if any(i.endswith("e") for i in some) else None)
        patcher = patch.object(fallback, "_engine_turn", self.double)
        patcher.start()
        self.addCleanup(patcher.stop)

    def play(self, seed):
        state, reports, bindings = M.make_start(random.Random(11), 11)
        empire = next(p.id for p in state.players if p.role == "empereur")
        home = next(w for w in state.worlds if w.owner == empire)
        self.account = next(a for a, p in bindings.items() if p == empire)
        self.other = next(a for a, p in bindings.items() if p != empire)
        now = [H - TICK]
        self.clock = lambda: now[0]
        orders = (Order("e", empire, Action.EMIGRATE, home.id, home.links[0], 1),
                  Order("i", empire, Action.BUILD_INDUSTRY, home.id, None, 1))
        with DurableGame.create(self.path, bindings, reports, clock=self.clock, mode=Mode.AUTOMATED,
                                first_turn=(state, H)) as game:
            self.assertTrue(game.submit(self.account, 1, orders).review.accepted)
            now[0] = H
            game.close(1)
            if seed:
                game.prepare_seed(1, "1a" * 32)
            else:
                batch = game._read()[0]._turns[1].batch.engine_batch
                kept = tuple(o for o in batch.orders if not o.id.endswith("e"))
                keys = engine_turn(state, replace(batch, orders=kept), M.rm.seeded_draws(3)).draws
                game.prepare_draws(1, {d.key: (d.bound, d.value) for d in keys})
            game.resolve(1)
            game.publish(1)
            open_next(game, 1, H + timedelta(days=7), "v2")

    def test_rapport_arbitre_reprise_et_verification(self):
        self.double.asks = True
        self.play(seed=True)
        with DurableGame.reopen(self.path, clock=self.clock) as game:
            report = game.report(self.account)
            self.assertEqual({type(o): o.applied for o in report.orders},
                             {OwnUnforeseenOutcome: False, OwnOutcome: True})
            self.assertNotIn("monde_cache", repr(report))
            self.assertIn("ne traitent pas encore", _report(report, lambda ident: ident))
            self.assertFalse(any(isinstance(o, OwnUnforeseenOutcome) for o in game.report(self.other).orders))
            self.assertEqual(game._read()[0]._publication._unforeseen(1), (("monde_cache", 1),))
            self.assertEqual([t.status for t in verify_game(game).turns],
                             [TurnStatus.CONFORMING, TurnStatus.UNRESOLVED])

    def test_verification_avec_un_plan_de_tirages_du_seul_resultat(self):
        # Le plan injecté ignore les tirages demandés par l'ordre retiré : les autres se vérifient quand même.
        self.play(seed=False)
        self.double.asks = True
        with DurableGame.reopen(self.path, clock=self.clock) as game:
            self.assertEqual(verify_game(game).turns[0].status, TurnStatus.CONFORMING)
            report = game.report(self.account)
        payload = json.loads(json.dumps(report, default=_checkpoint._encode_extra))
        self.assertEqual(_checkpoint._decode(type(report), payload), report)


class RefereeTests(unittest.TestCase):
    def test_suivi_arbitre(self):
        view = RefereeTurn(3, H, Mode.AUTOMATED, Role.REFEREE, (), True, None, None, None, True, True,
                           (("monde_cache", 2),))
        page = referee_html(view, route="/arbitre", ticket=None, cutoff=False)
        self.assertIn("<code>monde_cache</code> · 2 ordres sans effet", page)
        self.assertNotIn("Cas non prévus", referee_html(replace(view, unforeseen=()), route="/arbitre", ticket=None,
                                                         cutoff=False))


if __name__ == "__main__":
    unittest.main()
