"""La documentation reste navigable : chaque lien interne mène à une page et à un titre qui existent."""

from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PAGES = [ROOT / "README.md", ROOT / "AGENTS.md", *(ROOT / "docs").rglob("*.md"), *(ROOT / ".agents").rglob("*.md")]
REGISTER = [*(ROOT / "docs/decisions").glob("*.md"), ROOT / "docs/archives/decisions-des-lots.md"]
LINK = re.compile(r"\]\(([^)\s]+)\)")
HEADING = re.compile(r"^#+ +(.*)$", re.MULTILINE)
DECISION = re.compile(r"^## NBL-D(\d+)", re.MULTILINE)


def anchors(text: str) -> set[str]:
    """Ancres que GitHub donne aux titres d'une page."""
    found, seen = set(), {}
    for title in HEADING.findall(text):
        title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title).strip().lower()
        name = re.sub(r"[^\w\- ]", "", title).replace(" ", "-")
        rank = seen.get(name, 0)
        seen[name] = rank + 1
        found.add(f"{name}-{rank}" if rank else name)
    return found


class DocumentationTests(unittest.TestCase):
    def test_liens_internes(self):
        broken = []
        for page in PAGES:
            for link in LINK.findall(page.read_text(encoding="utf-8")):
                if re.match(r"[a-z]+:", link):
                    continue
                path, _, anchor = link.partition("#")
                target = (page.parent / path).resolve() if path else page
                if not target.exists() or anchor and anchor not in anchors(target.read_text(encoding="utf-8")):
                    broken.append(f"{page.relative_to(ROOT)} : {link}")
        self.assertEqual(broken, [])

    def test_chaque_decision_a_un_seul_texte(self):
        numbers = [int(n) for page in REGISTER for n in DECISION.findall(page.read_text(encoding="utf-8"))]
        self.assertEqual(len(numbers), len(set(numbers)))


if __name__ == "__main__":
    unittest.main()
