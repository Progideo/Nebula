"""Service d'une partie : un dossier de fichiers, le site, l'horloge des tours et l'envoi des courriels (NBL-D345).

    python3 -m nebula.service creer DOSSIER --joueurs joueurs.json --adresse https://exemple.org --premier-tour 2027-01-10T20:00:00+00:00
    python3 -m nebula.service servir DOSSIER [--port 8000]
    python3 -m nebula.service etat DOSSIER
    python3 -m nebula.service lien DOSSIER PSEUDONYME
    python3 -m nebula.service sauver DOSSIER COPIE
    python3 -m nebula.service ouvrir DOSSIER --adresse https://exemple.org --administrateur courriel@exemple.org
    python3 -m nebula.service administrateur DOSSIER courriel@exemple.org

`ouvrir` crée un site à inscriptions, qui porte plusieurs parties (`nebula.site`, NBL-D404). `servir`, `etat`, `lien` (avec
une adresse de courriel) et `sauver` reconnaissent ce dossier. `administrateur` débloque une adresse
et la rend administratrice (NBL-D407). Les autres commandes portent sur une partie seule.

Le service écoute en HTTP simple, derrière un serveur frontal qui porte le certificat. Sans réglages SMTP, aucun
courriel ne part : tous attendent dans la file.
"""

from argparse import ArgumentParser
from datetime import datetime
import logging
import os
from pathlib import Path
from signal import SIGTERM, signal
import sys
from threading import Event, Thread
from typing import Mapping

from nebula.comptes.courier import SmtpSettings, smtp_sender
from nebula.ecrans.legacy_web import BODY_LIMIT
from nebula.site.backups import COPIES, COPY_EVERY, back_up, daily_copy
from nebula.site.game_folder import _LOG, Settings, build_site, create_game, entry_link, read_players, run_clock, status
from nebula.site.site import Site, is_site, open_site


def serve(folder: Path, host: str, port: int, environ: Mapping[str, str]) -> None:
    from waitress import serve as listen  # Dépendance du conteneur seulement.

    send = smtp_sender(SmtpSettings.from_environment(environ)) if environ.get("NEBULA_SMTP_HOTE") else None
    if send is None:
        _LOG.warning("aucun réglage SMTP : les courriels attendent dans la file")
    try:
        keep = int(environ.get("NEBULA_SAUVEGARDES", COPIES))
    except ValueError as error:
        raise ValueError("nombre_de_copies_invalide") from error
    if keep < 0:
        raise ValueError("nombre_de_copies_invalide")
    if not keep:
        _LOG.warning("NEBULA_SAUVEGARDES=0 : aucune copie automatique")
    stop = Event()
    if is_site(folder):
        app, tasks = open_site(folder, send, stop, keep)
    else:
        app, tasks = build_site(folder, mail=send is not None), [lambda: run_clock(folder, send, stop)]
        if keep:
            tasks.append(lambda: run_clock(folder, None, stop, step=lambda: daily_copy(folder, keep), turn_every=COPY_EVERY))
    # Premier processus du conteneur : sans cela, l'ordre d'arrêt serait ignoré jusqu'à l'arrêt forcé.
    signal(SIGTERM, lambda *_: sys.exit(0))
    workers = [Thread(target=task, daemon=True) for task in tasks]
    for worker in workers:
        worker.start()
    try:
        # Waitress efface sinon `X-Forwarded-For`, et tous les visiteurs partageraient la limite d'un seul (NBL-D418).
        listen(app, host=host, port=port, threads=8, ident=None, max_request_body_size=BODY_LIMIT,
               clear_untrusted_proxy_headers=False)
    finally:
        stop.set()
        for worker in workers:
            worker.join(60)


def main(argv=None) -> int:
    parser = ArgumentParser(prog="nebula.service", description="Héberger une partie de Nebula")
    commands = parser.add_subparsers(dest="command", required=True)
    parsers = {name: commands.add_parser(name) for name in ("creer", "ouvrir", "servir", "etat", "lien", "sauver", "administrateur")}
    for sub in parsers.values():
        sub.add_argument("dossier", type=Path)
    parsers["creer"].add_argument("--joueurs", type=Path, required=True)
    parsers["creer"].add_argument("--adresse", required=True)
    parsers["creer"].add_argument("--premier-tour", type=datetime.fromisoformat, required=True)
    parsers["creer"].add_argument("--heures-par-tour", type=int, default=72)
    parsers["creer"].add_argument("--nom", default="nebula")
    parsers["creer"].add_argument("--mondes", type=int, help="21 par joueur si absent")
    parsers["creer"].add_argument("--sans-la-chose", action="store_true", help="retirer ce trésor, présent sinon")
    parsers["creer"].add_argument("--cruel", action="store_true", help="mode CRUEL : huit Empereurs, vingt tours")
    parsers["creer"].add_argument("--diplomatie", choices=("oui", "non"),
                                 help="messages, accords et cadeaux entre joueurs ; sans ce choix : non en CRUEL, oui sinon")
    parsers["ouvrir"].add_argument("--adresse", required=True)
    parsers["ouvrir"].add_argument("--administrateur", required=True, help="adresse de courriel")
    parsers["servir"].add_argument("--ecoute", default="127.0.0.1")
    parsers["servir"].add_argument("--port", type=int, default=8000)
    parsers["lien"].add_argument("pseudonyme", help="adresse de courriel pour un site à inscriptions")
    parsers["administrateur"].add_argument("courriel")
    parsers["sauver"].add_argument("copie", type=Path)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        if args.command == "creer":
            create_game(args.dossier, Settings(args.nom, args.adresse, args.heures_par_tour),
                        read_players(args.joueurs), args.premier_tour, worlds=args.mondes, thing=not args.sans_la_chose,
                        cruel=args.cruel, diplomacy=None if args.diplomatie is None else args.diplomatie == "oui")
            print(status(args.dossier))
        elif args.command == "ouvrir":
            Site.create(args.dossier, args.adresse, args.administrateur)
            print(Site(args.dossier).status())
        elif args.command == "servir":
            serve(args.dossier, args.ecoute, args.port, os.environ)
        elif is_site(args.dossier):
            site = Site(args.dossier)
            if args.command == "sauver":
                site.back_up(args.copie)
            elif args.command == "administrateur":
                site.lobby.restore_administrator(args.courriel)
            else:
                print(site.status() if args.command == "etat" else site.entry_link(args.pseudonyme))
        elif args.command == "administrateur":
            raise ValueError("site_a_inscriptions_requis")
        elif args.command == "etat":
            print(status(args.dossier))
        elif args.command == "lien":
            print(entry_link(args.dossier, args.pseudonyme))
        else:
            back_up(args.dossier, args.copie)
    except (ValueError, OSError, RuntimeError) as error:
        print(f"Nebula : {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
