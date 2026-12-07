"""Contrats du harnais local, sans ouverture de socket pendant ces tests."""

import unittest
from unittest.mock import patch

from examples.recette_multirole import ROLES, _bound_to_host, fictional_session, main
from nebula.coloniser import Action, COMPLETION_PROFILE, PROBE_CAPTURE_PILOT_PROFILE, TRADE_PILOT_PROFILE
from nebula.drafts import DraftStorageError
from test_pilot_end_to_end import get_form, options, request


class MultiRoleRecipeTests(unittest.TestCase):
    def test_roles_overlay_the_same_fictional_game(self):
        self._run_roles_cycle(COMPLETION_PROFILE, "empereur")

    def test_pilot_v6_can_provision_and_finish_with_a_merchant(self):
        self._run_roles_cycle(TRADE_PILOT_PROFILE, "marchand")

    def test_pilot_v7_prepares_and_recovers_a_protection_probe(self):
        self._run_roles_cycle(PROBE_CAPTURE_PILOT_PROFILE, "marchand")

    def test_explicit_cli_switch_keeps_the_existing_default(self):
        with patch("examples.recette_multirole._serve") as serve:
            self.assertEqual(main([]), 0)
            self.assertEqual(serve.call_args.args[0]._profile, COMPLETION_PROFILE)
            self.assertEqual(main(["--profil", "v6"]), 0)
            self.assertEqual(serve.call_args.args[0]._profile, TRADE_PILOT_PROFILE)
            self.assertEqual(main(["--profil", "v7"]), 0)
            self.assertEqual(serve.call_args.args[0]._profile, PROBE_CAPTURE_PILOT_PROFILE)

    def _run_roles_cycle(self, profile, first_role):
        def loopback(source):
            app = _bound_to_host(source, 9876)
            return lambda env, start: app({**env, "HTTP_HOST": "127.0.0.1:9876"}, start)

        with fictional_session(profile) as session:
            apps = {role: loopback(session.for_role(role)) for role in ROLES}

            def get(role, target, expected="200 OK"):
                status, _, page = request(apps[role], target, "compte-externe")
                self.assertEqual(status, expected, page)
                return page

            def post(role, target, form, expected="303 See Other"):
                status, headers, page = request(apps[role], target, "compte-externe", form)
                self.assertEqual(status, expected, page)
                return headers.get("Location")

            self.assertEqual(session.command("etat"), "tour=0")
            with self.assertRaisesRegex(ValueError, "partie_non_initialisee"):
                session.command("reprendre")
            with self.assertRaisesRegex(ValueError, "preparation_non_gelee"):
                session.command("lancer")
            get("joueur-a", "/archive", "404 Not Found")
            get("joueur-b", "/lancer", "404 Not Found")
            for role, pseudonym, profession in (
                ("joueur-a", "Aube locale", first_role), ("joueur-b", "Braise locale", "antiquaire")
            ):
                entry, _ = get_form(get(role, "/inscription"))
                for rank in range(1, 4):
                    entry.update({f"classe{rank}": profession, f"pseudonyme{rank}": f"{pseudonym} {rank}",
                                  f"duree{rank}": "2"})
                post(role, "/inscription", entry)
            self.assertNotIn("Braise locale", get("joueur-a", "/inscription"))
            admin, _ = get_form(get("admin", "/preparation"), operation="generer")
            post("admin", "/preparation", dict(admin, largeur=10, hauteur=1, mondes=10,
                                               departs=2, trous=0, densite=0, graine=1229))
            vérification, _ = get_form(get("admin", "/preparation"), operation="verifier")
            post("admin", "/preparation", vérification)
            assignment, html = get_form(get("arbitre", "/preparation"), operation="valider")
            starts = options(html, "depart1")
            post("arbitre", "/preparation", dict(assignment, choix1=1, choix2=1, depart1=starts[0],
                                                 depart2=starts[1]))
            freeze, _ = get_form(get("arbitre", "/preparation"), operation="geler")
            post("arbitre", "/preparation", freeze)
            get("joueur-a", "/rapport", "404 Not Found")
            self.assertEqual(session.command("lancer"), "tour=1")
            with self.assertRaisesRegex(ValueError, "partie_deja_initialisee"):
                session.command("lancer")
            get("joueur-a", "/reprendre", "404 Not Found")
            initial = get("joueur-a", f"/ordres?monde={starts[0]}")
            self.assertEqual("Nommer le monde" in initial, profile != COMPLETION_PROFILE)
            self.assertEqual('value="sonder_vi"' in initial, profile == PROBE_CAPTURE_PILOT_PROFILE)
            order, html = get_form(initial, operation="ajouter", action=Action.EMIGRATE.value)
            dest = options(html, "cible")[0]
            post("joueur-a", "/ordres", dict(order, cible=dest, quantite="1"))
            avant, _ = get_form(get("joueur-a", "/ordres"), operation="apercu")
            post("joueur-a", "/ordres", avant)
            with patch("examples.recette_multirole.DurableDraftStore.reopen",
                       side_effect=DraftStorageError("simulation_indisponible")):
                with self.assertRaisesRegex(ValueError, "brouillons_indisponibles"):
                    session.command("reprendre")
                self.assertIn('class="order-row"', get("joueur-a", "/ordres"))
            self.assertEqual(session.command("reprendre"), "tour=1")
            brouillon = get("joueur-a", "/ordres")
            self.assertIn('class="order-row"', brouillon)
            self.assertIn("Rapport 00 · révision 1", brouillon)
            self.assertNotIn('class="order-row"', get("joueur-b", "/ordres"))
            self.assertIn("Aucun reçu pour ce tour", get("joueur-a", "/depot"))
            enlever, _ = get_form(brouillon, operation="enlever")
            post("joueur-a", "/ordres", enlever)
            self.assertIn("Aperçu périmé", get("joueur-a", "/ordres"))
            with_probe = profile == PROBE_CAPTURE_PILOT_PROFILE
            if with_probe:
                probe, html = get_form(get("joueur-a", f"/ordres?monde={starts[0]}"), operation="ajouter",
                                       action=Action.PROBE_VI.value)
                target = options(html, "cible")[0]
                post("joueur-a", "/ordres", dict(probe, cible=target))
                self.assertEqual(session.command("reprendre"), "tour=1")
                self.assertIn(f"Sonder {target} avec un VI", get("joueur-a", "/ordres"))
                self.assertNotIn(f"Sonder {target} avec un VI", get("joueur-b", "/ordres"))

            for turn in (1, 2):
                get("joueur-a", f"/arbitrage?tour={turn}", "404 Not Found")
                get("admin", f"/arbitrage?tour={turn}", "404 Not Found")
                get("joueur-a", "/archive", "404 Not Found")
                self.assertEqual(session.command("publier"), "attente_echeance")
                verification, _ = get_form(get("joueur-a", "/ordres"), field="verifier")
                dialog_status, _, dialog = request(apps["joueur-a"], "/depot", "compte-externe", verification)
                self.assertEqual(dialog_status, "200 OK", dialog)
                form, _ = get_form(dialog, field="confirmation_envoi")
                has_order = with_probe and turn == 1
                if has_order:
                    receipt_page = post("joueur-a", "/depot", form)
                else:
                    post("joueur-a", "/depot", form, "422 Unprocessable Entity")
                    receipt_page = post("joueur-a", "/depot", dict(form, confirmer_vide="oui"))
                self.assertIn(f"Nombre d’ordres</dt><dd>{int(has_order)}", get("joueur-a", receipt_page))
                self.assertEqual(session.command("clore"), f"lot_gele={turn}")
                self.assertEqual(session.command("publier"), "attente_accord")
                view = get("arbitre", f"/arbitrage?tour={turn}")
                self.assertEqual("Vide explicite" in view, not has_order)
                self.assertIn(">ONR<", view)
                approve, _ = get_form(view)
                approve["motif"] = "Recette multi-rôle fictive"
                post("arbitre", "/arbitrage", approve)
                get("joueur-a", f"/rapport?tour={turn}", "404 Not Found")
                self.assertEqual(session.command("publier"), "publie")
                self.assertEqual(session.command("publier"), "publie")
                self.assertIn(f"Rapport du tour {turn:02}", get("joueur-a", "/rapport"))
                if turn == 1:
                    if with_probe:
                        self.assertEqual(session._game.report(ROLES["joueur-a"][0]).orders[0].phase, "2")
                        self.assertFalse(session._game.report(ROLES["joueur-b"][0]).orders)
                    self.assertEqual(session.command("suivant"), "tour=2")

            self.assertIn("Aube locale 1", get("joueur-a", "/archive"))
            self.assertNotIn("Braise locale", get("joueur-a", "/archive"))
            self.assertIn("Braise locale 1", get("joueur-b", "/archive"))
            get("arbitre", "/archive", "404 Not Found")
            get("joueur-a", "/depot", "404 Not Found")
            with self.assertRaisesRegex(ValueError, "tour_final_hors_tranche"):
                session.command("suivant")

    def test_host_must_match_the_actual_loopback_binding(self):
        calls = []

        def app(environ, start):
            calls.append(environ["HTTP_HOST"])
            start("200 OK", [("Content-Type", "text/plain")])
            return [b"Nebula"]

        bound = _bound_to_host(app, 9876)
        for host, expected in (("127.0.0.1:9876", "200 OK"), ("localhost:9876", "404 Not Found"),
                               ("127.0.0.1:9875", "404 Not Found"), ("foreign.test", "404 Not Found")):
            status = []
            self.assertEqual(list(bound({"HTTP_HOST": host}, lambda state, _: status.append(state))), [b"Nebula"])
            self.assertEqual(status, [expected])
        self.assertEqual(calls, ["127.0.0.1:9876"])

    def test_local_redirects_are_forwarded_and_invalid_locations_are_replaced(self):
        local = (
            "/", "/rapport?tour=1#fiche", "/ordres?rapport=0&monde=%C3%89toile",
            "/arbitrage?tour=2#resolution", "/archive?nom=un%20nom",
        )
        invalid = (
            "", "rapport?tour=1", "https://example.invalid/", "//example.invalid/", "///example.invalid/",
            "\\example.invalid/", "/\\example.invalid/", "/%5cexample.invalid/", "/%2fexample.invalid/",
            "/rapport%0d%0aX", "/rapport\nX", "/rapport\rX", "/rapport\tX", "/rapport\x00X",
            "/rapport\x7fX", " /rapport", "/rapport avec espace", "/rapport%X", "/rapport%FF",
        )

        def respond(values, *, lazy):
            emitted = []

            def application(environ, start):
                def payload():
                    start("303 See Other", [("Location", values[0])] +
                          [("location", value) for value in values[1:]])
                    yield b"redirect-body"

                return payload() if lazy else list(payload())

            response = _bound_to_host(application, 9876)
            result = list(response({"HTTP_HOST": "127.0.0.1:9876"},
                                   lambda status, headers, exc_info=None: emitted.append((status, headers))))
            self.assertEqual(len(emitted), 1)
            status, headers = emitted[0]
            return status, dict(headers), result

        for lazy in (False, True):
            for location in local:
                with self.subTest(lazy=lazy, location=location):
                    self.assertEqual(respond((location,), lazy=lazy),
                                     ("303 See Other", {"Location": location}, [b"redirect-body"]))
            for values in (*((location,) for location in invalid), ("/rapport", "/archive")):
                with self.subTest(lazy=lazy, locations=values):
                    status, headers, body = respond(values, lazy=lazy)
                    self.assertEqual(status, "502 Bad Gateway")
                    self.assertNotIn("location", {header.lower() for header in headers})
                    self.assertEqual(body, [b"Nebula"])
