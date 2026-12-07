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


def with_pesel_checksum(first_ten: str) -> str:
    """PESEL z dopisaną poprawną cyfrą kontrolną (składany w teście, żeby w pliku nie leżał gotowy numer)."""
    total = sum(int(d) * w for d, w in zip(first_ten, (1, 3, 7, 9, 1, 3, 7, 9, 1, 3)))
    return first_ten + str((10 - total % 10) % 10)


def test_pesel_needs_checksum_and_real_birth_date(check):
    """M-113: PESEL to 11 cyfr z poprawną cyfrą kontrolną i istniejącą datą (stulecie zakodowane w miesiącu)."""
    assert check.pesel_valid("44051401359")                          # 1944-05-14
    assert check.pesel_valid(with_pesel_checksum("0221030123"))      # 2002-01-03 (miesiąc 21)
    assert check.pesel_valid(with_pesel_checksum("9992310123"))      # 1899-12-31 (miesiąc 92)
    assert not check.pesel_valid("44051401358")                      # zła cyfra kontrolna
    assert not check.pesel_valid(with_pesel_checksum("4413140123"))  # miesiąc 13 nie istnieje
    assert not check.pesel_valid(with_pesel_checksum("4402300123"))  # 30 lutego


def test_personal_data_is_found_and_masked(check):
    """PESEL, konto z kodem kraju i bez, e-mail z prawdziwej domeny: wykryte, a w opisie bez pełnej wartości."""
    pesel = with_pesel_checksum("8507120345")
    text = (f"PESEL: {pesel}, konto PL61 1090 1014 0000 0712 1981 2874, drugie 61109010140000071219812874, "
            "pisz na jan.kowalski" + "@firma.pl")  # adres składany, żeby sam test przeszedł bramkę
    found = check.find_personal_data(text, allowed=frozenset())
    assert sum(f.startswith("PESEL") for f in found) == 1
    assert sum(f.startswith("numer konta") for f in found) == 1      # ten sam numer w dwóch zapisach liczy się raz
    assert any("@firma.pl" in f for f in found)
    assert not any(pesel in f or "0712" in f or "jan.kowalski" in f for f in found)


def test_fake_and_invalid_values_pass(check):
    """Zmyślone dane przechodzą: wartości z PII_FAKE_VALUES, błędne sumy, domeny przykładowe, skróty sha256."""
    text = ("PESEL: 44051401359 i 44051401358, konto PL61 1090 1014 0000 0712 1981 2874 i PL00 0000 0000 0000 0000 0000 0000, "
            "jan@example.com, obcy@zlosliwa.example, 1+x@users.noreply.github.com, git@github.com, "
            "sha256:e9b54de76e530bb6cf0ccd036787103acb58fd42ba930ea8bf948ddbaa2f61d1, tel. 12345678901x")
    assert check.find_personal_data(text) == []


def test_personal_data_check_scans_tracked_files_and_private_list(check, tmp_path):
    """Skan plików repo: PESEL w teście i wartość z lokalnej `.dane-prywatne.txt` (bez wielkości liter) dają problem."""
    (tmp_path / "test_x.py").write_text(f'PESEL = "{with_pesel_checksum("9001010123")}"\n', encoding="utf-8")
    (tmp_path / "rachunek.txt").write_text("Odbiorca: ZMYŚLONA Firma Sp. z o.o.\n", encoding="utf-8")
    assert len(check.check_personal_data(tmp_path, files=["test_x.py", "rachunek.txt"])) == 1
    (tmp_path / ".dane-prywatne.txt").write_text("# kontrahenci\nzmyślona firma\n\n", encoding="utf-8")
    problems = check.check_personal_data(tmp_path, files=["test_x.py", "rachunek.txt"])
    assert len(problems) == 2 and any("rachunek.txt" in p and ".dane-prywatne.txt" in p for p in problems)
    assert not any("zmyślona firma" in p for p in problems)          # bramka nie powtarza znalezionej wartości


def test_real_repository_has_no_personal_data(check):
    """Aktualne repozytorium nie zawiera danych osobowych (u maintainera także wartości z `.dane-prywatne.txt`)."""
    assert check.check_personal_data() == []
