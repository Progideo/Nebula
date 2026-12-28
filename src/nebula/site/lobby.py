"""Le hall : inscriptions, réglages, départs et fins des parties (NBL-D404 à NBL-D408).

Tout tient dans la base des comptes : une inscription, un départ et leurs courriels sont enregistrés ensemble, ou pas du
tout. Le hall décide qui joue et quand ; `nebula.site.site` crée ensuite les fichiers de la partie.
"""

from .archives import Archives
from .departures import Departures
from .enrolments import Enrolments
from .game_settings import GameSettings
from .people import People
from .referees import Referees


class Lobby(Enrolments, GameSettings, Referees, Departures, Archives, People):
    """Un seul objet pour le site : chaque classe réunie ici tient un sujet, sur la même base (`LobbyStore`)."""
