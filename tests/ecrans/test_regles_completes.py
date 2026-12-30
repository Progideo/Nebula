"""Les règles complètes et l'histoire du jeu disent ce que joue le moteur, et ne laissent aucun lien mort (NBL-D518)."""

from fractions import Fraction
from html import unescape
from pathlib import Path
import re
import unittest

from nebula.ecrans import rulebook
from nebula.ecrans.help import public_help
from nebula.ecrans.rulebook import READINGS
from nebula.partie.order_text import State, read_line
from nebula.regles.conversion import faith_probabilities, standing_faiths
from nebula.regles.duel import NavalForce, resolve_exchange, shot_loss
from nebula.regles.orders import CATALOGUE, CRUEL_TURNS, Action
from nebula.site.lobby_texts import THING

TEXTS = Path(rulebook.__file__).parent / "textes"
RULES, HISTORY = READINGS["/regles"].body, READINGS["/histoire"].body


def source(name):
    return (TEXTS / name).read_text("utf-8")


class LongPageTests(unittest.TestCase):
    def test_chaque_lien_interne_mene_quelque_part(self):
        for body in (RULES, HISTORY):
            targets = re.findall(r'id="([^"]+)"', body)
            self.assertEqual(len(targets), len(set(targets)))
            self.assertLessEqual(set(re.findall(r'href="#([^"]+)"', body)), set(targets))
        self.assertLessEqual({link for body in (RULES, HISTORY) for link in re.findall(r'href="([a-z]+)"', body)},
                             {path[1:] for path in READINGS})

    def test_aucun_repere_ne_reste_dans_la_page(self):
        self.assertNotIn("<!--", RULES + HISTORY)

    def test_aucune_adresse_de_courriel(self):
        self.assertIsNone(re.search(r"[\w.]+@[\w.]+", RULES + HISTORY))

    def test_les_effets_de_la_chose_restent_a_decouvrir(self):
        for text in (THING, public_help(), RULES):
            self.assertRegex(text, "capric")
            self.assertNotRegex(text, "un tour sur deux")

    def test_aucun_lien_vers_le_programme_d_origine(self):
        self.assertNotIn("gitlab", RULES + HISTORY)

    def test_les_auteurs_et_les_sources_sont_cites(self):
        for name in ("Olivier Gangloff", "Damien Leveugle", "S. Charlier", "Christian Aveneau"):
            self.assertIn(name, RULES)
            self.assertIn(name, HISTORY)
        for name in ("Rick Loomis", "Robert Cayot", "YeDo", "Ludimail"):
            self.assertIn(name, HISTORY)


class OrderTests(unittest.TestCase):
    def test_chaque_ordre_est_explique_dans_un_chapitre_avec_ses_deux_saisies(self):
        shown = [name for path in TEXTS.glob("regles-*.html")
                 for names in re.findall(r"<!--ordres ([^>]+?)-->", path.read_text("utf-8")) for name in names.split()]
        self.assertEqual(sorted(shown), sorted(action.name for action in CATALOGUE))
        rows = re.findall(r'<tr><th scope="row">[^<]+</th><td>([^<]+)</td><td><code>([^<]+)</code></td></tr>', RULES)
        self.assertLessEqual({rule.historical for rule in CATALOGUE.values()}, {unescape(text) for _, text in rows})

    def test_les_exemples_de_texte_se_lisent(self):
        examples = re.findall(r'<code class="ordre">([^<]+)</code>', RULES)
        examples += re.search(r'<pre class="ordres">([^<]+)</pre>', RULES)[1].splitlines()
        self.assertGreater(len(examples), 10)
        for line in map(unescape, examples):
            with self.subTest(line=line):
                self.assertIn(read_line(line).state, (State.ORDER, State.SHORTCUT))

    def test_l_endroit_du_formulaire(self):
        places = {Action.EMIGRATE: "Le monde, « Population »", Action.PLUNDER_WORLD: "Le monde, « Autres ordres du monde »",
                  Action.FIRE: "La flotte en orbite", Action.DECLARE_ALLY: "Joueurs, « Déclarations et cadeaux »",
                  Action.MOVE: "La flotte, « Déplacer »", Action.LOAD_TREASURE: "Le monde, « Trésors »"}
        for action, place in places.items():
            self.assertEqual(rulebook._form_place(action), place)


class ExampleTests(unittest.TestCase):
    """Les exemples chiffrés des textes, recalculés par le moteur."""

    def test_l_echange_de_tirs_et_la_fuite(self):
        text = source("regles-6-relations.html")
        a = NavalForce(18, 0, 0, vc_attack=67, vc_defence=90, car=1)
        b = NavalForce(4, 13, 12, vc_attack=55, vc_defence=100, car=2)
        duel = resolve_exchange(a, b, b_fires=True)
        self.assertEqual((duel.at_b.hit, duel.at_b.vc_lost + duel.at_b.vt_lost, duel.at_b.cargo_lost), (13, 15, 8))
        self.assertEqual((duel.at_a.hit, duel.at_a.vc_lost), (7, 7))
        self.assertEqual(shot_loss(a, b, fleeing=True), 8)
        for words in ("donc 13 fois", "donc 15 vaisseaux, et garde 2 VT et 4 MP", "donc 7 VC", "donc 8 vaisseaux"):
            self.assertIn(words, text)

    def test_le_conflit_de_foi(self):
        self.assertEqual(dict(faith_probabilities({"a": 60, "b": 40})), {"a": Fraction(7, 10), "b": Fraction(3, 10)})
        left = standing_faiths({"a": 10, "b": 5, "c": 3})
        self.assertEqual({name: round(100 * p) for name, p in faith_probabilities(left)}, {"a": 83, "b": 17})
        self.assertIn("environ 83 % et 17 %", source("regles-5-classes.html"))

    def test_la_duree_d_une_partie_cruel(self):
        self.assertIn(f"{CRUEL_TURNS} tours, connus de tous", source("regles-8-modes.html"))


if __name__ == "__main__":
    unittest.main()
