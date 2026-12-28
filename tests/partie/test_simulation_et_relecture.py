"""Simulation du tour suivant, relecture avec ordres et combats, cartes réunies ; sur une partie fictive jouée
(NBL-D425 à NBL-D427)."""

from collections import Counter
from dataclasses import replace
from html import escape, unescape
import re
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from nebula.creation.launch import treasure_catalogue
from nebula.ecrans.forecast_html import doubts_part, orders_part
from nebula.ecrans.replay import replay_body, turn_events
from nebula.ecrans.team import merge
from nebula.partie.annexes import PlayerNote
from nebula.partie.forecast import HORIZON, forecast
from nebula.partie.knowledge import published_links
from nebula.partie.known_fleets import DetailedFleet, TotalFleet
from nebula.partie.known_treasures import project_own_treasures, treasure_piece
from nebula.partie.known_worlds import BlackHoleIntel, WorldIntel
from nebula.partie.own_fiche import own_fiche
from nebula.partie.player_report import JihadIntel
from nebula.regles.jihad_turn import Jihad
from nebula.regles.orders import Action, Order, RouteOrder
from nebula.regles.state import World
from nebula.regles.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from tests.aides import partie_complete_mesure as measure, parties_entieres_mesure as whole
from tests.aides.parties import avec, rapport

TURNS = 12


class PlayedGame(unittest.TestCase):
    """Une partie `complet/1` entière, aux ordres tirés au sort, rejouée à l'identique à chaque lancement."""

    SEED = 1

    @classmethod
    def setUpClass(cls):
        games, advance = [], measure.Game.advance

        def kept(game, seed):
            if game not in games:
                games.append(game)
            return advance(game, seed)
        with patch.object(measure.Game, "advance", kept):
            stats, _, _ = whole.play(cls.SEED, 1, "petit", "mondes", TURNS)
        assert stats["completes"] == 1
        cls.app, = (game.app for game in games)
        cls.resolved = cls.app._publication._resolved

    def cases(self):
        """(tour, joueur, rapport, fiche, ordres envoyés, résultat réel)"""
        for turn, kept in sorted(self.resolved.items()):
            for player in kept.initial.players:
                sent = self.app._turns[turn].submissions.get(player.id)
                yield (turn, player.id, self.app.report(f"c-{player.id}", turn - 1), kept.initial.profile, own_fiche(kept.initial, player.id),
                       sent.orders if sent else (), kept.result)


class FriendlyPassageTests(PlayedGame):
    SEED = 14  # Des mondes protégés y sont vus à deux sauts d'une flotte.

    def test_les_protections_d_un_ami_laissent_passer(self):
        """Un trajet par un monde protégé : embuscade d'un inconnu, passage libre chez qui est noté sûr ou déclaré allié."""
        tried = 0
        for turn, player, report, profile, fiche, _, _ in self.cases():
            view = report.knowledge
            worlds, links = {w.id: w for w in view.worlds}, published_links(view.worlds)
            for fleet, step in ((f, s) for f in view.own_fleets if f.vc + f.vt and fiche.player.dep > 1 for s in links.get(f.world, ())):
                seen = worlds[step].details
                after = next((n for n in links[step] if n != fleet.world and worlds[n].details is not None), None)
                if (seen is None or seen.owner in (None, player) or not seen.vi + seen.vp or after is None
                        or any(f.world in (fleet.world, step, after) for f in report.foreign_fleets)):
                    continue
                order = (RouteOrder("essai", player, Action.ROUTE, fleet.id, None, None, (step, after)),)

                def ambushed(fiche, trust):
                    found = forecast(report, profile, fiche, order, {seen.owner: PlayerNote(trust=trust)})
                    return any(f.kind == "embuscade" for f in found.account.facts)
                allied = replace(fiche, alliances=tuple(sorted({*fiche.alliances, seen.owner})))
                self.assertEqual([ambushed(fiche, "inconnu"), ambushed(fiche, "allie"), ambushed(fiche, "fiable"), ambushed(allied, "inconnu")],
                                 [seen.owner not in fiche.alliances, False, False, False], (turn, fleet.id, step))
                tried += 1
        self.assertGreater(tried, 0)


class ForecastTests(PlayedGame):
    def test_proche_du_tour_reel(self):
        """Mesuré : ordres au même sort 99,9 %, populations justes à l'unité 80 %. Le reste vient des autres joueurs et des tirages."""
        count = Counter()
        for turn, player, report, profile, fiche, orders, real in self.cases():
            found = forecast(report, profile, fiche, orders, {})
            self.assertEqual((found.report.knowledge.turn, found.report.knowledge.player), (turn, player))
            self.assertEqual(len(found.account.orders) + len(found.skipped), len(orders))
            happened = {o.id: o.applied for o in real.outcomes if o.player == player}
            for item in found.account.orders:
                count["ordres"] += 1
                count["même sort"] += happened[f"{len(player)}:{player}{item.order.id}"] == item.applied
            mine = {w.id: w.population for w in real.final.worlds if w.owner == player}
            for track in found.populations:
                self.assertEqual(len(track.steps), HORIZON + 1)
                if track.world in mine and track.steps[1] is not None:
                    count["mondes"] += 1
                    count["justes"] += abs(track.steps[1][0] - mine[track.world]) <= 1
        self.assertGreater(count["ordres"], 200)
        self.assertGreater(count["même sort"] / count["ordres"], .98)
        self.assertGreater(count["justes"] / count["mondes"], .85)

    def test_toujours_la_meme_et_sans_effet_sur_la_partie(self):
        turn, player, report, profile, fiche, orders, _ = list(self.cases())[-3]
        before = self.app.report(f"c-{player}", turn - 1)
        self.assertEqual(forecast(report, profile, fiche, orders, {}), forecast(report, profile, fiche, orders, {}))
        self.assertEqual(self.app.report(f"c-{player}", turn - 1), before)

    def test_les_tresors_connus_rapportent_leurs_points(self):
        """Les points de trésors simulés sont les vrais, sauf quand le joueur prend un monde dont les trésors lui étaient cachés."""
        scored = hidden = 0
        for turn, player, report, profile, fiche, orders, real in self.cases():
            found = forecast(report, profile, fiche, orders, {})
            points, true = (sum(value for label, value in motives if label.startswith("tresors_")) for motives in (
                found.report.score.motives, next(s.motives for s in real.scores if s.player == player)))
            foreseen, after = found.report.own_treasures, self.app.report(f"c-{player}", turn).own_treasures
            if foreseen == after:
                self.assertEqual(points, true, (turn, player))
                scored += bool(true)
            else:
                taken = set(after) - set(foreseen)
                self.assertEqual(set(foreseen) - set(after), set())
                self.assertFalse({t.world for t in taken} & {w.id for w in report.knowledge.worlds if w.details is not None
                                                             and w.details.owner == player and w.seen_turn == turn - 1})
                hidden += 1
        self.assertGreater(scored, 20)
        self.assertGreater(hidden, 0)

    def test_un_monde_corrompu_le_reste_dans_la_simulation(self):
        """Le rapport dit au Missionnaire quels mondes sa cible a corrompus : le tour simulé ne l'oublie pas (NBL-D511)."""
        turn, player, report, profile, fiche, _, real = next(
            case for case in self.cases() if case[4].player.role == "missionnaire" and case[0] > 1)
        target = next(p.id for p in real.players if p.id != player)
        own = next(w.id for w in report.knowledge.worlds if w.details is not None and w.details.owner == player)
        fiche = replace(fiche, jihad=Jihad(player, target, 1))
        for corrupted in ((), (own,)):
            told = replace(report, jihad=JihadIntel(target, 1, 6, corrupted))
            found = forecast(told, profile, fiche, (), {}).report.jihad
            self.assertEqual((found.target, own in found.corrupted), (target, bool(corrupted)))

    def test_ordres_de_tresor(self):
        """Charger puis décharger ; vers un autre joueur, seulement si sa classe est notée."""
        tried = keepers = 0
        for turn, player, report, profile, fiche, _, _ in self.cases():
            # Un monde qui se dépeuple avant le chargement perd son propriétaire, donc ses trésors : le moteur refuse alors l'ordre.
            alone = forecast(report, profile, fiche, (), {})
            kept = {track.world for track in alone.populations if track.steps[1] is not None and track.steps[2] is not None}
            orbits = {f.world: f.id for f in report.knowledge.own_fleets}
            piece = next((t for t in report.own_treasures if t.location is TreasureLocation.WORLD and t.world in kept & orbits.keys()), None)
            if piece is None:
                continue
            load = (Order("t", player, Action.LOAD_TREASURE, piece.id, orbits[piece.world]),)
            found = forecast(report, profile, fiche, load, {})
            self.assertEqual([o.applied for o in found.account.orders], [True])
            self.assertEqual([t.holder for t in found.report.own_treasures if t.id == piece.id], [orbits[piece.world]])
            found = forecast(found.report, profile, fiche, (Order("t", player, Action.UNLOAD_TREASURE, piece.id),), {})
            self.assertEqual([o.applied for o in found.account.orders], [True])
            self.assertEqual([t.holder for t in found.report.own_treasures if t.id == piece.id], [piece.world])
            # Une flotte étrangère supposée en orbite : la partie tirée au sort n'en offre pas toujours.
            guest = DetailedFleet("998", "Voisin", piece.world, 1, 0)
            visited = replace(report, foreign_fleets=(*report.foreign_fleets, guest))
            gift = (Order("t", player, Action.LOAD_TREASURE, piece.id, guest.id),)
            found = forecast(visited, profile, fiche, gift, {})
            # Il donne à qui il veut, le receveur ne change rien (NBL-D450).
            generous = fiche.player.role == "antiquaire"
            if generous:
                self.assertEqual([o.applied for o in found.account.orders], [True])
            else:
                self.assertEqual(found.skipped, gift)
                desk = SimpleNamespace(view=visited.knowledge, report=visited, draft=SimpleNamespace(orders=gift))
                self.assertIn("Pas simulés (1)</h3>", orders_part(desk, found))
                self.assertIn(escape(piece.label), orders_part(desk, found))
            for role in ("antiquaire", "pirate", "empereur"):
                given = generous or role == "antiquaire"
                found = forecast(visited, profile, fiche, gift, {"Voisin": PlayerNote(role=role, trust="allie")})
                self.assertEqual([o.applied for o in found.account.orders], [given])
                # Un Pirate en guerre à ce monde reprend la flotte invitée, donc la pièce qu'il vient de donner.
                retaken = any(f.kind == "piratage_flotte" and f.subject == guest.id for f in found.account.facts)
                self.assertEqual(piece.id not in {t.id for t in found.report.own_treasures}, given and not retaken)
            # D'une de ses flottes, un Antiquaire donne à qui il veut, sauf s'il décharge aussi la pièce ce tour.
            aboard = forecast(report, profile, fiche, load, {}).report
            aboard = replace(aboard, foreign_fleets=(*aboard.foreign_fleets, guest))
            both = (*gift, Order("u", player, Action.UNLOAD_TREASURE, piece.id))
            if fiche.player.role == "antiquaire":
                self.assertEqual([o.applied for o in forecast(aboard, profile, fiche, gift, {}).account.orders], [True])
                self.assertEqual(forecast(aboard, profile, fiche, both, {}).skipped, gift)
                keepers += 1
            else:
                self.assertEqual(forecast(aboard, profile, fiche, gift, {}).skipped, gift)
            tried += 1
        self.assertGreater(tried, 5)
        self.assertGreater(keepers, 0)

    def test_une_flotte_visee_n_est_pas_un_monde(self):
        """Une flotte peut porter le numéro d'un monde jamais observé."""
        world = "77"
        orders = tuple(SimpleNamespace(order=Order("o", "J1", action, "5", world)) for action in (
            Action.LOAD_TREASURE, Action.FIRE, Action.TRANSFER_VC, Action.MOVE))
        desk = SimpleNamespace(link=lambda **where: "/carte")
        for item in orders:
            found = SimpleNamespace(report=SimpleNamespace(knowledge=SimpleNamespace(own_fleets=())), unseen={world}, dated={},
                                    account=SimpleNamespace(facts=(), orders=(item,)))
            self.assertEqual("Monde 77" in doubts_part(desk, found), item.order.action is Action.MOVE)

    def test_le_nom_publie_designe_la_piece(self):
        world = World("1", (), (0, 0), "J1", 1, 1, 0, 0, 0, 0)
        for players in (7, 24):
            pieces = tuple(sorted((OrdinaryTreasure(s.id, TreasureLocation.WORLD, "1", s.noun, s.adjective) if hasattr(s, "noun")
                                   else SpecialTreasurePiece(s.id, TreasureLocation.WORLD, "1", s.kind) for s in treasure_catalogue(players)),
                                  key=lambda piece: piece.id))
            own, _ = project_own_treasures(SimpleNamespace(id="J1", role="empereur"), (world,), (), pieces)
            self.assertEqual(tuple(map(treasure_piece, own)), pieces)
        self.assertIsNone(treasure_piece(replace(own[0], label="Inconnu")))

    def test_un_ordre_bloque_n_est_pas_joue(self):
        case = next(c for c in self.cases() if c[5])
        _, _, report, profile, fiche, orders, _ = case
        found = forecast(report, profile, fiche, orders, {}, blocked=frozenset({orders[0].id}))
        self.assertIn(orders[0], found.skipped)
        self.assertNotIn(orders[0].id, {item.order.id for item in found.account.orders})


class ReplayTests(PlayedGame):
    def test_ordres_trajets_et_combats_de_tous(self):
        account, seen = f"c-{self.resolved[1].initial.players[0].id}", Counter()
        for turn in range(1, TURNS + 1):
            frame = self.app.replay(account, turn)
            real = self.resolved[turn]
            places = {f.id: f.world for f in real.result.final.fleets}
            self.assertEqual(frame.origins, tuple((f.id, f.world, f.owner) for f in real.initial.fleets))
            sender = {f.id: f.owner for f in real.initial.fleets}
            for text in re.findall(r'class="trajet"><title>([^<]*)</title>', replay_body("/partie/1", frame)):
                who, _, fleets = unescape(text).partition(" : ")
                self.assertEqual({sender[f] for f in fleets.rpartition("(")[2].rstrip(")").split(", ")}, {who})
            for fleet, path in frame.paths:
                self.assertEqual(path[-1], places[fleet])
            self.assertEqual({player for player, _, _ in frame.orders}, set(self.app._turns[turn].submissions))
            for player, sent, _ in frame.orders:
                self.assertEqual(len(sent.orders), len(self.app._turns[turn].submissions[player].orders))
            text = unescape(re.sub(r"<[^>]+>", " ", replay_body("/partie/1", frame)))
            self.assertNotRegex(text, r"(?i)\b(vous|votre|vos|inconnue)\b")  # Tous les joueurs lisent la même page.
            for world, rows in turn_events(frame).items():
                self.assertTrue(all(rows), world)
            seen.update(fait=len(turn_events(frame)), trajet=len(frame.paths), ordre=sum(len(a.orders) for _, a, _ in frame.orders))
        self.assertTrue(all(seen[key] > 5 for key in ("fait", "trajet", "ordre")), seen)

    def test_depart_sans_ordres(self):
        frame = self.app.replay(f"c-{self.resolved[1].initial.players[0].id}", 0)
        self.assertEqual((frame.facts, frame.paths, frame.orders), ((), (), ()))
        self.assertNotIn("Ordres du tour", replay_body("/partie/1", frame))


class TeamTests(PlayedGame):
    def setUp(self):
        last = self.resolved[TURNS]
        self.reports = [self.app.report(f"c-{p.id}", TURNS - 1) for p in last.initial.players]

    def test_le_plus_recent_l_emporte(self):
        mine, other = self.reports[:2]
        team = merge(mine, (other,))
        mine_by, other_by = ({w.id: w for w in r.knowledge.worlds} for r in (mine, other))
        self.assertEqual({w.id for w in team.view.worlds}, mine_by.keys() | other_by.keys())
        for world in team.view.worlds:
            turns = [s[world.id].seen_turn for s in (mine_by, other_by) if world.id in s and s[world.id].seen_turn is not None]
            self.assertEqual(world.seen_turn, max(turns, default=None))
            self.assertEqual({p for p, _ in team.seen[world.id]}, {r.knowledge.player for r, s in ((mine, mine_by), (other, other_by)) if world.id in s})
        self.assertEqual(team.view.own_fleets, mine.knowledge.own_fleets)
        self.assertFalse({f.id for f in team.foreign_fleets} & {f.id for f in mine.knowledge.own_fleets})
        theirs = {f.id: f for f in team.foreign_fleets if f.owner == other.knowledge.player}
        for fleet in other.knowledge.own_fleets:
            self.assertEqual((theirs[fleet.id].world, theirs[fleet.id].vc, theirs[fleet.id].vt), (fleet.world, fleet.vc, fleet.vt))
            self.assertIsInstance(theirs[fleet.id], DetailedFleet)  # Sans cargaison ni attitude.

    def test_la_classe_d_un_equipier_ne_sort_pas(self):
        for mine in self.reports:
            others = tuple(r for r in self.reports if r is not mine)
            own = {w.id for w in mine.knowledge.worlds if w.details is not None and w.details.owner == mine.knowledge.player}
            for world in merge(mine, others).view.worlds:
                if world.id not in own:
                    self.assertIn(getattr(world.details, "own_role", ""), ("", None))

    def test_trou_noir_et_flotte_en_total(self):
        mine, other = (rapport(r.knowledge) for r in self.reports[:2])
        name = mine.knowledge.worlds[0].id
        hole = BlackHoleIntel(name, 1)
        plain = replace(mine, knowledge=avec(mine.knowledge, worlds=(WorldIntel(name), *mine.knowledge.worlds[1:])),
                        foreign_fleets=(TotalFleet("999", None, name, 4),))
        told = replace(other, knowledge=avec(other.knowledge, worlds=(hole,), own_fleets=()), foreign_fleets=(DetailedFleet("999", None, name, 1, 3),))
        team = merge(plain, (told,))
        self.assertIsInstance(next(w for w in team.view.worlds if w.id == name), BlackHoleIntel)
        self.assertEqual(team.foreign_fleets, (DetailedFleet("999", None, name, 1, 3),))
        self.assertEqual(team.fleets_by, {"999": other.knowledge.player})


if __name__ == "__main__":
    unittest.main()
