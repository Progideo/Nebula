import subprocess
import sys
import unittest
from importlib.metadata import version


class CliTests(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "nebula", *args],
            capture_output=True,
            check=False,
            text=True,
        )

    def test_help_is_available_without_arguments(self) -> None:
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--version", result.stdout)

    def test_version_matches_installed_package(self) -> None:
        result = self.run_cli("--version")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), version("nebula-game"))

    def test_unknown_option_is_rejected(self) -> None:
        result = self.run_cli("--not-a-nebula-option")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--not-a-nebula-option", result.stderr)
