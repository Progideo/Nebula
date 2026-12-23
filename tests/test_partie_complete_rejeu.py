"""Lot S2, bloc 0 : vérification explicite par rejeu et instantané suivant ancré (NBL-D329 à NBL-D332, § 5.9).

`docs/reprise-durable.md` : un tour commité n'est jamais recalculé par une lecture ni une reprise. La vérification est
une opération distincte, en lecture seule, lancée à la demande. Les contrefaçons sont écrites dans le fichier SQLite
avec une empreinte refaite (réécriture délibérée, que l'empreinte ne détecte pas).

- partie réelle conforme, tours résolus publiés ou non, tour ouvert « non résolu » ; plan de tirages et graine ;
- rien n'est écrit, publié ni recalculé hors de la vérification ; aucune lecture ne l'appelle ;
- contrefaçon acceptée à la réouverture et détectée par le rejeu ; levée du moteur rendue comme une divergence, sans
  graine, ni ordre, ni motif ;
- instantané N+1 dérivé du résultat N, à l'ouverture et à la réouverture, dans `complet/1` seulement ;
- ce que ni l'une ni l'autre ne voit ;
- faux refus de la reprise trouvé par ces mesures : monde entièrement converti sous un allié en guerre (NBL-D332).
"""
from contextlib import contextmanager
from dataclasses import replace
from datetime import timedelta
import json
from pathlib import Path
import random
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula import _checkpoint
from nebula.coloniser import Action, Event, Order, resolve_turn
from nebula.durable import DurabilityError, DurableGame, _digest
from nebula.local_pilot import next_snapshot, open_next
from nebula.publication import PublishedReport, following_snapshot
from nebula.replay_verification import Divergence, GameVerification, TurnStatus, TurnVerification, verify_game
from nebula.turns import Mode, TurnFlowError

import partie_complete_mesure as M
import test_partie_complete_revue as R
from test_coloniser_n import VIEW_A, VIEW_B
from test_durable import PLAN
from test_publication import ACCOUNT_A, ACCOUNT_B, MEMBERS, STATE, VIEW_C
from test_turns import A_ORDERS, B_ORDERS, H, TICK

RESOLVER = "nebula.publication.resolve_turn"
SEEDS = {1: "1a" * 32, 2: "2b" * 32}
WEEK = timedelta(days=7)


def ok(turn):
    return TurnVerification(turn, TurnStatus.CONFORMING)


def off(turn, cause=Divergence.DIFFERENT_RESULT):
    return TurnVerification(turn, TurnStatus.DIVERGENT, cause)


def waiting(turn):
    return TurnVerification(turn, TurnStatus.UNRESOLVED)


def decoded(payload):
    return _checkpoint._decode(_checkpoint._Checkpoint, json.loads(payload))


def encoded(state):
    return json.dumps(state, default=_checkpoint._encode_extra, sort_keys=True, separators=(",", ":"))


def with_turn(state, number, **fields):
    return replace(state, turns=tuple(replace(t, **fields) if t.initial.turn == number else t for t in state.turns))


class CompleteGameTests(unittest.TestCase):
    """Partie `complet/1` : tour 1 publié, tour 2 résolu (émigration, industrie) mais non publié, puis tour 3 ouvert."""

    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        state, reports, cls.bindings = M.make_start(random.Random(11), 11)
        cls.empire = next(p.id for p in state.players if p.role == "empereur")
        home = next(w for w in state.worlds if w.owner == cls.empire)
        cls.home, cls.target = home.id, home.links[0]
        path = cls.folder / "reel.sqlite"
        now = [H - TICK]
        with DurableGame.create(path, cls.bindings, reports, clock=lambda: now[0], mode=Mode.AUTOMATED,
                                first_turn=(state, H)) as game:
            cls.opening = game._read()[2]
            cls.play(game, now, 1, ())
            game.publish(1)
            open_next(game, 1, H + WEEK, "v2")
            cls.opened = game._read()[2]
            cls.play(game, now, 2, (Order("e", cls.empire, Action.EMIGRATE, cls.home, cls.target, 2),
                                    Order("i", cls.empire, Action.BUILD_INDUSTRY, cls.home, None, 1)))
            cls.resolved = game._read()[2]
            game.publish(2)
            open_next(game, 2, H + 2 * WEEK, "v3")
            cls.third = game._read()[2]
        cls.now = now[0]

    @classmethod
    def play(cls, game, now, number, orders):
        account = next(a for a, p in cls.bindings.items() if p == cls.empire)
        assert game.submit(account, number, orders).review.accepted
        now[0] = H + (number - 1) * WEEK
        game.close(number)
        game.prepare_seed(number, SEEDS[number])
        game.resolve(number)

    @contextmanager
    def stored(self, payload):
        """La partie dans un fichier neuf, empreinte refaite : ce que laisserait une réécriture délibérée."""
        with TemporaryDirectory(dir=self.folder) as folder:
            path = Path(folder) / "partie.sqlite"
            DurableGame._install_checkpoint(path, payload, lambda: self.now)
            yield path

    def reopened(self, payload):
        """Verdict de la vérification sur la partie rouverte ; la réouverture n'appelle jamais le moteur."""
        with self.stored(payload) as path:
            with patch(RESOLVER, side_effect=AssertionError("recalcul")) as engine:
                game = DurableGame.reopen(path, clock=lambda: self.now)
                engine.assert_not_called()
            with game:
                return verify_game(game).turns

    def forged_result(self, change):
        state = decoded(self.resolved)
        return encoded(with_turn(state, 2, result=change(state.turns[1].result)))

    def moved_population(self, result):
        start = [p.phase for p in result.phases].index("14")
        return replace(result, phases=tuple(replace(p, worlds=tuple(
            replace(w, population=w.population + 1) if w.id == self.target else w for w in p.worlds))
            if n >= start else p for n, p in enumerate(result.phases)))

    # ------------------------------------------------------------------ vérification

    def test_partie_reelle_conforme(self):
        self.assertEqual(self.reopened(self.opening), (waiting(1),))
        self.assertEqual(self.reopened(self.resolved), (ok(1), ok(2)))  # Tour 2 résolu, non publié.
        self.assertEqual(self.reopened(self.third), (ok(1), ok(2), waiting(3)))
        self.assertEqual(GameVerification((ok(1), off(2), waiting(3))).divergent, (2,))

    def test_lecture_seule(self):
        with self.stored(self.resolved) as path:
            before = path.read_bytes()
            with DurableGame.reopen(path, clock=lambda: self.now) as game:
                accounts = sorted(self.bindings)
                reports = [game.report(a) for a in accounts]
                statements = []
                game._connection.set_trace_callback(statements.append)
                # Une écriture en cours sur une autre connexion ne gêne pas la vérification.
                other = sqlite3.connect(path, isolation_level=None)
                other.execute("BEGIN IMMEDIATE")
                with patch.object(DurableGame, "_apply", side_effect=AssertionError("écriture")):
                    self.assertEqual(verify_game(game).divergent, ())
                other.execute("ROLLBACK")
                other.close()
                game._connection.set_trace_callback(None)
                self.assertEqual([s.split()[0] for s in statements], ["SELECT"])
                self.assertEqual([game.report(a) for a in accounts], reports)  # Le tour 2 reste non publié.
                self.assertEqual(game._read()[0]._publication._progress(2), (True, False))
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual([p.name for p in path.parent.iterdir()], [path.name])

    def test_aucune_lecture_ni_transition_n_appelle_la_verification(self):
        # Le module n'est importé par aucun autre : la reprise, les lectures et le web ne peuvent pas l'atteindre.
        source = Path(_checkpoint.__file__).parent
        self.assertEqual([p.name for p in sorted(source.glob("*.py")) if p.name != "replay_verification.py"
                          and "replay_verification" in p.read_text(encoding="utf-8")], [])
        account = next(iter(self.bindings))
        with self.stored(self.resolved) as path, patch(RESOLVER, side_effect=AssertionError("recalcul")) as engine:
            with DurableGame.reopen(path, clock=lambda: self.now) as game:
                game.resolve(2)
                game.publish(2)
                game.report(account)
                open_next(game, 2, H + 2 * WEEK, "v3")
                game.player_turn(account)
            engine.assert_not_called()
            # Et la vérification, elle, passe par ce même nom : un recalcul caché serait vu par ces tests.
            with DurableGame.reopen(path, clock=lambda: self.now) as game:
                verify_game(game)
            self.assertEqual(engine.call_count, 2)

    def test_contrefacon_acceptee_a_la_reouverture_et_detectee(self):
        self.assertEqual(self.reopened(self.forged_result(self.moved_population)), (ok(1), off(2)))

    def test_ordre_du_resultat_compare(self):
        # Le moteur rend les évènements dans un autre ordre que le résultat stocké : divergence.
        def shuffled(initial, batch, draw):
            result = resolve_turn(initial, batch, draw)
            return replace(result, events=result.events[::-1])

        with self.stored(self.resolved) as path, DurableGame.reopen(path, clock=lambda: self.now) as game:
            with patch(RESOLVER, side_effect=shuffled):
                self.assertEqual(verify_game(game).turns, (off(1), off(2)))

    def test_levee_du_moteur(self):
        def broken(initial, batch, draw):
            if initial.turn == 2:
                raise error
            return resolve_turn(initial, batch, draw)

        with self.stored(self.resolved) as path, DurableGame.reopen(path, clock=lambda: self.now) as game:
            for error in (KeyError(SEEDS[2]), RecursionError(self.target), AssertionError(self.empire),
                          ValueError(self.home), ZeroDivisionError()):
                with self.subTest(type(error).__name__), patch(RESOLVER, side_effect=broken):
                    found = verify_game(game)
                    self.assertEqual(found.turns, (ok(1), off(2, Divergence.ENGINE_REFUSAL)))
                    # Rien que des numéros de tour et un vocabulaire fermé.
                    self.assertEqual(json.dumps([(t.turn, t.status, t.divergence) for t in found.turns]),
                                     '[[1, "conforme", null], [2, "divergent", "levee_du_moteur"]]')

    def test_etat_refuse_a_la_reprise(self):
        # Un état que la reprise refuse n'est pas rejoué : même refus, sans contenu.
        with self.stored(self.resolved) as path, DurableGame.reopen(path, clock=lambda: self.now) as game:
            game._connection.execute("UPDATE nebula_checkpoint SET digest = ?", (_digest("autre"),))
            with patch(RESOLVER) as engine, self.assertRaisesRegex(DurabilityError, "^etat_corrompu$"):
                verify_game(game)
            engine.assert_not_called()

    # ------------------------------------------------------------------ instantané suivant ancré

    def test_instantane_suivant_falsifie(self):
        for number, payload in ((2, self.opened), (3, self.third)):
            state = decoded(payload)
            real = state.turns[number - 1].initial
            self.assertEqual(encoded(state), payload)
            forged = M.snapshot_forgeries(real)
            self.assertEqual(set(forged), {"mp", "vp", "ordre_des_mondes", "vc", "score", "att"})
            forged["ordre_des_flottes"] = replace(real, fleets=real.fleets[::-1])
            forged["ordre_des_joueurs"] = replace(real, players=real.players[::-1])
            for name, fake in forged.items():
                with self.subTest(tour=number, contrefacon=name), patch(RESOLVER) as engine, \
                        self.assertRaisesRegex(DurabilityError, "^etat_corrompu$") as caught:
                    self.reopened(encoded(with_turn(state, number, initial=fake)))
                self.assertEqual(str(caught.exception.__cause__), "instantane_different_du_resultat")
                engine.assert_not_called()

    def test_ouverture_d_un_instantane_non_derive(self):
        with self.stored(self.resolved) as path, DurableGame.reopen(path, clock=lambda: self.now) as game:
            game.publish(2)
            real = next_snapshot(game, 2, "v3")
            before = path.read_bytes()
            for name, fake in M.snapshot_forgeries(real).items():
                with self.subTest(name), self.assertRaisesRegex(TurnFlowError, "^instantane_different_du_resultat$"):
                    game.open(fake, H + 2 * WEEK)
            self.assertEqual(path.read_bytes(), before)
            # La révision et l'échéance restent le choix de l'orchestrateur ; répéter l'ouverture est sans effet.
            game.open(replace(real, revision="autre"), H + 3 * WEEK)
            game.open(replace(real, revision="autre"), H + 3 * WEEK)
            self.assertEqual(verify_game(game).turns, (ok(1), ok(2), waiting(3)))

    def test_resultat_sans_le_score_d_un_joueur(self):
        # La dérivation ne laisse pas passer d'exception brute sur un résultat incomplet.
        with self.stored(self.opened) as path, DurableGame.reopen(path, clock=lambda: self.now) as game:
            app, _, _ = game._read()
            stored, initial = app._publication._resolved[1], app._turns.pop(2).initial
            app._publication._resolved[1] = replace(stored, result=replace(
                stored.result, scores=stored.result.scores[1:]))
            with self.assertRaisesRegex(TurnFlowError, "^instantane_different_du_resultat$"):
                app.open(initial, H + WEEK)
            app._publication._resolved[1] = stored
            app.open(initial, H + WEEK)
            self.assertEqual(initial, following_snapshot(stored.initial, stored.result, "v2"))

    # ------------------------------------------------------------------ ce que ni l'une ni l'autre ne voit

    def test_limites_communes(self):
        # 1. Instantané du premier tour, tant qu'il est ouvert : aucun résultat antérieur auquel le rattacher.
        state = decoded(self.opening)
        fake = M.snapshot_forgeries(state.turns[0].initial)["mp"]
        self.assertEqual(self.reopened(encoded(with_turn(state, 1, initial=fake))), (waiting(1),))
        # Une fois le tour gelé, la référence du lot tient l'instantané : le falsifier seul est refusé.
        with self.assertRaisesRegex(DurabilityError, "etat_corrompu"):
            self.reopened(encoded(with_turn(decoded(self.resolved), 1, initial=fake)))
        # 2. Chaîne entièrement refaite depuis cet instantané, par les transitions ordinaires : conforme.
        with self.stored(encoded(with_turn(state, 1, initial=fake))) as path:
            now = [H - TICK]
            with DurableGame.reopen(path, clock=lambda: now[0]) as game:
                self.play(game, now, 1, ())
                game.publish(1)
                open_next(game, 1, H + WEEK, "v2")
                redone = game._read()[2]
        self.assertNotEqual(redone, self.opened)
        self.assertEqual(self.reopened(redone), (ok(1), waiting(2)))
        # 3. Fichier amputé de ses derniers tours : la partie semble moins avancée, et conforme.
        state = decoded(self.third)
        self.assertEqual(self.reopened(encoded(replace(state, turns=state.turns[:1]))), (ok(1),))
        # 4. Rapport publié : le score lu par un joueur n'est ni recoupé (NBL-D186), ni reprojeté.
        report = state.turns[1].reports[0]
        wrong = replace(report, score=replace(report.score, total=report.score.total + 1))
        reports = (wrong,) + state.turns[1].reports[1:]
        self.assertEqual(self.reopened(encoded(with_turn(state, 2, reports=reports))), (ok(1), ok(2), waiting(3)))


class ConvertedAlliedWorldTests(unittest.TestCase):
    """NBL-D332 : faux refus trouvé par la vérification (graine 1001) ; monde entièrement converti sous un allié."""

    def scene(self, population, loaded):
        """L'Antiquaire charge `loaded` non-convertis de son monde à 2 convertis ; le Missionnaire, qui
        l'a déclaré allié, y est en guerre."""
        bench = R.Bench()
        owner, faith = bench.player("antiquaire"), bench.player("missionnaire")
        state = bench.state0
        home = next(w for w in state.worlds if w.owner == owner)
        ours, theirs = bench.fleet(owner), bench.fleet(faith)
        placed = {ours.id: {"vc": 5, "vt": 10}, theirs.id: {"vc": 5, "vt": 0}}
        state = replace(state, alliance_grants=((faith, owner),), worlds=tuple(
            replace(w, population=population, cap=max(w.cap, population), industries=0, active=0, vi=0, vp=0)
            if w.id == home.id else w
            for w in state.worlds), fleets=tuple(
            replace(f, world=home.id, cargo_mp=0, peaceful=False, **placed[f.id]) if f.id in placed else f
            for f in state.fleets))
        state, reports = R.with_converts(state, bench.reports, home.id, faith, 2)
        game = M.Game(state, reports, bench.bindings)
        real, verdict = bench.cycle(game, {owner: [Order("c", owner, Action.LOAD_POPULATION, ours.id, None, loaded)]})
        return real, verdict, home.id, owner, faith

    @staticmethod
    def owners(result, world):
        labels = [p.phase for p in result.phases]
        at = labels.index("capture")
        return tuple(next(w.owner for w in result.phases[k].worlds if w.id == world) for k in (at - 1, at))

    def test_monde_entierement_converti_repris(self):
        # R02 § VI.4.2 p. 30 et § VII.4 p. 44, NBL-D48 : le monde passe à sa Foi, quelles que soient les flottes.
        real, verdict, world, owner, faith = self.scene(6, 4)
        self.assertEqual(self.owners(real, world), (owner, faith))
        self.assertIn(("capture_conversion", world, faith),
                      {(e.kind, e.subject, e.player) for e in real.events if e.phase == "capture"})
        self.assertIsNone(verdict(real))
        self.assertIs(verdict.verified.status, TurnStatus.CONFORMING)
        # Sans son évènement, le passage à la Foi reste refusé.
        self.assertEqual(verdict(replace(real, events=tuple(
            e for e in real.events if e.kind != "capture_conversion"))), "reprise")

    def test_monde_partiellement_converti_garde(self):
        # NBL-D218 inchangé : un allié déclarant ne prend pas le monde, même sous un évènement inventé.
        real, verdict, world, owner, faith = self.scene(20, 3)
        self.assertEqual(self.owners(real, world), (owner, owner))
        self.assertIsNone(verdict(real))
        start = [p.phase for p in real.phases].index("capture")
        first = next((i for i, e in enumerate(real.events) if e.phase in ("16", "piratage", "17", "mise_au_point")),
                     len(real.events))
        fake = replace(real, events=real.events[:first] + (Event("capture", "capture_conversion", world, faith, owner),)
                       + real.events[first:], phases=tuple(replace(p, worlds=tuple(
                           replace(w, owner=faith) if w.id == world else w for w in p.worlds)) if n >= start else p
                           for n, p in enumerate(real.phases)))
        self.assertFalse(_checkpoint._valid_allied_captures(fake))
        self.assertEqual(verdict(fake), "reprise")


class OtherProfileTests(unittest.TestCase):
    """« Coloniser N » : vérification utilisable, ouverture inchangée."""

    def test_plan_injecte_et_graine(self):
        for seed in (None, "49" * 32):
            with self.subTest(seed=seed), TemporaryDirectory() as folder:
                now = [H - TICK]
                reports = tuple(PublishedReport(k) for k in (VIEW_A, VIEW_B, VIEW_C))
                with DurableGame.create(Path(folder) / "jeu.sqlite", MEMBERS, reports, clock=lambda: now[0],
                                        mode=Mode.AUTOMATED) as game:
                    self.assertEqual(verify_game(game).turns, ())
                    game.open(STATE, H)
                    game.submit(ACCOUNT_A, STATE.turn, A_ORDERS)
                    game.submit(ACCOUNT_B, STATE.turn, B_ORDERS)
                    now[0] = H
                    game.close(STATE.turn)
                    self.assertEqual(verify_game(game).turns, (waiting(STATE.turn),))  # Gelé, sans aléa ni résultat.
                    if seed is None:
                        game.prepare_draws(STATE.turn, PLAN)
                    else:
                        game.prepare_seed(STATE.turn, seed)
                    game.resolve(STATE.turn)
                    self.assertEqual(verify_game(game).turns, (ok(STATE.turn),))
                    game.publish(STATE.turn)
                    # NBL-D330 : hors de `complet/1`, un instantané non dérivé reste admis, comme avant.
                    following = next_snapshot(game, STATE.turn, "suite")
                    world = following.worlds[0]
                    game.open(replace(following, worlds=(replace(world, mp=world.mp + 5),) + following.worlds[1:]),
                              H + WEEK)
                    self.assertEqual(verify_game(game).turns, (ok(STATE.turn), waiting(STATE.turn + 1)))


if __name__ == "__main__":
    unittest.main()
