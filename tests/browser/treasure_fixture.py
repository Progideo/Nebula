"""Serveurs joueur de la recette Chromium des trésors, en partie fictive.

PYTHONPATH=src:tests python3 -u tests/browser/treasure_fixture.py
Commandes sur stdin : resoudre, publier, quitter. Les URL ne pilotent pas le tour.
"""

from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from queue import Empty, Queue
from selectors import DefaultSelector, EVENT_READ
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from wsgiref.simple_server import WSGIRequestHandler, make_server

from nebula.durable_drafts import DurableDraftStore
from nebula.treasure_inventory import SpecialTreasurePiece, TreasureLocation
from nebula.treasure_scores import SpecialTreasure
from nebula.web import create_app
from test_own_treasure_publication import STATE as BASE, create_game
from test_turns import H, TICK


HOST = "127.0.0.1"
SECOND_SUPPORT = SpecialTreasurePiece("diamant-fd", TreasureLocation.FLEET, "FD", SpecialTreasure.LARGE_DIAMOND)
STATE = replace(BASE, treasures=tuple(sorted((*BASE.treasures, SECOND_SUPPORT), key=lambda item: item.id)))
TOUR = STATE.turn
ROLES = (("joueur-a", "compte-A"), ("joueur-b", "compte-B"))


class QuietLocalHandler(WSGIRequestHandler):
    timeout = 3

    def log_message(self, format, *args):
        pass


def player_origin(application, account, port):
    host = f"{HOST}:{port}"

    def app(environ, start_response):
        if environ.get("HTTP_HOST") != host:
            start_response("404 Not Found", [("Content-Type", "text/plain"), ("Cache-Control", "no-store")])
            return [b"Nebula"]
        # Identité fictive fixée au transport local, jamais fournie par le navigateur.
        environ["REMOTE_USER"] = account
        return application(environ, start_response)

    return app


def read_commands(commands, stream):
    for line in stream:
        commands.put(line.strip())
    commands.put("quitter")


def main(stream=sys.stdin):
    now = H - TICK

    def clock():
        return now

    with ExitStack() as stack:
        folder = Path(stack.enter_context(TemporaryDirectory(prefix="nebula-recette-tresors-")))
        game = stack.enter_context(create_game(folder / "partie.sqlite", clock, STATE))
        drafts = DurableDraftStore.create(folder / "brouillons.sqlite")
        selector = stack.enter_context(DefaultSelector())
        application = create_app(game, profile=STATE.profile, drafts=drafts, enable_submissions=True, clock=clock)
        for name, account in ROLES:
            server = stack.enter_context(make_server(HOST, 0, application, handler_class=QuietLocalHandler))
            port = server.server_port
            server.set_app(player_origin(application, account, port))
            selector.register(server, EVENT_READ)
            print(f"{name} http://{HOST}:{port}/rapport", flush=True)

        commands = Queue()
        Thread(target=read_commands, args=(commands, stream), daemon=True).start()
        phase = "ouvert"
        while True:
            for key, _ in selector.select(timeout=0.1):
                key.fileobj.handle_request()
            while True:
                try:
                    command = commands.get_nowait()
                except Empty:
                    break
                if command == "quitter":
                    return
                if command == "resoudre" and phase == "ouvert":
                    now = H
                    game.close(TOUR)
                    game.prepare_draws(TOUR, {})
                    game.resolve(TOUR)
                    phase = "resolu"
                elif command == "publier" and phase == "resolu":
                    game.publish(TOUR)
                    phase = "publie"
                else:
                    print("REFUS commande indisponible", flush=True)
                    continue
                print(f"OK {command} tour={TOUR}", flush=True)


if __name__ == "__main__":
    main()
