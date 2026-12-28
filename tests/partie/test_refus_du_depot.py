"""Les refus au dépôt : un ordre que la carte publiée ne permet pas est refusé tout de suite, avec son motif.

La carte : Ana possède A (robotisé dans certains cas) et a deux flottes, FA au-dessus de A et GA au-dessus de B, le monde
de Bob. C est voisin de A et jamais visité. FV est une flotte vide d'Ana, au-dessus de B.
"""

import unittest
from dataclasses import replace

from nebula.ecrans.draft_html import weight_one_notice
from nebula.ecrans.order_labels import order_label
from nebula.partie.order_review.exposure import WeightOneExposure
from nebula.partie.order_review.review import validate
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order, Profile, RouteOrder
from nebula.regles.state import Fleet, World
from tests.aides.parties import etat, joueur, vue

A = World("A", ("B", "C"), (1, 1), "Ana", 20, 50, 10, 30, 0, 2, 3)
B = World("B", ("A",), (2, 1), "Bob", 20, 50, 10, 30, 0, 2, 2)
C = World("C", ("A",), (3, 1), None, 0, 50, 0, 0, 0, 0)
FA, GA = Fleet("FA", "Ana", "A", 3, 1, 0), Fleet("GA", "Ana", "B", 4, 1, 0, False)
FV, FB = Fleet("FV", "Ana", "B", 0, 0, 0), Fleet("FB", "Bob", "B", 2, 0, 0)


def refus(*orders, role="empereur", profile=COMPLETE_PROFILE):
    """Motifs des refus d'un lot d'ordres d'Ana, sans les simples avertissements."""
    state = etat("essai", 2, "r2", COMPLETE_PROFILE, 20, (joueur("Ana", role), joueur("Bob")), (A, B, C),
                 (FA, GA, FV, FB))
    view, foreign = vue(state, "Ana")
    review = validate(replace(view, encounters=("Bob",)), profile, orders, foreign_fleets=foreign, own_role=role)
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


def ordre(action, subject, target=None, amount=None, ident="o"):
    return Order(ident, "Ana", action, subject, target, amount)


REFUS = (
    # Flottes et mondes d'autrui, ou inconnus.
    (ordre(Action.SET_PEACE, "FB"), "posture_flotte_non_possedee"),
    (ordre(Action.GIFT_FLEET, "inconnue", "Bob"), "ordre_de_cadeau_invalide"),
    (ordre(Action.GIFT_WORLD, "inconnu", "Bob"), "monde_a_offrir_indisponible"),
    (ordre(Action.PLUNDER_WORLD, "inconnu"), "monde_a_piller_indisponible"),
    (ordre(Action.SUPPRESS_AMBUSH, "inconnu"), "annulation_embuscade_monde_non_possede"),
    (ordre(Action.DECLARE_JIHAD, "Ana", "Zoé"), "cible_de_jihad_non_autorisee"),
    (ordre(Action.LOAD_TREASURE, "T1", "inconnue"), "flotte_destinataire_indisponible"),
    (ordre(Action.UNLOAD_TREASURE, "T1"), "tresor_a_decharger_indisponible"),
    # Sondages : seulement vers un monde relié, depuis chez soi ou depuis sa flotte.
    (ordre(Action.PROBE_VC, "GA", "C"), "sondage_flotte_ou_liaison_non_autorisee"),
    (ordre(Action.PROBE_VP, "B", "A"), "sondage_monde_ou_liaison_non_autorise"),
    # Production : seulement sur son monde.
    (ordre(Action.BUILD_VP, "B", None, 1), "construction_source_ou_flotte_non_autorisee"),
    (ordre(Action.BUILD_VC, "A", "GA", 1), "construction_source_ou_flotte_non_autorisee"),
    (ordre(Action.RESEARCH_DEP, "B", None, 1), "recherche_monde_non_possede"),
    (ordre(Action.RAISE_POPULATION_CAP, "B", None, 1), "agrandissement_monde_non_possede"),
    (ordre(Action.BUILD_INDUSTRY, "B", None, 1), "industrie_monde_non_possede"),
    (ordre(Action.SPY, "B", "5", 1), "espionnage_monde_non_possede"),
    (ordre(Action.BUILD_VP, "A", None, 11), "budget_connu_insuffisant"),
    (ordre(Action.EMIGRATE, "B", "A", 1), "source_ou_liaison_non_autorisee"),
    # Transferts : au même endroit, dans la limite du stock.
    (ordre(Action.TRANSFER_VC, "FA", "GA", 1), "transfert_vaisseaux_ou_orbite_non_autorise"),
    (ordre(Action.TRANSFER_VC, "GA", "FV", 5), "vc_de_transfert_insuffisants"),
    (ordre(Action.TRANSFER_VC_TO_VI, "GA", None, 1), None),  # Permis : renforcer le monde d'un autre joueur.
    (ordre(Action.TRANSFER_VI_TO_FLEET, "A", "GA", 1), "transfert_vaisseaux_ou_orbite_non_autorise"),
    (ordre(Action.TRANSFER_VI_TO_FLEET, "A", "FA", 9), "vi_connus_insuffisants"),
    (ordre(Action.VP_TO_VI, "A", None, 9), "vp_connus_insuffisants"),
    (ordre(Action.CONVERT_VC_TO_VT, "FA", None, 1), "transformation_vt_non_autorisee"),
    # Tirs : cible au même endroit, et au moins un vaisseau pour tirer.
    (ordre(Action.FIRE, "FA", "FB"), "tir_flottes_ou_orbite_non_autorise"),
    (ordre(Action.FIRE, "FV", "FB"), "flotte_vide_pour_tir"),
    (ordre(Action.FIRE_PROTECTIONS, "inconnue"), "tir_protections_ou_orbite_non_autorise"),
    (ordre(Action.FIRE_PROTECTIONS, "FV"), "flotte_vide_pour_tir"),
    (ordre(Action.FIRE_POPULATIONS, "inconnue"), "tir_monde_ou_orbite_non_autorise"),
    (ordre(Action.FIRE_INDUSTRIES, "FV"), "flotte_vide_pour_tir"),
    (ordre(Action.FIRE_VI, "B", "FB"), "tir_des_protections_monde_non_possede"),
    (ordre(Action.FIRE_VI, "A", "FB"), "tir_flottes_ou_orbite_non_autorise"),
    # Bombes et robots.
    (ordre(Action.BUILD_BOMB, "inconnue"), "bombe_flotte_invalide"),
    (ordre(Action.DROP_BOMB, "GA"), "bombe_absente"),
    (ordre(Action.ROBOT_ATTACK, "inconnue", None, 2), "attaque_robots_flotte_ou_orbite_non_autorisee"),
    (ordre(Action.ROBOT_ATTACK, "GA", None, 3), "robots_quantite_non_multiple"),
    (ordre(Action.MEVA, "inconnue", "CM", 1), "meva_flotte_ou_monde_non_autorise"),
)


class RefusTests(unittest.TestCase):
    def test_chaque_refus_a_son_motif(self):
        for order, code in REFUS:
            with self.subTest(action=order.action.value, sujet=order.subject):
                found = refus(order)
                if code is None:
                    self.assertEqual(found, set())
                else:
                    self.assertIn(code, found)

    def test_ordres_en_double(self):
        bombs = (ordre(Action.BUILD_BOMB, "FA", ident="a"), ordre(Action.BUILD_BOMB, "FA", ident="b"))
        self.assertIn("constructions_de_bombe_multiples", refus(*bombs))
        probes = tuple(ordre(Action.PROBE_VC, "FA", "C", ident=str(i)) for i in range(4))
        self.assertIn("vc_de_sondage_insuffisants", refus(*probes))
        probes = tuple(ordre(Action.PROBE_VP, "A", "C", ident=str(i)) for i in range(3))
        self.assertIn("vp_de_sondage_insuffisants", refus(*probes))

    def test_les_robots_sont_reserves_au_robotron(self):
        build = ordre(Action.BUILD_ROBOTS, "A", None, 1)
        self.assertIn("robots_reserves_au_robotron", refus(build))
        self.assertEqual(refus(build, role="robotron"), set())
        self.assertIn("robots_monde_non_possede", refus(ordre(Action.BUILD_ROBOTS, "B", None, 1), role="robotron"))
        self.assertIn("robots_monde_humain", refus(ordre(Action.ROBOTS_TO_VI, "A", None, 2), role="robotron"))
        self.assertIn("emigration_robots_monde_humain", refus(ordre(Action.EMIGRATE_ROBOTS, "A", "C", 1), role="robotron"))

    def test_une_variante_inconnue_est_refusee(self):
        self.assertEqual(refus(profile=Profile(slice="ancienne/1")), {"profil_hors_tranche"})


class LibellesTests(unittest.TestCase):
    """Le carnet décrit chaque ordre en français, avec le nom du monde ou de la flotte."""

    def test_libelles(self):
        state = etat("essai", 2, "r2", COMPLETE_PROFILE, 20, (joueur("Ana"), joueur("Bob")), (A, B, C), (FA, GA, FB))
        view, _ = vue(state, "Ana")
        for order, text in (
            (RouteOrder("r", "Ana", Action.ROUTE, "FA", path=("B", "A")), "Itinéraire FA · A → B → A"),
            (ordre(Action.EMIGRATE_ROBOTS, "A", "B", 3), "Émigrer 3 robots de A vers B"),
            (ordre(Action.ROBOTS_TO_VC, "A", "FA", 4), "de A vers la flotte FA · 4 robots"),
        ):
            with self.subTest(text=text):
                self.assertIn(text, order_label(view, order))

    def test_budget_au_pire(self):
        self.assertEqual(weight_one_notice(WeightOneExposure("A", 10, 4, 9, ("o",))),
                         "Monde A : au pire 4 UP à la phase 1 pour 9 UP demandées (budget publié : 10 UP).")


if __name__ == "__main__":
    unittest.main()
