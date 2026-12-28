"""La durée d'une partie est la moyenne des vœux des inscrits ; les places sans joueur n'y changent rien (NBL-D512)."""

import unittest

from nebula.creation.start_setup import _duration
from tests.site import test_lobby


class DurationTests(test_lobby.SiteCase):
    def test_dernier_tour_sans_effet_des_absents(self):
        # Moyenne des six vœux : 20,5, arrondie au tour pair ; l'absent n'y change rien (NBL-D512).
        for i, wanted in enumerate((20, 20, 20, 21, 21, 21)):
            self.lobby.enroll(self.account(f"j{i}"), 1, f"Joueur {i}", tuple(test_lobby.ROLES[:3]), wanted, 7)
        self.lobby.launch(1, force=True)
        seats = self.lobby.seats(1)
        self.assertEqual([seat.final_turn for seat in seats if seat.account.startswith("absent-")], [20])
        self.assertEqual(_duration(seats, original=True), 20)


if __name__ == "__main__":
    unittest.main()
