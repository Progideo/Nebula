from dataclasses import replace
from itertools import permutations
import unittest

from nebula.duel import NavalForce
from nebula.fleet_volley import DirectShot, FleetLoss, VolleyOutsideSlice, resolve_fleet_volley


def fleet(vc, *, vt=0, cargo=0, attack=50, defence=100, car=1):
    return NavalForce(vc, vt, cargo, attack, defence, car)


class FleetVolleyTests(unittest.TestCase):
    def test_cycle_uses_initial_fleets_and_a_destroyed_fleet_still_fires(self):
        forces = {"A": fleet(2), "B": fleet(6), "C": fleet(12)}
        shots = (DirectShot("A", "B"), DirectShot("B", "C"), DirectShot("C", "A"))
        result = resolve_fleet_volley(forces, shots)
        self.assertEqual(result.remaining, (("A", fleet(0)), ("B", fleet(5)), ("C", fleet(9))))
        self.assertEqual(result.losses, (FleetLoss("A", 2, 0, 0), FleetLoss("B", 1, 0, 0), FleetLoss("C", 3, 0, 0)))
        for ordering in permutations(shots):
            self.assertEqual(resolve_fleet_volley(dict(reversed(tuple(forces.items()))), ordering), result)
        self.assertEqual(forces, {"A": fleet(2), "B": fleet(6), "C": fleet(12)})

    def test_converging_focus_and_simultaneous_retaliation(self):
        forces = {"A": fleet(2), "B": fleet(8), "C": fleet(0, vt=10)}
        shots = (DirectShot("A", "B"), DirectShot("C", "B"), DirectShot("B", "A"))
        result = resolve_fleet_volley(forces, shots)
        # A touche 1 et C touche 3 : les deux arrondis laissent ces nombres.
        # B perd donc 4 VC, mais ses 8 VC initiaux touchent 4 fois et vident A.
        self.assertEqual(result.remaining, (("A", fleet(0)), ("B", fleet(4)), ("C", fleet(0, vt=10))))
        self.assertEqual(result.losses, (FleetLoss("A", 2, 0, 0), FleetLoss("B", 4, 0, 0)))
        for ordering in permutations(shots):
            self.assertEqual(resolve_fleet_volley(forces, ordering), result)

    def test_focus_is_bounded_by_stock_without_claims_by_shooter(self):
        forces = {"A": fleet(8), "B": fleet(4), "C": fleet(6)}
        shots = (DirectShot("A", "B"), DirectShot("C", "B"))
        result = resolve_fleet_volley(forces, shots)
        self.assertEqual(result.losses, (FleetLoss("B", 4, 0, 0),))
        self.assertEqual(dict(result.remaining)["B"], fleet(0))

    def test_one_shooter_per_target_preserves_the_official_miria_gaskor_example(self):
        left = fleet(18, attack=67, defence=90)
        right = fleet(4, vt=13, cargo=12, attack=55, car=2)
        result = resolve_fleet_volley({"Miria": left, "Gaskor": right},
                                     (DirectShot("Miria", "Gaskor"), DirectShot("Gaskor", "Miria")))
        self.assertEqual(result.remaining, (("Gaskor", replace(right, vc=0, vt=2, cargo=4)),
                                            ("Miria", replace(left, vc=11))))
        self.assertEqual(result.losses, (FleetLoss("Gaskor", 4, 11, 8), FleetLoss("Miria", 7, 0, 0)))

    def test_rejects_focus_if_rounding_or_loss_rules_might_disagree(self):
        plain = {"A": fleet(2), "B": fleet(10), "C": fleet(2)}
        shots = (DirectShot("A", "B"), DirectShot("C", "B"))
        variations = (
            {"A": fleet(1), "C": fleet(1)},  # 1+1 séparément, 1 si n arrondi après regroupement.
            {"B": fleet(10, defence=50)},  # 1+1 séparément, 1 si seules les pertes totales sont arrondies.
            {"B": fleet(10, cargo=1)},
            {"B": fleet(10, vt=1)},
        )
        for variation in variations:
            with self.subTest(variation=variation):
                with self.assertRaisesRegex(VolleyOutsideSlice, "concentration_hors_domaine_convergent"):
                    resolve_fleet_volley({**plain, **variation}, shots)

    def test_requires_explicit_valid_nonexclusive_input_and_allows_idle_fleets(self):
        forces = {"A": fleet(8), "B": fleet(4), "C": fleet(0)}
        self.assertEqual(resolve_fleet_volley(forces, ()).remaining, tuple(forces.items()))
        for shots in (
            (DirectShot("A", "A"),), (DirectShot("A", "absente"),), (DirectShot("inconnue", "B"),),
            (DirectShot("B", "C"),), (DirectShot("C", "B"),),
            (DirectShot("A", "B"), DirectShot("A", "B")),
            [DirectShot("A", "B")],
        ):
            with self.subTest(shots=shots):
                with self.assertRaises(ValueError):
                    resolve_fleet_volley(forces, shots)
        self.assertEqual(resolve_fleet_volley(forces, (DirectShot("A", "B"),)).losses, (FleetLoss("B", 4, 0, 0),))
        with self.assertRaisesRegex(ValueError, "flotte_de_duel_invalide"):
            resolve_fleet_volley({"A": fleet(1, cargo=2)}, ())
