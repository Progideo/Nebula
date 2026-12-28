"""Le pillage et le nom d'un monde en fin de tour, sans tour complet."""

import unittest

from nebula.regles.world_phase import WorldAtWeight16


class PlunderAndNamingTests(unittest.TestCase):
    def test_t08_pirate_authorized_after_missionary_capture_cannot_rename(self):
        world = WorldAtWeight16(opening_owner="P", current_owner="M")
        permission = frozenset({("M", "P")})
        self.assertTrue(world.may_plunder("P", is_pirate=True, effective_pi=permission))
        self.assertFalse(world.may_name("P"))
        self.assertTrue(world.may_name("M"))
        self.assertTrue(world.may_plunder("M", is_pirate=False))
        self.assertFalse(world.may_plunder("P", is_pirate=True))  # Absence ou NPI

    def test_exception_requires_right_grantor_opening_owner_and_pirate(self):
        world = WorldAtWeight16("P", "M")
        for actor, pirate, grants in (
            ("P", True, {("P", "M")}),
            ("P", True, {("T", "P")}),
            ("T", True, {("M", "T")}),
            ("P", False, {("M", "P")}),
        ):
            with self.subTest(actor=actor, pirate=pirate, grants=grants):
                self.assertFalse(world.may_plunder(actor, is_pirate=pirate, effective_pi=frozenset(grants)))
                self.assertFalse(world.may_name(actor))

    def test_no_current_owner_no_pillage_and_no_naming(self):
        world = WorldAtWeight16("P", None)
        self.assertFalse(world.may_plunder("P", is_pirate=True, effective_pi=frozenset({("M", "P")})))
        self.assertFalse(world.may_name("P"))

    def test_plunder_countdown_applies_to_both_claims_without_blocking_naming(self):
        for countdown in range(5):
            with self.subTest(countdown=countdown):
                world = WorldAtWeight16("P", "M", prior_plunder_countdown=countdown)
                grants = frozenset({("M", "P")})
                self.assertEqual(world.may_plunder("P", is_pirate=True, effective_pi=grants), countdown <= 1)
                self.assertEqual(world.may_plunder("M", is_pirate=False), countdown <= 1)
                self.assertTrue(world.may_name("M"))


if __name__ == "__main__":
    unittest.main()
