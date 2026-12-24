"""Le plan JSON local a la même validation que le catalogue Python."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from nebula.treasure_plan import load_treasure_plan
from nebula.treasure_scores import SpecialTreasure
from nebula.treasure_setup import (
    TREASURE_SETUP_VERSION, OrdinaryTreasureSpec, SpecialTreasureSpec, TreasureSetup, TreasureSetupError,
)


SEED = "c8" * 32
OBJECT = {"type": "ordinaire", "id": "épée-réservée", "nom": "épée", "adjectif": "brillant"}
SPECIAL = {"type": "special", "id": "diamant-local", "special": "petit_diamant"}


def document(catalogue=None, **updates):
    return {"version": TREASURE_SETUP_VERSION, "graine": SEED,
            "catalogue": [OBJECT, SPECIAL] if catalogue is None else catalogue, **updates}


class TreasurePlanTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "nom-de-fichier-privé.json"

    def write(self, raw):
        self.path.write_text(raw, encoding="utf-8")

    def refused(self):
        with self.assertRaisesRegex(TreasureSetupError, "^plan_tresors_invalide$") as error:
            load_treasure_plan(self.path)
        self.assertTrue(error.exception.__suppress_context__)
        self.assertNotIn(SEED, str(error.exception))
        self.assertNotIn(self.path.name, str(error.exception))

    def test_charge_les_deux_familles_et_ne_place_rien(self):
        self.write(json.dumps(document(), ensure_ascii=False))
        plan = load_treasure_plan(str(self.path))
        self.assertEqual(plan, TreasureSetup((
            OrdinaryTreasureSpec("épée-réservée", "épée", "brillant"),
            SpecialTreasureSpec("diamant-local", SpecialTreasure.SMALL_DIAMOND),
        ), SEED))
        self.assertNotIn(SEED, repr(plan))
        self.assertNotIn("diamant-local", repr(plan))

    def test_catalogue_vide_explicite_differe_de_la_cle_absente(self):
        self.write(json.dumps(document([])))
        self.assertEqual(load_treasure_plan(self.path).catalogue, ())
        data = document()
        del data["catalogue"]
        self.write(json.dumps(data))
        self.refused()

    def test_cle_dupliquee_refusee_a_la_racine_et_dans_une_piece(self):
        raw = json.dumps(document())
        duplicates = (raw.replace('"graine":', f'"graine":"{SEED}","graine":'),
                      raw.replace('"nom":', '"nom":"épée","nom":'))
        for index, content in enumerate(duplicates):
            with self.subTest(index=index):
                self.write(content)
                self.refused()

    def test_refuse_extras_types_et_catalogues_invalides(self):
        bad = (
            [],
            document(version="placement-tresors/9"),
            document(graine=SEED.upper()),
            document(graine=None),
            document(inconnu="ne-pas-imprimer"),
            document({"id": "pas-une-liste"}),
            document([None]),
            document([dict(OBJECT, holder="départ-prive")]),
            document([dict(OBJECT, id=True)]),
            document([dict(OBJECT, nom="EPEE")]),
            document([OBJECT, OBJECT]),
            document([OBJECT, dict(OBJECT, id="autre")]),
            document([SPECIAL, dict(SPECIAL, id="autre")]),
            document([dict(SPECIAL, special="chose")]),
            document([dict(SPECIAL, special=["petit_diamant"])]),
        )
        for index, data in enumerate(bad):
            with self.subTest(index=index):
                self.write(json.dumps(data))
                self.refused()

    def test_refuse_flux_corrompus_et_surrogat_echappe(self):
        self.refused()  # Le chemin n'existe pas.
        for raw in ("", "{", "NaN", json.dumps(document([dict(OBJECT, nom="\ud800")])),
                    "[" * 1300 + "0" + "]" * 1300):
            self.write(raw)
            self.refused()
        self.path.write_bytes(b"\x80")
        self.refused()
