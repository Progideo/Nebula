"""Situation partagée : un Robotron construit des robots et les transforme (NBL-D77 à NBL-D81).

R02 § VI.5.1 p. 32 (`M_m C x R` : 1 UP par robot ; `M_m T x R I` : x/12 industries ; `M_m T x R F_f`, `VI`, `VP` :
x/2 vaisseaux ; « le robotron est le seul à pouvoir à l'inverse construire des VC à partir de ses robots »), §
III.1.5 pp. 7–8 (seul un Robotron construit des robots, après avoir détruit toutes les populations humaines du monde
: robots et humains ne coexistent pas), § VII.4 p. 44 (un monde sans population est neutre), § VIII.1 pp. 46–47
(robots construits et transformés au poids 3, « également comptés comme étant émigrés » au poids 5, industries au
poids 6). NBL-D77 à NBL-D81.
"""

from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE
from tests.regles import test_robotron_robots as robotron_robots


PROFILE = COMPLETE_PROFILE
# Carte de `test_robotron_robots` : M0 (Robotron M, 10 robots) et P0 (Empereur P, 10 robots) robotisés ; J0 et K0 sont
# les mondes humains des Robotrons J et K ; E0 celui de l'Empereur E ; N neutre.
STATE = replace(robotron_robots.STATE, game="robotrons-construction", profile=PROFILE)


def world(result, ident):
    return robotron_robots.world(result, ident)


def fleet(result, ident):
    return next(f for f in result.final.fleets if f.id == ident)


# --- Tirage : ordres de robots ajoutés aux générateurs de `test_robotron_combat` et `test_robotron_robots`


if __name__ == "__main__":
    unittest.main()
