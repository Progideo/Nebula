"""Le brouillon de phase 11 n’utilise que les flottes du rapport publié."""

import unittest

from nebula.coloniser import Action, Profile
from nebula.drafts import choices
from test_vessel_transfers import A, SEEN_B


class OrdinaryTransfersWebTests(unittest.TestCase):

    def test_initial_profile_keeps_its_original_scope(self):
        offered = {option.action for option in choices(A, "WA", Profile(), foreign_fleets=SEEN_B)}
        self.assertIn(Action.VP_TO_VI, offered)
        self.assertFalse(offered & {Action.TRANSFER_VC, Action.TRANSFER_VT, Action.VI_TO_VP, Action.TRANSFER_VI_TO_FLEET})
