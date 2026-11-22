"""Bramka jakości przed commitem: zależności, testy, docstringi, bezpieczeństwo i dokumentacja.

Uruchamianie: `uv run python scripts/check.py` (szybka, offline) albo z `--audit` (dodatkowo sprawdza znane
podatności zależności; wymaga sieci). Hak `.githooks/pre-commit` woła ją przed każdym commitem, więc
commit z błędem się nie uda. Kod wyjścia: 0 = wszystko w porządku, 1 = są problemy (wypisane po polsku).
Kontrole napisane są jako funkcje zwracające listę problemów, żeby dało się je testować (`tests/test_check.py`).
"""

import argparse
import ast
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # Korzeń repozytorium.
IMPORT_TO_DIST = {"yaml": "pyyaml", "dotenv": "python-dotenv"}  # Nazwa importu różna od nazwy pakietu.
SECRET_PATTERNS = (  # Wzorce sekretów w plikach śledzonych przez Git: (opis, wyrażenie).
    ("klucz prywatny", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("klucz AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("token GitHub", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("klucz API (sk-)", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("token Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("przypisane hasło/token", re.compile(r"""(?i)\b(?:password|passwd|secret|token|api[_-]?key)\s*[:=]\s*['"][^'"\s]{12,}['"]""")),
)
FORBIDDEN_TRACKED = re.compile(r"(^|/)\.env$|\.(pdf|sqlite|sqlite3|db|key|pem)$", re.I)  # Pliki, których nie wolno śledzić (dokumenty, bazy, klucze).
DANGEROUS_CALLS = {"eval", "exec"}  # Wywołania zabronione w kodzie produkcyjnym.
ARCHIVE_PATHS = ("/mnt/archiwum", "/run/media", "/home/")  # Ścieżki z konkretnej maszyny: w kodzie nigdy, tylko w konfiguracji.
SELF_SCANNED_EXEMPT = {"scripts/check.py", "tests/test_check.py"}  # Pliki z wzorcami testowymi: pomijane w skanie sekretów.
CODE_DIRS = ("maya/", "skille/")  # Katalogi, których zmiana wymaga wpisu w dokumentacji.
PRIVATE_NOTES = ("BACKLOG.md", "docs/DZIENNIK.md")  # Prywatne notatki maintainera (poza Gitem): zmiana od ostatniego commitu.
PUBLIC_NOTES = ("CHANGELOG.md",)  # Publiczny wpis o zmianie (dla każdego, kto sklonował repo i nie ma prywatnych notatek).


def git_lines(*args: str, root: Path = ROOT) -> list[str]:
    """Wynik polecenia git jako lista niepustych linii (pusta, gdy git zwróci błąd)."""
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    return [line for line in done.stdout.splitlines() if line.strip()] if done.returncode == 0 else []


def declared_dependencies(root: Path = ROOT) -> set[str]:
    """Nazwy pakietów z `pyproject.toml` (zależności i grupy deweloperskie), małymi literami, bez dodatków."""
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    specs = list(data.get("project", {}).get("dependencies", []))
    for group in data.get("dependency-groups", {}).values():
        specs += [s for s in group if isinstance(s, str)]
    return {re.split(r"[\[<>=!~ ;]", s, maxsplit=1)[0].lower().replace("_", "-") for s in specs}


def imported_modules(path: Path) -> set[str]:
    """Nazwy najwyższego poziomu importowanych modułów w pliku (bez importów względnych)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


def check_dependencies(root: Path = ROOT, lock_check: bool = True) -> list[str]:
    """Zależności: każdy zewnętrzny import jest zadeklarowany w pyproject, a `uv.lock` zgadza się z pyproject."""
    problems, declared = [], declared_dependencies(root)
    local = {p.stem for p in (root / "scripts").glob("*.py")} | {"maya", "pdfutil"}
    for path in sorted((root / "maya").glob("*.py")) + sorted((root / "scripts").glob("*.py")):
        for name in imported_modules(path) - set(sys.stdlib_module_names) - local:
            if IMPORT_TO_DIST.get(name, name).lower().replace("_", "-") not in declared:
                problems.append(f"zależności: {path.relative_to(root)} importuje '{name}', którego nie ma w pyproject.toml")
    if lock_check:
        done = subprocess.run(["uv", "lock", "--check"], cwd=root, capture_output=True, text=True)
        if done.returncode != 0:
            problems.append("zależności: uv.lock rozjechany z pyproject.toml (uv lock): " + done.stderr.strip()[-200:])
    return problems


def check_security(root: Path = ROOT, files: list[str] | None = None) -> list[str]:
    """Bezpieczeństwo: sekrety, śledzone dokumenty/bazy/klucze, `shell=True`, eval/exec, `yaml.load`, ścieżki archiwum."""
    problems = []
    tracked = git_lines("ls-files", root=root) if files is None else files
    for rel in tracked:
        path = root / rel
        if FORBIDDEN_TRACKED.search(rel):
            problems.append(f"bezpieczeństwo: {rel} nie może być w repozytorium (dokument, baza, klucz albo .env)")
            continue
        if rel in SELF_SCANNED_EXEMPT or not path.is_file() or path.stat().st_size > 2_000_000:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        problems += [f"bezpieczeństwo: {rel} wygląda na zawierający sekret ({label})"
                     for label, pattern in SECRET_PATTERNS if pattern.search(text)]
    for path in sorted((root / "maya").glob("*.py")) + sorted((root / "scripts").glob("*.py")):
        rel = path.relative_to(root).as_posix()
        if rel in SELF_SCANNED_EXEMPT:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        docstrings = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
                      and n.body and isinstance(n.body[0], ast.Expr)}
        for node in ast.walk(tree):
            line = getattr(node, "lineno", 0)
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name) and func.id in DANGEROUS_CALLS:
                    problems.append(f"bezpieczeństwo: {rel}:{line} wywołuje {func.id}()")
                if isinstance(func, ast.Attribute) and func.attr == "load" and getattr(func.value, "id", "") == "yaml":
                    problems.append(f"bezpieczeństwo: {rel}:{line} yaml.load zamiast yaml.safe_load")
                if any(k.arg == "shell" and getattr(k.value, "value", None) is True for k in node.keywords):
                    problems.append(f"bezpieczeństwo: {rel}:{line} shell=True")
            if (isinstance(node, ast.Constant) and isinstance(node.value, str) and rel.startswith("maya/")
                    and id(node) not in docstrings and any(p in node.value for p in ARCHIVE_PATHS)):
                problems.append(f"bezpieczeństwo: {rel}:{line} wpisuje na sztywno ścieżkę archiwum (miejsce na nią: konfiguracja, /path)")
    return problems


def changed_files(root: Path = ROOT) -> list[str]:
    """Pliki zmienione względem ostatniego commitu (także nowe i zatwierdzone do commitu), ścieżki względne."""
    lines = git_lines("status", "--porcelain", "--untracked-files=all", root=root)
    return [line[3:].split(" -> ")[-1].strip('"') for line in lines]


def last_commit_time(root: Path = ROOT) -> float:
    """Czas ostatniego commitu (sekundy od epoki); 0, gdy repozytorium nie ma jeszcze commitów."""
    out = git_lines("log", "-1", "--format=%ct", root=root)
    return float(out[0]) if out else 0.0


def check_docs(root: Path = ROOT, changed: list[str] | None = None, since: float | None = None) -> list[str]:
    """Dokumentacja: zmiana w `maya/` albo `skille/` wymaga wpisu o niej.

    Wpis to zmiana publicznego `CHANGELOG.md` w tym samym commicie albo (u maintainera) prywatnych notatek
    (`BACKLOG.md`, `docs/DZIENNIK.md`), które są poza Gitem (D-64): liczy się, czy plik zmieniono po ostatnim commicie
    (`since`, domyślnie jego czas). W klonie repozytorium bez prywatnych notatek wystarcza `CHANGELOG.md`.
    Aktualność referencji, linków, backlogu i docstringów sprawdzają testy (`tests/test_docs.py`).
    """
    changed = changed_files(root) if changed is None else changed
    code = [f for f in changed if f.startswith(CODE_DIRS)]
    if not code or any(f in PUBLIC_NOTES for f in changed):
        return []
    since = last_commit_time(root) if since is None else since
    if any((root / f).is_file() and (root / f).stat().st_mtime > since for f in PRIVATE_NOTES):
        return []
    private = any((root / f).is_file() for f in PRIVATE_NOTES)
    where = "BACKLOG.md, docs/DZIENNIK.md ani CHANGELOG.md" if private else "CHANGELOG.md"
    return [f"dokumentacja: zmieniono kod ({code[0]}…), a {where} {'nie mają' if private else 'nie ma'} wpisu"]


def run_tests(root: Path = ROOT) -> list[str]:
    """Testy (w tym docstringi, referencja, backlog, linki): uruchamia pytest i sprawdza prawdziwy kod wyjścia."""
    done = subprocess.run(["uv", "run", "pytest", "-q", "-x"], cwd=root, capture_output=True, text=True)
    if done.returncode == 0:
        return []
    return ["testy: pytest nie przeszedł (kod %d):\n%s" % (done.returncode, "\n".join(done.stdout.splitlines()[-25:]))]


def audit_dependencies(root: Path = ROOT) -> list[str]:
    """Znane podatności zależności (pip-audit przez uvx, wymaga sieci). Błąd narzędzia też jest problemem."""
    with tempfile.TemporaryDirectory() as tmp:
        req = Path(tmp) / "requirements.txt"
        exported = subprocess.run(["uv", "export", "--frozen", "--no-dev", "--no-hashes", "--no-emit-project", "-o", str(req)],
                                  cwd=root, capture_output=True, text=True)
        if exported.returncode != 0:
            return ["audyt: nie udało się wyeksportować zależności: " + exported.stderr.strip()[-200:]]
        done = subprocess.run(["uvx", "pip-audit", "-r", str(req), "--no-deps", "--disable-pip", "-f", "columns"],
                              cwd=root, capture_output=True, text=True)
    if done.returncode == 0:
        return []
    return ["audyt: znane podatności lub błąd pip-audit (kod %d):\n%s" % (done.returncode, done.stdout.strip() or done.stderr.strip()[-400:])]


def main(argv: list[str] | None = None) -> int:
    """CLI: `scripts/check.py [--audit] [--no-tests]`. Wypisuje problemy; kod 1, gdy jakikolwiek jest."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--audit", action="store_true", help="dodatkowo audyt podatności zależności (sieć)")
    ap.add_argument("--no-tests", action="store_true", help="pomiń pytest (tylko do szybkiej diagnostyki, nie przed commitem)")
    args = ap.parse_args(argv)
    steps = [("zależności", check_dependencies), ("bezpieczeństwo", check_security), ("dokumentacja", check_docs)]
    if not args.no_tests:
        steps.append(("testy, docstringi, referencja", run_tests))
    if args.audit:
        steps.append(("audyt podatności", audit_dependencies))
    failed = 0
    for name, step in steps:
        problems = step()
        print(f"[{'BŁĄD' if problems else 'ok'}] {name}")
        for problem in problems:
            print(f"    {problem}")
        failed += bool(problems)
    print("\nBramka: " + ("NIE PRZESZŁA, nic nie puszczaj." if failed else "przeszła."))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
