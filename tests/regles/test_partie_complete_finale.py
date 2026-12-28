"""Lot S1-d : finale de `complet/1` (PC9, NBL-D302 à NBL-D305, `docs/archives/partie-complete.md` § 5.8.8).

R02 § VIII p. 48 (vainqueur au plus grand score à la fin du dernier tour), § III.6 p. 13 (bonus de fin de partie des
tomes et des catégories recherchées), § VI.3 pp. 28–29 (musées et familles de l'Antiquaire), référence A11 (ex æquo).

- tour terminal résolu pour les sept classes ; bonus finaux des trésors, des musées et des familles, au dernier tour
  seulement, et aucun autre bonus pour aucune classe ;
- classement avec ex æquo, lisible seulement après la publication du dernier tour, résultat propre uniquement ;
- point de reprise de la finale exact ; contrefaçons du classement, des bonus, des motifs et des registres du
  Missionnaire (compteurs du Jihad), du Robotron et de l'Explorateur (PE, mises en valeur) refusées ;
- échantillon du générateur (`partie_complete_mesure.py --jusqu-a-la-finale`) et format moyen.
"""
from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.partie import checkpoint
from nebula.partie.durable import DurableGame
from nebula.partie.next_turn import next_snapshot
from nebula.partie.notices import NoticeKey, NoticeLedger, NoticeState
from nebula.partie.publication import OwnArchive, PlayerAccessDenied
from nebula.partie.replay_verification import TurnStatus, _verify_turn
from nebula.partie.runner import Progress, ScheduledOpening, run_due, run_scheduled_cycle
from nebula.partie.turns import Mode, TurnFlowError
from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.state_checks import _check_snapshot
from nebula.regles.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from nebula.regles.treasure_scores import SpecialTreasure
from tests.aides import partie_complete_mesure as M, robotron_mi_partie as rm
from tests.aides.parties import avec
from tests.partie.test_turns import H, TICK


BONUS = ("bonus_final_musees", "bonus_final_familles", "bonus_final_tomes", "bonus_final_collections")
# Douze trésors sur le monde de l'Antiquaire : un musée, et une famille de cinq « céleste ». Aucun n'est recherché.
MUSEUM = (("coupe", "céleste"), ("sceptre", "céleste"), ("masque", "céleste"), ("anneau", "céleste"),
          ("livre", "céleste"), ("lampe", "obscur"), ("miroir", "fragile"), ("coupe", "géant"), ("sceptre", "oublié"),
          ("masque", "obscur"), ("anneau", "fragile"), ("livre", "géant"))


def first(state, role):
    return next(p.id for p in sorted(state.players, key=lambda p: p.id) if p.role == role)


def inventory(state, homes):
    """Musée et famille chez un Antiquaire, seule croix du catalogue chez un Missionnaire, trois tomes chez un
    Empereur ; un diamant sur un monde neutre (à personne)."""
    world = TreasureLocation.WORLD
    out = [OrdinaryTreasure(f"t{i:02d}", world, homes[first(state, "antiquaire")], noun, adjective)
           for i, (noun, adjective) in enumerate(MUSEUM)]
    out.append(OrdinaryTreasure("t50", world, homes[first(state, "missionnaire")], "croix", "royal"))
    out += [SpecialTreasurePiece(f"u{i}", world, homes[first(state, "empereur")], SpecialTreasure.TOME)
            for i in range(3)]
    neutral = next(w.id for w in state.worlds if w.owner is None and w.kind == "ordinaire")
    out.append(SpecialTreasurePiece("v0", world, neutral, SpecialTreasure.SMALL_DIAMOND))
    return tuple(sorted(out, key=lambda t: t.id))


def start(final_turn, seed=5):
    return M.make_start(random.Random(seed), seed, final_turn=final_turn, treasures=inventory)


def motives(result, player):
    return dict(next(s for s in result.scores if s.player == player).motives)


class FinaleMoteurTests(unittest.TestCase):
    """Tour terminal et bonus finaux (NBL-D302, NBL-D303)."""

    @classmethod
    def setUpClass(cls):
        cls.state, _, _ = start(1)
        cls.result, error = M.run(cls.state, (), 1)
        assert error is None, error
        cls.before, _, _ = start(2)
        cls.ordinary, error = M.run(cls.before, (), 1)
        assert error is None, error

    def test_tour_terminal_des_sept_classes(self):
        self.assertTrue(True)
        self.assertEqual({p.role for p in self.state.players}, set(M.CLASSES))
        self.assertEqual((self.state.turn, self.state.final_turn), (1, 1))
        self.assertEqual({s.player for s in self.result.scores}, {p.id for p in self.state.players})
        # Chaque classe garde ses motifs du tour : l'oracle de points et celui des trésors ne trouvent aucun écart.
        self.assertEqual(M.oracle_points(self.state, self.result), {})
        self.assertEqual(M.oracle_treasures(self.state, self.result), {})

    def test_bonus_finaux_des_tresors_des_musees_et_des_familles(self):
        antiquarian = motives(self.result, first(self.state, "antiquaire"))
        # § VI.3 p. 28 : 100 par tour et 1 000 en fin de partie par musée ; § VI.3.1 p. 29 : famille de 5, 10 et 100.
        self.assertEqual({k: v for k, v in antiquarian.items() if "tresors" in k or "bonus" in k},
                         {"tresors_ordinaires": 12 * 15, "tresors_musees": 100, "tresors_familles": 10,
                          "bonus_final_musees": 1000, "bonus_final_familles": 100})
        # § III.6 p. 13 : toutes les croix (la seule du catalogue) : 500 hors Antiquaire ; trois tomes : 500.
        missionary = motives(self.result, first(self.state, "missionnaire"))
        self.assertEqual((missionary["tresors_ordinaires"], missionary["bonus_final_collections"]), (5, 500))
        emperor = motives(self.result, first(self.state, "empereur"))
        self.assertEqual(emperor["bonus_final_tomes"], 500)
        self.assertNotIn("tresors_speciaux", emperor)  # Un tome vaut 0 hors Antiquaire.

    def test_aucun_autre_bonus(self):
        holders = {first(self.state, role) for role in ("antiquaire", "missionnaire", "empereur")}
        for score in self.result.scores:
            names = {name for name, _ in score.motives}
            self.assertLessEqual({n for n in names if n.startswith("bonus")}, set(BONUS))
            if score.player not in holders:
                self.assertFalse(names & set(BONUS), score)
        # Même tour hors du dernier : aucun bonus, et le reste du score est identique pour les sept classes.
        for last, plain in zip(self.result.scores, self.ordinary.scores):
            self.assertFalse({name for name, _ in plain.motives} & set(BONUS))
            self.assertEqual(tuple(m for m in last.motives if m[0] not in BONUS), plain.motives)
            self.assertEqual(last.total - plain.total, sum(v for k, v in last.motives if k in BONUS))

    def test_aucun_tour_apres_le_dernier(self):
        beyond = M.nxt(self.state, self.result)
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            _check_snapshot(beyond)
        self.assertIsNone(M.chain(self.state, (), 1))  # Les tours sans ordre s'arrêtent au dernier.

    def test_rejeu_de_la_finale(self):
        again, error = M.run(self.state, (), 1)
        self.assertIsNone(error)
        self.assertEqual(again, self.result)


class FinalePublicationTests(unittest.TestCase):
    """Classement, publication et visibilité (PC9, A11, NBL-D302)."""

    def setUp(self):
        state, reports, bindings = start(1)
        dry, error = M.run(state, (), 100)
        self.assertIsNone(error)
        deltas = {s.player: s.delta for s in dry.scores}
        self.leader = first(state, "antiquaire")
        self.twin = first(state, "robotron")
        # Ex æquo en tête : le Robotron part avec l'écart qui le sépare de l'Antiquaire et de ses bonus.
        gap = deltas[self.leader] - deltas[self.twin]
        self.assertGreater(gap, 0)
        state = avec(state, players=tuple(replace(p, score=gap) if p.id == self.twin else p
                                             for p in state.players))
        self.top = deltas[self.leader]
        self.game = M.Game(state, reports, bindings)
        self.players = [p.id for p in state.players]

    def archive(self, player):
        return self.game.app.own_archive("c-" + player)

    def close_and_resolve(self):
        g = self.game
        g.now[0] = g.deadline
        batch = g.app.close(1)
        g.app.resolve(1, rm.seeded_draws(100))
        return batch

    def test_rien_avant_la_publication_du_dernier_tour(self):
        self.assertTrue(all(self.archive(p) is None for p in self.players))
        self.close_and_resolve()
        # Résolu, non publié : ni archive, ni rapport final (résolution, publication et lecture séparées).
        self.assertTrue(all(self.archive(p) is None for p in self.players))
        with self.assertRaises(PlayerAccessDenied):
            self.game.app.report("c-" + self.leader, 1)
        self.game.app.publish(1)
        self.game.app.publish(1)  # Reprise de la publication : sans doublon.
        self.assertEqual(self.game.app.report("c-" + self.leader, 1).knowledge.turn, 1)
        self.assertEqual(self.archive(self.leader).turn, 1)

    def test_classement_avec_ex_aequo(self):
        self.close_and_resolve()
        self.game.app.publish(1)
        result = self.game.app._publication._resolved[1].result
        totals = {s.player: s.total for s in result.scores}
        self.assertEqual(totals[self.leader], totals[self.twin])
        self.assertEqual(totals[self.leader], max(totals.values()))
        self.assertEqual(self.archive(self.leader), OwnArchive(1, self.leader, 1, self.top, True, (1, 0)))
        self.assertEqual(self.archive(self.twin), OwnArchive(1, self.twin, 1, self.top, True, (1, 0)))
        places = sorted(self.archive(p).position for p in self.players)
        self.assertEqual(places[:3], [1, 1, 3])  # Deux premiers ex æquo : la place suivante est la troisième.
        for p in self.players:
            archive = self.archive(p)
            self.assertEqual(archive.position, 1 + sum(v > totals[p] for v in totals.values()))
            self.assertEqual(archive.tied, sum(v == totals[p] for v in totals.values()) > 1)
            self.assertEqual(archive.total, totals[p])

    def test_visibilite_et_fin_de_partie(self):
        self.close_and_resolve()
        self.game.app.publish(1)
        app = self.game.app
        result = app._publication._resolved[1].result
        # Résultat propre seulement : ni total, ni place, ni bonus d'autrui.
        self.assertEqual(set(asdict(self.archive(self.twin))),
                         {"turn", "player", "position", "total", "tied", "report_turns"})
        own = dict(app.report("c-" + self.leader, 1).score.motives)
        self.assertEqual((own["bonus_final_musees"], own["bonus_final_familles"]), (1000, 100))
        self.assertNotIn("bonus_final", repr(asdict(app.report("c-" + self.twin, 1))))
        with self.assertRaises(PlayerAccessDenied):
            app.own_archive(self.leader)  # Un pseudonyme n'est pas un compte.
        # Partie finie : aucun tour suivant, aucun dépôt, aucun échange.
        with self.assertRaisesRegex(TurnFlowError, "partie_terminee"):
            app.open(M.nxt(self.game.state, result), self.game.deadline + timedelta(days=7))
        with self.assertRaises(PlayerAccessDenied):
            app.authorize_exchange("c-" + self.leader, (self.twin,))

    def test_reprise_de_la_finale(self):
        batch = self.close_and_resolve()
        self.game.app.publish(1)
        result = self.game.app._publication._resolved[1].result
        plans = {1: checkpoint.DrawPlan(batch.reference, checkpoint.DRAW_VERSION, tuple(
            checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))}
        payload = checkpoint.capture(self.game.app, plans)
        app, restored = checkpoint.restore(payload, lambda: self.game.deadline)
        self.assertEqual(checkpoint.capture(app, restored), payload)
        for p in self.players:
            self.assertEqual(app.own_archive("c-" + p), self.archive(p))
        with self.assertRaisesRegex(TurnFlowError, "partie_terminee"):
            app.open(M.nxt(self.game.state, result), self.game.deadline + timedelta(days=7))


class FinaleDurableTests(unittest.TestCase):
    """Résolution, publication et avis séparés ; reprise SQLite de la partie finie (nebula-exploitation)."""

    def test_cycle_planifie_du_dernier_tour(self):
        state, reports, bindings = start(1)
        accounts = sorted(bindings)
        now = [H - TICK]
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "finale.sqlite"
        opening = ScheduledOpening(H + timedelta(days=7), "v2")
        with DurableGame.create(path, bindings, reports, clock=lambda: now[0], mode=Mode.AUTOMATED,
                                first_turn=(state, H)) as game, NoticeLedger(path.with_name("avis.sqlite")) as ledger:
            now[0] = H
            game.close(1)
            game.prepare_seed(1, "15" * 32)
            game.resolve(1)
            # Résolu, non publié : aucune fin lisible, aucun avis.
            self.assertTrue(all(game.own_archive(a) is None for a in accounts))
            key = NoticeKey(state.game, 1, bindings[accounts[0]], "rapport_publie")
            self.assertIsNone(ledger.state(key))
            self.assertEqual(run_due(game, 1), Progress.PUBLISHED)
            # Publié : l'archive existe, mais la publication ne prépare aucun avis.
            archives = {a: game.own_archive(a) for a in accounts}
            self.assertTrue(all(v is not None and v.turn == 1 for v in archives.values()))
            self.assertIsNone(ledger.state(key))
            cycle = run_scheduled_cycle(game, ledger, 1, opening)
            self.assertEqual((cycle.progress, cycle.notices_prepared, cycle.next_turn, cycle.opened),
                             (Progress.PUBLISHED, len(accounts), None, False))
            self.assertIs(ledger.state(key), NoticeState.PENDING)
            again = run_scheduled_cycle(game, ledger, 1, opening)
            self.assertEqual((again.notices_prepared, again.next_turn, again.opened), (0, None, False))
            with self.assertRaisesRegex(TurnFlowError, "tour_final_hors_tranche"):
                next_snapshot(game, 1, "v2")
        with DurableGame.reopen(path, clock=lambda: now[0]) as game, \
                patch("nebula.partie.publication.resolve_turn", side_effect=AssertionError("recalcul")):
            self.assertEqual(run_due(game, 1), Progress.PUBLISHED)
            self.assertEqual({a: game.own_archive(a) for a in accounts}, archives)
            self.assertIsNone(game.player_turn(accounts[0]))


class FinaleContrefaconsTests(unittest.TestCase):
    """Contrefaçons du classement, des bonus et des registres des nouvelles classes (NBL-D304)."""

    def forge(self, final_turn):
        """Rend {contrefaçon: refusée à la reprise ou trouvée par le rejeu ?} pour le tour 1 d'une partie dont le dernier tour est `final_turn`."""
        state, reports, bindings = start(final_turn)
        g = M.Game(state, reports, bindings)
        explorer = first(state, "explorateur")
        fleet = next(f for f in g.report(explorer).knowledge.own_fleets if getattr(f, "vc", 0))
        g.deposit(explorer, (M.Order("meva", explorer, M.Action.MEVA, fleet.id, "P", 1),))
        g.now[0] = g.deadline
        batch = g.app.close(1)
        closed = checkpoint.capture(g.app, {})
        g.app.resolve(1, rm.seeded_draws(100))
        result = g.app._publication._resolved[1].result
        plan = checkpoint.DrawPlan(batch.reference, checkpoint.DRAW_VERSION, tuple(
            checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        verdicts = {}
        for name, fake in sorted(M.final_forgeries(result).items()):
            app, plans = checkpoint.restore(closed, lambda: g.deadline)
            app.resolve(1, rm.seeded_draws(100))
            stored = app._publication._resolved[1]
            app._publication._resolved[1] = replace(stored, result=fake)
            try:
                app.publish(1)
                app, plans = checkpoint.restore(checkpoint.capture(app, {**plans, 1: plan}), lambda: g.deadline)
            except Exception:
                verdicts[name] = True
            else:
                verdicts[name] = _verify_turn(app, plans, 1).status is TurnStatus.DIVERGENT
        # Témoin : le résultat réel, publié de la même façon, est repris.
        g.app.publish(1)
        app, plans = checkpoint.restore(checkpoint.capture(g.app, {1: plan}), lambda: g.deadline)
        self.assertIs(_verify_turn(app, plans, 1).status, TurnStatus.CONFORMING)
        return verdicts

    def test_finale(self):
        verdicts = self.forge(1)
        for family in ("classement", "classement_decale", "motif_inconnu", "motif_double",
                       "motif+:bonus_final_musees", "motif-:bonus_final_musees", "motif+:bonus_final_familles",
                       "motif-:bonus_final_tomes", "motif-:bonus_final_collections", "motif+:tresors_ordinaires",
                       "motif-:tresors_musees", "motif-:tresors_familles", "motif-:mondes_robotises",
                       "motif+:mondes_robotises", "motif-:flottes_possedees", "motif-:mondes_possedes",
                       "motif+:mises_en_valeur", "motif-:mises_en_valeur", "motif+:potentiel_exploration",
                       "jihad_possession", "jihad_premier", "explorateur_pe", "explorateur_localisation"):
            self.assertIn(family, verdicts)
        self.assertEqual([name for name, found in verdicts.items() if not found], [])


class GenerateurFinaleTests(unittest.TestCase):
    """Échantillon de `partie_complete_mesure.py --jusqu-a-la-finale` et format moyen."""

    def test_partie_jusqu_a_la_finale(self):
        M.FINALE.clear()
        M.ORACLE.clear()
        saved, M.RESTORE = M.RESTORE, M.Counter()
        try:
            out = M.play(41, 1, 2, 1, finale=True)
            restores = dict(M.RESTORE)
        finally:
            M.RESTORE = saved
        stats, finale = out["stats"], dict(M.FINALE)
        self.assertEqual((stats["parties"], stats["parties_completes"]), (1, 1))
        self.assertEqual(stats["rejeu_identique"], 3)
        self.assertEqual(restores, {"reprise_ok": 3})
        self.assertEqual(finale["finales"], 1)
        self.assertEqual(finale["classement_ok"], stats["joueurs"])
        self.assertEqual(finale["reprise_finale_identique"], 1)
        self.assertEqual((finale["ouverture_apres_la_fin_refusee"], finale["instantane_apres_la_fin_refuse"]), (1, 1))
        for counter in (stats, finale, M.ORACLE):
            self.assertEqual([k for k in counter if k.split(":")[0].isupper()], [])

    def test_format_moyen(self):
        state, reports, _ = M.make_start(random.Random(3), 3, fmt="moyen", final_turn=8, treasures="mondes")
        self.assertTrue(12 <= len(state.players) <= 16)
        self.assertTrue(150 <= len(state.worlds) <= 300)
        self.assertEqual({p.role for p in state.players}, set(M.CLASSES))
        self.assertEqual((state.final_turn, len(reports)), (8, len(state.players)))
        self.assertTrue(state.treasures)
        with self.assertRaises((InvalidTurn, UnsupportedScenario)):
            _check_snapshot(replace(state, turn=9))


if __name__ == "__main__":
    unittest.main()
