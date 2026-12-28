"""La construction de vaisseaux et ce qu'elle consomme (R02 § IV, poids 3 ; stocks au poids 11)."""

from dataclasses import replace
import unittest

from nebula.partie.known_fleets import TotalFleet
from nebula.partie.order_review.review import validate
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import ObservationResearchPlayer
from tests.aides.parties import avec
from tests.regles.test_construction_vc import BUILD, STATE, VIEW_A, fleet, resolve


def player(p):
    return ObservationResearchPlayer(p.id, p.role, p.ali, p.rad, p.dep, p.car, p.score)


SHIPYARD = avec(STATE, profile=COMPLETE_PROFILE, players=tuple(map(player, STATE.players)))
VT = replace(BUILD, id="vt", action=Action.BUILD_VT, amount=1)
VI = Order("vi", "A", Action.BUILD_VI, "A0", amount=1)
VP = replace(VI, id="vp", action=Action.BUILD_VP)


class ShipyardTests(unittest.TestCase):


    def test_vt_can_be_transferred_but_not_used_as_vc(self):
        other = replace(fleet(SHIPYARD, "FB"), world="A0")
        state = avec(SHIPYARD, fleets=(fleet(SHIPYARD), other))
        transfer = Order("transfert", "A", Action.TRANSFER_VT, "FA", "FB", 1)
        view = (TotalFleet("FB", "B", "A0", 1),)
        self.assertTrue(validate(VIEW_A, COMPLETE_PROFILE, (VT, transfer), foreign_fleets=view).accepted)
        result = resolve((VT, transfer), state)
        self.assertEqual((fleet(result.phase("11")).vt, fleet(result.phase("11"), "FB").vt), (0, 2))
        wrong_ship = replace(transfer, action=Action.TRANSFER_VC)
        self.assertFalse(validate(VIEW_A, COMPLETE_PROFILE, (VT, wrong_ship), foreign_fleets=view).accepted)
        result = resolve((VT, wrong_ship), state)
        self.assertFalse(next(o.applied for o in result.outcomes if o.id == transfer.id))
        self.assertEqual(fleet(result.phase("11")).vt, 1)
