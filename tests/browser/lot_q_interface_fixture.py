"""Recette navigateur du lot Q, bloc F (Q41) : brouillon et rappel avant envoi sous blocage possible.

PYTHONPATH=src:tests python3 -u tests/browser/lot_q_interface_fixture.py
Partie fictive en mémoire (galaxie des recettes de P7, profil v6) : N, monde d'E (10 UP publiées, 2 VI) porte FA,
8 VC d'A dont la posture est cachée au dépôt. Seul le web joueur d'E est servi ; aucune résolution n'est lancée.
"""

from contextlib import ExitStack
from queue import Empty, Queue
from selectors import DefaultSelector, EVENT_READ
import sys
from threading import Thread
from wsgiref.simple_server import make_server

from nebula.coloniser import TRADE_PILOT_PROFILE
from nebula.drafts import DraftStore
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from nebula.web import create_app
import parite_fuzz as fuzz
from test_parite_depot_resolution import p7_state
from test_turns import H, TICK
from treasure_fixture import HOST, QuietLocalHandler, player_origin, read_commands


ROLES = (("joueur-e", "c-E"), ("intrus", "compte-intrus"))


def main(stream=sys.stdin):
    state = p7_state(TRADE_PILOT_PROFILE)
    members = {"c-" + p.id: p.id for p in state.players}
    reports = tuple(PublishedReport(*fuzz.view_of(state, p.id)) for p in state.players)

    def clock():
        return H - TICK

    game = GameTurns(members, reports, clock=clock, mode=Mode.AUTOMATED)
    game.open(state, H)
    application = create_app(game, drafts=DraftStore(), enable_submissions=True, clock=clock)
    with ExitStack() as stack:
        selector = stack.enter_context(DefaultSelector())
        for role, account in ROLES:
            server = stack.enter_context(make_server(HOST, 0, application, handler_class=QuietLocalHandler))
            server.set_app(player_origin(application, account, server.server_port))
            selector.register(server, EVENT_READ)
            print(f"{role} http://{HOST}:{server.server_port}/rapport", flush=True)
        commands = Queue()
        Thread(target=read_commands, args=(commands, stream), daemon=True).start()
        while True:
            for key, _ in selector.select(timeout=0.1):
                key.fileobj.handle_request()
            try:
                command = commands.get_nowait()
            except Empty:
                continue
            if command == "quitter":
                return
            print("REFUS commande indisponible", flush=True)


if __name__ == "__main__":
    main()
