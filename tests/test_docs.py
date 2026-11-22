"""Dokumentacja nie może rozjechać się z kodem: docstringi, komentarze stałych, aktualna referencja,
poprawny backlog i działające linki w plikach Markdown."""

import ast
import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CODE = sorted((ROOT / "maya").glob("*.py")) + sorted((ROOT / "scripts").glob("*.py"))
TESTS = sorted((ROOT / "tests").glob("test_*.py"))
# Prywatne notatki maintainera: leżą na jego dysku, ale nie w repozytorium (D-64); w klonie ich nie ma.
PRIVATE = {"CLAUDE.md", "BACKLOG.md", "docs/DZIENNIK.md", "docs/06-decyzje.md", "docs/00-start-tutaj.md"}
DOCS = [p for p in [ROOT / "README.md", ROOT / "BACKLOG.md", ROOT / "CONTRIBUTING.md", *sorted((ROOT / "docs").rglob("*.md"))]
        if p.exists()]  # dokumenty do sprawdzenia linków (prywatne tylko, gdy są na dysku)


def load_script(name: str):
    """Importuje skrypt z scripts/ jako moduł (bez dokładania scripts/ do sys.path)."""
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rel(p: Path) -> str:
    """Ścieżka względem repo (czytelne komunikaty)."""
    return p.relative_to(ROOT).as_posix()


@pytest.mark.parametrize("path", CODE, ids=rel)
def test_every_module_class_and_function_has_docstring(path):
    """Każdy moduł, klasa, funkcja i metoda w maya/ i scripts/ ma docstring."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    missing = [] if ast.get_docstring(tree) else ["<moduł>"]
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not ast.get_docstring(n):
            missing.append(f"{n.name} (linia {n.lineno})")
    assert not missing, f"{rel(path)}: brak docstringu: {', '.join(missing)}"


@pytest.mark.parametrize("path", sorted((ROOT / "maya").glob("*.py")), ids=rel)
def test_module_constants_and_fields_have_comments(path):
    """Stałe modułów i pola klas w maya/ mają komentarz (trafia do referencji jako opis)."""
    gen = load_script("gen_docs")
    src = path.read_text(encoding="utf-8")
    tree, lines, comments = ast.parse(src), src.split("\n"), gen.comments_by_line(src)
    nodes = [n for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign))]
    nodes += [x for c in tree.body if isinstance(c, ast.ClassDef) for x in c.body
              if isinstance(x, (ast.Assign, ast.AnnAssign))]
    # Pola z oczywistą nazwą w klasach, które opisują je w docstringu, są dozwolone bez komentarza.
    self_explaining = {"id", "title", "kind", "src", "status", "plik", "text"}
    missing = [f"{ast.unparse(n.targets[0] if isinstance(n, ast.Assign) else n.target)} (linia {n.lineno})"
               for n in nodes if not gen.comment_for(n, lines, comments)
               and ast.unparse(n.targets[0] if isinstance(n, ast.Assign) else n.target) not in self_explaining]
    assert not missing, f"{rel(path)}: dodaj komentarz: {', '.join(missing)}"


@pytest.mark.parametrize("path", TESTS, ids=rel)
def test_every_test_has_docstring(path):
    """Każdy plik testów i każdy test mówi, co sprawdza (z tego powstaje katalog testów)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    missing = [] if ast.get_docstring(tree) else ["<moduł>"]
    missing += [n.name for n in tree.body
                if isinstance(n, ast.FunctionDef) and n.name.startswith("test_") and not ast.get_docstring(n)]
    assert not missing, f"{rel(path)}: brak docstringu: {', '.join(missing)}"


def test_reference_is_up_to_date():
    """docs/referencja/ odpowiada kodowi. Jeśli nie: uv run python scripts/gen_docs.py"""
    gen = load_script("gen_docs")
    stale = [rel(p) for p, text in gen.build().items()
             if not p.exists() or p.read_text(encoding="utf-8") != text]
    assert not stale, "Nieaktualna referencja (uv run python scripts/gen_docs.py): " + ", ".join(stale)


@pytest.mark.skipif(not (ROOT / "BACKLOG.md").exists(), reason="BACKLOG.md to prywatna notatka maintainera (D-64)")
def test_backlog_is_valid():
    """BACKLOG.md ma poprawny format: sekcje-statusy, unikalne ID, wymagane pola, istniejące zależności."""
    bl = load_script("backlog")
    tasks, errors = bl.parse((ROOT / "BACKLOG.md").read_text(encoding="utf-8"))
    errors += bl.check(tasks)
    assert tasks and not errors, "\n".join(errors)


def test_backlog_checker_catches_mistakes():
    """Walidator backlogu wykrywa typowe błędy (żeby test wyżej coś znaczył)."""
    bl = load_script("backlog")
    text = """## Następne
### M-001 · Bez wymaganych pól
- **Priorytet:** P9
- **Zależy od:** M-999
### M-001 · Duplikat ID
- **Priorytet:** P1
- **Obszar:** x
- **Opis:** x
- **Gotowe, gdy:** x
- **Kolor:** zielony
## Zablokowane
### M-002 · Bez blokady
- **Priorytet:** P2
- **Obszar:** x
- **Opis:** x
- **Gotowe, gdy:** x
## Zrobione
### M-003 · Zła data
- **Opis:** x
- **Zakończono:** wczoraj
"""
    tasks, errors = bl.parse(text)
    errors = "\n".join(errors + bl.check(tasks))
    for expected in ("brak pola 'Obszar'", "priorytet 'P9'", "M-999 nie istnieje", "zduplikowane ID",
                     "nieznane pole 'Kolor'", "brak pola 'Blokada'", "RRRR-MM-DD"):
        assert expected in errors, f"nie wykryto: {expected}\n{errors}"


_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


@pytest.mark.parametrize("path", DOCS, ids=rel)
def test_relative_links_in_docs_point_to_existing_files(path):
    """Linki względne w README, BACKLOG i docs/ prowadzą do istniejących plików."""
    text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
    text = re.sub(r"`[^`\n]*`", "", text)  # fragmenty kodu w linii (np. wyrażenia regularne w tabelach stałych)
    broken = []
    for target in _LINK.findall(text):
        if re.match(r"[a-z]+:", target) or target.startswith("#"):
            continue
        if not (path.parent / target.split("#")[0]).exists():
            broken.append(target)
    assert not broken, f"{rel(path)}: martwe linki: {', '.join(broken)}"


@pytest.mark.parametrize("path", [p for p in DOCS if p.relative_to(ROOT).as_posix() not in PRIVATE], ids=rel)
def test_public_docs_do_not_link_to_private_notes(path):
    """D-64: dokumenty z repozytorium nie linkują do prywatnych notatek, bo w klonie repo tych plików nie ma (martwe linki)."""
    text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
    private = []
    for target in _LINK.findall(text):
        if re.match(r"[a-z]+:", target) or target.startswith("#"):
            continue
        resolved = (path.parent / target.split("#")[0]).resolve()
        if resolved.is_relative_to(ROOT) and resolved.relative_to(ROOT).as_posix() in PRIVATE:
            private.append(target)
    assert not private, f"{rel(path)}: linki do prywatnych notatek: {', '.join(private)}"
