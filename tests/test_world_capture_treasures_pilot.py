"""R02 III.6/VII.4/VIII.1 : possession des trésors d'un monde capturé."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import TREASURE_FAMILIES_PROFILE, WORLD_CAPTURE_TREASURES_PROFILE, UnsupportedScenario
from nebula.durable import DurableGame
from nebula.local_pilot import next_snapshot
from nebula.publication import OwnArchive, PlayerAccessDenied
from nebula.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece
from nebula.treasure_scores import SpecialTreasure
from nebula.turns import Mode, TurnFlowError
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS, resolve, seeds
from test_research_turn import record
from test_static_treasures_turn import FLEET, STATE as STATIC_STATE, WORLD
from test_turns import H, TICK
from test_web import request


OBJECTS = (
    SpecialTreasurePiece("diamant-monde-prive", WORLD, "P", SpecialTreasure.SMALL_DIAMOND),
    SpecialTreasurePiece("diamant-flotte-prive", FLEET, "FA", SpecialTreasure.LARGE_DIAMOND),
    *(OrdinaryTreasure(f"statue-privee-{i}", WORLD, "P", "statue", adjective)
      for i, adjective in enumerate(("ancien", "brillant", "doré", "perdu", "royal"))),
)
PIECES = tuple(sorted(OBJECTS, key=lambda item: item.id))
STATE = replace(
    STATIC_STATE, profile=WORLD_CAPTURE_TREASURES_PROFILE, final_turn=5, treasures=PIECES,
    worlds=(replace(STATIC_STATE.worlds[0], industries=0, active=0), *STATIC_STATE.worlds[1:]),
    fleets=tuple(replace(fleet, world="P", peaceful=False) if fleet.id == "P" else fleet
                 for fleet in STATIC_STATE.fleets),
)


class WorldCaptureTreasurePilotTests(unittest.TestCase):
    def test_capture_change_le_detenteur_au_score_sans_deplacer_les_objets(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            db = Path(folder) / "capture-tresors.sqlite"
            with DurableGame.create(db, MEMBERS, seeds(STATE), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as game:
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-B", 4)
                result = game._read()[0]._publication._resolved[4].result
                self.assertEqual(record(result.phase("14").worlds, "P").owner, "A")
                self.assertEqual(record(result.phase("capture").worlds, "P").owner, "B")
                self.assertEqual(record(result.final.fleets, "FA").owner, "A")
                self.assertEqual(result.treasures, PIECES)

            with DurableGame.reopen(db, clock=clock) as game:
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(4)
                    game.publish(4)
                    game.publish(4)
                former = game.report("compte-A", 4).score
                winner = game.report("compte-B", 4).score
                self.assertEqual(former.total, 20)
                self.assertEqual(dict(winner.motives), {
                    "tresors_ordinaires": 210, "tresors_speciaux": 30, "tresors_familles": 10,
                })
                self.assertEqual(winner.total, 250)
                proof_of_capture = capture_replay(game, 4)
                self.assertNotIn("tresors_familles", dict(former.motives))
                app = create_app(game, profile=STATE.profile, enable_archive=True, clock=clock)
                a = request(app, "tour=4", account="compte-A")["body"]
                b = request(app, "tour=4", account="compte-B")["body"]
                self.assertNotIn("Familles de trésors", a)
                self.assertIn("Familles de trésors · +10", b)
                for html in (a, b):
                    for piece in PIECES:
                        self.assertNotIn(piece.id, html)

                final = next_snapshot(game, 4, "capture-tresors-r5")
                self.assertEqual(record(final.worlds, "P").owner, "B")
                self.assertEqual(final.treasures, PIECES)
                forged = replace(final, worlds=tuple(
                    replace(w, owner="A") if w.id == "P" else w for w in final.worlds
                ))
                with self.assertRaisesRegex(TurnFlowError, "contenants_de_tresors_differents"):
                    game.open(forged, H + TICK)
                game.open(final, H + TICK)
                now = H + TICK
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                self.assertIsNone(game.own_archive("compte-B"))
                game.publish(5)
                self.assertEqual(game.own_archive("compte-A"), OwnArchive(5, "A", 2, 40, False, (5, 4, 3)))
                self.assertEqual(game.own_archive("compte-B"), OwnArchive(5, "B", 1, 3600, False, (5, 4, 3)))
                self.assertEqual(dict(game.report("compte-B", 5).score.motives)["bonus_final_collections"], 3000)
                proof = capture_replay(game, 5)
                expected = game._read()[0]._publication._resolved[5].result

            db.unlink()
            self.assertEqual(replay(proof_of_capture), result)
            self.assertEqual(replay(proof), expected)

    def test_ancien_profil_conserve_refus_de_la_capture_du_contenant(self):
        state = replace(STATE, profile=TREASURE_FAMILIES_PROFILE)
        with self.assertRaisesRegex(UnsupportedScenario, "contenant_de_tresor_non_statique"):
            resolve(state)

    def test_refuse_famille_au_dela_du_bareme_devenue_eligible_a_la_capture(self):
        pieces = tuple(OrdinaryTreasure(f"statue-privee-{i:02}", WORLD, "P", "statue", f"titre-{i}")
                       for i in range(15))
        with self.assertRaisesRegex(UnsupportedScenario, "famille_de_tresors_hors_tranche"):
            resolve(replace(STATE, treasures=pieces))
