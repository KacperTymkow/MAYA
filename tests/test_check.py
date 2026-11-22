"""Bramka jakości (`scripts/check.py`) naprawdę wykrywa błędy: zależności, sekrety, niebezpieczny kod, brak wpisu w dokumentacji."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def check():
    """Moduł `scripts/check.py` zaimportowany bez dokładania scripts/ do sys.path."""
    spec = importlib.util.spec_from_file_location("check", ROOT / "scripts" / "check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_repo(tmp_path: Path, code: str = "import yaml\n", deps: str = '"pyyaml>=6"') -> Path:
    """Minimalne repo: pyproject z zależnościami i jeden moduł maya/mod.py z podanym kodem."""
    (tmp_path / "maya").mkdir()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "pyproject.toml").write_text(f'[project]\nname = "x"\ndependencies = [{deps}]\n', encoding="utf-8")
    (tmp_path / "maya" / "mod.py").write_text(f'"""Moduł."""\n{code}', encoding="utf-8")
    return tmp_path


def test_real_repository_passes_quick_checks(check):
    """Aktualne repozytorium przechodzi kontrole zależności i bezpieczeństwa (bez sieci i bez pytest)."""
    assert check.check_dependencies() == []
    assert check.check_security() == []


def test_undeclared_import_is_reported(check, tmp_path):
    """Import pakietu, którego nie ma w pyproject.toml, jest zgłaszany; stdlib i zadeklarowane nie."""
    repo = make_repo(tmp_path, "import os\nimport yaml\nimport requests\n")
    problems = check.check_dependencies(repo, lock_check=False)
    assert len(problems) == 1 and "requests" in problems[0]


@pytest.mark.parametrize("code, deps", [("import yaml\n", '"pyyaml>=6"'), ("from dotenv import load_dotenv\n", '"python-dotenv>=1"')])
def test_import_name_mapping_accepts_packages_with_different_names(check, tmp_path, code, deps):
    """Import o innej nazwie niż pakiet (`yaml` z `pyyaml`, `dotenv` z `python-dotenv`) jest zgodny z deklaracją (mapowanie nazw)."""
    assert check.check_dependencies(make_repo(tmp_path, code, deps), lock_check=False) == []


@pytest.mark.parametrize("code, expected", [
    ("eval('1')\n", "eval"),
    ("exec('x=1')\n", "exec"),
    ("import yaml\nyaml.load('a: 1')\n", "yaml.load"),
    ("import subprocess\nsubprocess.run('ls', shell=True)\n", "shell=True"),
    ("P = '/mnt/archiwum/x'\n", "ścieżkę archiwum"),
])
def test_dangerous_code_is_reported(check, tmp_path, code, expected):
    """eval/exec, yaml.load, shell=True i ścieżka archiwum wpisana na sztywno dają problem."""
    repo = make_repo(tmp_path, code, deps='"pyyaml>=6"')
    problems = check.check_security(repo, files=[])
    assert any(expected in p for p in problems), problems


def test_archive_path_only_in_docstring_even_in_archive_module(check, tmp_path):
    """Ścieżka archiwum w docstringu jest dozwolona; w kodzie nie, także w `maya/archive.py` (ścieżki są w konfiguracji)."""
    repo = make_repo(tmp_path, "")
    (repo / "maya" / "mod.py").write_text('"""Dysk pod /mnt/archiwum."""\n', encoding="utf-8")
    assert check.check_security(repo, files=[]) == []
    (repo / "maya" / "archive.py").write_text('"""Archiwum."""\nP = "/run/media/ktos/ARCHIWUM"\n', encoding="utf-8")
    assert any("maya/archive.py" in p and "ścieżkę archiwum" in p for p in check.check_security(repo, files=[]))


def test_secret_and_forbidden_files_are_reported(check, tmp_path):
    """Token w pliku, śledzony `.env` i śledzony PDF dają problemy (wzorce składane w teście, żeby nie wyglądały jak sekret)."""
    repo = make_repo(tmp_path)
    (repo / "notatki.md").write_text("klucz: " + "ghp_" + "a" * 36 + "\n", encoding="utf-8")
    (repo / ".env").write_text("X=1\n", encoding="utf-8")
    (repo / "umowa.pdf").write_bytes(b"%PDF-1.4")
    problems = check.check_security(repo, files=["notatki.md", ".env", "umowa.pdf"])
    text = "\n".join(problems)
    assert "token GitHub" in text and ".env" in text and "umowa.pdf" in text


def test_env_example_is_not_forbidden(check, tmp_path):
    """`.env.example` (wzór bez sekretów) może być w repozytorium."""
    repo = make_repo(tmp_path)
    (repo / ".env.example").write_text("LLM_MODEL=maya-bielik-1.5b\n", encoding="utf-8")
    assert check.check_security(repo, files=[".env.example"]) == []


def test_code_change_without_docs_entry_is_reported(check, tmp_path):
    """D-64: zmiana w maya/ albo skille/ wymaga wpisu: CHANGELOG.md w commicie albo (u maintainera) prywatna notatka
    zmieniona po ostatnim commicie; w klonie bez prywatnych notatek wystarcza CHANGELOG.md; bez kodu nic nie trzeba."""
    import os
    clone = tmp_path / "klon"
    clone.mkdir()
    assert check.check_docs(clone, changed=["maya/tui.py"], since=0) == [
        "dokumentacja: zmieniono kod (maya/tui.py…), a CHANGELOG.md nie ma wpisu"]
    assert not check.check_docs(clone, changed=["maya/tui.py", "CHANGELOG.md"], since=0)
    assert not check.check_docs(clone, changed=["tests/test_tui.py", "pyproject.toml"], since=0)
    mine = tmp_path / "moje"
    (mine / "docs").mkdir(parents=True)
    (mine / "BACKLOG.md").write_text("x")
    os.utime(mine / "BACKLOG.md", (100, 100))
    assert check.check_docs(mine, changed=["skille/tagowanie.md"], since=200)  # notatka starsza niż commit
    os.utime(mine / "BACKLOG.md", (300, 300))
    assert not check.check_docs(mine, changed=["skille/tagowanie.md"], since=200)  # notatka po commicie


def test_declared_dependencies_normalizes_names_and_groups(check, tmp_path):
    """Nazwy pakietów są małymi literami, bez dodatków (`[crypto]`) i wersji; grupy deweloperskie wliczone."""
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "x"\ndependencies = ["PyPDF[crypto]>=6", "python_dotenv>=1"]\n'
        '[dependency-groups]\ndev = ["pytest>=8"]\n', encoding="utf-8")
    assert check.declared_dependencies(tmp_path) == {"pypdf", "python-dotenv", "pytest"}
