"""Démonstration locale du lot 10 sur les acteurs et rapports fictifs de V09.

Ne jamais utiliser cet exemple comme mécanisme d'authentification.
"""

from argparse import ArgumentParser
from wsgiref.simple_server import make_server

from nebula.coloniser import Profile
from nebula.publication import GamePublication, PublishedReport
from nebula.turns import GameTurns, Mode
from nebula.web import create_app
from test_coloniser_n import DRAWS, VIEW_A, VIEW_B
from test_publication import ACCOUNT_A, ACCOUNT_B, BATCH, MEMBERS, STATE, VIEW_C
from test_turns import H, TICK


def demo_app(player, *, enable_submissions=False):
    """Injecte une identité fixe choisie au démarrage, jamais par une requête."""
    reports = tuple(PublishedReport(view) for view in (VIEW_A, VIEW_B, VIEW_C))
    if enable_submissions:
        def clock():
            return H - TICK

        game = GameTurns(MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED)
        game.open(STATE, H)
        app = create_app(game, profile=STATE.profile, enable_submissions=True, clock=clock)
    else:
        publication = GamePublication(MEMBERS, reports)
        publication._resolve(STATE, BATCH, lambda key, bound: DRAWS[key])
        publication.publish(STATE.turn)
        app = create_app(publication, profile=Profile())
    account = {"A": ACCOUNT_A, "B": ACCOUNT_B}[player]

    def local_app(environ, start_response):
        return app({**environ, "REMOTE_USER": account}, start_response)

    return local_app


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--joueur", choices=("A", "B"), default="A")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--depot", action="store_true",
                        help="préparer le tour fictif T04 et autoriser les dépôts en mémoire")
    args = parser.parse_args()
    with make_server("127.0.0.1", args.port,
                     demo_app(args.joueur, enable_submissions=args.depot)) as server:
        host, port = server.server_address[:2]
        print(f"Nebula · démonstration fictive de {args.joueur} · http://{host}:{port}",
              flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
