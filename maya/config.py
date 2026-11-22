"""Konfiguracja z zmiennych środowiskowych i plików `.env`. Żadnych sekretów w kodzie.

Kolejność (wygrywa pierwsze źródło, które ustawia zmienną):
1. zmienne środowiska procesu,
2. konfiguracja użytkownika `~/.config/maya/.env` (albo `$XDG_CONFIG_HOME/maya/.env`),
3. `.env` w katalogu repozytorium (konfiguracja deweloperska).
Dzięki temu `maya` działa tak samo niezależnie od katalogu, w którym jest uruchomione.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

REPO_ENV = Path(__file__).resolve().parent.parent / ".env"  # .env obok pyproject.toml (tryb deweloperski)

DEFAULT_BASE_URL = "http://localhost:11434/v1"  # Domyślnie lokalna Ollama (endpoint zgodny z OpenAI).
DEFAULT_MODEL = "maya-bielik-1.5b"  # Bielik 1.5B z poprawionym szablonem ChatML, zob. modelfiles/


@dataclass(frozen=True)
class LLMConfig:
    """Adres API zgodnego z OpenAI, nazwa modelu i limit czasu żądania (s)."""
    base_url: str  # np. http://localhost:11434/v1 (bez końcowego /)
    model: str  # nazwa modelu w Ollamie, np. maya-bielik-1.5b
    timeout: float = 300.0  # CPU-only: pierwsze ładowanie modelu bywa wolne


def user_config_path() -> Path:
    """Plik konfiguracji użytkownika: `$XDG_CONFIG_HOME/maya/.env`, domyślnie `~/.config/maya/.env`."""
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "maya" / ".env"


def save_archive_path(path: Path, config: Path | None = None) -> Path:
    """Zapisuje ścieżkę archiwum (`ARCHIWUM_ROOT`) w konfiguracji użytkownika (`/path`); zwraca plik konfiguracji.

    Konfiguracja użytkownika jest wczytywana przed `.env` repozytorium, więc ta ścieżka wygrywa z repo, a `--root` i
    zmienna ustawiona w środowisku wygrywają z nią. Inne wpisy w pliku zostają bez zmian.
    """
    from dotenv import set_key

    target = config or user_config_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.touch(exist_ok=True)
    set_key(str(target), "ARCHIWUM_ROOT", str(path), quote_mode="never")
    os.environ["ARCHIWUM_ROOT"] = str(path)  # ta sesja też widzi nową ścieżkę
    return target


def load_env(user_config: Path | None = None, repo_env: Path | None = None) -> list[Path]:
    """Wczytuje pliki konfiguracji bez nadpisywania zmiennych już ustawionych; zwraca wczytane pliki.

    Najpierw konfiguracja użytkownika, potem `.env` repozytorium, więc użytkownik wygrywa z repo,
    a środowisko z obydwoma. Nie zależy od bieżącego katalogu.
    """
    loaded = []
    for path in (user_config or user_config_path(), repo_env or REPO_ENV):
        if path.is_file():
            load_dotenv(path, override=False)
            loaded.append(path)
    return loaded


def load_llm_config() -> LLMConfig:
    """Konfiguracja z LLM_BASE_URL i LLM_MODEL (środowisko albo `.env`). Domyślnie lokalna Ollama
    i `maya-bielik-1.5b`.
    """
    load_env()
    return LLMConfig(
        base_url=os.environ.get("LLM_BASE_URL", DEFAULT_BASE_URL).rstrip("/"),
        model=os.environ.get("LLM_MODEL", DEFAULT_MODEL),
    )
