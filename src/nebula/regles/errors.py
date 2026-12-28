"""Les deux refus du moteur : une entrée incohérente, ou une situation que les règles codées ne traitent pas."""


class InvalidTurn(ValueError):
    """Entrée incohérente, sans résultat officiel."""

    def __init__(self, reason: str, conflicts: tuple[tuple[str, ...], ...] = ()):
        super().__init__(reason)
        self.conflicts = conflicts


class UnsupportedScenario(ValueError):
    """Situation cohérente, mais que les règles codées ne traitent pas."""
