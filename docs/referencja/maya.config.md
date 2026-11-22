<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `maya.config`

Plik: [`maya/config.py`](../../maya/config.py)

Konfiguracja z zmiennych środowiskowych i plików `.env`. Żadnych sekretów w kodzie.

Kolejność (wygrywa pierwsze źródło, które ustawia zmienną):
1. zmienne środowiska procesu,
2. konfiguracja użytkownika `~/.config/maya/.env` (albo `$XDG_CONFIG_HOME/maya/.env`),
3. `.env` w katalogu repozytorium (konfiguracja deweloperska).
Dzięki temu `maya` działa tak samo niezależnie od katalogu, w którym jest uruchomione.

**Importuje:** —  
**Używany przez:** [`maya.archive`](maya.archive.md), [`maya.ask`](maya.ask.md), [`maya.diagnoza`](maya.diagnoza.md), [`maya.doctypes`](maya.doctypes.md), [`maya.index`](maya.index.md), [`maya.ingest`](maya.ingest.md), [`maya.llm`](maya.llm.md), [`maya.profile`](maya.profile.md), [`maya.service`](maya.service.md), [`maya.skills`](maya.skills.md), [`maya.tags`](maya.tags.md), [`maya.tui`](maya.tui.md), [`scripts/benchmark.py`](scripts_benchmark.md), [`scripts/eval.py`](scripts_eval.md), [`scripts/eval_classify.py`](scripts_eval_classify.md)

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `REPO_ENV` | `Path(__file__).resolve().parent.parent / ".env"` | .env obok pyproject.toml (tryb deweloperski) |
| `DEFAULT_BASE_URL` | `"http://localhost:11434/v1"` | Domyślnie lokalna Ollama (endpoint zgodny z OpenAI). |
| `DEFAULT_MODEL` | `"maya-bielik-1.5b"` | Bielik 1.5B z poprawionym szablonem ChatML, zob. modelfiles/ |

## Klasy

### `LLMConfig`

_@dataclass(frozen=True)_

Adres API zgodnego z OpenAI, nazwa modelu i limit czasu żądania (s).

| pole | typ | domyślnie | opis |
|---|---|---|---|
| `base_url` | `str` | `—` | np. http://localhost:11434/v1 (bez końcowego /) |
| `model` | `str` | `—` | nazwa modelu w Ollamie, np. maya-bielik-1.5b |
| `timeout` | `float` | `300.0` | CPU-only: pierwsze ładowanie modelu bywa wolne |

## Funkcje

### `user_config_path() -> Path`

Plik konfiguracji użytkownika: `$XDG_CONFIG_HOME/maya/.env`, domyślnie `~/.config/maya/.env`.

### `save_archive_path(path: Path, config: Path | None=None) -> Path`

Zapisuje ścieżkę archiwum (`ARCHIWUM_ROOT`) w konfiguracji użytkownika (`/path`); zwraca plik konfiguracji.

Konfiguracja użytkownika jest wczytywana przed `.env` repozytorium, więc ta ścieżka wygrywa z repo, a `--root` i
zmienna ustawiona w środowisku wygrywają z nią. Inne wpisy w pliku zostają bez zmian.

### `load_env(user_config: Path | None=None, repo_env: Path | None=None) -> list[Path]`

Wczytuje pliki konfiguracji bez nadpisywania zmiennych już ustawionych; zwraca wczytane pliki.

Najpierw konfiguracja użytkownika, potem `.env` repozytorium, więc użytkownik wygrywa z repo,
a środowisko z obydwoma. Nie zależy od bieżącego katalogu.

### `load_llm_config() -> LLMConfig`

Konfiguracja z LLM_BASE_URL i LLM_MODEL (środowisko albo `.env`). Domyślnie lokalna Ollama
i `maya-bielik-1.5b`.
