"""Oracles R02 §§ III.6, VI.3–3.1 et conventions D22–D25 pour l'inventaire statique."""

from types import SimpleNamespace
import unittest

from nebula.treasure_inventory import (
    OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation, collection_motives, collection_outside_slice,
    valid_inventory,
)
from nebula.treasure_scores import SpecialTreasure


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
PLAYERS = {"A": SimpleNamespace(role="empereur"), "B": SimpleNamespace(role="antiquaire")}
WORLDS = {
    name: SimpleNamespace(id=name, owner=owner)
    for name, owner in (("A", "A"), ("B", "B"), ("C", "B"), ("D", "B"), ("N", None))
}
FLEETS = {"A": SimpleNamespace(owner="B"), "B": SimpleNamespace(owner="A")}


def ordinary(location, holder, pairs):
    return tuple(OrdinaryTreasure(
        f"{location.value}-{holder}-{i:02}", location, holder, noun, adjective,
    ) for i, (noun, adjective) in enumerate(pairs))


def tome(index, location, holder):
    return SpecialTreasurePiece(f"tome-{index}", location, holder, SpecialTreasure.TOME)


class CollectionMotivesTests(unittest.TestCase):
    def test_museum_counts_per_eligible_world_once_and_includes_specials(self):
        nouns = ("arche", "couronne", "croix", "épée", "machine", "monnaie")
        adjectives = ("brillant", "doré", "invisible", "noir", "perdu", "royal")
        museum = ordinary(WORLD, "B", (
            (noun, adjectives[(i + j) % 6]) for i, noun in enumerate(nouns) for j in range(4)
        ))
        second = ordinary(WORLD, "C", (
            (noun, adjectives[(i + j) % 6]) for i, noun in enumerate(nouns) for j in (4, 5)
            if (i, j) != (5, 5)
        )) + (tome(1, WORLD, "C"),)

        def elsewhere(location, holder, count):
            return ordinary(location, holder, (
                (f"objet-{i % 4}", f"{location.value}-{holder.lower()}-{i // 4}") for i in range(count)
            ))

        pieces = (museum + second + elsewhere(WORLD, "D", 11) + elsewhere(WORLD, "A", 12)
                  + elsewhere(WORLD, "N", 12) + elsewhere(FLEET, "A", 12))
        pieces = tuple(sorted(pieces, key=lambda item: item.id))
        self.assertTrue(valid_inventory(pieces, enabled=True))
        self.assertFalse(collection_outside_slice(pieces, PLAYERS, WORLDS, museums_supported=True))
        self.assertEqual(collection_motives(pieces, PLAYERS, WORLDS, FLEETS, final=False),
                         {"A": (), "B": (("tresors_musees", 200),)})
        self.assertEqual(collection_motives(pieces, PLAYERS, WORLDS, FLEETS, final=True),
                         {"A": (), "B": (("tresors_musees", 200), ("bonus_final_musees", 2000))})

    def test_tomes_follow_owners_and_no_final_bonus_for_nonfinal_turn(self):
        pieces = (
            tome(1, WORLD, "B"), tome(2, FLEET, "A"), tome(3, FLEET, "A"),
            tome(4, WORLD, "A"), tome(5, FLEET, "B"), tome(6, WORLD, "N"),
        )
        self.assertEqual(collection_motives(pieces, PLAYERS, WORLDS, FLEETS, final=False),
                         {"A": (), "B": ()})
        self.assertEqual(collection_motives(pieces, PLAYERS, WORLDS, FLEETS, final=True),
                         {"A": (), "B": (("bonus_final_tomes", 500),)})

    def test_neutral_favourite_stays_in_catalogue_and_world_and_fleet_shares_count(self):
        pieces = (ordinary(FLEET, "B", (("couronne", "royal"),))
                  + ordinary(WORLD, "B", (("statue", "ancien"),))
                  + ordinary(FLEET, "A", (("machine", "ancien"),))
                  + ordinary(WORLD, "N", (("statue", "invisible"),)))
        self.assertEqual(collection_motives(pieces, PLAYERS, WORLDS, FLEETS, final=False),
                         {"A": (), "B": ()})
        self.assertEqual(collection_motives(pieces, PLAYERS, WORLDS, FLEETS, final=True),
                         {"A": (("bonus_final_collections", 1000),),
                          "B": (("bonus_final_collections", 1500),)})

    def test_museum_guard_is_relaxed_but_families_remain_unsupported(self):
        museum = ordinary(WORLD, "B", (
            (noun, adjective) for noun in ("arche", "couronne", "croix", "machine")
            for adjective in ("brillant", "invisible", "noir")
        ))
        name_family = ordinary(WORLD, "B", (
            ("statue", adjective) for adjective in ("ancien", "brillant", "doré", "invisible", "noir")
        ))
        adjective_family = ordinary(WORLD, "B", (
            (noun, "ancien") for noun in ("arche", "couronne", "croix", "machine", "statue")
        ))
        self.assertTrue(collection_outside_slice(museum, PLAYERS, WORLDS))
        self.assertFalse(collection_outside_slice(museum, PLAYERS, WORLDS, museums_supported=True))
        for family in (name_family, adjective_family):
            with self.subTest(family=family):
                self.assertTrue(collection_outside_slice(family, PLAYERS, WORLDS, museums_supported=True))

    def test_families_share_a_piece_between_axes_and_aggregate_distinct_worlds(self):
        pieces = ordinary(WORLD, "B", (
            *(("serpe", adjective) for adjective in ("invisible", "noir", "perdu", "brillant", "doré")),
            *((noun, "invisible") for noun in ("arche", "croix", "épée", "machine")),
        )) + ordinary(WORLD, "C", (
            ("potion", adjective) for adjective in ("invisible", "noir", "perdu", "brillant", "doré")
        ))
        pieces = tuple(sorted(pieces, key=lambda item: item.id))
        self.assertTrue(valid_inventory(pieces, enabled=True))
        self.assertTrue(collection_outside_slice(pieces, PLAYERS, WORLDS, museums_supported=True))
        self.assertFalse(collection_outside_slice(
            pieces, PLAYERS, WORLDS, museums_supported=True, families_supported=True,
        ))
        self.assertEqual(collection_motives(
            pieces, PLAYERS, WORLDS, FLEETS, final=False, families_supported=True,
        ), {"A": (), "B": (("tresors_familles", 30),)})
        self.assertEqual(collection_motives(
            pieces, PLAYERS, WORLDS, FLEETS, final=True, families_supported=True,
        ), {"A": (), "B": (("tresors_familles", 30), ("bonus_final_familles", 300))})

    def test_families_do_not_join_worlds_or_include_specials_fleets_or_other_owners(self):
        pieces = (ordinary(WORLD, "B", (
            ("serpe", adjective) for adjective in ("invisible", "noir", "perdu", "brillant")
        )) + (tome(1, WORLD, "B"),)
            + ordinary(WORLD, "C", (("serpe", "doré"),))
            + ordinary(FLEET, "A", (("statue", f"caractere-{i}") for i in range(5)))
            + ordinary(WORLD, "A", (("coffre", f"caractere-{i}") for i in range(5)))
            + ordinary(WORLD, "N", (("potion", f"caractere-{i}") for i in range(5))))
        pieces = tuple(sorted(pieces, key=lambda item: item.id))
        self.assertTrue(valid_inventory(pieces, enabled=True))
        self.assertEqual(collection_motives(
            pieces, PLAYERS, WORLDS, FLEETS, final=False, families_supported=True,
        ), {"A": (), "B": ()})

    def test_name_cap_keeps_full_adjective_tier_and_does_not_reduce_museums(self):
        name_family = ordinary(WORLD, "B", (("serpe", f"qualificatif-{i:02}") for i in range(14)))
        adjective_family = ordinary(WORLD, "C", ((f"objet-{i:02}", "invisible") for i in range(14)))
        pieces = tuple(sorted(name_family + adjective_family, key=lambda item: item.id))
        self.assertTrue(valid_inventory(pieces, enabled=True))
        self.assertFalse(collection_outside_slice(
            pieces, PLAYERS, WORLDS, museums_supported=True, families_supported=True,
        ))
        self.assertEqual(collection_motives(
            pieces, PLAYERS, WORLDS, FLEETS, final=True, families_supported=True,
        ), {"A": (), "B": (("tresors_musees", 200), ("tresors_familles", 425),
                           ("bonus_final_musees", 2000), ("bonus_final_familles", 4250))})

    def test_families_larger_than_fourteen_remain_outside_slice_on_both_axes(self):
        for pairs in (
            (("serpe", f"qualificatif-{i:02}") for i in range(15)),
            ((f"objet-{i:02}", "invisible") for i in range(15)),
        ):
            pieces = ordinary(WORLD, "B", pairs)
            with self.subTest(pieces=pieces):
                self.assertTrue(valid_inventory(pieces, enabled=True))
                self.assertTrue(collection_outside_slice(
                    pieces, PLAYERS, WORLDS, museums_supported=True, families_supported=True,
                ))
