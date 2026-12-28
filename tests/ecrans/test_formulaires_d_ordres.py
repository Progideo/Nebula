"""Chaque ordre proposé par la carte a un formulaire, et ce formulaire produit un ordre que le brouillon garde."""

from dataclasses import fields, replace
from html import unescape
import re
from types import SimpleNamespace
import unittest

from nebula.ecrans.draft_html import order_form
from nebula.ecrans.draft_web import command
from nebula.ecrans.meva_form import meva_overflows
from nebula.ecrans.order_labels import order_label
from nebula.partie.drafts import DraftStore, DraftUnavailable
from nebula.partie.known_fleets import DetailedFleet, OwnPosturedFleet
from nebula.partie.known_worlds import MevaWorldDetails, WorldDetails
from nebula.partie.order_choices import choices
from nebula.partie.order_review.review import validate
from nebula.partie.player_report import OwnTreasure
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.treasure_inventory import TreasureLocation
from tests.aides.parties import avec
from tests.ecrans.test_inventaire_des_ordres import VIEW

ROLES = ("empereur", "marchand", "pirate", "antiquaire", "explorateur", "missionnaire", "robotron")
RECIPIENTS = ("B", "C")
FOREIGN = (DetailedFleet("FX", "B0", "B", 3, 1), DetailedFleet("FN", "A0", None, 0, 1))


class Board:
    """Le brouillon d'un joueur et les formulaires de la carte, sans page ni partie."""

    def __init__(self, role, view=VIEW):
        self.role, self.view, self.store = role, view, DraftStore()

    @property
    def draft(self):
        return self.store.read("compte-a", self.view)

    def choices(self):
        for world in (None, "A0", "B0", "N"):
            yield from choices(self.view, world, COMPLETE_PROFILE, foreign_fleets=FOREIGN, recipients=RECIPIENTS, own_role=self.role)

    def form(self, choice, edit=None):
        return order_form("/carte", self.view, self.draft, choice, edit)

    def send(self, operation, **values):
        treasures = values.pop("treasure_report", None)
        draft = self.draft
        base = {"operation": operation, "rapport": str(self.view.turn), "revision": str(draft.revision), "jeton": draft.token}
        return command({**base, **values}, self.view, "compte-a", COMPLETE_PROFILE, self.store, foreign_fleets=FOREIGN,
                       recipients=RECIPIENTS, treasure_report=treasures, treasure_active=treasures is not None, own_role=self.role)


def filled(form):
    """Ce qu'envoie un navigateur : champs cachés, premier choix de chaque liste, 1 dans chaque quantité obligatoire."""
    values = {name: unescape(value) for name, value in re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)">', form)}
    for name, body in re.findall(r'<select name="([^"]+)"[^>]*>(.*?)</select>', form, re.DOTALL):
        values[name] = unescape(re.search(r'<option value="([^"]+)"', body)[1])
    for field in re.findall(r"<input name=[^>]+>", form):
        name = re.search(r'name="([^"]+)"', field)[1]
        values[name] = "Port-Sud" if name == "nom" else "1"
    return values


class OrderFormTests(unittest.TestCase):
    def test_every_offered_order_can_be_written_down_then_edited(self):
        seen = set()
        for role in ROLES:
            for choice in Board(role).choices():
                if choice.action is Action.ROUTE:  # Les trajets se tracent sur la carte.
                    continue
                with self.subTest(role=role, action=choice.action, subject=choice.subject):
                    board = Board(role)
                    values = filled(board.form(choice))
                    order = board.send(**{k: v for k, v in values.items() if k not in ("rapport", "revision", "jeton")})
                    self.assertEqual(order.subject, choice.subject)
                    kept, = board.draft.orders
                    self.assertNotIn("non pris en charge", order_label(VIEW, kept))
                    self.assertIn('value="modifier"', board.form(choice, kept))
                    seen.add(order.action)
        self.assertGreater(len(seen), 60)

    def test_an_order_that_is_not_offered_is_refused_even_forged(self):
        for role, values in (("empereur", dict(action=Action.DECLARE_JIHAD.value, sujet="A", cible="B")),
                             ("missionnaire", dict(action=Action.DECLARE_JIHAD.value, sujet="A", cible="C")),
                             ("empereur", dict(action=Action.DECLARE_ALLY.value, sujet="A", cible="Z"))):
            with self.subTest(values=values), self.assertRaises(DraftUnavailable):
                board = Board(role)
                board.send("ajouter", **values)
            self.assertEqual(board.draft.orders, ())

    def test_too_large_amount_is_kept_then_refused_by_the_check(self):
        board = Board("missionnaire")
        order = board.send("ajouter", action=Action.UNLOAD_PC.value, sujet="FA", quantite="9")
        self.assertEqual([o.amount for o in board.draft.orders], [9])
        self.assertFalse(validate(VIEW, COMPLETE_PROFILE, (order,), own_role="missionnaire").accepted)

    def test_route_follows_known_links_within_reach(self):
        board = Board("explorateur", replace(VIEW, dep=2))
        order = board.send("ajouter", action=Action.ROUTE.value, sujet="FB", chemin='["A0", "N"]')
        kept = board.draft.orders
        self.assertEqual([(o.subject, o.path) for o in kept], [(order.subject, ("A0", "N"))])
        # Lien inconnu, une seule étape, trop d'étapes, flotte d'un autre, chemin illisible.
        for fleet, path in (("FB", '["N", "A0"]'), ("FB", '["A0"]'), ("FB", '["A0", "N", "A0"]'),
                            ("FX", '["A0", "N"]'), ("FB", '"A0"'), ("FB", "[1, 2]")):
            with self.subTest(fleet=fleet, path=path), self.assertRaises((DraftUnavailable, ValueError)):
                board.send("ajouter", action=Action.ROUTE.value, sujet=fleet, chemin=path)
        self.assertEqual(board.draft.orders, kept)

    def test_meva_places_left_are_counted_over_all_fleets(self):
        details = MevaWorldDetails(*(getattr(VIEW.worlds[1].details, f.name) for f in fields(WorldDetails)), meva_count=5)
        view = avec(VIEW, worlds=(VIEW.worlds[0], replace(VIEW.worlds[1], details=details), VIEW.worlds[2]))
        orders = tuple(Order(str(i), "A", Action.MEVA, fleet, "CAP", amount) for i, (fleet, amount) in enumerate((("F1", 2), ("F2", 1))))
        view = replace(view, own_fleets=tuple(OwnPosturedFleet(f, "N", 5, 0, 0, False) for f in ("F1", "F2")))
        self.assertEqual(meva_overflows(view, orders), {})
        self.assertEqual(meva_overflows(view, (*orders, replace(orders[0], id="3", amount=1))), {"N": 3})

    def test_meva_never_engages_more_than_the_fleet(self):
        board = Board("explorateur")
        effect = next(c for c in board.choices() if c.action is Action.MEVA and c.subject == "FA").targets[0]
        with self.assertRaises(ValueError):
            board.send("ajouter", action=Action.MEVA.value, sujet="FA", cible=effect, quantite="6")
        board.send("ajouter", action=Action.MEVA.value, sujet="FA", cible=effect, quantite="5")
        self.assertEqual([o.amount for o in board.draft.orders], [5])

    def test_only_own_treasures_can_be_moved(self):
        aboard = OwnTreasure("T1", "Statue", TreasureLocation.FLEET, "FA", "A0")
        report = SimpleNamespace(knowledge=VIEW, foreign_fleets=FOREIGN, own_treasures=(aboard,))
        board = Board("antiquaire")
        for treasure, known in (("T2", report), ("T1", None)):  # Trésor d'un autre, puis partie sans trésor.
            with self.subTest(treasure=treasure), self.assertRaises(DraftUnavailable):
                board.send("ajouter", action=Action.UNLOAD_TREASURE.value, sujet=treasure, treasure_report=known)
        self.assertEqual(board.draft.orders, ())
        board.send("ajouter", action=Action.UNLOAD_TREASURE.value, sujet="T1", treasure_report=report)
        self.assertEqual([o.subject for o in board.draft.orders], ["T1"])


if __name__ == "__main__":
    unittest.main()
