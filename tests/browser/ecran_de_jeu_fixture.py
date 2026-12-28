"""Partie fictive du service, servie en local pour la recette navigateur de l'écran de jeu (NBL-D370).

PYTHONPATH=src:tests python3 -u tests/browser/ecran_de_jeu_fixture.py
Affiche le lien d'un joueur pour choisir son mot de passe, puis son adresse, et sert jusqu'à la fermeture de l'entrée standard. Aucun courriel.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from wsgiref.simple_server import WSGIRequestHandler, make_server

from nebula.service import Settings, build_site, create_game, entry_link
from test_board_web import PLAYERS


HOST = "127.0.0.1"


class QuietLocalHandler(WSGIRequestHandler):
    timeout = 3

    def log_message(self, format, *args):
        pass


def main():
    with TemporaryDirectory() as root:
        folder = Path(root) / "partie"
        with make_server(HOST, 0, None, handler_class=QuietLocalHandler) as server:
            base = f"http://{HOST}:{server.server_port}"
            create_game(folder, Settings("recette", base, 72), PLAYERS, datetime.now(timezone.utc) + timedelta(days=2), seed=3)
            server.set_app(build_site(folder))
            Thread(target=server.serve_forever, daemon=True).start()
            print(entry_link(folder, "Ariane"), flush=True)
            print(next(p["courriel"] for p in PLAYERS if p["pseudonyme"] == "Ariane"), flush=True)
            sys.stdin.read()
            server.shutdown()


if __name__ == "__main__":
    main()
