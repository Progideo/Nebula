"""Un monde neutre pris au poids 5 sert dès les poids 6 et 7, avec ses industries actives (NBL-D507 et NBL-D508).

La carte : N, neutre, est relié à A (Ana, Empereur) et à B (Bob, Empereur). Ana y envoie dix habitants.
"""

from dataclasses import replace
import json
import unittest

from nebula.ecrans.report_html import industries_text
from nebula.partie.checkpoint_format import encode_record, read_value
from nebula.partie.known_worlds import WorldIntel
from nebula.partie.order_choices import choices
from nebula.partie.order_prefill import PrefillFacts, prefill
from nebula.partie.order_review.review import validate
from nebula.partie.projection import project_report
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet, FrozenOrders, World
from tests.aides.parties import etat, joueur, resoudre, tirages, vue


def partie(*flottes, **neutre):
    """N a 10 habitants, 8 industries, 20 MP et 9 VI, sauf ce que l'essai change."""
    n = World("N", ("A", "B"), (2, 1), None, 10, 60, 8, 20, 0, 0, 9)
    return etat("essai", 5, "r", COMPLETE_PROFILE, 20, (joueur("Ana"), joueur("Bob")),
                (World("A", ("N",), (1, 1), "Ana", 40, 100, 20, 30, 0, 0, 0),
                 World("B", ("N",), (3, 1), "Bob", 40, 100, 20, 30, 0, 0, 0), replace(n, **neutre)),
                (Fleet("FA", "Ana", "A", 1, 0, 0), *flottes))


def ordre(action, subject, target=None, amount=None, player="Ana"):
    return Order(f"{action.value}-{player}", player, action, subject, target, amount)


def arrivee(player="Ana", depuis="A", amount=10):
    return ordre(Action.EMIGRATE, depuis, "N", amount, player)


def jouer(state, *orders):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), tirages(1))


def monde(result, ident="N"):
    return next(w for w in result.final.worlds if w.id == ident)


def motifs(result):
    return {o.id: o.reason for o in result.outcomes if not o.applied}


CONVERTIR = ordre(Action.CONVERT_VI_TO_INDUSTRY, "N", amount=2)
CONSTRUIRE = ordre(Action.BUILD_INDUSTRY, "N", amount=2)


class EngineTests(unittest.TestCase):
    def test_vi_changes_en_industries_apres_une_emigration(self):
        """Quatre VI par industrie pour l'Empereur : 2 industries de plus, un seul VI reste."""
        for population in (10, 0):
            taken = monde(jouer(partie(population=population), arrivee(), CONVERTIR))
            self.assertEqual((taken.owner, taken.industries, taken.vi), ("Ana", 10, 1), population)

    def test_construire_avec_les_industries_actives_du_monde_pris(self):
        """Quatre UP par industrie : 8 actives en paient deux et 8 MP ; 3 actives n'en paient aucune."""
        taken = monde(jouer(partie(active=8), arrivee(), CONSTRUIRE))
        self.assertEqual((taken.industries, taken.mp), (10, 12))
        result = jouer(partie(active=3), arrivee(), CONSTRUIRE)
        self.assertEqual((monde(result).industries, monde(result).mp), (8, 20))
        self.assertEqual(motifs(result), {CONSTRUIRE.id: "budget_du_poids_1_insuffisant"})

    def test_un_ordre_trop_grand_est_ramene_a_ce_que_le_monde_peut(self):
        taken = monde(jouer(partie(), arrivee(), replace(CONVERTIR, amount=5)))
        self.assertEqual((taken.industries, taken.vi), (10, 1))

    def test_sans_la_prise_l_ordre_reste_sans_effet(self):
        """Bob envoie plus d'habitants : l'ordre d'Ana est sans effet, celui de Bob s'exécute."""
        bob = ordre(Action.CONVERT_VI_TO_INDUSTRY, "N", amount=1, player="Bob")
        result = jouer(partie(), arrivee(amount=5), CONVERTIR, arrivee("Bob", "B", 12), bob)
        self.assertEqual((monde(result).owner, monde(result).industries, monde(result).vi), ("Bob", 9, 5))
        self.assertEqual(motifs(result), {CONVERTIR.id: "possession_requise"})

    def test_un_monde_neutre_subit_le_blocage(self):
        """8 industries, 3 VI en défendent 6 ; de 10 VC en guerre, 4 bloquent. Les VC neutres défendent aussi."""
        def actives(*flottes, **neutre):
            return monde(jouer(partie(*flottes, **neutre))).active

        assaut = Fleet("FB", "Bob", "N", 10, 0, 0, False)
        self.assertEqual(actives(vi=3), 8)
        self.assertEqual(actives(assaut, vi=3), 4)
        self.assertEqual(actives(replace(assaut, peaceful=True), vi=3), 8)
        self.assertEqual(actives(assaut, Fleet("FN", None, "N", 3, 0, 0, False), vi=3), 7)


class DepositTests(unittest.TestCase):
    def codes(self, state, *orders, severity="erreur"):
        view, foreign = vue(replace(state, fleets=(*state.fleets, Fleet("F2", "Ana", "N", 1, 0, 0))), "Ana")
        active = next(w.active for w in state.worlds if w.id == "N")
        view = replace(view, worlds=tuple(replace(w, active=active) if w.id == "N" else w for w in view.worlds))
        review = validate(view, COMPLETE_PROFILE, orders, foreign_fleets=foreign, own_role="empereur")
        return {d.code for d in review.diagnostics if d.severity == severity}

    def test_accepte_avec_un_avertissement_quand_le_lot_peut_prendre_le_monde(self):
        for industrie in (CONVERTIR, CONSTRUIRE):
            self.assertEqual(self.codes(partie(active=8), arrivee(), industrie), set())
            self.assertIn("industrie_si_le_monde_est_pris",
                          self.codes(partie(active=8), arrivee(), industrie, severity="condition"))
            self.assertEqual(self.codes(partie(active=8), industrie), {"industrie_monde_non_possede"})

    def test_refuse_plus_que_le_rapport_ne_promet(self):
        self.assertEqual(self.codes(partie(active=8), arrivee(), replace(CONVERTIR, amount=3)),
                         {"vi_de_conversion_insuffisants"})
        self.assertEqual(self.codes(partie(active=4), arrivee(), CONSTRUIRE), {"budget_connu_insuffisant"})

    def test_les_vi_du_monde_pris_peuvent_tirer(self):
        tir = ordre(Action.FIRE_VI, "N", "FB")
        state = partie(Fleet("FB", "Bob", "N", 1, 0, 0))
        self.assertEqual(self.codes(state, arrivee(), tir), set())
        self.assertEqual(self.codes(state, tir), {"tir_des_protections_monde_non_possede"})
        self.assertEqual(motifs(jouer(state, arrivee(), tir)), {})


class ReportTests(unittest.TestCase):
    def setUp(self):
        state = partie(Fleet("F2", "Ana", "N", 10, 0, 0, False), vi=3)
        self.result = jouer(state, ordre(Action.MOVE, "FA", "N"))
        self.report = project_report(self.result, vue(state, "Ana")[0])
        self.world = next(w for w in self.report.knowledge.worlds if w.id == "N")

    def test_les_industries_actives_de_tout_monde_vu(self):
        self.assertIsNone(self.world.details.owner)
        self.assertEqual((monde(self.result).active, self.world.active), (4, 4))
        self.assertEqual(industries_text(self.world), "4 / 8")
        self.assertIn("[I=4/8]=3", prefill(self.report, PrefillFacts(6, car=1, start="A", origins={}, names=())))

    def test_les_ordres_d_industrie_se_preparent_sur_un_monde_neutre(self):
        offered = {choice.action for choice in choices(self.report.knowledge, "N", COMPLETE_PROFILE)}
        self.assertLessEqual({Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY}, offered)
        self.assertNotIn(Action.BUILD_VI, offered)
        old = replace(self.report.knowledge, worlds=tuple(
            replace(w, seen_turn=w.seen_turn - 1) if w.id == "N" else w for w in self.report.knowledge.worlds))
        self.assertEqual({choice.action for choice in choices(old, "N", COMPLETE_PROFILE)} & {
            Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY}, {Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY})

    def test_un_rapport_d_avant_se_relit_a_l_identique(self):
        old = replace(self.world, active=None)
        written = json.loads(json.dumps(old, default=encode_record))
        self.assertNotIn("active", written)
        self.assertEqual(read_value(WorldIntel, written), old)
        self.assertEqual(read_value(WorldIntel, json.loads(json.dumps(self.world, default=encode_record))), self.world)
        self.assertEqual(industries_text(old), "8")


if __name__ == "__main__":
    unittest.main()
