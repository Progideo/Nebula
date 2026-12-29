"""Vérifie que le code reste lisible : tailles, complexité, code inutile et sens des imports.

    python3 outils/controle_lisibilite.py                # échoue si le code a empiré quelque part
    python3 outils/controle_lisibilite.py --actualiser   # après un progrès, abaisse la liste des écarts tolérés
    python3 outils/controle_lisibilite.py --depuis REF   # échoue aussi si la liste a grandi depuis cette version

L'ancien code dépasse les seuils : `ecarts_toleres.json` garde ces écarts, fichier par fichier. La liste ne peut que
diminuer. Déplacer du code d'un fichier à l'autre est permis, tant que le total de chaque règle n'augmente pas.
"""
import ast
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = Path(__file__).with_name("ecarts_toleres.json")
MAX_FILE_LINES = 500
MAX_FUNCTION_LINES = 100
# Un dossier de src/nebula n'importe que lui-même et ceux qui le précèdent ici.
FOLDERS = ("regles", "partie", "ia", "creation", "ecrans", "comptes", "tutoriel", "site")
THRESHOLDS = {"fichier trop long": MAX_FILE_LINES, "fonction trop longue": MAX_FUNCTION_LINES}


def measure(root):
    """Rend {règle: {endroit: valeur}} pour tout ce qui dépasse un seuil."""
    found = {rule: dict(places) for rule, places in ruff_findings(root).items()}
    trees = {path: ast.parse(path.read_text(encoding="utf-8")) for path in sorted((root / "src").rglob("*.py"))}
    for path, tree in trees.items():
        place = path.relative_to(root).as_posix()
        lines = len(path.read_text(encoding="utf-8").splitlines())
        if lines > MAX_FILE_LINES:
            found.setdefault("fichier trop long", {})[place] = lines
        for name, length in function_lengths(tree):
            if length > MAX_FUNCTION_LINES:
                found.setdefault("fonction trop longue", {})[f"{place}:{name}"] = length
    graph = imports(trees, root / "src")
    upward = upward_imports(graph)
    if upward:
        found["import qui remonte"] = {link: 1 for link in upward}
    circular = circular_modules(graph)
    if circular:
        found["import circulaire"] = {module: 1 for module in circular}
    return found


def ruff_findings(root):
    command = ["ruff", "check", "--output-format", "json", "--exit-zero", "--ignore-noqa", "."]
    report = subprocess.run(command, cwd=root, capture_output=True, text=True, check=True).stdout
    found = {}
    for finding in json.loads(report):
        place = Path(finding["filename"]).relative_to(root).as_posix()
        found.setdefault(f"ruff {finding['code']}", Counter())[place] += 1
    return found


def function_lengths(tree, prefix=""):
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield prefix + node.name, node.end_lineno - node.lineno + 1
        else:
            yield from function_lengths(node, f"{prefix}{node.name}." if isinstance(node, ast.ClassDef) else prefix)


def imports(trees, source):
    """Rend {module: modules du projet qu'il importe}, y compris à l'intérieur d'une fonction."""
    names = {module_name(path, source): path for path in trees}
    graph = {}
    for module, path in names.items():
        package = module if path.name == "__init__.py" else module.rpartition(".")[0]
        targets = {target for node in running_nodes(trees[path]) for target in imported(node, package)}
        graph[module] = targets & names.keys()
    return graph


def running_nodes(tree):
    """Tous les nœuds, sauf sous `if TYPE_CHECKING:` : ces imports ne s'exécutent pas."""
    waiting = [tree]
    while waiting:
        node = waiting.pop()
        yield node
        annotations_only = isinstance(node, ast.If) and getattr(node.test, "id", "") == "TYPE_CHECKING"
        waiting.extend(node.orelse if annotations_only else ast.iter_child_nodes(node))


def module_name(path, source):
    parts = path.relative_to(source).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def imported(node, package):
    if isinstance(node, ast.Import):
        yield from (alias.name for alias in node.names)
    elif isinstance(node, ast.ImportFrom):
        base = node.module or ""
        if node.level:
            parents = package.split(".")
            base = ".".join(parents[:len(parents) - node.level + 1] + ([base] if base else []))
        yield base
        yield from (f"{base}.{alias.name}" for alias in node.names)


def upward_imports(graph):
    """Les imports d'un dossier vers un autre qui ne doit pas lui servir, par exemple des règles vers les écrans."""
    return sorted(f"{module} vers {target}" for module, targets in graph.items() for target in targets
                  if folder_rank(target) > folder_rank(module))


def folder_rank(module):
    """Rang du dossier dans FOLDERS ; ce qui n'est dans aucun dossier peut tout importer."""
    folder = module.split(".")[1] if module.count(".") > 1 else ""
    return FOLDERS.index(folder) if folder in FOLDERS else len(FOLDERS)


def circular_modules(graph):
    return sorted(module for module in graph if module in reachable(graph, module))


def reachable(graph, start):
    seen, waiting = set(), [start]
    while waiting:
        for target in graph[waiting.pop()] - seen:
            seen.add(target)
            waiting.append(target)
    return seen


def differences(found, tolerated):
    """Sépare ce qui a empiré de ce qui s'est amélioré."""
    worse, better = [], []
    for rule in sorted(found.keys() | tolerated.keys()):
        now, before = found.get(rule, {}), tolerated.get(rule, {})
        for place in sorted(now.keys() | before.keys()):
            new, old = now.get(place, 0), before.get(place, 0)
            if new != old:
                (worse if new > old else better).append(f"{rule} : {place}, {old} toléré, {new} trouvé")
    return worse, better


def growing_rules(found, tolerated):
    return [rule for rule in sorted(found) if excess(rule, found) > excess(rule, tolerated)]


def excess(rule, places):
    """Total au-dessus du seuil : couper un géant en deux morceaux encore trop longs compte comme un progrès."""
    return sum(value - THRESHOLDS.get(rule, 0) for value in places.get(rule, {}).values())


def baseline_at(reference):
    """La liste des écarts dans une autre version du dépôt, ou None si elle n'existait pas."""
    command = ["git", "show", f"{reference}:outils/{BASELINE.name}"]
    shown = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    return json.loads(shown.stdout) if shown.returncode == 0 else None


def main(arguments):
    found = measure(ROOT)
    tolerated = json.loads(BASELINE.read_text(encoding="utf-8"))
    if "--actualiser" in arguments:
        growing = growing_rules(found, tolerated)
        if growing:
            print("Liste inchangée : le total augmente pour " + ", ".join(growing) + ".")
            return 1
        BASELINE.write_text(json.dumps(found, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        return 0
    if "--depuis" in arguments:
        earlier = baseline_at(arguments[arguments.index("--depuis") + 1])
        growing = growing_rules(tolerated, earlier) if earlier is not None else []
        if growing:
            print("La liste des écarts tolérés a grandi pour " + ", ".join(growing) + ".")
            return 1
    worse, better = differences(found, tolerated)
    if worse:
        print("Le code est devenu moins lisible ici. Simplifier plutôt que relever un seuil :\n  " + "\n  ".join(worse))
        print("Le détail d'une règle ruff s'affiche avec : ruff check")
    if better:
        print("Progrès à enregistrer avec l'option --actualiser :\n  " + "\n  ".join(better))
    return 1 if worse else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
