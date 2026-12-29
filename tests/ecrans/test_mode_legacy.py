"""En mode Legacy, un seul texte porte tous les ordres du joueur, et il en change à tout moment sans rien perdre (NBL-D505)."""

from html import unescape
import re

from nebula.regles.orders import Action
from tests.ecrans import test_board_web
from tests.site.test_arbitre_et_historique import _bare


class LegacyCase(_bare(test_board_web.BoardTests)):
    def setUp(self):
        super().setUp()
        view = self.home().knowledge
        self.world = view.own_fleets[0].world
        self.fleets = [fleet.id for fleet in view.own_fleets]
        self.near = sorted(next(w.links for w in view.worlds if w.id == self.world))

    def choose(self, name="Ariane"):
        page = self.call("/carte", name=name)["body"]
        if 'id="texte"' in page:
            return page
        return self.call("/carte/mode", self.form(page, mode="legacy"), name=name)["body"]

    def text(self, page):
        return unescape(re.search(r'<textarea id="texte"[^>]*>\n(.*?)</textarea>', page, re.S)[1])

    def save(self, page, text, suite="", **options):
        fields = next(f for route, f in self.forms(page) if route == "/carte/texte")
        return self.call("/carte/texte", fields | {"texte": text, "suite": suite}, **options)

    def upload(self, page, content):
        fields = next(f for route, f in self.forms(page) if route == "/carte/importer")
        parts = [f'--XX\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()
                 if k != "fichier"]
        parts.append(b'--XX\r\nContent-Disposition: form-data; name="fichier"; filename="PARO0101.TXT"\r\n\r\n' + content + b"\r\n")
        return self.call("/carte/importer", b"".join(parts) + b"--XX--\r\n", kind="multipart/form-data; boundary=XX")

    def orders(self, name="Ariane"):
        """Les ordres du brouillon, tels que l'écran d'envoi les liste."""
        return re.findall(r'<article class="order-row"[^>]*>.*?</svg><p>(.*?)<', self.call("/envoi", name=name)["body"], re.S)


class LegacyTests(LegacyCase):
    def test_choisir_le_mode_montre_le_texte_pre_rempli(self):
        self.assertNotIn('id="texte"', self.call("/carte?voir=ordres")["body"])
        text = self.text(self.choose())
        self.assertIn(f"; Monde {self.world} (@M_{self.world}@)", text)
        self.assertIn(f"M_{self.world} C 30 ", text)
        self.assertIn("; Autres ordres (@M_0@)", text)
        page = self.call("/carte")["body"]  # Le choix est gardé ; la fiche du monde n'a plus de formulaires d'ordres.
        self.assertIn('id="texte"', page)
        self.assertNotIn('name="action"', page)
        self.assertNotIn('id="texte"', self.call("/carte", name="Bellatrix")["body"])
        self.assertEqual(self.orders(), [])

    def test_le_texte_enregistre_devient_les_ordres(self):
        page = self.choose()
        ship, other, *_ = self.fleets
        text = (self.text(page).replace(f"M_{self.world} C 30 ", f"; ma note\nm{self.world}c20vcf{ship}\nM {self.world} C 10 VP")
                .replace(f"F_{ship} -> ", f"F_{ship} -> {self.near[0]}") + f"\nF_{other} MM 99999\nF_99999 C MP\nblabla\nA : 99")
        saved = self.save(page, text)["body"]
        kept = self.text(saved)
        self.assertIn(f"; ma note\nm{self.world}c20vcf{ship}\n", kept)
        self.assertIn(f"F_{ship} MM {self.near[0]} ; F_{ship} -> {self.near[0]}", kept)
        for reason in ("4 lignes à corriger", f"Les mondes {self.world} et 99999 ne sont pas reliés",
                       "La flotte 99999 n’est pas à vous.", "n’est pas un ordre reconnu", "pas de joueur numéro 99"):
            self.assertIn(reason, saved)
        self.assertEqual(self.orders(), ["Construire 20 VC", "Construire 10 VP", f"Déplacer la flotte {ship}"])
        sending = self.call("/envoi")["body"]
        self.assertIn("4 lignes de votre texte ne partiront pas", sending)
        self.call("/envoi", self.form(sending, tour="1"))
        self.assertIn("4 lignes à corriger</small>", self.call("/carte")["body"])  # Sur le bouton d'envoi, orange.
        again = self.save(saved, kept)["body"]  # Enregistrer le même texte ne périme pas l'envoi.
        self.assertIn("orange", again)
        self.assertNotIn("Vous avez changé vos ordres depuis l’envoi", again)
        self.assertNotIn("Brouillon modifié", again)
        changed = self.save(again, "blabla")["body"]  # Le bouton dit la ligne à corriger ; l'onglet, l'envoi dépassé.
        self.assertIn("1 ligne à corriger</small>", changed)
        self.assertIn("La version 1 reste valable à la clôture", changed)

    def test_changer_de_mode_ne_perd_rien(self):
        page = self.call("/carte")["body"]
        self.call("/carte", self.form(page, action=Action.BUILD_VP.value) | {"quantite": "4"})
        page = self.choose()
        self.assertIn(f"M_{self.world} C 4 VP", self.text(page))
        text = self.text(page) + "\n; à garder\nM_1 bizarre\n" + f"M_{self.world} C 5 VI"
        back = self.save(page, text, suite="formulaires")["body"]
        self.assertNotIn('id="texte"', back)
        self.assertEqual(sorted(self.orders()), ["Construire 4 VP", "Construire 5 VI"])
        drop = next(f for _, f in self.forms(self.call("/envoi")["body"]) if f.get("operation") == "enlever")
        self.call("/carte", drop)
        text = self.text(self.choose())
        self.assertNotIn(f"M_{self.world} C 4 VP", text)
        for kept in ("; à garder", "M_1 bizarre", f"M_{self.world} C 5 VI"):
            self.assertIn(kept, text)

    def test_deux_lignes_contraires_ne_bloquent_pas_l_envoi(self):
        """Comme dans le programme d'origine : la première compte, sauf pour une posture, où c'est la dernière."""
        page, (ship, other, *_) = self.choose(), self.fleets
        ways = "\n".join(f"F_{ship} MM {world}" for world in ("99999", *self.near[:2]))
        text = f"M_{self.world} C 9 VC F_{ship}\n{ways}\nF_{other} P\nF_{other} G\nF_{ship} P\nF_{ship} P\nM_{self.world} C 0 VI"
        saved = self.save(page, text)["body"]
        for reason in ("Ne va pas avec la ligne 3, qui est gardée", "La ligne 6 dit autre chose et la remplace",
                       "Cet ordre est déjà écrit à la ligne 7.", "Le nombre doit être d’au moins 1."):
            self.assertIn(reason, saved)
        self.assertEqual(self.text(saved), text)
        self.assertIn(f"Du monde {self.world} au monde {self.near[0]}", self.call("/envoi")["body"])
        self.assertEqual(len(self.orders()), 4)
        self.assertIn("Ordres envoyés.", self.call("/envoi", self.form(self.call("/envoi")["body"], tour="1"))["body"])

    def test_enlever_l_ordre_garde_n_en_reveille_pas_un_autre(self):
        ship = self.fleets[0]
        self.save(self.choose(), f"; note\nF_{ship} P\nF_{ship} G")
        self.call("/carte", next(f for _, f in self.forms(self.call("/envoi")["body"]) if f.get("operation") == "enlever"))
        self.assertEqual(self.text(self.call("/carte")["body"]), "; note")
        self.assertEqual(self.orders(), [])

    def test_vider_le_texte_rend_le_pre_remplissage(self):
        page = self.save(self.choose(), f"M_{self.world} C 3 VI")["body"]
        self.assertEqual(self.text(page), f"M_{self.world} C 3 VI")
        self.assertIn("(@M_0@)", self.text(self.save(page, " \n")["body"]))
        self.assertEqual(self.orders(), [])

    def test_exporter_puis_importer(self):
        page = self.choose()
        fields = next(f for route, f in self.forms(page) if route == "/carte/texte")
        text = f"; été\nM_{self.world} C 3 VI"
        sent = self.call("/carte/exporter", fields | {"texte": text})
        self.assertEqual(sent["headers"]["Content-Disposition"], 'attachment; filename="ordres-essai-T01.txt"')
        self.assertEqual(sent["headers"]["Content-Type"], "text/plain; charset=utf-8")
        self.assertEqual(sent["body"], "\ufeff" + text.replace("\n", "\r\n"))
        self.assertEqual(self.orders(), [])  # Exporter n'enregistre rien.
        for content in (sent["body"].encode(), text.replace("\n", "\r\n").encode("windows-1252")):
            page = self.upload(self.save(self.choose(), "M_1 P")["body"], content)["body"]
            self.assertEqual(self.text(page), text)
            self.assertEqual(self.orders(), ["Construire 3 VI"])

    def test_un_fichier_qui_n_est_pas_des_ordres_ne_change_rien(self):
        page = self.save(self.choose(), f"M_{self.world} C 3 VI")["body"]
        for content in (b"", b"\0\1", b"[GENERAL]\nTour=3\n"):
            self.assertIn("Rien n’a changé", self.upload(page, content)["body"])
        self.assertIn("trop long", self.upload(page, b"; x\n" * 150_000)["body"])
        self.assertEqual(self.orders(), ["Construire 3 VI"])

    def test_un_texte_refuse_revient_a_l_ecran(self):
        page = self.choose()
        self.save(page, f"M_{self.world} C 3 VI")
        late = self.save(page, "; mon texte\nM_1 P")["body"]  # Page restée sur un brouillon dépassé.
        self.assertIn("Vos ordres ont changé entre-temps", late)
        self.assertEqual(self.text(late), "; mon texte\nM_1 P")
        self.assertEqual(self.orders(), ["Construire 3 VI"])
        self.assertEqual(self.text(self.save(late, "; mon texte\n")["body"]), "; mon texte\n")  # Un second essai passe.
        self.now = test_board_web.FIRST
        closed = self.save(self.choose(), "; trop tard")["body"]
        self.assertIn("Le tour est clos", closed)
        self.assertEqual(self.text(closed), "; trop tard")

    def test_un_joueur_se_nomme_par_son_numero_ou_son_pseudonyme(self):
        with self.met("Ariane", "Bellatrix"):
            page = self.choose()
            number = re.search(r"Joueurs que vous pouvez nommer : (\d+) = Bellatrix\n", self.text(page))[1]
            self.assertIn(f"n° {number} · ", self.call("/joueurs")["body"])
            others = {str(n) for n in range(1, 8)} - {number}
            text = self.text(self.save(page, f"A : {number}\n@C : bellatrix\nE : Deneb\nN : {min(others)}")["body"])
            who = f"{number} ; Bellatrix"
            self.assertEqual(text.split("\n"), [f"A : {number}", f"C : {who} ; @C : bellatrix", f"CP : {who}", f"DP : {who}",
                                                "E : Deneb", f"N : {min(others)}"])
            page = self.call("/carte?voir=ordres")["body"]
            self.assertIn("Vous ne connaissez pas de joueur « Deneb ».", page)
            self.assertIn(f"Vous ne connaissez pas de joueur numéro {min(others)}.", page)  # Son nom reste secret.
            self.assertEqual(len(self.orders()), 4)

    def test_modifier_ailleurs_un_chargement_additionne(self):
        """Sans la première ligne, le reste de l'addition donnerait un ordre que le joueur n'a plus."""
        ship = self.fleets[0]
        self.save(self.choose(), f"; note\nF_{ship} C 3 MP\nF_{ship} C 2 MP")
        self.assertEqual(len(self.orders()), 1)
        self.assertIn(f"flotte {ship} · 5", self.call("/envoi")["body"])
        self.call("/carte", next(f for _, f in self.forms(self.call("/envoi")["body"]) if f.get("operation") == "enlever"))
        self.assertEqual(self.text(self.call("/carte")["body"]), "; note")

    def test_un_texte_tres_long_reste_rapide(self):
        """Lignes en trop signalées, sans calcul qui s'emballe."""
        text = "\n".join(f"F_{self.fleets[0]} {'PG'[n % 2]}" for n in range(2_500))
        page = self.save(self.choose(), text)["body"]
        self.assertIn("2499 lignes à corriger", page)
        self.assertEqual(len(self.orders()), 1)

    def test_le_texte_ne_se_lit_que_par_son_auteur(self):
        page = self.choose()
        self.save(page, "; secret")
        self.assertNotIn("secret", self.choose("Bellatrix"))
        fields = next(f for route, f in self.forms(page) if route == "/carte/texte")
        self.assertIn("Vos ordres ont changé", self.call("/carte/texte", fields | {"texte": "; x"}, name="Bellatrix")["body"])
        self.assertIn("périmée", self.call("/carte/mode", {"jeton": "faux", "mode": "legacy"}, name="Deneb")["body"])
