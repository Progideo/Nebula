"""Voir les nouveaux écrans de Nebula avec une partie entièrement fictive."""

from argparse import ArgumentParser
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from wsgiref.simple_server import make_server

from nebula.coloniser import ORDINARY_PILOT_PROFILE
from nebula.enrollment import DurableEnrollment, EnrollmentConfig
from nebula.galaxy import GalaxySpec
from nebula.local_pilot import open_next, provision_pilot
from nebula.preparation import DurablePreparation, StartingSelection
from nebula.runner import Progress, run_due
from nebula.start_setup import EntryChoice, Resources, StartSettings
from nebula.turns import Mode
from nebula.web import create_app


VIEWS = ("inscription", "preparation", "affectations", "ordres", "archive")
_PLAYERS = (("demo-compte-aster", "Aster", "empereur"), ("demo-compte-boreal", "Boréal", "antiquaire"))
_ADMIN = "demo-administrateur"
_REFEREE = "demo-arbitre"


@contextmanager
def demo_view(view):
    if view not in VIEWS:
        raise ValueError("vue_demo_inconnue")
    with TemporaryDirectory(prefix="nebula-demo-fictive-") as folder:
        root = Path(folder)
        game_id = "nebula-demo"
        mode = Mode.REFEREED
        rules = "classique-2002/1.0"
        config = EnrollmentConfig(game_id, rules, mode, 7, 2, 4)
        enrollment = DurableEnrollment.create(root / "preparation.sqlite", config,
                                              tuple(a for a, _, _ in _PLAYERS))
        for account, name, role in _PLAYERS:
            enrollment.save(account, (EntryChoice(role, name, 2), EntryChoice("antiquaire", name + " bis", 3),
                                      EntryChoice("empereur", name + " tertius", 4)), expected_revision=0)
        player = _PLAYERS[0][0]
        if view == "inscription":
            yield _with_actor(create_app(enrollment=enrollment), player), "/inscription"
            return

        settings = StartSettings(game_id, Resources(20, 20, 3, 9, 0), Resources(0, 0, 0, 0, 0),
                                 initial_rad=1, fleet_vc=1, duration_min=2, duration_max=4)
        draft = DurablePreparation.create(enrollment, settings, administrators=(_ADMIN,), referee=_REFEREE)
        draft.generate(_ADMIN, GalaxySpec(18, 10, 50, 2), 99, expected_revision=0)
        draft.verify(_ADMIN, expected_revision=1)
        if view in {"preparation", "affectations"}:
            actor = _ADMIN if view == "preparation" else _REFEREE
            yield _with_actor(create_app(enrollment=enrollment, preparation=draft), actor), "/preparation"
            return

        verified = draft.read(_REFEREE)
        selections = tuple(StartingSelection(1, world) for world in verified.draft.starts)
        draft.validate(_REFEREE, selections, expected_revision=verified.revision,
                       enrollment_ref=verified.enrollment_ref)
        validated = draft.read(_REFEREE)
        draft.freeze(_REFEREE, expected_revision=validated.revision, enrollment_ref=validated.enrollment_ref)
        deadline = datetime(2099, 1, 1, 12, tzinfo=timezone.utc)
        now = deadline - timedelta(seconds=1) if view == "ordres" else deadline

        def clock():
            return now

        start = draft.frozen_dossier(_REFEREE)
        with provision_pilot(root / "partie.sqlite", start, ORDINARY_PILOT_PROFILE, deadline,
                             "demo-1", clock=clock, referee=_REFEREE) as game:
            if view == "ordres":
                app = create_app(game, enable_submissions=True, clock=clock)
                yield _with_actor(app, player), "/ordres"
                return
            for number in range(1, start.final_turn + 1):
                batch = game.close(number)
                game.authorize(_REFEREE, batch.reference, "Partie fictive préremplie")
                if run_due(game, number, seed="be" * 32) is not Progress.PUBLISHED:
                    raise RuntimeError("demo_non_publiee")
                if number < start.final_turn:
                    now += timedelta(days=7)
                    open_next(game, number, now, f"demo-{number + 1}")
            app = create_app(game, enable_archive=True, enable_submissions=True, clock=clock)
            yield _with_actor(app, player), "/archive"


def _with_actor(app, actor):
    def local_app(environ, start_response):
        return app({**environ, "REMOTE_USER": actor}, start_response)
    return local_app


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--vue", choices=VIEWS, default="inscription")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with demo_view(args.vue) as (app, route), make_server("127.0.0.1", args.port, app) as server:
        host, port = server.server_address[:2]
        print(f"Nebula · démonstration fictive · http://{host}:{port}{route}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
