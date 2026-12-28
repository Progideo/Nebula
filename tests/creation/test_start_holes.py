"""Au départ, seul l'Explorateur apprend qu'un monde voisin est un trou noir."""

from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from nebula.creation.galaxy import DraftGalaxy, GalaxySpec, MapWorld, validate_galaxy
from nebula.creation.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.partie.durable import DurableGame
from nebula.partie.known_worlds import BlackHoleIntel
from nebula.partie.turn_records import Mode


class InitialHoles(TestCase):
    def test_nature_distincte_coordonnees_rad3_et_reprise(self):
        ring = tuple(MapWorld(str(i), (i, 0), (str((i-1) % 24), str((i+1) % 24))
                              + (("H",) if i in (0, 16) else ())) for i in range(24))
        hole = MapWorld("H", (0, 1), ("0", "16"), True)
        draft = DraftGalaxy(GalaxySpec(24, 2, 25, 3, 1), 1, "graphe-torique/1",
                            (*ring, hole), ("0", "8", "16"))
        validate_galaxy(draft)
        home = Resources(20, 25, 10, 12, 0)
        other = Resources(4, 8, 1, 2, 0)
        selections = tuple(ChosenEntry(f"compte-{name}", (EntryChoice(role, name, 12),), 0)
                           for name, role in (("A", "empereur"), ("B", "antiquaire"),
                                              ("C", "explorateur")))
        for rad in (0, 3):
            settings = StartSettings("partie", home, other, initial_rad=rad)
            start = freeze_start(draft, settings, selections, (("A", "0"), ("B", "8"), ("C", "16")))
            a = next(w for w in start.report("compte-A").knowledge.worlds if w.id == "H")
            c = next(w for w in start.report("compte-C").knowledge.worlds if w.id == "H")
            self.assertNotIsInstance(a, BlackHoleIntel)
            self.assertIsInstance(c, BlackHoleIntel)
            self.assertEqual((a.coordinates, c.coordinates), (None, None) if not rad else ((0, 1), (0, 1)))
            self.assertEqual((c.links, c.details), ((), None))
            self.assertFalse(any(w.id == "H" for w in start.report("compte-B").knowledge.worlds))
            state_hole = next(w for w in start.worlds if w.id == "H")
            self.assertEqual((state_hole.kind, state_hole.owner, state_hole.population, state_hole.mp),
                             ("trou_noir", None, 0, 0))
            now = datetime(2026, 12, 7, tzinfo=timezone.utc)
            with TemporaryDirectory() as folder:
                path = Path(folder) / "start.sqlite"
                with DurableGame.create(path, dict(start.bindings), start.reports,
                                        mode=Mode.AUTOMATED, clock=lambda: now):
                    pass
                with DurableGame.reopen(path, clock=lambda: now) as source:
                    self.assertEqual(source.report("compte-C"), start.report("compte-C"))
