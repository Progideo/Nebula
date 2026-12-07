"""Le formulaire annonce seulement les trous noirs déjà identifiés dans le rapport."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action
from nebula.drafts import DraftStore
from nebula.durable import DurableGame
from nebula.knowledge import BlackHoleIntel
from nebula.publication import PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_black_hole_traversal import A, B, MEMBERS, STATE, change
from test_pilot_end_to_end import get_form, request
from test_turns import H, TICK


class BlackHoleWarningWebTests(unittest.TestCase):
    def test_published_hole_warns_without_revealing_hidden_holes_or_depositing(self):
        hidden_ordinary = change(STATE, "BH", kind="ordinaire", cap=9)
        known = replace(A, worlds=tuple(BlackHoleIntel(w.id, 3) if w.id == "BH" else w for w in A.worlds))
        store = DraftStore()
        clock = lambda: H - TICK
        addr = "/ordres?monde=A0"
        forms = []
        with TemporaryDirectory() as tmp:
            for i, (state, view) in enumerate(((STATE, A), (hidden_ordinary, A), (STATE, known))):
                reports = PublishedReport(view), PublishedReport(B)
                with DurableGame.create(Path(tmp) / str(i), MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                        first_turn=(state, H)) as db:
                    app = create_app(db, drafts=store, clock=clock, enable_submissions=True)
                    status, _, page = request(app, addr, "compte-A")
                    self.assertEqual(status, "200 OK")
                    form, fragment = get_form(page, operation="ajouter", action=Action.MOVE.value)
                    forms.append(fragment)
                    if i == 2:
                        result = request(app, "/ordres", "compte-A", dict(form, cible="BH"))
                        self.assertEqual(result[0], "303 See Other")
                        self.assertIsNone(db.receipt("compte-A", 4))
        self.assertEqual(forms[0], forms[1])
        self.assertNotIn("Trou noir identifié", forms[0])
        self.assertIn('<option value="BH">BH · Trou noir identifié</option>', forms[2])
        self.assertIn("La flotte peut perdre tous ses vaisseaux.", forms[2])
