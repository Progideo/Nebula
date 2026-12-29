"""Hall local éphémère pour jouer le tutoriel avec un compte ordinaire, sans envoi de courriel."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from wsgiref.simple_server import WSGIRequestHandler, make_server

from nebula.site.site import Site


class LocalRequest(WSGIRequestHandler):
    timeout = 3

    def log_message(self, *args):
        # Le lien d'entrée à usage unique ne doit pas se retrouver dans le journal de l'essai.
        pass


def main():
    with TemporaryDirectory() as root, make_server("127.0.0.1", 0, None, handler_class=LocalRequest) as server:
        site = Site.create(Path(root) / "site", f"http://127.0.0.1:{server.server_port}", "admin@exemple.test")
        server.set_app(site.app(mail=False))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            print(site.entry_link("pilote@exemple.test"), flush=True)
            sys.stdin.read()
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
