from dataclasses import asdict, replace
import unittest

from nebula.coloniser import Action, Fleet, FrozenOrders, InvalidTurn, Order, Outcome, Player
from nebula.declarations import (
    DECLARATION_RULE, HISTORICAL_DECLARATIONS, DeclarationAction, DeclarationBatch,
    DeclarationChange, DeclarationOrder, DeclarationState, Permission, resolve_declarations_v1,
)
from nebula.fleet_gifts import PublishedNames as GiftNames, resolve_fleet_gifts_v1
from nebula.knowledge import Knowledge, ProjectedKnowledge
from nebula.publication import GamePublication, PlayerAccessDenied, PublishedReport
from nebula.published_names import PublishedNames
from nebula.world_phase import WorldAtWeight16


GAME = "declarations"
PARTICIPANTS = frozenset(("A", "B", "C"))
INITIAL = DeclarationState(GAME, 3, PARTICIPANTS)
ALLY = DeclarationOrder("alliance", "A", DeclarationAction.ALLY, "B")
MP = DeclarationOrder("autorise-mp", "A", DeclarationAction.GRANT_LOAD_MP, "B")


def ledger(turn=3, *, a=("B", "C"), b=("A",), c=()):
    return tuple(PublishedNames(GAME, turn, actor, names)
                 for actor, names in (("A", a), ("B", b), ("C", c)))


def apply(*orders, state=INITIAL, names=None, game=GAME, turn=None):
    batch = DeclarationBatch(game, state.turn + 1 if turn is None else turn, orders)
    return resolve_declarations_v1(state, batch, ledger(state.turn) if names is None else names)


class DeclarationTests(unittest.TestCase):
    def test_directionality_independent_permissions_and_defaults(self):
        for permission in Permission:
            self.assertFalse(INITIAL.allows("A", "B", permission))
        loaded = apply(ALLY, MP)
        self.assertEqual(loaded.version, DECLARATION_RULE)
        self.assertEqual(loaded.state.turn, 4)
        self.assertEqual(loaded.state.pairs(Permission.ALLIANCE), frozenset({("A", "B")}))
        self.assertEqual(loaded.state.pairs(Permission.LOAD_MP), frozenset({("A", "B")}))
        self.assertFalse(loaded.state.allows("B", "A", Permission.ALLIANCE))
        self.assertFalse(loaded.state.allows("A", "B", Permission.LOAD_POPULATION))
        self.assertFalse(loaded.state.allows("A", "C", Permission.LOAD_MP))
        self.assertEqual(loaded, apply(MP, ALLY))
        next_link = replace(ALLY, id="alliance-suivante", player="B", target="C")
        directed = apply(ALLY, next_link, names=ledger(b=("A", "C")))
        self.assertEqual(directed.state.pairs(Permission.ALLIANCE), frozenset({("A", "B"), ("B", "C")}))

    def test_revoking_one_permission_keeps_all_other_directions_and_categories(self):
        grants = (
            ALLY, MP,
            DeclarationOrder("charge-pop", "A", DeclarationAction.GRANT_LOAD_POPULATION, "B"),
            DeclarationOrder("decharge-pop", "A", DeclarationAction.GRANT_UNLOAD_POPULATION, "B"),
            DeclarationOrder("pillage", "A", DeclarationAction.GRANT_PLUNDER, "B"),
            replace(ALLY, id="alliance-inverse", player="B", target="A"),
        )
        before = apply(*grants)
        self.assertEqual(apply(state=before.state).state.grants, before.state.grants)
        changes = (
            replace(ALLY, action=DeclarationAction.ENEMY),
            replace(MP, action=DeclarationAction.REVOKE_LOAD_MP),
            replace(grants[2], action=DeclarationAction.REVOKE_LOAD_POPULATION),
            replace(grants[3], action=DeclarationAction.REVOKE_UNLOAD_POPULATION),
            replace(grants[4], action=DeclarationAction.REVOKE_PLUNDER),
        )
        for revoke, permission in zip(changes, Permission):
            with self.subTest(revoke=revoke.action):
                after = apply(revoke, state=before.state)
                self.assertEqual(after.changes, (DeclarationChange("A", "B", permission, False),))
                self.assertTrue(after.state.allows("B", "A", Permission.ALLIANCE))
                for other in Permission:
                    self.assertEqual(after.state.allows("A", "B", other), other is not permission)
        all_revoked = apply(*changes, state=before.state)
        self.assertEqual(all_revoked.state.pairs(Permission.ALLIANCE), frozenset({("B", "A")}))
        self.assertTrue(all(not all_revoked.state.pairs(p) for p in Permission if p is not Permission.ALLIANCE))

    def test_only_published_name_of_target_from_previous_turn_enables_declaration(self):
        inverse = replace(ALLY, id="inverse", player="B", target="A")
        result = apply(ALLY, inverse, names=ledger(b=()))
        self.assertEqual(result.outcomes, (Outcome("alliance", "A", "1", True),
                                           Outcome("inverse", "B", "1", False, "destinataire_non_autorise")))
        for invalid in (ledger(4), ledger(2), ledger()[:-1],
                        (replace(ledger()[0], game="autre-partie"), *ledger()[1:]),
                        (ProjectedKnowledge(GAME, "A", 3, 3, (), ()), *ledger()[1:]),
                        (replace(ledger()[0], names=("B", "B")), *ledger()[1:])):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(InvalidTurn, "noms_publies_non_rattaches"):
                    apply(ALLY, names=invalid)

    def test_unknown_foreign_neutral_and_self_do_not_divulge_registry(self):
        results = [apply(replace(ALLY, target=target), names=ledger(a=("B",)))
                   for target in ("C", "absent", "A", "neutre")]
        self.assertTrue(all(result == results[0] for result in results))
        self.assertEqual(results[0].outcomes, (Outcome(ALLY.id, "A", "1", False, "destinataire_non_autorise"),))
        self.assertEqual(results[0].changes, ())

    def test_contradictions_are_rejected_without_priority_and_redundancy_is_idempotent(self):
        enemy = replace(ALLY, id="ennemi", action=DeclarationAction.ENEMY)
        for orders in ((ALLY, MP, enemy), (enemy, MP, ALLY)):
            with self.assertRaisesRegex(InvalidTurn, "declarations_contradictoires") as error:
                apply(*orders)
            self.assertEqual(error.exception.conflicts, (("alliance", "ennemi"),))
            self.assertEqual(INITIAL.grants, frozenset())
        repeated = apply(ALLY, replace(ALLY, id="redondant"))
        self.assertEqual(repeated.changes, (DeclarationChange("A", "B", Permission.ALLIANCE, True),))
        self.assertTrue(all(outcome.applied for outcome in repeated.outcomes))
        self.assertEqual(apply(ALLY, state=repeated.state).changes, ())
        self.assertEqual(apply(enemy).changes, ())

    def test_conflicting_nonadmissible_targets_are_not_distinguished(self):
        orders = (ALLY, replace(ALLY, id="ennemi", action=DeclarationAction.ENEMY))
        results = [apply(*(replace(order, target=target) for order in orders), names=ledger(a=()))
                   for target in ("B", "inconnu")]
        self.assertEqual(results[0], results[1])
        self.assertTrue(all(not outcome.applied for outcome in results[0].outcomes))

    def test_granted_plunder_pairs_are_consumable_by_weight_sixteen(self):
        grant = DeclarationOrder("pi", "B", DeclarationAction.GRANT_PLUNDER, "A")
        plunder = apply(grant)
        world = WorldAtWeight16("A", "B")
        effective_pi = plunder.state.pairs(Permission.PLUNDER)
        self.assertTrue(world.may_plunder("A", is_pirate=True, effective_pi=effective_pi))
        self.assertFalse(world.may_plunder("A", is_pirate=False, effective_pi=effective_pi))
        self.assertFalse(world.may_name("A"))
        revoked = apply(replace(grant, action=DeclarationAction.REVOKE_PLUNDER), state=plunder.state)
        self.assertFalse(world.may_plunder("A", is_pirate=True, effective_pi=revoked.state.pairs(Permission.PLUNDER)))

    def test_names_and_current_messaging_remain_two_different_permissions(self):
        members = {f"compte-prive-{actor}": actor for actor in PARTICIPANTS}
        def app(sender, recipient):
            encounters = {"A": sender, "B": recipient}
            reports = tuple(PublishedReport(Knowledge(GAME, actor, 3, 3, (), (), encounters.get(actor, ())))
                            for actor in sorted(PARTICIPANTS))
            return GamePublication(members, reports)

        self.assertTrue(apply(ALLY).outcomes[0].applied)
        with self.assertRaises(PlayerAccessDenied):
            app((), ()).authorize_exchange("compte-prive-A", ("B",))
        self.assertIsNone(app(("B",), ("A",)).authorize_exchange("compte-prive-A", ("B",)))
        self.assertFalse(apply(ALLY, names=ledger(a=())).outcomes[0].applied)
        self.assertNotIn("compte-prive", repr(asdict(apply(ALLY))))

    def test_fleet_gifts_keeps_published_name_contract_and_existing_import(self):
        self.assertIs(GiftNames, PublishedNames)
        fleet = Fleet("FA", "A", "W", 1, 0, 0)
        players = tuple(Player(actor, "empereur", 0, 1, 3, 1) for actor in sorted(PARTICIPANTS))
        gift = FrozenOrders(GAME, 4, "r4", (Order("offrir", "A", Action.GIFT_FLEET, "FA", "B"),))
        allowed = resolve_fleet_gifts_v1(gift, (fleet,), players, ledger())
        self.assertEqual(allowed.fleets, (replace(fleet, owner="B"),))
        with self.assertRaisesRegex(InvalidTurn, "noms_publies_non_rattaches"):
            resolve_fleet_gifts_v1(gift, (fleet,), players, ledger(4))

    def test_wrong_game_turn_or_structure_cant_mutate_old_state(self):
        for kwargs in ({"game": "autre"}, {"turn": 3}, {"turn": 5}, {"turn": True}):
            with self.assertRaisesRegex(InvalidTurn, "lot_declarations_non_rattache"):
                apply(ALLY, **kwargs)
        for malformed in (replace(ALLY, action="A : j"), replace(ALLY, player="inconnu"),
                          replace(ALLY, id=" "), replace(ALLY, target="")):
            with self.assertRaisesRegex(InvalidTurn, "ordre_declaration_invalide"):
                apply(malformed)
        for invalid_grants in ({("A", "A", Permission.ALLIANCE)}, {("A", "neutre", Permission.ALLIANCE)},
                               {("A", "B", "alliance")}):
            with self.assertRaisesRegex(InvalidTurn, "etat_declarations_invalide"):
                apply(ALLY, state=replace(INITIAL, grants=frozenset(invalid_grants)))
        self.assertEqual(set(HISTORICAL_DECLARATIONS.values()),
                         {f"{code} : j" for code in ("A", "E", "C", "N", "CP", "NCP", "DP", "NDP", "PI", "NPI")})


if __name__ == "__main__":
    unittest.main()
