import unittest

from examples.parcours_pilote import demo_view
from test_web import request


class DemoParcoursTests(unittest.TestCase):
    def test_all_views_receive_only_the_local_fictional_role(self):
        examples = (
            ("inscription", "Dernier enregistrement", "Boréal"),
            ("preparation", "Comparer les couronnes C1 à C4", "Aster"),
            ("affectations", "Valider les affectations", "demo-arbitre"),
            ("ordres", "Construire des VT", "Boréal"),
            ("archive", "Aucun nouveau dépôt", "Boréal"),
        )
        for view, expected, hidden in examples:
            with self.subTest(view=view), demo_view(view) as (app, path):
                page = request(app, account="compte-externe", path=path)
                self.assertEqual(page["status"], "200 OK")
                self.assertIn("Nebula", page["body"])
                self.assertIn(expected, page["body"])
                self.assertNotIn(hidden, page["body"])
                self.assertNotIn("compte-externe", page["body"])
