"""Serveurs joueur de la recette Chromium des trésors, en partie fictive.

PYTHONPATH=src:tests python3 -u tests/browser/treasure_fixture.py
Commandes sur stdin : resoudre, publier, quitter. L'option --finale ouvre
le dernier tour déjà précédé d'une publication et accepte aussi reprendre.
Les URL ne pilotent pas le tour.
"""

from argparse import ArgumentParser
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from queue import Empty, Queue
from selectors import DefaultSelector, EVENT_READ
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from wsgiref.simple_server import WSGIRequestHandler, make_server

from nebula.durable import DurableGame
from nebula.durable_drafts import DurableDraftStore
from nebula.local_pilot import next_snapshot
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


def main(stream=sys.stdin, *, finale=False):
    now = H - TICK
    state, number, deadline, roles = STATE, TOUR, H, ROLES
    if finale:
        from test_terminal_treasure_web_pilot import FINAL, PRIOR, STATE as FINAL_STATE

        state, number, deadline = FINAL_STATE, FINAL, H + TICK
        roles = (*ROLES, ("joueur-c", "compte-C"), ("tiers", "compte-intrus"))

    def clock():
        return now

    with ExitStack() as stack:
        folder = Path(stack.enter_context(TemporaryDirectory(prefix="nebula-recette-tresors-")))
        game_path = folder / "partie.sqlite"
        drafts_path = folder / "brouillons.sqlite"
        connections = stack.enter_context(ExitStack())
        game = connections.enter_context(create_game(game_path, clock, state))
        drafts = DurableDraftStore.create(drafts_path)
        if finale:
            now = H
            game.close(PRIOR)
            game.prepare_draws(PRIOR, {})
            game.resolve(PRIOR)
            game.publish(PRIOR)
            game.open(next_snapshot(game, PRIOR, "finale-web-5"), deadline)

        def player_app():
            return create_app(game, profile=state.profile, drafts=drafts, enable_submissions=True,
                              enable_archive=finale, clock=clock)

        application = player_app()

        def live_app(environ, start_response):
            return application(environ, start_response)

        selector = stack.enter_context(DefaultSelector())
        for name, account in roles:
            server = stack.enter_context(make_server(HOST, 0, live_app, handler_class=QuietLocalHandler))
            port = server.server_port
            server.set_app(player_origin(live_app, account, port))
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
                    now = deadline
                    game.close(number)
                    game.prepare_draws(number, {})
                    game.resolve(number)
                    phase = "resolu"
                elif command == "reprendre" and finale and phase == "resolu":
                    connections.close()
                    game = connections.enter_context(DurableGame.reopen(game_path, clock=clock))
                    drafts = DurableDraftStore.reopen(drafts_path)
                    application = player_app()
                elif command == "publier" and phase == "resolu":
                    game.publish(number)
                    phase = "publie"
                else:
                    print("REFUS commande indisponible", flush=True)
                    continue
                print(f"OK {command} tour={number}", flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description="Recette locale et fictive des trésors")
    parser.add_argument("--finale", action="store_true", help="ouvrir le dernier tour d'une partie fictive")
    main(finale=parser.parse_args().finale)
