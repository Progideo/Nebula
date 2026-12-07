import unittest

from nebula.world_phase import WorldAtWeight16, WorldProduction, settle_ordinary_world


def unexpected_call(*_):
    raise AssertionError("calcul non attendu")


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


class WorldProductionTests(unittest.TestCase):
    def test_t08_gift_grows_on_favorable_draw_but_extracts_nothing(self):
        draws = []

        def favorable(bound):
            draws.append(bound)
            return 6

        self.assertEqual(settle_ordinary_world(7, 10, owner="M", gifted=True,
                                               draw=favorable, extract=unexpected_call), WorldProduction(1, 0))
        self.assertEqual(draws, [10])
        self.assertEqual(settle_ordinary_world(7, 10, owner="M", gifted=True,
                                               draw=lambda _: 7, extract=unexpected_call), WorldProduction(0, 0))

    def test_gift_does_not_remove_cap_or_undo_capture_or_plunder(self):
        for population, cap, effects in ((7, 7, {}), (9, 7, {}), (7, 10, {"captured": True}),
                                         (7, 10, {"plundered": True})):
            with self.subTest(population=population, cap=cap, effects=effects):
                self.assertEqual(settle_ordinary_world(population, cap, owner="M", gifted=True,
                                                       draw=unexpected_call, extract=unexpected_call,
                                                       **effects), WorldProduction(0, 0))

    def test_pillage_blocks_growth_this_turn_mining_four_turns_then_recovers(self):
        # A new pillage plus the three following openings with Pi=…/4, /3, /2.
        self.assertEqual(settle_ordinary_world(7, 30, owner="M", plundered=True,
                                               draw=unexpected_call, extract=unexpected_call), WorldProduction(0, 0))
        for countdown in (4, 3, 2, 1, 0):
            with self.subTest(countdown=countdown):
                extract = unexpected_call if countdown > 1 else lambda pop: min(pop, 3)
                result = settle_ordinary_world(7, 30, owner="M", prior_plunder_countdown=countdown,
                                               draw=lambda _: 0, extract=extract)
                self.assertEqual(result, WorldProduction(1, 0 if countdown > 1 else 3))

    def test_capture_without_gift_blocks_both_and_neutrality_only_mining(self):
        self.assertEqual(settle_ordinary_world(7, 30, owner="M", captured=True,
                                               draw=unexpected_call, extract=unexpected_call), WorldProduction(0, 0))
        self.assertEqual(settle_ordinary_world(10, 30, owner=None,
                                               draw=unexpected_call, extract=unexpected_call), WorldProduction(1, 0))

    def test_ordinary_world_caps_growth_and_extraction_gets_updated_population(self):
        self.assertEqual(settle_ordinary_world(29, 30, owner="M",
                                               draw=unexpected_call, extract=lambda pop: pop // 10), WorldProduction(1, 3))


if __name__ == "__main__":
    unittest.main()
