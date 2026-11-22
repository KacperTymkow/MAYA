"""Instalator `web/install.ps1` (Windows): zasady, bez których psuje się `irm | iex`, i spójność z kodem Mayi. Pełny
przebieg robi workflow `installer-windows.yml` na czystym runnerze."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from maya.config import DEFAULT_MODEL

ROOT = Path(__file__).resolve().parents[1]  # Korzeń repozytorium.
SCRIPT = ROOT / "web" / "install.ps1"  # Instalator serwowany ze strony.
ALLOWED_HOSTS = {"github.com", "astral.sh", "ollama.com", "127.0.0.1"}  # Jedyne serwery instalatora.


@pytest.fixture(scope="module")
def code():
    """Treść skryptu bez linii komentarza."""
    lines = SCRIPT.read_text(encoding="utf-8").splitlines()
    return "\n".join(line for line in lines if not line.lstrip().startswith("#"))


def test_script_is_ascii():
    """Windows PowerShell 5.1 czyta UTF-8 bez BOM jako cp1252, więc skrypt jest w czystym ASCII."""
    assert SCRIPT.read_bytes().isascii()


def test_script_never_exits_the_users_terminal(code):
    """Przy `irm | iex` polecenie `exit` zamyka okno terminala użytkownika: błędy wyłącznie przez `throw`."""
    assert not re.search(r"(?im)(^|[;{])\s*exit\b", code)


def test_script_is_one_block(code):
    """Całość w `& { }`: ucięte pobieranie się nie parsuje, a ustawienia nie zostają w sesji użytkownika."""
    assert code.strip().startswith("& {") and code.strip().endswith("}")


def test_script_matches_the_code(code):
    """Ta sama nazwa modelu co w Mai, istniejący Modelfile."""
    assert f'else {{ "{DEFAULT_MODEL}" }}' in code
    assert (ROOT / re.search(r'\$Modelfile = "([^"]+)"', code).group(1)).is_file()


def test_script_talks_only_to_known_hosts(code):
    """Tylko GitHub, astral.sh, ollama.com i lokalna Ollama."""
    assert set(re.findall(r"https?://([\w.-]+)", code)) <= ALLOWED_HOSTS


@pytest.mark.parametrize("name", ["install.sh", "install.ps1"])
def test_installers_use_locked_dependency_versions(name):
    """Oba instalatory biorą wersje z `uv.lock` (testowane i audytowane), nie najnowsze z sieci."""
    text = (ROOT / "web" / name).read_text(encoding="utf-8")
    assert "uv export --quiet --frozen" in text and "--constraints" in text


def test_help_survives_windows_code_page():
    """`maya --help` przy przekierowanym wyjściu w cp1252 kończy się kodem 0 (tak woła je instalator)."""
    done = subprocess.run([sys.executable, "-m", "maya.cli", "--help"], cwd=ROOT, capture_output=True,
                          env={**os.environ, "PYTHONIOENCODING": "cp1252"})
    assert done.returncode == 0, done.stderr.decode("cp1252", "replace")
