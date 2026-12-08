"""Recette navigateur D29, jeu et brouillons fictifs sous SQLite temporaire.

PYTHONPATH=src:tests python3 -u tests/browser/mp_contention_fixture.py
Les trois origines ne traitent que le web joueur. La résolution, la reprise
et la publication passent par stdin, pas par une route HTTP.
"""

from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from queue import Empty, Queue
from selectors import DefaultSelector, EVENT_READ
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from wsgiref.simple_server import make_server

from nebula.durable import DurableGame
from nebula.durable_drafts import DurableDraftStore
from nebula.knowledge import WorldDetails
from nebula.turns import Mode
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS
from test_mp_contention_turn import initial, published
from test_research_turn import record
from test_turns import H, TICK
from treasure_fixture import HOST, QuietLocalHandler, player_origin, read_commands


ROLES = (("joueur-a", "compte-A"), ("joueur-b", "compte-B"), ("tiers", "compte-intrus"))


def initial_reports(state):
    a, b, c = published(state)
    # A a déjà observé B0 depuis sa propre orbite. Cela n'inclut ni le
    # contenu des autres flottes ni leurs ordres ou droits de chargement.
    market = record(b.knowledge.worlds, "B0")
    observed = replace(market, details=WorldDetails("B", 30, 30, 30, 5, 0, 0, 0))
    worlds = tuple(observed if item.id == observed.id else item for item in a.knowledge.worlds)
    return replace(a, knowledge=replace(a.knowledge, worlds=worlds)), b, c


def main(stream=sys.stdin):
    state = initial(5)
    turn, now = state.turn, H - TICK

    def clock():
        return now

    with ExitStack() as stack:
        folder = Path(stack.enter_context(TemporaryDirectory(prefix="nebula-recette-mp-")))
        file, draft_file = folder / "partie.sqlite", folder / "brouillons.sqlite"
        connection = stack.enter_context(ExitStack())
        game = connection.enter_context(DurableGame.create(
            file, MEMBERS, initial_reports(state), clock=clock, mode=Mode.AUTOMATED, first_turn=(state, H),
        ))
        drafts = DurableDraftStore.create(draft_file)

        def player_app():
            return create_app(game, drafts=drafts, enable_submissions=True, clock=clock)

        application = player_app()

        def live_app(environ, start_response):
            return application(environ, start_response)

        selector = stack.enter_context(DefaultSelector())
        for role, account in ROLES:
            server = stack.enter_context(make_server(HOST, 0, live_app, handler_class=QuietLocalHandler))
            port = server.server_port
            server.set_app(player_origin(live_app, account, port))
            selector.register(server, EVENT_READ)
            print(f"{role} http://{HOST}:{port}/rapport", flush=True)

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
                    game.close(turn)
                    game.prepare_draws(turn, {})
                    game.resolve(turn)
                    phase = "resolu"
                elif command == "reprendre" and phase == "resolu":
                    connection.close()
                    game = connection.enter_context(DurableGame.reopen(file, clock=clock))
                    drafts = DurableDraftStore.reopen(draft_file)
                    application = player_app()
                elif command == "publier" and phase == "resolu":
                    game.publish(turn)
                    phase = "publie"
                else:
                    print("REFUS commande indisponible", flush=True)
                    continue
                print(f"OK {command} tour={turn}", flush=True)


if __name__ == "__main__":
    main()
