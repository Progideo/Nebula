"""T09z-d : indicateur public E et formulaire de mise en valeur.

R02 § VI.6.2 pp. 33–35 (indicateur « visible par tous », ordre
`F_f E x VC P`), NBL-D31, D35, D39 et la maquette MEVA validée.
"""

from dataclasses import astuple, replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula._draft_html import render_draft
from nebula._report_html import _world_details, meva_indicator
from nebula.coloniser import (
    EXPLORER_DISCOVERY_PROFILE, EXPLORER_MEVA_PROFILE, Action, CombatPlayer, Fleet, Order, Snapshot,
)
from nebula.drafts import DraftStore, choices, meva_places, world_of
from nebula.durable import DurableGame
from nebula.exploration import ExplorationLedger, ExplorerLedgerEntry, MevaLedger, StartPotential
from nebula.knowledge import (
    BlackHoleIntel, Knowledge, MevaWorldDetails, OwnFleet, WorldDetails, WorldIntel, project_report,
)
from nebula.publication import PublishedReport
from nebula.runner import Progress, run_due
from nebula.turns import Mode
from nebula.web import create_app
from test_explorer_meva_turn import GROWTH_W1, LEDGER, STATE, finish, meva, world
from test_pilot_end_to_end import deposit_form, get_form, options, request
from test_turns import H, TICK


WARNING = "Au-delà de {} places, tous les VC engagés seront perdus (D35)."


def details_of(report, ident):
    return next(w for w in report.knowledge.worlds if w.id == ident).details


def plain(details):
    return WorldDetails(*astuple(details)[:8])


def prior(player, turn=3, worlds=()):
    fleets = {"A": ("FA",), "B": ("FB",), "C": ("FC",)}[player]
    return Knowledge(STATE.game, player, turn, 3, worlds, tuple(OwnFleet(f, "W1", 2, 0, 0) for f in fleets))


def report_of(result, player, worlds=()):
    return PublishedReport._from_candidate(project_report(result, prior(player, worlds=worlds)))


class MevaIndicatorProjectionTests(unittest.TestCase):
    def test_every_class_sees_the_raw_count_after_meva_and_observations(self):
        result = finish(meva("m", "A", "FA", 2), draws={GROWTH_W1: 19})
        # D31 : 2 MEVA puis la première observation de C, soit E = 3.
        self.assertEqual(dict(result.exploration.counts)["W1"], 3)
        for player in ("A", "B", "C"):
            with self.subTest(player=player):
                details = details_of(report_of(result, player), "W1")
                self.assertIs(type(details), MevaWorldDetails)
                self.assertEqual(details.meva_count, 3)
        # Les mondes de départ vus en détail portent aussi leur compteur.
        self.assertEqual(details_of(report_of(result, "B"), "B0").meva_count, 0)

    def test_value_above_eight_is_published_raw(self):
        state = replace(STATE, exploration=replace(LEDGER, counts=(("A0", 0), ("B0", 0), ("W1", 9))))
        result = finish(meva("a", "A", "FA", 2), state=state)
        report = report_of(result, "B")
        intel = next(w for w in report.knowledge.worlds if w.id == "W1")
        self.assertEqual(intel.details.meva_count, 10)
        html = _world_details(report, intel, (), lambda ident: "#" + ident)
        self.assertIn("<dt>Mises en valeur</dt><dd>E = 10/8</dd>", html)
        self.assertIn("Indicateur public, visible de tout joueur qui voit le monde.", html)

    def test_other_profiles_keep_their_reports_and_nothing_else_leaks(self):
        old_state = replace(STATE, profile=EXPLORER_DISCOVERY_PROFILE,
                            exploration=ExplorationLedger(LEDGER.explorers, LEDGER.counts, LEDGER.starts))
        old = report_of(finish(state=old_state), "B")
        self.assertTrue(all(type(w.details) is WorldDetails for w in old.knowledge.worlds if w.details))
        self.assertNotIn("meva_count", json.dumps(old, default=_checkpoint._encode_extra))
        # À ordres égaux, seule la forme des détails change pour un joueur non Explorateur.
        new = report_of(finish(), "B")
        stripped = replace(new.knowledge, worlds=tuple(
            replace(w, details=plain(w.details)) if w.details else w for w in new.knowledge.worlds))
        self.assertEqual(stripped, old.knowledge)
        self.assertEqual(new.score, old.score)
        # Le registre privé ne sort que par le compteur des mondes décrits.
        payload = json.dumps(report_of(finish(meva("m", "A", "FA", 2), draws={GROWTH_W1: 0}), "C"),
                             default=_checkpoint._encode_extra)
        for private in ("growth", "localized", "observed", "starts", "initial_owner", "pe"):
            self.assertNotIn(f'"{private}"', payload)

    def test_older_observation_stays_as_published_and_is_dated(self):
        remembered = WorldIntel("A0", 2, ("W1",), None, MevaWorldDetails("A", 10, 10, 0, 0, 0, 0, 0, 1))
        report = report_of(finish(meva("m", "A", "FA", 2), draws={GROWTH_W1: 0}), "B", worlds=(remembered,))
        self.assertEqual(next(w for w in report.knowledge.worlds if w.id == "A0"), remembered)
        self.assertEqual(meva_indicator(remembered, report.knowledge.turn), "E = 1/8 au tour 02")
        html = _world_details(report, remembered, (), lambda ident: "#" + ident)
        self.assertIn("<dt>Mises en valeur</dt><dd>E = 1/8 au tour 02</dd>", html)
        self.assertIsNone(meva_places(report.knowledge, "A0"))

    def test_checkpoint_round_trip_and_old_payloads(self):
        report = report_of(finish(meva("m", "A", "FA", 2), draws={GROWTH_W1: 0}), "A")
        payload = json.loads(json.dumps(report, default=_checkpoint._encode_extra))
        decoded = _checkpoint._decode(PublishedReport, payload)
        self.assertEqual(decoded, report)
        self.assertIs(type(details_of(decoded, "W1")), MevaWorldDetails)
        old = WorldIntel("W1", 3, ("A0",), None, WorldDetails(None, 10, 10, 0, 0, 0, 0, 0))
        again = _checkpoint._decode(WorldIntel, json.loads(json.dumps(old, default=_checkpoint._encode_extra)))
        self.assertIs(type(again.details), WorldDetails)
        bad = json.loads(json.dumps(report, default=_checkpoint._encode_extra))
        next(w for w in bad["knowledge"]["worlds"] if w["id"] == "W1")["details"]["meva_count"] = -1
        with self.assertRaises(ValueError):
            _checkpoint._decode(PublishedReport, bad)
        for value in (-1, True, "3"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "indicateur_meva_invalide"):
                MevaWorldDetails(None, 1, 1, 0, 0, 0, 0, 0, value)


def view(count=3, *, seen=3, vc=3, extra=()):
    w1 = WorldIntel("W1", seen, ("A0", "H"), None, MevaWorldDetails(None, 10, 10, 0, 0, 0, 0, 0, count))
    return Knowledge(STATE.game, "A", 3, 3, (WorldIntel("A0"), BlackHoleIntel("H", 3), w1),
                     (OwnFleet("FA", "W1", vc, 1, 0), OwnFleet("FV", "W1", 0, 2, 0), *extra))


class MevaChoiceTests(unittest.TestCase):
    def test_offered_only_to_explorer_own_fleets_with_vc_in_the_meva_profile(self):
        offered = [c for c in choices(view(), "W1", EXPLORER_MEVA_PROFILE, own_role="explorateur")
                   if c.action is Action.MEVA]
        self.assertEqual([(c.subject, c.targets) for c in offered], [("FA", ("P",))])
        for profile, role in ((EXPLORER_MEVA_PROFILE, "empereur"), (EXPLORER_MEVA_PROFILE, None),
                              (EXPLORER_DISCOVERY_PROFILE, "explorateur")):
            with self.subTest(profile=profile, role=role):
                self.assertFalse([c for c in choices(view(), "W1", profile, own_role=role) if c.action is Action.MEVA])
        hole = view(extra=(OwnFleet("FH", "H", 2, 0, 0),))
        self.assertFalse([c for c in choices(hole, "H", EXPLORER_MEVA_PROFILE, own_role="explorateur")
                          if c.action is Action.MEVA])
        self.assertEqual(world_of(view(), meva("m", "A", "FA", 1)), "W1")

    def test_places_come_only_from_the_fresh_indicator(self):
        self.assertEqual(meva_places(view(3), "W1"), 5)
        self.assertEqual(meva_places(view(10), "W1"), 0)
        self.assertIsNone(meva_places(view(3, seen=2), "W1"))
        self.assertIsNone(meva_places(view(), "A0"))

    def page(self, knowledge, orders=(), preview=False, role="explorateur"):
        store = DraftStore()
        draft = store.read("compte-A", knowledge)
        for order in orders:
            draft = store.change("compte-A", knowledge, revision=draft.revision, token=draft.token,
                                 operation="ajouter", order=order)
        if preview:
            draft = store.change("compte-A", knowledge, revision=draft.revision, token=draft.token,
                                 operation="apercu")
        return render_draft(knowledge, EXPLORER_MEVA_PROFILE, draft, "W1", None, "/ordres", own_role=role)

    def test_form_fields_bounds_places_and_warning(self):
        _, form = get_form(self.page(view(3)), operation="ajouter", action=Action.MEVA.value)
        self.assertEqual(options(form, "cible"), ["P"])
        self.assertIn('name="quantite" type="number" min="1" max="3"', form)
        self.assertIn("Selon le rapport du tour 03, 5 places restent au plus sur W1 (E = 3/8).", form)
        self.assertNotIn("Avertissement", form)
        self.assertNotIn("Capacité minière</option>", form)
        _, form = get_form(self.page(view(6)), operation="ajouter", action=Action.MEVA.value)
        self.assertIn("2 places restent", form)
        self.assertIn(WARNING.format(2), form)
        _, form = get_form(self.page(view(3, seen=2)), operation="ajouter", action=Action.MEVA.value)
        self.assertNotIn("places restent", form)
        self.assertIn("Dernier indicateur connu : E = 3/8 au tour 02.", form)
        self.assertNotIn('value="mettre_en_valeur"', self.page(view(), role="empereur"))

    def test_warning_wording_without_place(self):
        from nebula._draft_html import meva_warning
        self.assertEqual(meva_warning(0), "Aucune place ne reste : tous les VC engagés seront perdus (D35).")
        self.assertEqual(meva_warning(1), "Au-delà de 1 place, tous les VC engagés seront perdus (D35).")

    def test_listing_and_preview_warn_when_own_vc_exceed_the_places(self):
        orders = (meva("x", "A", "FA", 2),)
        body = self.page(view(6), orders, preview=True)
        self.assertIn('data-monde="W1"', body)
        self.assertIn("Mettre en valeur W1 avec 2 VC de FA · population", body)
        self.assertNotIn(WARNING.format(2), body.split('id="saisie"')[0])
        body = self.page(view(7), orders, preview=True)
        listing, _, rest = body.partition('id="saisie"')
        self.assertIn(WARNING.format(1).replace("places", "place"), listing)
        self.assertIn(WARNING.format(1).replace("places", "place"), rest.partition('id="apercu"')[2])
        self.assertIn("Aucune place n’est réservée.", rest.partition('id="apercu"')[2])


A, B = "compte-A", "compte-B"
WEB_STATE = Snapshot(
    "meva", 4, "t09z-d", EXPLORER_MEVA_PROFILE, 12,
    (CombatPlayer("A", "explorateur", 1, 1, 3, 1), CombatPlayer("B", "empereur", 0, 1, 3, 1)),
    (world("A0", ("W1",), "A"), world("W1", ("A0", "B0")), world("B0", ("W1",), "B")),
    (Fleet("FA", "A", "W1", 3, 1, 0), Fleet("FB", "B", "W1", 2, 0, 0)),
    exploration=MevaLedger(
        (ExplorerLedgerEntry("A", ("A0", "B0", "W1"), ("A0", "W1")),),
        (("A0", 0), ("B0", 0), ("W1", 6)),
        (StartPotential("A0", "A", 0), StartPotential("B0", "B", 0)),
    ),
)


def web_view(player, fleet, vc, vt):
    details = MevaWorldDetails(None, 10, 10, 0, 0, 0, 0, 0, 6)
    return Knowledge("meva", player, 3, 3, (WorldIntel("W1", 3, ("A0", "B0"), None, details),),
                     (OwnFleet(fleet, "W1", vc, vt, 0),))


class MevaWebTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.now = H - TICK
        game = DurableGame.create(Path(folder.name) / "meva.sqlite3", {A: "A", B: "B"},
                                  (PublishedReport(web_view("A", "FA", 3, 1)), PublishedReport(web_view("B", "FB", 2, 0))),
                                  clock=lambda: self.now, mode=Mode.AUTOMATED, first_turn=(WEB_STATE, H))
        self.addCleanup(game.close_connection)
        self.game, self.app = game, create_app(game, clock=lambda: self.now, enable_submissions=True)

    def page(self, route, account=A):
        status, _, body = request(self.app, route, account)
        self.assertEqual(status, "200 OK", body)
        return body

    def post(self, fields, route="/ordres", status="303 See Other", account=A):
        actual, headers, body = request(self.app, route, account, fields)
        self.assertEqual(actual, status, body)
        return headers.get("Location")

    def test_draft_to_published_indicator(self):
        self.assertIn("<dt>Mises en valeur</dt><dd>E = 6/8</dd>", self.page("/rapport?monde=W1", B))
        fields, form = get_form(self.page("/ordres?monde=W1"), operation="ajouter", action=Action.MEVA.value)
        self.assertEqual(fields["sujet"], "FA")
        self.assertIn("2 places restent au plus sur W1", form)
        self.assertIn(WARNING.format(2), form)
        for invalid in (dict(fields, cible="P", quantite="4"), dict(fields, cible="CM", quantite="1"),
                        dict(fields, cible="P", quantite="0"), dict(fields, cible="P"),
                        dict(fields, cible="P", quantite="1", sujet="FB")):
            self.post(invalid, status="404 Not Found")
        self.assertEqual(self.post(dict(fields, cible="P", quantite="3")), "/ordres?rapport=3&monde=W1")
        body = self.page("/ordres?monde=W1")
        self.assertIn("Mettre en valeur W1 avec 3 VC de FA · population", body)
        self.assertIn(WARNING.format(2), body.partition('id="saisie"')[0])
        # Modification de la ligne : le formulaire reprend la quantité et l'effet saisis.
        _, edit = get_form(self.page("/ordres?modifier=o001"), operation="modifier", action=Action.MEVA.value)
        self.assertIn('max="3" step="1" value="3"', edit)
        self.assertIn('<option value="P" selected>Population</option>', edit)

        # B, Empereur, ne voit pas le formulaire et ne peut pas le forger.
        other = self.page("/ordres?monde=W1", B)
        self.assertNotIn('value="mettre_en_valeur"', other)
        forged, _ = get_form(other, operation="apercu")
        self.post(dict(forged, operation="ajouter", action="mettre_en_valeur", sujet="FB", cible="P", quantite="1"),
                  status="404 Not Found", account=B)

        deposit, _ = deposit_form(self.app, A)
        self.post(deposit, "/depot")
        self.assertEqual(self.game.receipt(A, 4).order_count, 1)
        self.now = H
        self.assertEqual(run_due(self.game, 4, seed="cd" * 32), Progress.PUBLISHED)
        # D35 : 3 VC pour 2 places, tous perdus ; E passe à 8 (aucune nouvelle observation).
        mine, theirs = self.game.report(A), self.game.report(B)
        self.assertEqual(details_of(mine, "W1").meva_count, 8)
        self.assertEqual(details_of(theirs, "W1").meva_count, 8)
        self.assertEqual(dict(mine.score.motives)["mises_en_valeur"], 40)
        self.assertEqual(theirs.orders, ())
        self.assertIn("<dd>E = 8/8</dd>", self.page("/rapport?monde=W1", B))
        self.assertNotIn("mises_en_valeur", dict(theirs.score.motives))


class MevaTurnZeroTests(unittest.TestCase):
    def test_pilot_publishes_e_zero_on_detailed_worlds_only_in_the_meva_profile(self):
        from nebula.local_pilot import provision_pilot
        from test_explorer_turn_zero import dossier
        from test_turns import REFEREE

        _, start = dossier()
        with TemporaryDirectory() as folder:
            for profile, kind in ((EXPLORER_MEVA_PROFILE, MevaWorldDetails), (EXPLORER_DISCOVERY_PROFILE, WorldDetails)):
                game = provision_pilot(Path(folder) / f"{kind.__name__}.sqlite3", start, profile, H, "z1",
                                       clock=lambda: H - TICK, referee=REFEREE)
                with game, self.subTest(profile=profile):
                    report = game.report("compte-b")
                    detailed = [w.details for w in report.knowledge.worlds if w.details is not None]
                    self.assertTrue(detailed)
                    self.assertTrue(all(type(d) is kind for d in detailed))
                    if kind is MevaWorldDetails:
                        self.assertEqual({d.meva_count for d in detailed}, {0})


if __name__ == "__main__":
    unittest.main()
