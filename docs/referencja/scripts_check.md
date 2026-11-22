<!-- Plik generowany przez scripts/gen_docs.py. Nie edytuj ręcznie. -->


# `scripts/check.py`

Plik: [`scripts/check.py`](../../scripts/check.py)

Bramka jakości przed commitem: zależności, testy, docstringi, bezpieczeństwo i dokumentacja.

Uruchamianie: `uv run python scripts/check.py` (szybka, offline) albo z `--audit` (dodatkowo sprawdza znane
podatności zależności; wymaga sieci). Hak `.githooks/pre-commit` woła ją przed każdym commitem, więc
commit z błędem się nie uda. Kod wyjścia: 0 = wszystko w porządku, 1 = są problemy (wypisane po polsku).
Kontrole napisane są jako funkcje zwracające listę problemów, żeby dało się je testować (`tests/test_check.py`).

**Importuje:** —  
**Używany przez:** —

## Stałe i zmienne modułu

| nazwa | wartość | opis |
|---|---|---|
| `ROOT` | `Path(__file__).resolve().parent.parent` | Korzeń repozytorium. |
| `IMPORT_TO_DIST` | `{"yaml": "pyyaml", "dotenv": "python-dotenv"}` | Nazwa importu różna od nazwy pakietu. |
| `SECRET_PATTERNS` | `( # Wzorce sekretów w plikach śledzonych przez Git: (opis, wyrażenie). ("klucz prywatny", re.compile(r"-----B…` | Wzorce sekretów w plikach śledzonych przez Git: (opis, wyrażenie). |
| `FORBIDDEN_TRACKED` | `re.compile(r"(^\|/)\.env$\|\.(pdf\|sqlite\|sqlite3\|db\|key\|pem)$", re.I)` | Pliki, których nie wolno śledzić (dokumenty, bazy, klucze). |
| `DANGEROUS_CALLS` | `{"eval", "exec"}` | Wywołania zabronione w kodzie produkcyjnym. |
| `ARCHIVE_PATHS` | `("/mnt/archiwum", "/run/media", "/home/")` | Ścieżki z konkretnej maszyny: w kodzie nigdy, tylko w konfiguracji. |
| `SELF_SCANNED_EXEMPT` | `{"scripts/check.py", "tests/test_check.py"}` | Pliki z wzorcami testowymi: pomijane w skanie sekretów. |
| `CODE_DIRS` | `("maya/", "skille/")` | Katalogi, których zmiana wymaga wpisu w dokumentacji. |
| `PRIVATE_NOTES` | `("BACKLOG.md", "docs/DZIENNIK.md")` | Prywatne notatki maintainera (poza Gitem): zmiana od ostatniego commitu. |
| `PUBLIC_NOTES` | `("CHANGELOG.md",)` | Publiczny wpis o zmianie (dla każdego, kto sklonował repo i nie ma prywatnych notatek). |

## Funkcje

### `git_lines(*args: str, root: Path=ROOT) -> list[str]`

Wynik polecenia git jako lista niepustych linii (pusta, gdy git zwróci błąd).

### `declared_dependencies(root: Path=ROOT) -> set[str]`

Nazwy pakietów z `pyproject.toml` (zależności i grupy deweloperskie), małymi literami, bez dodatków.

### `imported_modules(path: Path) -> set[str]`

Nazwy najwyższego poziomu importowanych modułów w pliku (bez importów względnych).

### `check_dependencies(root: Path=ROOT, lock_check: bool=True) -> list[str]`

Zależności: każdy zewnętrzny import jest zadeklarowany w pyproject, a `uv.lock` zgadza się z pyproject.

### `check_security(root: Path=ROOT, files: list[str] | None=None) -> list[str]`

Bezpieczeństwo: sekrety, śledzone dokumenty/bazy/klucze, `shell=True`, eval/exec, `yaml.load`, ścieżki archiwum.

### `changed_files(root: Path=ROOT) -> list[str]`

Pliki zmienione względem ostatniego commitu (także nowe i zatwierdzone do commitu), ścieżki względne.

### `last_commit_time(root: Path=ROOT) -> float`

Czas ostatniego commitu (sekundy od epoki); 0, gdy repozytorium nie ma jeszcze commitów.

### `check_docs(root: Path=ROOT, changed: list[str] | None=None, since: float | None=None) -> list[str]`

Dokumentacja: zmiana w `maya/` albo `skille/` wymaga wpisu o niej.

Wpis to zmiana publicznego `CHANGELOG.md` w tym samym commicie albo (u maintainera) prywatnych notatek
(`BACKLOG.md`, `docs/DZIENNIK.md`), które są poza Gitem (D-64): liczy się, czy plik zmieniono po ostatnim commicie
(`since`, domyślnie jego czas). W klonie repozytorium bez prywatnych notatek wystarcza `CHANGELOG.md`.
Aktualność referencji, linków, backlogu i docstringów sprawdzają testy (`tests/test_docs.py`).

### `run_tests(root: Path=ROOT) -> list[str]`

Testy (w tym docstringi, referencja, backlog, linki): uruchamia pytest i sprawdza prawdziwy kod wyjścia.

### `audit_dependencies(root: Path=ROOT) -> list[str]`

Znane podatności zależności (pip-audit przez uvx, wymaga sieci). Błąd narzędzia też jest problemem.

### `main(argv: list[str] | None=None) -> int`

CLI: `scripts/check.py [--audit] [--no-tests]`. Wypisuje problemy; kod 1, gdy jakikolwiek jest.
