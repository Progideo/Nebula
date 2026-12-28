"""Recette fictive R02 III.6, VI.3 et VIII.1, décisions D22–D24."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import (
    STATIC_TREASURES_PROFILE, TERMINAL_TREASURES_PROFILE, InvalidTurn, UnsupportedScenario,
)
from galaxie_simple import generate_galaxy
from nebula.galaxy import GalaxySpec
from nebula.local_pilot import provision_pilot
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece
from nebula.treasure_scores import SpecialTreasure
from nebula.turns import Mode
from test_ali_intelligence_turn import resolve
from test_static_treasures_turn import FLEET, WORLD, STATE as STATIC_STATE
from test_turns import H, TICK


def pieces_for_museum():
    # Quatre occurrences par nom et par adjectif. Aucun barème de famille
    # ne se déclenche, et aucun objet n'est recherché par A ou B.
    nouns = ("arche", "croix", "machine", "monnaie", "sceptre", "serpe")
    adjectives = ("noir", "perdu", "doré", "brillant", "sacré", "invisible")
    return tuple(OrdinaryTreasure(f"musee-prive-{i}-{j}", WORLD, "N", noun, adjectives[(i + j) % 6])
                 for i, noun in enumerate(nouns) for j in range(4))


TREASURES = tuple(sorted((
    OrdinaryTreasure("collection-privee-a1", WORLD, "P", "couronne", "royal"),
    OrdinaryTreasure("collection-privee-a2", FLEET, "FA", "couronne", "maudit"),
    OrdinaryTreasure("collection-privee-a3", WORLD, "P", "épée", "royal"),
    OrdinaryTreasure("neutre-prive", WORLD, "Z", "statue", "ancien"),
    *(SpecialTreasurePiece(f"tome-prive-{i}", FLEET, "reserve", SpecialTreasure.TOME) for i in range(3)),
    *pieces_for_museum(),
), key=lambda item: item.id))
STATE = replace(
    STATIC_STATE, profile=TERMINAL_TREASURES_PROFILE, final_turn=5, treasures=TREASURES,
    players=(replace(STATIC_STATE.players[0], score=950), *STATIC_STATE.players[1:]),
)


class TerminalTreasurePilotTests(unittest.TestCase):

    def test_ancienne_version_et_familles_restent_hors_tranche(self):
        old = replace(STATE, profile=STATIC_TREASURES_PROFILE)
        with self.assertRaisesRegex(UnsupportedScenario, "collection_de_tresors_hors_tranche"):
            resolve(old)
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            resolve(replace(old, final_turn=old.turn))
        family = tuple(OrdinaryTreasure(f"famille-{n}", WORLD, "N", "statue", adjective)
                       for n, adjective in enumerate(("ancien", "brillant", "doré", "perdu", "royal")))
        with self.assertRaisesRegex(UnsupportedScenario, "collection_de_tresors_hors_tranche"):
            resolve(replace(STATE, final_turn=STATE.turn, treasures=family))
        outcome = resolve(replace(STATE, final_turn=STATE.turn, treasures=()))
        self.assertFalse(any(motive.startswith(("tresors_", "bonus_final_"))
                             for score in outcome.scores for motive, _ in score.motives))

    def test_amorce_privée_exige_un_inventaire_explicite(self):
        galaxy = generate_galaxy(GalaxySpec(18, 10, 50, 3), 99)
        entries = tuple(ChosenEntry(f"compte-{name}", (EntryChoice(role, name, 2),), 0)
                        for name, role in (("Aster", "empereur"), ("Boreal", "antiquaire"), ("Cedre", "empereur")))
        settings = StartSettings("final-tresors", Resources(20, 20, 3, 9, 0),
                                 Resources(0, 0, 0, 0, 0), initial_rad=1, fleet_vc=1,
                                 duration_min=2, duration_max=2, mode=Mode.AUTOMATED)
        start = freeze_start(galaxy, settings, entries, tuple(zip(("Aster", "Boreal", "Cedre"), galaxy.starts)))
        pieces = (OrdinaryTreasure("objet-amorce-prive", WORLD, galaxy.starts[0], "couronne", "royal"),)
        with TemporaryDirectory() as folder:
            db = Path(folder) / "amorce-tresors.sqlite"
            args = db, start, TERMINAL_TREASURES_PROFILE, H, "amorce"
            with self.assertRaisesRegex(InvalidTurn, "inventaire_de_tresors_invalide"):
                provision_pilot(*args, clock=lambda: H - TICK)
            self.assertFalse(db.exists())
            with provision_pilot(*args, clock=lambda: H - TICK, treasures=pieces) as game:
                self.assertEqual(game._read()[0]._turn(1).initial.treasures, pieces)
                self.assertNotIn(pieces[0].id, repr(game.report("compte-Aster", 0)))
                self.assertIsNone(game.own_archive("compte-Aster"))
