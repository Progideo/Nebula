"""Point d'entrée minimal pour vérifier l'installation du paquet."""

from argparse import ArgumentParser
from importlib.metadata import version


def main() -> None:
    parser = ArgumentParser(prog="nebula", description="Socle du projet Nébula.")
    parser.add_argument("--version", action="version", version=version("nebula-game"))
    parser.parse_args()
    parser.print_help()


if __name__ == "__main__":
    main()
