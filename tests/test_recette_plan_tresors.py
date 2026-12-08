"""Contrat privé du plan de placement dans la recette locale, sans socket."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from json import dumps
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from examples.recette_multirole import ROLES, _bound_to_host, fictional_session, main
from nebula.coloniser import (
    Action, MP_CONTENTION_PROFILE, MP_LOAD_REPORT_PROFILE, TREASURE_BLACK_HOLE_PROFILE, TREASURE_WEB_PROFILE,
)
from nebula.publication import PublishedTreasureReport
from nebula.treasure_inventory import TreasureLocation
from nebula.treasure_plan import load_treasure_plan
from nebula.treasure_setup import TreasureSetup, TreasureSetupError
from test_pilot_end_to_end import get_form, options, request


SEED = "b1" * 32
PLAN_NAME = "fichier-plan-prive-exemple.json"
CATALOGUE = (
    {"type": "ordinaire", "id": "statue-test", "nom": "statue", "adjectif": "ancien"},
    {"type": "special", "id": "diamant-test", "special": "petit_diamant"},
    {"type": "ordinaire", "id": "piece-0", "nom": "couronne", "adjectif": "adjectif-0"},
    {"type": "ordinaire", "id": "piece-1", "nom": "couronne", "adjectif": "adjectif-1"},
)


def plan_json(catalogue=CATALOGUE):
    return dumps({"version": "placement-tresors/1", "graine": SEED, "catalogue": list(catalogue)})


class RecipeTreasurePlanTests(TestCase):
    def test_cli_refuse_le_couple_incomplet_et_les_arguments_sans_repeter_les_valeurs(self):
        cases = (
            ["--profil", "tresors"],
            ["--profil", "tresors-trou-noir"],
            ["--profil", "chargements-mp-concurrents"],
            ["--profil", "rapport-chargements-mp"],
            ["--plan-tresors", PLAN_NAME],
            ["--profil", "v6", "--plan-tresors", PLAN_NAME],
            ["--profil", "tresors", "--plan-tresors", PLAN_NAME, "--plan-tresors", PLAN_NAME],
            ["--profil", "tresors-trou-noir", "--plan-tresors", PLAN_NAME, "--plan-tresors", PLAN_NAME],
            ["--profil", "chargements-mp-concurrents", "--plan-tresors", PLAN_NAME, "--plan-tresors", PLAN_NAME],
            ["--profil", "tresors", "--plan-tresors", PLAN_NAME, "valeur-privative-recette"],
        )
        for arguments in cases:
            with self.subTest(arguments=arguments), patch("examples.recette_multirole.load_treasure_plan") as load:
                err = self.assert_cli_refused(arguments)
                self.assertNotIn("valeur-privative-recette", err)
                load.assert_not_called()

    def test_cli_valide_avant_creation_et_refuse_neutrement_le_fichier_malforme_ou_absent(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / PLAN_NAME
            for profil in ("tresors", "tresors-trou-noir", "chargements-mp-concurrents", "rapport-chargements-mp"):
                with self.subTest(profil=profil):
                    arguments = ["--profil", profil, "--plan-tresors", str(path)]
                    path.write_text(plan_json()[:-2], encoding="utf-8")
                    error1 = self.assert_cli_refused(arguments)
                    path.unlink()
                    error2 = self.assert_cli_refused(arguments)
                    self.assertEqual(error1, error2)

    def test_plan_vide_explicite_et_couple_verifie_egalement_en_interne(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / PLAN_NAME
            path.write_text(plan_json(()), encoding="utf-8")
            with patch("examples.recette_multirole._serve") as serve:
                self.assertEqual(main(["--profil", "tresors", "--plan-tresors", str(path)]), 0)
                session = serve.call_args.args[0]
                self.assertEqual(session._profile, TREASURE_WEB_PROFILE)
                self.assertEqual(session._treasure_setup.catalogue, ())
        with self.assertRaises(TreasureSetupError), fictional_session(TREASURE_WEB_PROFILE):
            self.fail("Le profil exige un plan explicite.")
        with self.assertRaises(TreasureSetupError), fictional_session(treasure_setup=TreasureSetup((), SEED)):
            self.fail("Les profils antérieurs ne chargent aucun plan.")

    def test_cli_materiel_un_plan_lu_une_fois_apres_gel_et_reprise_sans_fichier(self):
        self.check_cli_launch("tresors", TREASURE_WEB_PROFILE)

    def test_cli_trou_noir_fige_le_profil_et_permet_un_depot_apres_reprise(self):
        self.check_cli_launch("tresors-trou-noir", TREASURE_BLACK_HOLE_PROFILE, confirm_order=True)

    def test_cli_chargements_concurrents_fige_le_profil_et_conserve_les_inventaires_prives(self):
        self.check_cli_launch("chargements-mp-concurrents", MP_CONTENTION_PROFILE, confirm_order=True)

    def test_cli_rapport_chargements_fige_le_profil_sans_plan_persistant(self):
        self.check_cli_launch("rapport-chargements-mp", MP_LOAD_REPORT_PROFILE, confirm_order=True)

    def check_cli_launch(self, selector, profile, *, confirm_order=False):
        with TemporaryDirectory() as folder:
            path = Path(folder) / PLAN_NAME
            path.write_text(plan_json(), encoding="utf-8")

            def serve(session, _stream):
                # Le fichier ne doit plus être nécessaire à partir de l'écoute.
                path.unlink()
                self.assertEqual(session._profile, profile)
                self.check_preparation_lancement_reprise(session, profile, confirm_order=confirm_order)

            with patch("examples.recette_multirole._serve", side_effect=serve) as mocked_serve, patch(
                "examples.recette_multirole.load_treasure_plan", wraps=load_treasure_plan,
            ) as load, redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
                self.assertEqual(main(["--profil", selector, "--plan-tresors", str(path)]), 0)
            load.assert_called_once_with(path)
            mocked_serve.assert_called_once()
            self.assertEqual((out.getvalue(), err.getvalue()), ("", ""))

    def assert_cli_refused(self, arguments):
        with patch("examples.recette_multirole.fictional_session") as new_session, patch(
            "examples.recette_multirole._serve",
        ) as serve, redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            with self.assertRaises(SystemExit) as caught:
                main(arguments)
        self.assertEqual(caught.exception.code, 2)
        self.assertEqual(out.getvalue(), "")
        stderr = err.getvalue()
        self.assertTrue(stderr)
        for private in (PLAN_NAME, SEED, "statue-test", "diamant-test"):
            self.assertNotIn(private, stderr)
        new_session.assert_not_called()
        serve.assert_not_called()
        return stderr

    def check_preparation_lancement_reprise(self, session, profile, *, confirm_order=False):
        apps = {role: _bound_to_host(session.for_role(role), 9876) for role in ROLES}

        def call(role, path, fields=None, expected="200 OK"):
            def local(environ, start):
                return apps[role]({**environ, "HTTP_HOST": "127.0.0.1:9876"}, start)

            status, _, page = request(local, path, "compte-externe", fields)
            self.assertEqual(status, expected, page)
            for private in (PLAN_NAME, SEED, "statue-test", "diamant-test", "recette-compte-"):
                self.assertNotIn(private, page)
            return page

        def preparation_order(role, operation, **overrides):
            form, html = get_form(call(role, "/preparation"), operation=operation)
            call(role, "/preparation", dict(form, **overrides), "303 See Other")
            return html

        self.assertEqual(session.command("etat"), "tour=0")
        with self.assertRaisesRegex(ValueError, "preparation_non_gelee"):
            session.command("lancer")
        self.assertIsNotNone(session._treasure_setup)
        self.assertFalse(session._path.exists())
        for role in ROLES:
            call(role, "/plan-tresors", expected="404 Not Found")
        for role, prefix, profession in (("joueur-a", "Aube", "empereur"), ("joueur-b", "Braise", "antiquaire")):
            entry, _ = get_form(call(role, "/inscription"))
            for rank in range(1, 4):
                entry.update({f"classe{rank}": profession, f"pseudonyme{rank}": f"{prefix} locale {rank}",
                              f"duree{rank}": "2"})
            call(role, "/inscription", entry, "303 See Other")
        preparation_order("admin", "generer", largeur=10, hauteur=1, mondes=10,
                          departs=2, trous=0, densite=0, graine=1229)
        preparation_order("admin", "verifier")
        form, html = get_form(call("arbitre", "/preparation"), operation="valider")
        starts = options(html, "depart1")
        self.assertEqual(starts, ["10", "9"])
        call("arbitre", "/preparation", dict(form, choix1=1, choix2=1, depart1=starts[0], depart2=starts[1]),
             "303 See Other")
        preparation_order("arbitre", "geler")
        self.assertFalse(session._path.exists())
        call("joueur-a", "/rapport", expected="404 Not Found")
        call("arbitre", "/lancer", expected="404 Not Found")
        with patch("examples.recette_multirole.provision_pilot", side_effect=TreasureSetupError(SEED)):
            with self.assertRaises(ValueError) as caught:
                session.command("lancer")
            self.assertEqual(str(caught.exception), "placement_tresors_indisponible")
        self.assertIsNotNone(session._treasure_setup)
        self.assertEqual(session.command("lancer"), "tour=1")
        self.assertIsNone(session._treasure_setup)
        with self.assertRaisesRegex(ValueError, "partie_deja_initialisee"):
            session.command("lancer")

        reports = tuple(session._game.report(ROLES[role][0], 0) for role in ("joueur-a", "joueur-b"))
        for report in reports:
            self.assertIs(type(report), PublishedTreasureReport)
        own_a, own_b = (report.own_treasures for report in reports)
        self.assertEqual(tuple((t.id, t.location, t.holder) for t in own_a),
                         (("piece-1", TreasureLocation.WORLD, "10"),))
        self.assertEqual(tuple((t.id, t.location, t.holder) for t in own_b),
                         (("piece-0", TreasureLocation.FLEET, "9-1"),))
        page_a = call("joueur-a", "/rapport?tour=0&monde=10")
        page_b = call("joueur-b", "/rapport?tour=0&monde=9")
        self.assertIn("Couronne adjectif-1", page_a)
        self.assertNotIn("Couronne adjectif-0", page_a)
        self.assertIn("Couronne adjectif-0", page_b)
        self.assertNotIn("Couronne adjectif-1", page_b)
        self.assertNotIn("Musée", page_b)
        state = session._game._read()[0]._turn(1).initial
        self.assertEqual(state.profile, profile)
        self.assertEqual(tuple((t.id, t.holder) for t in state.treasures),
                         (("diamant-test", "3"), ("piece-0", "9-1"), ("piece-1", "10"), ("statue-test", "3")))
        if confirm_order:
            local_orders = call("joueur-b", "/ordres?rapport=0&monde=9&tresor=piece-0")
            self.assertNotIn("Envoyer mes ordres", local_orders)
            unload, _ = get_form(local_orders, operation="ajouter", action=Action.UNLOAD_TREASURE.value)
            self.assertEqual(unload["sujet"], "piece-0")
            call("joueur-b", "/ordres", unload, "303 See Other")
            self.assertIn("Aucun reçu pour ce tour", call("joueur-b", "/depot"))
        self.assertEqual(session.command("reprendre"), "tour=1")
        self.assertIsNone(session._treasure_setup)
        self.assertEqual(session._game._read()[0]._turn(1).initial, state)
        self.assertEqual(tuple(session._game.report(ROLES[role][0], 0) for role in ("joueur-a", "joueur-b")), reports)
        self.assertEqual(call("joueur-a", "/rapport?tour=0&monde=10"), page_a)
        self.assertEqual(call("joueur-b", "/rapport?tour=0&monde=9"), page_b)
        if confirm_order:
            self.check_first_turn(session, call)

    def check_first_turn(self, session, call):
        complete = call("joueur-b", "/ordres")
        self.assertIn("Décharger Couronne adjectif-0 sur le monde 9", complete)
        check, _ = get_form(complete, field="verifier")
        self.assertIn("vue_integrale", check)
        dialog = call("joueur-b", "/depot", check)
        self.assertIn("1 ordre pour le tour 01", dialog)
        self.assertIn("Aucun reçu pour ce tour", call("joueur-b", "/depot"))
        confirm, _ = get_form(dialog, field="confirmation_envoi")
        call("joueur-b", "/depot", confirm, "303 See Other")
        account = ROLES["joueur-b"][0]
        self.assertEqual(session._game.receipt(account, 1).order_count, 1)
        self.assertEqual(session.command("clore"), "lot_gele=1")
        self.assertEqual(session.command("publier"), "attente_accord")
        approval, _ = get_form(call("arbitre", "/arbitrage?tour=1"), field="empreinte")
        call("arbitre", "/arbitrage", dict(approval, motif="Recette fictive"), "303 See Other")
        self.assertEqual(session.command("publier"), "publie")
        current = session._game.report(account, 1)
        self.assertEqual(tuple((t.id, t.location, t.holder) for t in current.own_treasures),
                         (("piece-0", TreasureLocation.WORLD, "9"),))
        self.assertIn("phase 10 · appliqué", call("joueur-b", "/rapport?tour=1&monde=9"))
        self.assertNotIn("Couronne adjectif-0", call("joueur-a", "/rapport?tour=1&monde=10"))
