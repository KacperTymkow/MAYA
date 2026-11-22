"""Konfiguracja: kolejność źródeł (środowisko > ~/.config/maya/.env > .env repo), niezależnie od katalogu."""

import os

import pytest

from maya.config import load_env, load_llm_config, user_config_path


@pytest.fixture
def clean_env(monkeypatch, tmp_path):
    """Środowisko bez zmiennych Mayi; XDG_CONFIG_HOME w katalogu tymczasowym; inny katalog roboczy."""
    for var in ("LLM_MODEL", "LLM_BASE_URL", "ARCHIWUM_ROOT", "MAYA_INDEX_DB"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def write(path, text):
    """Zapisuje plik konfiguracji (z katalogami)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_user_config_path_follows_xdg(clean_env):
    """Plik użytkownika leży w $XDG_CONFIG_HOME/maya/.env."""
    assert user_config_path() == clean_env / "xdg" / "maya" / ".env"


def test_user_config_beats_repo_env(clean_env, monkeypatch):
    """Konfiguracja użytkownika wygrywa z .env repozytorium."""
    user = write(user_config_path(), "LLM_MODEL=z-uzytkownika\n")
    repo = write(clean_env / "repo" / ".env", "LLM_MODEL=z-repo\nLLM_BASE_URL=http://repo/v1\n")
    assert load_env(repo_env=repo) == [user, repo]
    assert os.environ["LLM_MODEL"] == "z-uzytkownika"
    assert os.environ["LLM_BASE_URL"] == "http://repo/v1"  # brak w pliku użytkownika -> z repo


def test_environment_beats_files(clean_env, monkeypatch):
    """Zmienna ustawiona w środowisku nie jest nadpisywana przez żaden plik."""
    monkeypatch.setenv("LLM_MODEL", "ze-srodowiska")
    write(user_config_path(), "LLM_MODEL=z-uzytkownika\n")
    load_env(repo_env=clean_env / "brak.env")
    assert load_llm_config().model == "ze-srodowiska"


def test_missing_files_are_skipped(clean_env):
    """Brak plików konfiguracji: pusta lista, wartości domyślne."""
    assert load_env(repo_env=clean_env / "brak.env") == []


def test_independent_of_working_directory(clean_env, monkeypatch):
    """`.env` w bieżącym katalogu NIE jest czytany (liczą się tylko dwa ustalone miejsca)."""
    write(clean_env / ".env", "LLM_MODEL=z-biezacego-katalogu\n")
    load_env(repo_env=clean_env / "repo" / ".env")
    assert os.environ.get("LLM_MODEL") != "z-biezacego-katalogu"
